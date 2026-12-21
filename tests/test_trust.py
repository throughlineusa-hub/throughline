"""Traceability, independent controls, changing permissions and safe failures."""

import copy
import json
import os
import sqlite3
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
from unittest.mock import patch

from throughline import accounts, alerts, autotest, config, database, delivery, history, monitoring
from throughline import pipeline, results, server, validation, verification


class IndependentAnswers(unittest.TestCase):
    def test_additional_cases(self):
        self.assertEqual(validation.check_calculations(), 40)
        scores, errors = validation.score()
        self.assertEqual(errors, [])
        self.assertEqual(dict(scores), dict(cases=54, detected=12, correct_quiet=22, missing=11, withheld=9))

    def test_named_business_scenarios(self):
        rows, totals = validation.catalog()
        self.assertEqual(totals["defect"], 0, [r for r in rows if r["verdict"] == "defect"])
        categories = {r["category"] for r in rows}
        for needed in ("Normal operating conditions", "Genuine operational deterioration", "Gradual deterioration",
                       "Temporary fluctuation", "Improving performance", "Seasonal variation", "Small sample sizes",
                       "Missing and inconsistent records", "Extreme values", "Zero denominators", "Threshold boundaries",
                       "Conflicting indicators", "Previously resolved problems recurring",
                       "Completed work faster while unfinished work grows"):
            self.assertIn(needed, categories)
        self.assertEqual({k: totals[k] for k in ("cases", "detected", "missed", "false_alarm", "correct_quiet", "held")},
                         dict(cases=31, detected=14, missed=0, false_alarm=0, correct_quiet=12, held=5))
        # The founder approved four rule changes on December 21, 2026, then allowed one better month in a slow
        # slide the same day. These cases were limitations before those decisions.
        fixed = {r["name"]: r["verdict"] for r in rows}
        for name in ("Every August dips", "Faster closures while open work grows (open work)",
                     "Occupancy slides too slowly to notice", "One extreme month hides a doubling",
                     "A slide interrupted by one better month", "Bouncing month to month",
                     "A swing back is not a small bump"):
            self.assertEqual(fixed[name], "agrees", name)
        self.assertEqual([r["name"] for r in rows if r["verdict"] == "rule limitation"], [])

    def test_suppression_covers_related_values_and_verification(self):
        with closing(sqlite3.connect(":memory:")) as db:
            validation.example(db)
            db.execute("DELETE FROM events WHERE request='1' AND step='visited'")
            db.execute("""UPDATE monthly SET responses=4,score_sum=19,expiring=4,renewed=3,signed=4,
                          made_ready=4,rent_due_cents=0,rent_collected_cents=0""")
            data = results.snapshot(db)
        self.assertIsNone(data["weekly"][0]["missing_visit"])
        for r in data["intervals"]:
            if r["stage"] in ("first_visit", "after_visit"):
                self.assertEqual(r["status"], "withheld")
                for k in ("known", "missing", "median_hours", "p90_hours"):
                    self.assertIsNone(r[k])
        for k in ("score_sum", "responses", "invitations", "response_pct", "satisfaction", "signed", "made_ready",
                  "renewed", "expiring", "days_to_lease", "days_to_ready", "renewal_pct", "collection_pct"):
            self.assertIsNone(data["monthly"][0][k], k)
        proof = verification.explain(data, {"layout": "standard"}, "monthly", {"period": "2026-01"})
        labels = {r[0]: r[2] for r in proof["rows"]}
        self.assertEqual((labels["Collection"], labels["Survey response"]), ("Unknown", "Withheld"))

    def test_monitoring_holds_gaps_and_conflicts(self):
        with closing(sqlite3.connect(":memory:")) as db:
            snap = validation.example(db)
        rules = monitoring.effective(monitoring.load_rules(), {})
        for fault in ("duplicate", "empty", "weekly", "eligibility", "missing", "interval"):
            broken = copy.deepcopy(snap)
            if fault == "duplicate":
                broken["monthly"] *= 2
            if fault == "empty":
                broken["monthly"].clear()
            if fault == "weekly":
                broken["weekly"].clear()
            if fault == "eligibility":
                broken["intervals"][0].update(eligible=11, known=11)
            if fault == "missing":
                broken["intervals"].pop()
            if fault == "interval":
                broken["intervals"] *= 2
            findings = monitoring.evaluate(broken, rules)
            checks = [r for r in findings if not r["rule"].startswith("data.")]
            self.assertEqual([r["kind"] for r in checks], ["held"] * 10, fault)
        snap["monthly"][0].update(collection_pct=None, rent_due_cents=None, rent_collected_cents=None)
        found = monitoring.evaluate(snap, rules)
        self.assertIn("monthly.collection|X||missing", [f["key"] for f in found])


