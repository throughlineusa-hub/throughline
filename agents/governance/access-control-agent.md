# Accounts and access control

## Identity

- Agent ID: TL-GOV-001
- Capability ID: TL-GOV-001
- Version: 1.1.0 · interface 1
- Operational stage: Stage 0 — Governance, Policy & Scope (cross-cutting access enforcement)
- Originating build phase: Platform foundation (before Phase 1)
- Responsible role: Engineer on duty for access control
- Status: Operational
- Implementation reference: [`throughline/accounts.py`](../../throughline/accounts.py), [`throughline/access.py`](../../throughline/access.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-20--password-sign-in-saved-accounts-and-per-organization-databases](../../business/decision-log.md#2026-12-20--password-sign-in-saved-accounts-and-per-organization-databases)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Each organization must see only its own data, and employees only their assigned properties. Access control enforces that on every request.

## Responsibilities

- Practice accounts with salted hashes, lockout and optional two-step codes.
- Sessions that end on password change or disable.
- Organization admins assign scopes; operators manage organizations, never client rows.

## Out-of-Scope Responsibilities

- Real client accounts.
- Trusting identity from a request body.
- Showing temporary passwords outside the console that made them.

## Activation Conditions

Every request.

## Inputs

- credentials
- session cookie

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- trusted request context

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** None; this is an entry point.
- **Downstream (used by):** [TL-ANL-006 Property dashboard](../analytics/dashboard-agent.md), [TL-OPS-005 Local hosting](../operations/hosting-agent.md), [TL-GOV-002 Capability registry and gateway](registry-agent.md), [TL-GOV-004 Engagement access](engagement-access-agent.md), [TL-GOV-005 Corrections and disclosure incidents](corrections-agent.md)

## Authorized Tools

- `sign_in` · state changing · `POST /api/session` · roles: anyone
- `sign_in_code` · state changing · `POST /api/session/code` · roles: anyone
- `sign_out` · state changing · `DELETE /api/session` · roles: org_admin, employee, operator_admin
- `me` · read only · `GET /api/me` · roles: org_admin, employee, operator_admin
- `change_password` · state changing · `POST /api/account/password` · roles: org_admin, employee, operator_admin
- `two_step_start` · state changing · `POST /api/account/two-step/start` · roles: org_admin, employee, operator_admin
- `two_step_confirm` · state changing · `POST /api/account/two-step/confirm` · roles: org_admin, employee, operator_admin
- `two_step_stop` · state changing · `POST /api/account/two-step/stop` · roles: org_admin, employee, operator_admin
- `members` · read only · `GET /api/org/members` · roles: org_admin
- `assign` · administrative · `PUT /api/org/members` · roles: org_admin
- `add_member` · administrative · `POST /api/org/members` · roles: org_admin
- `reset_member` · administrative · `POST /api/org/members/reset` · roles: org_admin
- `disable_member` · administrative · `POST /api/org/members/disable` · roles: org_admin
- `organizations` · read only · `GET /api/admin/organizations` · roles: operator_admin
- `add_organization` · administrative · `POST /api/admin/organizations` · roles: operator_admin
- `reset_org_admin` · administrative · `POST /api/admin/organizations/reset-admin` · roles: operator_admin
- `audit` · read only · `GET /api/admin/audit` · roles: operator_admin
- `accounts` · administrative · `CLI accounts` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-20--password-sign-in-saved-accounts-and-per-organization-databases](../../business/decision-log.md#2026-12-20--password-sign-in-saved-accounts-and-per-organization-databases)

## Execution Procedure

1. Resolve the session cookie.
2. Check role and scope.
3. Allow or refuse.

## Validation Requirements

Tests include the same scope code in another organization.

## Backtest Requirements

Not an automation. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Refuse with 401 or 403.

## Recovery Procedure

Reset a sign-in from the command line.

## Evidence and Audit Trail

Audit log of account changes.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Founder approves real users.

## Security and Privacy

Accounts file never committed or shared. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Constant per request. Local computing only; no paid services.

## Testing

- [`tests/test_server.py`](../../tests/test_server.py)
- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

Auto-test account checks.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.1.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 2.5 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Practice accounts only.
