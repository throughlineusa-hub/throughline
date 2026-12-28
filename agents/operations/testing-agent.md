# Auto-test and issue reporting

## Identity

- Agent ID: TL-OPS-002
- Capability ID: TL-OPS-002
- Version: 1.0.0 · interface 1
- Operational stage: Stage 7 — Platform Ops, Release & Closeout (automated testing & issue reporting)
- Originating build phase: Platform foundation (before Phase 1)
- Responsible role: Engineer on duty for testing
- Status: Operational
- Implementation reference: [`throughline/autotest.py`](../../throughline/autotest.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests](../../business/decision-log.md#2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Problems should be found by the team before a client finds them. The auto-test runs every check and writes issue reports on this device.

## Responsibilities

- Run unit, documentation, registry, backtest and live checks.
- Use a private server with its own practice accounts.
- Write dated JSON and Markdown reports and feed the operator's Issues panel.

## Out-of-Scope Responsibilities

- Sending reports by email, chat or any outbound channel.
- Changing the accounts people use.

## Activation Conditions

`python3 -m throughline autotest`, the operator's Run button, or the server's interval setting.

## Inputs

- the code and a private server

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- build/throughline/issues reports

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** None; this is an entry point.
- **Downstream (used by):** [TL-ORC-001 Run orchestration](../orchestration/workflow-orchestrator.md), [TL-OPS-003 Release](release-agent.md)

## Authorized Tools

- `reports` · read only · `GET /api/admin/reports` · roles: operator_admin
- `latest_report` · read only · `GET /api/admin/reports/latest` · roles: operator_admin
- `run_autotest` · administrative · `POST /api/admin/autotest` · roles: operator_admin
- `autotest` · administrative · `CLI autotest` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests](../../business/decision-log.md#2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests)

## Execution Procedure

1. Start a private server.
2. Run each check, timing it.
3. Write the report.
4. Return pass or fail.

## Validation Requirements

A deliberately broken case must be reported for each feature's live check.

## Backtest Requirements

Not an automation of business data. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A crashing check is reported as failed, not hidden.

## Recovery Procedure

Fix and rerun.

## Evidence and Audit Trail

build/throughline/issues/*.json and *.md.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Operator admins read reports.

## Security and Privacy

Reports publish test identifiers, never raw output, to the panel. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

About 6 minutes, mostly unit tests. Local computing only; no paid services.

## Testing

- [`tests/test_server.py`](../../tests/test_server.py)

## Evaluation Criteria

All checks pass before handoff.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Add a live check with every feature.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- No outbound channel.
