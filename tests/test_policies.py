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


class ConsultingEdgeCasesAndGovernanceTests(unittest.TestCase):
    def test_normal_consulting_pl_text_and_gl_ids_do_not_false_positive(self):
        rows = [
            ["Payment processing fees", "202607010012", 4200],
            ["Contact center operations", "202607010013", 18500],
            ["Corporate card fees", "202607010014", 650],
        ]
        verdict = policies.screen_intake(
            ["Category", "LedgerRef", "Amount"],
            rows,
            allowed_fields=["Category", "LedgerRef", "Amount"],
        )
        self.assertEqual(verdict.verdict, "allow")

        # Real Luhn credit cards & explicit payment/contact headers still fail closed
        self.assertEqual(
            policies.screen_intake(["Category", "Ref"], [["Fee", "4532-0151-1283-0366"]], allowed_fields=["Category", "Ref"]).control,
            "CP-PRIV-001",
        )
        self.assertEqual(
            policies.screen_intake(["Payment", "Amount"], [], allowed_fields=["Payment", "Amount"]).control,
            "CP-PRIV-001",
        )
        self.assertEqual(
            policies.screen_intake(["Contact List", "Amount"], [], allowed_fields=["Contact List", "Amount"]).control,
            "CP-PRIV-002",
        )

    def test_flat_window_includes_clear_flat_note(self):
        res = score_risk([2, 2, 2], adverse="up", bands=FICTIONAL_BANDS)
        self.assertEqual(res["band"], "Unknown")
        self.assertIn("flat", (res["flat_note"] or "").lower())

    def test_catalog_and_charter_cover_all_eleven_controls(self):
        cat = policies.list_control_points()
        self.assertEqual(cat["count"], 11)
        ids = {c["id"] for c in cat["controls"]}
        self.assertEqual(ids, {
            "CP-PRIV-001", "CP-PRIV-002", "CP-PRIV-003", "CP-CODE-001", "CP-MCP-001",
            "CP-AI-001", "CP-AI-002", "CP-DEC-001", "CP-PUB-001", "CP-AUTH-001", "CP-RET-001",
        })
        charter = policies.export_control_charter("Fictional Consulting Firm")
        self.assertEqual(len(charter["commitments"]), 11)
        self.assertIn("not legal advice", charter["disclaimer"])
        with self.assertRaises(ValueError):
            policies.export_control_charter(" ")

    def test_public_regulatory_url_allowlist_and_client_token_block(self):
        for url in (
            "https://www.sec.gov/rules/final/2024/ia-6546.pdf",
            "https://fred.stlouisfed.org/series/DGS10",
            "https://www.bls.gov/cpi/",
            "https://www.census.gov/",
            "https://www.hhs.gov/",
            "https://www.hrsa.gov/",
        ):
            res = policies.validate_public_regulatory_url(url)
            self.assertEqual(res["verdict"], "allow", url)
            self.assertIn("not legal", res["reference_only_notice"])

        self.assertEqual(policies.validate_public_regulatory_url("http://www.sec.gov/")["verdict"], "deny")
        self.assertEqual(policies.validate_public_regulatory_url("https://example.com/")["verdict"], "deny")
        self.assertEqual(
            policies.validate_public_regulatory_url("https://www.sec.gov/search", params={"client_name": "Acme"})["verdict"],
            "deny",
        )
        self.assertEqual(
            policies.validate_public_regulatory_url("https://www.sec.gov/search?q=AcmeFund", forbidden_tokens=("AcmeFund",))["verdict"],
            "deny",
        )

    def test_lifecycle_policy_gate_enforces_all_refusals(self):
        self.assertIn("CP-CODE-001", policies.evaluate_policy_gate({
            "actor_type": "agent", "agent_id": "TL-DRAFT", "organization": "ORG1",
            "action": "modify_formula", "mcp_verified": True,
        })["control_ids"])
        self.assertIn("CP-PUB-001", policies.evaluate_policy_gate({
            "actor_type": "agent", "agent_id": "TL-DRAFT", "organization": "ORG1",
            "action": "approve_report", "mcp_verified": True,
        })["control_ids"])
        self.assertIn("CP-MCP-001", policies.evaluate_policy_gate({
            "actor_type": "agent", "agent_id": "TL-DRAFT", "organization": "ORG1",
            "action": "draft_heatmap", "mcp_verified": False,
        })["control_ids"])
        self.assertIn("CP-DEC-001", policies.evaluate_policy_gate({
            "actor_type": "human", "organization": "ORG1", "action": "rank_portfolio_managers",
        })["control_ids"])
        self.assertIn("CP-AI-001", policies.evaluate_policy_gate({
            "actor_type": "human", "organization": "ORG1", "action": "draft_summary",
            "destination": "cloud_ai", "contains_client_data": True,
        })["control_ids"])
        self.assertIn("CP-AI-002", policies.evaluate_policy_gate({
            "actor_type": "system", "organization": "ORG1", "action": "fine_tune_model",
            "contains_client_data": True,
        })["control_ids"])

        nda_hold = policies.evaluate_policy_gate({
            "actor_type": "human", "organization": "ORG1", "action": "ingest_client_financials",
            "nda_flowdown_confirmed": False,
        })
        self.assertEqual((nda_hold["verdict"], nda_hold["control_ids"]), ("hold", ["CP-AUTH-001"]))

        ret_hold = policies.evaluate_policy_gate({
            "actor_type": "human", "organization": "ORG1", "action": "delete_working_copies",
            "regulated_books_and_records": True, "archive_handover_confirmed": False,
        })
        self.assertEqual((ret_hold["verdict"], ret_hold["control_ids"]), ("hold", ["CP-RET-001"]))
        self.assertEqual(policies.evaluate_policy_gate({
            "actor_type": "human", "organization": "ORG1", "action": "delete_working_copies",
            "regulated_books_and_records": True, "archive_handover_confirmed": True,
        })["verdict"], "allow")

        self.assertEqual(policies.evaluate_policy_gate({
            "actor_type": "agent", "agent_id": "TL-VIS", "organization": "ORG1",
            "action": "draft_heatmap", "mcp_verified": True,
        })["verdict"], "allow")
        self.assertEqual(policies.evaluate_policy_gate({})["verdict"], "deny")

    def test_sensitivity_tiered_ai_routing_policy_gate(self):
        # 1. High-Sensitivity data -> local_ai allowed
        self.assertEqual(policies.evaluate_policy_gate({
            "actor_type": "agent", "agent_id": "TL-ANL-008", "organization": "ORG1",
            "action": "read_calibration", "mcp_verified": True,
            "destination": "local_ai", "contains_client_data": True,
            "sensitivity_tier": "high_sensitivity",
        })["verdict"], "allow")

        # 2. High-Sensitivity data -> enterprise cloud denied even if opt-in flag set
        hs_cloud = policies.evaluate_policy_gate({
            "actor_type": "agent", "agent_id": "TL-ANL-008", "organization": "ORG1",
            "action": "read_calibration", "mcp_verified": True,
            "destination": "enterprise_zero_training_cloud", "contains_client_data": True,
            "sensitivity_tier": "high_sensitivity", "cloud_ai_opt_in_confirmed": True,
        })
        self.assertEqual(hs_cloud["verdict"], "deny")
        self.assertIn("CP-AI-001", hs_cloud["control_ids"])

        # 3. Standard-Sensitivity data -> enterprise cloud held/denied without written opt-in
        std_no_opt = policies.evaluate_policy_gate({
            "actor_type": "agent", "agent_id": "TL-ANL-008", "organization": "ORG1",
            "action": "read_calibration", "mcp_verified": True,
            "destination": "enterprise_zero_training_cloud", "contains_client_data": True,
            "sensitivity_tier": "standard_business", "cloud_ai_opt_in_confirmed": False,
        })
        self.assertEqual(std_no_opt["verdict"], "deny")
        self.assertIn("CP-AI-001", std_no_opt["control_ids"])

        # 4. Standard-Sensitivity data -> enterprise zero-training cloud allowed with explicit written opt-in
        std_opt = policies.evaluate_policy_gate({
            "actor_type": "agent", "agent_id": "TL-ANL-008", "organization": "ORG1",
            "action": "read_calibration", "mcp_verified": True,
            "destination": "enterprise_zero_training_cloud", "contains_client_data": True,
            "sensitivity_tier": "standard_business", "cloud_ai_opt_in_confirmed": True,
        })
        self.assertEqual(std_opt["verdict"], "allow")

        # 5. Consumer cloud AI always denied for client data, even standard_business with opt-in
        consumer = policies.evaluate_policy_gate({
            "actor_type": "agent", "agent_id": "TL-ANL-008", "organization": "ORG1",
            "action": "read_calibration", "mcp_verified": True,
            "destination": "cloud_ai", "contains_client_data": True,
            "sensitivity_tier": "standard_business", "cloud_ai_opt_in_confirmed": True,
        })
        self.assertEqual(consumer["verdict"], "deny")
        self.assertIn("CP-AI-001", consumer["control_ids"])

    def test_append_only_policy_audit_log_blocks_mutation_and_secrets(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "policy_audit.sqlite"
            log = policies.PolicyAuditLog(db)
            entry = log.record(
                lifecycle_stage="2. Data Sourcing & Intake",
                organization="FICT",
                actor_role="org_analyst",
                verdict="deny",
                control_ids=["CP-PRIV-001"],
                summary="Blocked payment card column before storage",
            )
            self.assertEqual(entry["verdict"], "deny")
            self.assertEqual(len(log.list_entries(organization="FICT")), 1)
            with self.assertRaises(ValueError):
                log.record(
                    lifecycle_stage="2. Data Sourcing & Intake",
                    organization="FICT",
                    actor_role="org_analyst",
                    verdict="deny",
                    control_ids=["CP-PRIV-001"],
                    summary="Blocked 4532-0151-1283-0366",
                )
            conn = sqlite3.connect(db)
            try:
                with self.assertRaises(sqlite3.DatabaseError):
                    conn.execute("UPDATE policy_audit SET verdict = 'allow'")
                with self.assertRaises(sqlite3.DatabaseError):
                    conn.execute("DELETE FROM policy_audit")
            finally:
                conn.close()


class RiskEngineAndRoiTests(unittest.TestCase):
    def test_erm_score_cis_roi_and_packet_rollup(self):
        from throughline import risk_engine
        vh = risk_engine.erm_risk_score([5, 4, 4, 4], likelihood=5)
        self.assertEqual((vh["score"], vh["tier_level"], vh["tier_label"]), (85, 5, "Very High"))

        roi = risk_engine.risk_reduction_roi(35000, 5, 60, 25000)
        self.assertEqual((roi["ale"], roi["avoided_loss"], roi["net_benefit"], roi["roi_pct"]), (175000.0, 105000.0, 80000.0, 320.0))
        self.assertEqual(risk_engine.risk_reduction_roi(35000, 5, 60, 0)["status"], "Unknown")
        self.assertEqual(risk_engine.risk_reduction_roi(35000, None, 60, 25000)["status"], "Unknown")

        pkt = risk_engine.evaluate_risk_packet(
            [
                {"code": "Q1", "question": "Sector risk?", "series": [22, 24, 25, 29, 34, 41], "adverse": "up", "impacts": [5, 4, 4, 4], "likelihood": 5},
                {"code": "Q2", "question": "Scope extras?", "series": [1, 1, 2, 2, 3, 4], "adverse": "up", "impacts": [3, 2, 3, 1], "likelihood": 3},
            ],
            cadence="monthly",
            bands=FICTIONAL_BANDS,
        )
        self.assertEqual((pkt["peak_code"], pkt["peak_score"]), ("Q1", 85))
        self.assertEqual(pkt["items"][0]["stats"]["band"], "Red")
