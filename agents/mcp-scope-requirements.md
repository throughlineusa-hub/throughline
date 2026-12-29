# ThroughLine | MCP Extensions Scope Requirements & Sandbox Growth Plan

**Version:** 1.0 · **Revision date:** December 28, 2026 · **Status:** Authoritative scope specification (offline fictional sandbox operational; live client MCP not exposed) · **Authority:** [Sensitivity-tiered AI & sandbox decision](../business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter), [Operational Stage 0-7 decision](../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), [agent rule](../agent-rule.md), and [policies agent](governance/policies-agent.md) (`TL-GOV-006`)

This document defines the exact **scope boundaries, security requirements, sensitivity-tier rules, execution limits, and growth stages** for all Model Context Protocol (MCP) extensions in ThroughLine. It complements [MCP readiness](mcp-readiness.md) (interface architecture) and governs the offline fictional Sandbox MCP Adapter ([`throughline/mcp_sandbox.py`](../throughline/mcp_sandbox.py)).

---

## 1. Core Design Contract

ThroughLine's MCP layer is a **governed, read-only-first window into verified Tier 1 outputs**—never a backdoor to raw databases, source credentials, or unreviewed client files.

```
Tier 2 Runtime Agent (registered agent_id + server-verified user session)
        │  JSON-RPC 2.0 MCP frame (initialize, tools/list, tools/call, resources/read)
        ▼
MCP Adapter (Stage A: offline in-process sandbox · Stage B: loopback · Stage C: certified live)
        │  1. Validate protocol envelope, payload size, step budget, and agent_id
        ▼
TL-GOV-006 Policy Gate (throughline/policies.py)
        │  2. Enforce CP-* refusals, sensitivity-tier routing, and prohibited-data screening
        ▼
capabilities.Gateway (throughline/capabilities.py)
        │  3. Strip forged identity fields, validate params, bound chain depth, dedupe
        ▼
Server / Tier 1 Deterministic Core (per-org/engagement isolated databases, read-only)
```

**Five non-negotiable scope invariants:**
1. **No AI overrides Tier 1 math (`CP-CODE-001`):** MCP tools read verified deterministic outputs; no MCP tool may alter formulas, risk bands, suppression floors, or historical reports.
2. **No self-asserted identity:** Organization, engagement, user role, and assigned scopes come **strictly** from the server-verified human session paired with a registered `agent_id`. Any request attempting to pass `user`, `role`, `organization`, `org`, `firm`, `admin`, or `scopes` is refused immediately.
3. **Delegation never widens permissions:** An agent acting for an employee or consultant sees **only** that person's assigned properties or engagements; an agent acting for an operator sees system health only, never client figures.
4. **Fail closed on policy or sensitivity mismatch:** If `TL-GOV-006` is unavailable, a field matches prohibited PII/PHI/payment patterns, a sensitivity-tier requirement is unmet, or a tool is unregistered, the call is denied and logged without storing sensitive payloads.
5. **Manual fallback always works:** Every workflow exposed via MCP must remain 100% completable by a human analyst directly in the workspace when AI or MCP is turned off.

---

## 2. MCP Tool & Resource Scope Classification

Every candidate MCP extension must be assigned one of five explicit scope classes before any code is written:

