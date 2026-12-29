"""Phase 5 (TCLE) comprehensive test suite covering all 14 fictional business scenarios,
three memory layers, six learning modules, TL-GOV-006/007 governance boundaries,
and deliberately broken test cases.
"""

from __future__ import annotations

import json
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import closing
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode

from tests.test_engagements import RID, JUL, Shared
from throughline import (
    autotest,
    config,
    corrections,
    learning_engine,
    methods,
    outcomes,
    recommendations,
    reports,
)


class TCLEScenariosTest(unittest.TestCase):
    """End-to-end verification of all 14 required fictional TCLE scenarios + governance gates."""

    def setUp(self):
        self.root, self.north, self.south = Shared.copy(self)
        self.ledger = learning_engine.CalibrationLedger(self.north / learning_engine.DB)
        self.kb = methods.InstitutionalLibrary(self.root / "learning_center" / "institutional_knowledge.sqlite")

    # ------------------------------------------------------------------
    # Scenario 1: Recommendation meets expectations, misses client goal (REC-0001)
    # ------------------------------------------------------------------
    def test_scenario_01_rec_0001_meets_expectation_misses_client_goal(self):
        # Reuse existing REC-0001: 33.39% start -> >=38% expected -> 39.66% actual -> 40% goal (0.34 pt gap)
        outcomes.record_implementation(
            self.north, "REC-0001", 1, "implemented", "Operations director (fictional)",
            "advisory.partner", "completed_as_planned", review_date="2026-09", evidence_ref="FICTIONAL-IMPL-01",
        )
        ev = outcomes.evaluate_outcome(
            self.north, "REC-0001", "advisory.reviewer", version=1,
            unintended_consequences_code="none_observed",
            alternative_explanations_code="pricing_change",
        )
        self.assertEqual(ev["baseline_value"], 33.39)
        self.assertEqual(ev["expected_value"], 38.0)
        self.assertEqual(ev["actual_value"], 39.66)
        self.assertEqual(ev["target_value"], 40.0)
        self.assertEqual(ev["expected_result"], "Met")
        self.assertEqual(ev["target_status"], "Not met")
        self.assertEqual(ev["remaining_gap"], 0.34)
        self.assertEqual(ev["observed_direction"], "improved")
        self.assertEqual(ev["causation_status"], "unproven_before_after")
        self.assertFalse(ev["demonstrated_effectiveness"])
        self.assertEqual(ev["needs_investigation"], 1)
        self.assertIn("expected_met_but_client_goal_not_met", ev["investigation_reason"])

        # Append-only immutability check on outcome_evaluations
        with closing(sqlite3.connect(self.north / reports.DB)) as db:
            with self.assertRaises(sqlite3.DatabaseError):
                db.execute("UPDATE outcome_evaluations SET actual_value = 41.0 WHERE id = ?", (ev["id"],))
            with self.assertRaises(sqlite3.DatabaseError):
                db.execute("DELETE FROM outcome_evaluations WHERE id = ?", (ev["id"],))

    # ------------------------------------------------------------------
    # Scenario 2: Recommendation accepted but never implemented
    # ------------------------------------------------------------------
    def test_scenario_02_accepted_but_never_implemented(self):
        # REC-0001 is accepted in Shared fixture, with no 'implemented' record yet.
        outcomes.record_implementation(
            self.north, "REC-0001", 1, "not_started", "Operations director (fictional)",
            "advisory.partner", "blocked_resource", review_date="2026-09",
        )
        ev = outcomes.evaluate_outcome(self.north, "REC-0001", "advisory.reviewer", version=1)
        self.assertEqual(ev["decision_status"], "accepted")
        self.assertEqual(ev["implementation_status"], "not_started")
        self.assertEqual(ev["needs_investigation"], 1)
        self.assertIn("accepted_but_not_started", ev["investigation_reason"])

    # ------------------------------------------------------------------
    # Scenario 3: Recommendation implemented but performance worsens
    # ------------------------------------------------------------------
    def test_scenario_03_implemented_but_performance_worsens(self):
        outcomes.record_implementation(
            self.north, "REC-0001", 1, "implemented", "Operations director (fictional)",
            "advisory.partner", "completed_as_planned",
        )
        ev = outcomes.evaluate_outcome(
            self.north, "REC-0001", "advisory.reviewer", version=1,
            unintended_consequences_code="cost_increase",
            actual_override=(30.10, "2026-09", "2026-10-01-fictional-worse"),
        )
        self.assertEqual(ev["implementation_status"], "implemented")
        self.assertEqual(ev["observed_direction"], "worsened")
        self.assertEqual(ev["expected_result"], "Not met")
        self.assertEqual(ev["needs_investigation"], 1)
        self.assertIn("implemented_but_performance_worsened", ev["investigation_reason"])
        self.assertIn("unintended_consequence:cost_increase", ev["investigation_reason"])

    # ------------------------------------------------------------------
    # Scenario 4: Performance improves for an unrelated reason
    # ------------------------------------------------------------------
    def test_scenario_04_improves_for_unrelated_reason(self):
        ev = outcomes.evaluate_outcome(
            self.north, "REC-0001", "advisory.reviewer", version=1,
            unintended_consequences_code="none_observed",
            alternative_explanations_code="unrelated_initiative",
        )
        self.assertEqual(ev["observed_direction"], "improved")
        self.assertEqual(ev["causation_status"], "unproven_before_after")
        self.assertFalse(ev["demonstrated_effectiveness"])
        self.assertIn("improved_with_unrelated_or_confounding_factor", ev["investigation_reason"])

    # ------------------------------------------------------------------
    # Scenario 5: Previously resolved operational problem returns
    # ------------------------------------------------------------------
    def test_scenario_05_previously_resolved_problem_returns(self):
        inv1 = self.ledger.open_investigation(
            scope="ENG-101", problem_code="subcontract_margin_erosion",
            source_ref="RPT-2026-07-v1", actor="advisory.reviewer",
        )
        self.assertFalse(inv1["is_recurring"])
        self.assertEqual(inv1["status"], "open")
        self.ledger.update_investigation(
            investigation_id=inv1["investigation_id"], status="closed",
            actor="advisory.reviewer", reason_code="remediation_verified",
        )
        inv2 = self.ledger.open_investigation(
            scope="ENG-101", problem_code="subcontract_margin_erosion",
            source_ref="RPT-2026-10-v1", actor="advisory.reviewer", reason_code="reappeared_post_close",
        )
        self.assertTrue(inv2["is_recurring"])
        self.assertEqual(inv2["recurring_of_id"], inv1["investigation_id"])
        self.assertEqual(inv2["status"], "returned")

    # ------------------------------------------------------------------
    # Scenario 6: ThroughLine generates a false alarm
    # ------------------------------------------------------------------
    def test_scenario_06_false_alarm(self):
        demo = learning_engine.run_fictional_demo(self.north)
        sig_id = demo["summary"]["signals"][0]["signal_id"]
        self.ledger.record_triage(signal_id=sig_id, tag="false_alarm", note="One-off billing timing shift")
        se = self.ledger.record_self_evaluation(
            scope="ENG-101", cutoff="2026-07-01", eval_class="false_alarm",
            target_ref=sig_id, ground_truth_ref="VERIFIED-LEDGER-2026-07",
            severity="medium", detected_by="advisory.reviewer",
        )
        self.assertEqual(se["eval_class"], "false_alarm")
        self.assertEqual(len(self.ledger.list_self_evaluations(scope="ENG-101")), 1)

    # ------------------------------------------------------------------
    # Scenario 7: ThroughLine fails to identify a known risk
    # ------------------------------------------------------------------
    def test_scenario_07_missed_risk(self):
        se = self.ledger.record_self_evaluation(
            scope="ENG-101", cutoff="2026-08-01", eval_class="missed_risk",
            target_ref="RISK-CONCENTRATION-01", ground_truth_ref="POST-CUTOFF-INCIDENT-01",
            severity="high", detected_by="advisory.reviewer",
        )
        self.assertEqual(se["eval_class"], "missed_risk")
        self.assertEqual(se["ground_truth_ref"], "POST-CUTOFF-INCIDENT-01")

    # ------------------------------------------------------------------
    # Scenario 8: Analyst corrects an inaccurate interpretation
    # ------------------------------------------------------------------
    def test_scenario_08_analyst_corrects_inaccurate_interpretation(self):
        cor = corrections.open_correction(
            self.north, RID[JUL], "narrative", False,
            "Corrected margin mix interpretation during independent review.", "advisory.reviewer",
        )
        se = self.ledger.record_self_evaluation(
            scope="ENG-101", cutoff=JUL, eval_class="incorrect_interpretation",
            target_ref=cor["id"], ground_truth_ref="HAND-CHECK-2026-07",
            severity="medium", detected_by="advisory.reviewer",
        )
        self.assertEqual(se["eval_class"], "incorrect_interpretation")
        self.assertTrue(cor["id"].startswith("COR-"))

    # ------------------------------------------------------------------
    # Scenario 9: User identifies an unanswered business question (Module 3)
    # ------------------------------------------------------------------
    def test_scenario_09_user_identifies_unanswered_question_and_blocks_free_text(self):
        fb = self.ledger.record_structured_feedback(
            scope="ENG-101", target_type="briefing", target_id=RID[JUL],
            submitted_role="consultant", understandable=True, relevant=True,
            actionable=False, evidence_sufficient=False,
            unanswered_question_cat="causal_driver",
            mistake_flagged=False, clarification_needed=True,
        )
        self.assertEqual(fb["unanswered_question_cat"], "causal_driver")
        self.assertEqual(len(self.ledger.list_structured_feedback(scope="ENG-101")), 1)
        # Deliberately broken: unrestricted free-text field must be refused!
        with self.assertRaises(ValueError):
            self.ledger.record_structured_feedback(
                scope="ENG-101", target_type="briefing", target_id=RID[JUL],
                submitted_role="consultant", extra_fields={"free_text": "Client CEO John Smith said..."},
            )

    # ------------------------------------------------------------------
    # Scenario 10: Proposed methodology change fails regression testing
    # ------------------------------------------------------------------
    def test_scenario_10_methodology_change_fails_regression_testing(self):
        p = self.ledger.create_improvement_proposal(
            target_area="risk_model",
            problem_identified="Short baseline windows produced excessive dispersion alerts on flat series.",
            supporting_evidence=["BENCHMARK-FLAT-01", "SEVAL-AGG-04"],
            proposed_improvement="Require at least four verified prior observations before dispersion flagging.",
            expected_benefit="Reduce false alarms on newly onboarded scopes.",
            unintended_consequences="May delay alerting by one period on newly opened scopes.",
            affected_capabilities=["TL-ANL-008", "TL-GOV-006"],
            required_tests=["test_policies", "test_learning_engine"],
            author="advisory.analyst",
            rollback_procedure="Revert to previous risk model version via controlled rollback.",
            initial_state="proposed",
        )
        self.ledger.transition_improvement_proposal(
            proposal_id=p["proposal_id"], to_state="independent_review",
            actor="advisory.reviewer", rationale="Ready for regression test.",
        )
        self.ledger.transition_improvement_proposal(
            proposal_id=p["proposal_id"], to_state="testing",
            actor="advisory.reviewer", rationale="Running 3-backtest and regression suite.",
        )
        # Failed regression MUST block approval!
        with self.assertRaises(ValueError):
            self.ledger.transition_improvement_proposal(
                proposal_id=p["proposal_id"], to_state="approved",
                actor="advisory.reviewer", rationale="Try approving despite failure.",
                test_receipt={"passed": False, "backtests_passed": 2},
            )
        rejected = self.ledger.transition_improvement_proposal(
            proposal_id=p["proposal_id"], to_state="rejected",
            actor="advisory.reviewer", rationale="Regression suite failed benchmark check.",
            test_receipt={"passed": False, "backtests_passed": 2},
        )
        self.assertEqual(rejected["state"], "rejected")

    # ------------------------------------------------------------------
    # Scenario 11: Proposed lesson contains prohibited client information (CP-AI-002)
    # ------------------------------------------------------------------
    def test_scenario_11_prohibited_client_info_blocked_by_cp_ai_002(self):
        # Blocked in Module 5 improvement proposal
        with self.assertRaises(ValueError):
            self.ledger.create_improvement_proposal(
                target_area="explanation_pattern",
                problem_identified="Fictional Services Co in ENG-101 lost $93,000 in 2026-06.",
                supporting_evidence=["BENCHMARK-01"],
                proposed_improvement="Add margin check.",
                expected_benefit="Clearer explanations.",
                unintended_consequences="None expected.",
                affected_capabilities=["TL-CON-007"],
                required_tests=["test_tcle_scenarios"],
                author="advisory.analyst",
                rollback_procedure="Revert version.",
            )
        # Blocked in Module 6 Institutional Memory promotion
        with self.assertRaises(methods.MethodError):
            self.kb.promote_item(
                knowledge_id="KM-LEAK-TEST",
                version="2026-12-29.1",
                content_type="generalized_lesson",
                title="Margin check for Fictional Services Co",
                business_problem="Margin compression",
                process_area="delivery",
                industry_profile="agnostic",
                risk_category="operational",
                analytical_method="variance_decomposition",
                evidence_requirements=["verified_monthly_pl"],
                body={"lesson": "Contact owner@example.com about ENG-101."},
                author="advisory.analyst",
                approved_by="advisory.reviewer",
            )

    # ------------------------------------------------------------------
    # Scenario 13: Evidence is insufficient to evaluate an outcome (Unknown, never 0)
    # ------------------------------------------------------------------
    def test_scenario_13_insufficient_evidence_stays_unknown_never_zero(self):
        finding = reports.detail(self.north, RID[JUL], 1)["body"]["findings"][0]["id"]
        rec = recommendations.create(
            self.north, RID[JUL], 1, "services", "consultant", "advisory.consultant1", finding, "recommendation",
            {
                "action": "Standardize subcontractor quote reviews before project kickoff.",
                "decision_owner": "Operations director (fictional)",
                "expected_benefit": "Gross margin may stabilize above 38%.",
                "measure": "gross_margin_pct", "comparison": "at_least",
                "expected_value": 38, "by_period": "2027-02",
                "limitations": "2027-02 verified cutoff has not arrived yet.",
            },
        )
        recommendations.review(self.north, rec["id"], 1, "services", "analyst", "advisory.reviewer", "reviewed", "")
        recommendations.decide(self.north, rec["id"], 1, "accepted", "Director approved in review.", "advisory.partner")
        ev = outcomes.evaluate_outcome(self.north, rec["id"], "advisory.reviewer", version=1)
        self.assertIsNone(ev["actual_value"])
        self.assertEqual(ev["expected_result"], "Unknown")
        self.assertEqual(ev["target_status"], "Unknown")
        self.assertEqual(ev["observed_direction"], "unknown")
        self.assertEqual(ev["needs_investigation"], 1)
        self.assertIn("insufficient_evidence_missing_actual", ev["investigation_reason"])

    # ------------------------------------------------------------------
    # Scenario 14: Full 9-state improvement, versioning, evaluation & rollback
    # ------------------------------------------------------------------
    def test_scenario_14_full_9_state_improvement_versioning_and_rollback(self):
        p = self.ledger.create_improvement_proposal(
            target_area="verification_procedure",
            problem_identified="Unmatched subcontractor totals occasionally slipped past initial summary checks.",
            supporting_evidence=["BENCHMARK-RECON-01"],
            proposed_improvement="Verify subcontractor cost totals reconcile to job-level cost sum before briefing assembly.",
            expected_benefit="Catch reconciliation gaps before analyst review.",
            unintended_consequences="Adds one deterministic reconciliation check (~5ms).",
            affected_capabilities=["TL-ANL-004", "TL-CON-007"],
            required_tests=["test_tcle_scenarios", "test_cross_phase"],
            author="advisory.analyst",
            rollback_procedure="Mark version rolled_back and reactivate prior verified verification checklist.",
            initial_state="detected",
        )
        pid = p["proposal_id"]
        self.ledger.transition_improvement_proposal(proposal_id=pid, to_state="investigating", actor="advisory.analyst", rationale="Confirming scope.")
        self.ledger.transition_improvement_proposal(proposal_id=pid, to_state="proposed", actor="advisory.analyst", rationale="Proposal complete.")

        # Deliberately broken: author cannot self-review or self-approve!
        with self.assertRaises(PermissionError):
            self.ledger.transition_improvement_proposal(
                proposal_id=pid, to_state="independent_review", actor="advisory.analyst", rationale="Self review attempt."
            )
        # Deliberately broken: AI/system cannot approve or release (CP-PUB-001)!
        with self.assertRaises(PermissionError):
            self.ledger.transition_improvement_proposal(
                proposal_id=pid, to_state="independent_review", actor="ai-agent", actor_type="system", rationale="Auto review."
            )

        self.ledger.transition_improvement_proposal(proposal_id=pid, to_state="independent_review", actor="advisory.reviewer", rationale="Independent review started.")
        self.ledger.transition_improvement_proposal(proposal_id=pid, to_state="testing", actor="advisory.reviewer", rationale="Running regression and 3 backtests.")
        self.ledger.transition_improvement_proposal(
            proposal_id=pid, to_state="approved", actor="advisory.reviewer",
            rationale="All 3 backtests and regression checks passed.",
            test_receipt={"passed": True, "backtests_passed": 3, "regression_suite": "green"},
        )
        released = self.ledger.transition_improvement_proposal(
            proposal_id=pid, to_state="controlled_release", actor="advisory.reviewer",
            rationale="Released as version 2026-12-29.1.", version="2026-12-29.1",
        )
        self.assertEqual(released["version"], "2026-12-29.1")
        self.ledger.transition_improvement_proposal(
            proposal_id=pid, to_state="performance_monitoring", actor="advisory.reviewer",
            rationale="Monitoring post-release verification accuracy.",
        )
        final = self.ledger.transition_improvement_proposal(
            proposal_id=pid, to_state="retained", actor="advisory.reviewer",
            rationale="Post-release performance confirmed; retained.",
            test_receipt={"post_release_passed": True},
        )
        self.assertEqual(final["state"], "retained")
        self.assertEqual(final["reviewer"], "advisory.reviewer")

        # Promote v1 and v2 to Institutional Memory and verify controlled rollback preserves both versions!
        v1 = self.kb.promote_item(
            knowledge_id="KM-RECON-CHECK", version="2026-12-29.1", content_type="verification_procedure",
            title="Subcontractor total reconciliation checklist",
            business_problem="Margin variance verification", process_area="data_verification",
            industry_profile="agnostic", risk_category="data_quality",
            analytical_method="deterministic_reconciliation",
            evidence_requirements=["verified_cost_ledger", "job_summary_totals"],
            body={"steps": ["Compare aggregate cost total against job-level sum before reporting."]},
            author="advisory.analyst", approved_by="advisory.reviewer",
        )
        self.assertEqual(v1["status"], "active")
        v2 = self.kb.promote_item(
            knowledge_id="KM-RECON-CHECK", version="2026-12-29.2", content_type="verification_procedure",
            title="Strict subcontractor total reconciliation checklist",
            business_problem="Margin variance verification", process_area="data_verification",
            industry_profile="agnostic", risk_category="data_quality",
            analytical_method="deterministic_reconciliation",
            evidence_requirements=["verified_cost_ledger", "job_summary_totals"],
            body={"steps": ["Require exact cent-level reconciliation before reporting."]},
            author="advisory.analyst", approved_by="advisory.reviewer",
            supersedes_version="2026-12-29.1",
        )
        self.assertEqual(v2["status"], "active")
        rolled = self.kb.rollback_version(
            knowledge_id="KM-RECON-CHECK", bad_version="2026-12-29.2", restore_version="2026-12-29.1",
            actor="advisory.reviewer", rationale="Cent-level rounding tolerance too strict on tax lines.",
        )
        by_ver = {item["version"]: item["status"] for item in rolled}
        self.assertEqual(by_ver, {"2026-12-29.1": "active", "2026-12-29.2": "rolled_back"})
        # Searchable across dimensions
        found = self.kb.search(industry_profile="agnostic", risk_category="data_quality")
        self.assertEqual([(f["knowledge_id"], f["version"]) for f in found], [("KM-RECON-CHECK", "2026-12-29.1")])

    # ------------------------------------------------------------------
    # Supporting Module 1, Economics (TL-CON-005), CP-RET-001, Memory A, Scorecard
    # ------------------------------------------------------------------
    def test_module_1_variability_shift_and_unknown_preservation(self):
        stable_then_noisy = [
            ("2026-01", 40.0), ("2026-02", 40.5), ("2026-03", 39.8),
            ("2026-04", None),  # skipped, never treated as 0
            ("2026-05", 34.0), ("2026-06", 46.0), ("2026-07", 31.0),
        ]
        res = learning_engine.detect_variability_shift(stable_then_noisy, scope="ENG-101", metric="gross_margin_pct")
        self.assertEqual(res["status"], "variability_increased")
        self.assertEqual(res["skipped_missing"], 1)
        self.assertGreater(res["ratio"], 1.75)

    def test_tl_con_005_economics_and_cp_ret_001_deletion_lock(self):
        outcomes.record_economics(self.north, "ENG-101", "2026-07", "setup", "manual", 180, 60, "advisory.partner")
        outcomes.record_economics(self.north, "ENG-101", "2026-08", "recurring", "manual", 90, 30, "advisory.reviewer")
        outcomes.record_economics(self.north, "ENG-101", "2026-09", "recurring", "ai_assisted", 45, 25, "advisory.reviewer")
        summary = outcomes.summarize_economics(self.north, "ENG-101", recurring_revenue_cents=250000, hourly_rate_cents=10000)
        self.assertEqual(summary["setup"]["total_minutes"], 240)
        self.assertEqual(summary["recurring"]["total_minutes"], 190)
        self.assertEqual(summary["effort_comparison"]["status"], "Comparable")
        self.assertEqual(summary["effort_comparison"]["manual_median_minutes"], 120)
        self.assertEqual(summary["effort_comparison"]["ai_assisted_median_minutes"], 70)
        self.assertEqual(summary["recurring_margin_floor_status"], "Met")

        # CP-RET-001: deletion blocked until archive receipt is recorded
        gate_before = outcomes.verify_deletion_allowed(self.north, "ENG-101")
        self.assertFalse(gate_before["allowed"])
        self.assertEqual(gate_before["control_id"], "CP-RET-001")
        outcomes.record_closeout_archive(self.north, "ENG-101", "sha256:abcdef123456", "ARCHIVE-ENG-101-2026", "advisory.partner")
        gate_after = outcomes.verify_deletion_allowed(self.north, "ENG-101")
        self.assertTrue(gate_after["allowed"])

    def test_conversational_memory_isolation_and_expiry(self):
        mem = learning_engine.ConversationalMemory(ttl_seconds=1800)
        mem.update(
            session_id="S-1", user_id="U-1", organization="ADVISORY", engagement_id="ENG-101",
            context={"selected_findings": ["F-1"], "open_question_codes": ["causal_driver"]},
            now_ts=100.0,
        )
        # Cross-engagement access blocked
        with self.assertRaises(PermissionError):
            mem.get(session_id="S-1", user_id="U-1", organization="ADVISORY", engagement_id="ENG-201", now_ts=110.0)
        # Arbitrary free text rejected
        with self.assertRaises(ValueError):
            mem.update(
                session_id="S-1", user_id="U-1", organization="ADVISORY", engagement_id="ENG-101",
                context={"raw_chat": ["secret"]}, now_ts=110.0,
            )
        # Expires after 30 min TTL
        self.assertIsNone(mem.get(session_id="S-1", user_id="U-1", organization="ADVISORY", engagement_id="ENG-101", now_ts=2000.0))

    def test_scorecard_catalog_is_proposed_inactive_with_all_14_kpis(self):
        cat = learning_engine.scorecard_catalog()
        self.assertEqual(cat["status"], "proposed_inactive")
        self.assertEqual(cat["activated_kpis"], 0)
        self.assertEqual(cat["proposed_kpis"], 14)
        req_fields = {
            "id", "name", "status", "threshold", "business_purpose", "formula", "numerator",
            "denominator", "eligible_records", "data_source", "review_frequency",
            "minimum_evidence", "missing_data_treatment", "limitations", "verification_method",
        }
        for kpi in cat["indicators"]:
            self.assertTrue(req_fields <= set(kpi))
            self.assertEqual(kpi["status"], "proposed_inactive")
            self.assertEqual(kpi["threshold"], "Not established")


