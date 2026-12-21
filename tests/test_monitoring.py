"""Phase 2: KPI monitoring and alert management on the pinned fictional history.

Each test works in its own disposable copy of a folder built by the real Phase 1 workflow,
so the data people use is never touched. Known answers come from synthetic/expected-results.md.
"""

import copy
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import unittest
from contextlib import closing
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from throughline import alerts, automation, autotest, config, database, delivery, history, monitoring, pipeline, results

ACTIVE_KEYS = {
    "maintenance.first_visit|R01|repair|problem",
    "maintenance.first_visit|R02|repair|missing",
    "maintenance.first_visit|A01|common repair|withheld",
    "monthly.collection|R02||missing",
    "monthly.satisfaction|R02||withheld",
    "monthly.make_ready|R01||problem",
}
EVERY = ["R01", "R02", "A01", "C01", "M01-U", "M01-A"]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest() if Path(path).is_file() else None


class Base(unittest.TestCase):
    """One real Phase 1 run, copied for every test."""

    @classmethod
    def setUpClass(cls):
        cls._base = TemporaryDirectory(prefix="ThroughLine monitoring base ")
        cls.base = Path(cls._base.name) / "org"
        delivery.prepare(cls.base / "inbox")
        done = automation.run(cls.base, "Test")
        assert done["status"] == "success", done
        with history.archive(cls.base) as db, history.as_of(db, alerts.KNOWN_CUTOFF) as dated:
            cls.snap = results.snapshot(dated)

    @classmethod
    def tearDownClass(cls):
        cls._base.cleanup()

    def setUp(self):
        temp = TemporaryDirectory(prefix="ThroughLine monitoring ")
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "org"
        shutil.copytree(self.base, self.folder, symlinks=True)
        self.rules = monitoring.effective(monitoring.load_rules(), {})

    def run_monitoring(self, actor="Test"):
        return alerts.run(self.folder, actor)

    def findings(self, snap=None):
        return {f["key"]: f for f in monitoring.evaluate(snap or self.snap, self.rules)}

    def alert(self, key):
        with closing(alerts.reader(self.folder)) as db:
            return dict(db.execute("SELECT * FROM alerts WHERE key=?", (key,)).fetchone())


