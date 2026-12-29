"""Phase 3.5: cross-phase integration. Whole workflows from intake to verification, with broken dependencies.

One fictional firm is built the way a client's would be: messy exports in the intake folder, one orchestrated
run, then reporting, monitoring, verification, backup and the capability gateway read what it produced.
"""

import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlencode

from throughline import (accounts, alerts, assessments, autotest, backup, briefing, capabilities, config, database,
                         delivery, engagements, history, intake, messy, orchestrator, pipeline, reports, services, verification)
from throughline.server import Workspace

from tests.test_intake import drop, edit_csv
from tests.test_orchestrator import state

FIRM = "FICTIONAL"


class CrossPhase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.folder = cls.root / "firm"
        pipeline.demo(cls.folder)
        messy.prepare(cls.folder / "intake" / "incoming")
        cls.first = orchestrator.run(cls.folder, FIRM, "cross-phase", report_dir=cls.root / "issues")
        cls.before = state(cls.folder)
        settings = replace(config.load(), data=cls.folder, report_dir=cls.root / "issues",
                           verify_on_start=False, autotest_minutes=0)
        cls.server = autotest.PrivateServer(settings)
        cls.addClassCleanup(cls.server.close)

    def client(self, name):
        c = autotest.Client(self.server.url)
        c.sign_in(name, self.server.logins[name])
        return c

    def gateway(self, name):
        return capabilities.Gateway(self.client(name).json)

    def test_offline_quarter_matches_tier_one_and_hand_answers(self):
        from throughline.policies import VERSION, score_risk
        page = (capabilities.ROOT / "docs/prototypes/ask-throughline.html").read_text(encoding="utf-8")
        rows, _ = json.JSONDecoder().raw_decode(page.split("raw = ", 1)[1])
        self.assertEqual([sum(r["values"][-3:]) for r in rows[:2]], [6, 24])
        self.assertEqual(rows[2]["values"][-1], round((95000 - 42600 - 14720) / 95000 * 100, 2))
        self.assertEqual([r["score"] for r in rows], [80, 48, 16])
        for i, row in enumerate(rows):
            self.assertEqual(sum(row["impact"]) * row["likelihood"], row["score"])
            stats = score_risk(row["values"], adverse="down" if i == 2 else "up")
            self.assertTrue(stats["provisional"])
            # Replay the archived 1.1.0 snapshot with the current scorer without relabeling history.
            self.assertEqual(row["version"], "1.1.0")
            self.assertEqual(stats["version"], VERSION)
            self.assertEqual(stats["band"], "Not established")
            for field, key in (("mean", "mean"), ("sd", "sigma"), ("z", "z")):
                self.assertEqual(row[field], round(stats[key], 2))

    # ---- Phase 3 → Phase 1 -------------------------------------------------------------------
    def test_phase3_to_1_accepted_deliveries_produce_the_reviewed_reports(self):
        self.assertEqual(self.first["status"], "success", self.first)
        cutoffs = list(delivery.cutoffs())
        self.assertEqual(self.first["cutoffs"], cutoffs)
        query = (database.SQL / "review.sql").read_text(encoding="utf-8")
        ws = Workspace(self.folder)
        with history.archive(self.folder) as db:
            for day in cutoffs:
                data, _ = ws.verified(day)
                with history.as_of(db, day) as dated:
                    for scope in ("R01", "R02", "A01"):
                        expected = [dict(r) for r in dated.execute(query, {"scope": scope})]
                        self.assertEqual(verification.review(data, scope)["rows"], expected, (day, scope))

    # ---- Phase 1 → Phase 2 -------------------------------------------------------------------
    def test_phase1_to_2_monitoring_reads_exactly_the_verified_cutoffs(self):
        found = alerts.overview(self.folder, ["R01", "R02", "A01"])
        self.assertEqual(found["cutoffs"], list(delivery.cutoffs()))
        self.assertEqual(len(found["alerts"]), 6)
        self.assertIsNone(alerts.known_answers(alerts._inputs(self.folder)))

    # ---- Phase 2 → Phase 2.5 -----------------------------------------------------------------
    def test_phase2_to_25_every_alert_check_is_independently_verifiable(self):
        admin = self.client("org1.admin")
        checks = [r for h in admin.json("/api/alerts")[1]["history"] for r in h["findings"]]
        self.assertEqual(len(checks), 108)
        for r in checks:
            status, record = admin.json("/api/verify?" + urlencode(dict(view="check", as_of=r["cutoff"], scope=r["scope"],
                                                                         settings=r["settings"], key=r["key"])))
            self.assertEqual(status, 200, (r["key"], record))

    # ---- Phase 3 → Phase 2.5 -----------------------------------------------------------------
    def test_phase3_to_25_intake_evidence_is_traceable_and_recoverable(self):
        accepted = [d for d in intake.deliveries(self.folder) if d["status"] == "accepted"]
        self.assertEqual(sorted(d["cutoff"] for d in accepted), list(delivery.cutoffs()))
        self.assertEqual(len({d["fingerprint"] for d in accepted}), 3)
        shelf = self.root / "shelf"
        shelf.mkdir(exist_ok=True)
        made = backup.create(self.folder, shelf)
        backup.verify(made)
        restored = self.root / "restored"
        backup.restore(made, restored)
        self.assertEqual(state(restored)["reports"], self.before["reports"])
        self.assertEqual(sorted(d["fingerprint"] for d in intake.deliveries(restored) if d["status"] == "accepted"),
                         sorted(d["fingerprint"] for d in accepted))

    # ---- Phase 1 → Phase 2.5 and Phase 3.5 → earlier phases ----------------------------------
    def test_phase1_to_25_a_repeat_run_reproduces_history_exactly(self):
        messy.prepare(self.folder / "intake" / "incoming", replace=True)
        again = orchestrator.run(self.folder, FIRM, "cross-phase repeat", report_dir=self.root / "issues")
        self.assertEqual(again["status"], "success", again)
        self.assertEqual(again["new_alerts"], 0)
        self.assertEqual(state(self.folder), self.before)

    def test_phase35_gateway_reads_through_existing_routes_and_changes_nothing(self):
        g = self.gateway("org1.admin")
        tools = {
            "list_capabilities": {}, "get_run_status": {}, "get_reporting_history": {},
            "get_verified_kpi": {"scope": "R01", "as_of": "2026-10-05"}, "list_alerts": {"scope": "R01"},
            "get_data_quality_summary": {}, "get_processing_metrics": {},
        }
        for tool, params in tools.items():
            result = g.call(capabilities.request(tool, params, correlation_id="cross-phase"))
            self.assertEqual(result["status"], "successful", (tool, result["errors"]))
        r01 = g.call(capabilities.request("list_alerts", {"scope": "R01"}))["output"]
        check = next(r for h in r01["history"] for r in h["findings"])
        verified = g.call(capabilities.request("verify_finding", dict(view="check", as_of=check["cutoff"], scope=check["scope"],
                                                                     settings=check["settings"], key=check["key"])))
        self.assertEqual(verified["status"], "successful", verified["errors"])
        self.assertEqual(state(self.folder), self.before)

    # ---- permissions through the gateway -----------------------------------------------------
    def test_unauthorized_requests_are_refused_by_the_server(self):
        self.assertEqual(self.gateway("org1.rentals").call(capabilities.request("get_run_status"))["status"], "unauthorized")
        self.assertEqual(self.gateway("org1.rentals").call(capabilities.request("list_alerts", {"scope": "A01"}))["status"],
                         "unauthorized")
        other = self.gateway("org2.admin").call(capabilities.request("get_verified_kpi", {"scope": "R01"}))
        self.assertNotEqual(other["status"], "successful")
        self.assertEqual(self.gateway("operator").call(capabilities.request("list_alerts"))["status"], "unauthorized")

    # ---- Phases 1 to 3.5 → proposed Phases 4 and 5 -------------------------------------------
    def test_proposed_consulting_contracts_rest_on_verified_history(self):
        data = capabilities.load()
        caps = capabilities.by_id(data)

        def upstream(cid, seen=None):
            seen = seen if seen is not None else set()
            for dep in caps[cid]["depends_on"]:
                if dep not in seen:
                    seen.add(dep)
                    upstream(dep, seen)
            return seen

        for c in data["capabilities"]:
            if c["category"] == "consulting":
                # Phases 4, 4.5, and Phase 5 TCLE (TL-CON-003..005) are operational on fictional data; TL-CON-014 stays proposed.
                expected_status = "proposed" if c["id"] == "TL-CON-014" else "operational"
                self.assertEqual(c["status"], expected_status, c["id"])
                if c["id"] == "TL-CON-007":
                    self.assertEqual(c["depends_on"], [])  # a method template holds no results, so it reads none
                    continue
                self.assertIn("TL-DATA-005", upstream(c["id"]), c["id"])  # the original baseline is kept in history
        self.assertIn("TL-ANL-004", upstream("TL-CON-001"))  # management reports consume verified findings
        self.assertIn("TL-ANL-003", upstream("TL-CON-004"))  # outcomes keep the alert that found the problem


