# Report review and approval

## Identity

- Agent ID: TL-CON-006
- Capability ID: TL-CON-006
- Version: 1.1.0 · interface 1
- Operational stage: Stage 5 — Briefing Assembly, Human Review & Controlled Release (two-person analyst review & approval)
- Originating build phase: 4
- Responsible role: Engineer on duty for report review
- Status: Operational
- Implementation reference: [`throughline/reports.py`](../../throughline/reports.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-4-management-reporting-and-analyst-review](../../business/decision-log.md#2026-12-21--phase-4-management-reporting-and-analyst-review)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

No report reaches a client without a person checking it. Review and approval records each step of that check and refuses approval when the evidence has changed.

## Responsibilities

- Move a version through Draft, Ready for Review, Under Review, Corrections Required, Verified, Approved and Archived.
- Let the admin send for review and archive; let only the analyst review, request corrections, verify and approve.
- Rerun the quality checks before Ready for Review, Verified and Approved.
- Keep the history append-only; never change an approved version.

## Out-of-Scope Responsibilities

- Releasing to a client channel.
- Letting an operator see reports.
- Approving automatically.

## Activation Conditions

A person presses a review button (POST /api/reports/status).

## Inputs

- a saved report version

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- transitions in reports.sqlite

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-CON-001 Management reporting](management-report-agent.md)
- **Downstream (used by):** [TL-GOV-005 Corrections and disclosure incidents](../governance/corrections-agent.md), [TL-CON-010 Recommendation records](recommendation-record-agent.md)

## Authorized Tools

- `change_review_state` · human approval · `POST /api/reports/status` · roles: org_admin, org_analyst, org_consultant
- `add_recommendation` · state changing · `POST /api/reports/recommend` · roles: org_analyst

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-4-management-reporting-and-analyst-review](../../business/decision-log.md#2026-12-21--phase-4-management-reporting-and-analyst-review)

## Execution Procedure

1. Check the organization, scope, current state and the person's role.
2. Require a note for Corrections Required.
3. Rerun quality checks where required.
4. Append the transition.

## Validation Requirements

tests/test_reports.py covers each permitted and refused move, stale evidence and tampering.

## Backtest Requirements

Not an automation: every move is a person's decision. Approval reruns the quality checks. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Refuse with the reason; state is unchanged.

## Recovery Procedure

Generate a new version from current evidence and review it.

## Evidence and Audit Trail

transitions table: from, to, role, account name, time and note.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

This capability is itself the human approval step.

## Security and Privacy

Identity from the session only; roles enforced on the server. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Milliseconds plus one quality rebuild. Local computing only; no paid services.

## Testing

- [`tests/test_reports.py`](../../tests/test_reports.py)
- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

No approval without review; no approval on stale evidence.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.1.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 4 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- An admin prepares and sends for review; only an analyst verifies and approves.
- Approval does not show an outcome improved.
