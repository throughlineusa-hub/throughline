"""Packages side by side: the file's checks, the client's choice and which package covers a request. Broken cases included."""

import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from throughline import packages, scope

REST = {"decision": "Decide which service to offer first.", "decision_owner": "Owner (fictional)", "goals": [
        {"area": "Service mix", "now": "Sells everything to everyone.", "goal": "Know what pays.", "measure": None}],
        "deliverables": [], "exclusions": [], "constraints": None, "acceptance": "The owner can explain the result.", "follow_up": "Review in September."}


class File(unittest.TestCase):
    def setUp(self):
        self.data = packages.load()

    def test_the_file_is_clean_and_every_line_shows_its_basis(self):
        self.assertEqual(packages.check(self.data), [])
        found = packages.compare(self.data)
        self.assertTrue(all(r["basis"] for r in found["lines"] + found["packages"]))
        self.assertEqual({tuple(r["basis"]) for r in found["lines"]}, {("Our assumption",)})  # no interview has confirmed a line yet

    def test_an_interview_finding_changes_the_basis_without_code(self):
        self.data["evidence"].append({"id": "I2", "kind": "customer_reported", "interviews": 2, "says": "Clients ask for a forecast after the review."})
        next(r for r in self.data["lines"] if r["id"] == "forecast")["evidence"] = ["I2"]
        self.assertEqual(packages.check(self.data), [])
        row = next(r for r in packages.compare(self.data)["lines"] if r["id"] == "forecast")
        self.assertEqual(row["basis"], ["Customer-reported (2 interviews)"])
        self.data["evidence"].append({"id": "F1", "kind": "founder_decision", "decision": "2026-12-22--packages", "says": "The founder chose this."})
        self.assertEqual(packages.check(self.data), [])

    def test_broken_files_are_refused(self):
        def change(path, value):
            data = copy.deepcopy(self.data)
            spot = data
            for k in path[:-1]:
                spot = spot[k]
            spot[path[-1]] = value
            return data
        broken = {"a price": change(("lines", 0, "text"), "One briefing for $500"),
                  "a client": change(("evidence", 1, "says"), "Fictional Studio LLC wanted more."),
                  "an email": change(("note",), "Ask jo@example.com"),
                  "no evidence": change(("lines", 0, "evidence"), []),
                  "unknown evidence": change(("lines", 0, "evidence"), ["I9"]),
                  "a finding without a count": change(("evidence", 1), {"id": "I1", "kind": "customer_reported", "says": "Something."}),
                  "an assumption that counts interviews": change(("evidence", 0, "interviews"), 3),
                  "an unnamed decision": change(("evidence", 0, "kind"), "founder_decision"),
                  "an unknown kind": change(("evidence", 0, "kind"), "verified"),
                  "an unknown line": change(("packages", 0, "includes"), ["briefing", "invented"]),
                  "an excluded line inside a package": change(("packages", 0, "includes"), ["set_prices"]),
                  "a twin package": change(("packages", 0, "includes"), self.data["packages"][1]["includes"]),
                  "a twin name": change(("packages", 0, "name"), "Margin review"),
                  "one package": change(("packages",), self.data["packages"][:1]),
                  "four packages": change(("packages",), self.data["packages"] + [{**self.data["packages"][0], "id": "tiny", "name": "Tiny", "includes": ["briefing"]}]),
                  "twin wording": change(("lines", 0, "text"), self.data["lines"][1]["text"]),
                  "an extra key": {**self.data, "price": 5}, "no version": change(("version",), "2"), "not a file": []}
        for name, data in broken.items():
            with self.subTest(name):
                self.assertTrue(packages.check(data))

    def test_broken_an_unreadable_file_is_refused_in_words(self):
        with tempfile.TemporaryDirectory() as temp:
            for text in (None, "{", json.dumps({**self.data, "packages": []})):
                path = Path(temp) / "packages.json"
                if text is not None:
                    path.write_text(text, encoding="utf-8")
                with mock.patch.object(packages, "FILE", path), self.assertRaises(scope.ScopeError) as caught:
                    scope.view(Path(temp))
                self.assertEqual(caught.exception.status, 409)


