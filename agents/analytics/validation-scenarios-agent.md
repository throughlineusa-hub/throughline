# Independent validation

## Identity

- Agent ID: TL-ANL-005
- Capability ID: TL-ANL-005
- Version: 1.0.0 · interface 1
- Operational stage: Stage 3 — Signal Detection, Risk Scoring & Predictive Discovery (independent scenario validation)
- Originating build phase: 2.5
- Responsible role: Engineer on duty for independent validation
- Status: Operational
- Implementation reference: [`throughline/validation.py`](../../throughline/validation.py), [`throughline/benchmark.py`](../../throughline/benchmark.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-25-buyer-trust-and-data-integrity](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Tests written from the code can share the code's mistakes. Independent validation compares engines with answers worked out by hand and with named business scenarios.

## Responsibilities

- Keep typed hand answers separate from the engine.
- Report agreement, misses, false alarms and rule limitations.
- Report limitations to the founder instead of changing rules.

## Out-of-Scope Responsibilities

- Tuning rules to pass.
- Copying expected values from engine output.

## Activation Conditions

`python3 -m throughline.validation`; the auto-test.

## Inputs

- fictional scenarios with typed hand answers

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- agreement totals and rule limitations

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-ANL-002 KPI monitoring](monitoring-agent.md)
- **Downstream (used by):** None registered; results go to people through the workspace.

## Authorized Tools

- `run_validation` · read only · `CLI python3 -m throughline.validation` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-25-buyer-trust-and-data-integrity](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity)

## Execution Procedure

1. Build the fictional example.
2. Compare 40 calculations.
3. Run 54 mechanics cases and 31 named scenarios.
4. Print totals and any limitation.

## Validation Requirements

Totals are pinned in tests/test_trust.py.

## Backtest Requirements

Read-only; runs in the auto-test. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A disagreement fails the auto-test and release.

## Recovery Procedure

Investigate; a rule change needs a founder decision.

## Evidence and Audit Trail

Printed totals in the auto-test report.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Founder decides each rule limitation.

## Security and Privacy

Fictional only. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Under a second. Local computing only; no paid services.

## Testing

- [`tests/test_trust.py`](../../tests/test_trust.py)

## Evaluation Criteria

31 of 31 agree; 0 limitations open.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Add a must-stay-quiet case with every rule change.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Fictional cases only.
