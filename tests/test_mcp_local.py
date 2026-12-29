"""Tests for TL-GOV-002 Stage B: Authenticated Local-AI-First Loopback & stdio MCP Server (fictional only)."""

import io
import json
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from throughline import accounts, config, learning_engine, mcp_local, mcp_sandbox, policies


class StageBLocalMCPTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        learning_engine.run_fictional_demo(self.root)
        self.ledger = self.root / learning_engine.DB
        self.audit = self.root / "stage_b_audit.sqlite"

    def tearDown(self):
        self.tmp.cleanup()

    def test_token_store_ttl_revocation_and_local_ai_lock(self):
        now = [1000.0]
        store = mcp_local.LocalTokenStore(clock=lambda: now[0])

        # Stage B refuses cloud destinations outright
        for bad_dest in ("cloud_ai", "enterprise_zero_training_cloud"):
            bad = mcp_sandbox.SandboxSession(
                session_id="s-bad", agent_id="TL-CON-014", organization="ADVISORY",
                role="org_analyst", allowed_scopes=("ENG-101",),
                sensitivity_tier="standard_business", destination=bad_dest,
                cloud_ai_opt_in_confirmed=True,
            )
            with self.assertRaises(ValueError):
                store.issue(bad, ledger_path=self.ledger)

        good = mcp_sandbox.SandboxSession(
            session_id="s-good", agent_id="TL-CON-014", organization="ADVISORY",
            role="org_analyst", allowed_scopes=("ENG-101",),
            sensitivity_tier="high_sensitivity", destination="local_ai",
        )
        tok = store.issue(good, ledger_path=self.ledger, ttl_seconds=60)
        self.assertIsNotNone(store.resolve(tok))
        self.assertEqual(store.active_count(), 1)

        # Expires cleanly at TTL
        now[0] += 61.0
        self.assertIsNone(store.resolve(tok))
        self.assertEqual(store.active_count(), 0)

        # Revocation works immediately
        tok2 = store.issue(good, ledger_path=self.ledger, ttl_seconds=300)
        self.assertTrue(store.revoke(tok2))
        self.assertIsNone(store.resolve(tok2))

    def test_session_from_account_maps_practice_accounts_and_blocks_disabled(self):
        store = accounts.Store(self.root / "accounts.sqlite")
        directory = json.loads(config.DEFAULT_DIRECTORY.read_text(encoding="utf-8"))
        store.seed(directory, config.DATA_FOLDERS, must_change=False)
        orgs = {o["id"]: o for o in store.organizations()}
        self.assertIn("ORG-1", orgs)
        members = {m["username"]: m for m in store.members("ORG-1")}
        emp = next(m for m in members.values() if m["role"] == "employee")
        sess = mcp_local.session_from_account(store, emp["id"], agent_id="TL-CON-014")
        self.assertEqual(sess.destination, "local_ai")
        self.assertEqual(sess.role, "employee")
        self.assertEqual(sess.organization, "ORG-1")
        self.assertEqual(list(sess.allowed_scopes), emp["scopes"])

        # Operator maps to operator_admin with zero client scopes
        ops = [m for m in store.members("ORG-TL") if m["organization"]["operator"]]
        op_sess = mcp_local.session_from_account(store, ops[0]["id"], agent_id="TL-CON-014")
        self.assertEqual((op_sess.role, op_sess.allowed_scopes), ("operator_admin", ()))

        # Disabled user is refused
        admin = next(m for m in members.values() if m["role"] == "admin")
        store.set_disabled(admin["id"], emp["id"], True)
        with self.assertRaises(ValueError):
            mcp_local.session_from_account(store, emp["id"], agent_id="TL-CON-014")

    def test_loopback_server_enforces_host_auth_size_and_isolation(self):
        tokens = mcp_local.LocalTokenStore()
        with self.assertRaises(ValueError):
            mcp_local.LoopbackMCPServer(tokens, host="0.0.0.0", port=0)

        sess = mcp_sandbox.SandboxSession(
            session_id="s-http", agent_id="TL-CON-014", organization="ADVISORY",
            role="org_analyst", allowed_scopes=("ENG-101",),
            sensitivity_tier="high_sensitivity", destination="local_ai",
            engagement_id="ENG-101",
        )
        tok = tokens.issue(sess, ledger_path=self.ledger, audit_log_path=self.audit, ttl_seconds=300)
        srv = mcp_local.LoopbackMCPServer(tokens, host="127.0.0.1", port=0)
        srv.start_background()
        try:
            # Oversized body -> 413
            big_req = urllib.request.Request(
                f"{srv.base_url}/mcp",
                data=("x" * (mcp_sandbox.MAX_REQUEST_BYTES + 100)).encode("utf-8"),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {tok}"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(big_req, timeout=5)
            self.assertEqual(ctx.exception.code, 413)

            # Valid read succeeds; PII argument refused and never logged
            st, ok_res = mcp_local._http_post_mcp(
                srv.base_url,
                {
                    "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                    "params": {"name": "list_learning_signals", "arguments": {"scope": "ENG-101"}},
                },
                token=tok,
            )
            self.assertEqual(st, 200)
            self.assertEqual(len(ok_res["result"]["output"]["signals"]), 2)

            st_pii, pii_res = mcp_local._http_post_mcp(
                srv.base_url,
                {
                    "jsonrpc": "2.0", "id": 2, "method": "tools/call",
                    "params": {"name": "list_learning_signals", "arguments": {"scope": "ENG-101", "detector": "4532-0151-1283-0366"}},
                },
                token=tok,
            )
            self.assertEqual(st_pii, 200)
            self.assertIn("error", pii_res)
            entries = policies.PolicyAuditLog(self.audit).list_entries(organization="ADVISORY")
            self.assertNotIn("4532-0151-1283-0366", json.dumps(entries))
        finally:
            srv.close()

    def test_stdio_transport_and_stage_b_certification(self):
        sess = mcp_sandbox.SandboxSession(
            session_id="s-stdio", agent_id="TL-CON-014", organization="ADVISORY",
            role="org_analyst", allowed_scopes=("ENG-101",),
            sensitivity_tier="high_sensitivity", destination="local_ai",
        )
        adapter = mcp_sandbox.SandboxMCPAdapter(sess, ledger_path=self.ledger, audit_log_path=self.audit)
        in_buf = io.StringIO(
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize"}) + "\n"
            + ("x" * (mcp_sandbox.MAX_REQUEST_BYTES + 20)) + "\n"
        )
        out_buf = io.StringIO()
        handled = mcp_local.serve_stdio(adapter, in_stream=in_buf, out_stream=out_buf)
        self.assertEqual(handled, 2)
        lines = [json.loads(line) for line in out_buf.getvalue().splitlines()]
        self.assertEqual(lines[0]["result"]["protocolVersion"], mcp_sandbox.PROTOCOL_VERSION)
        self.assertEqual(lines[1]["error"]["code"], -32600)

        cert = mcp_local.run_stage_b_certification(self.root / "cert")
        self.assertTrue(cert["all_passed"], cert)
        self.assertEqual(cert["passed"], cert["total"])
        self.assertTrue(cert["local_ai_only"])
        self.assertFalse(cert["external_egress"])

    def test_eval_ollama_refuses_remote_url_and_scores_local_stream(self):
        import http.server
        import threading

        # Non-loopback Ollama URL is refused unconditionally
        with self.assertRaises(ValueError):
            mcp_local.eval_ollama("qwen3:4b-instruct", ollama_url="https://example.com")

        # Spin up a tiny loopback mock Ollama server to verify streaming + Tier 1 summary inclusion
        received_prompts = []

        class _MockOllama(http.server.BaseHTTPRequestHandler):
            def log_message(self, format, *args):  # noqa: A002
                return

            def do_POST(self):  # noqa: N802
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                received_prompts.append(body["prompt"])
                reply = (
                    "- What changed: Revenue rose +55.00% while gross margin dropped -12.03 pts; "
                    "July margin is projected at 31.49%.\n"
                    "- What to check next: Hypothesis to investigate: review unpriced extra requests and staffing mix.\n"
                    "- What remains unknown: Whether a one-time mix shift explains the move."
                )
                lines = "".join(
                    json.dumps({"response": tok, "done": False}) + "\n" for tok in (reply[:60], reply[60:])
                ) + json.dumps({"response": "", "done": True}) + "\n"
                raw = lines.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        httpd = http.server.HTTPServer(("127.0.0.1", 0), _MockOllama)
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        t.start()
        try:
            buf = io.StringIO()
            res = mcp_local.eval_ollama(
                "qwen3:4b-instruct",
                scope="ENG-101",
                ollama_url=f"http://127.0.0.1:{port}",
                stream=True,
                out_stream=buf,
            )
        finally:
            httpd.shutdown()
            httpd.server_close()

        # Verify Tier 1 plain-English summary reached the prompt (+55.00% and -12.03)
        self.assertIn("+55.00%", received_prompts[0])
        self.assertIn("-12.03", received_prompts[0])
        self.assertTrue(all(res["checks"].values()), res)
        self.assertEqual(res["jargon_found"], [])
        self.assertIn("31.49%", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
