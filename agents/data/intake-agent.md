# Intake

## Identity

- Agent ID: TL-DATA-001
- Capability ID: TL-DATA-001
- Version: 1.0.0 · interface 1
- Operational stage: Stage 1 — Data Intake, Screening & Organization (first execution step)
- Originating build phase: 3
- Responsible role: Engineer on duty for intake
- Status: Operational
- Implementation reference: [`throughline/intake.py`](../../throughline/intake.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration](../../business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration), [2026-12-21--phase-3-intake-limits](../../business/decision-log.md#2026-12-21--phase-3-intake-limits)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

A client sends exports in whatever shape its systems produce. Intake makes sure each delivery is found, recorded exactly once and handed on whole, so nothing is half-loaded or loaded twice.

## Responsibilities

- Watch only the organization's own `intake/incoming` folder.
- Fingerprint every delivery (SHA-256 of its files) and record it once in `intake.sqlite`.
- Stage an accepted delivery and write it to `inbox/<cutoff>`. For a [restricted delivery](../governance/policies-agent.md), write only a sanitized `WHY-HELD.md` to `intake/quarantine/` and leave the source for removal. Move other held deliveries to quarantine with their note.
- Record processing time by step, never by person.

## Out-of-Scope Responsibilities

- Deciding business rules or thresholds (that is the mapping's client file and the founder's decisions).
- Reading files outside the organization's folder or a path sent in a request.
- Connecting to a client system or importer API.

## Activation Conditions

Started by TL-ORC-001 (Runs button or `python3 -m throughline run`); `intake prepare` places practice exports for the fictional firm. Prerequisite: the organization has an approved mapping.

## Inputs

- CSV or XLSX exports in <org>/intake/incoming

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- intake.sqlite delivery records
- staged delivery folder

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-DATA-002 Client mapping](mapping-agent.md), [TL-DATA-003 Validation and quarantine](validation-agent.md)
- **Downstream (used by):** [TL-ORC-001 Run orchestration](../orchestration/workflow-orchestrator.md), [TL-DATA-006 Services engagement records](services-ledger-agent.md)

## Authorized Tools

- `prepare_practice_exports` · state changing · `CLI intake prepare` · roles: local_operator
- `delivery_status` · read only · `CLI intake status` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration](../../business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration)
- [2026-12-21--phase-3-intake-limits](../../business/decision-log.md#2026-12-21--phase-3-intake-limits)

## Execution Procedure

1. Take the run lock from TL-ORC-001.
2. List new files in `incoming`; group them by cutoff.
3. Fingerprint; re-screen even a repeat under the current policy. A restricted retry stays held.
4. Hand each delivery to TL-DATA-002 then TL-DATA-003.
5. Accepted: stage, then write to the inbox in date order. Held: quarantine with reasons and fixes.
6. Return counts of new, duplicate and held deliveries.

## Validation Requirements

Fingerprint uniqueness is enforced by the database. A staged delivery is re-read and compared before it moves to the inbox.

## Backtest Requirements

Runs inside TL-ORC-001, after validation and before any load. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A crash mid-delivery leaves it staged, not half in the inbox; the next run resumes from the recorded stage. Unknown files are held, never guessed.

## Recovery Procedure

Rerun. Idempotent: duplicates are recognized by fingerprint. A held delivery is fixed by sending a corrected export, never by editing the held copy.

## Evidence and Audit Trail

Delivery fingerprint, cutoff, file names, decision, reasons and timestamps in `intake.sqlite`; `WHY-HELD.md` beside held files.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

The organization admin reads held reasons and sends a corrected export. Changing an intake limit needs a founder decision.

## Security and Privacy

Fictional exports only. No paths from requests. The folder is resolved inside the organization's own data root. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Three fictional deliveries validate in about 0.3 s. Limits: 50 MB and 1,000,000 rows per export. Local computing only; no paid services.

## Testing

- [`tests/test_intake.py`](../../tests/test_intake.py)
- [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py)

## Evaluation Criteria

Every accepted delivery appears once in the inbox; every held one names a reason and a fix; a repeat run adds nothing.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Track held reasons by type in the Phase 3 backlog; propose limit changes to the founder with evidence.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Local folder only; no upload or importer API.
