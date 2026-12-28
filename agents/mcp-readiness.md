# ThroughLine | MCP readiness

**Version:** 1.1 · **Revision date:** December 26, 2026 · **Status:** Interface readiness for a fictional prototype, not certified MCP interoperability · **Authority:** [Phase 3.5 decision](../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture) and [AI-native governance foundation](../business/decision-log.md#2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance)

The Model Context Protocol (MCP) is a standard way for an AI application to discover and call tools. This document describes how a future, separately approved adapter could reach ThroughLine. **Nothing here is active:** no MCP server is installed, configured or started, no tool is exposed, and no runtime AI executes.

## Proposed architecture

```
future MCP client (approved local Tier 2 runtime agent with registered agent_id)
        │  MCP tool call (verified scoped summaries only — never raw files)
future MCP adapter  ── signed in as a person + agent_id, like the browser
        │  request envelope (agent-communication.md)
TL-GOV-006 policy gate (governance/policies-agent.md)  ── enforces CP-* refusals & scope
        │  policy-cleared request
capabilities.Gateway  ── validates, refuses identity fields, dedupes, bounds depth, audits
        │  GET on an existing route, with that person's session
workspace server  ── checks session, role and engagement scopes on every request
        │
Tier 1 deterministic core (locked Python and reviewed SQL — never overturned by AI)
```

The adapter would hold a session for one signed-in person paired with a registered `agent_id`, exactly as the browser authenticates a user. It never receives database files, source credentials, prohibited PII/payment/PHI fields, or the accounts file. Approved public regulatory fetches (such as `https://www.sec.gov/`) run on a completely separate outbound public-only adapter with zero access to client MCP payloads.

## Discovery and naming

- **Tools:** `snake_case` verbs (`list_alerts`, `verify_finding`), one per registered read operation. The list is `capabilities.TOOLS` and the [registry](agent-registry.md#gateway-tools-documented-not-exposed).
- **Resources (proposed):** `throughline://capabilities/<Agent ID>` for a specification, `throughline://registry` for the registry. Read-only.
- `list_capabilities` returns the registry's tools and capabilities, never data.

## Schemas

Input: the [request envelope](agent-communication.md#request-envelope); each tool's `params` are named text values listed in the registry. Output: the [result envelope](agent-communication.md#result-envelope); `output` is the JSON the workspace already returns for that route, or a named subset of it. No new calculation happens in the gateway.

## Classification of operations

| Class | Operations | Future exposure |
|---|---|---|
| Read-only | The eight gateway tools below | First candidates, after a founder decision |
| Controlled state-changing | Run monitoring, start a run, alert status or notes | Only with human approval per call |
| Human approval required | Anything that changes a rule setting or a client-visible result | Person approves in the workspace |
| Administrative | Members, organizations, backups, releases, auto-tests | Never through MCP |
| Prohibited | Raw SQL, file or shell access, credentials, passwords, importer access, publishing | Never |

| Proposed tool | Purpose | Capability | Route |
|---|---|---|---|
| `list_capabilities` | Discover permitted functionality | TL-GOV-002 | registry |
| `get_run_status` | Authorized run status | TL-ORC-001 | `GET /api/runs` (runs only) |
| `get_verified_kpi` | A verified monthly measure | TL-ANL-006 | `GET /api/monthly` |
| `get_reporting_history` | Accepted cutoffs | TL-DATA-005 | `GET /api/cutoffs` |
| `list_alerts` | Permitted alerts | TL-ANL-003 | `GET /api/alerts` |
| `verify_finding` | Rebuild a finding from evidence | TL-ANL-004 | `GET /api/verify` |
| `get_data_quality_summary` | Delivery acceptance and holds | TL-ORC-001 | `GET /api/runs` (deliveries only) |
| `get_processing_metrics` | Processing and review time by step | TL-ORC-001 | `GET /api/runs` (time only) |

## Authentication, authorization and isolation

Authentication is the workspace's own sign-in. Authorization and organization isolation are the server's existing checks, repeated on every call. The gateway refuses any identity field in a request and cannot widen access. Employees reach only assigned properties; operators reach run health, not client rows.

## Errors, versions, limits and audit

Errors use the shared statuses (unauthorized, unsupported, held, failed). Interface version `1` is the only supported version; others are refused. Limits: chain depth 2, parameter length 200, the server's 30-second timeout and 4 KB request body. The gateway's audit records request id, correlation id, tool and status only.

## Never exposed

Source credentials, passwords, raw database access, arbitrary SQL, filesystem or shell access, another organization's information, individual source records, interview material, unreviewed client information, publishing and importer access. No AI coordinator may bypass backtests, release checks, authorization, evidence verification or human review. The hosted coding assistant is never connected to client-analysis capabilities; the [hybrid model](../business/decision-log.md#2026-12-20--hybrid-model) applies.

## Tests (local, fictional)

[`tests/test_capabilities.py`](../tests/test_capabilities.py) (a fake transport) and the gateway tests in [`tests/test_cross_phase.py`](../tests/test_cross_phase.py) (a private fictional workspace) show: discovery, a valid request, invalid and unknown requests, permission enforcement, missing information, unknown capability and unsupported version refused, another organization refused, failure propagation, duplicate handling and unchanged evidence.

## Before anything is exposed (ThroughLine & Client readiness)

Activating a live MCP server or Tier 2 runtime AI agent on real client work requires readiness on **both** sides ([December 28 decision](../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy)):

### Required from ThroughLine
1. **Founder decision** naming the exposed read-only tools, model tier (local server vs. any future approved single-tenant zero-training enterprise tier), target client, and approved host environment.
2. **Policy-gated MCP adapter** built on `capabilities.Gateway` behind `TL-GOV-006`, with per-agent `agent_id`, delegated human session, step/cost/timeout limits, append-only sanitized audit logging, three disposable backtests, deliberately broken refusal tests, and a live check.
3. **AI safety & isolation verification:** offline/local isolation tested (or verified zero-retention/no-training enterprise controls if separately approved), zero shared-weight training (`CP-AI-002`), and verified manual fallback when AI is off.
4. **Independent security review** and measured delivery economics confirming net analyst effort after verification fits the 50% recurring margin floor.

### Required from the client
1. **Separate written AI permission & authority:** explicit consent for AI assistance (distinct from data-export permission) plus written end-client NDA/subprocessor flow-down confirmation (`CP-AUTH-001`) where a consulting firm serves an end client.
2. **Signed Threshold & Control-Point Charter:** agreed fields, `"We will not engage"` exclusions, small-cell suppression floor, risk bands (or `Not established`), configurable statistical window preferences, and written agreement on which low-risk workflow tasks may run automatically vs. which require explicit human approval.
3. **Named accountability & governance:** decision owner, authorized reviewers/recipients, approved delivery channel, and books-and-records closeout archive terms (`CP-RET-001`).
4. **Reconciled source access & acceptance check:** clean authorized exports (or separately approved read-only source connection) and a client acceptance review on sample/fictional outputs before live use.
