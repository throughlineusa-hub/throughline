# Services engagement records

## Identity

- Agent ID: TL-DATA-006
- Capability ID: TL-DATA-006
- Version: 1.1.0 · interface 1
- Operational stage: Stage 2 — Verified Modeling & Immutable History (consulting engagement ledger after Stage 1 screening)
- Originating build phase: 4.5
- Responsible role: Engineer on duty for engagement records
- Status: Operational
- Implementation reference: [`throughline/services.py`](../../throughline/services.py), [`throughline/services_sample.py`](../../throughline/services_sample.py), [`throughline/sql/services_monthly.sql`](../../throughline/sql/services_monthly.sql), [`throughline/sql/services_lines.sql`](../../throughline/sql/services_lines.sql), [`synthetic/mappings/SVC-NORTH.json`](../../synthetic/mappings/SVC-NORTH.json), [`synthetic/mappings/SVC-SOUTH.json`](../../synthetic/mappings/SVC-SOUTH.json), [`synthetic/services/rules.json`](../../synthetic/services/rules.json)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis), [which-records-qualify](../../business/kpi-register.md#which-records-qualify)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

A small firm can grow its revenue and still earn less on each job. Two exports, the P&L and the job list, show it only if they agree. This capability loads both, refuses them when they disagree and checks whether gross margin has fallen.

## Responsibilities

- Translate each client's layout and account names through its own mapping.
- Reconcile revenue, staff time and subcontractors between the P&L and the job list for every month.
- Keep the client's own gross-margin definition beside ThroughLine's, so a difference is shown and explained.
- Record one gross-margin check per cutoff, append-only, with a fingerprint.

## Out-of-Scope Responsibilities

- Explaining why margin fell.
- Allocating overhead to service lines.
- Judging staff members; staff cost is measured per service line only.

## Activation Conditions

A partner or an assigned consultant presses **Load and check exports** on an active engagement. Prerequisite: an engagement folder and an approved mapping.

## Inputs

- accepted engagement deliveries (TL-DATA-001 to 003)

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- ledger.sqlite: records, verified months and checks

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-DATA-001 Intake](intake-agent.md), [TL-DATA-002 Client mapping](mapping-agent.md), [TL-DATA-003 Validation and quarantine](validation-agent.md), [TL-ANL-002 KPI monitoring](../analytics/monitoring-agent.md), [TL-CON-007 Methodology templates](../consulting/method-agent.md), [TL-GOV-006](../governance/policies-agent.md) for the internal `margin_risk` comparison over a rebuilt check.
- **Downstream (used by):** [TL-CON-011 Engagement reporting](../consulting/engagement-report-agent.md), [TL-CON-012 Outcome check demonstration](../consulting/outcome-check-agent.md), [TL-CON-013 Engagement scope](../consulting/engagement-scope-agent.md)

## Authorized Tools

- `run_engagement` · state changing · `POST /api/engagements/run` · roles: org_admin, org_consultant
- `verify_engagement_finding` · read only · `GET /api/engagements/verify` · roles: org_admin, org_analyst, org_consultant

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-45-reusable-engagement-analysis](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis)
- [which-records-qualify](../../business/kpi-register.md#which-records-qualify)

## Execution Procedure

1. Take the engagement's run lock.
2. Hand each delivery to intake and validation.
3. Run three backtests in disposable copies.
4. Load accepted deliveries in date order.
5. Record the check for each cutoff and compare the live ledger with the backtests.

## Validation Requirements

Both clients match hand-worked answers typed into `services.HAND` and explained in the [expected results](../../synthetic/services/expected-results.md).

## Backtest Requirements

Three backtests in disposable copies before any live write: empty ledger, today's ledger, repeat with hand-worked answers. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Any disagreement holds the delivery whole. A recorded check that would now come out differently stops the run.

## Recovery Procedure

Send a corrected export and run again. Accepted months are never overwritten.

## Evidence and Audit Trail

`ledger.sqlite`: batches, records, checks with fingerprints and engine versions; triggers refuse edits and deletes.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

The founder approved the gross-margin setting on December 21, 2026. A recorded check is rebuilt with the rule version it was made under.

## Security and Privacy

Fictional exports only. The folder comes from the accounts registry, never from a request. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Four deliveries with three backtests take a few seconds on the tested Mac. Local computing only; no paid services.

## Testing

- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

No invoice mismatch or blank cost is accepted; a steady client shows No action.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.1.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Propose a setting change with the case that needs it; add a mapping per client, never client-specific logic.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Two pinned fictional clients only.
- A change to the gross-margin setting needs a founder decision and a new rule version.
- Overhead is not allocated to service lines.