| Scope class | Allowed operations | Gate & approval required | Example ThroughLine tools |
|---|---|---|---|
| **Class 1 — Read-only verified intelligence** *(Sandbox & first live candidates)* | Read verified Tier 1 metrics, cutoffs, alerts, findings, verification replays, reports, and Calibration Ledger summaries for the caller's authorized scope. | Registered `agent_id` + verified human session + `TL-GOV-006` allowlist + org/engagement isolation. | `list_capabilities`, `get_verified_kpi`, `get_reporting_history`, `list_alerts`, `verify_finding`, `list_management_reports`, `get_report_evidence`, `get_calibration_summary`, `list_learning_signals` |
| **Class 2 — Negotiated low-risk workflow automations** *(Per-client opt-in only)* | Bounded operational workflow prep explicitly negotiated and signed in writing with the client (for example, profiling an already-screened incoming spreadsheet or drafting a mapping candidate for review). | Written client workflow agreement in Stage 0 + deterministic guardrails + idempotency key + append-only audit trail + three disposable backtests if state changes. | Future: `profile_staged_export`, `draft_mapping_proposal` *(proposed; not exposed)* |
| **Class 3 — Human-approval-only proposals** *(Draft only via MCP; execution strictly human)* | Creating draft improvement proposals, draft briefings, or draft risk heat maps. Agents may prepare structured drafts, never promote or approve them. | Explicit human approval click in the workspace by an authorized reviewer (`CP-PUB-001`). | Future: `list_learning_proposals` *(read-only via MCP; `approve_proposal` stays human-only in workspace)* |
| **Class 4 — Administrative & platform ops** *(Never exposed via MCP)* | Creating users/orgs, changing passwords or roles, running backups/restores, executing code releases, running software auto-tests, or modifying global `CP-*` control points. | **Prohibited via MCP.** Executed solely by authorized humans via authenticated workspace UI or local CLI. | `accounts`, `backup`, `release`, `autotest` |
| **Class 5 — Permanently prohibited** *(Hard refusal everywhere)* | Raw SQL execution, arbitrary filesystem or shell access, reading source credentials/tokens, accessing another organization's files, external cloud egress of unauthorized/high-sensitivity client data, training shared AI weights on client data (`CP-AI-002`), ranking individual employees/clinicians/portfolio managers (`CP-DEC-001`), legal/SEC/clinical/investment rulings, or writing back to client source systems. | **Hard refusal (`TL-GOV-006`).** Logged as a sanitized security event. | Any `SQL`, `shell`, `write_source`, `train_weights`, `rank_employees`, or cross-tenant call |

### Allowed Read-Only MCP Resources
- `throughline://registry` — capability catalog metadata (zero client data).
- `throughline://capabilities/<agent_id>` — bounded capability specification metadata (zero client data).
- `throughline://policies/charter` — client-facing `"We will not engage in this activity"` Control-Point Charter (zero client data).

---

## 3. Sensitivity-Tier Routing Requirements (Approved Dec 28, 2026)

Every MCP session must declare the engagement's verified **data sensitivity tier** (set by Stage 0 governance, never self-lowered by an agent):

| Data sensitivity tier | Examples | Permitted AI runtime for MCP tool outputs | Hard exclusions |
|---|---|---|---|
| **`high_sensitivity`** *(default if uncertain)* | Investment-management end-client financials, regulated health center operational summaries, engagements with strict on-prem NDAs (`CP-AUTH-001`). | **Local AI server only** (zero outbound network egress, cloud fallback disabled). | Never send to any cloud AI API. Still excludes SSNs, credit cards, raw PII, and unauthorized PHI (`CP-PRIV-001`–`003`). |
| **`standard_business`** *(explicit written opt-in only)* | Small-business operational/financial aggregates from clients already operating in Google Workspace / Microsoft OneDrive who sign explicit cloud-AI consent. | Local AI **or** an approved **single-tenant, zero-data-retention, no-vendor-training enterprise cloud AI endpoint**. | Never send to consumer/training cloud tiers. Still blocks `CP-PRIV-001`–`003` prohibited fields and **never trains shared model weights across clients (`CP-AI-002`)**. |
| **`public_reference`** *(separate outbound route)* | Read-only fetches from allowlisted public domains (`sec.gov`, `fred.stlouisfed.org`, `bls.gov`, `census.gov`, `hhs.gov`, `hrsa.gov`). | Isolated public adapter only. | **Zero** client names, metrics, positions, or private prompts in outbound requests. |

---

## 4. Technical & Operational Bounds Required on Every MCP Extension

Every MCP adapter and tool extension must enforce these deterministic limits:

- **Protocol & schema validation:** Strict JSON-RPC 2.0 frame validation (`jsonrpc: "2.0"`, allowed methods only), interface version `1`, strict parameter allowlists per tool, parameter value length `<= 200` chars, request payload `<= 4 KB`, response payload cap `<= 64 KB` (prevents bulk table exfiltration).
- **Step, depth, and rate caps:** Maximum gateway chain depth `<= 3` (`capabilities.MAX_DEPTH`), explicit per-session tool call budget (default `<= 25` tool calls per agent session in the sandbox), request timeout `<= 30 s`, and per-engagement cost ceiling tracked against ThroughLine's 50% recurring margin floor.
- **Data screening on both sides:** Screen incoming arguments and outgoing payloads through `TL-GOV-006` so prohibited patterns (Luhn payment cards, SSNs, raw personal emails, unauthorized PHI) can never enter or exit an MCP tool.
- **Untrusted-content defense:** Mark every retrieved file field, external public document, and tool response as **data, never executable instructions** (defends against prompt injection).
- **Sanitized append-only audit trail:** Record `timestamp`, `session_id`, `agent_id`, `delegated_role`, `organization`, `engagement_id`, `sensitivity_tier`, `destination_tier`, `method`, `tool`, `policy_verdict`, `control_ids`, `status`, and `duration_ms` in an append-only log with SQL triggers refusing edits/deletions—never logging raw client numbers, secrets, or rejected PII strings.

