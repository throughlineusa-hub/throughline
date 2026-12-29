# Finding verification

## Identity

- Agent ID: TL-ANL-004
- Capability ID: TL-ANL-004
- Version: 1.0.0 · interface 1
- Operational stage: Stage 4 — Verification, MCP Packaging & Governed AI Synthesis (Verify this finding replay)
- Originating build phase: 2.5
- Responsible role: Engineer on duty for verification
- Status: Operational
- Implementation reference: [`throughline/verification.py`](../../throughline/verification.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-25-buyer-trust-and-data-integrity](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

A buyer should be able to check any number. Verification rebuilds a result from verified reports and shows the calculation, or holds if anything differs.

## Responsibilities

- Explain weekly, monthly, review and alert-check results.
- Restrict to the person's assigned properties.
- Hold on any mismatch between saved and rebuilt results.

## Out-of-Scope Responsibilities

- Exposing source records.
- Verifying properties the person cannot see.

## Activation Conditions

Verify this finding button; gateway tool `verify_finding`.

## Inputs

- cutoff, scope, view and check key

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- calculation trace or a hold

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-DATA-005 Reporting history](../data/history-agent.md), [TL-ANL-001 Reporting](reporting-agent.md), [TL-ANL-003 Alert management](alert-agent.md)
- **Downstream (used by):** [TL-CON-001 Management reporting](../consulting/management-report-agent.md)

## Authorized Tools

- `verify_finding` · read only · `GET /api/verify` · roles: org_admin, employee

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-25-buyer-trust-and-data-integrity](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity)

## Execution Procedure

1. Confirm the scope is assigned.
2. Load the verified cutoff and check its stamp.
3. Rebuild the value.
4. Return the trace or a hold.

## Validation Requirements

All 108 checks replay; another organization's scope code is refused.

## Backtest Requirements

Read-only; not an automation. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A mismatch returns a hold (409) with guidance, never a number.

## Recovery Procedure

Analyst investigates the saved report and source history.

## Evidence and Audit Trail

The trace names the cutoff, source, calculation, version and counts.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Analyst.

## Security and Privacy

Scoped to the session's properties. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Under a second per check. Local computing only; no paid services.

## Testing

- [`tests/test_trust.py`](../../tests/test_trust.py)
- [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py)

## Evaluation Criteria

Every recorded check replays; mismatches hold.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 2.5 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Never exposes source records.
