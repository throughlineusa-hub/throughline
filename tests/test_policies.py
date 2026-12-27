"""Fictional controls for TL-GOV-006. No real records or accepted thresholds."""

import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from throughline import engagements, intake, policies, services_sample, xlsx
from throughline.policies import FICTIONAL_BANDS, RiskBands, score_risk
from tests.test_intake import DAY, drop, edit_csv


class PriorWindow(unittest.TestCase):
    def test_sample_spread_excludes_latest_even_for_a_spike(self):
        # Sum 50, squared deviations 10, sample variance 10/4.
        for current in (10, 110):
            score = score_risk([8, 9, 10, 11, 12, current], adverse="up")
            self.assertEqual((score["n"], score["mean"], score["provisional"]), (5, 10, True))
            self.assertAlmostEqual(score["sigma"], math.sqrt(2.5))
            self.assertAlmostEqual(score["z"], (current - 10) / math.sqrt(2.5))
            self.assertEqual(score["band"], "Not established")
        self.assertFalse(score_risk(range(7), adverse="up")["provisional"])

    def test_inclusive_bands_only_on_the_adverse_side(self):
        for adverse, sign in (("up", 1), ("down", -1)):
            for delta, band in ((-9, "Green"), (0, "Green"), (.99, "Green"), (1, "Yellow"),
                                (1.999, "Yellow"), (2, "Red")):
                with self.subTest(adverse=adverse, delta=delta):
                    result = score_risk([9, 10, 11, 10 + delta * sign], adverse=adverse, bands=FICTIONAL_BANDS)
                    self.assertAlmostEqual(result["z"], sign * delta)
                    self.assertAlmostEqual(result["adverse_z"], delta)
                    self.assertEqual(result["band"], band)
                    self.assertIn("Fictional", result["bands"]["version"])
        custom = score_risk([9, 10, 11, 12], adverse="up", bands=RiskBands("v2", 2, 3))
        self.assertEqual((custom["band"], custom["bands"]["version"]), ("Yellow", "v2"))

    def test_flat_window_does_not_create_a_z_or_a_color(self):
        for current, status in [(1, "Shift from flat baseline"), (2, "Flat at baseline"),
                                (3, "Shift from flat baseline")]:
            score = score_risk([2, 2, current], adverse="down", bands=FICTIONAL_BANDS)
            self.assertEqual((score["sigma"], score["z"], score["band"]), (0, None, "Unknown"))
            self.assertEqual((score["status"], score["is_adverse"]), (status, current < 2))

    def test_reported_decimal_at_the_red_edge_is_not_rounded_down(self):
        for current, band in [(1.7, "Red"), (1.6999999999999997, "Yellow")]:
            score = score_risk([1.4, 1.5, 1.6, current], adverse="up", bands=FICTIONAL_BANDS)
            self.assertEqual(score["band"], band)

    def test_incomplete_suppressed_or_invalid_never_scores(self):
        for window in ([], [1], [1, 2], [0, 1, None], [1, None, 3, 4], [1, 2, True],
                       [1, 2, "suppressed"], [math.nan, 2, 3], [1, 2, math.inf], [1, 2, 10**500]):
            result = score_risk(window, adverse="up", bands=FICTIONAL_BANDS)
            self.assertEqual((result["z"], result["band"], result["status"]), (None, "Unknown", "Unknown"))
            json.dumps(result, allow_nan=False)
        self.assertEqual(score_risk([0, 1, 2], adverse="up")["mean"], .5)

    def test_no_implicit_direction_or_invalid_rules(self):
        with self.assertRaises(ValueError):
            score_risk([1, 2, 3], adverse="either")
        for args in (("", 1, 2), ("v", 0, 1), ("v", 2, 2), ("v", 2, 1),
                     ("v", True, 2), ("v", math.nan, 2), ("v", 1, math.inf)):
            with self.assertRaises(ValueError):
                RiskBands(*args)


