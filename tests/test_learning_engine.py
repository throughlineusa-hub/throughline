"""Unit, immutability, backtest, and deliberately broken tests for TL-ANL-008 Continuous Learning Engine."""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from decimal import Decimal
from pathlib import Path

from throughline import learning_engine as le


SERVICES_REV = [
    ("2026-01", 60000), ("2026-02", 65000), ("2026-03", 73000),
    ("2026-04", 78000), ("2026-05", 86000), ("2026-06", 93000),
]
SERVICES_MARGIN = [
    ("2026-01", 45.42), ("2026-02", 43.31), ("2026-03", 41.15),
    ("2026-04", 38.01), ("2026-05", 36.21), ("2026-06", 33.39),
]
STUDIO_REV = [
    ("2026-01", 40000), ("2026-02", 42000), ("2026-03", 45000),
    ("2026-04", 46000), ("2026-05", 49000), ("2026-06", 51000),
]
STUDIO_MARGIN = [
    ("2026-01", 52.86), ("2026-02", 52.71), ("2026-03", 52.94),
    ("2026-04", 52.68), ("2026-05", 52.82), ("2026-06", 52.78),
]


class GuardrailConfigTests(unittest.TestCase):
    def test_fast_updatable_short_window_config_and_provisional_flag(self):
        short_cfg = le.GuardrailConfig(
            config_version="young-firm-v1",
            adverse_direction="down",
            min_history_for_forecast=3,
            provisional_below=5,
            lookback_window=4,
            warning_band=Decimal("38.0"),
            critical_band=Decimal("34.0"),
            negotiated_auto_workflows=("profile_staged_export",),
        )
        res = le.forecast_trajectory(
            SERVICES_MARGIN[:4], short_cfg, scope="ENG-YOUNG", metric="gross_margin_pct", next_period="2026-05",
        )
        self.assertTrue(res["provisional"])
        self.assertIn(res["status"], ("early_warning", "watch_drift"))
        self.assertIsNotNone(res["predicted_value"])
        self.assertLess(res["interval_low"], res["predicted_value"])
        self.assertGreater(res["interval_high"], res["predicted_value"])

    def test_invalid_guardrails_and_prohibited_auto_workflows_fail_closed(self):
        with self.assertRaises(ValueError):
            le.GuardrailConfig(config_version="", adverse_direction="down")
        with self.assertRaises(ValueError):
            le.GuardrailConfig(config_version="v1", min_history_for_forecast=2)
        with self.assertRaises(ValueError):
            le.GuardrailConfig(config_version="v1", adverse_direction="down",
                               warning_band=Decimal("30"), critical_band=Decimal("35"))
        with self.assertRaises(ValueError):
            le.GuardrailConfig(config_version="v1", negotiated_auto_workflows=("promote_rule",))
        with self.assertRaises(ValueError):
            le.GuardrailConfig(config_version="v1", negotiated_auto_workflows=("bottom_line_decision",))


