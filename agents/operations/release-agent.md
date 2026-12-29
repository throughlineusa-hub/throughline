# Release

## Identity

- Agent ID: TL-OPS-003
- Capability ID: TL-OPS-003
- Version: 1.0.0 · interface 1
- Operational stage: Stage 7 — Platform Ops, Release & Closeout (pre-release verification gate)
- Originating build phase: 3
- Responsible role: Engineer on duty for releases
- Status: Operational
- Implementation reference: [`throughline/release.py`](../../throughline/release.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration](../../business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration), [release-procedure.md](../../docs/phase-2.5/release-procedure.md)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

New code must never silently break earlier reports, evidence or permissions. Release installs code only after every check passes.

## Responsibilities

- Run unit tests, documentation and registry checks and three backtests.
- Install into build/release and request a restart.
- Write a release report.

## Out-of-Scope Responsibilities

- Any way to skip a check.
- Pushing or deploying elsewhere.

## Activation Conditions

`python3 -m throughline release`.

## Inputs

- the working tree

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- build/release/<stamp>
- restart request

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-OPS-002 Auto-test and issue reporting](testing-agent.md), [TL-GOV-003 Documentation consistency](../governance/documentation-agent.md), [TL-ORC-002 Reporting automation](../orchestration/reporting-automation-agent.md)
- **Downstream (used by):** [TL-OPS-004 Availability keep-alive](availability-agent.md)

## Authorized Tools

- `release` · administrative · `CLI release` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration](../../business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration)
- [release-procedure.md](../../docs/phase-2.5/release-procedure.md)

## Execution Procedure

1. Copy code to a stamped folder.
2. Run checks.
3. On pass, set CURRENT and write a restart request.
4. On fail, leave the running release in place.

## Validation Requirements

Each check's result is recorded; any fail stops.

## Backtest Requirements

Three backtests on a copy of live data and a fresh firm. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Running workspace unchanged.

## Recovery Procedure

Fix and release again.

## Evidence and Audit Trail

Release reports in build/throughline/issues/releases.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Founder authorizes any push or deployment.

## Security and Privacy

Local only. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

About 5.5 minutes. Local computing only; no paid services.

## Testing

- [`tests/test_release.py`](../../tests/test_release.py)

## Evaluation Criteria

Release passes and the keep-alive restarts on it.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 3 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- No way to skip it, by design.
