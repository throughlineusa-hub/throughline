# Corrections and disclosure incidents

## Identity

- Agent ID: TL-GOV-005
- Capability ID: TL-GOV-005
- Version: 1.1.0 · interface 1
- Operational stage: Stage 5 — Briefing Assembly, Human Review & Controlled Release (immutable corrections & same-day disclosure incidents)
- Originating build phase: 4.5
- Responsible role: Engineer on duty for corrections
- Status: Operational
- Implementation reference: [`throughline/corrections.py`](../../throughline/corrections.py), [`throughline/accounts.py`](../../throughline/accounts.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis), [acceptance-and-review](../../business/mvp-skeleton.md#acceptance-and-review)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

A client who acted on a wrong number needs to know it changed. Corrections never alter an approved report: they create a new version, say why, and record that a person told the client.

## Responsibilities

- Require a category, whether it is material and a reason.
- Keep the old version readable and mark it outdated once the new one is approved.
- Show that the client has not been informed until a person records it.
- Open a disclosure incident for an access error, listing who opened the report.

## Out-of-Scope Responsibilities

- Sending any message.
- Deciding on its own that a correction is minor.
- Deleting a view or a version.

## Activation Conditions

A partner, or a consultant on the engagement, opens a correction on an approved report. An Access correction opens an incident.

## Inputs

- approved report versions
- the audit log of report views

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- correction records
- disclosure incidents

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-CON-001 Management reporting](../consulting/management-report-agent.md), [TL-CON-006 Report review and approval](../consulting/report-review-agent.md), [TL-GOV-001 Accounts and access control](access-control-agent.md)
- **Downstream (used by):** None registered; results go to people through the workspace.

## Authorized Tools

- `open_correction` · state changing · `POST /api/corrections` · roles: org_admin, org_consultant
- `record_correction_event` · state changing · `POST /api/corrections/event` · roles: org_admin, org_consultant
- `list_incidents` · read only · `GET /api/incidents` · roles: org_admin, org_analyst
- `record_incident_event` · state changing · `POST /api/incidents/event` · roles: org_admin

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis)
- [acceptance-and-review](../../business/mvp-skeleton.md#acceptance-and-review)

## Execution Procedure

1. Open the correction.
2. Generate the corrected version against it.
3. Review and approve the new version.
4. Record who at the client was informed, how and when.
5. For an incident: contain, inform, then close, in that order.

## Validation Requirements

Calculation, source, scope and access corrections are always material. A second correction waits for the first.

## Backtest Requirements

The corrected version passes the same three backtests as any report. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Generating over an approved version without a correction is refused.

## Recovery Procedure

Withdraw a correction that is not needed; the withdrawal stays on record.

## Evidence and Audit Trail

`corrections`, `correction_events`, `incidents` and `incident_events`, all append-only.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

A person informs the client. After an access error the client is told the same day (founder decision, December 21, 2026); a late notice is marked.

## Security and Privacy

An incident names people who opened a report, so only the firm's partner and reviewer see it. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Immediate. Local computing only; no paid services.

## Testing

- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

No approved report changes without a record; no incident closes before the client is informed.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.1.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Review correction categories each quarter for a repeated cause in the process, never a person.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Nothing is sent: a person informs the client and records it.
- The same day is this computer's date when the incident is opened; an error noticed but not recorded is not counted.
