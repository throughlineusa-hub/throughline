# Backup and restore

## Identity

- Agent ID: TL-OPS-001
- Capability ID: TL-OPS-001
- Version: 1.1.0 · interface 1
- Operational stage: Stage 7 — Platform Ops, Release & Closeout (verified backup & restore)
- Originating build phase: 2.5
- Responsible role: Engineer on duty for backup
- Status: Operational
- Implementation reference: [`throughline/backup.py`](../../throughline/backup.py), [`throughline/recovery.py`](../../throughline/recovery.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--on-demand-verified-backup](../../business/decision-log.md#2026-12-21--on-demand-verified-backup)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Saved reports and alert history must survive a damaged disk or a mistake. Backup makes verified copies on demand and restores them safely.

## Responsibilities

- Copy outside the project.
- Verify every copy before trusting it.
- Restore only into an empty folder.
- Never copy practice logins.

## Out-of-Scope Responsibilities

- Scheduling or off-site copies.
- Overwriting the live workspace.

## Activation Conditions

`python3 -m throughline backup create --to FOLDER`, `verify`, `restore --into FOLDER`.

## Inputs

- workspace folder

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- verified backup folder

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-DATA-005 Reporting history](../data/history-agent.md), [TL-ANL-003 Alert management](../analytics/alert-agent.md)
- **Downstream (used by):** None registered; results go to people through the workspace.

## Authorized Tools

- `backup` · administrative · `CLI backup create|verify|restore` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--on-demand-verified-backup](../../business/decision-log.md#2026-12-21--on-demand-verified-backup)

## Execution Procedure

1. Snapshot databases consistently.
2. Write a manifest with fingerprints.
3. Verify the copy.
4. Report the location.

## Validation Requirements

Refuse backup before copying while any local intake folder has pending or [restricted material](../governance/policies-agent.md). Resolve intake and remove restricted sources first.

Manifest fingerprints and database integrity checks.

## Backtest Requirements

Not an automation; on demand. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

A copy that fails verification is reported as unusable.

## Recovery Procedure

`python3 -m throughline.recovery` rehearses damage and restore on a disposable firm.

## Evidence and Audit Trail

Manifest in the backup folder.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Founder decides any schedule.

## Security and Privacy

No logins or accounts file in copies. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Seconds. Local computing only; no paid services.

## Testing

- [`tests/test_backup.py`](../../tests/test_backup.py)
- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

Restored copy matches; damaged copy refused.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.1.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 2.5 backlog.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- No schedule or off-site copy.
