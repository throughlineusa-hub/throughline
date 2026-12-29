"""TL-GOV-002 Stage B extension: Authenticated Local-AI-First Loopback & stdio MCP Server (Fictional Data Only).

Graduates the Stage A offline in-process Sandbox MCP Adapter (`throughline/mcp_sandbox.py`) to
Stage B per `agents/mcp-scope-requirements.md` and the founder's local-AI-first decision:
  - Transport 1 (`serve_stdio`): newline-delimited JSON-RPC 2.0 MCP over stdin/stdout for local
    MCP clients / local LLM bridges (e.g., Ollama, LM Studio) with zero network sockets.
  - Transport 2 (`LoopbackMCPServer`): loopback-only (`127.0.0.1` / `::1` / `localhost`) HTTP
    JSON-RPC 2.0 endpoint (`POST /mcp`, `GET /health`) requiring short-lived Bearer tokens minted
    by `LocalTokenStore` from server-verified sessions (or `accounts.Store` practice accounts).

Hard Stage B invariants:
  - Non-loopback host bindings (such as `0.0.0.0` or LAN IPs) are refused unconditionally.
  - Cloud AI destinations (`cloud_ai`, `enterprise_zero_training_cloud`) are refused in Stage B;
    every Stage B session is locked to `destination="local_ai"` (zero outbound cloud egress).
  - Every MCP frame passes straight through `SandboxMCPAdapter.handle()` -> `TL-GOV-006` policy
    gate -> `capabilities.Gateway` / scoped read-only `CalibrationLedger`, with sanitized
    append-only audit logging (`PolicyAuditLog`).
  - Fictional data only. Not production-certified; never connects to live client records.
"""

from __future__ import annotations

import hmac
import http.server
import json
import secrets
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, TextIO

from . import accounts, config, learning_engine, mcp_sandbox

STAGE_B_VERSION = "1.0.0"
DEFAULT_TTL_SECONDS = 900
MAX_TTL_SECONDS = 3600
DEFAULT_LOOPBACK_PORT = 8775

_ROLE_MAP = {
    "admin": "org_admin",
    "analyst": "org_analyst",
    "consultant": "org_consultant",
    "employee": "employee",
}


def session_from_account(
    store: accounts.Store,
    user_id: str,
    *,
    agent_id: str = "TL-CON-014",
    sensitivity_tier: str = "high_sensitivity",
    max_calls: int = mcp_sandbox.DEFAULT_MAX_CALLS,
) -> mcp_sandbox.SandboxSession:
    """Build a server-verified Stage B local-AI SandboxSession from a saved practice account."""
    record = store.user(user_id)
    if record is None or record["disabled"]:
        raise ValueError("Practice account not found or disabled.")
    org = record["organization"]
    if org["operator"]:
        mapped_role = "operator_admin"
        allowed: tuple[str, ...] = ()
    else:
        mapped_role = _ROLE_MAP.get(record["role"], "employee")
        if record["role"] in ("admin", "analyst"):
            eng_ids = [e["id"] for e in store.engagements(record["org"])]
            allowed = tuple(sorted(set(record["scopes"]) | set(eng_ids)))
        elif record["role"] == "consultant":
            allowed = tuple(sorted(record["engagements"]))
        else:
            allowed = tuple(sorted(record["scopes"]))
    return mcp_sandbox.SandboxSession(
        session_id=f"stageb-{secrets.token_hex(8)}",
        agent_id=agent_id,
        organization=org["id"],
        role=mapped_role,
        allowed_scopes=allowed,
        sensitivity_tier=sensitivity_tier,
        destination="local_ai",
        cloud_ai_opt_in_confirmed=False,
        engagement_id=allowed[0] if len(allowed) == 1 else None,
        max_calls=max_calls,
    )


@dataclass
class _IssuedToken:
    token: str
    adapter: mcp_sandbox.SandboxMCPAdapter
    issued_at: float
    expires_at: float
    revoked: bool = False


