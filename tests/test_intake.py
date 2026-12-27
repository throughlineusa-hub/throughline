"""Phase 3 intake: messy exports map exactly; bad deliveries are quarantined whole with plain reasons."""

import csv
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from throughline import delivery, intake, messy, pipeline, xlsx

DAY, NEXT = "2026-09-21", "2026-09-28"


def drop(incoming, day, name=None, change=None):
    """Write one practice delivery, optionally changed by `change(files)`."""
    files = messy.files(day)
    if change:
        change(files)
    folder = incoming / (name or f"delivery {day}")
    folder.mkdir(parents=True)
    for file_name, data in files.items():
        (folder / file_name).write_bytes(data)
    return folder


def edit_csv(files, prefix, edit):
    name = next(n for n in files if n.startswith(prefix))
    text = files[name].decode("utf-8-sig")
    files[name] = ("\ufeff" + edit(text)).encode("utf-8")


class MappingTests(unittest.TestCase):
    def test_each_messy_export_maps_to_the_approved_records(self):
        mapping = intake.load_mapping("FICTIONAL")
        with tempfile.TemporaryDirectory() as temp:
            for day, spec in delivery.cutoffs().items():
                folder = drop(Path(temp) / "in", day)
                out, problems, _ = intake.map_delivery(folder, mapping)
                self.assertFalse(problems, problems.items)
                self.assertEqual(out.cutoff, day)
                expected = messy.tables_at(day)
                for name in ("requests", "monthly", "durations"):
                    self.assertEqual(sorted(out.tables[name]), sorted(expected[name]), name)
                self.assertEqual(sorted(out.tables["events"]), sorted(expected["events"]))
                intake._write_standard(out, Path(temp) / f"std {day}")
                delivery.read(Path(temp) / f"std {day}", spec)  # the approved fictional controls

    def test_three_layouts_really_differ(self):
        files = messy.files(DAY)
        kinds = {name.rsplit(".", 1)[1] for name in files}
        self.assertEqual(kinds, {"csv", "xlsx"})
        work, rent = (files[n].decode("utf-8-sig") for n in sorted(files) if n.endswith(".csv"))
        self.assertIn("FixDesk", work)
        self.assertIn(";", rent.splitlines()[0])
        october = messy.files("2026-10-05")
        self.assertIn("Work Order,Step", next(v for k, v in october.items() if k.startswith("fixdesk")).decode("utf-8-sig"))

    def test_mapping_refuses_business_rules_and_unknown_targets(self):
        mapping = intake.load_mapping("FICTIONAL")
        bad = json.loads(json.dumps(mapping))
        bad["sources"]["rent"]["margin"] = 2
        with self.assertRaisesRegex(ValueError, "business-rule"):
            intake.check_mapping(bad)
        bad = json.loads(json.dumps(mapping))
        bad["sources"]["work_orders"]["codes"]["activity"]["Closed"] = "finished"
        with self.assertRaisesRegex(ValueError, "does not use"):
            intake.check_mapping(bad)
        bad = json.loads(json.dumps(mapping))
        del bad["sources"]["rent"]["columns"]["rent_due"]
        with self.assertRaisesRegex(ValueError, "must map exactly"):
            intake.check_mapping(bad)

    def test_workbook_reader_refuses_unsafe_files(self):
        with self.assertRaises(xlsx.WorkbookError):
            xlsx.read(b"not a zip")
        good = xlsx.write({"About": [["Data through", 1]]})
        import zipfile
        buffer = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(good)) as src, zipfile.ZipFile(buffer, "w") as dst:
            for item in src.infolist():
                data = src.read(item)
                if item.filename == "xl/workbook.xml":
                    data = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]>' + data.split(b"?>", 1)[1]
                dst.writestr(item, data)
        with self.assertRaisesRegex(xlsx.WorkbookError, "not allowed"):
            xlsx.read(buffer.getvalue())


class QuarantineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name) / "firm"
        pipeline.demo(self.folder)
        self.incoming = self.folder / "intake" / "incoming"
        self.incoming.mkdir(parents=True)

    def tearDown(self):
        self.temp.cleanup()

    def held(self, outcome, code):
        self.assertEqual(outcome["status"], "quarantined", outcome)
        self.assertIn(code, [p["code"] for p in outcome["problems"]], outcome["problems"])
        for problem in outcome["problems"]:
            self.assertTrue(problem["message"] and problem["fix"])
        folder = next((self.folder / "intake" / "quarantine").glob(f"{outcome['id']:04d} *"))
        self.assertIn("Nothing from this delivery was loaded", (folder / "WHY-HELD.md").read_text())
        return outcome["problems"]

    def nothing_loaded(self):
        self.assertFalse((self.folder / "inbox" / DAY).exists())
        self.assertFalse(any((self.folder / "intake" / "staging").iterdir()))

    def test_missing_required_column_quarantines_and_loads_nothing(self):
        drop(self.incoming, DAY, change=lambda f: edit_csv(f, "fixdesk", lambda t: t.replace(",Priority,", ",Urgency,")))
        outcome, = intake.process(self.folder, "FICTIONAL")
        problems = self.held(outcome, "missing_column")
        self.assertIn("Priority", problems[0]["message"])
        self.nothing_loaded()

    def test_empty_huge_unexpected_and_missing_files(self):
        def wreck(files):
            files[next(n for n in files if n.startswith("rent"))] = b""
            del files[next(n for n in files if n.startswith("leasing"))]
            files["notes.txt"] = b"hello"
        folder = drop(self.incoming, DAY, change=wreck)
        with (folder / "fixdesk_workorders_20260921.csv").open("r+b") as handle:
            handle.truncate(intake.LIMITS["max_file_bytes"] + 1)  # sparse: instant, uses no disk
        outcome, = intake.process(self.folder, "FICTIONAL")
        codes = {p["code"] for p in outcome["problems"]}
        self.assertEqual(codes, {"empty_file", "missing_file", "unexpected_file", "too_large"})
        self.held(outcome, "too_large")
        self.nothing_loaded()

    def test_unknown_codes_invalid_values_units_and_blanks_are_named(self):
        def wreck(files):
            edit_csv(files, "fixdesk", lambda t: t.replace(",On Site,", ",Arrived,", 1).replace(",Harbor View Apartments,",
                                                                                              ",Harbour View,", 1))
            edit_csv(files, "rent", lambda t: t.replace("$", "€", 1))
            name = next(n for n in files if n.startswith("leasing"))
            sheets = xlsx.read(files[name])
            sheets["Occupancy"][1][2] = None  # a blank occupied count
            files[name] = xlsx.write(sheets)
        drop(self.incoming, DAY, change=wreck)
        outcome, = intake.process(self.folder, "FICTIONAL")
        messages = " ".join(p["message"] for p in self.held(outcome, "unknown_code"))
        for text in ("unknown activity", "unknown property", "not in US dollars", "blank occupancy count (a blank is unknown, not zero)"):
            self.assertIn(text, messages)
        for value in ("Arrived", "Harbour View"):
            self.assertNotIn(value, messages)

    def test_duplicates_exact_are_counted_conflicting_are_held(self):
        def conflict(files):
            def edit(text):
                lines = text.splitlines(keepends=True)
                row = next(i for i, line in enumerate(lines) if line.startswith("FD-0001,"))
                changed = lines[row].replace("Opened", "Acknowledged")
                return "".join(lines[:row + 1] + [changed] + lines[row + 1:]).replace(
                    f"Rows: {len(lines) - 5}", f"Rows: {len(lines) - 4}")
            edit_csv(files, "fixdesk", edit)
        drop(self.incoming, DAY, change=conflict)
        outcome, = intake.process(self.folder, "FICTIONAL")
        self.held(outcome, "conflicting_duplicate")

    def test_truncated_stale_and_mismatched_dates(self):
        drop(self.incoming, DAY, "cut", change=lambda f: edit_csv(
            f, "fixdesk", lambda t: "".join(t.splitlines(keepends=True)[:-40] + [t.splitlines(keepends=True)[-1]])))
        def stale(files):
            tables = messy.tables_at(DAY)
            tables["events"] = [e for e in tables["events"] if e[4] < "2026-09-10"]
            files[next(n for n in files if n.startswith("fixdesk"))] = messy.work_orders(tables, DAY)
        drop(self.incoming, DAY, "stale", change=stale)
        def dates(files):
            files[next(n for n in files if n.startswith("leasing"))] = messy.files(NEXT)[
                next(n for n in messy.files(NEXT) if n.startswith("leasing"))]
        drop(self.incoming, DAY, "dates", change=dates)
        found = {o["name"]: {p["code"] for p in o["problems"]} for o in intake.process(self.folder, "FICTIONAL")}
        self.assertIn("truncated", found["cut"])
        self.assertIn("stale", found["stale"])
        self.assertIn("dates_disagree", found["dates"])
        self.nothing_loaded()

    def test_wrong_mapping_is_caught_by_the_approved_controls(self):
        mapping = intake.load_mapping("FICTIONAL")
        codes = mapping["sources"]["work_orders"]["codes"]["activity"]
        codes["On Site"], codes["Closed"] = "completed", "visited"
        with tempfile.TemporaryDirectory() as other:
            (Path(other) / "FICTIONAL.json").write_text(json.dumps(mapping), encoding="utf-8")
            with mock.patch.object(intake, "MAPPINGS", Path(other)):
                drop(self.incoming, DAY)
                outcome, = intake.process(self.folder, "FICTIONAL")
        self.held(outcome, "controls")
        self.nothing_loaded()

    def test_order_duplicates_repeats_and_conflicting_resubmission(self):
        drop(self.incoming, NEXT)
        first, = intake.process(self.folder, "FICTIONAL")
        self.held(first, "out_of_order")
        drop(self.incoming, DAY)
        accepted, = intake.process(self.folder, "FICTIONAL")
        self.assertEqual(accepted["status"], "accepted")
        self.assertTrue((self.folder / "inbox" / DAY / "manifest.json").is_file())
        drop(self.incoming, DAY, "same files again")
        again, = intake.process(self.folder, "FICTIONAL")
        self.assertEqual((again["status"], again["repeat_of"]), ("repeat", accepted["id"]))
        drop(self.incoming, DAY, "re-exported", change=lambda f: edit_csv(f, "rent", lambda t: t.replace("\r\n", "\n")))
        same, = intake.process(self.folder, "FICTIONAL")
        self.assertEqual(same["status"], "duplicate")
        drop(self.incoming, DAY, "changed", change=lambda f: edit_csv(f, "fixdesk", lambda t: t.replace("1:12 PM", "1:13 PM", 1)))
        changed, = intake.process(self.folder, "FICTIONAL")
        self.held(changed, "conflicting_resubmission")
        def rewrite_history(files):
            edit_csv(files, "fixdesk", lambda t: t.replace("1:12 PM", "1:13 PM", 1))
        drop(self.incoming, NEXT, "rewrites September 21", change=rewrite_history)
        earlier, = intake.process(self.folder, "FICTIONAL")
        self.held(earlier, "conflicts_earlier")
        self.assertEqual(sorted(p.name for p in (self.folder / "inbox").iterdir()), [DAY])

    def test_decisions_cannot_be_edited(self):
        drop(self.incoming, DAY)
        intake.process(self.folder, "FICTIONAL")
        import sqlite3
        with self.assertRaises(sqlite3.DatabaseError):
            with sqlite3.connect(self.folder / intake.DB) as db:
                db.execute("UPDATE deliveries SET status='accepted'")
        intake.record_time(self.folder, 1, "review", 12)
        with self.assertRaises(sqlite3.DatabaseError):
            intake.record_time(self.folder, 1, "review", 0)
        self.assertEqual(intake.deliveries(self.folder)[0]["human_minutes"], {"review": 12})


if __name__ == "__main__":
    unittest.main()
