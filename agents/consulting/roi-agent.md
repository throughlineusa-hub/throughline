# Value and cost tracking

## Identity

- Agent ID: TL-CON-005
- Capability ID: TL-CON-005
- Version: 1.1.0 · interface 1
- Operational stage: Stage 6 — Decisions, Outcomes & Continuous Learning (value & cost tracking)
- Originating build phase: 5
- Responsible role: Engineer on duty for value and cost tracking
- Status: Operational (fictional local workspace only)
- Implementation reference: [`throughline/outcomes.py`](../../throughline/outcomes.py), [`throughline/reports.py`](../../throughline/reports.py)
- Last verified: 2026-12-29 by `tests/test_tcle_scenarios.py` and capability registry checks
- Business authority: [2026-12-29--throughline-continuous-learning-engine-tcle-phase-5-local-fictional-activation](../../business/decision-log.md#2026-12-29--throughline-continuous-learning-engine-tcle-phase-5-local-fictional-activation), [what-clients-receive](../../business/product-overview.md#what-clients-receive), [what-to-measure](../../business/pricing.md#what-to-measure)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

ThroughLine must know whether its consulting, monitoring, and optional AI-assisted workflows genuinely pay. In **Stage 6 (Decisions, Outcomes & Continuous Learning)**, value and cost tracking records setup and recurring delivery effort/costs separately, checks the 50% recurring margin floor, and compares manual versus AI-assisted recurring review effort on equal evidence.

## Responsibilities

- Separate `setup` and `recurring` effort and costs strictly (`engagement_economics`); never count one-time fees as recurring revenue.
- Label estimates and unknowns clearly; keep missing recurring revenue or unmatched modes as `Unknown`, never `0`.
- Compare recurring `manual` vs. `ai_assisted` median analyst + review minutes so automation expands only where net analyst effort genuinely improves.

## Out-of-Scope Responsibilities

- Publishing prices or economics externally.
- Using AI for decisions about individual tenants, owners or employees (`CP-DEC-001`).
- Ranking individual analysts by speed.

## Activation Conditions

Active in the local fictional workspace for `org_admin` and `org_analyst` accounts.

## Inputs

- Engagement ID, `YYYY-MM` period, `activity_type` (`setup` or `recurring`), `workflow_mode` (`manual` or `ai_assisted`), `analyst_minutes`, `review_minutes`, optional `compute_cost_cents`, `external_fee_cents`, and `is_estimate` flag.

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- Append-only `engagement_economics` entries and read-only summary separating setup, recurring, manual vs. AI-assisted medians, and 50% recurring margin floor status.

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-CON-004 Outcome measurement](outcome-agent.md)
- **Downstream (used by):** [TL-GOV-007 Internal Learning Review Center](../governance/learning-review-center-agent.md)

## Authorized Tools

- `read_economics` · read only · `GET /api/engagements/economics` · roles: `org_admin`, `org_analyst`
- `record_economics` · state changing · `POST /api/engagements/economics` · roles: `org_admin`, `org_analyst`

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

1. Verify signed-in engagement authorization (`TL-GOV-004`) and `org_admin`/`org_analyst` role.
2. Validate non-negative integer effort/cost fields, `activity_type`, and `workflow_mode`, then append to `engagement_economics`.
3. Summarize setup and recurring buckets separately, compute recurring manual vs. AI-assisted medians, and evaluate the 50% recurring margin floor only when recurring revenue and hourly rate are supplied.

## Validation Requirements

Verified by `tests/test_tcle_scenarios.py`, proving setup/recurring separation, recurring manual vs. AI-assisted effort comparison, 50% margin floor calculation, and cross-engagement isolation.

## Backtest Requirements

Not an automated job: records explicit human effort logs and performs pure read-only summaries ([automation backtest rule](../../automation-rule.md)).

## Failure Handling

Rejects negative durations, invalid periods, or invalid mode/activity tags with HTTP 400 without mutating prior records.

## Recovery Procedure

Record an adjusting append-only entry if an estimate is refined; earlier rows stay intact for audit replay.

## Evidence and Audit Trail

Append-only `engagement_economics` table with SQLite `BEFORE UPDATE` and `BEFORE DELETE` immutability triggers.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Org admin or analyst records and reviews all economics summaries; founder sets pricing and margin policies.

## Security and Privacy

Engagement's own `reports.sqlite` only. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Local deterministic SQLite computation only; zero external LLM or API cost.

## Testing

- [`tests/test_tcle_scenarios.py`](../../tests/test_tcle_scenarios.py) — economics separation, 50% recurring margin floor, and Scenario 12 isolation checks.

## Evaluation Criteria

- Setup costs are never mixed into recurring margin calculations or recurring workflow comparisons.
- Estimates remain explicitly labeled and missing figures remain `Unknown`.

## MCP Readiness

Not exposed. Requires a separate founder approval before any live MCP tool exposure.

## Versioning and Compatibility

Version 1.1.0, interface 1. Append-only records preserve historical effort estimates ([lifecycle](../agent-lifecycle.md)).

## Continuous Improvement

Refine cost categories after live discovery/pilot pricing assumptions are validated.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Local fictional workspace only; figures are practice estimates until validated in live pilots.