class IntakeScreen(unittest.TestCase):
    def test_prohibited_fields_override_even_a_bad_allowlist(self):
        for code, headers in {
            "CP-PRIV-001": ["creditCardNumber", "routing_number", "Bank Account", "Password", "CVV"],
            "CP-PRIV-002": ["SSN", "Social Security #", "government_id", "home address", "e-mail"],
            "CP-PRIV-003": ["Patient Name", "MRN", "Visit Date", "medical_record", "42 CFR Part 2"],
        }.items():
            for header in headers:
                with self.subTest(header=header):
                    v = policies.screen_intake([header], [], allowed_fields=[header])
                    self.assertEqual((v.verdict, v.control, v.stage), ("deny", code, 2))
                    self.assertTrue(v.message and v.fix)

    def test_unknown_duplicate_and_overflow_fields_fail_closed(self):
        for headers, rows in [([], []), (["Extra"], []), (["Total", " Total"], []),
                              (["Total"], [[1, 2]])]:
            verdict = policies.screen_intake(headers, rows, allowed_fields=["Total"])
            self.assertEqual(verdict.verdict, "hold")
        self.assertEqual(policies.screen_intake(["Total"], [[0], [None]], allowed_fields=["Total"]).verdict, "allow")

    def test_values_in_mapped_columns_and_retry_never_stage(self):
        for value, code in [("0000 0000 0000 0000", "CP-PRIV-001"), ("000-00-0000", "CP-PRIV-002"),
                            ("000000000", "CP-PRIV-002"), ("fictional@example.invalid", "CP-PRIV-002")]:
            with self.subTest(code=code), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp)
                drop(folder / "intake/incoming", DAY, change=lambda f: edit_csv(
                    f, "fixdesk", lambda t: t.replace("Opened", value, 1)))
                with patch.object(intake, "_write_standard", side_effect=AssertionError("staged")):
                    for _ in range(2):
                        outcome, = intake.process(folder, "FICTIONAL")
                        self.assertEqual(outcome["status"], "quarantined")
                        self.assertEqual(outcome["problems"][0]["code"], code)
                self.assertEqual(len(intake.deliveries(folder)), 1)
                for file in folder.rglob("*"):
                    if file.is_file() and "incoming" not in file.parts:
                        self.assertNotIn(value.encode(), file.read_bytes())

    def test_services_workbook_checks_tabs_notes_and_financial_rows(self):
        def unapproved_text_in_ignored_account(sheets):
            sheets["P&L"][-1][1] = "Unapproved text"

        for change in (lambda s: s.update({"Patient Names": [["example"]]}),
                       lambda s: s["Notes"].append(["MRN", "fictional"]),
                       unapproved_text_in_ignored_account,
                       lambda s: s["P&L"][-1].append("0000-0000-0000-0000"),
                       lambda s: s["P&L"][2].append("Visit Date")):
            with tempfile.TemporaryDirectory() as temp:
                folder = Path(temp)
                folder_in = folder / "intake/incoming/test"
                folder_in.mkdir(parents=True)
                for name, raw in services_sample.north_files("2026-07-01").items():
                    if name.endswith(".xlsx"):
                        sheets = xlsx.read(raw)
                        change(sheets)
                        raw = xlsx.write(sheets)
                    (folder_in / name).write_bytes(raw)
                held, = intake.process(folder, "SVC-NORTH")
                self.assertEqual(held["status"], "quarantined")
                self.assertTrue(held["problems"][0]["code"].startswith("CP-PRIV-"))
                self.assertFalse((folder / "inbox").exists())

    def test_pending_and_refused_folder_names_are_not_shown(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            name = "fictional@example.invalid"
            drop(folder / "intake/incoming", DAY, name)
            self.assertNotIn(name, json.dumps(engagements.summary(folder)))
            held, = intake.process(folder, "FICTIONAL")
            self.assertEqual(held["status"], "quarantined")
            self.assertNotIn(name, json.dumps(engagements.summary(folder)))
            self.assertNotIn(name, json.dumps(intake.deliveries(folder)))
