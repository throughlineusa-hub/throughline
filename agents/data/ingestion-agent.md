# Delivery loading

## Identity

- Agent ID: TL-DATA-004
- Capability ID: TL-DATA-004
- Version: 1.0.0 · interface 1
- Operational stage: Stage 2 — Verified Modeling & Immutable History (legacy pinned regression loader; queued for unification with Stage 1)
- Originating build phase: 1
- Responsible role: Engineer on duty for reporting inputs
- Status: Operational
- Implementation reference: [`throughline/delivery.py`](../../throughline/delivery.py), [`throughline/pipeline.py`](../../throughline/pipeline.py), [`throughline/sample.py`](../../throughline/sample.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-20--fictional-property-reporting-backend](../../business/decision-log.md#2026-12-20--fictional-property-reporting-backend), [2026-12-20--fictional-ingestion-and-reporting-history](../../business/decision-log.md#2026-12-20--fictional-ingestion-and-reporting-history)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Reports are only as good as the batch beneath them. Delivery loading turns the two fictional layouts into one reconciled batch with constraints that reject bad rows.

## Responsibilities

- Convert both fictional layouts to the same fields.
- Load with table constraints (`database.py`) and reconcile row counts and totals.
- Generate the pinned fictional sample and the demo report.

## Out-of-Scope Responsibilities

- Accepting files other than the pinned fictional exports.
- Recalculating metrics (TL-ANL-001).

## Activation Conditions

`demo`, `prepare` and `check` commands, and inside TL-ORC-002 runs.

## Inputs

- pinned fictional deliveries
- synthetic/history-controls.json

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- reconciled SQLite batch

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** None; this is an entry point.
- **Downstream (used by):** [TL-DATA-005 Reporting history](history-agent.md)

## Authorized Tools

- `prepare_deliveries` · state changing · `CLI prepare` · roles: local_operator
- `build_demo` · state changing · `CLI demo` · roles: local_operator
- `check_batch` · read only · `CLI check` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-20--fictional-property-reporting-backend](../../business/decision-log.md#2026-12-20--fictional-property-reporting-backend)
- [2026-12-20--fictional-ingestion-and-reporting-history](../../business/decision-log.md#2026-12-20--fictional-ingestion-and-reporting-history)

## Execution Procedure

1. Read a delivery.
2. Convert to shared fields.
3. Load into a fresh SQLite batch with constraints.
4. Reconcile to `synthetic/history-controls.json`.
5. Return the batch or stop.

## Validation Requirements

Control totals and constraint checks; `check` compares the saved batch with a fresh run.

## Backtest Requirements

Exercised by the three Phase 1 automation backtests. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A reconciliation mismatch stops the load; nothing is published.

## Recovery Procedure

Rerun from the pinned files; the batch is rebuilt, not patched.

## Evidence and Audit Trail

Batch fingerprint and reconciliation result stored with the batch.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

An analyst reviews any reconciliation hold.

## Security and Privacy

Synthetic data only. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Seconds for the fictional firm. Local computing only; no paid services.

## Testing

- [`tests/test_backend.py`](../../tests/test_backend.py)
- [`tests/test_automation.py`](../../tests/test_automation.py)

## Evaluation Criteria

The auto-test check 'Fictional batch matches a fresh run' passes.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 1 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Accepts only the pinned fictional exports.