class DetectionTests(Base):
    # 1. Correct detection, with the founder's acceptance figures.
    def test_worked_answers_are_detected(self):
        found = self.findings()
        r01 = found["maintenance.first_visit|R01|repair|problem"]
        self.assertEqual(r01["title"], "Sustained increase in first-visit wait")
        counts = r01["evidence"]["counts"]
        self.assertEqual((counts["recent"]["open"], counts["recent"]["requests"]), (32, 75))
        self.assertEqual((counts["earlier"]["open"], counts["earlier"]["requests"]), (22, 67))
        self.assertEqual([p["value"] for p in r01["evidence"]["series"]][-4:], [41.83, 44.28, 41.54, 37.93])
        self.assertIn("32 of 75", " ".join(s["value"] for s in r01["evidence"]["supporting"]))
        r02 = found["maintenance.first_visit|R02|repair|missing"]
        self.assertIn("insufficient reporting coverage", r02["title"])
        self.assertIn("7 of 8", r02["title"])
        july = next(p for p in found["monthly.collection|R02||missing"]["evidence"]["series"] if p["period"] == "2026-07")
        self.assertIsNone(july["value"])  # unknown, never zero
        self.assertEqual(july["status"], "unknown")
        a01 = found["maintenance.first_visit|A01|common repair|withheld"]
        self.assertIn("4 of 8", a01["title"])
        self.assertIsNone(a01["evidence"]["baseline"])  # the comparison is held
        self.assertIsNone(alerts.known_answers([(alerts.KNOWN_CUTOFF, self.snap)]))

    def test_every_alert_explains_itself(self):
        for f in self.findings().values():
            if f["kind"] not in monitoring.ALERT_KINDS:
                continue
            e = f["evidence"]
            for field in ("what", "where", "when", "calculation", "source", "completeness", "why", "review_next"):
                self.assertTrue(e[field], (f["key"], field))
            self.assertTrue(e["hypotheses"] and e["steps"] and e["limitations"], f["key"])
            self.assertIn("change", e)
            self.assertIn(e["rule"]["version"], monitoring.load_rules()["version"])

    # 2. False-positive prevention and 10. no-alert situations.
    def test_normal_control_produces_no_alert(self):
        found = self.findings()
        occupancy = found["monthly.occupancy|R01||no_action"]
        self.assertEqual(occupancy["kind"], "no_action")
        for scope in ("C01", "M01-U", "M01-A"):
            self.assertFalse([k for k, f in found.items() if f["scope"] == scope and f["kind"] in monitoring.ALERT_KINDS])
        # A control: the recent weeks look like the earlier weeks, so nothing is raised for R01.
        snap = copy.deepcopy(self.snap)
        weeks = monitoring.calendar(snap["batch"])
        early = {r["week"]: r["median_hours"] for r in snap["intervals"]
                 if r["scope"] == "R01" and r["stage"] == "first_visit" and r["urgency"] == "routine"
                 and r["work_type"] == "repair" and r["week"] in weeks[-8:-4]}
        for r in snap["intervals"]:
            if (r["scope"], r["stage"], r["urgency"], r["work_type"]) == ("R01", "first_visit", "routine", "repair") \
                    and r["week"] in weeks[-4:]:
                r["median_hours"] = early[weeks[weeks.index(r["week"]) - 4]]
        control = self.findings(snap)
        self.assertIn("maintenance.first_visit|R01|repair|no_action", control)
        self.assertNotIn("maintenance.first_visit|R01|repair|problem", control)
        # One week above the earlier range but the others overlapping is still not sustained.
        snap2 = copy.deepcopy(snap)
        for r in snap2["intervals"]:
            if (r["scope"], r["stage"], r["urgency"], r["work_type"], r["week"]) == \
                    ("R01", "first_visit", "routine", "repair", weeks[-1]):
                r["median_hours"] = 60.0
        self.assertIn("maintenance.first_visit|R01|repair|no_action", self.findings(snap2))

    # 3. Missing, stale and conflicting data.
    def test_conflicting_and_stale_records_hold_every_comparison(self):
        snap = copy.deepcopy(self.snap)
        row = next(r for r in snap["weekly"] if r["scope"] == "R01")
        row["requests"] += 1  # new no longer equals closed + open + canceled
        found = self.findings(snap)
        check = found["data.maintenance|R01||missing"]
        self.assertIn("conflicting totals", check["title"])
        self.assertEqual(found["maintenance.first_visit|R01|repair|held"]["kind"], "held")
        self.assertNotIn("maintenance.first_visit|R01|repair|problem", found)

        stale = copy.deepcopy(self.snap)
        last = max(r["month"] for r in stale["monthly"] if r["scope"] == "R02")
        stale["monthly"] = [r for r in stale["monthly"] if not (r["scope"] == "R02" and r["month"] == last)]
        found = self.findings(stale)
        self.assertIn("records are stale", found["data.monthly|R02||missing"]["title"])
        self.assertTrue(all(f["kind"] == "held" for k, f in found.items()
                            if f["scope"] == "R02" and f["rule"].startswith("monthly.")))

        occupied = copy.deepcopy(self.snap)
        month = next(r for r in occupied["monthly"] if r["scope"] == "R01" and r["stock"] is not None)
        month["occupied"] += 3
        self.assertIn("conflicting totals", self.findings(occupied)["data.monthly|R01||missing"]["title"])

    # 4. Insufficient history and small groups.
    def test_insufficient_history_and_small_groups(self):
        snap = copy.deepcopy(self.snap)
        weeks = monitoring.calendar(snap["batch"])
        snap["batch"]["first_week"] = weeks[-5]  # only five weeks of history
        found = self.findings(snap)
        r01 = found["maintenance.first_visit|R01|repair|missing"]
        self.assertIn("5 of 8", r01["title"] + r01["evidence"]["what"] + r01["evidence"]["completeness"])
        a01 = self.findings()["maintenance.first_visit|A01|common repair|withheld"]
        reasons = [p.get("reason", "") for p in a01["evidence"]["series"] if p["status"] != "known"]
        self.assertTrue(any("fewer than 5" in r for r in reasons), reasons)
        self.assertTrue(all(p["value"] is None for p in a01["evidence"]["series"] if p["status"] != "known"))

    def test_findings_are_deterministic(self):
        first = [(f["key"], monitoring.digest(f)) for f in monitoring.evaluate(self.snap, self.rules)]
        second = [(f["key"], monitoring.digest(f)) for f in monitoring.evaluate(copy.deepcopy(self.snap), self.rules)]
        self.assertEqual(first, second)