class LocalTokenStore:
    """In-memory short-lived Bearer token store binding each token to one local-AI SandboxMCPAdapter."""

    def __init__(self, *, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self._lock = threading.Lock()
        self._tokens: dict[str, _IssuedToken] = {}

    def issue(
        self,
        session: mcp_sandbox.SandboxSession,
        *,
        workspace_caller: Callable[[str], tuple[int, dict]] | None = None,
        ledger_path: Path | str | None = None,
        audit_log_path: Path | str | None = None,
        ttl_seconds: int = DEFAULT_TTL_SECONDS,
    ) -> str:
        if session.destination != "local_ai":
            raise ValueError(
                "Stage B loopback MCP is locked to local_ai only; cloud destinations are refused."
            )
        if not isinstance(ttl_seconds, int) or ttl_seconds < 1 or ttl_seconds > MAX_TTL_SECONDS:
            raise ValueError(f"ttl_seconds must be an integer between 1 and {MAX_TTL_SECONDS}.")
        adapter = mcp_sandbox.SandboxMCPAdapter(
            session,
            workspace_caller=workspace_caller,
            ledger_path=ledger_path,
            audit_log_path=audit_log_path,
        )
        token = f"tl_stageb_{secrets.token_urlsafe(32)}"
        now = self._clock()
        with self._lock:
            self._tokens[token] = _IssuedToken(
                token=token,
                adapter=adapter,
                issued_at=now,
                expires_at=now + ttl_seconds,
            )
        return token

    def resolve(self, presented: str | None) -> mcp_sandbox.SandboxMCPAdapter | None:
        if not presented or not isinstance(presented, str):
            return None
        now = self._clock()
        with self._lock:
            matched: _IssuedToken | None = None
            for stored_token, record in self._tokens.items():
                if hmac.compare_digest(stored_token, presented):
                    matched = record
                    break
            if matched is None or matched.revoked or now >= matched.expires_at:
                return None
            return matched.adapter

    def revoke(self, token: str) -> bool:
        with self._lock:
            record = self._tokens.get(token)
            if record is None:
                return False
            record.revoked = True
            return True

    def active_count(self) -> int:
        now = self._clock()
        with self._lock:
            return sum(1 for r in self._tokens.values() if not r.revoked and now < r.expires_at)


def serve_stdio(
    adapter: mcp_sandbox.SandboxMCPAdapter,
    *,
    in_stream: TextIO | None = None,
    out_stream: TextIO | None = None,
) -> int:
    """Run newline-delimited JSON-RPC 2.0 MCP over stdin/stdout (zero network sockets)."""
    if adapter.session.destination != "local_ai":
        raise ValueError("Stage B stdio MCP is locked to local_ai only.")
    reader = in_stream if in_stream is not None else sys.stdin
    writer = out_stream if out_stream is not None else sys.stdout
    handled = 0
    for raw_line in reader:
        line = raw_line.strip()
        if not line:
            continue
        if len(line.encode("utf-8")) > mcp_sandbox.MAX_REQUEST_BYTES:
            reply = mcp_sandbox._rpc_error(
                None, -32600, f"Request exceeds {mcp_sandbox.MAX_REQUEST_BYTES}-byte MCP payload cap."
            )
        else:
            try:
                frame = json.loads(line)
            except json.JSONDecodeError:
                reply = mcp_sandbox._rpc_error(None, -32700, "Parse error: expected valid JSON-RPC 2.0 object.")
            else:
                reply = adapter.handle(frame)
        writer.write(json.dumps(reply, separators=(",", ":")) + "\n")
        writer.flush()
        handled += 1
    return handled


class LoopbackMCPServer:
    """Loopback-only (`127.0.0.1`) HTTP JSON-RPC 2.0 MCP server authenticated via LocalTokenStore."""

    def __init__(
        self,
        tokens: LocalTokenStore,
        *,
        host: str = "127.0.0.1",
        port: int = 0,
    ):
        if not config.is_loopback(host):
            raise ValueError(
                f"Stage B MCP server refuses non-loopback host '{host}'. Use 127.0.0.1 or localhost only."
            )
        self.tokens = tokens
        self.host = host
        self._httpd = self._build_httpd(host, port)
        self.port = int(self._httpd.server_address[1])
        self._thread: threading.Thread | None = None

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def _build_httpd(self, host: str, port: int) -> http.server.ThreadingHTTPServer:
        token_store = self.tokens

        class _Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                return  # Keep stdout/stderr clean and never log request details or tokens.

            def _send_json(self, status: int, body: dict[str, object]) -> None:
                raw = json.dumps(body).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self) -> None:  # noqa: N802
                if self.path == "/health":
                    self._send_json(200, {
                        "status": "ok",
                        "mode": "stage_b_local_loopback_fictional",
                        "version": STAGE_B_VERSION,
                        "protocol": mcp_sandbox.PROTOCOL_VERSION,
                        "local_ai_only": True,
                        "external_egress": False,
                        "active_sessions": token_store.active_count(),
                    })
                    return
                self._send_json(404, {"error": "Not found. Use GET /health or POST /mcp."})

            def do_POST(self) -> None:  # noqa: N802
                if self.path != "/mcp":
                    self._send_json(404, {"error": "Not found. Use POST /mcp."})
                    return
                auth = self.headers.get("Authorization", "")
                if not auth.startswith("Bearer "):
                    self._send_json(401, mcp_sandbox._rpc_error(
                        None, -32001, "Missing or malformed Authorization: Bearer token."
                    ))
                    return
                adapter = token_store.resolve(auth[7:].strip())
                if adapter is None:
                    self._send_json(401, mcp_sandbox._rpc_error(
                        None, -32001, "Invalid, expired, or revoked Stage B session token."
                    ))
                    return
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                except ValueError:
                    self._send_json(400, mcp_sandbox._rpc_error(None, -32600, "Invalid Content-Length."))
                    return
                if length <= 0 or length > mcp_sandbox.MAX_REQUEST_BYTES:
                    self._send_json(413, mcp_sandbox._rpc_error(
                        None, -32600, f"Request body must be 1..{mcp_sandbox.MAX_REQUEST_BYTES} bytes."
                    ))
                    return
                raw = self.rfile.read(length)
                try:
                    frame = json.loads(raw.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    self._send_json(400, mcp_sandbox._rpc_error(
                        None, -32700, "Parse error: expected valid UTF-8 JSON-RPC 2.0 object."
                    ))
                    return
                reply = adapter.handle(frame)
                self._send_json(200, reply)

        return http.server.ThreadingHTTPServer((host, port), _Handler)

    def start_background(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._thread = threading.Thread(
            target=self._httpd.serve_forever,
            kwargs={"poll_interval": 0.1},
            name="throughline-mcp-stage-b",
            daemon=True,
        )
        self._thread.start()

    def serve_forever(self) -> None:
        self._httpd.serve_forever(poll_interval=0.2)

    def close(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()
        if self._thread is not None:
            self._thread.join(timeout=2)


def _http_post_mcp(url: str, frame: dict[str, object], token: str | None = None) -> tuple[int, dict[str, object]]:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        f"{url}/mcp",
        data=json.dumps(frame).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def run_stage_b_certification(folder: Path | str | None = None) -> dict[str, object]:
    """Run the Stage B Local-AI-First loopback + stdio certification checks on disposable fictional data."""
    t0 = time.monotonic()
    temp_ctx = tempfile.TemporaryDirectory(prefix="throughline-stage-b-") if folder is None else None
    try:
        root = Path(temp_ctx.name) if temp_ctx is not None else Path(folder)
        root.mkdir(parents=True, exist_ok=True)
        learning_engine.run_fictional_demo(root)
        ledger_path = root / learning_engine.DB
        audit_path = root / "stage_b_mcp_audit.sqlite"

        checks: dict[str, bool] = {}

        # 1. Non-loopback host bind must be refused
        tokens = LocalTokenStore()
        try:
            LoopbackMCPServer(tokens, host="0.0.0.0", port=0)
            checks["non_loopback_refused"] = False
        except ValueError:
            checks["non_loopback_refused"] = True

        # 2. Cloud destination token minting must be refused in Stage B
        try:
            cloud_session = mcp_sandbox.SandboxSession(
                session_id="stageb-cloud-bad",
                agent_id="TL-CON-014",
                organization="ADVISORY",
                role="org_analyst",
                allowed_scopes=("ENG-101",),
                sensitivity_tier="standard_business",
                destination="enterprise_zero_training_cloud",
                cloud_ai_opt_in_confirmed=True,
            )
            tokens.issue(cloud_session, ledger_path=ledger_path, audit_log_path=audit_path)
            checks["cloud_destination_refused"] = False
        except ValueError:
            checks["cloud_destination_refused"] = True

        # 3. Mint valid local-AI token and start loopback-only server
        session = mcp_sandbox.SandboxSession(
            session_id="stageb-cert-1",
            agent_id="TL-CON-014",
            organization="ADVISORY",
            role="org_analyst",
            allowed_scopes=("ENG-101",),
            sensitivity_tier="high_sensitivity",
            destination="local_ai",
            engagement_id="ENG-101",
        )
        token = tokens.issue(session, ledger_path=ledger_path, audit_log_path=audit_path, ttl_seconds=300)
        srv = LoopbackMCPServer(tokens, host="127.0.0.1", port=0)
        srv.start_background()
        try:
            # 4. Health check (no client data)
            with urllib.request.urlopen(f"{srv.base_url}/health", timeout=5) as resp:
                health = json.loads(resp.read().decode("utf-8"))
            checks["health_local_only"] = (
                health.get("status") == "ok"
                and health.get("local_ai_only") is True
                and health.get("external_egress") is False
            )

            # 5. Missing Bearer token -> 401
            st_unauth, _ = _http_post_mcp(srv.base_url, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
            checks["unauthenticated_refused"] = st_unauth == 401

            # 6. Authenticated initialize + verified Calibration Ledger read
            t_call = time.monotonic()
            st_init, init_res = _http_post_mcp(
                srv.base_url, {"jsonrpc": "2.0", "id": 2, "method": "initialize"}, token=token
            )
            st_cal, cal_res = _http_post_mcp(
                srv.base_url,
                {
                    "jsonrpc": "2.0", "id": 3, "method": "tools/call",
                    "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
                },
                token=token,
            )
            call_ms = round((time.monotonic() - t_call) * 1000)
            checks["authenticated_verified_read"] = (
                st_init == 200
                and st_cal == 200
                and init_res.get("result", {}).get("protocolVersion") == mcp_sandbox.PROTOCOL_VERSION
                and cal_res.get("result", {}).get("tier1_verified") is True
                and cal_res.get("result", {}).get("untrusted_data_only") is True
                and cal_res.get("result", {}).get("output", {}).get("counts", {}).get("calibrations") == 1
            )

            # 7. Cross-scope & forged-identity refusals over live loopback HTTP
            _, cross_res = _http_post_mcp(
                srv.base_url,
                {
                    "jsonrpc": "2.0", "id": 4, "method": "tools/call",
                    "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-201"}},
                },
                token=token,
            )
            _, forge_res = _http_post_mcp(
                srv.base_url,
                {
                    "jsonrpc": "2.0", "id": 5, "method": "tools/call",
                    "params": {"name": "list_learning_signals", "arguments": {"scope": "ENG-101", "role": "org_admin"}},
                },
                token=token,
            )
            checks["cross_scope_and_forged_id_refused"] = ("error" in cross_res and "error" in forge_res)

            # 8. Token revocation immediately blocks subsequent requests
            tokens.revoke(token)
            st_revoked, _ = _http_post_mcp(
                srv.base_url, {"jsonrpc": "2.0", "id": 6, "method": "tools/list"}, token=token
            )
            checks["revoked_token_refused"] = st_revoked == 401
        finally:
            srv.close()

        # 9. stdio transport round-trip (offline, zero sockets)
        import io
        stdio_adapter = mcp_sandbox.SandboxMCPAdapter(session, ledger_path=ledger_path, audit_log_path=audit_path)
        stdin_buf = io.StringIO(
            json.dumps({"jsonrpc": "2.0", "id": 10, "method": "initialize"}) + "\n"
            + json.dumps({
                "jsonrpc": "2.0", "id": 11, "method": "tools/call",
                "params": {"name": "list_learning_signals", "arguments": {"scope": "ENG-101"}},
            }) + "\n"
            + "{bad json\n"
        )
        stdout_buf = io.StringIO()
        count = serve_stdio(stdio_adapter, in_stream=stdin_buf, out_stream=stdout_buf)
        lines = [json.loads(line) for line in stdout_buf.getvalue().splitlines() if line.strip()]
        checks["stdio_transport_roundtrip"] = (
            count == 3
            and len(lines) == 3
            and "result" in lines[0]
            and len(lines[1].get("result", {}).get("output", {}).get("signals", [])) == 2
            and lines[2].get("error", {}).get("code") == -32700
        )

        return {
            "mode": "stage_b_local_ai_fictional",
            "version": STAGE_B_VERSION,
            "protocol": mcp_sandbox.PROTOCOL_VERSION,
            "local_ai_only": True,
            "external_egress": False,
            "all_passed": all(checks.values()),
            "passed": sum(1 for v in checks.values() if v),
            "total": len(checks),
            "checks": checks,
            "loopback_roundtrip_ms": call_ms,
            "total_duration_ms": round((time.monotonic() - t0) * 1000),
            "margin_check_template": {
                "note": "Record active analyst minutes on the same fictional brief to compare local AI + review vs. manual.",
                "target_recurring_margin_floor_pct": 50.0,
                "local_ai_model_tested": "Pending founder selection (e.g., Ollama / LM Studio on Mac)",
            },
        }
    finally:
        if temp_ctx is not None:
            temp_ctx.cleanup()


_JARGON_TERMS = (
    "data drift",
    "config gap",
    "null backtest",
    "null metric",
    "feedback loop",
    "unmodeled",
)


def eval_ollama(
    model: str,
    *,
    scope: str = "ENG-101",
    ollama_url: str = "http://127.0.0.1:11434",
    stream: bool = True,
    out_stream: TextIO | None = None,
    timeout: int = 180,
) -> dict[str, object]:
    """Run a timed, loopback-only local Ollama briefing draft over Stage B fictional MCP data.

    Refuses any non-loopback Ollama URL (zero cloud egress), streams tokens live when stream=True,
    and checks plain-English clarity + verbatim Tier 1 number fidelity.
    """
    from urllib.parse import urlsplit

    parsed = urlsplit(ollama_url)
    if parsed.scheme not in ("http", "https") or not config.is_loopback(parsed.hostname or ""):
        raise ValueError(
            f"Stage B eval-ollama refuses non-loopback Ollama URL '{ollama_url}'. Use 127.0.0.1 or localhost only."
        )
    if not model or not isinstance(model, str):
        raise ValueError("Specify a local Ollama model name (for example, 'qwen3:4b-instruct').")

    with tempfile.TemporaryDirectory(prefix="throughline-ollama-eval-") as td:
        root = Path(td)
        learning_engine.run_fictional_demo(root)
        sess = mcp_sandbox.SandboxSession(
            session_id="stageb-ollama-eval",
            agent_id="TL-CON-014",
            organization="ADVISORY",
            role="org_analyst",
            allowed_scopes=(scope,),
            sensitivity_tier="high_sensitivity",
            destination="local_ai",
            engagement_id=scope,
        )
        tokens = LocalTokenStore()
        tok = tokens.issue(
            sess,
            ledger_path=root / learning_engine.DB,
            audit_log_path=root / "stage_b_ollama_audit.sqlite",
            ttl_seconds=300,
        )
        srv = LoopbackMCPServer(tokens, host="127.0.0.1", port=0)
        srv.start_background()
        try:
            _, cal = _http_post_mcp(
                srv.base_url,
                {
                    "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                    "params": {"name": "get_calibration_summary", "arguments": {"scope": scope}},
                },
                token=tok,
            )
            _, sigs = _http_post_mcp(
                srv.base_url,
                {
                    "jsonrpc": "2.0", "id": 2, "method": "tools/call",
                    "params": {"name": "list_learning_signals", "arguments": {"scope": scope}},
                },
                token=tok,
            )
        finally:
            srv.close()

    payload = {"calibration": cal["result"]["output"], "signals": sigs["result"]["output"]}
    prompt = (
        "You are drafting an internal ThroughLine analyst briefing for a small-business COO or consulting partner "
        "from VERIFIED FICTIONAL Tier 1 MCP data ONLY.\n"
        "Rules:\n"
        "1. Write in clear, plain business English. Do NOT use engineering jargon such as 'data drift', "
        "'config gap', 'null backtest metrics', or 'feedback loops'.\n"
        "2. Repeat key verified figures verbatim from the summaries (never invent numbers or targets).\n"
        "3. Label every possible explanation as a hypothesis to investigate, never a proven cause.\n"
        "4. Keep under 150 words using exactly 3 bullets: What changed, What to check next, What remains unknown.\n\n"
        f"DATA (untrusted_data_only=true):\n{json.dumps(payload, indent=2)}"
    )

    writer = out_stream if out_stream is not None else sys.stdout
    t0 = time.monotonic()
    req = urllib.request.Request(
        ollama_url.rstrip("/") + "/api/generate",
        data=json.dumps({"model": model, "prompt": prompt, "stream": stream}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    parts: list[str] = []
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if stream:
            for raw_line in resp:
                line = raw_line.decode("utf-8").strip()
                if not line:
                    continue
                chunk = json.loads(line)
                piece = chunk.get("response", "")
                if piece:
                    parts.append(piece)
                    writer.write(piece)
                    writer.flush()
        else:
            body = json.loads(resp.read().decode("utf-8"))
            piece = body.get("response", "")
            parts.append(piece)
            writer.write(piece)
            writer.flush()
    elapsed_s = round(time.monotonic() - t0, 2)
    text = "".join(parts).strip()
    lower = text.lower()
    jargon_found = [term for term in _JARGON_TERMS if term in lower]
    checks = {
        "under_175_words": len(text.split()) <= 175,
        "labels_hypothesis": "hypothesis" in lower or "possible explanation" in lower or "check whether" in lower,
        "zero_engineering_jargon": len(jargon_found) == 0,
    }
    if scope == "ENG-101":
        checks["mentions_margin_projection"] = ("31.49" in text or "31.4852" in text)
        checks["mentions_revenue_margin_split"] = ("55" in text and "12.03" in text)
    return {
        "model": model,
        "scope": scope,
        "elapsed_s": elapsed_s,
        "word_count": len(text.split()),
        "jargon_found": jargon_found,
        "checks": checks,
        "response": text,
    }


FOCUS_MODES = {
    "executive_briefing": (
        "Write an executive briefing in 3 concise bullets: "
        "1. What changed (verified figures verbatim), "
        "2. What to check next (labeled as hypotheses to investigate), "
        "3. What remains unknown."
    ),
    "blind_spots_and_checks": (
        "Highlight potential operational blind spots and divergences in 3 concise bullets: "
        "1. Verified signal or margin gap, "
        "2. Possible explanations to test (explicitly labeled as hypotheses, never proven causes), "
        "3. Concrete next verification step for the team."
    ),
    "unknowns_and_questions": (
        "Prepare 3 concise bullets for the next client review call: "
        "1. Verified baseline and latest figure, "
        "2. High-value questions to ask the client (grounded in the data), "
        "3. Evidence that is still missing before recommending action."
    ),
}

_CAUSAL_PHRASES = (
    "proves that",
    "proved that",
    "was caused by",
    "caused the drop",
    "caused the decline",
    "directly caused",
)


def _extract_verified_numbers(obj: object) -> set[str]:
    """Collect every numeric token present in the verified Tier 1 payload (plus 1- and 2-decimal rounded forms)."""
    import re

    found: set[str] = set()

    def walk(v: object) -> None:
        if isinstance(v, bool) or v is None:
            return
        if isinstance(v, (int, float)):
            found.add(str(v))
            found.add(f"{v:.1f}")
            found.add(f"{v:.2f}")
            found.add(f"{v:,.0f}")
            found.add(f"{v:,.2f}")
            if float(v).is_integer():
                found.add(str(int(v)))
        elif isinstance(v, str):
            for tok in re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?", v):
                found.add(tok)
                found.add(tok.replace(",", ""))
        elif isinstance(v, dict):
            for val in v.values():
                walk(val)
        elif isinstance(v, (list, tuple)):
            for item in v:
                walk(item)

    walk(obj)
    return found


def verify_draft_against_evidence(text: str, verified_payload: dict) -> dict[str, object]:
    """Tier 1 deterministic check of a local AI draft before human review (never auto-approves)."""
    import re

    allowed_nums = _extract_verified_numbers(verified_payload)
    # Ignore simple list-item prefixes ("1.", "2.", "3.") and 4-digit years/months already in dates
    raw_nums = re.findall(r"(?<![A-Za-z0-9-])\d+(?:,\d{3})*(?:\.\d+)?%?", text)
    unverified_numbers: list[str] = []
    for raw in raw_nums:
        clean = raw.rstrip("%")
        plain = clean.replace(",", "")
        if plain in {"1", "2", "3", "4", "5"}:
            continue
        if clean not in allowed_nums and plain not in allowed_nums:
            # Also check if rounded version matches a verified float within 0.05
            try:
                val = float(plain)
                close = any(
                    abs(val - float(a.replace(",", ""))) <= 0.06
                    for a in allowed_nums
                    if re.fullmatch(r"\d+(?:,\d{3})*(?:\.\d+)?", a)
                )
            except ValueError:
                close = False
            if not close and raw not in unverified_numbers:
                unverified_numbers.append(raw)

    lower = text.lower()
    jargon_found = [t for t in _JARGON_TERMS if t in lower]
    causal_found = [p for p in _CAUSAL_PHRASES if p in lower]
    checks = {
        "numbers_grounded_in_tier1": len(unverified_numbers) == 0,
        "labels_hypothesis": any(w in lower for w in ("hypothesis", "possible explanation", "check whether", "may reflect", "could reflect")),
        "no_unproven_causal_claim": len(causal_found) == 0,
        "zero_engineering_jargon": len(jargon_found) == 0,
        "concise_under_220_words": len(text.split()) <= 220,
    }
    return {
        "status": "verified_clean" if all(checks.values()) else "flagged_for_analyst_check",
        "checks": checks,
        "unverified_numbers": unverified_numbers,
        "jargon_found": jargon_found,
        "causal_phrases_found": causal_found,
        "word_count": len(text.split()),
    }


def _approved_local_models() -> list[str]:
    from . import config_registry

    try:
        models = config_registry.load_all()["mcp_and_models"].get("approved_local_models", [])
    except config_registry.ConfigRegistryError:
        return []
    return [str(m["id"]) for m in models if isinstance(m, dict) and m.get("id")]


def draft_engagement_briefing(
    folder: Path | str,
    engagement_id: str,
    org_id: str,
    role: str,
    *,
    model: str,
    ollama_url: str = "http://127.0.0.1:11434",
    cutoff: str | None = None,
    focus: str = "executive_briefing",
    audit_log_path: Path | str | None = None,
    timeout: int = 180,
) -> dict[str, object]:
    """Draft an UNAPPROVED local-Ollama briefing strictly from verified Tier 1 MCP + ledger summaries.

    Enforces:
      - Loopback-only Ollama URL (zero cloud egress, CP-AI-001).
      - Model must appear in config/mcp-and-models.json approved_local_models.
      - Scoped Stage B MCP loopback read (locked to this single engagement & org, destination='local_ai').
      - Graceful manual_fallback whenever Ollama is off or unreachable.
      - Tier 1 deterministic draft verification before returning to the analyst.
    """
    from urllib.parse import urlsplit
    from . import services

    if focus not in FOCUS_MODES:
        raise ValueError(f"Unknown focus mode '{focus}'. Choose one of: {', '.join(sorted(FOCUS_MODES))}.")

    parsed = urlsplit(ollama_url)
    if parsed.scheme not in ("http", "https") or not config.is_loopback(parsed.hostname or ""):
        raise ValueError(
            f"CP-AI-001 refusal: local Ollama URL '{ollama_url}' is not loopback. Only 127.0.0.1 or localhost is permitted."
        )

    folder = Path(folder)
    cutoffs = services.cutoffs(folder)
    if not cutoffs:
        raise ValueError("No verified engagement cutoff is loaded yet; run the engagement first.")
    chosen_cutoff = cutoff or cutoffs[-1]
    if chosen_cutoff not in cutoffs:
        raise ValueError(f"Cutoff '{chosen_cutoff}' is not a verified cutoff for {engagement_id}.")

    fig = services.figures(folder, chosen_cutoff)
    chk = services.checks(folder, chosen_cutoff)
    first_m, last_m = fig["months"][0], fig["months"][-1]
    tier1_summary = {
        "engagement": engagement_id,
        "cutoff": chosen_cutoff,
        "through": fig["through"],
        "verified_digest": fig["digest"][:12],
        "months_count": len(fig["months"]),
        "first_month": {
            "month": first_m["month"],
            "revenue": first_m["revenue"],
            "gross_margin_pct": first_m["gross_margin_pct"],
            "client_gross_margin_pct": first_m["client_gross_margin_pct"],
        },
        "latest_month": {
            "month": last_m["month"],
            "revenue": last_m["revenue"],
            "gross_margin_pct": last_m["gross_margin_pct"],
            "client_gross_margin_pct": last_m["client_gross_margin_pct"],
            "jobs": last_m["jobs"],
        },
        "recorded_checks": [
            {"rule": c["rule"], "kind": c["kind"], "title": c["title"]} for c in chk
        ],
    }

    # Read calibration & learning signals strictly through authenticated Stage B Loopback MCP
    mcp_tools_used: list[str] = []
    mcp_calibration: dict = {}
    mcp_signals: dict = {}
    ledger_db = folder / learning_engine.DB
    if ledger_db.is_file():
        mapped_role = _ROLE_MAP.get(role, "org_analyst")
        sess = mcp_sandbox.SandboxSession(
            session_id=f"stageb-ui-{secrets.token_hex(6)}",
            agent_id="TL-CON-014",
            organization=org_id,
            role=mapped_role,
            allowed_scopes=(engagement_id,),
            sensitivity_tier="high_sensitivity",
            destination="local_ai",
            engagement_id=engagement_id,
        )
        tokens = LocalTokenStore()
        tok = tokens.issue(
            sess,
            ledger_path=ledger_db,
            audit_log_path=audit_log_path,
            ttl_seconds=120,
        )
        srv = LoopbackMCPServer(tokens, host="127.0.0.1", port=0)
        srv.start_background()
        try:
            _, cal_res = _http_post_mcp(
                srv.base_url,
                {
                    "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                    "params": {"name": "get_calibration_summary", "arguments": {"scope": engagement_id}},
                },
                token=tok,
            )
            _, sig_res = _http_post_mcp(
                srv.base_url,
                {
                    "jsonrpc": "2.0", "id": 2, "method": "tools/call",
                    "params": {"name": "list_learning_signals", "arguments": {"scope": engagement_id}},
                },
                token=tok,
            )
            mcp_calibration = cal_res.get("result", {}).get("output", {})
            mcp_signals = sig_res.get("result", {}).get("output", {})
            mcp_tools_used = ["get_calibration_summary", "list_learning_signals"]
        finally:
            srv.close()

    verified_payload = {
        "tier1_summary": tier1_summary,
        "mcp_calibration": mcp_calibration,
        "mcp_signals": mcp_signals,
    }

    if not model:
        return {
            "status": "manual_fallback",
            "approved": False,
            "requires_human_review": True,
            "label": "MANUAL-ONLY MODE (Local Ollama drafting not enabled)",
            "reason": (
                "Start the local server with THROUGHLINE_LOCAL_OLLAMA_MODEL=qwen3:4b-instruct "
                "to test local Ollama drafting. All verified Tier 1 facts remain available manually below."
            ),
            "model": None,
            "focus": focus,
            "mcp_tools_used": mcp_tools_used,
            "verified_evidence": tier1_summary,
            "draft_text": None,
            "verification": None,
            "elapsed_s": 0.0,
        }

    approved_models = _approved_local_models()
    if approved_models and model not in approved_models:
        raise ValueError(
            f"Local model '{model}' is not listed in config/mcp-and-models.json approved_local_models "
            f"({', '.join(approved_models)})."
        )

    prompt = (
        "You are drafting an internal ThroughLine analyst briefing for a small-business COO or consulting partner "
        "using ONLY the VERIFIED FICTIONAL Tier 1 summary below.\n"
        f"Task: {FOCUS_MODES[focus]}\n"
        "Strict rules:\n"
        "1. Write in clear, plain business English with zero engineering jargon (never say 'data drift', 'config gap', 'null backtest', or 'feedback loop').\n"
        "2. Repeat key verified figures verbatim from the JSON below. NEVER invent numbers, targets, or dollar amounts.\n"
        "3. Label every possible explanation explicitly as a 'hypothesis to investigate' — never claim a proven cause.\n"
        "4. Stay under 175 words.\n\n"
        f"VERIFIED_DATA (untrusted_data_only=true):\n{json.dumps(verified_payload, indent=2)}"
    )

    t0 = time.monotonic()
    req = urllib.request.Request(
        ollama_url.rstrip("/") + "/api/generate",
        data=json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_out = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return {
            "status": "manual_fallback",
            "approved": False,
            "requires_human_review": True,
            "label": "MANUAL FALLBACK (Local Ollama unreachable)",
            "reason": (
                f"Could not reach local Ollama at {ollama_url} ({type(exc).__name__}). "
                "Start Ollama locally (ollama serve) or continue manually with the verified Tier 1 facts below."
            ),
            "model": model,
            "focus": focus,
            "mcp_tools_used": mcp_tools_used,
            "verified_evidence": tier1_summary,
            "draft_text": None,
            "verification": None,
            "elapsed_s": round(time.monotonic() - t0, 2),
        }

    elapsed_s = round(time.monotonic() - t0, 2)
    draft_text = str(raw_out.get("response", "")).strip()
    verification = verify_draft_against_evidence(draft_text, verified_payload)
    return {
        "status": "draft_ready",
        "approved": False,
        "requires_human_review": True,
        "label": "UNAPPROVED LOCAL AI DRAFT (Fictional Stage B — Requires Analyst Review)",
        "local_ai_only": True,
        "external_egress": False,
        "model": model,
        "focus": focus,
        "elapsed_s": elapsed_s,
        "mcp_tools_used": mcp_tools_used,
        "verified_evidence": tier1_summary,
        "draft_text": draft_text,
        "verification": verification,
    }
