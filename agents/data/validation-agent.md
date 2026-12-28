# Validation and quarantine

## Identity

- Agent ID: TL-DATA-003
- Capability ID: TL-DATA-003
- Version: 1.0.0 · interface 1
- Operational stage: Stage 1 — Data Intake, Screening & Organization (validation, policy screening & quarantine)
- Originating build phase: 3
- Responsible role: Engineer on duty for data quality
- Status: Operational
- Implementation reference: [`throughline/intake.py`](../../throughline/intake.py), [`throughline/database.py`](../../throughline/database.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-3-intake-limits](../../business/decision-log.md#2026-12-21--phase-3-intake-limits), [which-records-qualify](../../business/kpi-register.md#which-records-qualify)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

A report built on an incomplete or contradictory delivery would mislead a client. Validation accepts or holds each delivery whole, in plain language, before anything loads.

## Responsibilities

- Check required fields, types, duplicates, control totals and the reporting cutoff.
- Apply the approved limits: size, freshness (7 days), date order and resubmissions.
- Write the reason and the fix for every hold.

## Out-of-Scope Responsibilities

- Partially accepting a delivery.
- Turning a blank or unknown value into zero.
- Changing a limit (founder decision only).

## Activation Conditions

Called by TL-DATA-001 for every new delivery.

## Inputs

- translated rows
- approved intake limits

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- accepted or held decision
- WHY-HELD.md in intake/quarantine

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-DATA-002 Client mapping](mapping-agent.md) and [TL-GOV-006 Intake screening](../governance/policies-agent.md). Screen decoded fields and metadata before selecting mapped columns.
- **Downstream (used by):** [TL-DATA-001 Intake](intake-agent.md), [TL-ORC-001 Run orchestration](../orchestration/workflow-orchestrator.md), [TL-DATA-006 Services engagement records](services-ledger-agent.md)

## Authorized Tools

- `validate_delivery` · read only · `python intake.validate` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-3-intake-limits](../../business/decision-log.md#2026-12-21--phase-3-intake-limits)
- [which-records-qualify](../../business/kpi-register.md#which-records-qualify)

## Execution Procedure

1. Check structure and required fields.
2. Reconcile against control totals.
3. Apply the four intake limits.
4. Return accepted, or held with reasons and fixes.

## Validation Requirements

Each limit has a broken-case test; the plain-language reason is tested for each.

## Backtest Requirements

Runs inside TL-ORC-001. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Any doubt holds the whole delivery. Held deliveries never reach reporting.

## Recovery Procedure

A corrected export is a new delivery and is checked again from the start.

## Evidence and Audit Trail

Decision and reasons in `intake.sqlite`; `WHY-HELD.md` in quarantine.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Organization admin fixes held deliveries. A resubmission that changes an accepted week is held for ThroughLine review.

## Security and Privacy

Reasons name fields and counts, never record contents. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

About 0.3 s for three fictional deliveries. Local computing only; no paid services.

## Testing

- [`tests/test_intake.py`](../../tests/test_intake.py)
- [`tests/test_backend.py`](../../tests/test_backend.py)

## Evaluation Criteria

All broken cases held with the right reason; all clean cases accepted; no blank becomes zero.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Propose new checks to the founder with the case that needs them.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Limits apply to the fictional exercise until a client decision.
