"""Local server, organization access and auto-test reporting: python3 -m unittest tests.test_server -v"""

import json
import re
import sqlite3
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from throughline import access, accounts, autotest, config, results, server
from throughline.__main__ import demo


class SettingsTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dotenv = Path(temp.name) / ".env"

    def load(self, **env):
        return config.load(env, self.dotenv)

    def test_defaults_are_local(self):
        s = self.load()
        self.assertEqual((s.host, s.port, s.session_minutes, s.autotest_minutes), ("127.0.0.1", 8765, 60, 0))
        self.assertEqual(s.report_dir, s.data / "issues")
        self.assertEqual(s.accounts, s.data / "accounts.sqlite")

    def test_session_variables_win_over_dotenv(self):
        self.dotenv.write_text("# local\nTHROUGHLINE_PORT=9000\nexport THROUGHLINE_AUTOTEST_MINUTES='15'\n")
        self.assertEqual(self.load().port, 9000)
        self.assertEqual(self.load().autotest_minutes, 15)
        self.assertEqual(self.load(THROUGHLINE_PORT="9100").port, 9100)

    def test_refuses_unsafe_or_invalid_settings(self):
        for env in ({"THROUGHLINE_HOST": "0.0.0.0"}, {"THROUGHLINE_HOST": "192.168.1.5"},
                    {"THROUGHLINE_HOST": "example.com"}, {"THROUGHLINE_PORT": "80"},
                    {"THROUGHLINE_PORT": "abc"}, {"THROUGHLINE_AUTOTEST_MINUTES": "1"},
                    {"THROUGHLINE_SESSION_MINUTES": "0"}, {"THROUGHLINE_VERIFY_ON_START": "maybe"}):
            with self.subTest(env=env), self.assertRaises(ValueError):
                self.load(**env)
        self.dotenv.write_text("not a setting\n")
        with self.assertRaises(ValueError):
            self.load()

    def test_loopback_names(self):
        for host in ("127.0.0.1", "localhost", "::1", "[::1]", "127.0.0.2"):
            self.assertTrue(config.is_loopback(host), host)
        self.assertFalse(config.is_loopback("10.0.0.1"))


class AccessTests(unittest.TestCase):
    SCOPES = ["R01", "R02", "A01"]

    @staticmethod
    def user(role, firm="FICTIONAL", scopes=(), operator=False):
        return {"role": role, "scopes": list(scopes),
                "organization": {"operator": operator, "firm": None if operator else firm}}

    def test_roles_and_isolation(self):
        allowed = access.allowed
        self.assertEqual(allowed(self.user("admin"), "FICTIONAL", self.SCOPES), self.SCOPES)
        self.assertEqual(allowed(self.user("employee", scopes=["R02", "R01"]), "FICTIONAL", self.SCOPES), ["R01", "R02"])
        # Same scope code in another firm, and the operator team, see no client rows.
        self.assertEqual(allowed(self.user("employee", "FICTIONAL-B", ["R01"]), "FICTIONAL", self.SCOPES), [])
        self.assertEqual(allowed(self.user("admin", operator=True), "FICTIONAL", self.SCOPES), [])

    def test_sessions_expire_and_end(self):
        now = [0.0]
        sessions = access.Sessions(5, clock=lambda: now[0])
        sid = sessions.start("U-101")
        self.assertEqual(sessions.user_id(sid), "U-101")
        self.assertIsNone(sessions.user_id("guess"))
        now[0] = 301
        self.assertIsNone(sessions.user_id(sid))
        keep, drop = sessions.start("U-101"), sessions.start("U-101")
        sessions.end_user("U-101", keep=keep)
        self.assertEqual((sessions.user_id(keep), sessions.user_id(drop)), ("U-101", None))

    def test_code_challenge_allows_five_tries(self):
        challenges = access.Challenges()
        token = challenges.start("U-102")
        self.assertEqual([challenges.attempt(token) for _ in range(6)], ["U-102"] * 5 + [None])


class AccountTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.now = [1_800_000_000.0]
        self.store = accounts.Store(Path(temp.name) / "accounts.sqlite", clock=lambda: self.now[0])
        directory = json.loads(config.DEFAULT_DIRECTORY.read_text())
        self.logins = {u: p for _, u, _, p in self.store.seed(directory, {"FICTIONAL": "."})}

    def test_passwords_are_hashed_and_checked(self):
        stored = accounts.hash_password("correct horse battery")
        self.assertNotIn("correct", stored)
        self.assertTrue(accounts.check_password("correct horse battery", stored))
        self.assertFalse(accounts.check_password("wrong horse battery", stored))
        self.assertNotEqual(stored, accounts.hash_password("correct horse battery"))  # salted
        for bad in ("short", "password1234", "aaaaaaaaaaaaaa", "org1.admin-is-me"):
            self.assertIsNotNone(accounts.password_problem(bad, "org1.admin"), bad)
        self.assertIsNone(accounts.password_problem("Quiet river at dawn 42", "org1.admin"))

    def test_lockout_and_unlock(self):
        for _ in range(accounts.MAX_FAILURES):
            with self.assertRaises(accounts.AccountError):
                self.store.authenticate("org1.admin", "nope-nope-nope")
        with self.assertRaises(accounts.AccountError) as locked:
            self.store.authenticate("org1.admin", self.logins["org1.admin"])
        self.assertEqual(locked.exception.status, 429)
        self.now[0] += accounts.LOCK_MINUTES * 60 + 1
        self.assertEqual(self.store.authenticate("org1.admin", self.logins["org1.admin"])[0], "U-101")

    def test_two_step_codes_cannot_be_reused(self):
        self.assertEqual(accounts.totp("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ", 1), "287082")  # RFC 6238 test vector
        setup = self.store.start_two_step("U-102")
        step = accounts.current_step(lambda: self.now[0])
        code = accounts.totp(setup["secret"], step)
        self.store.confirm_two_step("U-102", code)
        with self.assertRaises(accounts.AccountError):
            self.store.verify_code("U-102", code)
        self.assertTrue(self.store.verify_code("U-102", accounts.totp(setup["secret"], step + 1)))
        self.assertEqual(self.store.authenticate("org1.rentals", self.logins["org1.rentals"]), ("U-102", True))

    def test_database_refuses_cross_organization_assignment_and_audit_edits(self):
        with self.store._db() as db, self.assertRaises(sqlite3.IntegrityError):
            db.execute("INSERT INTO assignments VALUES ('U-202', 'ORG-1', 'R01')")  # user belongs to ORG-2
        with self.store._db() as db, self.assertRaises(sqlite3.IntegrityError):
            db.execute("INSERT INTO assignments VALUES ('U-101', 'ORG-1', 'R01')")  # admins are not assigned
        with self.store._db() as db, self.assertRaises(sqlite3.IntegrityError):
            db.execute("DELETE FROM audit_log")

    def test_saved_across_reopen(self):
        self.store.set_assignments("U-101", "U-102", ["R01"])
        again = accounts.Store(self.store.path)
        self.assertEqual(again.user("U-102")["scopes"], ["R01"])
        self.assertEqual(again.audit_tail("ORG-1", 1)[0]["action"], "assignments_changed")


