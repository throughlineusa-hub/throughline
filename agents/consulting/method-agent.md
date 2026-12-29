# Methodology templates

## Identity

- Agent ID: TL-CON-007
- Capability ID: TL-CON-007
- Version: 1.0.0 · interface 1
- Operational stage: Stage 0 — Governance, Policy & Scope (reusable data-free methods upgraded from Stage 6 learning)
- Originating build phase: 4.5
- Responsible role: Engineer on duty for methods
- Status: Operational
- Implementation reference: [`throughline/methods.py`](../../throughline/methods.py), [`methods/services-margin-diagnostic.json`](../../methods/services-margin-diagnostic.json), [`methods/property-operations-review.json`](../../methods/property-operations-review.json)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis), [your-analyst-or-an-extension-of-your-analytical-team](../../business/product-overview.md#your-analyst-or-an-extension-of-your-analytical-team)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Without a written framework, each engagement starts from a blank page. A method keeps the question, the definitions and the steps so the next engagement starts from tested work.

## Responsibilities

- Store the question, the decision it informs, KPI definitions, steps, possible explanations and charts.
- Refuse client names, amounts, dates, email addresses and record codes.
- Name only checks and charts that exist.

## Out-of-Scope Responsibilities

- Holding client results.
- Setting a threshold.
- Writing a conclusion.

## Activation Conditions

Read whenever a report is built, and on the Methods tab.

## Inputs

- methods/*.json

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- checked templates

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** None; this is an entry point.
- **Downstream (used by):** [TL-DATA-006 Services engagement records](../data/services-ledger-agent.md), [TL-CON-008 Decision briefing](briefing-agent.md), [TL-CON-011 Engagement reporting](engagement-report-agent.md)

## Authorized Tools

- `read_methods` · read only · `GET /api/methods` · roles: org_admin, org_analyst, org_consultant

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis)
- [your-analyst-or-an-extension-of-your-analytical-team](../../business/product-overview.md#your-analyst-or-an-extension-of-your-analytical-team)

## Execution Procedure

1. Load the template named by the engagement.
2. Check it.
3. Use its definitions, steps and charts in the report.

## Validation Requirements

Broken templates with a name, an amount, a date, an email, a fourth chart or an invented rule are refused.

## Backtest Requirements

Not an automation: runs only when a person asks and writes no analysis. The reports it reads passed three backtests. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A template that fails its check cannot be used, and the reasons are shown.

## Recovery Procedure

Fix the file in Git and rerun.

## Evidence and Audit Trail

Every report records the method ID and version it used.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

A changed definition is reviewed like code and raises the version.

## Security and Privacy

Templates contain no client data by rule and by check. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Immediate. Local computing only; no paid services.

## Testing

- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

One method serves two different fictional clients unchanged.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Save a new method after an engagement shows a repeatable question.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Templates are edited as files and reviewed in Git; there is no editor in the workspace.
- The name check covers known fictional clients, not every possible name.
