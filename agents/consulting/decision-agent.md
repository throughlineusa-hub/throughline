# Decision tracking

## Identity

- Agent ID: TL-CON-003
- Capability ID: TL-CON-003
- Version: 1.1.0 · interface 1
- Operational stage: Stage 6 — Decisions, Outcomes & Continuous Learning (decision and implementation tracking feeding the self-learning loop)
- Originating build phase: 5
- Responsible role: Engineer on duty for decision tracking
- Status: Operational (fictional local workspace only)
- Implementation reference: [`throughline/outcomes.py`](../../throughline/outcomes.py), [`throughline/reports.py`](../../throughline/reports.py)
- Last verified: 2026-12-29 by `tests/test_tcle_scenarios.py` and capability registry checks
- Business authority: [2026-12-29--throughline-continuous-learning-engine-tcle-phase-5-local-fictional-activation](../../business/decision-log.md#2026-12-29--throughline-continuous-learning-engine-tcle-phase-5-local-fictional-activation), [what-clients-receive](../../business/product-overview.md#what-clients-receive), [what-to-measure](../../business/pricing.md#what-to-measure)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Decisions are forgotten without a record—and without separating recommendation acceptance from actual implementation, ThroughLine cannot learn whether advice was executed. In **Stage 6 (Decisions, Outcomes & Continuous Learning)**, decision tracking records append-only implementation status (`not_started`, `in_progress`, `implemented`, `deferred`, `abandoned`), owner, review date, and evidence reference for accepted `REC-*` recommendations, feeding both `TL-CON-004` outcome measurement and `TL-ANL-008` continuous learning.

## Responsibilities

- Store append-only implementation tracking records (`rec_implementations`) in the engagement's `reports.sqlite`.
- Refuse recording implementation on unreviewed or declined recommendations.
- Preserve the Stage 2 baseline, Stage 5 approved report fingerprint, and `REC-*` version unchanged while keeping bottom-line decisions strictly human-owned.

## Out-of-Scope Responsibilities

- Publishing to clients.
- Using AI for decisions about individual tenants, owners or employees.
- Calculating numbers itself; it consumes verified records.

## Activation Conditions

Active in the local fictional workspace for accepted, independently reviewed recommendations (`TL-CON-010`).

## Inputs

- Engagement ID, permanent `REC-*` ID and version, implementation status, owner, structured `note_code`, optional `review_date` and `evidence_ref`.

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- Append-only `rec_implementations` history and latest status summary in `reports.sqlite`.

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-CON-001 Management reporting](management-report-agent.md), [TL-CON-010 Recommendation records](recommendation-record-agent.md)
- **Downstream (used by):** [TL-CON-004 Outcome measurement](outcome-agent.md), [TL-GOV-007 Internal Learning Review Center](../governance/learning-review-center-agent.md)

## Authorized Tools

- `read_implementations` · read only · `GET /api/engagements/implementations` · roles: `org_admin`, `org_analyst`, `org_consultant`
- `record_implementation` · state changing · `POST /api/engagements/implementations` · roles: `org_admin`, `org_consultant`

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-29 TCLE Phase 5 decision](../../business/decision-log.md#2026-12-29--throughline-continuous-learning-engine-tcle-phase-5-local-fictional-activation)
- [what-clients-receive](../../business/product-overview.md#what-clients-receive)
- [what-to-measure](../../business/pricing.md#what-to-measure)

## Execution Procedure

1. Verify signed-in engagement authorization (`TL-GOV-004`) and role (`org_admin` or `org_consultant` for writes).
2. Confirm the `REC-*` version exists, passed independent review, and was accepted by the client.
3. Validate structured status and `note_code`, then append to `rec_implementations` without mutating prior rows.

## Validation Requirements

Verified by `tests/test_tcle_scenarios.py` (Scenarios 1, 2, 3, and 12), confirming append-only immutability, separation of acceptance vs. implementation, and cross-engagement isolation.

## Backtest Requirements

Not an automated job: runs only on explicit human update and writes no automated analysis. Consumes verified reports that passed three backtests ([automation backtest rule](../../automation-rule.md)).

## Failure Handling

Refuses invalid status codes, unreviewed/declined recommendations, or unauthorized engagement access without writing partial records.

## Recovery Procedure

Append a new implementation status entry with an updated `note_code`; prior entries remain preserved for audit replay.

## Evidence and Audit Trail

Append-only `rec_implementations` table with SQLite `BEFORE UPDATE` and `BEFORE DELETE` immutability triggers, preserving the original report, recommendation version, and baseline unchanged.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Client owns decisions and execution; authorized partner or consultant records implementation updates.

## Security and Privacy

Engagement's own `reports.sqlite` only. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Local deterministic SQLite operations only; zero external LLM or API cost.

## Testing

- [`tests/test_tcle_scenarios.py`](../../tests/test_tcle_scenarios.py) — Scenarios 1, 2, 3, and 12 (unit, cross-phase HTTP, and deliberately broken cases).

## Evaluation Criteria

- Acceptance and implementation status are never conflated.
- Prior implementation entries cannot be updated or deleted.
- Unauthorized users receive `403`/`404` with zero engagement details leaked.

## MCP Readiness

Not exposed. Requires a separate founder approval before any live MCP tool exposure.

## Versioning and Compatibility

Version 1.1.0, interface 1. Append-only schema keeps earlier evidence intact; dependents are verified before release ([lifecycle](../agent-lifecycle.md)).

## Continuous Improvement

Track workflow feedback in the Phase 5 backlog as customer discovery interviews refine implementation tracking fields.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Local fictional workspace only; no real client data, external notifications, or live project-management integrations.
