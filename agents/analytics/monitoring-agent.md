# KPI monitoring

## Identity

- Agent ID: TL-ANL-002
- Capability ID: TL-ANL-002
- Version: 1.0.0 · interface 1
- Operational stage: Stage 3 — Signal Detection, Risk Scoring & Predictive Discovery (deterministic KPI monitoring)
- Originating build phase: 2
- Responsible role: Engineer on duty for monitoring accuracy
- Status: Operational
- Implementation reference: [`throughline/monitoring.py`](../../throughline/monitoring.py), [`synthetic/monitoring-rules.json`](../../synthetic/monitoring-rules.json)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management](../../business/decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management), [2026-12-21--four-fictional-monitoring-rule-changes](../../business/decision-log.md#2026-12-21--four-fictional-monitoring-rule-changes), [2026-12-21--one-better-month-in-a-slow-slide](../../business/decision-log.md#2026-12-21--one-better-month-in-a-slow-slide)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Problems that build slowly are easy to miss. Monitoring applies written, deterministic rules to every verified cutoff so the same data always gives the same findings.

## Responsibilities

- Evaluate the 10 fictional rules (36 checks per cutoff).
- Hold a comparison when data is missing or withheld; never treat unknown as zero.
- Record evidence under the engine and rules version that produced it.
- Let an organization admin adjust settings only inside the rule file's limits.

## Out-of-Scope Responsibilities

- Inventing targets.
- Changing thresholds from observed performance.
- Presenting a hypothesis as a finding.
- Ranking staff.

## Activation Conditions

On demand: Alerts → Run monitoring, `python3 -m throughline monitor`, or inside TL-ORC-001 once the worked cutoff is verified.

## Inputs

- verified dated reports
- effective rules

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- checks and findings with evidence

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-ANL-001 Reporting](reporting-agent.md), [TL-DATA-005 Reporting history](../data/history-agent.md)
- **Downstream (used by):** [TL-ANL-003 Alert management](alert-agent.md), [TL-ANL-005 Independent validation](validation-scenarios-agent.md), [TL-ORC-001 Run orchestration](../orchestration/workflow-orchestrator.md), [TL-DATA-006 Services engagement records](../data/services-ledger-agent.md)

## Authorized Tools

- `run_monitoring` · state changing · `POST /api/alerts/runs` · roles: org_admin
- `monitoring_runs` · read only · `GET /api/alerts/runs` · roles: org_admin
- `rule_settings` · read only · `GET /api/alerts/rules` · roles: org_admin, employee
- `save_rule_settings` · administrative · `PUT /api/alerts/rules` · roles: org_admin
- `monitoring_health` · read only · `GET /api/admin/monitoring` · roles: operator_admin
- `monitor` · state changing · `CLI monitor` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management](../../business/decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management)
- [2026-12-21--four-fictional-monitoring-rule-changes](../../business/decision-log.md#2026-12-21--four-fictional-monitoring-rule-changes)
- [2026-12-21--one-better-month-in-a-slow-slide](../../business/decision-log.md#2026-12-21--one-better-month-in-a-slow-slide)

## Execution Procedure

1. Read verified dated reports only.
2. Run three backtests on disposable copies.
3. Check the worked answers (`known_answers`).
4. Evaluate and record in one transaction.
5. Hand findings to TL-ANL-003.

## Validation Requirements

Six known alerts at 2026-10-05; 31 named scenarios agree with hand answers.

## Backtest Requirements

Three backtests before every live monitoring run; backtest 2 stops a run that would change recorded evidence. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A failed backtest or unexpected alert stops the run with history untouched.

## Recovery Procedure

Fix the cause, release, rerun. Earlier evidence stays under its version.

## Evidence and Audit Trail

Checks, findings, rule settings, engine and rules versions, run records.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Rule changes go to the founder with evidence. Organization admins choose settings within limits.

## Security and Privacy

Employees see assigned properties only; operators see run health only. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

About 2 s for three cutoffs. Local computing only; no paid services.

## Testing

- [`tests/test_monitoring.py`](../../tests/test_monitoring.py)
- [`tests/test_trust.py`](../../tests/test_trust.py)

## Evaluation Criteria

0 false alarms, 0 misses on named scenarios; repeat runs add nothing.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 2 backlog; new limitations go to the founder, never silent rule changes.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Seasonal check needs 16 months of history.
- Rules are fictional teaching settings, not targets.
