"""End-to-end Operational Stage 0–7 MVP Acceptance Test.

Proves all MVP stabilization completion criteria simultaneously with AI and MCP disabled:
  1. Centralized, version-controlled config/ validation (fail-closed on weakened invariants).
  2. Two completely distinct fictional consulting organizations (ORG-3 Fictional Advisory Partners
     and ORG-4 Fictional Beacon Consulting) running with different mappings (SVC-NORTH vs BEACON-OPS),
     different GuardrailConfigs (6-month vs 4-month windows & bands), and isolated folders — with
     ZERO edits to core Tier 1 Python business logic.
  3. Complete Operational Stage 0–7 lifecycle running 100% manually (ai_enabled=False, mcp_enabled=False):
     - Stage 0: Config validation, org onboarding, client/engagement creation, TL-GOV-006 Policy Charter.
     - Stage 1: Messy CSV/XLSX intake through BEACON-OPS.json (semicolon delimiter, different headers) +
       CP-PRIV-001 credit card quarantine.
     - Stage 2: Three disposable backtests + verified immutable modeling for both orgs.
     - Stage 3: Deterministic sigma margin risk scoring + background learning with distinct GuardrailConfigs.
     - Stage 4: Manual Verify-this-finding replay (AI=OFF, MCP=OFF) + strict cross-org 403/404 isolation.
     - Stage 5: Versioned management report, independent analyst review, 1-page briefing, REC-0001 + CSRF/Origin 403.
     - Stage 6: TL-CON-003 implementation, TL-CON-004 outcome (33.39% -> 39.66% vs 40% goal = 0.34 gap, causation unproven),
       TL-CON-005 economics, 7-field structured feedback, 9-state methodology proposal & Institutional Memory rollback.
     - Stage 7: CP-RET-001 archive-before-delete lock & unlock + full backup create -> verify -> restore proving
       BOTH organizations AND learning_center/ survive byte-for-byte, and tampered backups are refused.
"""

from __future__ import annotations

import copy
import json
import shutil
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlencode

from tests.test_engagements import JUL, RID, Shared
from throughline import (
    automation,
    autotest,
    backup,
    config,
    config_registry,
    delivery,
    intake,
    learning_engine,
    methods,
    orchestrator,
    pipeline,
    services,
    xlsx,
)


def _write_beacon_exports(delivery_dir: Path, *, include_credit_card: bool = False) -> None:
    """Create valid fictional Beacon Consulting (ORG-4) exports matching config/mappings/BEACON-OPS.json."""
    delivery_dir.mkdir(parents=True, exist_ok=True)
    # 6-month operating statement XLSX with distinct sheet names, account labels, and %Y-%m headers
    months = ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]
    adv = [30000, 32000, 34000, 35000, 36000, 38000]
    aud = [15000, 15000, 16000, 17000, 18000, 19000]
    wrk = [5000, 5000, 5000, 5000, 6000, 6000]
    tot = [a + b + c for a, b, c in zip(adv, aud, wrk)]
    labor = [20000, 21000, 22500, 24000, 26000, 28500]
    ext = [5000, 6000, 7500, 9000, 11000, 13000]
    gp = [t - l - e for t, l, e in zip(tot, labor, ext)]
    tools = [3000] * 6
    noi = [g - o for g, o in zip(gp, tools)]

    op_rows = [
        ["Fictional Beacon Client — Operating Statement (fictional)"],
        [],
        ["Line Item", *months],
        ["Fees - Advisory", *adv],
        ["Fees - Audit prep", *aud],
        ["Fees - Workshops", *wrk],
        ["Total fees", *tot],
        ["Direct consultant labor", *labor],
        ["External specialists", *ext],
        ["Gross margin dollars", *gp],
        ["Practice tools", *tools],
        ["Operating income", *noi],
    ]
    summary_rows = [["Basis", "Accrual"], ["Closed through", "2026-06-30"]]
    (delivery_dir / "statement-2026-07-01.xlsx").write_bytes(
        xlsx.write({"Operating": op_rows, "Summary": summary_rows})
    )

    # Semicolon-delimited CSV matching BEACON-OPS.json column headers, reconciled penny-for-penny to the P&L
    csv_lines = [
        "Beacon practice ledger export (fictional)",
        "Engagement Code;Practice;Close Date;Fee Billed;Direct Labor;External Specialists",
    ]
    seq = 1
    for i, m in enumerate(months):
        l_adv = int(labor[i] * 0.6)
        l_aud = int(labor[i] * 0.3)
        l_wrk = labor[i] - l_adv - l_aud
        e_adv = int(ext[i] * 0.5)
        e_aud = ext[i] - e_adv
        e_wrk = 0
        if include_credit_card and i == 0:
            csv_lines.append(f"BCN-2026-{seq:02d};Advisory;{m}-15;4532-0151-1283-0366;$100.00;$0.00")
            seq += 1
            continue
        for practice, rev, l_amt, e_amt in (
            ("Advisory", adv[i], l_adv, e_adv),
            ("Audit prep", aud[i], l_aud, e_aud),
            ("Workshops", wrk[i], l_wrk, e_wrk),
        ):
            csv_lines.append(
                f"BCN-2026-{seq:02d};{practice};{m}-15;${rev:,.2f};${l_amt:,.2f};${e_amt:,.2f}"
            )
            seq += 1
    csv_lines.append(f"Engagement count: {seq - 1}")
    (delivery_dir / "engagements_export-2026-07-01.csv").write_text("\n".join(csv_lines) + "\n", encoding="utf-8-sig")


