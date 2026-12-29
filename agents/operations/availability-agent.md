# Availability keep-alive

## Identity

- Agent ID: TL-OPS-004
- Capability ID: TL-OPS-004
- Version: 1.0.0 · interface 1
- Operational stage: Stage 7 — Platform Ops, Release & Closeout (local availability keep-alive)
- Originating build phase: Platform foundation (before Phase 1)
- Responsible role: Engineer on duty for availability
- Status: Operational
- Implementation reference: [`throughline/keepalive.py`](../../throughline/keepalive.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up](../../business/decision-log.md#2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

People expect the workspace to be there. The keep-alive checks health and restarts only the server it started.

## Responsibilities

- Run the current release.
- Check health on an interval; restart its own child.
- Honor restart requests from a release.
- Record outages on the device.

## Out-of-Scope Responsibilities

- Stopping other programs.
- Running an unreleased working tree.

## Activation Conditions

`python3 -m throughline keepalive install|run|status|uninstall`.

## Inputs

- current release

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- uptime log

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-OPS-003 Release](release-agent.md), [TL-OPS-005 Local hosting](hosting-agent.md)
- **Downstream (used by):** None registered; results go to people through the workspace.

## Authorized Tools

- `keepalive` · administrative · `CLI keepalive` · roles: local_operator
- `uptime` · read only · `GET /api/admin/uptime` · roles: operator_admin

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up](../../business/decision-log.md#2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up)

## Execution Procedure

1. Start the server from the current release.
2. Poll /api/health.
3. Restart its own process on failure or a release request.
4. Log events.

## Validation Requirements

Tests use a temporary releases folder.

## Backtest Requirements

Not an automation of business data. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Repeated failures are logged and visible to operators.

## Recovery Procedure

Uninstall and run in a terminal to see errors.

## Evidence and Audit Trail

Uptime log.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Operator admin.

## Security and Privacy

Loopback only. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

One health check per interval. Local computing only; no paid services.

## Testing

- [`tests/test_keepalive.py`](../../tests/test_keepalive.py)

## Evaluation Criteria

Restart within one check after a release.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 3 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- This Mac only.
