"""Real, isolated fictional workflows: recovery, retries, access and publication."""

import json
import os
import sqlite3
import subprocess
import sys
import time
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from throughline import automation, autotest, config, database, delivery, history, pipeline, results


class AutomationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="ThroughLine automation ")
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.inbox = self.folder / "inbox"
        delivery.prepare(self.inbox)

    def command(self, *args):
        return subprocess.run([sys.executable, "-m", "throughline", "automate", *args],
                              cwd=database.ROOT, env=dict(os.environ, THROUGHLINE_DATA=str(self.folder)),
                              capture_output=True, text=True, timeout=60)

    def published(self):
        root = self.folder / "history"
        return {f.relative_to(root): f.read_bytes() for f in root.rglob("*") if f.is_file()}

    def test_cli_preflights_every_delivery_then_retries_without_duplicates(self):
        self.assertEqual(automation.summary(self.folder)["runs"], [])
        missing = self.inbox / "2026-10-05" / "events.csv"
        original = missing.read_bytes()
        missing.unlink()
        result = self.command()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("INCOMPLETE", result.stdout)
        self.assertIn("2026-10-05: missing events.csv", result.stdout)
        self.assertFalse((self.folder / history.DB).exists())
        self.assertFalse(missing.exists())
        missing.write_bytes(original)
        result = self.command()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("3 new deliveries", result.stdout)
        before = self.published()
        self.assertIn(Path("index.html"), before)
        self.assertEqual(automation.run(self.folder)["added"], 0)
        self.assertEqual(before, self.published())
        with history.archive(self.folder) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM events").fetchone()[0], 5796)
        self.assertIn("#3", self.command("--status").stdout)
        runs = automation.summary(self.folder)["runs"]
        self.assertEqual([r["status"] for r in runs], ["success", "success", "incomplete"])
        self.assertTrue(all(r["finished_at"] and r["duration_ms"] >= 0 for r in runs))
        with closing(sqlite3.connect(self.folder / automation.DB)) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE automation_runs SET status='success' WHERE id=1")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM automation_runs WHERE id=1")

    def test_a_repeatable_wrong_result_cannot_be_published(self):
        export = results.export

        def wrong_in_both_builds(data, folder):
            if folder.name == "2026-09-28":
                for row in data["intervals"]:
                    if row["scope"] == "R01" and row["stage"] == "first_visit" and row["week"] == "2026-09-21":
                        row["median_hours"] = 0
            export(data, folder)

        with patch.object(results, "export", wrong_in_both_builds):
            failed = automation.run(self.folder)
        self.assertEqual((failed["status"], failed["step"], failed["cutoff"]), ("failed", "verify", "2026-09-28"))
        self.assertFalse(self.published())

    def test_verification_failure_preserves_prior_timeline_and_recovers(self):
        history.ingest(self.folder, "2026-09-21")
        pipeline.historical_reports(self.folder)
        before = self.published()
        build = pipeline.historical_reports

        def damage_staged_copy(folder, verify=False, *, destination):
            if verify:
                (destination / "2026-09-28" / "weekly.csv").write_bytes(b"wrong")
            return build(folder, verify, destination=destination)

        with patch.object(pipeline, "historical_reports", damage_staged_copy):
            failed = automation.run(self.folder)
        self.assertEqual((failed["status"], failed["step"], failed["added"]), ("failed", "verify", 2))
        self.assertEqual(self.published(), before)
        self.assertIsNone(automation.summary(self.folder)["last_success"])

        # A file-system failure after adding the dated folders must leave the old links usable.
        replace_file = Path.replace
        index = self.folder / "history" / "index.html"

        def fail_final_rename(source, target):
            if target == index:
                raise PermissionError("timeline locked")
            return replace_file(source, target)

        with patch.object(Path, "replace", fail_final_rename):
            stopped = automation.run(self.folder)
        self.assertEqual((stopped["status"], stopped["step"]), ("failed", "save"))
        partial = self.published()
        self.assertGreater(len(partial), len(before))
        for path, original in before.items():
            self.assertEqual(partial[path], original)
        recovered = automation.run(self.folder)
        self.assertEqual((recovered["status"], recovered["added"]), ("success", 0))
        self.assertEqual(len(build(self.folder, verify=True)), 3)
        verified = self.published()
        for path in before:
            if path != Path("index.html"):
                self.assertEqual(verified[path], before[path])
        changed = self.inbox / "2026-09-28" / "requests.csv"
        changed.write_bytes(changed.read_bytes().replace(b"W0001", b"W9999"))
        bad = automation.run(self.folder)
        self.assertEqual((bad["status"], bad["step"], bad["cutoff"]), ("failed", "inputs", "2026-09-28"))
        self.assertNotIn("W9999", json.dumps(bad))
        self.assertEqual(automation.summary(self.folder)["last_success"]["id"], recovered["id"])
        self.assertEqual(verified, self.published())

        # Changing only the second layout is valid on first import but not on replay.
        delivery.prepare(self.inbox, layout="standard", replace=True)
        mismatch = automation.run(self.folder)
        self.assertEqual((mismatch["status"], mismatch["step"], mismatch["cutoff"]), ("failed", "load", "2026-09-28"))
        self.assertIn("layout", mismatch["recovery"])
        self.assertEqual(verified, self.published())

    def test_interruption_and_cross_process_exclusion(self):
        with patch.object(delivery, "read", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            automation.run(self.folder)
        with closing(automation.claim(self.folder)):
            blocked = self.command()
            self.assertNotEqual(blocked.returncode, 0)
            self.assertIn("already in progress", blocked.stderr)
            self.assertEqual(automation.summary(self.folder)["runs"][0]["status"], "running")
        runs = automation.summary(self.folder)["runs"]
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0]["status"], "incomplete")
        self.assertIn("interrupted", runs[0]["message"])
        self.assertIsNone(runs[0]["duration_ms"])

    def test_admin_run_and_retry_on_a_private_server(self):
        pipeline.demo(self.folder)
        settings = replace(config.Settings(), data=self.folder, report_dir=self.folder / "issues")
        private = autotest.PrivateServer(settings)
        self.addCleanup(private.close)
        client = autotest.Client(private.url)
        path = "/api/org/automation"

        def sign(name):
            client.sign_in(name, private.logins[name])

        def start():
            status, answer = client.json(path, method="POST")
            self.assertEqual(status, 200, answer)
            return answer["id"]

        def wait_for_run(number):
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                status, data = client.json(path)
                self.assertEqual(status, 200, data)
                latest = data["runs"][0]
                self.assertEqual(latest["id"], number)
                if latest["status"] != "running":
                    return latest
                time.sleep(0.05)
            self.fail("run did not finish")

        self.assertEqual(client.json(path, method="POST")[0], 401)
        for name in (autotest.OPERATOR, autotest.RENTAL, autotest.OTHER_ADMIN, autotest.OTHER_FIRM):
            sign(name)
            for method in ("GET", "POST"):
                self.assertEqual(client.json(path, method=method)[0], 403)
        sign(autotest.ORG_ADMIN)
        self.assertEqual(client.json(path + "?org=ORG-2")[0], 400)
        self.assertEqual(client.json(path, method="POST", body={"folder": ".."})[0], 400)
        self.assertEqual(client.json(path, method="POST", marker=False)[0], 403)
        self.assertFalse((self.folder / automation.DB).exists())

        # A broken input must appear in the admin view without copying its contents.
        manifest = self.inbox / "2026-09-28" / "manifest.json"
        original = manifest.read_bytes()
        manifest.write_text('{"unexpected":"do not log source values"}', encoding="utf-8")
        failed = wait_for_run(start())
        self.assertEqual(failed["status"], "failed")
        self.assertTrue(failed["recovery"])
        self.assertNotIn("do not log", json.dumps(failed))
        manifest.write_bytes(original)
        number = start()
        self.assertEqual(client.json(path, method="POST")[0], 409)
        self.assertEqual(wait_for_run(number)["status"], "success")
        private.restart()
        sign(autotest.ORG_ADMIN)
        data = client.json(path)[1]
        self.assertEqual(data["last_success"]["cutoff"], "2026-10-05")
        self.assertEqual([(r["actor"], r["status"]) for r in data["runs"]],
                         [(autotest.ORG_ADMIN, "success"), (autotest.ORG_ADMIN, "failed")])
        row = client.json("/api/review?scope=R01&as_of=2026-10-05")[1]["rows"][0]
        self.assertEqual(row["median_h"], 37.93)
