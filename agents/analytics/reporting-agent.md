# Reporting

## Identity

- Agent ID: TL-ANL-001
- Capability ID: TL-ANL-001
- Version: 1.0.0 · interface 1
- Operational stage: Stage 2 — Verified Modeling & Immutable History (deterministic metric calculation)
- Originating build phase: 1
- Responsible role: Engineer on duty for reporting accuracy
- Status: Operational
- Implementation reference: [`throughline/results.py`](../../throughline/results.py), [`throughline/report.py`](../../throughline/report.py), [`throughline/sql/metrics.sql`](../../throughline/sql/metrics.sql), [`throughline/sql/review.sql`](../../throughline/sql/review.sql)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-20--fictional-property-reporting-backend](../../business/decision-log.md#2026-12-20--fictional-property-reporting-backend), [kpi-register.md](../../business/kpi-register.md)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Clients act on numbers. Reporting computes every metric with reviewed SQL from verified batches, so one definition is used everywhere.

## Responsibilities

- Run `sql/metrics.sql` and `sql/review.sql`.
- Suppress small groups and revealing comparisons.
- Render the offline HTML report and the JSON and spreadsheet extracts from one boundary (`results.py`).

## Out-of-Scope Responsibilities

- Inventing a target or benchmark.
- Explaining causes.
- Showing source records.

## Activation Conditions

After a verified load (TL-DATA-005), and on request by dashboards and verification.

## Inputs

- a dated reporting batch

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- snapshot JSON
- offline HTML report
- extracts

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-DATA-005 Reporting history](../data/history-agent.md)
- **Downstream (used by):** [TL-ANL-002 KPI monitoring](monitoring-agent.md), [TL-ANL-004 Finding verification](verification-agent.md), [TL-ANL-006 Property dashboard](dashboard-agent.md), [TL-ORC-002 Reporting automation](../orchestration/reporting-automation-agent.md), [TL-CON-001 Management reporting](../consulting/management-report-agent.md), [TL-CON-009 Change direction and target status](../consulting/assessment-agent.md)

## Authorized Tools

- `review_weeks` · read only · `CLI review` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-20--fictional-property-reporting-backend](../../business/decision-log.md#2026-12-20--fictional-property-reporting-backend)
- [kpi-register.md](../../business/kpi-register.md)

## Execution Procedure

1. Open the dated batch read-only.
2. Run the reviewed queries.
3. Apply suppression.
4. Return the snapshot; render the report if asked.

## Validation Requirements

Independent hand answers (`python3 -m throughline.validation`, 40 matched) and SQL-to-snapshot equality for every cutoff.

## Backtest Requirements

Exercised by the three Phase 1 automation backtests. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A query error or mismatch stops publication of that cutoff.

## Recovery Procedure

Fix the definition through review and release; earlier reports keep their version.

## Evidence and Audit Trail

Report version and batch fingerprint in each snapshot.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

An analyst checks every finding before release to a client.

## Security and Privacy

Suppressed values are withheld, not zero. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

About 1.6 s for reporting in a full run. Local computing only; no paid services.

## Testing

- [`tests/test_backend.py`](../../tests/test_backend.py)
- [`tests/test_trust.py`](../../tests/test_trust.py)

## Evaluation Criteria

40 independent calculations match; review rows equal the reviewed SQL for every cutoff.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 1 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Small groups are suppressed, so some values are withheld by design.
