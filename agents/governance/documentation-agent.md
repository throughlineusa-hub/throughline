# Documentation consistency

## Identity

- Agent ID: TL-GOV-003
- Capability ID: TL-GOV-003
- Version: 1.0.0 · interface 1
- Operational stage: Stage 7 — Platform Ops, Release & Closeout (cross-cutting ISM documentation consistency)
- Originating build phase: Platform foundation (before Phase 1)
- Responsible role: Engineer on duty for documentation
- Status: Operational
- Implementation reference: [`scripts/check_docs.py`](../../scripts/check_docs.py), [`scripts/pdf.sh`](../../scripts/pdf.sh)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-20--verify-every-markdown-file](../../business/decision-log.md#2026-12-20--verify-every-markdown-file), [verify.md](../../verify.md)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

Documents that contradict each other or the code mislead the founder and clients. The documentation check keeps every Markdown file linked and shared facts aligned.

## Responsibilities

- Check every link and inventory.
- Check pinned facts.
- Check all ten publications including the [client introduction](../../business/decision-log.md#2026-12-23--client-introduction): fictional figures, purchased versus requested work, no public fees, discovery invitation, IT draft status and internal cost arithmetic. The [health center page](../../business/decision-log.md#2026-12-25--family-health-center-of-worcester-page) carries no figures and its own invitation. A reviewer checks claims and routing separately.
- Run the capability registry check.
- Check the PDFs.

## Out-of-Scope Responsibilities

- Judging meaning; that is the reviewer's job.

## Activation Conditions

`python3 scripts/check_docs.py`, auto-test and release.

## Inputs

- project Markdown

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- OK or a list of problems

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-GOV-002 Capability registry and gateway](registry-agent.md)
- **Downstream (used by):** [TL-OPS-003 Release](../operations/release-agent.md)

## Authorized Tools

- `check_docs` · read only · `CLI python3 scripts/check_docs.py` · roles: local_operator

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-20--verify-every-markdown-file](../../business/decision-log.md#2026-12-20--verify-every-markdown-file)
- [verify.md](../../verify.md)

## Execution Procedure

1. Find all Markdown.
2. Check links and tokens.
3. Run registry check.
4. Report.

## Validation Requirements

Deliberately broken links are reported.

## Backtest Requirements

Read-only. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Fails release.

## Recovery Procedure

Fix the document.

## Evidence and Audit Trail

Check output in reports.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

Founder resolves conflicting sources.

## Security and Privacy

No client content in documents. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

Under a second. Local computing only; no paid services.

## Testing

- [`tests/test_release.py`](../../tests/test_release.py)

## Evaluation Criteria

OK.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.0.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Add tokens for new shared facts.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Checks facts it knows about; it cannot judge meaning.
