# Engagement reporting

## Identity

- Agent ID: TL-CON-011
- Capability ID: TL-CON-011
- Version: 1.0.0 · interface 1
- Operational stage: Stage 5 — Briefing Assembly, Human Review & Controlled Release (engagement report assembly)
- Originating build phase: 4.5
- Responsible role: Engineer on duty for engagement reports
- Status: Operational
- Implementation reference: [`throughline/engagement_report.py`](../../throughline/engagement_report.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis), [what-clients-receive](../../business/product-overview.md#what-clients-receive)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

A consulting client should get the same defensible report as a property firm: the same versions, review and evidence, with measures that fit its business.

## Responsibilities

- Arrange verified months, checks, charts and definitions through the engagement's method.
- Show the client's own definition when it differs.
- Reuse report storage, review and approval (TL-CON-001, TL-CON-006).

## Out-of-Scope Responsibilities

- Calculating a new KPI.
- Titling a chart as a fall when the check found none.

## Activation Conditions

**Generate draft** on an engagement.

## Inputs

- ledger.sqlite figures and checks (TL-DATA-006)
- a methodology template (TL-CON-007)

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- report versions in the engagement's own reports.sqlite

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-DATA-006 Services engagement records](../data/services-ledger-agent.md), [TL-CON-001 Management reporting](management-report-agent.md), [TL-CON-007 Methodology templates](method-agent.md), [TL-CON-009 Change direction and target status](assessment-agent.md)
- **Downstream (used by):** None registered; results go to people through the workspace.

## Authorized Tools

- `engagement_report` · read only · `inside each engagement report (TL-CON-001)` · roles: org_admin, org_analyst, org_consultant

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis)
- [what-clients-receive](../../business/product-overview.md#what-clients-receive)

## Execution Procedure

1. Load figures and checks for the cutoff.
2. Load and check the method.
3. Build the body.
4. Run three backtests.
5. Save a draft version.

## Validation Requirements

The saved body must equal a rebuild from the ledger.

## Backtest Requirements

Three backtests in disposable copies before any live write; the live report must equal them. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Any difference holds the report.

## Recovery Procedure

Fix the evidence and generate again.

## Evidence and Audit Trail

Method, mapping, ledger and check versions are in every report.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

A consultant or partner prepares; the reviewer approves.

## Security and Privacy

Fictional exports only. The folder comes from the accounts registry, never from a request. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Seconds, including three backtests. Local computing only; no paid services.

## Testing

- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

Two clients with different layouts get correct reports from one method.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Add a method for the next repeated question.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Fictional services clients only.
- One method for services so far.
