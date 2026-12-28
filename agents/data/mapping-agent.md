# Client mapping

## Identity

- Agent ID: TL-DATA-002
- Capability ID: TL-DATA-002
- Version: 1.1.0 · interface 1
- Operational stage: Stage 1 — Data Intake, Screening & Organization (client field mapping)
- Originating build phase: 3
- Responsible role: Engineer on duty for client mappings
- Status: Operational
- Implementation reference: [`throughline/messy.py`](../../throughline/messy.py), [`throughline/xlsx.py`](../../throughline/xlsx.py), [`synthetic/mappings/FICTIONAL.json`](../../synthetic/mappings/FICTIONAL.json)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration](../../business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Each client names columns differently. Mapping translates one client's layout into ThroughLine's shared business fields so that every later step uses the same definitions.

## Responsibilities

- Read CSV and XLSX (standard library only) including messy headers, extra columns and reordered fields.
- Apply the organization's mapping file: column names, value codes and date formats.
- Refuse a mapping that contains business rules (thresholds, margins, targets, minimum groups).

## Out-of-Scope Responsibilities

- Filling a blank with zero or a default.
- Deciding whether a delivery is acceptable (TL-DATA-003).
- Changing shared definitions to fit one client.

## Activation Conditions

Called by TL-DATA-001 for each file in a delivery.

## Inputs

- one export file
- the organization's approved mapping

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- rows in shared business fields

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** None; this is an entry point.
- **Downstream (used by):** [TL-DATA-001 Intake](intake-agent.md), [TL-DATA-003 Validation and quarantine](validation-agent.md), [TL-DATA-006 Services engagement records](services-ledger-agent.md)

## Authorized Tools

- `translate_export` · read only · `python intake.translate` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration](../../business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration)

## Execution Procedure

1. Load and check the mapping (`check_mapping`).
2. Read the file by type.
3. Rename columns and translate codes.
4. Return rows in shared fields, with blanks kept as blanks.

## Validation Requirements

Mapping keys must be known; business keys are refused. Unknown required columns produce a held reason, not an error that stops other organizations.

## Backtest Requirements

Not an automation; exercised by every intake backtest. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A file that cannot be read is reported to TL-DATA-003 as unreadable, with the file name.

## Recovery Procedure

Fix the mapping or the export and rerun; nothing was stored.

## Evidence and Audit Trail

The mapping file is versioned in Git. The translated rows are not stored separately; the decision record names the mapping used.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

An analyst agrees each new client mapping with the client before use.

## Security and Privacy

Mappings hold column names only, never client records. One mapping per organization. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Linear in rows; bounded by intake limits. Local computing only; no paid services.

## Testing

- [`tests/test_intake.py`](../../tests/test_intake.py)
- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

The three messy fictional exports translate to the same rows as the clean layout.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.1.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Add a mapping per client; never add logic. Record recurring layout problems in the Phase 3 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Three fictional mappings exist: one property firm and two services clients.
