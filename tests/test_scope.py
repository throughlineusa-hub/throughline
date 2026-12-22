"""Engagement scope: the kickoff page, the package tracker and the goal view, each with deliberately broken cases."""

import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

from tests import test_engagements as base
from throughline import assessments, autotest, backup, config, engagements, scope

PAGE = {"decision": "Decide which service to offer first.", "decision_owner": "Owner (fictional)", "package": "Margin review",
        "goals": [{"area": "Service mix", "now": "Sells everything to everyone.", "goal": "Know what pays.", "measure": "gross_margin_pct"}],
        "deliverables": ["One-page briefing", "Supporting calculation", "One walkthrough"], "exclusions": ["A price list"],
        "constraints": None, "acceptance": "The owner can explain the result.", "follow_up": "Review in September."}
WORDS = "One page on margins and a call to go through it."
OUT = "No new price list."


def setUpModule():
    base.Shared.root = None  # another module may have removed its copy already
    base.Shared.build()


def tearDownModule():
    base.Shared.root = None  # the shared example is removed with this module; the next one builds its own


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def refused(self, status, call, *args):
        with self.assertRaises(scope.ScopeError) as caught:
            call(self.folder, *args)
        self.assertEqual(caught.exception.status, status, caught.exception)

    def page(self, **changes):
        with mock.patch.object(scope, "_goals", lambda *a: []):
            return scope.save_page(self.folder, {**PAGE, **changes}, "consultant")

    def agree(self, version=1):
        scope.sign(self.folder, version, "firm", "Partner", None, "partner", "admin")
        return scope.sign(self.folder, version, "client", "Owner", WORDS, "consultant", "consultant", OUT)


class Unit(Case):
    """Records only; the goal figures have their own tests on the finished example."""

    def setUp(self):
        super().setUp()
        patch = mock.patch.object(scope, "_goals", lambda *a: [])
        patch.start()
        self.addCleanup(patch.stop)


class KickoffPage(Unit):
    def test_reading_creates_nothing(self):
        self.assertEqual(scope.view(self.folder)["pages"], [])
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_agreed_only_with_both_sign_offs(self):
        self.page()
        self.assertFalse(scope.sign(self.folder, 1, "firm", "Partner", None, "partner", "admin")["pages"][0]["agreed"])
        self.assertIsNone(scope.view(self.folder)["tracker"])
        found = scope.sign(self.folder, 1, "client", "Owner", WORDS, "consultant", "consultant", OUT)
        self.assertTrue(found["pages"][0]["agreed"])
        self.assertEqual(found["tracker"]["counts"]["bought"], 3)

    def test_broken_sign_offs_are_refused(self):
        self.refused(409, scope.sign, 1, "firm", "Partner", None, "partner", "admin")  # no page yet
        self.page()
        self.refused(403, scope.sign, 1, "firm", "Consultant", None, "consultant", "consultant")
        self.refused(400, scope.sign, 1, "client", "Owner", "", "consultant", "consultant", OUT)  # the client's own words are missing
        self.refused(400, scope.sign, 1, "client", "Owner", "ok", "consultant", "consultant", OUT)
        self.refused(400, scope.sign, 1, "client", "Owner", WORDS, "consultant", "consultant")  # nothing said about what is left out
        self.refused(400, scope.sign, 1, "firm", "Partner", None, "partner", "admin", OUT)
        self.refused(400, scope.sign, 1, "vendor", "Owner", WORDS, "consultant", "consultant", OUT)
        self.agree()
        self.refused(409, scope.sign, 1, "client", "Owner", WORDS, "consultant", "consultant", OUT)  # twice
        self.page(package="Larger review")
        self.refused(409, scope.sign, 1, "firm", "Partner", None, "partner", "admin")  # an old version

    def test_a_new_version_keeps_the_old_one_and_waits_for_both(self):
        self.page()
        self.agree()
        found = self.page(deliverables=["Supporting calculation", "One-page briefing", "Two web pages"])
        self.assertEqual([d["id"] for d in found["pages"][1]["body"]["deliverables"]], ["D2", "D1", "D4"])
        self.assertEqual(found["pages"][0]["body"]["deliverables"][2], {"id": "D3", "text": "One walkthrough"})
        self.assertEqual(found["tracker"]["version"], 1)
        self.assertIn("The tracker follows version 1 until then.", found["waiting"])
        self.assertEqual(self.agree(2)["tracker"]["version"], 2)

    def test_broken_pages_are_refused(self):
        for change in ({"goals": []}, {"deliverables": []}, {"exclusions": []}, {"decision": ""}, {"decision_owner": None},
                       {"deliverables": ["Same thing", "Same thing"]}, {"deliverables": ["x" * 201]}, {"deliverables": ["Item %d" % i for i in range(13)]},
                       {"goals": [{**PAGE["goals"][0], "measure": "invented"}]}, {"goals": [{**PAGE["goals"][0], "measure": ["a"]}]},
                       {"price": "100"}, {"goals": PAGE["goals"] * 5}, {"package": 7}):
            with self.subTest(change=change):
                self.refused(400, scope.save_page, {**PAGE, **change}, "consultant")
        self.refused(400, scope.save_page, None, "consultant")
        self.page()
        self.refused(409, scope.save_page, PAGE, "consultant")  # nothing changed

    def test_dates_are_optional_and_checked(self):
        body = self.page(starts="2026-07-01", due="2026-07-17")["pages"][0]["body"]
        self.assertEqual((body["starts"], body["due"]), ("2026-07-01", "2026-07-17"))
        self.assertIsNone(self.page()["pages"][-1]["body"]["due"])
        for bad in ({"starts": "July 1"}, {"due": "2026-02-30"}, {"starts": 20260701}, {"starts": "2026-07-17", "due": "2026-07-01"}):
            with self.assertRaises(scope.ScopeError) as caught:
                self.page(**bad)
            self.assertEqual(caught.exception.status, 400, bad)

    def test_broken_a_delivered_item_cannot_leave_the_page(self):
        self.page()
        self.agree()
        scope.deliver(self.folder, "D1", "delivered", "Handed to the owner.", "consultant")
        self.refused(409, scope.save_page, {**PAGE, "deliverables": ["Supporting calculation"]}, "consultant")


