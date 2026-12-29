# Outcome check demonstration

## Identity

- Agent ID: TL-CON-012
- Capability ID: TL-CON-012
- Version: 1.1.0 · interface 1
- Operational stage: Stage 6 — Decisions, Outcomes & Continuous Learning (fictional outcome check demonstration)
- Originating build phase: 4.5
- Responsible role: Engineer on duty for the outcome demonstration
- Status: Operational
- Implementation reference: [`throughline/outcomes.py`](../../throughline/outcomes.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis), [what-to-measure](../../business/pricing.md#what-to-measure)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

The interviewed firm judges impact by whether clients come back. This view shows, for one finished fictional engagement, what was expected, what happened and whether the client's own target was met.

## Responsibilities

- Keep the baseline from the approved report.
- Read the actual value from later verified records.
- Show the expected result and the client's target as two answers.

## Out-of-Scope Responsibilities

- Claiming the recommendation caused the change.
- Estimating a value that is not yet known.

## Activation Conditions

The **Outcome check** view of an engagement.

## Inputs

- accepted recommendations (TL-CON-010)
- verified figures at a later cutoff

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- a comparison; nothing is stored

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-DATA-006 Services engagement records](../data/services-ledger-agent.md), [TL-CON-009 Change direction and target status](assessment-agent.md), [TL-CON-010 Recommendation records](recommendation-record-agent.md)
- **Downstream (used by):** None registered; results go to people through the workspace.

## Authorized Tools

- `read_outcomes` · read only · `GET /api/engagements/outcomes` · roles: org_admin, org_analyst, org_consultant

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis)
- [what-to-measure](../../business/pricing.md#what-to-measure)

## Execution Procedure

1. Take accepted recommendations with a stated check.
2. Read the baseline.
3. Read the verified value for the month.
4. Compare and add the caution.

## Validation Requirements

Hand-worked example: 33.39% before, at least 38% expected, 39.66% actual, 40% target.

## Backtest Requirements

Not an automation: runs only when a person asks and writes no analysis. The reports it reads passed three backtests. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

No later records gives Unknown.

## Recovery Procedure

Load the next delivery and open it again.

## Evidence and Audit Trail

Names the report version, cutoff and recommendation version.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

An analyst explains the result to the client.

## Security and Privacy

Same access as the engagement. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Immediate. Local computing only; no paid services.

## Testing

- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

A reader cannot mistake a met expectation for proof of cause or a met target.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.1.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 5 would extend this to every decision (TL-CON-004).

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- A before-and-after comparison cannot show cause.
- Demonstration only; outcome measurement stays in Phase 5 (TL-CON-004).
