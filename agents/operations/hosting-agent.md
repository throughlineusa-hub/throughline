# Local hosting

## Identity

- Agent ID: TL-OPS-005
- Capability ID: TL-OPS-005
- Version: 1.0.0 · interface 1
- Operational stage: Stage 7 — Platform Ops, Release & Closeout (local loopback hosting)
- Originating build phase: Platform foundation (before Phase 1)
- Responsible role: Engineer on duty for the local server
- Status: Operational
- Implementation reference: [`throughline/server.py`](../../throughline/server.py), [`throughline/config.py`](../../throughline/config.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests](../../business/decision-log.md#2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

The workspace must be reachable on this Mac only, configured without editing code. Hosting serves it on loopback with session variables.

## Responsibilities

- Read THROUGHLINE_* variables.
- Refuse non-loopback hosts.
- Apply security headers, body limits and the custom request header.

## Out-of-Scope Responsibilities

- Public hosting.
- Logging query text, form values or cookies.

## Activation Conditions

`python3 -m throughline serve` or the keep-alive.

## Inputs

- THROUGHLINE_* session variables

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- local HTTP server

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-GOV-001 Accounts and access control](../governance/access-control-agent.md)
- **Downstream (used by):** [TL-OPS-004 Availability keep-alive](availability-agent.md)

## Authorized Tools

- `health` · read only · `GET /api/health` · roles: anyone
- `config` · read only · `GET /api/admin/config` · roles: operator_admin
- `serve` · administrative · `CLI serve` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests](../../business/decision-log.md#2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests)

## Execution Procedure

1. Load settings.
2. Bind loopback.
3. Route requests to capabilities.

## Validation Requirements

Tests refuse unsafe settings and foreign Host headers.

## Backtest Requirements

Not an automation. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Unexpected errors return 500 without detail.

## Recovery Procedure

Restart.

## Evidence and Audit Trail

Request timings.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Founder approves any deployment.

## Security and Privacy

HttpOnly, SameSite=Strict session cookie. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Bounded request size (4 KB). Local computing only; no paid services.

## Testing

- [`tests/test_server.py`](../../tests/test_server.py)

## Evaluation Criteria

Auto-test public checks.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 3.5 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Loopback only until a founder decision.
