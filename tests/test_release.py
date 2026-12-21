"""Phase 3E: only code that passes the pre-release check replaces the running workspace."""

import json
import time
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from throughline import autotest, config, keepalive, release

PASS = lambda: {"check": "stand-in pass", "status": "pass", "seconds": 0, "detail": ""}  # noqa: E731
FAIL = lambda: {"check": "stand-in fail", "status": "fail", "seconds": 0, "detail": "1 test failed"}  # noqa: E731


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="ThroughLine release ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "data").mkdir()
        self.releases = self.root / "releases"
        self.settings = replace(config.Settings(), port=autotest.free_port(), data=self.root / "data",
                                accounts=self.root / "accounts.sqlite", report_dir=self.root / "issues",
                                verify_on_start=False, autotest_minutes=0)

    def test_a_passing_check_installs_a_clean_copy_and_asks_for_a_restart(self):
        result = release.run(self.settings, checks=[PASS], root=self.releases)
        self.assertEqual(result["status"], "pass")
        folder = release.current(self.releases)
        self.assertEqual(folder.name, result["release"])
        self.assertTrue((folder / "throughline" / "server.py").is_file())
        for left_out in (".git", "build", ".env", "discovery"):
            self.assertFalse((folder / left_out).exists(), left_out)
        self.assertFalse(list(folder.rglob("__pycache__")))
        self.assertEqual(keepalive.code_version(folder / "throughline"), result["code"])
        self.assertTrue((self.releases / release.REQUEST).is_file())
        self.assertTrue(Path(result["report"]).is_file())

    def test_a_failed_check_blocks_the_release_and_writes_a_device_report(self):
        first = release.run(self.settings, checks=[PASS], root=self.releases)["release"]
        (self.releases / release.REQUEST).unlink()
        blocked = release.run(self.settings, checks=[FAIL, PASS], root=self.releases)
        self.assertEqual(blocked["status"], "fail")
        self.assertEqual(len(blocked["checks"]), 1)  # stops at the first failure
        self.assertEqual(release.current(self.releases).name, first)
        self.assertFalse((self.releases / release.REQUEST).exists())
        report = Path(blocked["report"])
        self.assertEqual(report.parent, self.settings.report_dir / "releases")
        self.assertIn("1 test failed", report.read_text())
        self.assertIn("Release blocked", report.read_text())

    def test_no_switch_skips_a_check(self):
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(release.main(["--skip-tests"]), 2)
        self.assertIn("every check always runs", said.getvalue())

    def test_a_failed_release_leaves_the_running_workspace_and_a_passing_one_restarts_it(self):
        release.run(self.settings, checks=[PASS], root=self.releases)
        keeper = keepalive.Keeper(self.settings, interval=0.2, backoff=(0, 0.3), start_seconds=60, probe_seconds=1,
                                  releases=self.releases)
        self.addCleanup(keeper.release)
        (self.releases / release.REQUEST).unlink()
        self.assertTrue(keeper.check())
        self.assertEqual(keeper.cwd, release.current(self.releases))
        first = keeper.child.pid
        release.run(self.settings, checks=[FAIL], root=self.releases)
        for _ in range(3):
            self.assertTrue(keeper.check())
        self.assertEqual(keeper.child.pid, first)  # the old workspace keeps running
        newer = release.run(self.settings, checks=[PASS], root=self.releases)["release"]
        self.assertTrue(keeper.check())
        self.assertNotEqual(keeper.child.pid, first)
        self.assertEqual(keeper.cwd.name, newer)
        events = [e["event"] for e in keepalive.read(self.settings, limit=50)["events"]]
        self.assertIn("release", events)

    def test_a_server_it_did_not_start_is_never_stopped_for_a_release(self):
        keeper = keepalive.Keeper(self.settings, interval=0.2, probe_seconds=0.5, releases=self.releases)
        self.addCleanup(keeper.release)
        release.run(self.settings, checks=[PASS], root=self.releases)
        self.assertFalse(keeper._release_request())
        self.assertIsNone(keeper.child)
        events = [e["event"] for e in keepalive.read(self.settings, limit=50)["events"]]
        self.assertIn("release_waiting", events)


if __name__ == "__main__":
    unittest.main()
