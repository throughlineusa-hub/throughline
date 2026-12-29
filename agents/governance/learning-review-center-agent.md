# Internal Learning Review Center

## Identity

- Agent ID: TL-GOV-007
- Capability ID: TL-GOV-007
- Version: 1.0.0 · interface 1
- Operational stage: Stage 6 — Decisions, Outcomes & Continuous Learning (internal reviewer workspace)
- Originating build phase: 5
- Responsible role: ThroughLine Governance & Quality Reviewer
- Status: Operational (fictional local workspace only)
- Implementation reference: [`throughline/server.py`](../../throughline/server.py), [`throughline/web/app.js`](../../throughline/web/app.js), [`throughline/learning_engine.py`](../../throughline/learning_engine.py)
- Last verified: 2026-12-29 by `tests/test_tcle_scenarios.py` and capability registry checks
- Business authority: [2026-12-29--throughline-continuous-learning-engine-tcle-phase-5-local-fictional-activation](../../business/decision-log.md#2026-12-29--throughline-continuous-learning-engine-tcle-phase-5-local-fictional-activation)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Give authorized internal ThroughLine reviewers a single, auditable workspace to inspect what ThroughLine has learned, where it was wrong, which outcomes or investigations need attention, pending and historical methodology proposals across the 9-state governed improvement workflow, institutional knowledge versions, and the proposed (inactive) Intelligence Scorecard catalog—while strictly separating engagement-scoped evidence from client-data-free system views.

## Responsibilities

- Present system-level methodology templates, versioned institutional knowledge items (`TL-CON-007`), 9-state improvement proposals (`TL-ANL-008`), and the read-only Proposed/Inactive Intelligence Scorecard catalog with zero client data.
- Provide authorized engagement-scoped drill-down (`org_admin`, `org_analyst`) into outcome evaluations (`TL-CON-004`), implementation tracking (`TL-CON-003`), delivery economics (`TL-CON-005`), structured feedback, self-evaluations, investigations, and `CP-RET-001` closeout deletion status.
- Enforce `TL-GOV-006` control points (`CP-AI-002`, `CP-PUB-001`, `CP-DEC-001`) on every proposal creation and state transition.
- Preserve the existing Ask ThroughLine prototype and its five primary views without resuming the paused chatbot redesign.

## Out-of-Scope Responsibilities

- Showing engagement-specific client records to `operator_admin` or unauthorized users.
- Activating Intelligence Scorecard KPI thresholds without customer discovery validation and founder approval.
- Auto-approving, auto-promoting, or auto-releasing any methodology or rule change.
- Evaluating or ranking individual employees (`CP-DEC-001`).

## Activation Conditions

Available on the **Learning Center** tab inside the local fictional workspace for signed-in `org_admin`, `org_analyst`, and `operator_admin` practice accounts.

## Inputs

- Server-verified signed-in session and optional authorized `engagement` query parameter.
- Client-data-free 11-field methodology improvement proposal payloads and human transition rationales.

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- Read-only Learning Review Center overview JSON (`system_data_free` or authorized `engagement` mode).
- Append-only 9-state improvement proposal and transition records in `learning_center/calibration.sqlite`.

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-GOV-001 Accounts and access control](access-control-agent.md), [TL-GOV-004 Engagement access](engagement-access-agent.md), [TL-GOV-006 Policies and risk control points](policies-agent.md), [TL-ANL-008 Continuous Learning Engine](../analytics/continuous-learning-agent.md), [TL-CON-003 Decision tracking](../consulting/decision-agent.md), [TL-CON-004 Outcome measurement](../consulting/outcome-agent.md), [TL-CON-005 Value and cost tracking](../consulting/roi-agent.md), [TL-CON-007 Methodology templates](../consulting/method-agent.md)
- **Downstream (used by):** None registered; results go to authorized internal reviewers in the local workspace.

## Authorized Tools

- `read_learning_center` · read only · `GET /api/learning-center/overview` · roles: `org_admin`, `org_analyst`, `operator_admin`
- `create_improvement_proposal` · state changing · `POST /api/learning-center/proposals` · roles: `org_admin`, `org_analyst`
- `transition_improvement_proposal` · human approval · `POST /api/learning-center/proposals/transition` · roles: `org_admin`, `org_analyst`

