"""Phase 4.5: engagement analysis for a consulting firm. Every must-have, each with a deliberately broken case."""

import copy
import json
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import closing
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from unittest import mock
from urllib.parse import urlencode

from throughline import (accounts, assessments, autotest, backup, briefing, config, corrections, engagements, methods,
                         orchestrator, outcomes, recommendations, reports, services, services_sample)

DIRECTORY = json.loads(config.DEFAULT_DIRECTORY.read_text(encoding="utf-8"))
JUL, OCT = "2026-07-01", "2026-10-01"
RID = {}  # filled by the shared fixture: cutoff -> report id


def seeded(root):
    store = accounts.Store(root / "accounts.sqlite")
    store.seed(DIRECTORY, config.DATA_FOLDERS, must_change=False)
    return store


class Shared:
    """One finished fictional engagement, built once and copied for each test that changes it."""
    root = store = None

    @classmethod
    def build(cls):
        if cls.root is None or not cls.root.exists():
            cls.temp = tempfile.TemporaryDirectory()
            unittest.addModuleCleanup(cls.temp.cleanup)
            cls.root = Path(cls.temp.name) / "base"
            cls.root.mkdir()
            cls.store = seeded(cls.root)
            cls.lines = []
            engagements.demo(cls.store, cls.root, report_dir=cls.root / "issues", log=cls.lines.append)
            for r in reports.listing(cls.root / "engagements" / "ENG-101")["reports"]:
                RID[r["cutoff"]] = r["id"]
        return cls

    @classmethod
    def copy(cls, test):
        temp = tempfile.TemporaryDirectory()
        test.addCleanup(temp.cleanup)
        root = Path(temp.name) / "copy"
        shutil.copytree(cls.build().root, root)
        return root, root / "engagements" / "ENG-101", root / "engagements" / "ENG-201"


def refused(test, status, call, *args, **kwargs):
    with test.assertRaises((reports.ReportError, accounts.AccountError)) as caught:
        call(*args, **kwargs)
    test.assertEqual(caught.exception.status, status, caught.exception)
    return str(caught.exception)


class SecondConfiguration(unittest.TestCase):
    """1. A services business with other layouts and definitions, through the same intake."""

    def test_both_clients_match_the_hand_worked_answers(self):
        root, north, south = Shared.copy(self)
        self.assertEqual(services.hand_check(north, "SVC-NORTH"), [])
        self.assertEqual(services.hand_check(south, "SVC-SOUTH"), [])
        june = services.figures(north, JUL)["months"][-1]
        self.assertEqual((june["gross_margin_pct"], june["client_gross_margin_pct"]), (33.39, 55.16))  # definitions differ

    def test_the_pinned_deliveries_match_the_generator(self):
        self.assertEqual(services_sample.controls(), services_sample.expected_controls())

    def test_a_repeat_run_adds_nothing(self):
        _, north, _ = Shared.copy(self)
        before = services._content(north)["digest"]
        result = orchestrator.run(north, "SVC-NORTH", "again")
        self.assertIn(result["status"], ("success", "unchanged"))
        self.assertEqual(services._content(north)["digest"], before)

    def held(self, change):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        store = seeded(root)
        where = engagements.folder(root, store.user("U-301")["organization"], store.engagement("ORG-3", "ENG-201"), create=True)
        services_sample.prepare(where / "intake" / "incoming", "SVC-SOUTH")
        jobs = next((where / "intake" / "incoming").glob("*/projects-*.csv"))
        text = jobs.read_text(encoding="utf-8")
        changed = change(text)
        self.assertNotEqual(changed, text)
        jobs.write_text(changed, encoding="utf-8")
        result = orchestrator.run(where, "SVC-SOUTH", "broken", report_dir=root / "issues")
        self.assertEqual(result["status"], "held", result)
        self.assertEqual(services.cutoffs(where), [])  # held whole: nothing reached the ledger

    def test_broken_an_invoice_that_disagrees_with_the_p_and_l_is_held(self):
        self.held(lambda t: t.replace("4571.42", "4571.43", 1))

    def test_broken_a_blank_cost_is_held_not_read_as_zero(self):
        self.held(lambda t: t.replace(";1599.99;", ";;", 1))

    def test_broken_changed_ledger_evidence_is_held(self):
        _, north, _ = Shared.copy(self)
        with closing(sqlite3.connect(north / services.LEDGER)) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE checks SET title='changed'")
            db.execute("DROP TRIGGER IF EXISTS checks_keep")
            for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='checks'").fetchall():
                db.execute(f'DROP TRIGGER "{name}"')
            db.execute("UPDATE checks SET body=replace(body, '33.4', '43.4') WHERE cutoff=?", (JUL,))
            db.commit()
        with self.assertRaises(services.ChangedEvidence):
            services.checks(north, JUL)


