# Change direction and target status

## Identity

- Agent ID: TL-CON-009
- Capability ID: TL-CON-009
- Version: 1.1.0 · interface 1
- Operational stage: Stage 3 — Signal Detection, Risk Scoring & Predictive Discovery (change direction & target status assessment)
- Originating build phase: 4.5
- Responsible role: Engineer on duty for change and target checks
- Status: Operational
- Implementation reference: [`throughline/assessments.py`](../../throughline/assessments.py), [`synthetic/favorable-margins.json`](../../synthetic/favorable-margins.json)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis), [which-records-qualify](../../business/kpi-register.md#which-records-qualify)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

A measure can improve and still miss the client's goal. Keeping direction and target apart stops one good month from sounding like success.

## Responsibilities

- Compare the latest month with the month directly before it, using approved margins only.
- Compare the latest value with a target the client stated.
- Say Unknown, Not assessed or Not established when the evidence or the setting is missing.

## Out-of-Scope Responsibilities

- Setting a margin or a target.
- Reaching past a held month.
- Explaining a movement.

## Activation Conditions

Shown with every management report and briefing.

## Inputs

- verified monthly values
- client-stated targets

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- targets.sqlite
- direction and target status in reports

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-ANL-001 Reporting](../analytics/reporting-agent.md)
- **Downstream (used by):** [TL-CON-008 Decision briefing](briefing-agent.md), [TL-CON-011 Engagement reporting](engagement-report-agent.md), [TL-CON-012 Outcome check demonstration](outcome-check-agent.md), [TL-CON-013 Engagement scope](engagement-scope-agent.md)

## Authorized Tools

- `record_target` · state changing · `POST /api/targets` · roles: org_admin, org_consultant

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis)
- [which-records-qualify](../../business/kpi-register.md#which-records-qualify)

## Execution Procedure

1. Find the approved margin.
2. Check that the previous month is consecutive and known.
3. State the direction.
4. Find the client's stated target.
5. State the target status separately.

## Validation Requirements

Tests cover just below, at and above each margin, a missing month, a year change and an unapproved measure.

## Backtest Requirements

Inside a services report, covered by that report's three backtests. For property reports it is a read-only view. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Missing values give Unknown with the reason.

## Recovery Procedure

Record the target or approve the margin; the next report uses it.

## Evidence and Audit Trail

`targets.sqlite`, append-only, with who stated each target.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

The founder approves margins; the client states targets.

## Security and Privacy

Targets stay in the organization's or engagement's own folder. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Immediate. Local computing only; no paid services.

## Testing

- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

No direction is shown for an unapproved measure.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.1.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Propose a margin with history that supports it.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Approved margins exist only for occupancy and rent collection.
- Compares with the previous month only.