class IsolationTests(unittest.TestCase):
    def test_data_connection_cannot_attach_another_file(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "org.sqlite"
            sqlite3.connect(path).close()
            other = Path(temp) / "other.sqlite"
            sqlite3.connect(other).close()
            db = results.reader(path)
            try:
                with self.assertRaises(sqlite3.DatabaseError):
                    db.execute("ATTACH DATABASE ? AS other", (str(other),))
            finally:
                db.close()


class ServerTests(unittest.TestCase):
    """Run the same live checks the auto-test runner uses, against a fresh fictional batch."""

    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory(prefix="ThroughLine server ")
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name) / "batch"
        demo(cls.folder)
        settings = replace(config.Settings(), data=cls.folder, report_dir=cls.folder / "issues",
                           accounts=cls.folder / "unused.sqlite")
        cls.private = autotest.PrivateServer(settings)
        cls.addClassCleanup(cls.private.close)

    def test_live_checks(self):
        client = autotest.Client(self.private.url)
        for name, check in autotest.server_checks(client, dict(self.private.logins), self.private.restart):
            with self.subTest(check=name):
                check()

    def test_post_needs_marker_header_and_json(self):
        client = autotest.Client(self.private.url)
        status, _, _ = client.call("/api/session", method="POST", body={"username": "a"}, marker=False)
        self.assertEqual(status, 403)
        status, _, _ = client.call("/api/session", method="POST", headers={"Content-Type": "application/json"})
        self.assertEqual(status, 401)

    def test_session_cookie_is_http_only_and_strict(self):
        import urllib.request
        client = autotest.Client(self.private.url)
        body = json.dumps({"username": "org1.association", "password": self.private.logins["org1.association"]})
        req = urllib.request.Request(self.private.url + "/api/session", data=body.encode(), method="POST",
                                     headers={"X-ThroughLine": "1", "Content-Type": "application/json"})
        with client.opener.open(req) as response:
            cookie = response.headers["Set-Cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)


class ReportTests(unittest.TestCase):
    def test_failure_becomes_an_issue_on_this_device(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            settings = replace(config.Settings(), report_dir=folder)
            checks = [("Passing check", "python3 ok.py", lambda: ("pass", "fine", "")),
                      ("Broken check", "python3 broken.py", lambda: ("fail", "exit code 1", "Traceback: boom")),
                      ("Crashing check", "python3 crash.py", lambda: 1 / 0)]
            data = autotest.run(settings, checks=checks, live=False)
            self.assertEqual(data["status"], "fail")
            self.assertEqual([i["check"] for i in data["issues"]], ["Broken check", "Crashing check"])
            self.assertIn("ZeroDivisionError", data["issues"][1]["summary"])
            saved = json.loads((folder / "latest.json").read_text())
            self.assertEqual(saved, data)
            note = (folder / "latest.md").read_text()
            self.assertIn("2 issue(s) need attention", note)
            self.assertIn("Traceback: boom", note)
            self.assertEqual(len(list(folder.glob("*.json"))), 2)  # dated copy + latest
            self.assertEqual(autotest.list_reports(folder)[0]["issues"], ["Broken check", "Crashing check"])

    def test_old_reports_are_pruned(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            base = {"status": "pass", "counts": {"pass": 0, "fail": 0, "skip": 0}, "issues": [], "checks": [],
                    "finished_at": "x", "duration_seconds": 0, "environment": {"commit": None, "python": "3",
                    "system": "x", "uncommitted_changes": False}}
            for i in range(autotest.KEEP + 3):
                autotest.write(dict(base, started_at=f"2026-12-20T00:{i // 60:02}:{i % 60:02}+00:00"), folder)
            dated = [p for p in folder.glob("*.json") if p.name != "latest.json"]
            self.assertEqual(len(dated), autotest.KEEP)


class TableLayoutTests(unittest.TestCase):
    """Regression: a flex table cell pushed the team table's buttons out of line with their rows."""

    def test_current_page_passes(self):
        web = Path(autotest.ROOT) / "throughline" / "web"
        for script in ("app.js", "engage.js", "advisor.js"):
            self.assertEqual(autotest.table_layout_problems((web / "app.css").read_text(), (web / script).read_text()), [], script)

    def test_every_view_saved_in_the_address_is_restored(self):
        # Regression: reloading an engagement's reports dropped the person back on its overview.
        script = (Path(server.__file__).parent / "web" / "app.js").read_text()
        saved = script[script.index("function saveHash"):script.index("function readHash")]
        restored = script[script.index("function readHash"):script.index("// ---- sign-in")]
        keys = re.findall(r"(\w+): state\.", saved)
        self.assertIn("eview", keys)
        for key in keys:
            self.assertTrue(f'["{key}", ' in restored or f'p.get("{key}")' in restored, key)

    def test_the_two_page_scripts_share_no_top_level_name(self):
        # All workspace scripts load into one page, so a repeated name stops the whole workspace from starting.
        web = Path(server.__file__).parent / "web"
        files = ("app.js", "engage.js", "advisor.js")
        names = [set(re.findall(r"^(?:async )?(?:function|const|let) (\w+)", (web / f).read_text(), re.M)) for f in files]
        self.assertTrue(all(names))
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                self.assertEqual(names[i] & names[j], set(), f"{files[i]} vs {files[j]}")

    def test_broken_layouts_are_reported(self):
        problems = autotest.table_layout_problems(
            "td.actions { display: flex }\n.card tr.hi, p { display: block }",
            'table(["Admin", "Status", ""], rows)')
        self.assertEqual(len(problems), 3, problems)

    def test_layout_inside_a_cell_is_allowed(self):
        self.assertEqual(autotest.table_layout_problems(
            "td.actions .buttons { display: flex }\n.checks label { display: inline-flex }",
            'table(["Admin", "Actions"], rows)'), [])


class ObservationTests(unittest.TestCase):
    def test_reading_matches_static_report(self):
        self.assertEqual(server.observation([1, 2, 3, 4, 5, 6, 7, 8])[0], "review")
        self.assertEqual(server.observation([5, 5, 5, 5, 5, 6, 7, 8])[0], "no_action")
        self.assertEqual(server.observation([1, 2, None, 4, 5, 6, 7, 8])[0], "held")
        self.assertEqual(server.observation([1, 2])[0], "held")


if __name__ == "__main__":
    unittest.main()
