# ThroughLine | MCP readiness

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Interface readiness for a fictional prototype, not certified MCP interoperability · **Authority:** [Phase 3.5 decision](../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture)

The Model Context Protocol (MCP) is a standard way for an AI application to discover and call tools. This document describes how a future, separately approved adapter could reach ThroughLine. **Nothing here is active:** no MCP server is installed, configured or started, no tool is exposed, and no AI executes.

## Proposed architecture

```
future MCP client (approved local AI coordinator)
        │  MCP tool call
future MCP adapter  ── signed in as a person, like the browser
        │  request envelope (agent-communication.md)
capabilities.Gateway  ── validates, refuses identity fields, dedupes, bounds depth, audits
        │  GET on an existing route, with that person's session
workspace server  ── checks session, role and scopes on every request
        │
business logic (deterministic Python and reviewed SQL)
```

The adapter would hold a session for one person, exactly as the browser does. It never receives database files, source credentials or the accounts file.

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

## Before anything is exposed

1. A founder decision naming the tools, the client and the machine.
2. An MCP adapter built on `capabilities.Gateway`, with its own three backtests, a broken case and a live check.
3. Local AI only, offline, with the [AI rules](../AGENTS.md#5-give-ai-a-specific-job).
4. A security review.
