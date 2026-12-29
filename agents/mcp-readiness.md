# ThroughLine | MCP readiness

**Version:** 1.3 · **Revision date:** December 29, 2026 · **Status:** Stage A offline fictional sandbox (`throughline/mcp_sandbox.py`) and Stage B authenticated loopback/stdio local MCP (`throughline/mcp_local.py`) operational for local fictional exercises, governed by [`config/mcp-and-models.json`](../config/mcp-and-models.json) (`live_mcp_enabled: false`, `live_ai_enabled: false`, `manual_fallback_required: true`) · **Authority:** [Phase 3.5 decision](../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture), [AI-native governance foundation](../business/decision-log.md#2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance), [Sensitivity-tiered AI & Sandbox MCP decision](../business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter), and [MVP stabilization decision](../business/decision-log.md#2026-12-29--mvp-completion-integration-and-stabilization)

The Model Context Protocol (MCP) is a standard way for an AI application to discover and call tools. For the full five-class scope boundaries, sensitivity-tiered AI routing rules, technical limits, and three-stage growth roadmap (Stage A → Stage B → Stage C), see [MCP extensions scope requirements](mcp-scope-requirements.md). **Today, both Stage A offline sandbox (`python3 -m throughline mcp-sandbox`) and Stage B local-AI loopback/stdio (`python3 -m throughline mcp-local check|eval-ollama`) run strictly on fictional data with zero cloud egress, while live MCP and live AI remain disabled by default in [`config/mcp-and-models.json`](../config/mcp-and-models.json).** The complete platform operates 100% manually when AI and MCP are unavailable.

## Proposed architecture

```
future MCP client (approved Tier 2 runtime agent with registered agent_id)
        │  MCP tool call (verified scoped summaries only — never raw files)
MCP adapter (Stage A offline sandbox: throughline/mcp_sandbox.py)  ── signed in as a person + agent_id
        │  request envelope (agent-communication.md)
TL-GOV-006 policy gate (governance/policies-agent.md)  ── enforces CP-* refusals, scope & sensitivity-tier AI routing
        │  policy-cleared request
capabilities.Gateway & scoped read-only CalibrationLedger  ── validates, refuses identity fields, dedupes, bounds depth, audits
        │  GET on an existing route or read-only ledger view, with that person's session
workspace server  ── checks session, role and engagement scopes on every request
        │
Tier 1 deterministic core (locked Python and reviewed SQL — never overturned by AI)
```

The adapter holds a server-verified session for one signed-in person paired with a registered `agent_id`, exactly as the browser authenticates a user. It never receives database files, source credentials, prohibited PII/payment/PHI fields, or the accounts file. Approved public regulatory fetches (such as `https://www.sec.gov/`) run on a completely separate outbound public-only adapter with zero access to client MCP payloads.

## Discovery and naming

- **Tools:** `snake_case` verbs (`list_alerts`, `verify_finding`, `get_calibration_summary`), one per registered read operation. The core workspace list is `capabilities.TOOLS` and the [registry](agent-registry.md#gateway-tools-documented-not-exposed); the Stage A offline sandbox additionally exposes three scoped read-only `CalibrationLedger` tools (`get_calibration_summary`, `list_learning_signals`, `list_learning_proposals`).
- **Resources:** `throughline://capabilities/<Agent ID>` for a specification, `throughline://registry` for the registry. Read-only.
- `list_capabilities` returns the registry's tools and capabilities, never data.

## Schemas

Input: the [request envelope](agent-communication.md#request-envelope) wrapped in JSON-RPC 2.0 MCP frames (`initialize`, `tools/list`, `resources/list`, `resources/read`, `tools/call`); each tool's `params` are named text values listed in the registry. Output: the [result envelope](agent-communication.md#result-envelope) marked `untrusted_data_only: true`; `output` is the JSON the workspace or ledger already returns for that route, or a named subset of it. No new calculation happens in the gateway or sandbox adapter.

## Classification of operations

See [MCP extensions scope requirements](mcp-scope-requirements.md#2-mcp-tool--resource-scope-classification) for the full contract across all five classes:

| Class | Operations | Exposure status |
|---|---|---|
| Read-only (Class 1) | The eight gateway tools below + three scoped Calibration Ledger read tools | Exercised offline in Stage A fictional sandbox (`throughline/mcp_sandbox.py`); live activation requires separate founder decision |
| Controlled state-changing (Class 2) | Run monitoring, start a run, alert status or notes, or written client-negotiated low-risk workflow tasks | Never in Stage A; future activation requires written client scope and per-call/policy authorization |
| Human approval required (Class 3) | Anything that changes a rule setting, promotes a learning proposal, or releases a client-visible result | Person approves directly in the workspace (`CP-PUB-001`) |
| Administrative (Class 4) | Members, organizations, backups, releases, auto-tests | Never through MCP |
| Prohibited (Class 5) | Raw SQL, file or shell access, credentials, passwords, importer access, publishing, model training | Never |

| Tool | Purpose | Capability | Route / Source |
|---|---|---|---|
| `list_capabilities` | Discover permitted functionality | TL-GOV-002 | registry |
| `get_run_status` | Authorized run status | TL-ORC-001 | `GET /api/runs` (runs only) |
| `get_verified_kpi` | A verified monthly measure | TL-ANL-006 | `GET /api/monthly` |
| `get_reporting_history` | Accepted cutoffs | TL-DATA-005 | `GET /api/cutoffs` |
| `list_alerts` | Permitted alerts | TL-ANL-003 | `GET /api/alerts` |
| `verify_finding` | Rebuild a finding from evidence | TL-ANL-004 | `GET /api/verify` |
| `get_data_quality_summary` | Delivery acceptance and holds | TL-ORC-001 | `GET /api/runs` (deliveries only) |
| `get_processing_metrics` | Processing and review time by step | TL-ORC-001 | `GET /api/runs` (time only) |
| `get_calibration_summary` *(Stage A sandbox)* | Read-only Calibration Ledger summary for one authorized client | TL-ANL-008 | `CalibrationLedger.summary()` (scoped) |
| `list_learning_signals` *(Stage A sandbox)* | Read-only early-warning signals for one authorized client | TL-ANL-008 | `CalibrationLedger.list_signals()` (scoped) |
| `list_learning_proposals` *(Stage A sandbox)* | Read-only pending/decided rule upgrade proposals for one authorized client | TL-ANL-008 | `CalibrationLedger.list_proposals()` (scoped) |

## Authentication, authorization and isolation

Authentication is the workspace's own sign-in. Authorization and organization isolation are the server's existing checks, repeated on every call. Both `capabilities.Gateway` and `SandboxMCPAdapter` refuse any identity field in a request (`user`, `role`, `organization`, `org_id`, `session`, `token`, `password`, `client_override`) and cannot widen access. Employees reach only assigned properties; operators reach run health, not client rows.

## Errors, versions, limits and audit

Errors use the shared statuses (unauthorized, unsupported, held, failed). Interface version `1` is the only supported version; others are refused. Limits: chain depth 2 (`capabilities.MAX_DEPTH = 3`), parameter length 200, step budget (`max_calls`, default 25 per session), the server's 30-second timeout, 4 KB request frame, and 64 KB response cap. Both `capabilities.Gateway` and `SandboxMCPAdapter` write sanitized audit entries (request id, correlation id, `agent_id`, tool, verdict/status, control IDs—never secrets or row payloads).

## Never exposed

Source credentials, passwords, raw database access, arbitrary SQL, filesystem or shell access, another organization's information, individual source records, interview material, unreviewed client information, publishing and importer access. No AI coordinator may bypass backtests, release checks, authorization, evidence verification or human review. The hosted coding assistant is never connected to client-analysis capabilities; the [hybrid model](../business/decision-log.md#2026-12-20--hybrid-model) and [sensitivity-tiered AI routing decision](../business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter) apply.

## Tests (local, fictional)

[`tests/test_capabilities.py`](../tests/test_capabilities.py) (a fake transport), [`tests/test_mcp_sandbox.py`](../tests/test_mcp_sandbox.py) (in-process JSON-RPC 2.0 sandbox checks covering all four sensitivity-tier routing cases, cross-tenant/operator/forged-identity/PII refusals, step caps, and payload limits), and the gateway tests in [`tests/test_cross_phase.py`](../tests/test_cross_phase.py) (a private fictional workspace) verify discovery, valid requests, invalid and unknown requests, permission enforcement, missing information, unknown capability and unsupported version refused, another organization refused, failure propagation, duplicate handling, sanitized auditing, and unchanged evidence.

## Before anything is exposed (ThroughLine & Client readiness)

Moving beyond the Stage A offline fictional sandbox to a live MCP server or Tier 2 runtime AI agent on real client work requires readiness on **both** sides ([Operational Stage 0-7 decision](../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy) and [MCP scope requirements](mcp-scope-requirements.md#6-sign-off-checklist-before-expanding-any-mcp-extension)):

### Required from ThroughLine
1. **Founder decision** naming the exposed read-only tools, model tier (**local AI server** for High-Sensitivity/Regulated data or approved **opt-in single-tenant zero-data-retention / no-vendor-training enterprise cloud AI** for Standard-Sensitivity small-business data with written client consent), target client, and approved host environment.
2. **Policy-gated MCP adapter** hardened from the Stage A sandbox on `capabilities.Gateway` behind `TL-GOV-006`, with per-agent `agent_id`, delegated human session, step/cost/timeout limits, append-only sanitized audit logging, three disposable backtests, deliberately broken refusal tests, and a live check.
3. **AI safety & isolation verification:** offline/local isolation tested for High-Sensitivity clients, verified zero-retention/no-training contractual and technical controls for any opt-in Standard-Sensitivity enterprise cloud tier, zero shared-weight training (`CP-AI-002`), and verified manual fallback when AI is off.
4. **Independent security review** and measured delivery economics confirming net analyst effort after verification fits the 50% recurring margin floor.

### Required from the client
1. **Separate written AI permission & authority:** explicit consent for AI assistance and model tier (distinct from data-export permission) plus written end-client NDA/subprocessor flow-down confirmation (`CP-AUTH-001`) where a consulting firm serves an end client.
2. **Signed Threshold & Control-Point Charter:** agreed fields, `"We will not engage"` exclusions, small-cell suppression floor, risk bands (or `Not established`), configurable statistical window preferences, and written agreement on which low-risk workflow tasks may run automatically vs. which require explicit human approval.
3. **Named accountability & governance:** decision owner, authorized reviewers/recipients, approved delivery channel, and books-and-records closeout archive terms (`CP-RET-001`).
4. **Reconciled source access & acceptance check:** clean authorized exports (or separately approved read-only source connection) and a client acceptance review on sample/fictional outputs before live use.
