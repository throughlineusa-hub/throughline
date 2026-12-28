# Investigation questions

## Identity

- Agent ID: TL-CON-002
- Capability ID: TL-CON-002
- Version: 1.0.0 · interface 1
- Operational stage: Stage 5 — Briefing Assembly, Human Review & Controlled Release (investigation guidance hypotheses)
- Originating build phase: 4
- Responsible role: Engineer on duty for investigation guidance
- Status: Operational
- Implementation reference: [`throughline/reports.py`](../../throughline/reports.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-4-management-reporting-and-analyst-review](../../business/decision-log.md#2026-12-21--phase-4-management-reporting-and-analyst-review)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Findings raise questions, not answers. Investigation guidance attaches to each finding that needs attention the questions a manager would ask, with possible explanations clearly labeled unverified.

## Responsibilities

- For each Attention required finding: what happened, when, where, how large, the evidence, what is unknown, possible explanations, what to investigate next, information for a decision and what would contradict an explanation.
- Reuse the hypotheses and review steps already recorded with the monitoring rule.
- State that management decides and the outcome is unknown.

## Out-of-Scope Responsibilities

- Choosing a cause.
- Writing new hypotheses with AI.
- Recommending a decision about an individual tenant, owner or employee.

## Activation Conditions

Runs inside each report generation (TL-CON-001).

## Inputs

- recorded hypotheses and rule review steps

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- investigation section of a report finding

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-CON-001 Management reporting](management-report-agent.md)
- **Downstream (used by):** None registered; results go to people through the workspace.

## Authorized Tools

- `investigation_guidance` · read only · `inside each report (TL-CON-001)` · roles: org_admin, org_analyst

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-4-management-reporting-and-analyst-review](../../business/decision-log.md#2026-12-21--phase-4-management-reporting-and-analyst-review)

## Execution Procedure

1. Read the finding's recorded evidence.
2. Copy recorded hypotheses and rule steps into the ten guidance fields.
3. Label the section as possible explanations, not verified causes.

## Validation Requirements

Report quality checks refuse causal wording in the summary and considerations.

## Backtest Requirements

Inside TL-CON-001's three backtests. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Missing evidence holds the whole report.

## Recovery Procedure

As TL-CON-001.

## Evidence and Audit Trail

Stored inside each report version.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Analyst reviews the wording before approval.

## Security and Privacy

Same as TL-CON-001. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Included in generation time. Local computing only; no paid services.

## Testing

- [`tests/test_reports.py`](../../tests/test_reports.py)

## Evaluation Criteria

Every Attention required finding carries all ten fields.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 4 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Reuses the hypotheses and steps already recorded with monitoring rules; writes none of its own.
