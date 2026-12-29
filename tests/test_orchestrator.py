"""Phase 3 run orchestrator: one run per organization, idempotent, resumable, safe on failure."""

import json
import os
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

from throughline import alerts, automation, database, history, intake, messy, orchestrator, pipeline

from tests.test_intake import drop, edit_csv

FIRM = "FICTIONAL"


def state(folder):
    """Everything a buyer relies on: verified reports, history rows and alert decisions."""
    out = {"reports": automation._files(folder / "history")}
    if (folder / history.DB).is_file():
        with closing(sqlite3.connect(folder / history.DB)) as db:
            out["events"] = db.execute("SELECT count(*) FROM events").fetchone()[0]
    if (folder / alerts.ALERTS).is_file():
        with closing(sqlite3.connect(folder / alerts.ALERTS)) as db:
            out["alerts"] = db.execute("SELECT count(*) FROM alerts").fetchone()[0]
            out["evidence"] = db.execute("SELECT count(*) FROM evidence").fetchone()[0]
    return out


class OrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name) / "firm"
        self.issues = Path(self.temp.name) / "issues"
        pipeline.demo(self.folder)
        self.incoming = self.folder / "intake" / "incoming"

    def tearDown(self):
        self.temp.cleanup()

    def run_once(self):
        return orchestrator.run(self.folder, FIRM, "test", report_dir=self.issues)

    def test_messy_exports_give_the_worked_answers_and_a_rerun_adds_nothing(self):
        messy.prepare(self.incoming)
        first = self.run_once()
        self.assertEqual(first["status"], "success", first)
        self.assertEqual([s["status"] for s in first["stages"]], ["pass"] * 5 + ["skipped"])
        self.assertEqual(first["cutoffs"], ["2026-09-21", "2026-09-28", "2026-10-05"])
        self.assertEqual(set(first["versions"]), {"code", "mapping", "rules", "engine", "policy", "fictional_batch"})
        self.assertEqual(first["new_alerts"], 6)
        metrics = json.loads((self.folder / "history" / "2026-10-05" / "metrics.json").read_text())
        r01 = max((r for r in metrics["intervals"] if (r["scope"], r["urgency"], r["stage"]) ==
                   ("R01", "routine", "first_visit")), key=lambda r: r["week"])
        self.assertEqual((r01["week"], r01["known"], r01["median_hours"]), ("2026-09-28", 11, 37.93))
        before = state(self.folder)
        messy.prepare(self.incoming, replace=True)  # the very same files again
        again = self.run_once()
        self.assertEqual(again["status"], "success")
        self.assertEqual([i["status"] for i in again["inputs"]], ["repeat"] * 3)
        self.assertEqual(again["new_alerts"], 0)
        self.assertEqual(state(self.folder), before)
        self.assertEqual(orchestrator.summary(self.folder)["runs"][1]["links"]["reports"], first["cutoffs"])

    def test_missing_column_holds_the_delivery_and_loads_nothing(self):
        drop(self.incoming, "2026-09-21", change=lambda f: edit_csv(f, "fixdesk", lambda t: t.replace(",Priority,", ",Urgency,")))
        result = self.run_once()
        self.assertEqual(result["status"], "held")
        self.assertEqual(result["stages"][1]["status"], "held")
        self.assertEqual([s["status"] for s in result["stages"][2:5]], ["skipped"] * 3)
        self.assertFalse((self.folder / history.DB).exists())
        report = json.loads(next((self.issues / "runs").glob("*.json")).read_text())
        self.assertEqual(report["deliveries"][0]["reasons"], ["missing_column"])
        self.assertNotIn("Priority", json.dumps(report))  # codes only in the device report

    def test_two_runs_for_one_organization_one_is_refused(self):
        with closing(orchestrator.claim(self.folder)):
            with self.assertRaises(orchestrator.Busy):
                self.run_once()

    def test_failed_reporting_keeps_the_last_verified_results_and_the_next_run_finishes(self):
        messy.prepare(self.incoming, ["2026-09-21"])
        self.assertEqual(self.run_once()["status"], "success")
        before = state(self.folder)
        messy.prepare(self.incoming, ["2026-09-28"])
        with mock.patch.object(automation.pipeline, "historical_reports", side_effect=OSError("disk full")):
            failed = self.run_once()
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["stages"][2]["status"], "fail")
        self.assertEqual(state(self.folder), before)
        self.assertTrue(list((self.issues / "runs").glob("*.md")))
        resumed = self.run_once()
        self.assertEqual(resumed["status"], "success", resumed)
        self.assertEqual(resumed["cutoffs"], ["2026-09-21", "2026-09-28"])
        self.assertEqual(resumed["stages"][4]["status"], "skipped")  # monitoring waits for the worked cutoff

    def test_a_killed_run_is_marked_interrupted_and_the_next_run_completes(self):
        messy.prepare(self.incoming)
        code = ("import sys; from pathlib import Path; from throughline import orchestrator; "
                f"orchestrator.run(Path({str(self.folder)!r}), 'FICTIONAL', 'doomed')")
        child = subprocess.Popen([sys.executable, "-c", code], cwd=database.ROOT,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.monotonic() + 60
        stage = None
        while time.monotonic() < deadline and stage not in ("validate", "backtests", "reporting"):
            time.sleep(0.05)
            try:
                with closing(sqlite3.connect(self.folder / orchestrator.DB, timeout=1)) as db:
                    row = db.execute("SELECT stage FROM runs ORDER BY id DESC LIMIT 1").fetchone()
                    stage = row[0] if row else None
            except sqlite3.Error:
                pass
        time.sleep(1.0)  # well inside the backtests
        os.kill(child.pid, signal.SIGKILL)
        child.wait(10)
        result = self.run_once()
        self.assertEqual(result["status"], "success", result)
        self.assertIsNotNone(result["resumed_from"])
        self.assertIn("Resumed after run", result["stages"][0]["detail"])
        runs = orchestrator.summary(self.folder)["runs"]
        self.assertEqual(runs[-1]["status"], "interrupted")
        self.assertEqual(result["cutoffs"], ["2026-09-21", "2026-09-28", "2026-10-05"])
        accepted = [d for d in intake.deliveries(self.folder) if d["status"] == "accepted"]
        self.assertEqual(sorted(d["cutoff"] for d in accepted), result["cutoffs"])
        with closing(sqlite3.connect(self.folder / alerts.ALERTS)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM alerts").fetchone()[0], 6)

    def test_operators_see_health_without_business_details(self):
        drop(self.incoming, "2026-09-21", change=lambda f: edit_csv(f, "rent", lambda t: t.replace("$", "€", 1)))
        self.run_once()
        health = json.dumps(orchestrator.health(self.folder))
        for secret in ("2026-09-21", "dollars", "rent", "delivery 2026", "R01"):
            self.assertNotIn(secret, health)
        self.assertIn('"quarantined": 1', health)

    def test_background_learning_runs_automatically_and_calibrates_across_cutoffs(self):
        from throughline import learning_engine, services, services_sample

        # 1. Property workspace: background learning populates calibration.sqlite and stays idempotent on repeat
        messy.prepare(self.incoming)
        first = self.run_once()
        self.assertEqual(first["status"], "success", first)
        self.assertTrue((self.folder / learning_engine.DB).is_file())
        summary1 = orchestrator.summary(self.folder)
        self.assertIn("learning", summary1)
        sig_count = summary1["learning"]["counts"]["signals"]
        self.assertGreater(sig_count, 0)
        digest1 = summary1["learning"]["state_digest"]
        health = orchestrator.health(self.folder)
        self.assertGreater(health["learning_runs"], 0)
        self.assertNotIn("R01", json.dumps(health))

        messy.prepare(self.incoming, replace=True)
        second = self.run_once()
        self.assertEqual(second["status"], "success")
        summary2 = orchestrator.summary(self.folder)
        self.assertEqual(summary2["learning"]["counts"]["signals"], sig_count)
        self.assertEqual(summary2["learning"]["state_digest"], digest1)

        # 2. Consulting engagement: cutoff 1 emits forecast + divergence; cutoff 2 auto-calibrates it
        eng = Path(self.temp.name) / "eng_north"
        eng.mkdir(parents=True)
        (eng / services.MARKER).write_text(json.dumps({
            "id": "ENG-101", "firm": "ADVISORY", "org": 2, "client": "SVC-NORTH",
            "client_name": "Fictional Services Co.", "title": "Margin review",
            "mapping": "SVC-NORTH", "method": "TPL-MARGIN-DIAGNOSTIC", "client_definition": None,
        }), encoding="utf-8")
        services_sample.prepare(eng / "intake" / "incoming", "SVC-NORTH", ["2026-04-01", "2026-07-01"])
        r1 = orchestrator.run(eng, "SVC-NORTH", "test")
        self.assertEqual(r1["status"], "success", r1)
        learn1 = orchestrator.summary(eng)["learning"]
        self.assertEqual(learn1["counts"]["signals"], 2)
        self.assertEqual(learn1["counts"]["calibrations"], 0)

        services_sample.prepare(eng / "intake" / "incoming", "SVC-NORTH", ["2026-08-01"])
        r2 = orchestrator.run(eng, "SVC-NORTH", "test")
        self.assertEqual(r2["status"], "success", r2)
        learn2 = orchestrator.summary(eng)["learning"]
        self.assertGreaterEqual(learn2["counts"]["calibrations"], 1)
        self.assertEqual(learn2["calibrations"][0]["target_period"], "2026-07")
        self.assertAlmostEqual(learn2["calibrations"][0]["actual_value"], 36.93, places=2)


if __name__ == "__main__":
    unittest.main()
