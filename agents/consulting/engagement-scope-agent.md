# Engagement scope

## Identity

- Agent ID: TL-CON-013
- Capability ID: TL-CON-013
- Version: 1.0.0 · interface 1
- Originating phase: 4.5
- Responsible role: Engineer on duty for engagement scope
- Status: Operational
- Implementation reference: [`throughline/scope.py`](../../throughline/scope.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--engagement-scope-kickoff-page-tracker-and-goal-view](../../business/decision-log.md#2026-12-21--engagement-scope-kickoff-page-tracker-and-goal-view), [engagement-kit.md](../../business/engagement-kit.md)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Clients sometimes buy a small package and expect a large one. One signed page and a plain list of what is delivered, left and extra keep both sides looking at the same agreement.

## Responsibilities

- Keep every version of the kickoff page with its two sign-offs.
- Track deliverables against the last page both sides signed.
- Keep each request, how a person sorted it and the recorded answer.
- Show the client's words beside verified figures, the stated target and the gap.

## Out-of-Scope Responsibilities

- Sorting a request or judging whether the client is right.
- Prices, invoices, contracts and messages.
- Workload or time per person (on hold).
- Reading Word or PDF files (planned only).

## Activation Conditions

**Engagements**, then **Scope and goals**, by a person with access to that engagement.

## Inputs

- kickoff page fields, sign-offs, deliveries, requests and answers entered by a person
- verified figures (TL-DATA-006)
- client-stated targets (TL-CON-009)

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- scope.sqlite: append-only scope records
- the Scope and goals screen

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-DATA-006 Services engagement records](../data/services-ledger-agent.md), [TL-CON-009 Change direction and target status](assessment-agent.md), [TL-GOV-004 Engagement access](../governance/engagement-access-agent.md)
- **Downstream (used by):** None registered; results go to people through the workspace.

## Authorized Tools

- `read_scope` · read only · `GET /api/engagements/scope` · roles: org_admin, org_analyst, org_consultant
- `save_kickoff_page` · state changing · `POST /api/engagements/scope/page` · roles: org_admin, org_consultant
- `sign_kickoff_page` · state changing · `POST /api/engagements/scope/sign` · roles: org_admin, org_consultant
- `record_delivery` · state changing · `POST /api/engagements/scope/deliver` · roles: org_admin, org_consultant
- `record_request` · state changing · `POST /api/engagements/scope/request` · roles: org_admin, org_consultant
- `sort_request` · state changing · `POST /api/engagements/scope/sort` · roles: org_admin, org_consultant
- `record_answer` · state changing · `POST /api/engagements/scope/answer` · roles: org_admin, org_consultant

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--engagement-scope-kickoff-page-tracker-and-goal-view](../../business/decision-log.md#2026-12-21--engagement-scope-kickoff-page-tracker-and-goal-view)
- [engagement-kit.md](../../business/engagement-kit.md)

## Execution Procedure

1. Write the kickoff page.
2. Record both sign-offs.
3. Record deliveries and the client's answers.
4. Record each request; a person sorts it and gives the reason.
5. Record the written answer to an extra request.
6. Add a new page version when the agreement changed.

## Validation Requirements

Only the latest version can be signed, once per side. Only a delivered item can be accepted or returned. Only an extra can be answered. A swap names an undelivered deliverable.

## Backtest Requirements

Not an automation: every record is made by a person, and the goal view only reads verified figures. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A refused step says what is missing and changes nothing. Without a target or a verified month, the gap is not established.

## Recovery Procedure

Add a correcting record or a new page version. Earlier records stay.

## Evidence and Audit Trail

`scope.sqlite` in the engagement's own folder, append-only, with who recorded what and when. Views and writes are in the audit log.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

The partner signs for the firm. A person sorts every request and records every answer.

## Security and Privacy

Same access as the engagement; the reviewer reads only; a finished engagement is read-only. A person without access gets the same refusal as for a missing engagement. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Immediate. Local computing only; no paid services.

## Testing

- [`tests/test_scope.py`](../../tests/test_scope.py)

## Evaluation Criteria

A partner can say in one minute what is left and which requests still need an answer.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Show it to the COO and a second firm before adding anything.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Fictional demonstration based on one interview.
- Holds no price, invoice or hours by person, and sends nothing.
- A recorded sign-off is a person's note; the client does not sign in.