class ScannerTests(unittest.TestCase):
    def test_fictional_services_co_emits_early_warning_and_divergence(self):
        cfg = le.GuardrailConfig(
            config_version="services-v1", adverse_direction="down",
            warning_band=Decimal("35.0"), critical_band=Decimal("32.0"),
        )
        fc = le.forecast_trajectory(SERVICES_MARGIN, cfg, scope="ENG-101", metric="gross_margin_pct", next_period="2026-07")
        self.assertEqual(fc["status"], "early_warning")
        self.assertFalse(fc["provisional"])
        self.assertEqual(fc["band_status"], "Critical trajectory")
        self.assertGreater(fc["backtest_n"], 0)
        self.assertLess(fc["predicted_value"], 33.39)

        div = le.scan_divergence(
            SERVICES_REV, SERVICES_MARGIN, cfg,
            scope="ENG-101", metric_a="monthly_revenue", metric_b="gross_margin_pct", adverse_b="down",
        )
        self.assertEqual(div["status"], "blind_spot_detected")
        self.assertAlmostEqual(div["rel_shift_a_pct"], 55.0, places=1)
        self.assertAlmostEqual(div["abs_shift_b"], -12.03, places=2)
        self.assertEqual(div["lead_lag_hits"], div["lead_lag_opportunities"])
        self.assertIn("never proves", div["disclaimer"].lower())

    def test_quiet_studio_stays_quiet(self):
        cfg = le.GuardrailConfig(
            config_version="studio-v1", adverse_direction="down",
            warning_band=Decimal("45.0"), critical_band=Decimal("40.0"),
        )
        fc = le.forecast_trajectory(STUDIO_MARGIN, cfg, scope="ENG-201", metric="gross_margin_pct", next_period="2026-07")
        self.assertEqual(fc["status"], "no_action")
        self.assertEqual(fc["band_status"], "Within comfort band")

        div = le.scan_divergence(
            STUDIO_REV, STUDIO_MARGIN, cfg,
            scope="ENG-201", metric_a="monthly_revenue", metric_b="gross_margin_pct", adverse_b="down",
        )
        self.assertEqual(div["status"], "no_action")

    def test_missing_short_unset_bands_and_noisy_suppression(self):
        cfg_unset = le.GuardrailConfig(config_version="unset-v1", adverse_direction="down")
        fc_unset = le.forecast_trajectory(SERVICES_MARGIN, cfg_unset, scope="ENG-101", metric="gross_margin_pct", next_period="2026-07")
        self.assertEqual(fc_unset["band_status"], "Not established")

        fc_missing = le.forecast_trajectory(
            SERVICES_MARGIN[:-1] + [("2026-06", None)], cfg_unset,
            scope="ENG-101", metric="gross_margin_pct", next_period="2026-07",
        )
        self.assertEqual(fc_missing["status"], "held_missing_latest")
        self.assertIsNone(fc_missing["predicted_value"])

        fc_short = le.forecast_trajectory(
            SERVICES_MARGIN[:3], cfg_unset, scope="ENG-101", metric="gross_margin_pct", next_period="2026-04",
        )
        self.assertEqual(fc_short["status"], "insufficient_history")

        noisy = [("P1", 10), ("P2", 50), ("P3", 12), ("P4", 48), ("P5", 11), ("P6", 49)]
        fc_noisy = le.forecast_trajectory(noisy, cfg_unset, scope="ENG-NOISE", metric="volatile_kpi", next_period="P7")
        self.assertEqual(fc_noisy["status"], "unreliable_suppressed")
        self.assertIsNone(fc_noisy["predicted_value"])


