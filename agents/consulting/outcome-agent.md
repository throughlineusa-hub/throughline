# Outcome measurement

## Identity

- Agent ID: TL-CON-004
- Capability ID: TL-CON-004
- Version: 1.1.0 · interface 1
- Operational stage: Stage 6 — Decisions, Outcomes & Continuous Learning (persistent outcome measurement feeding continuous learning)
- Originating build phase: 5
- Responsible role: Engineer on duty for outcome measurement
- Status: Operational (fictional local workspace only)
- Implementation reference: [`throughline/outcomes.py`](../../throughline/outcomes.py), [`throughline/reports.py`](../../throughline/reports.py)
- Last verified: 2026-12-29 by `tests/test_tcle_scenarios.py` and capability registry checks
- Business authority: [2026-12-29--throughline-continuous-learning-engine-tcle-phase-5-local-fictional-activation](../../business/decision-log.md#2026-12-29--throughline-continuous-learning-engine-tcle-phase-5-local-fictional-activation), [what-clients-receive](../../business/product-overview.md#what-clients-receive), [what-to-measure](../../business/pricing.md#what-to-measure)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Whether a recommendation met expectations and whether the client's broader goal was met are two separate questions—and neither alone proves cause. In **Stage 6 (Decisions, Outcomes & Continuous Learning)**, outcome measurement compares later verified Stage 2 results against the preserved baseline, recorded hypothesis, client goal, implementation status, unintended consequences, and alternative explanations, persisting immutable outcome evaluations for continuous learning (`TL-ANL-008`) and closeout archive checks (`CP-RET-001`).

## Responsibilities

- Compare later verified Stage 2 results against the preserved baseline, expected hypothesis, and client goal (e.g., `REC-0001`: `33.39%` start, `38%` expected, `39.66%` actual, `40%` goal, `0.34` pt remaining gap).
- Keep acceptance, implementation, observed improvement, and unproven causation (`unproven_before_after`, `demonstrated_effectiveness = False`) strictly distinct.
- Record structured unintended consequences, alternative explanations, and automatic `needs_investigation` flags when gaps, non-implementation, worsening results, confounders, or missing evidence occur.
- Enforce `CP-RET-001` closeout archive handover verification before allowing Organizational Memory working-copy deletion.

## Out-of-Scope Responsibilities

- Publishing to clients.
- Claiming before-and-after comparisons prove causation.
- Treating missing actual cutoffs as zero (missing evidence stays `Unknown`).
- Using AI for decisions about individual tenants, owners or employees.

## Activation Conditions

Active in the local fictional workspace for engagements with reviewed recommendations and verified ledger cutoffs.

## Inputs

- Engagement ID, `REC-*` ID and version, structured `unintended_consequences_code`, structured `alternative_explanations_code`, verified Stage 2 ledger cutoffs, and `TL-CON-003` implementation status.

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- Append-only `outcome_evaluations` records in `reports.sqlite` plus `CP-RET-001` closeout archive receipts (`closeout_archives`).

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-CON-003 Decision tracking](decision-agent.md), [TL-DATA-005 Reporting history](../data/history-agent.md), [TL-DATA-006 Services engagement records](../data/services-ledger-agent.md), [TL-CON-012 Outcome check demonstration](outcome-check-agent.md)
- **Downstream (used by):** [TL-CON-005 Value and cost tracking](roi-agent.md), [TL-GOV-007 Internal Learning Review Center](../governance/learning-review-center-agent.md)

## Authorized Tools

- `read_outcome_evaluations` · read only · `GET /api/engagements/outcome-evaluations` · roles: `org_admin`, `org_analyst`, `org_consultant`
- `evaluate_outcome` · state changing · `POST /api/engagements/outcome-evaluations` · roles: `org_admin`, `org_analyst`

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-29 TCLE Phase 5 decision](../../business/decision-log.md#2026-12-29--throughline-continuous-learning-engine-tcle-phase-5-local-fictional-activation)
- [what-clients-receive](../../business/product-overview.md#what-clients-receive)
- [what-to-measure](../../business/pricing.md#what-to-measure)

## Execution Procedure

1. Verify signed-in engagement authorization (`TL-GOV-004`).
2. Read the immutable report baseline, `REC-*` hypothesis, latest `TL-CON-003` implementation status, latest verified actual cutoff, and client target.
3. Compute expected status, goal status, remaining gap, observed direction, and investigation flags (never turning missing actuals into zero and always setting `causation_status = unproven_before_after`).
4. Persist an immutable row to `outcome_evaluations` and return with the mandatory caveat.

## Validation Requirements

Verified by `tests/test_tcle_scenarios.py` (Scenarios 1, 2, 3, 4, 12, and 13), including exact hand-checked `REC-0001` figures (`33.39% → 38% → 39.66% vs 40%`, `0.34` pt gap) and `CP-RET-001` deletion lock.

## Backtest Requirements

Not an automated job: runs only when invoked by an authorized analyst/admin on verified reports that already passed three backtests ([automation backtest rule](../../automation-rule.md)).

## Failure Handling

Missing actual cutoffs record `expected_result = Unknown` and `needs_investigation = 1`; invalid codes or missing quantitative measures fail with HTTP 400 without writing partial rows.

## Recovery Procedure

Load the next verified cutoff and run a fresh outcome evaluation; earlier evaluation rows remain intact for historical replay.

## Evidence and Audit Trail

Append-only `outcome_evaluations` and `closeout_archives` tables with SQLite `BEFORE UPDATE` and `BEFORE DELETE` triggers preserving all baselines, cutoffs, and caveats unchanged.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Analyst or org admin triggers and reviews every outcome evaluation; client owns business decisions.

## Security and Privacy

Engagement's own `reports.sqlite` only. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Local deterministic SQLite computation only; zero external LLM or API cost.

## Testing

- [`tests/test_tcle_scenarios.py`](../../tests/test_tcle_scenarios.py) — Scenarios 1, 2, 3, 4, 12, 13, and `CP-RET-001` deletion lock.

## Evaluation Criteria

- `REC-0001` matches hand calculations exactly (`33.39%`, `38%`, `39.66%`, `40%`, `0.34` pt gap, causation unproven).
- Missing actuals always yield `Unknown`, never `0`.
- Historical evaluations cannot be modified or deleted.

## MCP Readiness

Not exposed. Requires a separate founder approval before any live MCP tool exposure.

## Versioning and Compatibility

Version 1.1.0, interface 1. Append-only evaluations preserve prior baselines and cutoffs unchanged ([lifecycle](../agent-lifecycle.md)).

## Continuous Improvement

Track outcome-evaluation refinements in the Phase 5 backlog as customer discovery interviews identify priority measures.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Local fictional workspace only; no real client data, live MCP exposure, or causal inference claims.
