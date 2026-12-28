# Alert management

## Identity

- Agent ID: TL-ANL-003
- Capability ID: TL-ANL-003
- Version: 1.0.0 · interface 1
- Operational stage: Stage 3 — Signal Detection, Risk Scoring & Predictive Discovery (alert lifecycle & evidence feeding Stage 6 learning)
- Originating build phase: 2
- Responsible role: Engineer on duty for alert quality
- Status: Operational
- Implementation reference: [`throughline/alerts.py`](../../throughline/alerts.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management](../../business/decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

An alert is only useful if it is not duplicated, keeps its evidence and its history can be trusted. Alert management owns that lifecycle.

## Responsibilities

- Create one alert per finding key; reopen on a later detection.
- Keep evidence and the audit trail append-only.
- Let organization admins set status, priority and notes; employees read assigned properties.

## Out-of-Scope Responsibilities

- Deciding that an outcome improved because an alert was resolved.
- Deleting evidence.

## Activation Conditions

After TL-ANL-002 records findings; through the Alerts tab.

## Inputs

- monitoring findings

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- alerts.sqlite

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-ANL-002 KPI monitoring](monitoring-agent.md)
- **Downstream (used by):** [TL-ANL-004 Finding verification](verification-agent.md), [TL-OPS-001 Backup and restore](../operations/backup-agent.md), [TL-CON-001 Management reporting](../consulting/management-report-agent.md)

## Authorized Tools

- `list_alerts` · read only · `GET /api/alerts` · roles: org_admin, employee
- `alert_detail` · read only · `GET /api/alerts/detail` · roles: org_admin, employee
- `set_status` · state changing · `POST /api/alerts/status` · roles: org_admin
- `set_priority` · state changing · `POST /api/alerts/priority` · roles: org_admin
- `add_note` · state changing · `POST /api/alerts/note` · roles: org_admin

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management](../../business/decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management)

## Execution Procedure

1. Match findings to existing alerts by key.
2. Insert new or reopen; never duplicate.
3. Record every change in the audit trail.

## Validation Requirements

Repeat runs add no duplicates; database triggers refuse edits to evidence and audit rows.

## Backtest Requirements

Inside TL-ANL-002's three backtests. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A rejected change leaves the alert as it was.

## Recovery Procedure

Restore from backup; history is append-only.

## Evidence and Audit Trail

alerts.sqlite: alerts, evidence, audit.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Org admin owns triage; analyst reviews before a client sees anything.

## Security and Privacy

Resolution notes are admin-only. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Milliseconds per change. Local computing only; no paid services.

## Testing

- [`tests/test_monitoring.py`](../../tests/test_monitoring.py)

## Evaluation Criteria

No duplicates; evidence unchanged across releases; permissions enforced.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 2 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Resolving an alert does not show an outcome improved.