## Prohibited Tools and Actions

- Exposing client rows or engagement summaries to `operator_admin` or cross-engagement callers.
- Allowing an author to self-review or self-approve their own improvement proposal.
- Approving a proposal whose regression suite or three mandatory backtests failed.
- Accepting client-identifying data into system-level proposals or institutional memory.

## Permissions

Enforced on the server for every request via `TL-GOV-001` and `TL-GOV-004`. `org_employee` and `org_consultant` are refused (`403`); `operator_admin` receives only client-data-free system views and is refused (`403`) if requesting any `?engagement=` parameter.

## Business Rules

- [2026-12-29 TCLE Phase 5 decision](../../business/decision-log.md#2026-12-29--throughline-continuous-learning-engine-tcle-phase-5-local-fictional-activation)
- [Policies and risk control points](policies-agent.md)

## Execution Procedure

1. Verify signed-in session and role (`admin` or `analyst`).
2. Load client-data-free methodology templates, institutional knowledge versions, 9-state improvement proposals, and the Proposed/Inactive Intelligence Scorecard catalog.
3. If `?engagement=` is provided, refuse operators immediately (`403`) and verify engagement authorization via `TL-GOV-004` before attaching engagement-scoped learning tables.
4. For proposal writes and transitions, run `CP-AI-002` leak screening, author/reviewer separation, `CP-PUB-001` human-only checks, and mandatory 3-backtest proof checks before committing append-only records.

## Validation Requirements

Verified by `tests/test_tcle_scenarios.py` (Scenarios 10, 11, 12, and 14), proving cross-engagement refusal (`403`/`404`), operator zero-client-data enforcement, `CP-AI-002` leak rejection (`400`), author self-review refusal (`403`), and regression-failure refusal.

## Backtest Requirements

UI/read-only views perform no automated writes; every promoted methodology proposal must record proof of passing regression tests and three disposable backtests under the [automation backtest rule](../../automation-rule.md) before entering `approved`.

## Failure Handling

Fails closed on unauthorized scope, prohibited client data, illegal workflow transitions, or missing test receipts without modifying existing proposals or historical versions.

## Recovery Procedure

Fix the rejected proposal or failing test in a new transition or new proposal; use controlled rollback (`rolled_back` / `retired`) if a released methodology version produces unexpected post-release results.

## Evidence and Audit Trail

Every view, proposal creation, and workflow transition is logged in the workspace audit trail and stored append-only with SHA-256 digests and SQLite immutability triggers.

## Communication Protocol

Exchanges structured JSON through server-authenticated routes only; identity and organization always come from the signed-in session.

## Human Oversight

Every independent review, approval, controlled release, retention, revision, and rollback requires an explicit named human reviewer different from the author (`CP-PUB-001`).

## Security and Privacy

System-level views hold zero client data by construction (`CP-AI-002`). Engagement-scoped drill-downs enforce `TL-GOV-004` isolation and never leak across organizations or into operator responses.

## Performance and Cost Limits

Local deterministic SQLite queries only; zero external API or LLM cost.

## Testing

- [`tests/test_tcle_scenarios.py`](../../tests/test_tcle_scenarios.py) — cross-phase HTTP isolation, operator boundary, 9-state workflow, independent review, regression gate, and `CP-AI-002` refusal tests.

## Evaluation Criteria

- Zero client rows reach `operator_admin` or unauthorized engagements.
- Zero proposals containing client identifiers pass `CP-AI-002` screening.
- Zero proposals skip independent review or 3-backtest verification.

## MCP Readiness

Not exposed. Remains an internal local web workspace capability until separately approved by the founder.

## Versioning and Compatibility

Version 1.0.0, interface 1. Historical methodology versions and workflow transitions remain immutable across upgrades.

## Continuous Improvement

Track internal reviewer UX and scorecard validation needs in the Phase 5 backlog as customer discovery interviews refine buyer priorities.

## Retirement Procedure

List dependents, preserve append-only proposal and institutional knowledge history, provide CLI read fallback, update `agents/registry.json`, and pass `capabilities check` ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Local fictional workspace only; no live client data, live AI runtime, or live MCP exposure.
- All 14 Intelligence Scorecard KPIs remain Proposed / Inactive pending customer discovery interviews and founder approval.