class Phase4(unittest.TestCase):
    """Phase 4 rows: management reports read every earlier phase and change none of them."""

    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.folder = cls.root / "firm"
        pipeline.demo(cls.folder)
        messy.prepare(cls.folder / "intake" / "incoming")
        cls.first = orchestrator.run(cls.folder, FIRM, "phase-4", report_dir=cls.root / "issues")
        cls.before = state(cls.folder)
        settings = replace(config.load(), data=cls.folder, report_dir=cls.root / "issues",
                           verify_on_start=False, autotest_minutes=0)
        cls.server = autotest.PrivateServer(settings)
        cls.addClassCleanup(cls.server.close)
        cls.admin = cls.client("org1.admin")
        status, cls.made = cls.admin.json("/api/reports", method="POST", body={"cutoff": alerts.KNOWN_CUTOFF})
        assert status == 200, cls.made
        cls.ref = {"id": cls.made["report_id"], "version": str(cls.made["version"])}
        cls.report = cls.admin.json("/api/reports/detail?" + urlencode(cls.ref))[1]

    @classmethod
    def client(cls, name):
        c = autotest.Client(cls.server.url)
        c.sign_in(name, cls.server.logins[name])
        return c

    def test_phase1_to_4_every_figure_is_the_verified_figure(self):
        data, _ = Workspace(self.folder).verified(alerts.KNOWN_CUTOFF)
        monthly = {(r["scope"], r["month"]): r for r in data["monthly"]}
        rows = [r for r in self.report["body"]["performance"] if not r["measure"].startswith("weekly.")]
        self.assertTrue(rows)
        for r in rows:
            self.assertEqual(r["current"], monthly[(r["scope"], r["period"])][r["measure"]], r["label"])
            self.assertEqual(r["prior"], monthly[(r["scope"], r["prior_period"])][r["measure"]], r["label"])

    def test_phase2_to_4_findings_are_exactly_the_recorded_checks(self):
        found = alerts.overview(self.folder, ["R01", "R02", "A01", "C01", "M01-U", "M01-A"])
        day = next(h for h in found["history"] if h["cutoff"] == alerts.KNOWN_CUTOFF)
        self.assertEqual(sorted(f["evidence"]["key"] + f["scope"] for f in self.report["body"]["findings"]),
                         sorted(c["key"] + c["scope"] for c in day["findings"]))

    def test_phase25_to_4_every_finding_verifies(self):
        for f in self.report["body"]["findings"]:
            e = f["evidence"]
            status, body = self.admin.json("/api/verify?" + urlencode(dict(
                view="check", as_of=e["cutoff"], scope=e["scope"], settings=e["settings"], key=e["key"])))
            self.assertEqual(status, 200, (e["key"], body))

    def test_phase3_to_4_reports_use_only_accepted_cutoffs_and_change_nothing_upstream(self):
        self.assertIn(self.report["cutoff"], self.first["cutoffs"])
        self.assertEqual(state(self.folder), self.before)

    def test_phase35_to_4_gateway_reads_reports_as_the_signed_in_person(self):
        g = capabilities.Gateway(self.client("org1.analyst").json)
        found = g.call(capabilities.request("get_investigation_questions", self.ref))
        self.assertEqual(found["status"], "successful", found)
        self.assertEqual([f["scope"] for f in found["output"]["findings"]], ["R01"])
        forged = g.call(dict(capabilities.request("get_report_findings", self.ref), role="org_admin"))
        self.assertEqual(forged["status"], "unauthorized")
        refused = capabilities.Gateway(self.client("org1.rentals").json).call(
            capabilities.request("get_management_summary", self.ref))
        self.assertEqual(refused["status"], "unauthorized")
        other = capabilities.Gateway(self.client("org2.admin").json).call(
            capabilities.request("get_report_versions"))
        self.assertIn(other["status"], ("unauthorized", "held"))

    def test_phase4_to_recovery_a_restored_copy_keeps_the_report(self):
        target = self.root / "copies"
        target.mkdir(exist_ok=True)
        made = Path(backup.create(self.folder, target))
        restored = self.root / "restored"
        backup.restore(made, restored)
        again = reports.detail(restored, self.made["report_id"], self.made["version"])
        self.assertEqual(again["digest"], self.report["digest"])

    def test_phase4_to_5_a_decision_can_reference_an_approved_report_that_never_changes(self):
        # The Phase 5 contract: a decision record keeps (report id, version, fingerprint, finding id).
        analyst = self.client("org1.analyst")
        for who, to in ((self.admin, "ready_for_review"), (analyst, "under_review"), (analyst, "verified"),
                        (analyst, "approved")):
            status, body = who.json("/api/reports/status", method="POST", body=dict(self.ref, to=to))
            self.assertEqual(status, 200, (to, body))
        finding = next(f for f in body["body"]["findings"] if f["classification"] == "attention_required")
        reference = {"report": body["id"], "version": body["version"], "digest": body["digest"], "finding": finding["id"]}
        # A later generation, with the same inputs, adds nothing and leaves the approved version intact.
        again = self.admin.json("/api/reports", method="POST", body={"cutoff": alerts.KNOWN_CUTOFF})[1]
        self.assertFalse(again["new_version"])
        later = reports.detail(self.folder, reference["report"], reference["version"])
        self.assertEqual((later["digest"], later["state"]), (reference["digest"], "approved"))
        self.assertIn(reference["finding"], [f["id"] for f in later["body"]["findings"]])