class Tracker(Unit):
    def setUp(self):
        super().setUp()
        self.page()
        self.agree()

    def ask(self, kind=None):
        found = scope.request(self.folder, "Refresh our website too.", "Owner", "2026-07-14", "consultant")
        rid = found["tracker"]["requests"][-1]["id"]
        if kind:
            scope.sort(self.folder, rid, kind, "Decided from the exclusions.", "consultant")
        return rid

    def status(self, rid):
        return next(r for r in scope.view(self.folder)["tracker"]["requests"] if r["id"] == rid)

    def test_delivered_left_and_returned(self):
        scope.deliver(self.folder, "D1", "delivered", "Handed to the owner.", "consultant")
        scope.deliver(self.folder, "D1", "accepted", "Owner said yes.", "consultant")
        c = scope.view(self.folder)["tracker"]["counts"]
        self.assertEqual((c["bought"], c["delivered"], c["left"], c["accepted"]), (3, 1, 2, 1))
        scope.deliver(self.folder, "D1", "returned", "Owner found a mistake.", "consultant")
        c = scope.view(self.folder)["tracker"]["counts"]
        self.assertEqual((c["delivered"], c["left"], c["accepted"]), (0, 3, 0))

    def test_broken_deliveries_are_refused(self):
        self.refused(404, scope.deliver, "D9", "delivered", "Handed over.", "consultant")
        self.refused(409, scope.deliver, "D1", "accepted", "Owner said yes.", "consultant")
        self.refused(409, scope.deliver, "D1", "returned", "Owner said no.", "consultant")
        self.refused(400, scope.deliver, "D1", "invoiced", "Handed over.", "consultant")
        self.refused(400, scope.deliver, "D1", "delivered", "", "consultant")
        scope.deliver(self.folder, "D1", "delivered", "Handed over.", "consultant")
        self.refused(409, scope.deliver, "D1", "delivered", "Handed over.", "consultant")

    def test_the_software_never_sorts_a_request(self):
        rid = self.ask()
        self.assertEqual((self.status(rid)["kind"], self.status(rid)["status"]), (None, scope.UNSORTED))
        self.refused(409, scope.answer, rid, "declined", "Owner agreed by email.", "consultant")

    def test_an_extra_stays_not_agreed_until_answered(self):
        rid = self.ask("extra")
        self.assertEqual(self.status(rid)["status"], "Extra: not agreed yet")
        self.assertEqual(scope.view(self.folder)["tracker"]["counts"]["not_agreed"], 1)
        scope.answer(self.folder, rid, "declined", "Owner agreed by email, July 15.", "consultant")
        self.assertEqual((self.status(rid)["status"], self.status(rid)["page_outdated"]), ("Extra: not going ahead", False))
        self.refused(409, scope.answer, rid, "absorbed", "Changed our mind later.", "consultant")
        self.refused(409, scope.sort, rid, "included", "Changed our mind.", "consultant")

    def test_a_correction_is_not_an_extra(self):
        rid = self.ask("extra")
        scope.sort(self.folder, rid, "correction", "It was our own mistake.", "consultant")
        c = scope.view(self.folder)["tracker"]["counts"]
        self.assertEqual((c["extra"], c["not_agreed"], len(self.status(rid)["sorts"])), (0, 0, 2))
        self.refused(409, scope.answer, rid, "declined", "Owner agreed by email.", "consultant")

    def test_a_swap_flags_the_page_until_a_new_version_is_signed(self):
        rid = self.ask("extra")
        scope.answer(self.folder, rid, "swapped", "Owner agreed by email, July 15.", "consultant", "D3")
        self.assertTrue(self.status(rid)["page_outdated"])
        self.page(deliverables=PAGE["deliverables"][:2] + ["Two web pages"])
        self.assertTrue(self.status(rid)["page_outdated"])  # a draft does not settle it
        self.agree(2)
        self.assertFalse(self.status(rid)["page_outdated"])

    def test_broken_answers_are_refused(self):
        rid, note = self.ask("extra"), "Owner agreed by email, July 15."
        self.refused(404, scope.answer, "REQ-9999", "declined", note, "consultant")
        self.refused(400, scope.answer, rid, "swapped", note, "consultant")
        self.refused(400, scope.answer, rid, "declined", note, "consultant", "D1")
        self.refused(400, scope.answer, rid, "declined", "yes", "consultant")
        self.refused(404, scope.answer, rid, "swapped", note, "consultant", "D9")
        scope.deliver(self.folder, "D1", "delivered", "Handed over.", "consultant")
        self.refused(409, scope.answer, rid, "swapped", note, "consultant", "D1")
        self.refused(400, scope.request, "A long call.", "Owner", "July 14", "consultant")
        self.refused(400, scope.request, "A long call.", "Owner", "2026-02-30", "consultant")

    def test_unknown_hours_are_not_zero_and_belong_to_no_person(self):
        first, second, third = self.ask("extra"), self.ask("extra"), self.ask("extra")
        c = scope.view(self.folder)["tracker"]["counts"]
        self.assertEqual((c["hours"], c["hours_unknown"]), (None, 3))
        scope.record_hours(self.folder, first, 1, None, "consultant")
        scope.record_hours(self.folder, first, 1.5, "Finished it.", "consultant")  # so far, not in addition
        scope.record_hours(self.folder, second, 0, "Nothing started.", "consultant")
        c = scope.view(self.folder)["tracker"]["counts"]
        self.assertEqual((c["hours"], c["hours_without_agreement"], c["hours_unknown"]), (1.5, 1.5, 1))
        self.assertEqual([self.status(r)["hours"] for r in (first, second, third)], [1.5, 0, None])
        self.assertEqual(len(self.status(first)["hours_history"]), 2)
        scope.answer(self.folder, first, "agreed_separately", "Owner agreed by email, July 15.", "consultant")
        c = scope.view(self.folder)["tracker"]["counts"]
        self.assertEqual((c["hours"], c["hours_without_agreement"]), (1.5, 0))
        self.assertFalse([k for k in c if "person" in k or "consultant" in k])

    def test_broken_hours_are_refused(self):
        rid = self.ask("extra")
        for wrong in (-1, 201, 0.1, True, "2", None, [1], float("nan"), float("inf")):
            with self.subTest(wrong=wrong):
                self.refused(400, scope.record_hours, rid, wrong, None, "consultant")
        self.refused(404, scope.record_hours, "REQ-9999", 1, None, "consultant")
        self.refused(409, scope.record_hours, self.ask("correction"), 1, None, "consultant")
        self.refused(409, scope.record_hours, self.ask(), 1, None, "consultant")

    def test_minutes_kept_by_an_earlier_version_still_count(self):
        rid = self.ask("extra")
        with closing(sqlite3.connect(self.folder / scope.DB)) as db, db:
            db.execute("INSERT INTO answers (request, version, answer, note, minutes, actor, at) VALUES (?,1,'absorbed','Done once.',90,'c','t')", (rid,))
        self.assertEqual(self.status(rid)["hours"], 1.5)

    def test_broken_records_cannot_be_edited_or_deleted(self):
        rid = self.ask("extra")
        scope.answer(self.folder, rid, "declined", "Owner agreed by email.", "consultant")
        scope.deliver(self.folder, "D1", "delivered", "Handed over.", "consultant")
        scope.match(self.folder, rid, "marketing", "consultant")
        scope.record_hours(self.folder, rid, 1, None, "consultant")
        with closing(sqlite3.connect(self.folder / scope.DB)) as db:
            for table in scope.TABLES:
                for statement in (f"DELETE FROM {table}", f"UPDATE {table} SET actor='someone else'"):
                    with self.subTest(statement=statement), self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                        db.execute(statement)

    def test_broken_nothing_is_tracked_before_agreement(self):
        with tempfile.TemporaryDirectory() as temp:
            self.folder = Path(temp)
            self.page()
            self.refused(409, scope.deliver, "D1", "delivered", "Handed over.", "consultant")
            self.refused(409, scope.request, "Something more.", "Owner", "2026-07-14", "consultant")


