# Run orchestration

## Identity

- Agent ID: TL-ORC-001
- Capability ID: TL-ORC-001
- Version: 1.1.0 · interface 1
- Operational stage: Stages 1–3 — Run Orchestration (sequences intake, screening, backtests, modeling & monitoring; feeds Stage 6 learning)
- Originating build phase: 3
- Responsible role: Engineer on duty for orchestration
- Status: Operational
- Implementation reference: [`throughline/orchestrator.py`](../../throughline/orchestrator.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration](../../business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration), [automation-rule.md](../../automation-rule.md)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Many steps must happen in the right order, once, with nothing skipped. In the [Operational Stage 0–7 Lifecycle](../agent-lifecycle.md), the orchestrator puts **Stage 1 Data Intake, Screening & Organization first**, then sequences Stage 2 modeling/backtests and Stage 3 monitoring—forming the deterministic spine that feeds Stage 5 review and the Stage 6 Continuous Learning Engine (`TL-ANL-008`, fictional Tier 1 prototype operational).

## Responsibilities

- Run stages in order: Stage 1 intake & screening/validation (`TL-GOV-006` + `TL-DATA-001`–`003`), Stage 2 three backtests & verified modeling/reporting, Stage 3 KPI monitoring, and Stage 7 device-only issue reporting.
- Allow one run per organization (lock).
- Resume an interrupted run; repeat safely.
- Record processing time by step, review and correction time separately.
- Planned extension (pending founder approval): unify consulting engagement and general industry profiles into this single pipeline, add Stage 5 draft briefing assembly (stopping at human approval), and emit newly verified Stage 2 snapshots into the Stage 6 always-on Calibration Ledger (`TL-ANL-008`).

## Out-of-Scope Responsibilities

- Calculating business numbers.
- Overriding business rules.
- Skipping backtests.
- Calling a capability outside its approved dependency graph.

## Activation Conditions

Runs tab (organization admin) or `python3 -m throughline run`.

## Inputs

- organization folder
- approved mapping

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- orchestrator.sqlite run and stage records

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-DATA-001 Intake](../data/intake-agent.md), [TL-DATA-003 Validation and quarantine](../data/validation-agent.md), [TL-ORC-002 Reporting automation](reporting-automation-agent.md), [TL-ANL-002 KPI monitoring](../analytics/monitoring-agent.md), [TL-OPS-002 Auto-test and issue reporting](../operations/testing-agent.md)
- **Downstream (used by):** None registered; results go to people through the workspace.

## Authorized Tools

- `runs` · read only · `GET /api/runs` · roles: org_admin
- `start_run` · state changing · `POST /api/runs` · roles: org_admin
- `record_review_time` · state changing · `POST /api/runs/review-time` · roles: org_admin
- `runs_health` · read only · `GET /api/admin/runs` · roles: operator_admin
- `run` · state changing · `CLI run` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration](../../business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration)
- [automation-rule.md](../../automation-rule.md)

## Execution Procedure

1. Take the lock.
2. Call TL-DATA-001 (with TL-DATA-002/003).
3. Call TL-ORC-002 with three backtests in disposable copies.
4. Call TL-ANL-002 when the worked cutoff is verified.
5. Write the issue report (TL-OPS-002).
6. Release the lock and record the result.

## Validation Requirements

Record the [Tier 1 policy](../governance/policies-agent.md) version with the run. A control-point refusal stops processing before reporting or monitoring, even when earlier cutoffs exist. Keep rejected fields and values out of issue reports.

Stage records must form the expected sequence; a stage starts only after its prerequisite succeeded.

## Backtest Requirements

Enforces the three backtests before reporting writes; a failed backtest stops the run. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A failed stage stops later stages; earlier results remain. Busy returns a conflict.

## Recovery Procedure

Rerun: completed stages are recognized and skipped safely; duplicates add nothing.

## Evidence and Audit Trail

orchestrator.sqlite runs and stages with timings and messages.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Success means ready for analyst review, not released.

## Security and Privacy

Only the organization admin sees Runs; operators see health only. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Whole run about 9 s for three fictional deliveries. Local computing only; no paid services.

## Testing

- [`tests/test_orchestrator.py`](../../tests/test_orchestrator.py)
- [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py)
- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

Idempotent repeat; interrupted run resumes; failed backtest stops it.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.1.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 3 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- One organization has a mapping.
