"""Cumulative fictional-delivery and immutable-cutoff acceptance tests."""

import csv
import json
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from throughline import delivery, history, results
from throughline.__main__ import check, demo, historical_reports


class HistoryTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="ThroughLine fictional history ")
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "workspace"
        delivery.prepare(self.folder / "inbox")
        self.days = list(delivery.cutoffs())

    def receipts(self):
        with history.archive(self.folder) as db:
            return [tuple(row) for row in db.execute("""
                SELECT stop_exclusive, requests, new_requests, event_rows, duplicates,
                       events, new_events, property_months, new_property_months
                FROM import_history ORDER BY stop_exclusive
            """)]

    def test_cumulative_exports_reconcile_and_retries_add_nothing(self):
        self.assertTrue(history.ingest(self.folder, self.days[0]))
        before = self.receipts()
        self.assertFalse(history.ingest(self.folder, self.days[0]))
        self.assertEqual(self.receipts(), before)

        with history.archive(self.folder) as db:
            with history.as_of(db, self.days[0]) as dated:
                first = results.snapshot(dated)
                self.assertEqual(first["batch"]["stop_exclusive"][:10], self.days[0])
                self.assertEqual(
                    dated.execute("SELECT count(*) FROM events").fetchone()[0], 5320
                )

        self.assertTrue(history.ingest(self.folder, self.days[1]))
        with history.archive(self.folder) as db:
            with history.as_of(db, self.days[0]) as dated:
                self.assertEqual(results.snapshot(dated), first)
            self.assertEqual(db.execute("SELECT count(*) FROM events").fetchone()[0], 5559)
            with history.as_of(db, self.days[1]) as dated:
                second = results.snapshot(dated)
                row = dated.execute(
                    "SELECT median_hours FROM weekly_intervals "
                    "WHERE scope='R01' AND week='2026-09-14' "
                    "AND urgency='routine' AND stage='first_visit'"
                ).fetchone()
                self.assertEqual(row[0], 44.28)

        self.assertTrue(history.ingest(self.folder, self.days[2]))
        self.assertFalse(history.ingest(self.folder, self.days[2]))
        self.assertEqual(
            [(r[2], r[6], r[8]) for r in self.receipts()],
            [(1052, 5320, 25), (46, 239, 0), (45, 237, 5)],
        )
        with history.archive(self.folder) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM requests").fetchone()[0], 1143)
            self.assertEqual(db.execute("SELECT count(*) FROM events").fetchone()[0], 5796)
            self.assertEqual(db.execute("SELECT count(*) FROM monthly").fetchone()[0], 30)
            for day, expected in ((self.days[0], first), (self.days[1], second)):
                with history.as_of(db, day) as dated:
                    self.assertEqual(results.snapshot(dated), expected)

    def test_different_column_order_delimiter_and_values_map_to_same_records(self):
        for day in self.days:
            self.assertTrue(history.ingest(self.folder, day))
        office_folder = self.folder / "office-run"
        delivery.prepare(office_folder / "inbox", layout="office")
        for day in self.days:
            self.assertTrue(history.ingest(office_folder, day))
        with history.archive(self.folder) as standard, history.archive(office_folder) as office:
            for day in self.days:
                with history.as_of(standard, day) as left, history.as_of(office, day) as right:
                    self.assertEqual(results.snapshot(left), results.snapshot(right))
            layouts = [row[0] for row in office.execute("SELECT layout FROM batches")]
            self.assertEqual(layouts, ["office"] * 3)

    def test_cannot_skip_cutoffs_or_commit_a_partial_delivery(self):
        with self.assertRaisesRegex(ValueError, "load 2026-09-21 first"):
            history.ingest(self.folder, self.days[1])
        with closing(results.reader(self.folder / history.DB)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM batches").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT count(*) FROM requests").fetchone()[0], 0)

        self.assertTrue(history.ingest(self.folder, self.days[0]))
        broken = self.folder / "inbox" / self.days[1] / "events.csv"
        original = broken.read_bytes()
        broken.unlink()
        with self.assertRaisesRegex(ValueError, "five fictional CSV files"):
            history.ingest(self.folder, self.days[1])
        with history.archive(self.folder) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM batches").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM events").fetchone()[0], 5320)
        broken.write_bytes(original)
        self.assertTrue(history.ingest(self.folder, self.days[1]))

    def test_changed_earlier_delivery_blocks_a_later_import(self):
        self.assertTrue(history.ingest(self.folder, self.days[0]))
        inbox = self.folder / "inbox"
        delivery.prepare(inbox, layout="office", replace=True)
        with self.assertRaisesRegex(ValueError, "original file receipt differs"):
            history.ingest(self.folder, self.days[1])
        with history.archive(self.folder) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM batches").fetchone()[0], 1)

        delivery.prepare(inbox, replace=True)
        self.assertTrue(history.ingest(self.folder, self.days[1]))

    def test_rejects_modified_records_unknown_fields_and_changed_retry(self):
        self.assertTrue(history.ingest(self.folder, self.days[0]))
        path = self.folder / "inbox" / self.days[0] / "requests.csv"
        original = path.read_bytes()
        with path.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.reader(stream))
        rows[1][1] = "W9999"
        with path.open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream, lineterminator="\n").writerows(rows)
        with self.assertRaisesRegex(ValueError, "records differ"):
            history.ingest(self.folder, self.days[0])
        path.write_bytes(original)

        manifest_path = self.folder / "inbox" / self.days[0] / "manifest.json"
        original_manifest = manifest_path.read_bytes()
        manifest = json.loads(original_manifest)
        manifest["unexpected_field"] = "not accepted"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "manifest"):
            history.ingest(self.folder, self.days[0])
        manifest_path.write_bytes(original_manifest)

        with history.archive(self.folder) as db:
            with self.assertRaisesRegex(sqlite3.OperationalError, "readonly"):
                db.execute("DELETE FROM events")

    def test_history_reports_are_repeatable_and_source_receipts_are_checked(self):
        for day in self.days:
            history.ingest(self.folder, day)
        historical_reports(self.folder)
        historical_reports(self.folder, verify=True)
        demo(self.folder / "demo")
        check(self.folder / "demo")

        source = self.folder / "inbox" / self.days[1] / "scopes.csv"
        original = source.read_bytes()
        source.write_bytes(original + b"\n")
        with self.assertRaisesRegex(ValueError, "scopes line|row count"):
            historical_reports(self.folder, verify=True)
        source.write_bytes(original)

        report_path = self.folder / "history" / self.days[0] / "weekly.csv"
        original_report = report_path.read_bytes()
        report_path.write_bytes(original_report + b"\n")
        with self.assertRaisesRegex(ValueError, "missing or changed"):
            historical_reports(self.folder, verify=True)
        report_path.write_bytes(original_report)

        extra = self.folder / "history" / "unexpected.txt"
        extra.write_text("not a report", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "saved history report files differ"):
            historical_reports(self.folder, verify=True)
        extra.unlink()
        historical_reports(self.folder, verify=True)


if __name__ == "__main__":
    unittest.main()
