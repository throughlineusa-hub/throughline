# Recommendation records

## Identity

- Agent ID: TL-CON-010
- Capability ID: TL-CON-010
- Version: 1.1.0 · interface 1
- Operational stage: Stage 5 — Briefing Assembly, Human Review & Controlled Release (versioned recommendation records)
- Originating build phase: 4.5
- Responsible role: Engineer on duty for recommendations
- Status: Operational
- Implementation reference: [`throughline/recommendations.py`](../../throughline/recommendations.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis), [what-clients-receive](../../business/product-overview.md#what-clients-receive)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Advice that is not written down cannot be checked later. A record keeps what was recommended, who decides, what was expected and what the client answered.

## Responsibilities

- Give each recommendation a permanent ID and keep every version.
- Name a decision owner at the client.
- Label the expected benefit a hypothesis and record how it will be checked.
- Require a review by someone other than the author.
- Allow an information request when evidence is insufficient.

## Out-of-Scope Responsibilities

- Deciding for the client.
- Promising a result.
- Tracking implementation after the decision (`TL-CON-003`, operational on fictional local data).

## Activation Conditions

Written inside a report by a person with that role.

## Inputs

- one report version and finding

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- REC records in reports.sqlite

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-CON-001 Management reporting](management-report-agent.md), [TL-CON-006 Report review and approval](report-review-agent.md)
- **Downstream (used by):** [TL-CON-008 Decision briefing](briefing-agent.md), [TL-CON-012 Outcome check demonstration](outcome-check-agent.md)

## Authorized Tools

- `create_recommendation` · state changing · `POST /api/recommendations` · roles: org_admin, org_analyst, org_consultant
- `revise_recommendation` · state changing · `POST /api/recommendations/revise` · roles: org_admin, org_analyst, org_consultant
- `review_recommendation` · human approval · `POST /api/recommendations/review` · roles: org_admin, org_analyst
- `record_client_response` · human approval · `POST /api/recommendations/decision` · roles: org_admin, org_consultant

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

1. Write it against a finding.
2. Have it reviewed.
3. Show it in the briefing.
4. After the report is approved, record the client's response.

## Validation Requirements

Author and reviewer must differ. A new version needs a new review. An outdated report cannot be the basis of a response.

## Backtest Requirements

Not an automation: runs only when a person asks and writes no analysis. The reports it reads passed three backtests. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A missing owner, limit or future check month is refused with the reason.

## Recovery Procedure

Revise; the earlier version stays.

## Evidence and Audit Trail

`rec_records`, `rec_versions`, `rec_reviews` and `rec_decisions`, append-only.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

An independent reviewer releases it to the briefing; the client decides.

## Security and Privacy

Same access as the report. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Immediate. Local computing only; no paid services.

## Testing

- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

Every accepted recommendation names how and when it will be checked.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.1.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Compare expectations with outcomes to improve future estimates.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Records the client's response only; full decision tracking stays in Phase 5 (TL-CON-003).
- Free text is not checked for causal wording in the record itself.
