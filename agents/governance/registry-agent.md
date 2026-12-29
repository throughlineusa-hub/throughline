# Capability registry and gateway

## Identity

- Agent ID: TL-GOV-002
- Capability ID: TL-GOV-002
- Version: 1.1.0 · interface 1
- Operational stage: Stage 4 — Verification, MCP Packaging & Governed AI Synthesis & Cross-Cutting (capability registry, read-only MCP gateway & offline sandbox MCP adapter)
- Originating build phase: 3.5
- Responsible role: Engineer on duty for architecture
- Status: Operational
- Implementation reference: [`throughline/capabilities.py`](../../throughline/capabilities.py), [`throughline/mcp_sandbox.py`](../../throughline/mcp_sandbox.py), [`agents/registry.json`](../registry.json)
- Last verified: 2026-12-28 by `tests/test_capabilities.py`, `tests/test_mcp_sandbox.py`, and `tests/test_cross_phase.py`
- Business authority: [2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture](../../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture), [2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter](../../business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

As capabilities multiply, people and future tools must find them without reading the code. The registry lists every capability and checks that the list is true, while the offline fictional Sandbox MCP Adapter exercises the [MCP scope requirements](../mcp-scope-requirements.md) safely in-process without opening any live network port.

## Responsibilities

- Keep agents/registry.json authoritative and generate agents/agent-registry.md.
- Check identifiers, specs, references, tests, cycles, permissions and that every route, module and command is registered.
- Offer the local read-only gateway (`capabilities.Gateway`) and offline fictional Sandbox MCP Adapter (`mcp_sandbox.SandboxMCPAdapter`) behind `TL-GOV-006`.

## Out-of-Scope Responsibilities

- Granting permission.
- Opening a live network MCP server or touching real client data.
- Calling state-changing routes.

## Activation Conditions

`python3 -m throughline capabilities check|render`; `python3 -m throughline mcp-sandbox`; documentation check; auto-test; release.

## Inputs

- agents/registry.json
- offline JSON-RPC 2.0 MCP sandbox frames (fictional only)

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- agents/agent-registry.md
- consistency result
- offline sandbox MCP responses and sanitized audit entries

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-GOV-001 Accounts and access control](access-control-agent.md)
- **Downstream (used by):** [TL-GOV-003 Documentation consistency](documentation-agent.md)

## Authorized Tools

- `check_registry` · read only · `CLI capabilities check|render` · roles: local_operator
- `list_capabilities` · read only · `gateway list_capabilities` · roles: org_admin, employee, operator_admin
- `run_mcp_sandbox` · read only · `CLI mcp-sandbox` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture](../../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture)

## Execution Procedure

1. Load the registry.
2. Run every consistency check.
3. Compare the generated table.

## Validation Requirements

tests/test_capabilities.py breaks each check deliberately.

## Backtest Requirements

Read-only; not an automation. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Any problem fails docs, auto-test and release.

## Recovery Procedure

Register the feature or fix the reference; rerender.

## Evidence and Audit Trail

Registry in Git; gateway keeps an in-memory audit of request ids and results without values.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Founder approves any exposure of tools.

## Security and Privacy

Identity fields in a request are refused. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Under a second. Local computing only; no paid services.

## Testing

- [`tests/test_capabilities.py`](../../tests/test_capabilities.py)
- [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py)

## Evaluation Criteria

OK with 0 problems.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 3.5 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- No live MCP server; interface readiness only.