class LifecycleTests(Base):
    # 5. Duplicate prevention across repeated runs.
    def test_repeated_runs_add_no_duplicates(self):
        first = self.run_monitoring()
        self.assertEqual(first["status"], "success", first["message"])
        self.assertEqual([b["status"] for b in first["backtests"]], ["pass"] * 3)
        self.assertEqual(first["new_alerts"], 6)
        found = alerts.overview(self.folder, EVERY)
        self.assertEqual({a["key"] for a in found["alerts"]}, ACTIVE_KEYS)
        before = alerts.decision_state(alerts.reader(self.folder))
        again = self.run_monitoring()
        self.assertEqual((again["status"], again["new_alerts"], again["evidence"], again["reopened"]), ("success", 0, 0, 0))
        self.assertEqual(before, alerts.decision_state(alerts.reader(self.folder)))
        make_ready = self.alert("monthly.make_ready|R01||problem")
        self.assertEqual((make_ready["present"], make_ready["last_cutoff"], make_ready["checked_cutoff"]),
                         (0, "2026-09-28", "2026-10-05"))
        events = [e["action"] for e in alerts.detail(self.folder, make_ready["id"], EVERY)["events"]]
        self.assertIn("not_detected", events)

    # 6. Resolution and recurrence; resolving is not proof of improvement.
    def test_resolution_reopens_on_a_later_detection(self):
        self.run_monitoring()
        r01 = self.alert("maintenance.first_visit|R01|repair|problem")
        with self.assertRaises(ValueError):
            alerts.transition(self.folder, r01["id"], "resolved", "org1.admin", "ok", "explained")
        with self.assertRaises(ValueError):
            alerts.transition(self.folder, r01["id"], "reopened", "org1.admin", "Reopen it")  # not allowed from new
        alerts.transition(self.folder, r01["id"], "acknowledged", "org1.admin", "")
        alerts.transition(self.folder, r01["id"], "resolved", "org1.admin", "Scheduling change planned", "action_planned")
        done = alerts.detail(self.folder, r01["id"], EVERY)["alert"]
        self.assertEqual((done["status"], done["resolved_cutoff"]), ("resolved", "2026-10-05"))
        self.assertIn("does not show that the outcome improved", done["outcome"])
        # Re-running the same cutoffs does not reopen it.
        self.assertEqual(self.run_monitoring()["reopened"], 0)
        # A new reporting week can reopen an alert. Move the fictional weekly cohorts too:
        # a different label on the same cutoff is not a new observation.
        def later(weeks):
            snap = copy.deepcopy(self.snap)
            for row in [snap["batch"], *snap["weekly"], *snap["intervals"], *snap["periods"]]:
                for key in ("first_week", "stop_exclusive", "week", "cutoff", "start_week"):
                    if key in row:
                        day = date.fromisoformat(row[key][:10]) + timedelta(weeks=weeks)
                        row[key] = day.isoformat() + row[key][10:]
            return snap

        with closing(alerts.connect(self.folder)) as db:
            db.execute("BEGIN IMMEDIATE")
            with self.assertRaisesRegex(ValueError, "reporting cutoff"):
                alerts.record(db, "2026-10-12", monitoring.fingerprint(self.rules),
                              monitoring.evaluate(self.snap, self.rules), None, alerts._now())
            counts = alerts.record(db, "2026-10-12", monitoring.fingerprint(self.rules),
                                   monitoring.evaluate(later(1), self.rules), None, alerts._now())
            db.execute("COMMIT")
        self.assertEqual(counts["reopened"], 1)
        again = alerts.detail(self.folder, r01["id"], EVERY)
        self.assertEqual((again["alert"]["status"], again["alert"]["reopened"]), ("reopened", 1))
        self.assertEqual(again["events"][-1]["action"], "reopened")
        # A condition no longer detected at a later cutoff is an observation, not proof.
        satisfaction = self.alert("monthly.satisfaction|R02||withheld")
        alerts.transition(self.folder, satisfaction["id"], "resolved", "org1.admin", "Survey gap explained", "data_gap")
        fixed = later(2)
        for row in fixed["monthly"]:
            if row["scope"] == "R02" and row["survey_status"] == "withheld":
                row.update(survey_status="known", satisfaction=4.0, responses=20, invitations=50, score_sum=80, response_pct=40)
        with closing(alerts.connect(self.folder)) as db:
            db.execute("BEGIN IMMEDIATE")
            alerts.record(db, "2026-10-19", monitoring.fingerprint(self.rules), monitoring.evaluate(fixed, self.rules),
                          None, alerts._now())
            db.execute("COMMIT")
        note = alerts.detail(self.folder, satisfaction["id"], EVERY)["alert"]["outcome"]
        self.assertIn("not proof that the outcome improved", note)

    # 9. Preservation of previous verified results.
    def test_evidence_and_audit_history_cannot_be_rewritten(self):
        self.run_monitoring()
        r01 = self.alert("maintenance.first_visit|R01|repair|problem")
        alerts.add_note(self.folder, r01["id"], "Checked the scheduling notes.", "org1.admin")
        alerts.save_setting(self.folder, "monthly.turnover", {"enabled": True}, "org1.admin")
        with closing(sqlite3.connect(self.folder / alerts.ALERTS)) as db:
            for sql in ("UPDATE evidence SET body='{}'", "DELETE FROM evidence", "UPDATE alert_events SET note='x'",
                        "DELETE FROM alert_events", "DELETE FROM alerts", "UPDATE checks SET kind='no_action'",
                        "DELETE FROM evaluations", "UPDATE rule_changes SET actor='x'",
                        "UPDATE rule_versions SET rules='{}'", "DELETE FROM rule_versions",
                        "UPDATE check_evidence SET body='{}'", "DELETE FROM check_evidence"):
                with self.assertRaises(sqlite3.IntegrityError, msg=sql):
                    db.execute(sql)
        with closing(sqlite3.connect(self.folder / alerts.RUNS)) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE monitoring_runs SET status='failed'")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM monitoring_backtests")

    def test_a_settings_change_keeps_earlier_evidence(self):
        self.run_monitoring()
        rows = lambda: {(r[0], r[1], r[2]): r[3] for r in sqlite3.connect(self.folder / alerts.ALERTS).execute(  # noqa: E731
            "SELECT alert_id, cutoff, settings, digest FROM evidence")}
        before = rows()
        with self.assertRaises(ValueError):
            alerts.save_setting(self.folder, "monthly.make_ready", {"params": {"margin": 99}}, "org1.admin")
        with self.assertRaises(ValueError):
            alerts.save_setting(self.folder, "monthly.make_ready", {"unit": "weeks"}, "org1.admin")
        alerts.save_setting(self.folder, "monthly.make_ready", {"params": {"margin": 6}}, "org1.admin")
        done = self.run_monitoring()
        self.assertEqual(done["status"], "success", done["message"])
        after = rows()
        self.assertTrue(all(after[k] == v for k, v in before.items()))
        self.assertGreater(len(after), len(before))
        make_ready = self.alert("monthly.make_ready|R01||problem")
        self.assertEqual(make_ready["present"], 0)  # not raised under the new setting; history kept
        changes = alerts.reader(self.folder).execute("SELECT actor, after FROM rule_changes").fetchall()
        self.assertEqual([tuple(c) for c in changes], [("org1.admin", '{"params": {"margin": 6}}')])

    def test_a_disabled_rule_raises_nothing_new(self):
        alerts.save_setting(self.folder, "monthly.make_ready", {"enabled": False}, "org1.admin")
        self.run_monitoring()
        self.assertNotIn("monthly.make_ready|R01||problem", {a["key"] for a in alerts.overview(self.folder, EVERY)["alerts"]})