class TCLECrossPhaseHTTPTest(unittest.TestCase):
    """Scenario 12 + cross-phase HTTP integration tests for Learning Review Center (TL-GOV-007) & TCLE routes."""

    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "data"
        shutil.copytree(Shared.build().root, cls.root)
        (cls.root / "accounts.sqlite").unlink()
        settings = replace(config.load(), data=cls.root, report_dir=cls.root / "issues", verify_on_start=False, autotest_minutes=0)
        cls.server = autotest.PrivateServer(settings)
        cls.addClassCleanup(cls.server.close)

    def client(self, name):
        c = autotest.Client(self.server.url)
        c.sign_in(name, self.server.logins[name])
        return c

    def get(self, client, path, **query):
        return client.json(path + ("?" + urlencode(query) if query else ""))

    def post(self, client, path, **body):
        return client.json(path, method="POST", body=body)

    def test_scenario_12_cross_engagement_and_learning_center_isolation(self):
        partner = self.client("advisory.partner")
        analyst = self.client("advisory.reviewer")
        unassigned = self.client("advisory.consultant2")
        outsider = self.client("org1.admin")
        operator = self.client("operator")

        # Authorized partner records implementation + structured feedback; analyst evaluates REC-0001 outcome
        st, _ = self.post(
            partner, "/api/engagements/implementations",
            engagement="ENG-101", recommendation="REC-0001", version=1,
            status="implemented", owner="Operations director (fictional)", note_code="completed_as_planned",
        )
        self.assertEqual(st, 200)
        st, ev = self.post(
            analyst, "/api/engagements/outcome-evaluations",
            engagement="ENG-101", recommendation="REC-0001", version=1,
            unintended_consequences_code="none_observed", alternative_explanations_code="pricing_change",
        )
        self.assertEqual(st, 200, ev)
        self.assertEqual((ev["expected_result"], ev["target_status"], ev["remaining_gap"]), ("Met", "Not met", 0.34))

        # Scenario 12: Unauthorized user attempts to access ENG-101 learning & outcome history -> blocked!
        for path, query in (
            ("/api/engagements/implementations", {"engagement": "ENG-101"}),
            ("/api/engagements/outcome-evaluations", {"engagement": "ENG-101"}),
            ("/api/engagements/economics", {"engagement": "ENG-101"}),
            ("/api/learning-center/overview", {"engagement": "ENG-101"}),
        ):
            for who in (unassigned, outsider, operator):
                code, body = self.get(who, path, **query)
                self.assertIn(code, (403, 404), f"{path} should refuse unauthorized user")
                self.assertNotIn("Services Co", json.dumps(body))
                self.assertNotIn("39.66", json.dumps(body))

        # System-level Learning Review Center works for operator with ZERO client data!
        code, sys_view = self.get(operator, "/api/learning-center/overview")
        self.assertEqual(code, 200, sys_view)
        self.assertTrue(sys_view["client_data_free_system_view"])
        self.assertIsNone(sys_view["engagement_learning"])
        self.assertEqual(sys_view["available_engagements"], [])
        self.assertEqual(sys_view["scorecard_catalog"]["activated_kpis"], 0)
        self.assertNotIn("Services Co", json.dumps(sys_view))

        # Authorized analyst sees engagement learning inside Learning Review Center
        code, eng_view = self.get(analyst, "/api/learning-center/overview", engagement="ENG-101")
        self.assertEqual(code, 200, eng_view)
        self.assertEqual(eng_view["engagement_learning"]["engagement"]["id"], "ENG-101")
        self.assertEqual(len(eng_view["engagement_learning"]["outcome_evaluations"]["evaluations"]), 1)

        # Free-text feedback rejected over HTTP (Module 3)
        code, _ = self.post(
            partner, "/api/engagements/feedback",
            engagement="ENG-101", target_type="briefing", target_id=RID[JUL],
            understandable=True, unanswered_question_cat="causal_driver",
            free_text="Should never be accepted",
        )
        self.assertEqual(code, 400)

        # Module 5 proposal via HTTP: client data refused (400), clean proposal accepted & independent review enforced
        code, _ = self.post(
            analyst, "/api/learning-center/proposals",
            target_area="explanation_pattern",
            problem_identified="Fictional Services Co margin fell in ENG-101",
            supporting_evidence=["REF-1"], proposed_improvement="Clarify notes",
            expected_benefit="Clearer notes", unintended_consequences="None",
            affected_capabilities=["TL-CON-007"], required_tests=["test_tcle_scenarios"],
            rollback_procedure="Revert version",
        )
        self.assertEqual(code, 400)

        code, prop = self.post(
            analyst, "/api/learning-center/proposals",
            target_area="explanation_pattern",
            problem_identified="Subcontractor cost swings need clearer breakdown wording.",
            supporting_evidence=["BENCHMARK-01"],
            proposed_improvement="Always show subcontractor cost share beside gross margin.",
            expected_benefit="Fewer clarification requests on cost-driver briefings.",
            unintended_consequences="Slightly denser summary paragraph.",
            affected_capabilities=["TL-CON-007"], required_tests=["test_tcle_scenarios"],
            rollback_procedure="Revert explanation pattern template to prior version.",
        )
        self.assertEqual(code, 200, prop)
        # Author self-review blocked with 403!
        code, _ = self.post(
            analyst, "/api/learning-center/proposals/transition",
            proposal_id=prop["proposal_id"], to_state="independent_review", rationale="Self review attempt.",
        )
        self.assertEqual(code, 403)
        # Different human (partner) succeeds!
        code, reviewed = self.post(
            partner, "/api/learning-center/proposals/transition",
            proposal_id=prop["proposal_id"], to_state="independent_review", rationale="Independent review started.",
        )
        self.assertEqual(code, 200, reviewed)
        self.assertEqual(reviewed["state"], "independent_review")


if __name__ == "__main__":
    unittest.main()
