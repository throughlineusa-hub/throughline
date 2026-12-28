# Decision briefing

## Identity

- Agent ID: TL-CON-008
- Capability ID: TL-CON-008
- Version: 1.1.0 · interface 1
- Operational stage: Stage 5 — Briefing Assembly, Human Review & Controlled Release (one-page decision briefing)
- Originating build phase: 4.5
- Responsible role: Engineer on duty for briefings
- Status: Operational
- Implementation reference: [`throughline/briefing.py`](../../throughline/briefing.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis), [what-clients-receive](../../business/product-overview.md#what-clients-receive)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Clients decide faster from one page than from a full report. The briefing puts the decision first and leaves the evidence one click away.

## Responsibilities

- Lead with the decision needed.
- Show at most three findings, three charts and 450 words.
- Show only recommendations that passed independent review.
- State what is not known and what the figures cannot show.

## Out-of-Scope Responsibilities

- Calculating or rounding a new number.
- Explaining a cause.
- Replacing the full report.

## Activation Conditions

**One-page briefing** on any report version.

## Inputs

- one saved report version
- reviewed recommendations

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- a one-page view; nothing is stored

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-CON-001 Management reporting](management-report-agent.md), [TL-CON-007 Methodology templates](method-agent.md), [TL-CON-009 Change direction and target status](assessment-agent.md), [TL-CON-010 Recommendation records](recommendation-record-agent.md)
- **Downstream (used by):** None registered; results go to people through the workspace.

## Authorized Tools

- `read_briefing` · read only · `GET /api/reports/briefing` · roles: org_admin, org_analyst, org_consultant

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

1. Read one saved report version.
2. Pick attention findings first, then unknowns.
3. Add reviewed recommendations.
4. Check the page against its limits.
5. Mark it Approved, Draft or Superseded.

## Validation Requirements

Every number on the page must appear in the report. A causal phrase, a fourth chart or a missing decision holds the page.

## Backtest Requirements

Not an automation: runs only when a person asks and writes no analysis. The reports it reads passed three backtests. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

The page is held with the reason instead of being shortened silently.

## Recovery Procedure

Fix the report or the recommendation and open it again.

## Evidence and Audit Trail

The page names its report, version, fingerprint and method.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Only an approved version is marked Approved.

## Security and Privacy

Same access as the report. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Well under a second; no stored copy. Local computing only; no paid services.

## Testing

- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

A manager can say what decision is needed after one page.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.1.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Collect what readers ask after reading and adjust the method, not the numbers.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Printing uses the browser.
- A page that breaks a limit is held, not shortened.