class Choice(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder, self.data = Path(temp.name), packages.load()
        patch = mock.patch.object(scope, "_goals", lambda *a: [])
        patch.start()
        self.addCleanup(patch.stop)

    def save(self, package="review", lines=None, **changes):
        lines = next(p["includes"] for p in self.data["packages"] if p["id"] == package) if lines is None else lines
        return scope.save_page(self.folder, {**REST, "choice": {"package": package, "lines": lines}, **changes}, "consultant")["pages"][-1]

    def agree(self, version=1):
        scope.sign(self.folder, version, "firm", "Partner", None, "partner", "admin")
        return scope.sign(self.folder, version, "client", "Owner", "One page and one call to explain it.", "consultant", "consultant", "No forecast and no prices.")

    def ask(self, line, kind="extra"):
        rid = scope.request(self.folder, "Could you also do this?", "Owner", "2026-07-14", "consultant")["tracker"]["requests"][-1]["id"]
        return scope.sort(self.folder, rid, kind, "Compared with the page.", "consultant", line)["tracker"]["requests"][-1]

    def refused(self, status, call, *args, **kwargs):
        with self.assertRaises(scope.ScopeError) as caught:
            call(*args, **kwargs)
        self.assertEqual(caught.exception.status, status, caught.exception)

    def test_every_package_fills_both_sides_with_nothing_missing(self):
        every = {r["text"] for r in self.data["lines"] + self.data["never"]}
        for p in self.data["packages"]:
            body = self.save(p["id"])["body"]
            self.assertEqual(body["package"], p["name"])
            inside = [d["text"] for d in body["deliverables"]]
            self.assertEqual(len(inside), len(p["includes"]))
            self.assertEqual((set(inside) | set(body["exclusions"]), set(inside) & set(body["exclusions"])), (every, set()))

    def test_a_change_from_the_standard_package_is_shown(self):
        body = self.save(lines=["briefing", "margin_by_line", "questions", "last_year"], deliverables=["A short memo"], exclusions=["Travel"])["body"]
        self.assertEqual((body["choice"]["brought_in"], body["choice"]["taken_out"], body["choice"]["added"]),
                         (["Comparison with last year"], ["One walkthrough with an analyst"], ["A short memo"]))
        self.assertIn("One walkthrough with an analyst", body["exclusions"])
        self.assertIn("Travel", body["exclusions"])

    def test_broken_choices_are_refused(self):
        for choice in ("review", {}, {"package": "review"}, {"package": "gold", "lines": ["briefing"]}, {"package": "review", "lines": ["invented"]},
                       {"package": "review", "lines": ["set_prices"]}, {"package": "review", "lines": ["briefing", "briefing"]},
                       {"package": "review", "lines": []}, {"package": "review", "lines": [["briefing"]]}, {"package": "review", "lines": ["briefing"], "price": 5}):
            with self.subTest(choice=choice):
                self.refused(400, scope.save_page, self.folder, {**REST, "choice": choice}, "consultant")
        self.refused(400, self.save, exclusions=["one walkthrough with an ANALYST"])  # included and left out at once

    def test_an_extra_shows_the_package_that_covers_it(self):
        self.save("check")
        self.agree()
        self.assertEqual(self.ask("questions")["match"]["covered_by"], ["Margin review", "Margin review with outlook"])
        self.assertEqual(self.ask("forecast")["match"]["covered_by"], ["Margin review with outlook"])
        self.assertEqual(self.ask("marketing")["match"]["covered_by"], [])
        self.assertIsNone(self.ask(scope.UNLISTED)["match"]["text"])
        self.ask(None)
        c = scope.view(self.folder)["tracker"]["counts"]
        self.assertEqual([c[k] for k in ("extra", "in_larger_package", "in_no_package", "not_listed", "not_matched")], [5, 2, 1, 1, 1])

    def test_broken_a_line_that_contradicts_the_signed_page_is_refused(self):
        self.save()
        self.agree()
        self.refused(409, self.ask, "walkthrough")  # called extra, but the page includes it
        self.refused(409, self.ask, "forecast", "included")  # called included, but the page leaves it out
        self.refused(400, self.ask, "invented")
        self.assertEqual([r["kind"] for r in scope.view(self.folder)["tracker"]["requests"]], [None] * 3)  # a refused sort leaves nothing behind
        self.refused(409, scope.match, self.folder, "REQ-0001", "forecast", "consultant")  # not sorted yet

    def test_new_packages_never_change_a_signed_page_or_an_earlier_match(self):
        self.save("check")
        self.agree()
        self.ask("forecast")
        before = scope.view(self.folder)
        later = copy.deepcopy(self.data)
        later["version"] = "2026-12-30.1"
        later["packages"][1]["includes"] = later["packages"][1]["includes"] + ["forecast"]
        later["lines"][0]["text"] = "A two-page briefing"
        with mock.patch.object(packages, "load", lambda *a: later):
            self.assertEqual(scope.view(self.folder), before)
            self.assertEqual(self.ask("forecast")["match"], before["tracker"]["requests"][0]["match"])
            self.assertEqual(self.save("review")["body"]["deliverables"][0], {"id": "D1", "text": "One-page briefing for the decision maker"})
            with tempfile.TemporaryDirectory() as temp:  # a new engagement gets the new packages
                self.assertEqual(scope.view(Path(temp))["packages"]["version"], "2026-12-30.1")


if __name__ == "__main__":
    unittest.main()
