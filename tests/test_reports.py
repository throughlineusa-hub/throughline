"""Phase 4: management reports. Deterministic generation, review workflow, versions and deliberately broken cases."""

import copy
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlencode

from throughline import alerts, autotest, automation, backup, config, messy, orchestrator, pipeline, reports

FIRM = "FICTIONAL"
ALL = ["A01", "C01", "M01-A", "M01-U", "R01", "R02"]
DAY = alerts.KNOWN_CUTOFF


def built(root):
    folder = root / "firm"
    pipeline.demo(folder)
    messy.prepare(folder / "intake" / "incoming")
    result = orchestrator.run(folder, FIRM, "reports", report_dir=root / "issues")
    assert result["status"] == "success", result
    return folder


class Arithmetic(unittest.TestCase):
    def test_points_and_relative_change_are_kept_apart(self):
        c = reports.change(85, 80, "%")
        self.assertEqual((c["absolute"], c["relative_pct"]), (5, 6.25))
        self.assertIn("+5 percentage points", c["display"])
        self.assertIn("+6.25% relative", c["display"])

    def test_zero_denominator_has_no_relative_change(self):
        c = reports.change(3, 0, "requests")
        self.assertIsNone(c["relative_pct"])
        self.assertIn("not meaningful", c["display"])

    def test_unknown_is_never_zero(self):
        for args in ((None, 80, "%"), (80, None, "%")):
            c = reports.change(*args)
            self.assertEqual((c["absolute"], c["relative_pct"], c["kind"]), (None, None, "unknown"))


class Reports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.folder = built(cls.root)
        cls.made = reports.generate(cls.folder, FIRM, DAY, ALL)

    def body(self):
        return reports.detail(self.folder, self.made["report_id"], self.made["version"])["body"]

    def test_generation_matches_the_independent_answers(self):
        self.assertEqual(self.made["backtests"], 3)
        b = self.body()
        self.assertEqual(b["classification_counts"],
                         {"attention_required": 1, "insufficient_information": 4, "no_action_indicated": 31})
        r01 = [f for f in b["findings"] if f["classification"] == "attention_required"][0]
        self.assertEqual(r01["scope"], "R01")
        self.assertEqual((r01["counts"]["recent"]["open"], r01["counts"]["recent"]["requests"]), (32, 75))
        self.assertEqual(r01["investigation"]["status"][:22], "Possible explanations,")
        self.assertNotIn("health", json.dumps(b).lower())

    def test_same_inputs_give_the_same_version(self):
        again = reports.generate(self.folder, FIRM, DAY, ALL)
        self.assertEqual((again["version"], again["new_version"]), (self.made["version"], False))

    def test_an_employee_scope_builds_only_its_properties(self):
        b = reports.build(self.folder, DAY, ["R01", "R02"], FIRM)
        self.assertEqual(b["identification"]["scopes"], ["R01", "R02"])
        self.assertTrue(all(f["scope"] in ("R01", "R02") for f in b["findings"]))
        self.assertTrue(all(r["scope"] in ("R01", "R02") for r in b["performance"]))

    # ---- deliberately broken cases: each must be caught before review --------------------------
    def broken(self, change):
        b = copy.deepcopy(self.body())
        change(b)
        return reports.quality(self.folder, b, FIRM, ALL)

    def test_broken_01_altered_number(self):
        self.assertTrue(self.broken(lambda b: b["performance"][0].update(current=99.9)))

    def test_broken_02_altered_count(self):
        self.assertTrue(self.broken(lambda b: b["performance"][0]["counts"]["current"].__setitem__(0, 1)))

    def test_broken_03_unknown_shown_as_zero(self):
        def zero(b):
            row = next(r for r in b["performance"] if r["current"] is None or r["prior"] is None)
            row.update(current=0, prior=0, change=reports.change(0, 0, row["unit"]))
        self.assertTrue(self.broken(zero))

    def test_broken_04_missing_evidence_reference(self):
        self.assertTrue(self.broken(lambda b: b["findings"][0].update(evidence={})))

    def test_broken_05_stale_evidence_digest(self):
        self.assertTrue(self.broken(lambda b: b["findings"][0]["evidence"].update(digest="0" * 64)))

    def test_broken_06_duplicate_finding(self):
        self.assertTrue(self.broken(lambda b: b["findings"].append(b["findings"][0])))

    def test_broken_07_dropped_finding(self):
        self.assertTrue(self.broken(lambda b: b["findings"].pop(0)))

    def test_broken_08_reclassified_finding(self):
        self.assertTrue(self.broken(lambda b: b["findings"][0].update(classification="no_action_indicated")))

    def test_broken_09_unsupported_causal_claim(self):
        self.assertTrue(self.broken(lambda b: b["summary"].append("Waits rose because of the new coordinator.")))

    def test_broken_10_property_outside_scope(self):
        b = self.body()
        self.assertTrue(reports.quality(self.folder, b, FIRM, ["R01"]))

    def test_broken_11_another_organization(self):
        self.assertTrue(reports.quality(self.folder, self.body(), "FICTIONAL-B", ALL))

    def test_broken_12_unsupported_template(self):
        self.assertTrue(self.broken(lambda b: b["identification"].update(template="1999-01-01.1")))

    def test_the_intact_report_passes(self):
        self.assertEqual(reports.quality(self.folder, self.body(), FIRM, ALL), [])


