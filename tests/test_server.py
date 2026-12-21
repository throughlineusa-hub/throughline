"""Local server, organization access and auto-test reporting: python3 -m unittest tests.test_server -v"""

import json
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from throughline import access, autotest, config, server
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

    def setUp(self):
        self.directory = access.Directory.load(config.DEFAULT_DIRECTORY)

    def test_roles_and_isolation(self):
        d = self.directory
        self.assertEqual(d.allowed(d.user("U-101"), "FICTIONAL", self.SCOPES), self.SCOPES)
        self.assertEqual(d.allowed(d.user("U-102"), "FICTIONAL", self.SCOPES), ["R01", "R02"])
        self.assertEqual(d.allowed(d.user("U-103"), "FICTIONAL", self.SCOPES), ["A01"])
        # Same scope code in another firm, and the operator team, see no client rows.
        self.assertEqual(d.allowed(d.user("U-202"), "FICTIONAL", self.SCOPES), [])
        self.assertEqual(d.allowed(d.user("U-TL1"), "FICTIONAL", self.SCOPES), [])

    def test_only_own_org_admin_assigns(self):
        d = self.directory
        self.assertEqual(d.assign(d.user("U-101"), "U-102", ["A01"], "FICTIONAL", self.SCOPES)["scopes"], ["A01"])
        cases = [("U-102", "U-103", []), ("U-TL1", "U-102", []), ("U-201", "U-202", []),
                 ("U-101", "U-202", []), ("U-101", "U-101", []), ("U-101", "U-102", ["ZZZ"])]
        for admin, target, scopes in cases:
            with self.subTest(admin=admin, target=target), self.assertRaises(access.AccessError):
                d.assign(d.user(admin), target, scopes, "FICTIONAL", self.SCOPES)

    def test_directory_validation(self):
        bad = {"organizations": [{"id": "X", "name": "x", "operator": False, "firm": "F",
                                  "members": [{"id": "U", "name": "u", "role": "owner", "scopes": []}]}]}
        with self.assertRaises(ValueError):
            access.Directory(bad)

    def test_sessions_expire_and_end(self):
        now = [0.0]
        sessions = access.Sessions(5, clock=lambda: now[0])
        sid = sessions.start("U-101")
        self.assertEqual(sessions.user_id(sid), "U-101")
        self.assertIsNone(sessions.user_id("guess"))
        now[0] = 301
        self.assertIsNone(sessions.user_id(sid))
        sid = sessions.start("U-101")
        sessions.end(sid)
        self.assertIsNone(sessions.user_id(sid))


class ServerTests(unittest.TestCase):
    """Run the same live checks the auto-test runner uses, against a fresh fictional batch."""

    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory(prefix="ThroughLine server ")
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name) / "batch"
        demo(cls.folder)
        settings = replace(config.Settings(), data=cls.folder, report_dir=cls.folder / "issues", port=0)
        cls.server, _ = server.background(settings)
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)

    def test_live_checks(self):
        client = autotest.Client(self.server.url)
        for name, check in autotest.server_checks(client):
            with self.subTest(check=name):
                check()

    def test_post_needs_marker_header_and_json(self):
        client = autotest.Client(self.server.url)
        status, _, _ = client.call("/api/session", method="POST", body={"user": "U-101"}, marker=False)
        self.assertEqual(status, 403)
        status, _, _ = client.call("/api/session", method="POST", headers={"Content-Type": "application/json"})
        self.assertEqual(status, 400)

    def test_session_cookie_is_http_only_and_strict(self):
        client = autotest.Client(self.server.url)
        request_headers = {"X-ThroughLine": "1", "Content-Type": "application/json"}
        import urllib.request
        req = urllib.request.Request(self.server.url + "/api/session", data=b'{"user":"U-103"}',
                                     method="POST", headers=request_headers)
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


class ObservationTests(unittest.TestCase):
    def test_reading_matches_static_report(self):
        self.assertEqual(server.observation([1, 2, 3, 4, 5, 6, 7, 8])[0], "review")
        self.assertEqual(server.observation([5, 5, 5, 5, 5, 6, 7, 8])[0], "no_action")
        self.assertEqual(server.observation([1, 2, None, 4, 5, 6, 7, 8])[0], "held")
        self.assertEqual(server.observation([1, 2])[0], "held")


if __name__ == "__main__":
    unittest.main()
