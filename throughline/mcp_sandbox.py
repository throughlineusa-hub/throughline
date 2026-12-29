"""TL-GOV-002 extension: Offline Fictional Sandbox MCP Adapter (Stage A — in-process only).

Speaks standard Model Context Protocol (MCP) JSON-RPC 2.0 frames strictly in-process over
fictional data with ZERO network sockets, ZERO external API calls, and ZERO real client records.

Enforces every scope requirement documented in `agents/mcp-scope-requirements.md`:
  - Registered `agent_id` paired with a server-verified `SandboxSession` (never self-asserted).
  - Pre-MCP `TL-GOV-006` policy gate (`policies.evaluate_policy_gate`) including approved
    sensitivity-tier routing (`high_sensitivity` -> local AI only; `standard_business` ->
    local AI or opt-in `enterprise_zero_training_cloud` with written consent; consumer
    `cloud_ai` always refused).
  - Prohibited PII/payment/SSN argument screening (`policies.is_luhn_card_number` / `_ID`).
  - Read-only Class 1 allowlist via `capabilities.Gateway` and scoped `CalibrationLedger` reads.
  - Per-session step budget, 4 KB request cap, 64 KB response cap, and sanitized append-only audit log.
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import capabilities, learning_engine, policies

SANDBOX_VERSION = "1.0.0"
PROTOCOL_VERSION = "2025-06-18"
MAX_REQUEST_BYTES = 4096
MAX_RESPONSE_BYTES = 65536
DEFAULT_MAX_CALLS = 25

SANDBOX_LEARNING_TOOLS: dict[str, dict[str, object]] = {
    "get_calibration_summary": {
        "capability": "TL-ANL-008",
        "scope_class": "Class 1 — Read-only verified intelligence",
        "description": "Read verified Calibration Ledger counts, accuracy metrics, and signals for one authorized scope.",
        "params": {"scope"},
        "allowed_roles": frozenset({"org_admin", "org_analyst", "org_consultant", "employee"}),
    },
    "list_learning_signals": {
        "capability": "TL-ANL-008",
        "scope_class": "Class 1 — Read-only verified intelligence",
        "description": "List verified Tier 1 trajectory forecasts and cross-metric blind-spot signals for one authorized scope.",
        "params": {"scope", "detector"},
        "allowed_roles": frozenset({"org_admin", "org_analyst", "org_consultant", "employee"}),
    },
    "list_learning_proposals": {
        "capability": "TL-ANL-008",
        "scope_class": "Class 3 — Human-approval-only proposals (read-only view)",
        "description": "Inspect pending and decided learning proposals for one authorized scope (read-only; approval stays human-only).",
        "params": {"scope"},
        "allowed_roles": frozenset({"org_admin", "org_analyst"}),
    },
}

ALLOWED_RESOURCES: tuple[dict[str, str], ...] = (
    {
        "uri": "throughline://registry",
        "name": "ThroughLine Capability Registry",
        "mimeType": "application/json",
        "description": "Machine-readable capability catalog metadata (zero client data).",
    },
    {
        "uri": "throughline://policies/charter",
        "name": "ThroughLine Control-Point Charter",
        "mimeType": "application/json",
        "description": "Client-facing 'We will not engage in this activity' charter (zero client data).",
    },
)


@dataclass(frozen=True)
class SandboxSession:
    """Server-verified session bound to one human role, organization, scope list, and sensitivity tier."""

    session_id: str
    agent_id: str
    organization: str
    role: str
    allowed_scopes: tuple[str, ...]
    sensitivity_tier: str = "high_sensitivity"
    destination: str = "local_ai"
    cloud_ai_opt_in_confirmed: bool = False
    engagement_id: str | None = None
    max_calls: int = DEFAULT_MAX_CALLS

    def __post_init__(self) -> None:
        if self.sensitivity_tier not in ("high_sensitivity", "standard_business"):
            raise ValueError("sensitivity_tier must be 'high_sensitivity' or 'standard_business'")
        if self.destination not in ("local_ai", "enterprise_zero_training_cloud", "cloud_ai"):
            raise ValueError("destination must be 'local_ai', 'enterprise_zero_training_cloud', or 'cloud_ai'")
        if self.max_calls < 1 or self.max_calls > 100:
            raise ValueError("max_calls must be between 1 and 100")


def _rpc_ok(req_id: object, result: dict[str, object]) -> dict[str, object]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _rpc_error(req_id: object, code: int, message: str, data: dict[str, object] | None = None) -> dict[str, object]:
    err: dict[str, object] = {"code": code, "message": message}
    if data:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": err}


class SandboxMCPAdapter:
    """Offline in-process JSON-RPC 2.0 MCP sandbox adapter enforcing TL-GOV-006 + capabilities.Gateway."""

    def __init__(
        self,
        session: SandboxSession,
        *,
        workspace_caller: Callable[[str], tuple[int, dict]] | None = None,
        ledger_path: Path | str | None = None,
        audit_log_path: Path | str | None = None,
    ):
        self.session = session
        self.registry = capabilities.load()
        self.cap_ids = {c["id"] for c in self.registry["capabilities"]}
        self.gateway = capabilities.Gateway(workspace_caller) if workspace_caller is not None else None
        self.ledger = learning_engine.CalibrationLedger(ledger_path) if ledger_path is not None else None
        self.audit = policies.PolicyAuditLog(audit_log_path) if audit_log_path is not None else None
        self.call_count = 0
        self.events: list[dict[str, object]] = []

    def _record_audit(
        self,
        *,
        verdict: str,
        control_ids: list[str],
        method: str,
        tool: str | None,
        summary: str,
        duration_ms: int,
    ) -> None:
        entry = {
            "session_id": self.session.session_id,
            "agent_id": self.session.agent_id,
            "organization": self.session.organization,
            "role": self.session.role,
            "sensitivity_tier": self.session.sensitivity_tier,
            "destination": self.session.destination,
            "method": method,
            "tool": tool,
            "verdict": verdict,
            "control_ids": sorted(set(control_ids)),
            "summary": summary,
            "duration_ms": duration_ms,
        }
        self.events.append(entry)
        if self.audit is not None:
            self.audit.record(
                lifecycle_stage="4. Verification, MCP Packaging & Governed AI Synthesis",
                organization=self.session.organization,
                engagement_id=self.session.engagement_id,
                actor_role=self.session.role,
                agent_id=self.session.agent_id,
                verdict=verdict,
                control_ids=sorted(set(control_ids)),
                summary=f"MCP sandbox {method} ({tool or '-'}): {summary}",
            )

    def _screen_arguments(self, arguments: dict[str, object]) -> str | None:
        for k, v in arguments.items():
            if not isinstance(k, str):
                return "CP-MCP-001"
            text = str(v)
            if len(text) > capabilities.MAX_PARAM:
                return "CP-MCP-001"
            if policies.is_luhn_card_number(text):
                return "CP-PRIV-001"
            if policies._ID.search(text):
                return "CP-PRIV-002"
        return None

    def _check_scope_authorized(self, requested_scope: str | None) -> tuple[bool, str | None, str]:
        if self.session.role == "operator_admin":
            return False, None, "Operator admins see system health only, never client learning rows."
        if requested_scope:
            if requested_scope not in self.session.allowed_scopes:
                return False, None, f"Requested scope '{requested_scope}' is outside caller's assigned scopes."
            return True, requested_scope, ""
        if len(self.session.allowed_scopes) == 1:
            return True, self.session.allowed_scopes[0], ""
        return False, None, "Specify one authorized scope within your assigned organization/engagements."

    def handle(self, frame: object) -> dict[str, object]:
        """Handle one offline JSON-RPC 2.0 MCP frame with full fail-closed policy enforcement."""
        t0 = time.monotonic()
        if not isinstance(frame, dict):
            return _rpc_error(None, -32600, "Invalid MCP frame: expected JSON object.")
        req_id = frame.get("id")
        try:
            raw_size = len(json.dumps(frame, default=str).encode("utf-8"))
        except (TypeError, ValueError):
            return _rpc_error(req_id, -32600, "Invalid MCP frame: not JSON-serializable.")
        if raw_size > MAX_REQUEST_BYTES:
            return _rpc_error(req_id, -32600, f"Request exceeds {MAX_REQUEST_BYTES}-byte MCP payload cap.")
        if frame.get("jsonrpc") != "2.0" or not isinstance(frame.get("method"), str):
            return _rpc_error(req_id, -32600, "Expected JSON-RPC 2.0 frame with string 'method'.")

        method = frame["method"]
        params = frame.get("params") or {}
        if not isinstance(params, dict):
            return _rpc_error(req_id, -32602, "MCP 'params' must be a JSON object.")

        # Validate registered agent_id on every call.
        if self.session.agent_id not in self.cap_ids:
            ms = round((time.monotonic() - t0) * 1000)
            self._record_audit(
                verdict="deny", control_ids=["CP-MCP-001"], method=method, tool=None,
                summary="Unregistered agent_id refused.", duration_ms=ms,
            )
            return _rpc_error(req_id, -32001, "CP-MCP-001 refusal: agent_id is not registered in agents/registry.json.",
                              {"control_ids": ["CP-MCP-001"]})

        if method == "initialize":
            ms = round((time.monotonic() - t0) * 1000)
            self._record_audit(
                verdict="allow", control_ids=[], method=method, tool=None,
                summary="Initialized offline fictional MCP sandbox session.", duration_ms=ms,
            )
            return _rpc_ok(req_id, {
                "protocolVersion": PROTOCOL_VERSION,
                "serverInfo": {"name": "throughline-mcp-sandbox", "version": SANDBOX_VERSION},
                "mode": "offline_fictional_sandbox",
                "live_network_exposed": False,
                "scope_contract": "agents/mcp-scope-requirements.md",
                "session": {
                    "agent_id": self.session.agent_id,
                    "role": self.session.role,
                    "sensitivity_tier": self.session.sensitivity_tier,
                    "destination": self.session.destination,
                    "max_calls": self.session.max_calls,
                },
                "capabilities": {"tools": {"listChanged": False}, "resources": {"subscribe": False}},
            })

        if method == "tools/list":
            tools = []
            if self.gateway is not None:
                for name, meta in sorted(capabilities.TOOLS.items()):
                    tools.append({
                        "name": name,
                        "capability": meta["capability"],
                        "scope_class": "Class 1 — Read-only verified intelligence",
                        "parameters": sorted(meta["params"]),
                    })
            if self.ledger is not None:
                for name, meta in sorted(SANDBOX_LEARNING_TOOLS.items()):
                    if self.session.role in meta["allowed_roles"]:
                        tools.append({
                            "name": name,
                            "capability": meta["capability"],
                            "scope_class": meta["scope_class"],
                            "description": meta["description"],
                            "parameters": sorted(meta["params"]),
                        })
            ms = round((time.monotonic() - t0) * 1000)
            self._record_audit(
                verdict="allow", control_ids=[], method=method, tool=None,
                summary=f"Listed {len(tools)} authorized read-only sandbox tools.", duration_ms=ms,
            )
            return _rpc_ok(req_id, {"tools": tools})

        if method == "resources/list":
            cap_resources = [
                {
                    "uri": f"throughline://capabilities/{c['id']}",
                    "name": f"{c['id']} — {c['name']}",
                    "mimeType": "application/json",
                }
                for c in self.registry["capabilities"]
            ]
            ms = round((time.monotonic() - t0) * 1000)
            self._record_audit(
                verdict="allow", control_ids=[], method=method, tool=None,
                summary="Listed zero-client-data metadata resources.", duration_ms=ms,
            )
            return _rpc_ok(req_id, {"resources": [*ALLOWED_RESOURCES, *cap_resources]})

        if method == "resources/read":
            uri = params.get("uri")
            if uri == "throughline://registry":
                body = {"registry_version": self.registry["registry_version"],
                        "count": len(self.registry["capabilities"]),
                        "capabilities": [{"id": c["id"], "name": c["name"], "status": c["status"]}
                                         for c in self.registry["capabilities"]]}
            elif uri == "throughline://policies/charter":
                body = policies.export_control_charter(self.session.organization)
            elif isinstance(uri, str) and uri.startswith("throughline://capabilities/"):
                cid = uri.split("throughline://capabilities/", 1)[1]
                found = next((c for c in self.registry["capabilities"] if c["id"] == cid), None)
                if not found:
                    return _rpc_error(req_id, -32602, f"Unknown capability resource: {cid}")
                body = {k: found[k] for k in ("id", "name", "category", "phase", "status", "spec", "depends_on", "version")}
            else:
                return _rpc_error(req_id, -32602, "Unsupported MCP resource URI (only metadata resources are permitted).")
            ms = round((time.monotonic() - t0) * 1000)
            self._record_audit(
                verdict="allow", control_ids=[], method=method, tool=uri,
                summary="Served metadata resource (zero client data).", duration_ms=ms,
            )
            return _rpc_ok(req_id, {"contents": [{"uri": uri, "mimeType": "application/json", "data": body}]})

        if method == "tools/call":
            return self._handle_tool_call(req_id, params, t0)

        return _rpc_error(req_id, -32601, f"Unsupported MCP method: {method}")

    def _handle_tool_call(self, req_id: object, params: dict[str, object], t0: float) -> dict[str, object]:
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(tool_name, str) or not isinstance(arguments, dict):
            return _rpc_error(req_id, -32602, "tools/call requires string 'name' and object 'arguments'.")

        # Step budget cap
        if self.call_count >= self.session.max_calls:
            ms = round((time.monotonic() - t0) * 1000)
            self._record_audit(
                verdict="deny", control_ids=["CP-MCP-001"], method="tools/call", tool=tool_name,
                summary=f"Per-session call cap ({self.session.max_calls}) reached.", duration_ms=ms,
            )
            return _rpc_error(req_id, -32003, f"Step limit reached: max {self.session.max_calls} MCP calls per session.",
                              {"control_ids": ["CP-MCP-001"]})

        # Block forged identity fields in arguments
        forged = sorted(set(arguments.keys()) & capabilities.IDENTITY)
        if forged:
            ms = round((time.monotonic() - t0) * 1000)
            self._record_audit(
                verdict="deny", control_ids=["CP-MCP-001"], method="tools/call", tool=tool_name,
                summary=f"Refused forged identity parameter(s): {', '.join(forged)}.", duration_ms=ms,
            )
            return _rpc_error(req_id, -32001, "Identity and organization come from the verified session, never arguments.",
                              {"control_ids": ["CP-MCP-001"]})

        # Screen argument strings for prohibited payment/PII patterns
        arg_hit = self._screen_arguments(arguments)
        if arg_hit:
            ms = round((time.monotonic() - t0) * 1000)
            self._record_audit(
                verdict="deny", control_ids=[arg_hit], method="tools/call", tool=tool_name,
                summary="Blocked prohibited value or oversized parameter in MCP arguments.", duration_ms=ms,
            )
            return _rpc_error(req_id, -32002, f"{arg_hit} refusal: prohibited or oversized MCP argument.",
                              {"control_ids": [arg_hit]})

        # Evaluate TL-GOV-006 pre-MCP policy gate (including sensitivity-tier routing & prohibited actions)
        contains_client_data = tool_name != "list_capabilities"
        gate = policies.evaluate_policy_gate({
            "lifecycle_stage": "4. Verification, MCP Packaging & Governed AI Synthesis",
            "actor_type": "agent",
            "agent_id": self.session.agent_id,
            "organization": self.session.organization,
            "mcp_verified": True,
            "action": tool_name,
            "destination": self.session.destination,
            "sensitivity_tier": self.session.sensitivity_tier,
            "cloud_ai_opt_in_confirmed": self.session.cloud_ai_opt_in_confirmed,
            "contains_client_data": contains_client_data,
        })
        if gate["verdict"] != "allow":
            ms = round((time.monotonic() - t0) * 1000)
            self._record_audit(
                verdict=gate["verdict"], control_ids=gate["control_ids"], method="tools/call",
                tool=tool_name, summary=f"TL-GOV-006 gate refused call ({', '.join(gate['control_ids'])}).",
                duration_ms=ms,
            )
            return _rpc_error(req_id, -32002, gate["reasons"][0]["message"],
                              {"control_ids": gate["control_ids"], "verdict": gate["verdict"]})

        # Route either to capabilities.Gateway or scoped CalibrationLedger read tools
        if tool_name in capabilities.TOOLS:
            if self.gateway is None:
                return _rpc_error(req_id, -32004, f"Workspace gateway not attached in this sandbox for tool '{tool_name}'.")
            self.call_count += 1
            gw_req = capabilities.request(tool_name, {k: str(v) for k, v in arguments.items()})
            gw_res = self.gateway.call(gw_req)
            if gw_res["status"] != "successful":
                ms = round((time.monotonic() - t0) * 1000)
                self._record_audit(
                    verdict="deny" if gw_res["status"] == "unauthorized" else "hold",
                    control_ids=["CP-MCP-001"], method="tools/call", tool=tool_name,
                    summary=f"Gateway returned {gw_res['status']}.", duration_ms=ms,
                )
                return _rpc_error(req_id, -32004, "; ".join(gw_res["errors"]) or gw_res["status"],
                                  {"gateway_status": gw_res["status"]})
            payload = {
                "tool": tool_name,
                "tier1_verified": True,
                "untrusted_data_only": True,
                "output": gw_res["output"],
            }
            return self._finalize_payload(req_id, tool_name, payload, t0)

        if tool_name in SANDBOX_LEARNING_TOOLS:
            meta = SANDBOX_LEARNING_TOOLS[tool_name]
            if self.ledger is None:
                return _rpc_error(req_id, -32004, "Calibration Ledger not attached in this sandbox.")
            if self.session.role not in meta["allowed_roles"]:
                ms = round((time.monotonic() - t0) * 1000)
                self._record_audit(
                    verdict="deny", control_ids=["CP-MCP-001"], method="tools/call", tool=tool_name,
                    summary=f"Role '{self.session.role}' not authorized for '{tool_name}'.", duration_ms=ms,
                )
                return _rpc_error(req_id, -32001, f"Role '{self.session.role}' is not authorized to call '{tool_name}'.")
            extra_params = set(arguments.keys()) - set(meta["params"])
            if extra_params:
                return _rpc_error(req_id, -32602, f"Unsupported parameters for '{tool_name}': {', '.join(sorted(extra_params))}")
            ok, scope, err = self._check_scope_authorized(arguments.get("scope"))
            if not ok:
                ms = round((time.monotonic() - t0) * 1000)
                self._record_audit(
                    verdict="deny", control_ids=["CP-MCP-001"], method="tools/call", tool=tool_name,
                    summary="Cross-scope or unauthorized scope access refused.", duration_ms=ms,
                )
                return _rpc_error(req_id, -32001, err, {"control_ids": ["CP-MCP-001"]})

            self.call_count += 1
            snap = self.ledger.summary(scope=scope)
            if tool_name == "get_calibration_summary":
                out = {
                    "scope": snap["scope"],
                    "engine_version": snap["engine_version"],
                    "counts": snap["counts"],
                    "calibration_metrics": snap["calibration_metrics"],
                    "state_digest": snap["state_digest"],
                }
            elif tool_name == "list_learning_signals":
                detector_filter = arguments.get("detector")
                sigs = [
                    {
                        **{k: s[k] for k in ("signal_id", "scope", "detector", "metric", "emitted_at_period",
                                             "target_period", "status", "predicted_value", "interval_low",
                                             "interval_high", "provisional", "backtest_mae", "backtest_mape",
                                             "band_status", "config_version")},
                        "summary": (s.get("evidence") or {}).get("summary", ""),
                    }
                    for s in snap["signals"]
                    if not detector_filter or s["detector"] == detector_filter
                ]
                out = {"scope": scope, "signals": sigs}
            else:
                props = [
                    {k: p[k] for k in ("proposal_id", "scope", "proposal_kind", "detector", "title",
                                       "status", "data_free_verified")}
                    for p in snap["proposals"]
                ]
                out = {"scope": scope, "proposals": props, "note": "Read-only via MCP; human approval occurs in the workspace."}
            payload = {
                "tool": tool_name,
                "tier1_verified": True,
                "untrusted_data_only": True,
                "output": out,
            }
            return self._finalize_payload(req_id, tool_name, payload, t0)

        # Unregistered tool -> fail closed
        ms = round((time.monotonic() - t0) * 1000)
        self._record_audit(
            verdict="deny", control_ids=["CP-MCP-001"], method="tools/call", tool=tool_name,
            summary="Unregistered or prohibited MCP tool refused.", duration_ms=ms,
        )
        return _rpc_error(req_id, -32601, f"CP-MCP-001 refusal: tool '{tool_name}' is not registered on the allowlist.",
                          {"control_ids": ["CP-MCP-001"]})

    def _finalize_payload(
        self,
        req_id: object,
        tool_name: str,
        payload: dict[str, object],
        t0: float,
    ) -> dict[str, object]:
        encoded = json.dumps(payload, default=str).encode("utf-8")
        if len(encoded) > MAX_RESPONSE_BYTES:
            ms = round((time.monotonic() - t0) * 1000)
            self._record_audit(
                verdict="hold", control_ids=["CP-MCP-001"], method="tools/call", tool=tool_name,
                summary=f"Response exceeded {MAX_RESPONSE_BYTES}-byte payload cap.", duration_ms=ms,
            )
            return _rpc_error(req_id, -32005, f"Response exceeded {MAX_RESPONSE_BYTES}-byte MCP payload cap.")
        ms = round((time.monotonic() - t0) * 1000)
        self._record_audit(
            verdict="allow", control_ids=[], method="tools/call", tool=tool_name,
            summary="Served verified read-only MCP payload.", duration_ms=ms,
        )
        return _rpc_ok(req_id, payload)


def run_sandbox_demo(folder: Path | str) -> dict[str, object]:
    """Run an end-to-end offline fictional MCP sandbox drill covering allows, isolation, sensitivity tiers, and refusals."""
    folder_path = Path(folder)
    learning_engine.run_fictional_demo(folder_path)
    ledger_path = folder_path / learning_engine.DB
    audit_path = folder_path / "mcp_sandbox_audit.sqlite"

    # 1. Authorized analyst reading ENG-101 locally
    analyst = SandboxMCPAdapter(
        SandboxSession(
            session_id=f"s-{uuid.uuid4().hex[:8]}",
            agent_id="TL-CON-014",
            organization="ADVISORY",
            role="org_analyst",
            allowed_scopes=("ENG-101", "ENG-201"),
            sensitivity_tier="high_sensitivity",
            destination="local_ai",
        ),
        ledger_path=ledger_path,
        audit_log_path=audit_path,
    )
    init_res = analyst.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    list_res = analyst.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    cal_res = analyst.handle({
        "jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
    })
    sig_res = analyst.handle({
        "jsonrpc": "2.0", "id": 4, "method": "tools/call",
        "params": {"name": "list_learning_signals", "arguments": {"scope": "ENG-101"}},
    })

    # 2. Cross-scope refusal (consultant assigned ENG-201 only requesting ENG-101)
    consultant = SandboxMCPAdapter(
        SandboxSession(
            session_id=f"s-{uuid.uuid4().hex[:8]}",
            agent_id="TL-CON-014",
            organization="ADVISORY",
            role="org_consultant",
            allowed_scopes=("ENG-201",),
            sensitivity_tier="high_sensitivity",
            destination="local_ai",
        ),
        ledger_path=ledger_path,
        audit_log_path=audit_path,
    )
    cross_scope_denied = consultant.handle({
        "jsonrpc": "2.0", "id": 5, "method": "tools/call",
        "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
    })

    # 3. Sensitivity-tier cloud refusal on high_sensitivity vs opt-in allow on standard_business
    high_to_cloud_denied = SandboxMCPAdapter(
        SandboxSession(
            session_id=f"s-{uuid.uuid4().hex[:8]}",
            agent_id="TL-CON-014",
            organization="ADVISORY",
            role="org_analyst",
            allowed_scopes=("ENG-101",),
            sensitivity_tier="high_sensitivity",
            destination="enterprise_zero_training_cloud",
            cloud_ai_opt_in_confirmed=True,
        ),
        ledger_path=ledger_path,
        audit_log_path=audit_path,
    ).handle({
        "jsonrpc": "2.0", "id": 6, "method": "tools/call",
        "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
    })

    standard_opt_in_allowed = SandboxMCPAdapter(
        SandboxSession(
            session_id=f"s-{uuid.uuid4().hex[:8]}",
            agent_id="TL-CON-014",
            organization="ADVISORY",
            role="org_analyst",
            allowed_scopes=("ENG-101",),
            sensitivity_tier="standard_business",
            destination="enterprise_zero_training_cloud",
            cloud_ai_opt_in_confirmed=True,
        ),
        ledger_path=ledger_path,
        audit_log_path=audit_path,
    ).handle({
        "jsonrpc": "2.0", "id": 7, "method": "tools/call",
        "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101"}},
    })

    # 4. Prohibited employee ranking & forged identity refusals
    ranking_denied = analyst.handle({
        "jsonrpc": "2.0", "id": 8, "method": "tools/call",
        "params": {"name": "rank_employees", "arguments": {}},
    })
    forged_denied = analyst.handle({
        "jsonrpc": "2.0", "id": 9, "method": "tools/call",
        "params": {"name": "get_calibration_summary", "arguments": {"scope": "ENG-101", "role": "org_admin"}},
    })

    return {
        "mode": "offline_fictional_sandbox",
        "initialize": init_res,
        "tools_listed": len(list_res["result"]["tools"]),
        "eng_101_calibration": cal_res["result"]["output"],
        "eng_101_signals_count": len(sig_res["result"]["output"]["signals"]),
        "checks": {
            "cross_scope_refused": "error" in cross_scope_denied,
            "high_sensitivity_cloud_refused": "error" in high_to_cloud_denied,
            "standard_opt_in_enterprise_cloud_allowed": "result" in standard_opt_in_allowed,
            "prohibited_ranking_refused": "error" in ranking_denied,
            "forged_identity_refused": "error" in forged_denied,
        },
        "audit_entries": len(policies.PolicyAuditLog(audit_path).list_entries(limit=100)),
    }