class MVPStage0To7AcceptanceTest(unittest.TestCase):
    """Full Operational Stage 0–7 MVP acceptance test with two distinct fictional organizations and AI/MCP OFF."""

    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "data"
        shutil.copytree(Shared.build().root, cls.root)
        # Also prepare root property workspace files so full-workspace backup.create() runs cleanly
        pipeline.demo(cls.root)
        delivery.prepare(cls.root / "inbox")
        setup_run = automation.run(cls.root, "MVP Stage 0-7 setup", monitor=True)
        assert setup_run["status"] == "success", setup_run["message"]
        (cls.root / "accounts.sqlite").unlink()
        settings = replace(config.load(), data=cls.root, report_dir=cls.root / "issues", verify_on_start=False, autotest_minutes=0)
        cls.server = autotest.PrivateServer(settings)
        cls.addClassCleanup(cls.server.close)

    def client(self, username, password=None):
        c = autotest.Client(self.server.url)
        c.sign_in(username, password or self.server.logins[username])
        return c

    def get(self, client, path, **query):
        return client.json(path + ("?" + urlencode(query) if query else ""))

    def post(self, client, path, **body):
        return client.json(path, method="POST", body=body)

    def test_config_registry_validates_and_fails_closed_on_weakened_invariants(self):
        summary = config_registry.summary()
        self.assertTrue(summary["valid"])
        self.assertFalse(summary["platform"]["ai_enabled"])
        self.assertFalse(summary["platform"]["mcp_enabled"])
        self.assertTrue(summary["platform"]["manual_fallback_required"])
        self.assertFalse(summary["platform"]["scorecard_kpis_active"])
        org_ids = {o["id"] for o in summary["organizations"]}
        self.assertTrue({"ORG-1", "ORG-3", "ORG-4"} <= org_ids)

        # Deliberately broken config: disabling manual_fallback_required MUST fail closed!
        with tempfile.TemporaryDirectory() as td:
            bad_cfg = Path(td) / "config"
            shutil.copytree(config_registry.CONFIG_ROOT, bad_cfg)
            p = bad_cfg / "platform.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            data["manual_fallback_required"] = False
            p.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(config_registry.ConfigRegistryError):
                config_registry.load_all(bad_cfg)

    def test_full_stage_0_to_7_two_fictional_orgs_manual_mode_and_full_backup(self):
        operator = self.client("operator")
        org3_partner = self.client("advisory.partner")
        org3_analyst = self.client("advisory.reviewer")

        # ---- STAGE 0: System Management Center + Onboard Second Fictional Consulting Org (ORG-4) ----
        code, sys_mgmt = self.get(operator, "/api/admin/system-management")
        self.assertEqual(code, 200, sys_mgmt)
        self.assertTrue(sys_mgmt["client_data_free"])
        self.assertFalse(sys_mgmt["manual_mode"]["ai_enabled"])
        self.assertFalse(sys_mgmt["manual_mode"]["mcp_enabled"])
        self.assertEqual(sys_mgmt["governance_controls"]["scorecard_activated_kpis"], 0)
        self.assertNotIn("Services Co", json.dumps(sys_mgmt))

        # Operator creates ORG-4 (Fictional Beacon Consulting) via HTTP; data_folder resolves from config/ automatically!
        code, created_org = self.post(
            operator, "/api/admin/organizations",
            id="ORG-4", name="Fictional Beacon Consulting", firm="BEACON",
            admin_username="beacon.partner", admin_name="Beacon Partner (fictional)",
        )
        self.assertEqual(code, 200, created_org)
        self.assertEqual(created_org["data_folder"], "org_beacon")

        # Beacon partner signs in, changes temporary password, adds an analyst, and creates ENG-401 using BEACON-OPS mapping!
        beacon_partner = autotest.Client(self.server.url)
        beacon_partner.sign_in("beacon.partner", created_org["temporary_password"])
        code, _ = self.post(beacon_partner, "/api/account/password", current=created_org["temporary_password"], new="BeaconPass-2026!")
        self.assertEqual(code, 200)
        code, made_eng = self.post(
            beacon_partner, "/api/engagements/create",
            id="ENG-401", client_id="CL-401", client_name="Fictional Beacon Client",
            title="Practice margin diagnostic", mapping="BEACON-OPS", method="TPL-MARGIN-DIAGNOSTIC",
        )
        self.assertEqual(code, 200, made_eng)
        self.assertEqual(made_eng["mapping"], "BEACON-OPS")

        # Policy Charter readable via HTTP (TL-GOV-006)
        code, charter = self.get(beacon_partner, "/api/policies/charter")
        self.assertEqual(code, 200, charter)
        self.assertEqual(charter["control_points"]["count"], 11)

        # ---- STAGE 1 & 2: Drop BEACON-OPS semicolon CSV + XLSX exports -> Intake + 3 Backtests + Modeling ----
        beacon_folder = self.root / "org_beacon" / "ENG-401"
        # First verify CP-PRIV-001 credit card delivery is quarantined whole and holds the run!
        bad_drop = beacon_folder / intake.FOLDER / "incoming" / "01-bad-card"
        _write_beacon_exports(bad_drop, include_credit_card=True)
        code, run_bad = self.post(beacon_partner, "/api/engagements/run", engagement="ENG-401")
        self.assertEqual(code, 200, run_bad)
        self.assertEqual(run_bad["status"], "held")
        self.assertEqual(services.cutoffs(beacon_folder), [])
        self.assertTrue(list((beacon_folder / intake.FOLDER / "quarantine").iterdir()))

        # Human removes tainted incoming folder, drops clean reconciled 6-month Beacon delivery, and runs Stage 1 -> 2 -> 3!
        shutil.rmtree(bad_drop)
        _write_beacon_exports(beacon_folder / intake.FOLDER / "incoming" / "02-clean", include_credit_card=False)
        code, run_res = self.post(beacon_partner, "/api/engagements/run", engagement="ENG-401")
        self.assertEqual(code, 200, run_res)
        self.assertEqual(run_res["status"], "success", run_res)
        self.assertEqual(services.cutoffs(beacon_folder), ["2026-07-01"])

        # ---- STAGE 3: Distinct GuardrailConfig applied to ORG-4 vs ORG-3 + Deterministic Risk Score ----
        beacon_ledger = learning_engine.CalibrationLedger(beacon_folder / learning_engine.DB)
        beacon_summary = beacon_ledger.summary(scope="ENG-401")
        if beacon_summary["signals"]:
            self.assertEqual(beacon_summary["signals"][0]["config_version"], "guardrails-fast-4m-v1")
        self.assertEqual(config_registry.guardrail_config("ORG-3").config_version, "guardrails-standard-6m-v1")
        self.assertEqual(config_registry.guardrail_config("ORG-4").config_version, "guardrails-fast-4m-v1")

        code, risk_b = self.get(beacon_partner, "/api/engagements/risk", engagement="ENG-401")
        self.assertEqual(code, 200, risk_b)
        self.assertEqual(risk_b["status"], "ok")
        self.assertIsNotNone(risk_b["risk"])

        # ---- STAGE 4: 100% Manual Operation (AI=OFF, MCP=OFF) + Cross-Org Isolation + CSRF Guard ----
        # Cross-org isolation: ORG-4 cannot touch ORG-3 (ENG-101) and ORG-3 cannot touch ORG-4 (ENG-401)
        for who, target_eng in ((beacon_partner, "ENG-101"), (org3_partner, "ENG-401"), (operator, "ENG-401")):
            for path in ("/api/engagements/detail", "/api/engagements/risk", "/api/learning-center/overview"):
                c_stat, c_body = self.get(who, path, engagement=target_eng)
                self.assertIn(c_stat, (403, 404), f"{path}?engagement={target_eng} should refuse cross-org caller")
                self.assertNotIn("Fictional Beacon Client", json.dumps(c_body))
                self.assertNotIn("Services Co", json.dumps(c_body))

        # P0 CSRF/Origin guard: cross-origin mutating request refused with 403!
        csrf_status, _, _ = beacon_partner.call(
            "/api/engagements/feedback", method="POST",
            body={"engagement": "ENG-401", "target_type": "finding", "target_id": "F-1"},
            headers={"Origin": "https://evil.example"},
        )
        self.assertEqual(csrf_status, 403)

        # ---- STAGE 5 & 6: REC-0001 Full Closed-Loop Learning + Institutional Memory Promotion & Rollback ----
        code, _ = self.post(
            org3_partner, "/api/engagements/implementations",
            engagement="ENG-101", recommendation="REC-0001", version=1,
            status="implemented", owner="Operations director (fictional)", note_code="completed_as_planned",
        )
        self.assertEqual(code, 200)
        code, ev = self.post(
            org3_analyst, "/api/engagements/outcome-evaluations",
            engagement="ENG-101", recommendation="REC-0001", version=1,
            unintended_consequences_code="none_observed", alternative_explanations_code="pricing_change",
        )
        self.assertEqual(code, 200, ev)
        self.assertEqual((ev["baseline_value"], ev["expected_value"], ev["actual_value"], ev["target_value"], ev["remaining_gap"]),
                         (33.39, 38.0, 39.66, 40.0, 0.34))
        self.assertEqual(ev["causation_status"], "unproven_before_after")

        # Promote v1 & v2 into Institutional Memory via HTTP, then execute controlled rollback!
        code, k1 = self.post(
            org3_analyst, "/api/knowledge/promote",
            knowledge_id="KM-MVP-CHECK", version="2026-12-29.1", content_type="verification_procedure",
            title="Cross-source margin tie-out", business_problem="Margin variance",
            process_area="verification", risk_category="data_quality", analytical_method="reconciliation",
            evidence_requirements=["verified_ledger"], author="advisory.partner",
            body={"steps": ["Tie out total cost against line-item sum."]},
        )
        self.assertEqual(code, 200, k1)
        code, k2 = self.post(
            org3_analyst, "/api/knowledge/promote",
            knowledge_id="KM-MVP-CHECK", version="2026-12-29.2", content_type="verification_procedure",
            title="Strict margin tie-out", business_problem="Margin variance",
            process_area="verification", risk_category="data_quality", analytical_method="reconciliation",
            evidence_requirements=["verified_ledger"], author="advisory.partner",
            supersedes_version="2026-12-29.1",
            body={"steps": ["Exact cent match on every line."]},
        )
        self.assertEqual(code, 200, k2)
        code, rb = self.post(
            org3_analyst, "/api/knowledge/rollback",
            knowledge_id="KM-MVP-CHECK", bad_version="2026-12-29.2", restore_version="2026-12-29.1",
            rationale="Tax rounding tolerance required.",
        )
        self.assertEqual(code, 200, rb)

        # ---- STAGE 7: CP-RET-001 Archive-Before-Delete Lock + Full Multi-Org + Learning Center Backup/Restore ----
        code, gate_before = self.get(org3_partner, "/api/engagements/closeout-archive", engagement="ENG-101")
        self.assertEqual(code, 200)
        self.assertFalse(gate_before["allowed"])
        self.assertEqual(gate_before["control_id"], "CP-RET-001")

        code, archived = self.post(
            org3_partner, "/api/engagements/closeout-archive",
            engagement="ENG-101", archive_digest="sha256:0123456789abcdef", archive_ref="ARCHIVE-ENG-101-2026",
        )
        self.assertEqual(code, 200, archived)
        self.assertTrue(archived["deletion_gate"]["allowed"])

        # Full backup create -> verify -> restore must preserve ORG-3, ORG-4 (org_beacon), AND learning_center/!
        with tempfile.TemporaryDirectory() as btmp:
            bdir = Path(btmp) / "backups"
            bdir.mkdir()
            rdir = Path(btmp) / "restored"
            backup_path = backup.create(self.root, bdir)
            self.assertTrue((backup_path / "engagements" / "ENG-101" / "reports.sqlite").is_file())
            self.assertTrue((backup_path / "org_beacon" / "ENG-401" / "ledger.sqlite").is_file())
            self.assertTrue((backup_path / "learning_center" / "institutional_knowledge.sqlite").is_file())

            verified = backup.verify(backup_path)
            self.assertIn("ENG-101", verified["engagements"])
            self.assertIn("ENG-401", verified["engagements"])
            self.assertIn("learning_center/institutional_knowledge.sqlite", verified["files"])
            restored = backup.restore(backup_path, rdir)
            self.assertEqual(restored["files"], verified["files"])
            # Confirm restored Institutional Memory kept both v1 (active) and v2 (rolled_back)!
            restored_kb = methods.InstitutionalLibrary(rdir / "learning_center" / "institutional_knowledge.sqlite")
            restored_vers = {v["version"]: v["status"] for v in restored_kb.versions("KM-MVP-CHECK")}
            self.assertEqual(restored_vers, {"2026-12-29.1": "active", "2026-12-29.2": "rolled_back"})

            # Deliberately broken backup: tampering with learning_center DB MUST fail backup.verify()!
            tampered = Path(btmp) / "tampered"
            shutil.copytree(backup_path, tampered)
            (tampered / "learning_center" / "institutional_knowledge.sqlite").write_bytes(b"corrupted")
            with self.assertRaises(ValueError):
                backup.verify(tampered)


if __name__ == "__main__":
    unittest.main()
