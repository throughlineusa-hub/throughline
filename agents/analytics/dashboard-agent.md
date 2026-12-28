# Property dashboard

## Identity

- Agent ID: TL-ANL-006
- Capability ID: TL-ANL-006
- Version: 1.0.0 · interface 1
- Operational stage: Stage 2 — Verified Modeling & Immutable History (verified dashboard views)
- Originating build phase: 1
- Responsible role: Engineer on duty for the workspace views
- Status: Operational
- Implementation reference: [`throughline/server.py`](../../throughline/server.py), [`throughline/web/app.js`](../../throughline/web/app.js)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests](../../business/decision-log.md#2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests), [who-can-see-what](../../business/mvp-skeleton.md#who-can-see-what)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

People need to see their properties' measures without access to anyone else's. The dashboard serves read-only, scope-filtered views of verified reports.

## Responsibilities

- Serve snapshot, scopes, maintenance, monthly and review views.
- Filter every response to assigned scopes on the server.

## Out-of-Scope Responsibilities

- Writing data.
- Calculating new metrics in the browser or route.

## Activation Conditions

Signed-in person opens the workspace; gateway tool `get_verified_kpi`.

## Inputs

- signed-in session
- cutoff
- scope

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- filtered rows for assigned scopes

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-ANL-001 Reporting](reporting-agent.md), [TL-DATA-005 Reporting history](../data/history-agent.md), [TL-GOV-001 Accounts and access control](../governance/access-control-agent.md)
- **Downstream (used by):** None registered; results go to people through the workspace.

## Authorized Tools

- `snapshot` · read only · `GET /api/snapshot` · roles: org_admin, employee
- `scopes` · read only · `GET /api/scopes` · roles: org_admin, employee
- `maintenance` · read only · `GET /api/maintenance` · roles: org_admin, employee
- `monthly` · read only · `GET /api/monthly` · roles: org_admin, employee
- `review` · read only · `GET /api/review` · roles: org_admin, employee

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests](../../business/decision-log.md#2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests)
- [who-can-see-what](../../business/mvp-skeleton.md#who-can-see-what)

## Execution Procedure

1. Resolve the session.
2. Open the organization's own database read-only.
3. Restrict to assigned scopes.
4. Return rows.

## Validation Requirements

Server tests refuse other organizations' scopes, including the same scope code elsewhere.

## Backtest Requirements

Read-only; not an automation. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

An unloaded cutoff returns a clear 400; a database problem returns a hold.

## Recovery Procedure

Load data through TL-ORC-001; nothing to repair here.

## Evidence and Audit Trail

Request timings only; no query values logged.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

None beyond the analyst's review of findings.

## Security and Privacy

Read-only connection that cannot attach another file. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Under 200 ms per view. Local computing only; no paid services.

## Testing

- [`tests/test_server.py`](../../tests/test_server.py)
- [`tests/test_trust.py`](../../tests/test_trust.py)

## Evaluation Criteria

Auto-test live checks pass for each role.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 1 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Shows only loaded fictional data.