class TrustWorkspace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        pipeline.demo(cls.folder)
        delivery.prepare(cls.folder / "inbox")
        for day in delivery.cutoffs():
            history.ingest(cls.folder, day)
        cls.unpublished = server.Workspace(cls.folder).cutoffs()
        pipeline.historical_reports(cls.folder)
        cls.watch = alerts.run(cls.folder)
        cls.private = autotest.PrivateServer(replace(config.Settings(), data=cls.folder, report_dir=cls.folder / "issues"))
        cls.addClassCleanup(cls.private.close)

    def client(self, name):
        c = autotest.Client(self.private.url)
        c.sign_in(name, self.private.logins[name])
        return c

    def test_review_matches_original_sql_for_every_cutoff(self):
        self.assertEqual(self.unpublished, [])
        query = (database.SQL / "review.sql").read_text(encoding="utf-8")
        with history.archive(self.folder) as db:
            for day in delivery.cutoffs():
                with history.as_of(db, day) as dated:
                    data = results.snapshot(dated)
                    for scope in ("R01", "R02", "A01"):
                        expected = [dict(r) for r in dated.execute(query, {"scope": scope})]
                        self.assertEqual(verification.review(data, scope)["rows"], expected)

    def test_all_checks_replay_and_do_not_cross_scopes(self):
        self.assertEqual(self.watch["status"], "success", self.watch["message"])
        admin = self.client("org1.admin")
        checks = [r for h in admin.json("/api/alerts")[1]["history"] for r in h["findings"]]
        self.assertEqual(len(checks), 108)
        for r in checks:
            url = "/api/verify?" + urlencode(dict(view="check", as_of=r["cutoff"], scope=r["scope"],
                                                   settings=r["settings"], key=r["key"]))
            status, record = admin.json(url)
            self.assertEqual(status, 200, (r, record))
            self.assertTrue(record["replayed"])
            self.assertEqual(record["scope"], r["scope"])
        worker = self.client("org1.association")
        hidden = next(r for r in checks if r["scope"] == "R01")
        url = "/api/verify?" + urlencode(dict(view="check", as_of=hidden["cutoff"], scope="A01",
                                               settings=hidden["settings"], key=hidden["key"]))
        self.assertEqual(worker.json(url)[0], 404)
        for c in (worker, self.client("operator"), self.client("org2.leasing"), self.client("org2.admin")):
            self.assertEqual(c.json("/api/verify?scope=R01&view=review")[0], 403)
        self.assertEqual(autotest.Client(self.private.url).json(url)[0], 401)

    def test_saved_settings_survive_change_and_reversion(self):
        base = alerts.overview(self.folder, ["R01"])
        fp = base["settings"]
        try:
            alerts.save_setting(self.folder, "monthly.occupancy", {"enabled": False}, "org1.admin")
            self.assertEqual(alerts.run(self.folder)["status"], "success")
            self.assertNotEqual(alerts.overview(self.folder, ["R01"])["settings"], fp)
            key = "monthly.occupancy|R01||no_action"
            old = alerts.proof(self.folder, "R01", "2026-10-05", fp, key)
            self.assertEqual(old["body"]["rule"]["params"]["margin"], 1.5)
        finally:
            alerts.save_setting(self.folder, "monthly.occupancy", {}, "org1.admin")
            retry = alerts.run(self.folder)
        self.assertEqual((retry["status"], retry["evidence"]), ("success", 0))
        self.assertEqual(alerts.overview(self.folder, ["R01"])["checks"], base["checks"])

    def test_edited_report_invalidates_warm_cache_and_blocks_monitoring(self):
        client = self.client("org1.admin")
        url = "/api/verify?scope=R01&view=review&as_of=2026-09-28"
        self.assertEqual(client.json(url)[0], 200)
        path = self.folder / "history/2026-09-28/monthly.csv"
        before, attrs = path.read_bytes(), path.stat()
        store = self.folder / alerts.ALERTS
        saved = store.read_bytes()
        try:
            path.write_bytes(b"!" + before[1:])
            os.utime(path, ns=(attrs.st_atime_ns, attrs.st_mtime_ns))
            for endpoint in (url, "/api/snapshot?as_of=2026-09-28", "/api/alerts"):
                code, body = client.json(endpoint)
                self.assertEqual(code, 409)
                self.assertNotIn(str(self.folder), json.dumps(body))
            result = alerts.run(self.folder)
            self.assertEqual((result["status"], result["backtests"][0]["status"]), ("failed", "fail"))
            self.assertEqual(store.read_bytes(), saved)
        finally:
            path.write_bytes(before)
        self.assertEqual(client.json(url)[0], 200)

    def test_permissions_rechecked_and_reset_outside_server_expires_session(self):
        user = "org1.rentals"
        c = self.client(user)
        store = accounts.Store(self.private.settings.accounts)
        worker = c.json("/api/me")[1]
        path = "/api/verify?scope=R01&view=review"
        self.assertEqual(c.json(path)[0], 200)
        try:
            store.set_assignments("test", worker["id"], ["R02"])
            self.assertEqual(c.json(path)[0], 403)
            store.set_disabled("test", worker["id"], True)
            store.set_disabled("test", worker["id"], False)
            self.assertEqual(c.json("/api/me")[0], 401)
            c = self.client(user)
            made = store.reset_sign_in("command line", worker["id"])
            self.assertEqual(c.json("/api/me")[0], 401)
            store.change_password(worker["id"], made["temporary_password"], self.private.logins[user])
        finally:
            store.set_assignments("test", worker["id"], worker["scopes"])

    def test_malformed_settings_are_refused_and_free_text_is_admin_only(self):
        c = self.client("org1.admin")
        for key in ("priority", "params"):
            code, _ = c.json("/api/alerts/rules", method="PUT",
                             body={"rule": "monthly.occupancy", "setting": {key: "invalid"}})
            self.assertEqual(code, 400)
        self.assertEqual(c.json("/api/verify?scope=R01&scope=A01&view=review")[0], 400)
        item = next(r for r in c.json("/api/alerts")[1]["alerts"] if r["scope"] == "A01")
        note = "Fictional admin annotation"
        code, result = c.json("/api/alerts/note", method="POST", body={"id": item["id"], "note": note})
        self.assertEqual(code, 200)
        self.assertIn(note, json.dumps(result))
        worker = self.client("org1.association")
        code, result = worker.json(f"/api/alerts/detail?id={item['id']}")
        self.assertEqual(code, 200)
        self.assertNotIn(note, json.dumps(result))
        self.assertNotIn("org1.admin", json.dumps(result))

    def test_workspace_page_answers_the_buyer_questions(self):
        """A static interface check: the served script carries the plain-language summary and freshness warning."""
        script = (Path(server.__file__).parent / "web" / "app.js").read_text(encoding="utf-8")
        for text in ("What happened?", "Why does it deserve attention?", "How reliable is the information?",
                     "What evidence supports it?", "What information is missing?", "What should be investigated?",
                     "What decision remains with the business?", "What should be measured afterward?",
                     "Verified observation", "Missing information", "Withheld result", "No action needed",
                     "Results awaiting verification", "Possible explanations", "Verify this finding",
                     "it does not show that the business outcome improved"):
            self.assertIn(text, script)
        for misleading in ("confidence score", "guaranteed", "proves improvement"):
            self.assertNotIn(misleading, script.lower())

    def test_wrong_verification_result_reaches_operator_report(self):
        client = autotest.Client(self.private.url)
        name = "Server: Verify this finding and privacy"
        check = dict(autotest.account_checks(client, self.private.logins))[name]
        with TemporaryDirectory() as temp, patch.object(verification, "explain", return_value={"result": "0 h median"}):
            folder = Path(temp)
            with patch.object(autotest, "server_checks", return_value=[(name, check)]):
                report = autotest.run(self.private.settings, url=self.private.url, checks=[], out=folder)
            self.assertEqual(report["counts"], {"pass": 0, "fail": 1, "skip": 0})
            self.assertEqual(autotest.latest(folder)["issues"][0]["check"], name)
            self.assertIn(name, (folder / "latest.md").read_text())
            self.assertNotIn(self.private.logins["org1.rentals"], json.dumps(report))
