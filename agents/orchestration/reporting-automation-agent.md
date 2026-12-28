# Reporting automation

## Identity

- Agent ID: TL-ORC-002
- Capability ID: TL-ORC-002
- Version: 1.0.0 · interface 1
- Operational stage: Stage 2 — Verified Modeling & Immutable History (three-backtest reporting automation)
- Originating build phase: 1
- Responsible role: Engineer on duty for reporting automation
- Status: Operational
- Implementation reference: [`throughline/automation.py`](../../throughline/automation.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-20--phase-1-fictional-reporting-automation](../../business/decision-log.md#2026-12-20--phase-1-fictional-reporting-automation), [2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up](../../business/decision-log.md#2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Loading reports by hand is slow and error-prone. Reporting automation loads the prepared deliveries in one run, but only after three backtests prove the run is safe.

## Responsibilities

- Run three backtests in disposable copies.
- Run live only if all pass and the live result matches.
- Preserve earlier reports.

## Out-of-Scope Responsibilities

- Running on a schedule.
- Offering a way to skip backtests.

## Activation Conditions

Automation Center (fictional firm admin), `automate`, or TL-ORC-001.

## Inputs

- prepared deliveries in inbox

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- dated reports ready for analyst review

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-DATA-005 Reporting history](../data/history-agent.md), [TL-ANL-001 Reporting](../analytics/reporting-agent.md)
- **Downstream (used by):** [TL-ORC-001 Run orchestration](workflow-orchestrator.md), [TL-OPS-003 Release](../operations/release-agent.md)

## Authorized Tools

- `automation_status` · read only · `GET /api/org/automation` · roles: org_admin
- `run_automation` · state changing · `POST /api/org/automation` · roles: org_admin
- `automate` · state changing · `CLI automate` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-20--phase-1-fictional-reporting-automation](../../business/decision-log.md#2026-12-20--phase-1-fictional-reporting-automation)
- [2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up](../../business/decision-log.md#2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up)

## Execution Procedure

1. Copy the workspace three times.
2. Run each copy; compare.
3. Run live; compare with the backtests.
4. Record the run.

## Validation Requirements

Live output must equal the backtests'.

## Backtest Requirements

Three backtests in disposable copies; the live run must match them. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Any failed backtest stops the live run.

## Recovery Procedure

Rerun after fixing the cause; partial mode loads the contiguous accepted prefix.

## Evidence and Audit Trail

Run records with backtest results and timings.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Analyst reviews the loaded reports.

## Security and Privacy

Fictional firm only. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Backtests about 4.5 s. Local computing only; no paid services.

## Testing

- [`tests/test_automation.py`](../../tests/test_automation.py)
- [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py)

## Evaluation Criteria

Auto-test backtest gate check passes.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 1 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Prepared fictional deliveries only.