class Goals(unittest.TestCase):
    def test_the_worked_examples(self):
        """ENG-101: 45.42% in January, 39.66% in September, a stated target of at least 40%: a gap of 0.34 points."""
        _, north, south = base.Shared.copy(self)
        margin, words = scope.view(north)["goals"]
        r = margin["records"]
        self.assertEqual((r["start"], r["now"]), ({"period": "2026-01", "value": 45.42}, {"period": "2026-09", "value": 39.66}))
        self.assertEqual((r["target"]["value"], r["status"], r["gap"]), (40, "Not met", 0.34))
        self.assertIsNone(words["records"])  # no figure was chosen, so none is shown
        r = scope.view(south)["goals"][0]["records"]
        self.assertEqual((r["target"], r["status"], r["gap"], r["now"]["value"]), (None, "Not established", None, 52.78))

    def test_a_met_target_has_no_gap(self):
        _, _, south = base.Shared.copy(self)
        assessments.record_target(south, "ENG-201", "gross_margin_pct", "at_least", 50, "%", "Studio owner (fictional)", "consultant")
        r = scope.view(south)["goals"][0]["records"]
        self.assertEqual((r["status"], r["gap"]), ("Met", 0))


class Demo(unittest.TestCase):
    def test_a_first_version_workspace_moves_to_a_package_once(self):
        """The live example before packages existed: one page written by hand, two requests, minutes kept on an answer."""
        _, _, south = base.Shared.copy(self)
        new = scope.view(south)["tracker"]
        (south / scope.DB).unlink()
        with mock.patch.object(engagements, "_demo_package", lambda *a: None):
            engagements.demo_scope(south, "ENG-201", log=lambda _: None)
        self.assertIsNone(scope.view(south)["pages"][-1]["body"].get("choice"))
        engagements.demo_scope(south, "ENG-201", log=lambda _: None)
        self.assertEqual(scope.view(south)["tracker"]["counts"], new["counts"])
        before = backup._content(south / scope.DB)
        engagements.demo_scope(south, "ENG-201", log=lambda _: None)
        self.assertEqual(backup._content(south / scope.DB), before)

    def test_broken_the_demo_never_changes_a_persons_page(self):
        _, _, south = base.Shared.copy(self)
        (south / scope.DB).unlink()
        with mock.patch.object(engagements, "_demo_package", lambda *a: None):
            engagements.demo_scope(south, "ENG-201", log=lambda _: None)
        scope.sort(south, "REQ-0002", "extra", "Sorted again by a person.", "advisory.consultant2")
        before = backup._content(south / scope.DB)
        engagements.demo_scope(south, "ENG-201", log=lambda _: None)
        self.assertEqual(backup._content(south / scope.DB), before)

    def test_a_repeat_changes_nothing_and_a_finished_example_is_filled_once(self):
        root, north, south = base.Shared.copy(self)
        before = [backup._content(f / scope.DB) for f in (north, south)]
        store = base.accounts.Store(root / "accounts.sqlite")
        engagements.demo(store, root, log=lambda _: None)
        self.assertEqual([backup._content(f / scope.DB) for f in (north, south)], before)
        reports = backup._content(north / "reports.sqlite")
        (north / scope.DB).unlink()  # a workspace finished before this feature existed
        engagements.demo(store, root, log=lambda _: None)
        self.assertEqual(scope.view(north)["tracker"]["counts"]["accepted"], 4)
        self.assertEqual(backup._content(north / "reports.sqlite"), reports)

    def test_every_example_name_is_labeled_fictional(self):
        _, north, south = base.Shared.copy(self)
        for folder in (north, south):
            found = scope.view(folder)
            for text in [s["name"] for p in found["pages"] for s in p["signoffs"].values()] + [r["asked_by"] for r in found["tracker"]["requests"]]:
                self.assertIn("(fictional)", text)


