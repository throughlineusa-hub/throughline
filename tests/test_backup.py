"""The founder-approved on-demand backup: verified copies only, never over the workspace."""

import json
import shutil
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from throughline import automation, backup, delivery, pipeline


class BackupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        root = Path(cls.temp.name)
        cls.firm, cls.drive = root / "firm", root / "drive"
        cls.drive.mkdir()
        pipeline.demo(cls.firm)
        delivery.prepare(cls.firm / "inbox")
        run = automation.run(cls.firm, "Backup test", monitor=True)
        assert run["status"] == "success", run["message"]
        (cls.firm / "practice-logins.md").write_text("fictional\n", encoding="utf-8")
        cls.made = backup.create(cls.firm, cls.drive)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_backup_is_verified_private_and_leaves_out_logins_and_issues(self):
        manifest = backup.verify(self.made)
        self.assertEqual((manifest["cutoffs"], manifest["events"]), (3, 5796))
        self.assertNotIn("practice-logins.md", manifest["files"])
        self.assertFalse(any(name.startswith("issues/") for name in manifest["files"]))
        self.assertEqual(self.made.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.made / "alerts.sqlite").stat().st_mode & 0o777, 0o600)

    def test_damaged_or_extended_backup_is_refused(self):
        for change in ("edit", "add"):
            copy = Path(self.temp.name) / f"copy-{change}"
            shutil.copytree(self.made, copy)
            if change == "edit":
                (copy / "history/2026-10-05/metrics.json").write_text("{}", encoding="utf-8")
            else:
                (copy / "extra.csv").write_text("x", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "damaged or changed"):
                backup.verify(copy)
            shutil.rmtree(copy)

    def test_refuses_unsafe_destinations_and_busy_workspace(self):
        for place in (self.firm / "history", backup.PROJECT / "build", Path(self.temp.name) / "missing"):
            with self.assertRaises(ValueError):
                backup.create(self.firm, place)
        with closing(automation.claim(self.firm)):
            with self.assertRaises(automation.Busy):
                backup.create(self.firm, self.drive)
        self.assertEqual(len(list(self.drive.iterdir())), 1, "a failed backup left a partial folder")

    def test_restore_only_into_an_empty_folder_and_matches(self):
        occupied = Path(self.temp.name) / "occupied"
        occupied.mkdir()
        (occupied / "keep.txt").write_text("keep", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "new or empty folder"):
            backup.restore(self.made, occupied)
        self.assertEqual((occupied / "keep.txt").read_text(encoding="utf-8"), "keep")
        target = Path(self.temp.name) / "restored"
        backup.restore(self.made, target)
        self.assertEqual(backup._state(target), backup._state(self.firm))
        manifest = json.loads((self.made / backup.MANIFEST).read_text(encoding="utf-8"))
        self.assertEqual(manifest["not_included"][0], "practice-logins.md")


if __name__ == "__main__":
    unittest.main()
