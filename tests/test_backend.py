"""Offline acceptance tests: run python3 -m unittest discover -s tests -v."""

import csv
import json
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from throughline import database, report, results, sample
from throughline.__main__ import DB, check, demo


class ReportingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory(prefix="Fictional property review ")
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name) / "batch"
        demo(cls.folder)
        cls.data = json.loads((cls.folder / "metrics.json").read_text(encoding="utf-8"))
        cls.db = results.reader(cls.folder / DB)
        cls.addClassCleanup(cls.db.close)

    def test_reconciled_snapshot(self):
        totals = self.db.execute("""
            SELECT sum(closed + open + canceled), sum(requests)
            FROM weekly_maintenance
        """).fetchone()
        self.assertEqual(tuple(totals), (1143, 1143))
        self.assertEqual(self.db.execute("SELECT count(*) FROM events").fetchone()[0], 5796)
        self.assertEqual(self.db.execute("SELECT count(*) FROM monthly_metrics").fetchone()[0], 30)
        with self.assertRaises(sqlite3.OperationalError):
            self.db.execute("DELETE FROM events")

    def test_last_routine_week_against_event_trace(self):
        sql = (database.SQL / "review.sql").read_text(encoding="utf-8")
        rows = list(self.db.execute(sql, {"scope": "R01"}))
        self.assertEqual(len(rows), 8)
        self.assertEqual(tuple(rows[0]), ("2026-09-28", 18, 11, 6, 1, 3, 11, 37.93, 43.6))
        periods = [r for r in self.data["periods"] if r["scope"] == "R01"]
        self.assertEqual([(r["start_week"], r["requests"], r["closed"], r["open"], r["canceled"], r["reopened"])
                          for r in periods], [("2026-08-10", 67, 41, 22, 4, 8), ("2026-09-07", 75, 40, 32, 3, 5)])
        self.assertTrue(all(r["requests"] >= 5 for r in self.data["weekly"]))
        self.assertFalse(any(r["median_hours"] is not None and r["known"] < 5 for r in self.data["intervals"]))

    def test_monthly_denominators_and_weighted_medians(self):
        def month(scope, period):
            return next(r for r in self.data["monthly"] if r["scope"] == scope and r["month"] == period)

        homes, area = month("M01-U", "2026-04"), month("C01", "2026-04")
        self.assertEqual((homes["basis"], homes["known"], homes["occupancy_pct"], homes["vacancy_pct"]),
                         ("homes", 46, 95.7, 4.3))
        self.assertEqual((area["basis"], area["known"], area["occupancy_pct"]), ("sq_ft", 8000, 90))
        self.assertIsNone(area["turnover_pct"])
        self.assertNotIn("A01", {r["scope"] for r in self.data["monthly"]})
        september = month("R01", "2026-09")
        self.assertEqual((september["days_to_lease"], september["days_to_ready"], september["unleased"]), (12, 6, 10))
        self.assertEqual((september["renewal_pct"], september["turnover_pct"], september["collection_pct"]),
                         (73.3, 3.8, 95.7))
        april = month("R01", "2026-04")
        self.assertEqual((april["days_to_lease"], april["satisfaction"], april["response_pct"]), (24.5, 4.2, 80))

    def test_screened_exports_and_review_branches(self):
        withheld = next(r for r in self.data["monthly"] if r["scope"] == "R02" and r["month"] == "2026-08")
        self.assertEqual(withheld["survey_status"], "withheld")
        for key in ("responses", "score_sum", "invitations", "satisfaction", "response_pct"):
            self.assertIsNone(withheld[key])
        with (self.folder / "monthly.csv").open(encoding="utf-8", newline="") as stream:
            rows = {r["month"]: r for r in csv.DictReader(stream) if r["scope"] == "R02"}
        self.assertEqual(rows["2026-08"]["responses"], "")
        self.assertEqual(rows["2026-07"]["collection_pct"], "")
        # Do not let the missing count reveal a withheld visit group by subtraction.
        held = next(r for r in self.data["weekly"] if r["scope"] == "R02" and r["week"] == "2026-08-10")
        self.assertIsNone(held["missing_visit"])
        self.assertIsNone(held["missing_visit_pct"])
        sql = (database.SQL / "review.sql").read_text(encoding="utf-8")
        self.assertEqual(tuple(list(self.db.execute(sql, {"scope": "R02"}))[-1])[-3:], (None, None, None))
        page = (self.folder / "index.html").read_text(encoding="utf-8")
        self.assertFalse("W0499" in page)
        for branch in ("Ask the coordinator", "Only 7 of 8 weeks", "Only 4 of 8 weeks"):
            self.assertTrue(branch in page, branch)

    def test_no_action_on_stable_complete_weeks(self):
        samples = [{"week": w.isoformat(), "median_hours": 12, "known": 10, "eligible": 10}
                   for w in sample.WEEKS[-8:]]
        self.assertIn("no reason to change", report._chart(samples))


class CalculationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("PRAGMA foreign_keys=ON")
        for script in ("schema.sql", "metrics.sql"):
            self.db.executescript((database.SQL / script).read_text(encoding="utf-8"))
        self.db.executemany("INSERT INTO scopes VALUES (?,?,?,?)",
                            [("P1", "rental", "homes", 48), ("A1", "condo", "common_area", None)])

    def test_sql_matches_original_hand_calculations(self):
        self.db.execute("INSERT INTO weeks VALUES ('2026-12-07','2026-12-14T00:00:00-05:00')")
        with (database.ROOT / "synthetic" / "work-orders.csv").open(encoding="utf-8") as stream:
            events = [tuple(row[1:]) for row in list(csv.reader(stream))[1:]]
        for scope, request in {row[:2] for row in events}:
            self.db.execute("INSERT INTO requests VALUES (?,?,'2026-12-07',?,'routine')",
                            (scope, request, "repair" if scope == "P1" else "common_repair"))
        self.db.executemany("INSERT INTO events VALUES (?,?,?,?,?)", database._unique_events(events))
        # A closure right at the exclusive cutoff must not rewrite the prior week.
        self.db.execute("INSERT INTO events VALUES ('A1','W3',6,'completed','2026-12-14T00:00:00-05:00')")
        self.assertEqual(self.db.execute("""
            SELECT scope, requests, closed, open, canceled, reopened, missing_visit_pct
            FROM weekly_maintenance ORDER BY scope
        """).fetchall(), [("A1", 3, 2, 1, 0, 2, 0), ("P1", 5, 3, 1, 1, 0, 33.3)])
        rows = self.db.execute("SELECT scope,stage,known,eligible,median_hours,p90_hours FROM weekly_intervals")
        values = {(s, stage): (n, total, median, p90) for s, stage, n, total, median, p90 in rows}
        self.assertEqual(values["P1", "completion"], (3, 3, 10, 28))
        self.assertEqual(values["P1", "first_visit"], (2, 3, 12, 20))
        self.assertEqual(values["A1", "completion"], (2, 2, 19, 32))
        self.assertEqual(values["A1", "response"], (2, 3, 1, 2))

    def test_unknown_is_distinct_from_a_real_zero(self):
        self.db.execute("""
            INSERT INTO monthly(scope,month,occupied,vacant,unknown,expiring,renewed,
                                rent_due_cents,rent_collected_cents,invitations,responses,score_sum)
            VALUES ('P1','2026-09',0,0,48,0,0,0,0,10,0,0)
        """)
        self.assertEqual(self.db.execute("""
            SELECT occupancy_pct, vacancy_pct, renewal_pct, collection_pct, satisfaction, response_pct
            FROM monthly_metrics
        """).fetchone(), (None, None, None, None, None, 0))


class PipelineTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def test_rejects_bad_batches_before_reporting(self):
        def edit(name, change):
            sample.generate(self.folder)
            path = self.folder / f"{name}.csv"
            with path.open(encoding="utf-8", newline="") as stream:
                rows = list(csv.reader(stream))
            change(rows)
            with path.open("w", encoding="utf-8", newline="") as stream:
                csv.writer(stream, lineterminator="\n").writerows(rows)

        for table, change, message in [
            ("events", lambda rows: rows[0].append("notes"), "unexpected columns"),
            ("events", lambda rows: rows.append([*rows[1][:3], "assigned", rows[1][4]]), "conflicting"),
            ("events", lambda rows: rows[1].__setitem__(4, "2026-10-05T00:00:00-04:00"), "cutoff"),
            ("events", lambda rows: rows[2].__setitem__(4, "2026-04-06T00:01:00-04:00"), "reversed"),
            ("events", lambda rows: rows[2].__setitem__(3, "reopened"), "reopening"),
            ("monthly", lambda rows: rows.pop(), "missing or unexpected"),
            ("monthly", lambda rows: rows[1].__setitem__(2, "999"), "stock"),
            ("monthly", lambda rows: rows[1].__setitem__(12, "1000"), "pinned fictional export"),
            ("durations", lambda rows: rows.pop(), "frequencies"),
        ]:
            with self.subTest(table=table, message=message):
                edit(table, change)
                with self.assertRaisesRegex(ValueError, message):
                    database.build_database(self.folder, ":memory:")

    def test_rebuild_and_recovery(self):
        first = demo(self.folder)
        self.assertEqual(first, demo(self.folder))
        with patch("throughline.report.render", side_effect=ValueError("invalid report")):
            with self.assertRaisesRegex(ValueError, "invalid report"):
                demo(self.folder)
        check(self.folder)
        with closing(sqlite3.connect(self.folder / DB)) as db:
            db.execute("UPDATE monthly SET rent_collected_cents = 0 WHERE scope='R01'")
            db.commit()
        with self.assertRaisesRegex(ValueError, "database differs"):
            check(self.folder)
