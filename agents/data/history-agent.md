# Reporting history

## Identity

- Agent ID: TL-DATA-005
- Capability ID: TL-DATA-005
- Version: 1.0.0 · interface 1
- Operational stage: Stage 2 — Verified Modeling & Immutable History (immutable cutoff ground truth feeding Stage 3 & Stage 6 Calibration Ledger)
- Originating build phase: 1
- Responsible role: Engineer on duty for reporting history
- Status: Operational
- Implementation reference: [`throughline/history.py`](../../throughline/history.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-20--fictional-ingestion-and-reporting-history](../../business/decision-log.md#2026-12-20--fictional-ingestion-and-reporting-history)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

A client must be able to see what a report said on the day it was issued, even after later data arrives. History keeps every accepted cutoff reproducible.

## Responsibilities

- Append each accepted cumulative delivery in date order.
- Rebuild any dated report as of its cutoff.
- Audit history against incoming files and saved reports.

## Out-of-Scope Responsibilities

- Rewriting or deleting an accepted delivery.
- Claiming tamper-proof archiving.

## Activation Conditions

`ingest`, `history`, `check-history`; inside TL-ORC-002 and TL-ORC-001.

## Inputs

- a reconciled delivery

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- history.sqlite
- dated reports

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-DATA-004 Delivery loading](ingestion-agent.md)
- **Downstream (used by):** [TL-ANL-001 Reporting](../analytics/reporting-agent.md), [TL-ANL-002 KPI monitoring](../analytics/monitoring-agent.md), [TL-ANL-004 Finding verification](../analytics/verification-agent.md), [TL-ANL-006 Property dashboard](../analytics/dashboard-agent.md), [TL-ORC-002 Reporting automation](../orchestration/reporting-automation-agent.md), [TL-OPS-001 Backup and restore](../operations/backup-agent.md), [TL-CON-004 Outcome measurement](../consulting/outcome-agent.md)

## Authorized Tools

- `ingest` · state changing · `CLI ingest` · roles: local_operator
- `list_history` · read only · `CLI history` · roles: local_operator
- `audit_history` · read only · `CLI check-history` · roles: local_operator
- `list_cutoffs` · read only · `GET /api/cutoffs` · roles: org_admin, employee

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-20--fictional-ingestion-and-reporting-history](../../business/decision-log.md#2026-12-20--fictional-ingestion-and-reporting-history)

## Execution Procedure

1. Check the delivery's cutoff follows the last accepted one.
2. Append in one transaction.
3. Rebuild and verify the dated report.
4. Leave earlier reports untouched.

## Validation Requirements

Earlier reports must match byte-for-byte after a later load (tested).

## Backtest Requirements

Exercised by the three Phase 1 automation backtests. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

An out-of-order or conflicting delivery is refused; history is unchanged.

## Recovery Procedure

Restore from a verified backup (TL-OPS-001) if the file is damaged.

## Evidence and Audit Trail

Accepted deliveries with fingerprints and cutoffs in `history.sqlite`.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Analyst reviews refused deliveries.

## Security and Privacy

Per-organization file, opened read-only for dashboards. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Under 2 s for three cutoffs. Local computing only; no paid services.

## Testing

- [`tests/test_history.py`](../../tests/test_history.py)
- [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py)

## Evaluation Criteria

`check-history` OK; earlier reports survive later loads.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 1 backlog: retention and archive integrity before real data.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Not a tamper-proof archive.