class CalibrationLedgerAndBacktestsTests(unittest.TestCase):
    def test_always_on_any_cadence_calibration_immutability_and_human_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = le.CalibrationLedger(Path(tmp) / le.DB)
            cfg = le.GuardrailConfig(config_version="weekly-v1", adverse_direction="up", min_history_for_forecast=4)
            weekly = [("2026-W37", 16.5), ("2026-W38", 18.0), ("2026-W39", 21.0), ("2026-W40", 24.5)]
            fc = le.forecast_trajectory(weekly, cfg, scope="R01", metric="first_visit_hours", next_period="2026-W41")
            sig_id, is_new = ledger.record_signal(fc)
            self.assertTrue(is_new)
            # Idempotent signal insert
            sig_id_2, is_new_2 = ledger.record_signal(fc)
            self.assertEqual(sig_id, sig_id_2)
            self.assertFalse(is_new_2)

            # Always-on calibration works for non-monthly weekly/event target period
            graded = ledger.record_verified_actual(
                scope="R01", metric="first_visit_hours", target_period="2026-W41",
                actual_value=27.2, verified_source_ref="FICTIONAL-R01-2026-W41",
            )
            self.assertEqual(len(graded), 1)
            self.assertEqual(graded[0]["direction_hit"], 1)
            # Repeat calibration adds zero rows
            self.assertEqual(
                ledger.record_verified_actual(
                    scope="R01", metric="first_visit_hours", target_period="2026-W41",
                    actual_value=27.2, verified_source_ref="FICTIONAL-R01-2026-W41",
                ),
                [],
            )

            # Triage -> generates both data-free methodology recipe and false-alarm guardrail proposal
            ledger.record_triage(signal_id=sig_id, tag="actionable_blind_spot", note="Confirmed scheduling bottleneck")
            ledger.record_triage(signal_id=sig_id, tag="false_alarm", note="Test false alarm 1")
            ledger.record_triage(signal_id=sig_id, tag="false_alarm", note="Test false alarm 2")
            props = ledger.generate_proposals(scope="R01", config=cfg)
            kinds = {p["proposal_kind"] for p in props}
            self.assertIn("client_guardrail_update", kinds)
            self.assertIn("methodology_recipe", kinds)

            # CP-PUB-001: AI agent cannot approve a proposal
            prop_id = props[0]["proposal_id"]
            with self.assertRaises(PermissionError):
                ledger.decide_proposal(
                    proposal_id=prop_id, decision="approved", decided_by="TL-CON-014",
                    rationale="Auto-promoting", actor_type="agent",
                )

            # Human approves cleanly
            dec = ledger.decide_proposal(
                proposal_id=prop_id, decision="approved", decided_by="Richard Casimir",
                rationale="Reviewed backtest evidence and approved.", actor_type="human",
                promoted_version="weekly-v2",
            )
            self.assertEqual(dec["decision"], "approved")

            # SQL triggers refuse edits and deletes on append-only tables
            with closing(sqlite3.connect(ledger.db_path)) as conn:
                for stmt in (
                    "UPDATE signals SET status = 'tampered'",
                    "DELETE FROM signals",
                    "UPDATE calibrations SET actual_value = 0",
                    "DELETE FROM calibrations",
                    "UPDATE triage_feedback SET tag = 'already_known'",
                    "DELETE FROM proposal_decisions",
                ):
                    with self.assertRaises(sqlite3.IntegrityError):
                        conn.execute(stmt)

    def test_cp_ai_002_blocks_client_data_in_methodology_recipes(self):
        for bad in (
            {"recipe": "Check Fictional Services Co. margin"},
            {"recipe": "Watch revenue above $93,000"},
            {"recipe": "Contact owner@client.com for ENG-101"},
            {"recipe": "Review 2026-06 cutoff specifically"},
        ):
            with self.assertRaises(ValueError):
                le.assert_methodology_data_free(bad)
        le.assert_methodology_data_free({"recipe": "Compare revenue trend against fully-loaded gross margin."})

    def test_three_backtests_idempotency_and_broken_run_preserves_live_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            demo_out = le.run_fictional_demo(folder)
            self.assertEqual(demo_out["eng_101_run"]["status"], "success")
            self.assertEqual(len(demo_out["eng_101_run"]["backtests"]), 3)
            self.assertTrue(all(b["status"] == "pass" for b in demo_out["eng_101_run"]["backtests"]))
            digest_after_first = demo_out["summary"]["state_digest"]
            self.assertEqual(demo_out["summary"]["counts"]["signals"], 4)
            self.assertEqual(demo_out["summary"]["counts"]["calibrations"], 1)

            # Repeat demo adds zero duplicates and keeps identical state digest
            repeat_out = le.run_fictional_demo(folder)
            self.assertEqual(repeat_out["eng_101_run"]["signals_added"], 0)
            self.assertEqual(repeat_out["eng_101_run"]["calibrations_added"], 0)
            self.assertEqual(repeat_out["summary"]["state_digest"], digest_after_first)

            # Deliberately broken forecast horizon fails during Backtest 1 without touching live ledger
            cfg = le.GuardrailConfig(config_version="broken-test-v1")
            broken = le.run_learning_cycle(
                folder,
                scope="ENG-101",
                config=cfg,
                forecasts=[{"metric": "gross_margin_pct", "series": SERVICES_MARGIN, "next_period": "2026-08", "horizon": 99}],
            )
            self.assertEqual(broken["status"], "failed")
            self.assertFalse(broken["live_touched"])
            self.assertEqual(le.CalibrationLedger(folder / le.DB).state_digest(), digest_after_first)


if __name__ == "__main__":
    unittest.main()
