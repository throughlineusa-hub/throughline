# Engagement access

## Identity

- Agent ID: TL-GOV-004
- Capability ID: TL-GOV-004
- Version: 1.0.0 · interface 1
- Operational stage: Stage 0 — Governance, Policy & Scope (cross-cutting engagement isolation)
- Originating build phase: 4.5
- Responsible role: Engineer on duty for engagement access
- Status: Operational
- Implementation reference: [`throughline/engagements.py`](../../throughline/engagements.py), [`throughline/accounts.py`](../../throughline/accounts.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis), [221-architectural-requirements](../../business/technical-background.md#221-architectural-requirements)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

A consulting firm serves clients who may compete with each other. Each engagement must be as separate as if it belonged to another company, and a consultant's access must end when the work does.

## Responsibilities

- Keep the hierarchy: firm, consultant, end client, engagement.
- Give each engagement its own folder and databases.
- Grant, revoke and finish, each with a reason in an append-only trail.
- Answer an engagement that is not yours exactly like one that does not exist, and audit the attempt.

## Out-of-Scope Responsibilities

- Signing in end clients.
- Managing a client's own staff or source systems.
- Ranking or timing consultants.

## Activation Conditions

The partner uses the Engagements tab; `python3 -m throughline engagements demo` builds the fictional example.

## Inputs

- accounts.sqlite: engagements and grants

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- one isolated folder per engagement
- engagement_access trail

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-GOV-001 Accounts and access control](access-control-agent.md)
- **Downstream (used by):** [TL-CON-013 Engagement scope](../consulting/engagement-scope-agent.md)

## Authorized Tools

- `list_engagements` · read only · `GET /api/engagements` · roles: org_admin, org_analyst, org_consultant
- `engagement_detail` · read only · `GET /api/engagements/detail` · roles: org_admin, org_analyst, org_consultant
- `change_access` · administrative · `POST /api/engagements/access` · roles: org_admin
- `finish_engagement` · administrative · `POST /api/engagements/finish` · roles: org_admin
- `prepare_or_demo` · state changing · `CLI engagements prepare|demo|status` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis)
- [221-architectural-requirements](../../business/technical-background.md#221-architectural-requirements)

## Execution Procedure

1. Read the signed-in person and role from the session.
2. Find the engagement in the accounts registry.
3. Check the open grant and that the engagement is active.
4. Check that the folder's marker names the same engagement and firm.
5. Record the view.

## Validation Requirements

Tests sign in as another consultant, another organization and an operator and expect the same refusal as for a missing engagement.

## Backtest Requirements

Not an automation: runs only when a person asks and writes no analysis. The reports it reads passed three backtests. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A missing grant, a finished engagement or a misfiled folder shows nothing.

## Recovery Procedure

The partner grants access again with a reason. A finished engagement is not reopened.

## Evidence and Audit Trail

`engagement_access` and the audit log, both append-only.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Only the partner grants, revokes or finishes. The firm keeps approved results after an engagement ends.

## Security and Privacy

Revoking or finishing signs the consultant out at once. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Checked on every request. Local computing only; no paid services.

## Testing

- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

No request reaches an engagement without an open grant.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Review refused attempts; add client sign-in only with a founder decision.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Practice accounts only; no client signs in.
- One consulting firm in the fictional directory.