class GateAndRecoveryTests(Base):
    # The standing automation rule: a failed backtest prevents the live run.
    def test_failed_backtest_prevents_live_execution(self):
        report = self.folder / "history" / "2026-09-28" / "metrics.json"
        data = json.loads(report.read_text(encoding="utf-8"))
        data["intervals"][0]["median_hours"] = 1.0  # a verified report no longer matches its history
        report.write_text(json.dumps(data), encoding="utf-8")
        done = self.run_monitoring()
        self.assertEqual(done["status"], "failed")
        self.assertEqual(done["step"], "backtest")
        self.assertEqual([(b["attempt"], b["status"]) for b in done["backtests"]], [(1, "fail")])
        self.assertIn("The live run did not run", done["message"])
        self.assertFalse((self.folder / alerts.ALERTS).exists())

    def test_changed_code_output_is_stopped_by_backtest_2(self):
        self.run_monitoring()
        before = digest(self.folder / alerts.ALERTS)
        original = monitoring.evaluate

        def drifted(snap, rules):
            found = original(snap, rules)
            for f in found:
                if f["kind"] == "problem":
                    f["evidence"]["what"] += " (reworded)"
            return found
        with patch.object(monitoring, "evaluate", drifted):
            done = self.run_monitoring()
        self.assertEqual(done["status"], "failed")
        failed = [b for b in done["backtests"] if b["status"] == "fail"]
        self.assertEqual(failed[0]["attempt"], 2)  # the saved copy would rewrite recorded evidence
        self.assertIn("evidence recorded earlier would change", failed[0]["message"])
        self.assertEqual(digest(self.folder / alerts.ALERTS), before)

    # 8. Interrupted processing and safe recovery.
    def test_interrupted_live_run_changes_nothing_and_a_retry_recovers(self):
        self.run_monitoring()
        r01 = self.alert("maintenance.first_visit|R01|repair|problem")
        alerts.transition(self.folder, r01["id"], "acknowledged", "org1.admin")
        before = digest(self.folder / alerts.ALERTS)
        real, calls = alerts.record, []

        def crash(db, day, *args):
            calls.append(day)
            if len(calls) == 11:  # the live run, part-way through its cutoffs (backtests use 9 calls)
                raise RuntimeError("power cut")
            return real(db, day, *args)
        with patch.object(alerts, "record", crash):
            done = self.run_monitoring()
        self.assertEqual(done["status"], "failed")
        self.assertEqual(done["step"], "record")
        self.assertEqual(digest(self.folder / alerts.ALERTS), before)
        retry = self.run_monitoring()
        self.assertEqual(retry["status"], "success", retry["message"])
        self.assertEqual(self.alert(r01["key"])["status"], "acknowledged")
        measures = alerts.work_measures(self.folder)
        self.assertEqual(measures["recoveries"], 1)
        self.assertIsNotNone(measures["median_recovery_seconds"])

    def test_an_orphaned_run_is_marked_incomplete_and_runs_exclude_each_other(self):
        run_id = alerts._open_run(self.folder, "Test")
        runs = alerts.summary(self.folder)["runs"]
        self.assertEqual((runs[0]["id"], runs[0]["status"]), (run_id, "incomplete"))
        self.assertIn("interrupted", runs[0]["message"])
        with closing(automation.claim(self.folder)):
            with self.assertRaises(alerts.Busy):
                self.run_monitoring()

    def test_no_verified_reports_means_no_alerts(self):
        empty = self.folder.parent / "empty"
        empty.mkdir()
        done = alerts.run(empty, "Test")
        self.assertEqual(done["status"], "failed")
        self.assertFalse((empty / alerts.ALERTS).exists())

    def test_failed_monitoring_after_successful_reporting_keeps_both_states(self):
        """Phase 2.5, stage 5: reporting succeeds, monitoring breaks; reports stay published, alerts unchanged."""
        self.run_monitoring()
        reports = automation._files(self.folder / "history")
        before = digest(self.folder / alerts.ALERTS)
        with patch.object(monitoring, "evaluate", side_effect=RuntimeError("engine fault")):
            done = automation.run(self.folder, "Test", monitor=True)
        self.assertEqual(done["status"], "success")
        self.assertEqual(done["monitoring"]["status"], "failed")
        self.assertNotIn("engine fault", done["monitoring"]["message"])  # no internals in the admin's message
        self.assertEqual(automation._files(self.folder / "history"), reports)
        self.assertEqual(digest(self.folder / alerts.ALERTS), before)
        retry = self.run_monitoring()
        self.assertEqual((retry["status"], retry["new_alerts"], retry["evidence"]), ("success", 0, 0))

    def test_reporting_run_chains_monitoring_and_cli(self):
        fresh = self.folder.parent / "fresh"
        delivery.prepare(fresh / "inbox")
        done = automation.run(fresh, "Test", monitor=True)
        self.assertEqual(done["status"], "success")
        self.assertEqual(done["monitoring"]["status"], "success")
        self.assertIn("after reporting run", done["monitoring"]["actor"])
        env = dict(os.environ, THROUGHLINE_DATA=str(fresh))
        cli = subprocess.run([sys.executable, "-m", "throughline", "monitor"], cwd=database.ROOT, env=env,
                             capture_output=True, text=True, timeout=120)
        self.assertEqual(cli.returncode, 0, cli.stdout + cli.stderr)
        self.assertIn("0 new alerts", cli.stdout)
        status = subprocess.run([sys.executable, "-m", "throughline", "monitor", "--status"], cwd=database.ROOT, env=env,
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(status.returncode, 0, status.stdout + status.stderr)
        self.assertIn("Sustained increase in first-visit wait", status.stdout)


class AutotestTests(unittest.TestCase):
    def test_autotest_reports_broken_monitoring(self):
        """A deliberately broken engine must appear as a failed auto-test check, not a pass."""
        name, _, check = autotest.monitoring_check(config.load())
        with patch.object(alerts, "known_answers", lambda snapshots: "R01 was not detected"):
            status, summary, _ = check()
        self.assertEqual(status, "fail", summary)
        self.assertIn("monitoring", summary)


class ServerAccessTests(Base):
    """7. Organization and employee restrictions, enforced by the server; acknowledgment survives a restart."""

    def setUp(self):
        super().setUp()
        pipeline.demo(self.folder)
        self.run_monitoring()
        settings = replace(config.load(), data=self.folder, report_dir=self.folder.parent / "issues",
                           verify_on_start=False, autotest_minutes=0)
        self.server = autotest.PrivateServer(settings)
        self.addCleanup(self.server.close)

    def client(self, username):
        c = autotest.Client(self.server.url)
        c.sign_in(username, self.server.logins[username])
        return c

    def test_alert_permissions_and_restart(self):
        admin = self.client("org1.admin")
        status, body = admin.json("/api/alerts")
        self.assertEqual((status, body["total"]), (200, 6))
        r01 = next(a for a in body["alerts"] if a["key"] == "maintenance.first_visit|R01|repair|problem")
        a01 = next(a for a in body["alerts"] if a["scope"] == "A01")
        self.assertEqual(admin.json("/api/alerts?priority=high")[1]["alerts"][0]["id"], r01["id"])
        self.assertEqual(admin.json("/api/alerts?q=collection")[1]["alerts"][0]["kpi"], "collection")
        self.assertEqual(admin.json("/api/alerts?sort=wrong")[0], 400)
        self.assertEqual(admin.json("/api/alerts?from=2026-01-01")[0], 400)
        status, done = admin.json("/api/alerts/status", method="POST",
                                  body={"id": r01["id"], "status": "acknowledged", "note": "Seen"})
        self.assertEqual((status, done["alert"]["status"]), (200, "acknowledged"))
        self.assertEqual(admin.json("/api/alerts/status", method="POST",
                                    body={"id": r01["id"], "status": "resolved", "note": "x"})[0], 400)

        rentals = self.client("org1.rentals")
        status, mine = rentals.json("/api/alerts")
        self.assertEqual({a["scope"] for a in mine["alerts"]}, {"R01", "R02"})
        self.assertEqual(rentals.json(f"/api/alerts/detail?id={r01['id']}")[0], 200)
        self.assertEqual(rentals.json(f"/api/alerts/detail?id={a01['id']}")[0], 403)
        self.assertEqual(rentals.json("/api/alerts?scope=A01")[0], 403)
        self.assertEqual(rentals.json("/api/alerts/status", method="POST", body={"id": r01["id"], "status": "under_review"})[0], 403)
        self.assertEqual(rentals.json("/api/alerts/rules")[0], 403)
        self.assertEqual(rentals.json("/api/alerts/runs", method="POST")[0], 403)

        operator = self.client("operator")
        self.assertEqual(operator.json("/api/alerts")[0], 403)
        self.assertEqual(operator.json(f"/api/alerts/detail?id={r01['id']}")[0], 403)
        status, health = operator.json("/api/admin/monitoring")
        self.assertEqual(status, 200)
        text = json.dumps(health)
        for secret in ("first-visit", "R01", "Sustained", "collection"):
            self.assertNotIn(secret, text)
        self.assertEqual(admin.json("/api/admin/monitoring")[0], 403)

        for outsider in ("org2.admin", "org2.leasing"):
            other = self.client(outsider)
            status, theirs = other.json("/api/alerts")
            self.assertEqual((status, theirs["total"]), (200, 0))
            self.assertIn(other.json(f"/api/alerts/detail?id={r01['id']}")[0], (403, 404))
            self.assertNotEqual(other.json("/api/alerts/status", method="POST",
                                           body={"id": r01["id"], "status": "under_review"})[0], 200)
        signed_out = autotest.Client(self.server.url)
        self.assertEqual(signed_out.json("/api/alerts")[0], 401)
        self.assertEqual(admin.call("/api/alerts/note", method="POST", body={"id": r01["id"], "note": "hello"},
                                    marker=False)[0], 403)

        self.server.restart()
        admin = self.client("org1.admin")
        self.assertEqual(admin.json(f"/api/alerts/detail?id={r01['id']}")[1]["alert"]["status"], "acknowledged")

    def test_admin_runs_monitoring_and_adjusts_rules(self):
        admin = self.client("org1.admin")
        status, body = admin.json("/api/alerts/rules")
        self.assertEqual((status, len(body["rules"])), (200, 10))
        status, saved = admin.json("/api/alerts/rules", method="PUT",
                                   body={"rule": "monthly.turnover", "setting": {"params": {"margin": 500}}})
        self.assertEqual(status, 400)
        status, saved = admin.json("/api/alerts/rules", method="PUT",
                                   body={"rule": "monthly.turnover", "setting": {"priority": {"problem": "high"}}})
        self.assertEqual((status, saved["changes"][0]["actor"]), (200, "org1.admin"))
        status, started = admin.json("/api/alerts/runs", method="POST")
        self.assertEqual(status, 200)
        for _ in range(200):
            runs = admin.json("/api/alerts/runs")[1]
            if runs["runs"][0]["status"] != "running":
                break
            import time
            time.sleep(0.1)
        self.assertEqual(runs["runs"][0]["id"], started["id"])
        self.assertEqual(runs["runs"][0]["status"], "success", runs["runs"][0]["message"])
        self.assertEqual(runs["measures"]["successful_runs"], 2)


if __name__ == "__main__":
    unittest.main()