class Lifecycle(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = built(self.root)
        self.made = reports.generate(self.folder, FIRM, DAY, ALL)
        self.ref = (self.folder, self.made["report_id"], self.made["version"])

    def move(self, to, role, note=None):
        return reports.move(*self.ref, to, role, f"org1.{role}", FIRM, ALL, note)

    def test_full_workflow_and_append_only_history(self):
        self.move("ready_for_review", "admin")
        self.move("under_review", "analyst")
        with self.assertRaises(reports.ReportError):
            self.move("corrections_required", "analyst")  # a reason is required
        self.move("corrections_required", "analyst", "Check the A01 wording.")
        self.move("ready_for_review", "admin")
        self.move("under_review", "analyst")
        self.move("verified", "analyst")
        done = self.move("approved", "analyst")
        self.assertEqual(done["state"], "approved")
        self.assertEqual(len(done["transitions"]), 7)
        with closing(sqlite3.connect(self.folder / reports.DB)) as db:
            for sql in ("UPDATE transitions SET note='x'", "DELETE FROM transitions",
                        "UPDATE versions SET body='{}'", "DELETE FROM versions"):
                with self.assertRaises(sqlite3.DatabaseError):
                    db.execute(sql)

    def test_admin_cannot_approve_and_steps_cannot_be_skipped(self):
        with self.assertRaises(reports.ReportError) as e:
            self.move("approved", "admin")
        self.assertEqual(e.exception.status, 409)
        self.move("ready_for_review", "admin")
        with self.assertRaises(reports.ReportError) as e:
            self.move("under_review", "admin")
        self.assertEqual(e.exception.status, 403)

    def test_approval_is_held_when_evidence_goes_stale(self):
        for to, role in (("ready_for_review", "admin"), ("under_review", "analyst"), ("verified", "analyst")):
            self.move(to, role)
        with closing(sqlite3.connect(self.folder / alerts.ALERTS)) as db:
            db.execute("DROP TRIGGER keep_evidence")
            db.execute("UPDATE evidence SET digest = 'x' || substr(digest, 2) WHERE cutoff = '" + DAY + "'")
            db.commit()
        with self.assertRaises((reports.ReportError, alerts.ChangedEvidence, LookupError)):
            self.move("approved", "analyst")
        self.assertEqual(reports.detail(*self.ref)["state"], "verified")

    def test_a_tampered_saved_report_is_refused(self):
        with closing(sqlite3.connect(self.folder / reports.DB)) as db:
            db.execute("DROP TRIGGER versions_keep")
            db.execute("UPDATE versions SET body = replace(body, 'R01', 'R09')")
            db.commit()
        with self.assertRaises(reports.ReportError):
            reports.detail(*self.ref)

    def test_a_failed_backtest_writes_nothing(self):
        before = reports.listing(self.folder)
        (self.folder / alerts.ALERTS).rename(self.folder / "moved.sqlite")
        with self.assertRaises(reports.ReportError):
            reports.generate(self.folder, FIRM, DAY, ALL)
        after = reports.listing(self.folder)
        self.assertEqual(before["reports"], after["reports"])
        self.assertEqual(after["attempts"][0]["status"], "failed")

    def test_only_one_reporting_task_at_a_time(self):
        lock = automation.claim(self.folder)
        try:
            with self.assertRaises(automation.Busy):
                reports.generate(self.folder, FIRM, DAY, ALL)
        finally:
            lock.close()

    def test_only_an_analyst_adds_recommendations_and_the_report_is_unchanged(self):
        before = reports.detail(*self.ref)["digest"]
        finding = reports.detail(*self.ref)["body"]["findings"][0]["id"]
        with self.assertRaises(reports.ReportError):
            reports.recommend(*self.ref, "admin", "org1.admin", None, "Ask the coordinator.")
        for bad in ((None, ""), (None, "x" * 1001), ("F-nothere", "Ask.")):
            with self.assertRaises(reports.ReportError):
                reports.recommend(*self.ref, "analyst", "org1.analyst", *bad)
        found = reports.recommend(*self.ref, "analyst", "org1.analyst", finding, "Confirm visit logging first.")
        self.assertEqual((found["digest"], len(found["recommendations"])), (before, 1))
        with closing(sqlite3.connect(self.folder / reports.DB)) as db:
            with self.assertRaises(sqlite3.DatabaseError):
                db.execute("DELETE FROM recommendations")

    def test_effort_is_per_version_and_activity_not_person(self):
        found = reports.record_effort(*self.ref, "review", 20)
        self.assertEqual(found["effort_minutes"], {"review": 20})
        for bad in (("review", 0), ("review", 481), ("lunch", 5), ("review", True)):
            with self.assertRaises(reports.ReportError):
                reports.record_effort(*self.ref, *bad)

    def test_backup_carries_reports_and_restores_them(self):
        target = self.root / "copies"
        target.mkdir()
        made = Path(backup.create(self.folder, target))
        self.assertTrue((made / reports.DB).is_file())
        restored = self.root / "restored"
        backup.restore(made, restored)
        self.assertEqual(reports.listing(restored)["reports"], reports.listing(self.folder)["reports"])


class ServerAccess(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.folder = built(cls.root)
        settings = replace(config.load(), data=cls.folder, report_dir=cls.root / "issues",
                           verify_on_start=False, autotest_minutes=0)
        cls.server = autotest.PrivateServer(settings)
        cls.addClassCleanup(cls.server.close)

    def client(self, name):
        c = autotest.Client(self.server.url)
        c.sign_in(name, self.server.logins[name])
        return c

    def test_roles(self):
        admin, analyst = self.client("org1.admin"), self.client("org1.analyst")
        self.assertTrue(analyst.json("/api/me")[1]["can_view_reports"])
        for name in ("org1.rentals", "operator", "org2.admin"):
            status, _ = self.client(name).json("/api/reports")
            self.assertIn(status, (403, 409), name)
        status, _ = analyst.json("/api/reports", method="POST", body={"cutoff": DAY})
        self.assertEqual(status, 403)
        status, made = admin.json("/api/reports", method="POST", body={"cutoff": DAY})
        self.assertEqual(status, 200, made)
        ref = {"id": made["report_id"], "version": made["version"]}
        status, found = analyst.json("/api/reports/detail?" + urlencode(ref))
        self.assertEqual((status, found["moves"]), (200, []))
        self.assertEqual(admin.json("/api/reports/status", method="POST", body=dict(ref, to="ready_for_review"))[0], 200)
        self.assertEqual(admin.json("/api/reports/status", method="POST", body=dict(ref, to="under_review"))[0], 403)
        self.assertEqual(analyst.json("/api/reports/status", method="POST", body=dict(ref, to="under_review"))[0], 200)
        # Another organization's admin cannot open it, even knowing the id.
        status, _ = self.client("org2.admin").json("/api/reports/detail?" + urlencode(ref))
        self.assertIn(status, (403, 404, 409))
        note = dict(ref, text="Check visit logging before the next cutoff.")
        self.assertEqual(admin.json("/api/reports/recommend", method="POST", body=note)[0], 403)
        self.assertEqual(self.client("org1.rentals").json("/api/reports/recommend", method="POST", body=note)[0], 403)
        status, found = analyst.json("/api/reports/recommend", method="POST", body=note)
        self.assertEqual((status, len(found["recommendations"])), (200, 1))
        self.assertEqual(len(admin.json("/api/reports/detail?" + urlencode(ref))[1]["recommendations"]), 1)
        # An organization admin adds an analyst; an analyst cannot add members or be given scopes.
        status, made = admin.json("/api/org/members", method="POST",
                                  body={"username": "org1.reviewer", "name": "Second analyst", "role": "analyst"})
        self.assertEqual((status, made["user"]["role"]), (200, "analyst"), made)
        status, _ = admin.json("/api/org/members", method="PUT", body={"user": made["user"]["id"], "scopes": ["R01"]})
        self.assertEqual(status, 400)
        status, _ = admin.json("/api/org/members", method="POST", body={"username": "org1.boss", "name": "X", "role": "admin"})
        self.assertEqual(status, 400)
        self.assertEqual(analyst.json("/api/org/members")[0], 403)
        # Identity comes from the session, never the request.
        status, _ = analyst.json("/api/reports/status", method="POST", body=dict(ref, to="verified", role="admin"))
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