class Server(base.Server):
    """The same private server as the engagement tests, for the scope routes only."""
    test_isolation_revocation_and_incident = test_the_client_response_route_keeps_suggestions = None
    test_verify_methods_and_reviewer_limits = None
    PATH = "/api/engagements/scope"

    def writes(self, engagement):
        return (("/page", {"fields": PAGE}), ("/sign", {"version": 1, "party": "client", "name": "Owner", "words": WORDS, "excluded": OUT}),
                ("/deliver", {"deliverable": "D1", "event": "delivered", "note": "Handed over."}),
                ("/request", {"text": "Something more.", "asked_by": "Owner", "asked_on": "2026-07-14"}),
                ("/sort", {"request": "REQ-0001", "kind": "extra", "reason": "Not on the page.", "line": None}),
                ("/answer", {"request": "REQ-0002", "answer": "declined", "note": "Owner agreed by email.", "deliverable": None}),
                ("/match", {"request": "REQ-0001", "line": "forecast"}), ("/hours", {"request": "REQ-0001", "hours": 1, "note": None}))

    def test_access_follows_the_engagement(self):
        one, two, reviewer = (self.client(f"advisory.{n}") for n in ("consultant1", "consultant2", "reviewer"))
        others = [self.client("org1.admin"), self.client("operator")]
        self.assertEqual(self.get(two, self.PATH, engagement="ENG-201")[0], 200)
        missing = self.get(one, self.PATH, engagement="ENG-999")
        self.assertEqual(self.get(one, self.PATH, engagement="ENG-201"), missing)
        for who in others:
            self.assertIn(self.get(who, self.PATH, engagement="ENG-201")[0], (403, 404))
        status, seen = self.get(reviewer, self.PATH, engagement="ENG-201")
        self.assertEqual((status, seen["can"]), (200, {"edit": False, "sign_firm": False}))
        before = self.get(two, self.PATH, engagement="ENG-201")
        for path, body in self.writes("ENG-201"):
            for who in (one, reviewer, *others):
                self.assertIn(self.post(who, self.PATH + path, engagement="ENG-201", **body)[0], (403, 404), path)
        self.assertEqual(self.get(two, self.PATH, engagement="ENG-201"), before)

    def test_a_consultant_records_and_cannot_sign_for_the_firm(self):
        two = self.client("advisory.consultant2")
        body = {"engagement": "ENG-201", "text": "One more chart, please.", "asked_by": "Owner (fictional)", "asked_on": "2026-07-14"}
        status, found = self.post(two, self.PATH + "/request", **body)
        self.assertEqual((status, found["tracker"]["requests"][-1]["status"]), (200, "Not sorted yet"))
        self.assertEqual(found["tracker"]["requests"][-1]["actor"], "advisory.consultant2")
        self.assertEqual(self.post(two, self.PATH + "/request", **body, actor="advisory.partner")[0], 400)
        self.assertEqual(self.post(two, self.PATH + "/sign", engagement="ENG-201", version=1, party="firm", name="Me", words=None, excluded=None)[0], 403)
        self.assertEqual(self.post(two, self.PATH + "/page", engagement="ENG-201", fields=[])[0], 400)
        for wrong in (None, 5, ["D1"], {"a": 1}):
            self.assertIn(self.post(two, self.PATH + "/answer", engagement="ENG-201", request="REQ-0002", answer="swapped", note="Owner agreed by email.",
                                    deliverable=wrong)[0], (400, 404))
            self.assertIn(self.post(two, self.PATH + "/deliver", engagement="ENG-201", deliverable=wrong, event="delivered", note="Handed over.")[0], (400, 404))
            self.assertIn(self.post(two, self.PATH + "/sort", engagement="ENG-201", request=wrong, kind="extra", reason="Not on the page.", line=None)[0], (400, 404))
            self.assertEqual(self.post(two, self.PATH + "/match", engagement="ENG-201", request="REQ-0002", line=wrong)[0], 400)
            self.assertEqual(self.post(two, self.PATH + "/hours", engagement="ENG-201", request="REQ-0002", hours="1" if wrong == 5 else wrong, note=None)[0], 400)
            self.assertEqual(self.post(two, self.PATH + "/page", engagement="ENG-201", fields={**PAGE, "choice": {"package": wrong, "lines": wrong}})[0], 400)
        with closing(sqlite3.connect(self.server.settings.accounts)) as db:
            seen = {a for a, in db.execute("SELECT DISTINCT action FROM audit_log WHERE target='ENG-201'")}
        self.assertLessEqual({"scope_recorded"}, seen)

    def test_the_firm_sees_hours_only_for_engagements_it_can_open(self):
        seen = lambda name: self.get(self.client(name), "/api/packages")  # noqa: E731
        status, all_ = seen("advisory.partner")
        self.assertEqual((status, [e["id"] for e in all_["engagements"]], len(all_["packages"]["packages"])), (200, ["ENG-101", "ENG-201"], 3))
        self.assertEqual([e["id"] for e in seen("advisory.consultant2")[1]["engagements"]], ["ENG-201"])
        self.assertNotIn("Services Co", json.dumps(seen("advisory.consultant2")[1]))
        for name in ("org1.admin", "org1.rentals", "operator"):
            self.assertEqual(seen(name)[0], 403, name)

    def test_broken_a_finished_engagement_is_read_only(self):
        partner = self.client("advisory.partner")
        self.assertEqual(self.post(partner, "/api/engagements/finish", engagement="ENG-101", reason="Fictional: work is done.")[0], 200)
        status, found = self.get(partner, self.PATH, engagement="ENG-101")
        self.assertEqual((status, found["can"]["edit"]), (200, False))
        for path, body in self.writes("ENG-101"):
            self.assertEqual(self.post(partner, self.PATH + path, engagement="ENG-101", **body)[0], 403, path)


class LiveCheck(unittest.TestCase):
    def test_a_request_sorted_by_the_software_is_reported(self):
        real = scope.request

        def guess(folder, text, asked_by, asked_on, actor):
            found = real(folder, text, asked_by, asked_on, actor)
            return scope.sort(folder, found["tracker"]["requests"][-1]["id"], "included", "Guessed by the software.", actor)
        with mock.patch.object(scope, "request", guess):
            status, message, _ = autotest.engagement_check(config.load())[2]()
        self.assertEqual((status, message), ("fail", "a new client request was not left for a person to sort"))


if __name__ == "__main__":
    unittest.main()
