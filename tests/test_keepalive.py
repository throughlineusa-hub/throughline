"""The keep-alive on free ports and disposable folders: starts, restarts, outages and records."""

import json
import plistlib
import socket
import sys
import time
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from throughline import autotest, config, keepalive, server
from throughline.database import ROOT


# A stand-in server: healthy for the first two checks, then it hangs (single-threaded, so later checks queue).
HANGS_LATER = """
import http.server, json, sys, time
count = 0
class Health(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        global count
        count += 1
        if count > 2:
            time.sleep(60)
        body = json.dumps({"status": "ok", "fictional": True, "code": "stand-in"}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *args):
        pass
http.server.HTTPServer(("127.0.0.1", int(sys.argv[1])), Health).serve_forever()
"""


class KeepAliveTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="ThroughLine keep-alive ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "data").mkdir()
        self.settings = replace(config.Settings(), port=autotest.free_port(), data=self.root / "data",
                                accounts=self.root / "accounts.sqlite", report_dir=self.root / "issues",
                                verify_on_start=False)

    def keeper(self, settings=None, **options):
        options = dict(dict(interval=0.2, backoff=(0, 0.3, 0.6), start_seconds=60, probe_seconds=0.5,
                            releases=self.root / "releases"), **options)
        keeper = keepalive.Keeper(settings or self.settings, **options)
        self.addCleanup(keeper.release)
        return keeper

    def events(self):
        return [e["event"] for e in reversed(keepalive.read(self.settings, limit=500)["events"])]

    def wait_until(self, keeper, condition, seconds=30):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            keeper.check()
            if condition():
                return
            time.sleep(0.1)
        self.fail(f"condition not met; events: {self.events()}")

    def test_starts_a_stopped_server_and_restarts_it_after_a_crash(self):
        keeper = self.keeper()
        self.assertTrue(keeper.check())
        status = keepalive.read(self.settings)["status"]
        self.assertEqual((status["state"], status["owner"]), ("up", "keep-alive"))
        self.assertFalse(status["out_of_date"])
        first = keeper.child.pid
        keeper.child.kill()
        keeper.child.wait(10)
        self.wait_until(keeper, lambda: keeper.state == "up" and keeper._child_alive() and keeper.child.pid != first)
        self.assertEqual(keepalive.read(self.settings)["status"]["restarts_24h"], 1)
        events = self.events()
        for event in ("server_started", "up", "server_exited", "recovered"):
            self.assertIn(event, events)
        self.assertLess(events.index("server_exited"), events.index("recovered"))

    def test_restarts_its_own_server_only_after_three_failed_checks(self):
        script = self.root / "stand_in.py"
        script.write_text(HANGS_LATER, encoding="utf-8")
        keeper = self.keeper(command=[sys.executable, str(script), str(self.settings.port)])
        self.assertTrue(keeper.check())          # starts it; its first answer
        first = keeper.child.pid
        states = []
        for _ in range(4):                       # second answer, then three checks with no answer
            keeper.check()
            states.append(keeper.state)
        self.assertEqual(states, ["up", "up", "up", "down"])  # one or two misses are not an outage
        self.wait_until(keeper, lambda: keeper.state == "up" and keeper.child.pid != first)
        events = self.events()
        self.assertEqual(events.count("outage"), 1)
        self.assertIn("restarting", events)
        self.assertIn("recovered", events)

    def test_adopts_a_running_server_and_never_stops_another_program(self):
        httpd, _ = server.background(self.settings)
        keeper = self.keeper()
        self.assertTrue(keeper.check())
        self.assertIsNone(keeper.child)
        self.assertEqual(keepalive.read(self.settings)["status"]["owner"], "another process")
        keeper.release()
        self.assertTrue(keeper.probe()[0], "releasing the keep-alive must not stop a server it did not start")
        httpd.shutdown()
        httpd.server_close()
        self.wait_until(keeper, lambda: keeper.state == "up" and keeper._child_alive())
        self.assertIn("adopted", self.events())
        self.assertIn("outage", self.events())

    def test_a_port_held_by_a_silent_program_is_reported_not_taken_over(self):
        with socket.socket() as silent:
            silent.bind(("127.0.0.1", 0))
            silent.listen(8)
            settings = replace(self.settings, port=silent.getsockname()[1])
            keeper = self.keeper(settings, probe_seconds=0.2)
            for _ in range(3):
                keeper.check()
            self.assertEqual(keeper.state, "down")
            self.assertIsNone(keeper.child)
            keeper.check()
        events = self.events()
        self.assertEqual(events.count("port_busy"), 1)
        self.assertEqual(events.count("outage"), 1)

    def test_reports_a_server_running_older_code(self):
        keeper = self.keeper()
        keeper.check()
        with patch.object(keepalive, "code_version", return_value="newer-files"):
            keeper.check()
            status = keepalive.read(self.settings)["status"]
        self.assertTrue(status["out_of_date"])
        self.assertIn("out_of_date", self.events())

    def test_a_failing_start_backs_off_instead_of_spinning(self):
        keeper = self.keeper(command=[sys.executable, "-c", "raise SystemExit(3)"], backoff=(0, 60))
        self.assertFalse(keeper.check())
        self.assertFalse(keeper.check())
        events = self.events()
        self.assertEqual(events.count("server_started"), 1)
        self.assertEqual(events.count("start_failed"), 1)
        self.assertIn("waiting", events)

    def test_autotest_reports_a_keep_alive_that_does_not_restart(self):
        """Check the checker: a keep-alive that never restarts must fail the auto-test."""
        name, _, check = autotest.keepalive_check(self.settings)
        self.assertEqual(check()[0], "pass")
        start = keepalive.Keeper._start_server
        calls = []

        def only_once(keeper):
            calls.append(1)
            return start(keeper) if len(calls) == 1 else False

        with patch.object(keepalive.Keeper, "_start_server", only_once):
            status, summary, _ = check()
        self.assertEqual((status, summary), ("fail", "the keep-alive did not restart a crashed server"))

    def test_one_keep_alive_at_a_time(self):
        first, second = self.keeper(), self.keeper()
        first.claim()
        with self.assertRaises(keepalive.AlreadyRunning):
            second.claim()

    def test_login_agent_runs_the_keep_alive_at_login_and_keeps_it_running(self):
        with patch.dict("os.environ", {"THROUGHLINE_PORT": "8800", "SECRET_TOKEN": "x"}):
            agent = keepalive.agent(self.settings)
        self.assertEqual(agent["Label"], keepalive.LABEL)
        self.assertEqual(agent["ProgramArguments"][1:], ["-m", "throughline", "keepalive", "run"])
        self.assertTrue(agent["RunAtLoad"] and agent["KeepAlive"])
        self.assertEqual(agent["WorkingDirectory"], str(ROOT))
        self.assertEqual(agent["EnvironmentVariables"]["THROUGHLINE_PORT"], "8800")
        self.assertNotIn("SECRET_TOKEN", agent["EnvironmentVariables"])
        self.assertTrue(agent["StandardOutPath"].startswith(str(self.settings.report_dir)))
        self.assertEqual(plistlib.loads(plistlib.dumps(agent)), agent)

    def test_uptime_panel_is_for_operators_only(self):
        keeper = self.keeper()
        keeper.check()
        private = autotest.PrivateServer(self.settings)
        self.addCleanup(private.close)
        client = autotest.Client(private.url)
        client.sign_in(autotest.ORG_ADMIN, private.logins[autotest.ORG_ADMIN])
        self.assertEqual(client.json("/api/admin/uptime")[0], 403)
        client.sign_in(autotest.OPERATOR, private.logins[autotest.OPERATOR])
        status, data = client.json("/api/admin/uptime")
        self.assertEqual(status, 200, data)
        self.assertEqual(data["status"]["state"], "up")
        self.assertFalse(data["this_server"]["out_of_date"])
        self.assertTrue(json.dumps(data["events"]))


if __name__ == "__main__":
    unittest.main()
