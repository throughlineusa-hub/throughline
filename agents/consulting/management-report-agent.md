# Management reporting

## Identity

- Agent ID: TL-CON-001
- Capability ID: TL-CON-001
- Version: 1.1.0 · interface 1
- Operational stage: Stage 5 — Briefing Assembly, Human Review & Controlled Release (versioned management reports)
- Originating build phase: 4
- Responsible role: Engineer on duty for management reporting
- Status: Operational
- Implementation reference: [`throughline/reports.py`](../../throughline/reports.py)
- Last verified: 2026-12-21 by the unit tests, auto-test and release check
- Business authority: [2026-12-21--phase-4-management-reporting-and-analyst-review](../../business/decision-log.md#2026-12-21--phase-4-management-reporting-and-analyst-review), [what-clients-receive](../../business/product-overview.md#what-clients-receive)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an AI subagent and grants no permission.

## Mission

A manager needs a short report they can trust. Management reporting arranges what Phase 1 verified and Phase 2 recorded into a versioned report for an analyst to review; it calculates nothing new.

## Responsibilities

- Build sections A to G (identification, summary, performance overview, findings, data quality, considerations, evidence) from verified dated reports and recorded monitoring evidence.
- Classify findings only by mapping existing monitoring outcomes: alert → Attention required; held, missing or withheld → Insufficient information; quiet → No action indicated.
- Show counts with rates, percentage points apart from relative change, and unknown as unknown.
- Run three backtests before writing; keep every version; never add a duplicate version for the same inputs.
- Record machine generation time and human minutes per version and activity, never per person.

## Out-of-Scope Responsibilities

- Calculating a KPI or setting a target or margin.
- Stating a cause or recommending a business decision.
- Releasing a report to a client (an analyst approves; release is a separate step).

## Activation Conditions

Organization admin presses Generate draft in the Reports tab (POST /api/reports). On demand only; no schedule.

## Inputs

- verified dated reports (TL-DATA-005)
- recorded monitoring checks and evidence (TL-ANL-002, TL-ANL-003)

All inputs are fictional. Unknown or blank values stay unknown.

## Outputs

- reports.sqlite: versions, review history, effort minutes

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-ANL-004 Finding verification](../analytics/verification-agent.md), [TL-ANL-003 Alert management](../analytics/alert-agent.md), [TL-ANL-001 Reporting](../analytics/reporting-agent.md)
- **Downstream (used by):** [TL-CON-002 Investigation questions](recommendation-agent.md), [TL-CON-003 Decision tracking](decision-agent.md), [TL-CON-006 Report review and approval](report-review-agent.md), [TL-GOV-005 Corrections and disclosure incidents](../governance/corrections-agent.md), [TL-CON-008 Decision briefing](briefing-agent.md), [TL-CON-010 Recommendation records](recommendation-record-agent.md), [TL-CON-011 Engagement reporting](engagement-report-agent.md)

## Authorized Tools

- `list_reports` · read only · `GET /api/reports` · roles: org_admin, org_analyst, org_consultant
- `report_detail` · read only · `GET /api/reports/detail` · roles: org_admin, org_analyst, org_consultant
- `generate_draft` · state changing · `POST /api/reports` · roles: org_admin, org_consultant
- `record_effort` · state changing · `POST /api/reports/effort` · roles: org_admin, org_analyst, org_consultant

## Prohibited Tools and Actions

- Any route, file or database outside the operations above; raw SQL from a request; shell commands from a request.
- Source credentials, cloud AI, outbound messages or network calls.
- Expanding another capability's permissions or acting outside the initiating person's authorization.

## Permissions

The roles listed with each operation above, enforced on the server for every request ([access control](../governance/access-control-agent.md)). The registry documents permissions; it never grants them.

## Business Rules

- [2026-12-21--phase-4-management-reporting-and-analyst-review](../../business/decision-log.md#2026-12-21--phase-4-management-reporting-and-analyst-review)
- [what-clients-receive](../../business/product-overview.md#what-clients-receive)

## Execution Procedure

1. Take the organization's reporting lock (shared with TL-ORC-001).
2. Backtest 1: build in a copy with no report history and compare with the independent answers.
3. Backtest 2: build in a copy of today's reports and confirm earlier versions and decisions are unchanged.
4. Backtest 3: repeat and confirm no duplicate version.
5. Build live; it must equal the backtested content; save a new version only if the content changed.

## Validation Requirements

`reports.quality` rebuilds the report from current sources and compares every number, count, change, evidence reference and classification; it also refuses another organization, an out-of-scope property, an unsupported template and causal wording. Twelve deliberately broken cases in tests/test_reports.py.

## Backtest Requirements

Three backtests in disposable copies (empty history, today's reports, repeat) before any live write; the live result must equal them. See the [automation backtest rule](../../automation-rule.md).

## Failure Handling

Any backtest or quality failure writes nothing, records the attempt and says what to fix. Earlier reports and approvals are unchanged.

## Recovery Procedure

Fix the cause (usually rerun monitoring or restore from a verified backup), then generate again. Generation is idempotent.

## Evidence and Audit Trail

reports.sqlite keeps each version's content, fingerprint, inputs, template and generation time; attempts are logged.

## Communication Protocol

Exchanges structured requests and results with its dependencies only, as defined in [agent communication](../agent-communication.md). Identity and organization come from the signed-in session, never from the request.

## Human Oversight

The organization's analyst reviews and approves (TL-CON-006). The founder approves any new classification or threshold.

## Security and Privacy

Server checks organization and scope on every call; employees and operators have no access. Fictional data only. Fictional data only; no client records, passwords or keys.

## Performance and Cost Limits

About 1.5 s per generation including three backtests for the fictional firm. Local computing only; no paid services.

## Testing

- [`tests/test_reports.py`](../../tests/test_reports.py)
- [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py)
- [`tests/test_engagements.py`](../../tests/test_engagements.py)

## Evaluation Criteria

Same inputs give the same fingerprint; the 2026-10-05 report shows 1 attention, 4 insufficient, 31 no action, with R01 at 32 of 75 open.

## MCP Readiness

Documented, not exposed. Gateway tools that reach this capability are listed in the [registry](../agent-registry.md); all are read-only and act as the signed-in person. See [MCP readiness](../mcp-readiness.md).

## Versioning and Compatibility

Version 1.1.0, interface 1. A change that alters recorded output raises the relevant engine or report version so earlier evidence keeps its own; dependents listed above are re-tested by the cross-phase suite before release. See the [lifecycle](../agent-lifecycle.md).

## Continuous Improvement

Phase 4 backlog in docs/phase-4/README.md.

## Retirement Procedure

Before removal: list dependents above, preserve historical evidence and its version, provide a replacement or a manual fallback, update the registry and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Arranges existing results only; calculates no new KPI and sets no target.
- Classification maps existing monitoring outcomes. Favorable change and target status are shown beside the findings (TL-CON-009), never as a finding class.