class Phase45(unittest.TestCase):
    """Phase 4.5 rows: engagements reuse intake, orchestration, reports and recovery, and change no property evidence."""

    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.folder = cls.root / "firm"
        pipeline.demo(cls.folder)
        messy.prepare(cls.folder / "intake" / "incoming")
        orchestrator.run(cls.folder, FIRM, "phase-4.5", report_dir=cls.root / "issues")
        cls.made = reports.generate(cls.folder, FIRM, alerts.KNOWN_CUTOFF, ["R01", "R02"])
        cls.before = state(cls.folder)
        cls.store = accounts.Store(cls.folder / "accounts.sqlite")
        cls.store.seed(json.loads(config.DEFAULT_DIRECTORY.read_text(encoding="utf-8")), config.DATA_FOLDERS, must_change=False)
        cls.north = engagements.demo(cls.store, cls.folder, report_dir=cls.root / "issues", log=lambda _: None)

    def test_phase3_to_45_engagements_use_the_same_intake_and_orchestrator(self):
        run = orchestrator.summary(self.north)
        self.assertEqual({d["status"] for d in run["deliveries"]}, {"accepted"})
        self.assertEqual([k["key"] for k in run["stages"]], [k for k, _ in orchestrator.STAGES])

    def test_sigma_uses_only_the_verified_window_and_preserves_the_original(self):
        cutoff = "2026-07-01"
        original = services.checks(self.north, cutoff)
        score = services.margin_risk(self.north, cutoff)
        self.assertEqual(score["periods"], ["2026-03", "2026-04", "2026-05", "2026-06"])
        self.assertEqual((score["current"], score["n"], score["adverse"]), (33.39, 3, "down"))
        self.assertLess(score["z"], 0)
        self.assertEqual(score["band"], "Not established")
        self.assertEqual(score["evidence_digest"], original[0]["digest"])
        self.assertEqual(services.checks(self.north, cutoff), original)
        with self.assertRaisesRegex(services.LedgerError, "Not enough verified periods"):
            services.margin_risk(self.north, "2026-04-01")

    def test_phase1_to_4_evidence_is_unchanged_by_engagements(self):
        self.assertEqual(state(self.folder), self.before)
        again = reports.generate(self.folder, FIRM, alerts.KNOWN_CUTOFF, ["R01", "R02"])
        self.assertEqual((again["report_id"], again["version"], again["new_version"]), (self.made["report_id"], 1, False))

    def test_phase4_to_45_a_property_report_gets_a_briefing_and_assessments(self):
        page = briefing.build(self.folder, self.made["report_id"], 1)
        self.assertLessEqual(len(page["charts"]), 3)
        self.assertEqual(page["findings"][0]["scope"], "R01")
        rows = [r for r in reports.detail(self.folder, self.made["report_id"], 1)["body"]["performance"]
                if not r["measure"].startswith("weekly.")]
        found = {(a["scope"], a["measure"]): a["direction"]["status"] for a in assessments.assess(rows, self.folder)}
        self.assertEqual(found[("R02", "collection_pct")], assessments.ADVERSE)
        self.assertEqual(found[("R01", "occupancy_pct")], assessments.NO_CHANGE)

    def test_phase45_to_recovery_a_restored_copy_keeps_every_engagement(self):
        target = self.root / "copies"
        target.mkdir()
        made = Path(backup.create(self.folder, target))
        restored = self.root / "restored"
        backup.restore(made, restored)
        rid = reports.listing(self.north)["reports"][0]["id"]
        self.assertEqual(reports.detail(restored / "engagements" / "ENG-101", rid, 1)["digest"],
                         reports.detail(self.north, rid, 1)["digest"])
        # Deliberately broken: an engagement file changed inside the backup is refused.
        (made / "engagements" / "ENG-101" / "engagement.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "damaged or changed"):
            backup.verify(made)


class BrokenDependencies(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / "firm"
        pipeline.demo(self.folder)

    def test_a_held_delivery_stops_everything_downstream(self):
        drop(self.folder / "intake" / "incoming", "2026-09-21",
             change=lambda f: edit_csv(f, "fixdesk", lambda t: t.replace(",Priority,", ",Urgency,")))
        result = orchestrator.run(self.folder, FIRM, "broken", report_dir=self.root / "issues")
        self.assertEqual(result["status"], "held")
        self.assertEqual([s["status"] for s in result["stages"][2:5]], ["skipped"] * 3)
        self.assertFalse((self.folder / history.DB).exists())
        self.assertFalse((self.folder / alerts.ALERTS).exists())

    def test_unmapped_patient_column_blocks_load_issue_leaks_and_backup(self):
        incoming = self.folder / "intake/incoming"
        drop(incoming, "2026-09-21", change=lambda f: edit_csv(
            f, "rent", lambda t: t.replace("Rent received", "Rent received;Patient Name")))
        issues = self.root / "issues"
        result = orchestrator.run(self.folder, FIRM, "screen", report_dir=issues)
        self.assertEqual(result["status"], "held")
        self.assertEqual([s["status"] for s in result["stages"][2:5]], ["skipped"] * 3)
        self.assertFalse((self.folder / history.DB).exists())
        self.assertIn("CP-PRIV-003", next(issues.rglob("*.json")).read_text())
        self.assertNotIn("Patient Name", json.dumps(orchestrator.summary(self.folder)))
        with self.assertRaisesRegex(ValueError, "restricted"):
            backup.create(self.folder, self.root)

    def test_a_broken_report_stops_monitoring_and_keeps_history(self):
        messy.prepare(self.folder / "intake" / "incoming")
        self.assertEqual(orchestrator.run(self.folder, FIRM, "first", report_dir=self.root / "issues")["status"], "success")
        before = state(self.folder)
        metrics = self.folder / "history" / "2026-10-05" / "metrics.json"
        good = metrics.read_bytes()
        data = json.loads(good)
        data["monthly"][0]["occupied"] = (data["monthly"][0].get("occupied") or 0) + 1
        metrics.write_text(json.dumps(data))
        watch = alerts.run(self.folder)
        self.assertNotEqual(watch["status"], "success")
        metrics.write_bytes(good)
        self.assertEqual(state(self.folder), before)
        with closing(sqlite3.connect(self.folder / alerts.ALERTS)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM alerts").fetchone()[0], 6)

    def test_documentation_matches_the_implementation(self):
        self.assertEqual(capabilities.check(), [])


if __name__ == "__main__":
    unittest.main()