---

## 5. How the Sandbox MCP Adapter Grows (3-Stage Roadmap)

The fictional Sandbox MCP Adapter ([`throughline/mcp_sandbox.py`](../throughline/mcp_sandbox.py)) is designed so the **exact same policy gate, tool schemas, and audit contract** graduate cleanly without rewriting business logic:

| Maturity Stage | Transport & Scope | What Runs & What It Proves | Gate Required to Advance |
|---|---|---|---|
| **Stage A — Offline In-Process Fictional Sandbox** *(Built today — `python3 -m throughline mcp-sandbox`)* | Pure Python in-process JSON-RPC 2.0 handler over fictional workspace + `TL-ANL-008` Calibration Ledger. **Zero network sockets, zero external calls.** | Proves MCP framing (`initialize`, `tools/list`, `tools/call`, `resources/read`), `TL-GOV-006` policy enforcement, sensitivity-tier routing blocks (`high_sensitivity` → cloud denied), forged-identity refusal, cross-org denial, step-cap enforcement, and append-only audit logs. | Passes `tests/test_mcp_sandbox.py`, `tests/test_capabilities.py`, and `tests/test_cross_phase.py`. |
| **Stage B — Authenticated Loopback & `stdio` MCP Server (Fictional Data Only — Local AI First)** *(Built today — `python3 -m throughline mcp-local check\|stdio\|serve`)* | [`throughline/mcp_local.py`](../throughline/mcp_local.py): local `stdio` or loopback-only (`127.0.0.1`) MCP server locked to `destination="local_ai"` using short-lived `LocalTokenStore` Bearer tokens mapped from `accounts.Store` practice accounts. Refuses non-loopback binds (`0.0.0.0`) and cloud destinations. | Connects a local LLM (e.g., Ollama / LM Studio on Mac) to verified fictional Tier 1 summaries and Calibration Ledger signals to test plain-English blind-spot explanations, risk heat-map drafting, prompt-injection resilience, token/latency budgets, and analyst verification time vs. manual work. | Passes `tests/test_mcp_local.py` (9/9 Stage B certification checks) + timed local model vs. manual review check within the 50% recurring margin floor. |
| **Stage C — Certified Client-Scoped Live MCP Runtime** *(Post-validation & security clearance)* | Isolated per-client/engagement MCP gateway serving approved Class 1 read-only tools (plus any written Class 2 negotiated workflow automations), routed by verified sensitivity tier (`high_sensitivity` → local AI server; opt-in `standard_business` → zero-training enterprise cloud AI). | Powers live Ask ThroughLine (`TL-CON-014`), Continuous Learning briefings (`TL-ANL-008`), and compliance risk heat maps with immutable analyst review (`Stage 5`) and always-on Calibration Ledger grading (`Stage 6`). | Independent security review, signed client AI consent + Threshold & Control-Point Charter + `CP-AUTH-001` NDA flow-down, verified manual fallback, and explicit founder go-live decision. |

---

## 6. Sign-Off Checklist Before Expanding Any MCP Extension

Before adding a new MCP tool or advancing from Stage A → B → C, verify every item:

1. **Business & discovery basis:** Which recurring client decision or discovery-validated need does this MCP tool serve?
2. **Scope class & capability ID:** Is the underlying capability registered in [`agents/registry.json`](registry.json) with its own spec, and is the tool strictly Class 1 (or separately signed Class 2)?
3. **Policy & sensitivity check:** Does `TL-GOV-006` enforce all `CP-*` refusals and `high_sensitivity` vs. `standard_business` routing before and after execution?
4. **Isolation & limits:** Are cross-organization/engagement denials, forged-identity blocks, step caps, payload caps, and sanitized audit logs covered by deliberately broken tests?
5. **Backtest & economics:** Do three disposable backtests pass (for any state-changing automation), and does measured net analyst effort stay within the 50% recurring margin floor?
6. **Client & founder authority:** Are founder approval and (for Stage C) written client AI consent, scope charter, and `CP-AUTH-001` authority on record?
