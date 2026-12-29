# Decision tracking (Proposed)

## Identity

- Agent ID: TL-CON-003
- Capability ID: TL-CON-003
- Version: 1.0.0 · interface 1
- Operational stage: Stage 6 — Decisions, Outcomes & Continuous Learning (decision tracking feeding the self-learning loop)
- Originating build phase: 5
- Responsible role: To be assigned when approved
- Status: Proposed (specification only; nothing is built or exposed)
- Implementation reference: None (proposed)
- Last verified: 2026-12-21 (specification review only)
- Business authority: [2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture](../../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture), [what-clients-receive](../../business/product-overview.md#what-clients-receive), [what-to-measure](../../business/pricing.md#what-to-measure)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Decisions are forgotten without a record—and without recorded decisions, ThroughLine cannot learn which findings and early warnings actually drove useful action. In **Stage 6 (Decisions, Outcomes & Continuous Learning)**, decision tracking records the client's decision, owner, baseline, expected effect (hypothesis), and review date, feeding both `TL-CON-004` outcome checks and the always-on Calibration Ledger (`TL-ANL-008`, fictional Tier 1 prototype operational).

## Responsibilities

- Store the decision in the client's approved workspace.
- Preserve the Stage 2 (Phase 1) baseline, Stage 3 (Phase 2) alert or predictive signal, and Stage 5 approved report fingerprint that prompted it.
- Feed structured decision records forward into Stage 6 outcome measurement (`TL-CON-004`) and continuous learning calibration (`TL-ANL-008`, fictional Tier 1 prototype operational) while keeping high-impact bottom-line choices strictly human-owned.

## Out-of-Scope Responsibilities

- Publishing to clients.
- Using AI for decisions about individual tenants, owners or employees.
- Calculating numbers itself; it must consume verified results.

## Activation Conditions

Not active. Needs a founder decision, an implementation, its own three backtests and a live check.

## Inputs

- see spec

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- see spec

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-CON-001 Management reporting](management-report-agent.md)
- **Downstream (used by):** [TL-CON-004 Outcome measurement](outcome-agent.md)

## Authorized Tools

- `proposed` · human approval · `none yet` · roles: org_admin

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture](../../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture)
- [what-clients-receive](../../business/product-overview.md#what-clients-receive)
- [what-to-measure](../../business/pricing.md#what-to-measure)

## Execution Procedure

1. Not defined until approved. Expected shape: read verified results through registered interfaces, draft, hold for analyst review.

## Validation Requirements

To be defined with the build; must include cross-phase tests that preserve baselines.

## Backtest Requirements

Required before it can be turned on. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Must stop and state missing evidence.

## Recovery Procedure

To be defined.

## Evidence and Audit Trail

Must preserve the original report, decision and baseline unchanged.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Analyst approves every output; client owns decisions.

## Security and Privacy

Client's approved workspace only. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

To be measured against manual work on the same evidence. Local computing only; no paid services.

## Testing

- None yet. Required before it can be turned on: unit, cross-phase, a deliberately broken case and a live check.

## Evaluation Criteria

To be defined with the founder.

## MCP Readiness

Not exposed. A proposed capability gets MCP tools only after it is built and a founder decision approves exposure.

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase backlog when approved.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Proposed; nothing built.
