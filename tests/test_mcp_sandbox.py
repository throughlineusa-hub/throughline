"""Unit, isolation, sensitivity-tier, and deliberately broken tests for the Offline Fictional Sandbox MCP Adapter."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from throughline import learning_engine, mcp_sandbox, policies


class FakeWorkspace:
    def __init__(self, answers=None):
        self.answers = answers or {}
        self.calls = []

    def __call__(self, path):
        self.calls.append(path)
        return self.answers.get(path.split("?")[0], (404, {"error": "not found"}))


class SandboxMCPAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        learning_engine.run_fictional_demo(self.folder)
        self.ledger_path = self.folder / learning_engine.DB
        self.audit_path = self.folder / "mcp_audit.sqlite"

    def _adapter(self, **overrides):
        params = dict(
            session_id="sess-test-1",
            agent_id="TL-CON-014",
            organization="ADVISORY",
            role="org_analyst",
            allowed_scopes=("ENG-101", "ENG-201"),
            sensitivity_tier="high_sensitivity",
            destination="local_ai",
            cloud_ai_opt_in_confirmed=False,
            max_calls=10,
        )
        params.update(overrides)
        fake = FakeWorkspace({"/api/runs": (200, {"runs": [1], "time": {"processing_ms": 9}, "stages": [], "deliveries": [], "incoming": []})})
        return mcp_sandbox.SandboxMCPAdapter(
            mcp_sandbox.SandboxSession(**params),
            workspace_caller=fake,
            ledger_path=self.ledger_path,
            audit_log_path=self.audit_path,
        ), fake

    def test_initialize_tools_resources_and_verified_reads(self):
        adapter, _ = self._adapter()
        init = adapter.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init["result"]["mode"], "offline_fictional_sandbox")
        self.assertFalse(init["result"]["live_network_exposed"])

        tools = adapter.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = {t["name"] for t in tools["result"]["tools"]}
        self.assertIn("get_calibration_summary", names)
        self.assertIn("list_learning_signals", names)
        self.assertIn("get_processing_metrics", names)

        charter = adapter.handle({
            "jsonrpc": "2.0", "id": 3, "method": "resources/read",
            "params": {"uri": "throughline://policies/charter"},
        })
        charter_data = charter["result"]["contents"][0]["data"]
        self.assertEqual(charter_data["organization"], "ADVISORY")
        self.assertEqual(len(charter_data["commitments"]), 11)

        cal = adapter.handle({
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
        })
        self.assertTrue(cal["result"]["tier1_verified"])
        self.assertTrue(cal["result"]["untrusted_data_only"])
        self.assertEqual(cal["result"]["output"]["counts"]["calibrations"], 1)

        gw = adapter.handle({
            "jsonrpc": "2.0", "id": 5, "method": "tools/call",
            "params": {"name": "get_processing_metrics", "arguments": {}},
        })
        self.assertEqual(gw["result"]["output"]["time"]["processing_ms"], 9)

    def test_sensitivity_tier_routing_rules_cp_ai_001(self):
        # high_sensitivity -> enterprise cloud denied even if opt-in flag set
        high_cloud, _ = self._adapter(
            sensitivity_tier="high_sensitivity",
            destination="enterprise_zero_training_cloud",
            cloud_ai_opt_in_confirmed=True,
        )
        res_high = high_cloud.handle({
            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
        })
        self.assertIn("error", res_high)
        self.assertIn("CP-AI-001", res_high["error"]["data"]["control_ids"])

        # standard_business without written opt-in -> denied
        std_no_opt, _ = self._adapter(
            sensitivity_tier="standard_business",
            destination="enterprise_zero_training_cloud",
            cloud_ai_opt_in_confirmed=False,
        )
        res_no_opt = std_no_opt.handle({
            "jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
        })
        self.assertIn("error", res_no_opt)
        self.assertIn("CP-AI-001", res_no_opt["error"]["data"]["control_ids"])

        # standard_business WITH explicit written opt-in -> allowed
        std_ok, _ = self._adapter(
            sensitivity_tier="standard_business",
            destination="enterprise_zero_training_cloud",
            cloud_ai_opt_in_confirmed=True,
        )
        res_ok = std_ok.handle({
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
        })
        self.assertIn("result", res_ok)

        # Consumer cloud_ai ALWAYS denied regardless of tier/opt-in
        consumer, _ = self._adapter(
            sensitivity_tier="standard_business",
            destination="cloud_ai",
            cloud_ai_opt_in_confirmed=True,
        )
        res_cons = consumer.handle({
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
        })
        self.assertIn("error", res_cons)
        self.assertIn("CP-AI-001", res_cons["error"]["data"]["control_ids"])

    def test_isolation_forged_identity_prohibited_data_and_step_caps(self):
        # Cross-scope consultant denial
        consultant, _ = self._adapter(role="org_consultant", allowed_scopes=("ENG-201",))
        denied_scope = consultant.handle({
            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
        })
        self.assertIn("error", denied_scope)

        # Operator sees zero client learning rows
        operator, _ = self._adapter(role="operator_admin", allowed_scopes=())
        denied_op = operator.handle({
            "jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
        })
        self.assertIn("error", denied_op)

        # Unregistered agent_id refused
        rogue, _ = self._adapter(agent_id="TL-FAKE-999")
        denied_rogue = rogue.handle({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
        self.assertIn("error", denied_rogue)
        self.assertIn("CP-MCP-001", denied_rogue["error"]["data"]["control_ids"])

        # Forged identity, prohibited tools, and PII/card in args refused without leaking values into audit log
        adapter, _ = self._adapter(max_calls=2)
        forged = adapter.handle({
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101", "role": "org_admin"}},
        })
        self.assertIn("error", forged)

        for bad_tool in ("rank_employees", "train_model", "approve_report", "drop_tables"):
            res = adapter.handle({
                "jsonrpc": "2.0", "id": 5, "method": "tools/call",
                "params": {"name": bad_tool, "arguments": {}},
            })
            self.assertIn("error", res, bad_tool)

        pii_arg = adapter.handle({
            "jsonrpc": "2.0", "id": 6, "method": "tools/call",
            "params": {"name": "get_calibration_summary", "arguments": {"scope": "123-45-6789"}},
        })
        self.assertIn("error", pii_arg)
        self.assertIn("CP-PRIV-002", pii_arg["error"]["data"]["control_ids"])

        # Audit log contains zero raw SSN strings
        audit_entries = policies.PolicyAuditLog(self.audit_path).list_entries(limit=100)
        self.assertTrue(len(audit_entries) > 0)
        self.assertTrue(all("123-45-6789" not in str(e) for e in audit_entries))

        # Step budget (max_calls=2) allows 2 reads, blocks the 3rd
        for idx in (7, 8):
            ok = adapter.handle({
                "jsonrpc": "2.0", "id": idx, "method": "tools/call",
                "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
            })
            self.assertIn("result", ok)
        capped = adapter.handle({
            "jsonrpc": "2.0", "id": 9, "method": "tools/call",
            "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
        })
        self.assertIn("error", capped)
        self.assertIn("Step limit", capped["error"]["message"])

        # Oversized frame > 4 KB rejected
        huge = adapter.handle({
            "jsonrpc": "2.0", "id": 10, "method": "tools/call",
            "params": {"name": "get_calibration_summary", "arguments": {"scope": "A" * 5000}},
        })
        self.assertIn("error", huge)

    def test_sandbox_demo_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = mcp_sandbox.run_sandbox_demo(Path(tmp))
            self.assertEqual(out["mode"], "offline_fictional_sandbox")
            self.assertTrue(all(out["checks"].values()), out["checks"])
            self.assertGreaterEqual(out["audit_entries"], 8)


if __name__ == "__main__":
    unittest.main()