class Hierarchy(unittest.TestCase):
    """2. Firm > consultant > client > engagement, with revocable, audited access."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = seeded(self.root)

    def seen(self, uid):
        user = self.store.user(uid)
        return [e["id"] for e in self.store.engagements(user["org"]) if engagements.can_see(user, e)]

    def test_access_follows_the_grant(self):
        self.assertEqual((self.seen("U-301"), self.seen("U-302"), self.seen("U-303"), self.seen("U-304")),
                         (["ENG-101", "ENG-201"], ["ENG-101"], ["ENG-201"], ["ENG-101", "ENG-201"]))
        self.store.revoke("U-301", "ORG-3", "ENG-101", "U-302", "moved to other work")
        self.assertEqual(self.seen("U-302"), [])
        self.store.grant("U-301", "ORG-3", "ENG-201", "U-302", "covering")
        self.assertEqual(self.seen("U-302"), ["ENG-201"])
        trail = self.store.engagement("ORG-3", "ENG-101")["access_history"]
        self.assertEqual([t["action"] for t in trail], ["grant", "revoke"])
        self.assertEqual(trail[-1]["reason"], "moved to other work")

    def test_finishing_ends_every_consultants_access(self):
        self.store.finish("U-301", "ORG-3", "ENG-101", "complete")
        self.assertEqual(self.seen("U-302"), [])
        self.assertIn("ENG-101", self.seen("U-301"))
        refused(self, 400, self.store.grant, "U-301", "ORG-3", "ENG-101", "U-302", "reopen")

    def test_broken_grants_are_refused(self):
        refused(self, 400, self.store.grant, "U-301", "ORG-3", "ENG-101", "U-304", "an analyst is not a consultant")
        refused(self, 400, self.store.create_employee, "U-101", "ORG-1", "org1.consult", "X", "consultant")
        with self.assertRaises(accounts.AccountError):
            self.store.grant("U-101", "ORG-1", "ENG-101", "U-302", "another firm")

    def test_access_history_is_append_only(self):
        with closing(sqlite3.connect(self.root / "accounts.sqlite")) as db:
            for sql in ("DELETE FROM engagement_access", "UPDATE engagement_access SET reason='x'"):
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(sql)

    def test_a_misfiled_folder_is_refused(self):
        org = self.store.user("U-301")["organization"]
        one, two = (self.store.engagement("ORG-3", e) for e in ("ENG-101", "ENG-201"))
        where = engagements.folder(self.root, org, one, create=True)
        other = engagements.folder(self.root, org, two, create=True)
        shutil.copy2(other / services.MARKER, where / services.MARKER)
        with self.assertRaises(engagements.EngagementError):
            engagements.folder(self.root, org, one)

    def test_accounts_upgrade_keeps_every_row(self):
        """The live file was already rebuilt once, which leaves its table name quoted; both histories must upgrade."""
        old_schema = accounts.SCHEMA.replace("'analyst', 'consultant'", "'analyst'")
        self.assertNotEqual(old_schema, accounts.SCHEMA)
        for quoted in (False, True):
            path = self.root / f"old-{quoted}.sqlite"
            with closing(sqlite3.connect(path)) as db:
                db.executescript(old_schema.replace("CREATE TABLE users", 'CREATE TABLE "users"') if quoted else old_schema)
                db.execute("INSERT INTO organizations VALUES ('ORG-9', 'Old firm', 0, 'OLD', NULL, '2026-12-20')")
                db.execute("PRAGMA user_version = 2")
                db.commit()
                before = {t: db.execute(f"SELECT * FROM {t}").fetchall() for t in ("organizations", "users", "audit_log")}
            store = accounts.Store(path)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 3)
                self.assertEqual({t: db.execute(f"SELECT * FROM {t}").fetchall() for t in before}, before)
                self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            made = store.seed_missing(DIRECTORY, config.DATA_FOLDERS)
            self.assertIn("advisory.partner", [m[1] for m in made])
            self.assertEqual(store.seed_missing(DIRECTORY, config.DATA_FOLDERS), [])

    def test_broken_an_unexpected_layout_is_refused_and_unchanged(self):
        path = self.root / "odd.sqlite"
        with closing(sqlite3.connect(path)) as db:
            db.executescript("CREATE TABLE users (id TEXT); PRAGMA user_version = 2;")
        before = path.read_bytes()
        with self.assertRaises(ValueError):
            accounts.Store(path)
        self.assertEqual(path.read_bytes(), before)


class Methods(unittest.TestCase):
    """3. Templates hold definitions and steps, never client data."""

    def test_saved_methods_are_clean_and_shared(self):
        for m in methods.library():
            self.assertTrue(m["usable"], m["problems"])
        root, north, south = Shared.copy(self)
        used = {services.marker(f)["method"] for f in (north, south)}
        self.assertEqual(used, {"TPL-MARGIN-DIAGNOSTIC"})  # one method, two clients

    def test_broken_client_data_in_a_method_is_refused(self):
        good = methods.load("TPL-MARGIN-DIAGNOSTIC")
        self.assertEqual(methods.check(good), [])
        for text, reason in (("Ask Fictional Services Co. about pricing", "name"), ("Margin was $93,000 in June", "client data"),
                             ("Compare with 2026-06-30", "client data"), ("Write to owner@example.com", "client data")):
            bad = copy.deepcopy(good)
            bad["steps"][0]["text"] = text
            self.assertTrue(any(reason in p for p in methods.check(bad)), text)
        bad = copy.deepcopy(good)
        bad["charts"] = bad["charts"] + ["margin_by_line"]
        self.assertTrue(any("at most 3" in p for p in methods.check(bad)))
        bad = copy.deepcopy(good)
        next(s for s in bad["steps"] if s.get("rule"))["rule"] = "services.invented"
        self.assertTrue(any("does not exist" in p for p in methods.check(bad)))


class Briefing(unittest.TestCase):
    """4. One page, one decision, at most three charts."""

    def test_the_page_leads_with_the_decision_and_fits(self):
        _, north, _ = Shared.copy(self)
        page = briefing.build(north, RID[JUL], 1)
        body = reports.detail(north, RID[JUL], 1)["body"]
        self.assertEqual((page["status"], len(page["charts"])), ("Approved", 3))
        self.assertLessEqual(briefing.words(page), briefing.MAX_WORDS)
        self.assertEqual(page["charts"][0]["title"], "Revenue rose while gross margin fell")
        self.assertIn("hypothesis", page["recommendations"][0]["benefit_label"])
        self.assertEqual(page["recommendations"][0]["check"], "Check gross margin for 2026-09: at least 38%.")
        self.assertEqual(briefing.check(page, body), [])
        for field, value, words in (("charts", page["charts"] * 2, "at most 3"), ("decision", "", "no decision"),
                                    ("headline", "Revenue reached $94,321.", "94321"),
                                    ("headline", "word " * 460, "one-page")):
            self.assertTrue(any(words in p for p in briefing.check({**page, field: value}, body)), (field, words))

    def test_a_steady_margin_is_not_titled_as_a_fall(self):
        _, _, south = Shared.copy(self)
        made = reports.generate(south, "ADVISORY", JUL, ["ENG-201"])
        page = briefing.build(south, made["report_id"], 1)
        self.assertEqual(page["status"], "Draft: not approved for the client")
        self.assertEqual(page["charts"][0]["title"], "Revenue and gross margin by month")

    def test_broken_a_causal_claim_is_held(self):
        _, north, _ = Shared.copy(self)
        page = briefing.build(north, RID[JUL], 1)
        body = reports.detail(north, RID[JUL], 1)["body"]
        self.assertNotEqual(briefing.check({**page, "headline": "Gross margin fell because of subcontractors."}, body), [])


class Assessments(unittest.TestCase):
    """5. Direction and target status are two answers."""

    def direction(self, now, before, measure="occupancy_pct", period="2026-09", prior="2026-08"):
        return assessments.direction(measure, now, before, period, prior)["status"]

    def test_direction_at_and_around_the_approved_margin(self):
        self.assertEqual(self.direction(92, 90), assessments.FAVORABLE)
        self.assertEqual(self.direction(91.9, 90), assessments.NO_CHANGE)
        self.assertEqual(self.direction(88, 90), assessments.ADVERSE)
        self.assertEqual(self.direction(97, 96, "collection_pct"), assessments.FAVORABLE)

    def test_gross_margin_needs_five_points_either_way(self):
        # Founder decision, December 21, 2026: 5 points, not the 2 points first recommended.
        for now, expected in ((40, assessments.FAVORABLE), (39.99, assessments.NO_CHANGE), (37, assessments.NO_CHANGE),
                              (30.01, assessments.NO_CHANGE), (30, assessments.ADVERSE)):
            self.assertEqual(self.direction(now, 35, "gross_margin_pct"), expected, now)

    def test_broken_history_is_unknown_and_unapproved_is_not_assessed(self):
        self.assertEqual(self.direction(None, 90), assessments.UNKNOWN)
        self.assertEqual(self.direction(92, None), assessments.UNKNOWN)
        self.assertEqual(self.direction(92, 90, prior="2026-07"), assessments.UNKNOWN)  # a held month is never skipped over
        self.assertEqual(self.direction(92, 90, period="2027-01", prior="2026-12"), assessments.FAVORABLE)
        proposed = assessments.margins()
        proposed["measures"]["gross_margin_pct"]["status"] = "proposed"
        self.assertEqual(assessments.direction("gross_margin_pct", 40, 30, "2026-08", "2026-07", proposed)["status"], assessments.NOT_ASSESSED)
        self.assertEqual(self.direction(40, 30, "invented"), assessments.NOT_ASSESSED)

    def test_target_status_uses_only_a_stated_target(self):
        target = {"comparison": "at_least", "value": 40, "unit": "%", "source": "client, July"}
        for value, expected in ((40, "Met"), (39.99, "Not met"), (None, "Unknown")):
            self.assertEqual(assessments.target_status(value, target)["status"], expected)
        self.assertEqual(assessments.target_status(40, None)["status"], "Not established")
        # A favorable change can still miss the target: neither answer implies the other.
        self.assertEqual((self.direction(39, 30), assessments.target_status(39, target)["status"]), (assessments.FAVORABLE, "Not met"))

    def test_broken_target_records_are_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            for args in (("near", 40, "client, July"), ("at_least", "40", "client, July"), ("at_least", 40, "")):
                with self.assertRaises(assessments.TargetError):
                    assessments.record_target(temp, "ENG-101", "gross_margin_pct", args[0], args[1], "%", args[2], "x")


FIELDS = {"action": "Ask for two quotes on every project job.", "decision_owner": "Operations director (fictional)",
          "expected_benefit": "Margin may recover part of its fall.", "measure": "gross_margin_pct", "comparison": "at_least",
          "expected_value": 38, "by_period": "2026-09", "limitations": "Assumes prices can be negotiated; not tested."}


class Recommendations(unittest.TestCase):
    """6. Permanent IDs, versions, an owner at the client and a labeled hypothesis."""

    def setUp(self):
        self.root, self.north, self.south = Shared.copy(self)
        self.finding = reports.detail(self.north, RID[JUL], 1)["body"]["findings"][0]["id"]

    def create(self, fields=None, kind="recommendation", role="consultant"):
        return recommendations.create(self.north, RID[JUL], 1, "services", role, "advisory.consultant1", self.finding, kind, fields or FIELDS)

    def test_versions_keep_the_id_and_need_a_new_review(self):
        rec = self.create()
        self.assertEqual(rec["id"], "REC-0002")
        self.assertIn("hypothesis", rec["benefit_label"].lower())
        recommendations.review(self.north, rec["id"], 1, "services", "analyst", "advisory.reviewer", "reviewed", "")
        rec = recommendations.revise(self.north, rec["id"], "services", "consultant", "advisory.consultant1", {**FIELDS, "expected_value": 39})
        self.assertEqual((rec["id"], rec["current"]["version"], rec["current"]["review"]), ("REC-0002", 2, None))
        self.assertNotIn(rec["id"], [r["id"] for r in recommendations.reviewed(self.north, RID[JUL])])
        self.assertEqual([v["expected_value"] for v in rec["versions"]], [38, 39])

    def test_information_request_when_evidence_is_insufficient(self):
        rec = self.create({k: FIELDS[k] for k in ("action", "decision_owner", "limitations")}, "information_request")
        self.assertEqual((rec["kind_label"], rec["current"]["expected_benefit"]), ("Information request", None))

    def answered(self, decision, suggestions=None):
        rec = self.create()
        recommendations.review(self.north, rec["id"], 1, "services", "analyst", "advisory.reviewer", "reviewed", "")
        return recommendations.decide(self.north, rec["id"], 1, decision, "Email from the director (fictional)", "advisory.partner", suggestions)

    def test_accepted_with_suggestions_keeps_the_clients_words(self):
        rec = self.answered("accepted_with_suggestions", "Start with the two largest jobs only.")
        self.assertEqual((rec["status"], rec["current"]["suggestions"]), ("accepted with suggestions", "Start with the two largest jobs only."))
        check = next(c for c in outcomes.check(self.north)["checks"] if c["recommendation"] == rec["id"])
        self.assertEqual((check["response"], check["result"], check["suggestions"]),
                         ("Accepted with suggestions", "Met", "Start with the two largest jobs only."))
        page = briefing.build(self.north, RID[JUL], 1)
        self.assertIn("Accepted with suggestions", [r["response"] for r in page["recommendations"]])

    def test_broken_suggestions_are_refused(self):
        refused(self, 400, self.answered, "accepted_with_suggestions")  # nothing written down
        refused(self, 400, self.answered, "declined", "But try something else.")
        refused(self, 400, self.answered, "accepted_with_suggestions", ["not text"])
        refused(self, 400, self.answered, "maybe")

    def test_a_report_database_from_before_suggestions_is_upgraded_once(self):
        with tempfile.TemporaryDirectory() as temp:
            with closing(reports._db(temp)) as db:
                current = db.execute("SELECT sql FROM sqlite_master WHERE name='rec_decisions'").fetchone()[0]
            old = Path(temp) / "old"
            old.mkdir()
            with closing(sqlite3.connect(old / "reports.sqlite")) as db:
                db.executescript(reports.SCHEMA)
                self.assertNotIn("suggestions", db.execute("SELECT sql FROM sqlite_master WHERE name='rec_decisions'").fetchone()[0])
            for _ in range(2):
                with closing(reports._db(old)) as db:
                    self.assertEqual(db.execute("SELECT sql FROM sqlite_master WHERE name='rec_decisions'").fetchone()[0], current)

    def test_broken_records_are_refused(self):
        refused(self, 400, self.create, {**FIELDS, "decision_owner": ""})
        refused(self, 400, self.create, {**FIELDS, "by_period": "2026-06"})  # a check must look forward
        refused(self, 403, self.create, FIELDS, role="analyst")
        rec = self.create()
        refused(self, 403, recommendations.review, self.north, rec["id"], 1, "services", "admin", "advisory.consultant1", "reviewed", "")
        refused(self, 409, recommendations.decide, self.north, rec["id"], 1, "accepted", "before review", "advisory.partner")
        with closing(sqlite3.connect(self.north / "reports.sqlite")) as db:
            for table in ("rec_versions", "rec_reviews", "rec_decisions"):
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(f"DELETE FROM {table}")


def approve(folder, rid, version):
    for to, role in (("ready_for_review", "admin"), ("under_review", "analyst"), ("verified", "analyst"), ("approved", "analyst")):
        reports.move(folder, rid, version, to, role, "tester", "ADVISORY", ["ENG-101"])


class Corrections(unittest.TestCase):
    """7. An approved report changes only through a recorded correction."""

    def setUp(self):
        self.root, self.north, _ = Shared.copy(self)

    def change_target(self):
        assessments.record_target(self.north, "ENG-101", "gross_margin_pct", "at_least", 41, "%", "Client corrected it in writing (fictional)", "x")

    def test_a_correction_makes_a_new_version_and_outdates_the_old_one(self):
        self.change_target()
        refused(self, 409, reports.generate, self.north, "ADVISORY", JUL, ["ENG-101"])  # no silent change (36A)
        cor = corrections.open_correction(self.north, RID[JUL], "source", True, "The client corrected its target.", "advisory.partner")
        made = reports.generate(self.north, "ADVISORY", JUL, ["ENG-101"], correction=cor["id"], actor="advisory.partner")
        self.assertEqual(made["version"], 2)
        self.assertIsNone(reports.detail(self.north, RID[JUL], 1)["superseded_by"])  # the old one stands until the new is approved
        approve(self.north, RID[JUL], 2)
        self.assertEqual(corrections.get(self.north, cor["id"])["status"], "approved; client admin not yet informed")  # 36B
        done = corrections.record_event(self.north, cor["id"], "client_informed", "Called the operations director (fictional)", "advisory.partner")
        self.assertEqual(done["status"], "complete")
        old = reports.detail(self.north, RID[JUL], 1)
        self.assertEqual(old["superseded_by"], 2)
        self.assertEqual(briefing.build(self.north, RID[JUL], 1)["status"], "Superseded: do not use for a decision")
        refused(self, 409, recommendations.decide, self.north, "REC-0001", 1, "declined", "an outdated basis", "advisory.partner")  # 36C
        self.assertTrue(outcomes.check(self.north)["checks"][0]["basis_outdated"])

    def test_broken_corrections_are_refused(self):
        refused(self, 400, corrections.open_correction, self.north, RID[JUL], "typo", True, "unknown category", "x")
        refused(self, 400, corrections.open_correction, self.north, RID[JUL], "calculation", False, "never immaterial", "x")
        cor = corrections.open_correction(self.north, RID[JUL], "narrative", False, "Clearer wording is needed.", "x")
        refused(self, 409, corrections.open_correction, self.north, RID[JUL], "narrative", False, "a second at once", "x")
        corrections.record_event(self.north, cor["id"], "withdrawn", "Not needed after all.", "x")
        with closing(sqlite3.connect(self.north / "reports.sqlite")) as db, self.assertRaises(sqlite3.IntegrityError):
            db.execute("DELETE FROM correction_events")

    def test_incident_order_is_enforced(self):
        store = accounts.Store(self.root / "accounts.sqlite")
        inc = store.open_incident("U-301", "ORG-3", "The wrong person saw a report (fictional).", [], "ENG-101", RID[JUL], 1)
        self.assertEqual((inc["status"], inc["client_informed"]), ("open, client not yet informed", False))
        refused(self, 409, store.incident_event, "U-301", "ORG-3", inc["id"], "closed", "too early")
        store.incident_event("U-301", "ORG-3", inc["id"], "contained", "Access revoked.")
        refused(self, 409, store.incident_event, "U-301", "ORG-3", inc["id"], "closed", "client not told")
        store.incident_event("U-301", "ORG-3", inc["id"], "client_informed", "Called the client.")
        self.assertEqual(store.incident_event("U-301", "ORG-3", inc["id"], "closed", "Done.")["status"], "closed")
        refused(self, 404, store.incident_event, "U-101", "ORG-1", inc["id"], "contained", "another firm")


    def test_the_client_is_told_the_same_day_or_it_shows_as_late(self):
        store = accounts.Store(self.root / "accounts.sqlite")
        inc = store.open_incident("U-301", "ORG-3", "The wrong person saw a report (fictional).", [], "ENG-101", RID[JUL], 1)
        self.assertFalse(inc["late"])
        opened = store._now()
        store._now = lambda: opened + timedelta(days=1)  # deliberately broken: nobody told the client that day
        self.assertTrue(store.incident("ORG-3", inc["id"])["late"])
        late = store.incident_event("U-301", "ORG-3", inc["id"], "client_informed", "Called the client a day later.")
        self.assertTrue(late["late"] and late["client_informed"])
        store._now = lambda: opened
        on_time = store.open_incident("U-301", "ORG-3", "Another report was seen (fictional).", [], "ENG-101", RID[JUL], 1)
        store.incident_event("U-301", "ORG-3", on_time["id"], "client_informed", "Called the client at once.")
        store._now = lambda: opened + timedelta(days=9)
        self.assertFalse(store.incident("ORG-3", on_time["id"])["late"])


class RuleVersions(unittest.TestCase):
    """A founder decision changes later checks only; an earlier check keeps the version it was made under."""

    def earlier(self):
        """ENG-201 as it stood before the decision: its check recorded under the proposed version."""
        root, _, _ = Shared.copy(self)
        store = accounts.Store(root / "accounts.sqlite")
        (root / "before").mkdir()
        folder = engagements.folder(root / "before", store.user("U-301")["organization"], store.engagement("ORG-3", "ENG-201"), create=True)
        services_sample.prepare(folder / "intake" / "incoming", "SVC-SOUTH")
        old = services.load_rules("2026-12-21-s1")
        with mock.patch.object(services, "load_rules", lambda version=None: old):
            orchestrator.run(folder, "SVC-SOUTH", "before", report_dir=root / "issues")
        return folder

    def test_an_earlier_check_is_kept_and_still_proves(self):
        folder = self.earlier()
        cutoff = services.cutoffs(folder)[0]
        before = services.checks(folder, cutoff)
        self.assertEqual(before[0]["rules_version"], "2026-12-21-s1")
        self.assertEqual(services.run(folder)["status"], "success")
        self.assertEqual(services.checks(folder, cutoff), before)
        self.assertTrue(services.proof(folder, cutoff, before[0]["key"])["matches"])
        self.assertTrue(services.approved_since("services.gross_margin", "2026-12-21-s1"))

    def test_new_checks_use_the_approved_setting(self):
        _, north, _ = Shared.copy(self)
        check = services.checks(north, JUL)[0]
        self.assertEqual((check["rules_version"], check["body"]["rule"]["status"]), ("2026-12-21-s2", "approved"))
        self.assertNotIn("proposed", json.dumps(check["body"]))
        self.assertFalse(briefing.build(north, RID[JUL], 1)["findings"][0]["proposed_setting"])

    def test_broken_a_missing_or_changed_rule_version_stops_the_run(self):
        folder = self.earlier()
        cutoff = services.cutoffs(folder)[0]
        real = services.load_rules
        with self.assertRaises(services.ChangedEvidence):
            real("2026-01-01-s0")
        changed = real("2026-12-21-s1")
        changed["rules"][0]["params"]["margin"] = 1  # an edited history file must not pass as the original
        with mock.patch.object(services, "load_rules", lambda version=None: changed if version == "2026-12-21-s1" else real(version)):
            self.assertEqual(services.run(folder)["status"], "failed")
            with self.assertRaises(services.ChangedEvidence):
                services.proof(folder, cutoff, services.checks(folder, cutoff)[0]["key"])


class Outcomes(unittest.TestCase):
    """8. Expected against actual, for one finished engagement."""

    def test_the_finished_example(self):
        _, north, _ = Shared.copy(self)
        c = outcomes.check(north)["checks"][0]
        self.assertEqual((c["baseline"]["value"], c["expected"]["value"], c["actual"]["value"]), (33.39, 38, 39.66))
        self.assertEqual((c["result"], c["target"]["status"]), ("Met", "Not met"))
        self.assertIn("not show", c["caveat"])

    def test_broken_no_later_records_is_unknown_not_a_guess(self):
        _, north, _ = Shared.copy(self)
        fields = {**FIELDS, "by_period": "2026-12"}
        rec = recommendations.create(north, RID[JUL], 1, "services", "consultant", "advisory.consultant1", None, "recommendation", fields)
        recommendations.review(north, rec["id"], 1, "services", "analyst", "advisory.reviewer", "reviewed", "")
        recommendations.decide(north, rec["id"], 1, "accepted", "by phone (fictional)", "advisory.partner")
        late = next(c for c in outcomes.check(north)["checks"] if c["recommendation"] == rec["id"])
        self.assertEqual((late["actual"]["value"], late["result"]), (None, "Unknown"))

    def test_the_demo_is_idempotent(self):
        root, north, _ = Shared.copy(self)
        before = backup._content(north / "reports.sqlite")
        engagements.demo(accounts.Store(root / "accounts.sqlite"), root, log=lambda _: None)
        self.assertEqual(backup._content(north / "reports.sqlite"), before)


class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "data"
        shutil.copytree(Shared.build().root, cls.root)
        (cls.root / "accounts.sqlite").unlink()
        settings = replace(config.load(), data=cls.root, report_dir=cls.root / "issues", verify_on_start=False, autotest_minutes=0)
        cls.server = autotest.PrivateServer(settings)
        cls.addClassCleanup(cls.server.close)

    def client(self, name):
        c = autotest.Client(self.server.url)
        c.sign_in(name, self.server.logins[name])
        return c

    def get(self, client, path, **query):
        return client.json(path + ("?" + urlencode(query) if query else ""))

    def post(self, client, path, **body):
        return client.json(path, method="POST", body=body)

    def test_isolation_revocation_and_incident(self):
        partner, one, two = (self.client(f"advisory.{n}") for n in ("partner", "consultant1", "consultant2"))
        outsider, operator = self.client("org1.admin"), self.client("operator")
        report = {"engagement": "ENG-101", "id": RID[JUL], "version": 1}
        self.assertEqual(self.get(one, "/api/reports/detail", **report)[0], 200)
        # The same refusal for another consultant, another organization, the operator and a missing engagement.
        paths = (("/api/engagements/detail", {"engagement": "ENG-101"}), ("/api/engagements/outcomes", {"engagement": "ENG-101"}),
                 ("/api/reports", {"engagement": "ENG-101"}), ("/api/reports/detail", report), ("/api/reports/briefing", report))
        for path, query in paths:
            for who in (two, outsider, operator):
                status, body = self.get(who, path, **query)
                self.assertIn(status, (403, 404), path)
                self.assertNotIn("Services Co", json.dumps(body))
            self.assertEqual(self.get(two, path, **query), self.get(two, path, **{**query, "engagement": "ENG-999"}))
        self.assertIn(self.get(two, "/api/reports/detail", id=RID[JUL], version=1)[0], (403, 404, 409))  # and without naming it
        for path, body in (("/api/engagements/run", {"engagement": "ENG-101"}),
                           ("/api/reports", {"engagement": "ENG-101", "cutoff": JUL}),
                           ("/api/corrections", {"engagement": "ENG-101", "id": RID[JUL], "category": "narrative", "material": False, "reason": "not theirs"})):
            self.assertIn(self.post(two, path, **body)[0], (403, 404), path)
        # Only the partner manages access; a consultant cannot grant it to themselves or see the team.
        grant = {"engagement": "ENG-101", "user": "U-303", "action": "grant", "reason": "self service"}
        self.assertEqual(self.post(two, "/api/engagements/access", **grant)[0], 403)
        self.assertEqual(self.get(two, "/api/org/members")[0], 403)
        self.assertEqual(self.get(two, "/api/incidents")[0], 403)
        # An access error becomes an incident that names who opened the report.
        status, made = self.post(partner, "/api/corrections", **{k: report[k] for k in ("engagement", "id")}, category="access",
                                 material=True, reason="Fictional: shown to the wrong person.")
        self.assertEqual(status, 200, made)
        self.assertIn("advisory.consultant1", [x["username"] for x in made["incident"]["exposure"]])
        # Revoking ends the consultant's session at once.
        status, _ = self.post(partner, "/api/engagements/access", engagement="ENG-101", user="U-302", action="revoke", reason="access error")
        self.assertEqual(status, 200)
        self.assertEqual(one.json("/api/me")[0], 401)
        again = self.client("advisory.consultant1")
        self.assertEqual(self.get(again, "/api/engagements/detail", engagement="ENG-101")[0], 404)
        with closing(sqlite3.connect(self.server.settings.accounts)) as db:
            self.assertGreater(db.execute("SELECT count(*) FROM audit_log WHERE action='engagement_refused'").fetchone()[0], 0)
        # The first incident keeps what was true when it opened; one opened after the revocation shows the access was gone.
        _, late = self.post(partner, "/api/corrections", engagement="ENG-101", id=RID[JUL], category="access",
                            material=True, reason="Fictional: a second look after revoking.")
        allowed = lambda inc: {x["authorized_now"] for x in inc["exposure"] if x["username"] == "advisory.consultant1"}
        self.assertEqual(allowed(late["incident"]), {False})
        first = next(i for i in self.get(partner, "/api/incidents")[1]["incidents"] if i["id"] == made["incident"]["id"])
        self.assertEqual(allowed(first), {True})

    def test_the_client_response_route_keeps_suggestions(self):
        partner = self.client("advisory.partner")
        body = {"engagement": "ENG-101", "id": RID[JUL], "version": 1, "recommendation": "REC-0001", "record_version": 1,
                "decision": "accepted_with_suggestions", "note": "Email from the director (fictional)"}
        self.assertEqual(self.post(partner, "/api/recommendations/decision", **body, suggestions="")[0], 400)
        status, page = self.post(partner, "/api/recommendations/decision", **body, suggestions="Try it on one job first.")
        self.assertEqual(status, 200, page)
        _, found = self.get(partner, "/api/engagements/outcomes", engagement="ENG-101")
        self.assertEqual((found["checks"][0]["response"], found["checks"][0]["suggestions"]), ("Accepted with suggestions", "Try it on one job first."))
        self.assertEqual(self.post(self.client("advisory.reviewer"), "/api/recommendations/decision", **body, suggestions="Not theirs to record.")[0], 403)

    def test_verify_methods_and_reviewer_limits(self):
        reviewer = self.client("advisory.reviewer")
        _, found = self.get(reviewer, "/api/reports/detail", engagement="ENG-101", id=RID[JUL], version=1)
        evidence = found["body"]["findings"][0]["evidence"]
        status, proof = self.get(reviewer, "/api/engagements/verify", engagement="ENG-101", cutoff=JUL, key=evidence["key"])
        self.assertEqual((status, proof["matches"], proof["months"][-1]["gross_margin_pct"]), (200, True, 33.39))
        self.assertEqual(self.get(reviewer, "/api/engagements/verify", engagement="ENG-101", cutoff=JUL, key="invented")[0], 404)
        self.assertEqual(self.post(reviewer, "/api/reports", engagement="ENG-201", cutoff=JUL)[0], 403)
        self.assertEqual(self.post(reviewer, "/api/engagements/run", engagement="ENG-201")[0], 403)
        self.assertEqual(self.get(reviewer, "/api/methods")[0], 200)
        self.assertEqual(self.get(self.client("org1.rentals"), "/api/methods")[0], 403)


class LiveCheck(unittest.TestCase):
    def test_the_auto_test_passes_and_reports_a_broken_margin_or_lost_suggestions(self):
        def outcome():
            return autotest.engagement_check(config.load())[2]()
        self.assertEqual(outcome()[0], "pass")
        unapproved = assessments.margins()
        unapproved["measures"]["gross_margin_pct"]["margin"] = 2
        with mock.patch.object(assessments, "margins", lambda *a: unapproved):
            self.assertEqual(outcome()[:2], ("fail", "a 2.82-point fall in gross margin was not judged against the approved 5 points"))
        real = recommendations.decide
        with mock.patch.object(recommendations, "decide", lambda *a: real(*a[:3], "accepted", *a[4:6])):
            self.assertIn("did not keep the client's words", outcome()[1])


class Backup(unittest.TestCase):
    def test_a_backup_holds_every_engagement(self):
        """An engagement's ledger, reports, targets and intake evidence must survive a restore."""
        root, north, _ = Shared.copy(self)
        target = root.parent / "target"
        target.mkdir()
        self.assertEqual([p.name for p in backup._engagements(root)], ["ENG-101", "ENG-201"])
        for where in backup._engagements(root):
            for name in backup.ENGAGEMENT_DATABASES:
                self.assertTrue((where / name).is_file() or (where.name, name) in (("ENG-201", "reports.sqlite"), ("ENG-201", "targets.sqlite")), (where.name, name))
        self.assertEqual({p.name for p in north.iterdir() if p.suffix == ".sqlite"}, set(backup.ENGAGEMENT_DATABASES))


if __name__ == "__main__":
    unittest.main()
