# ThroughLine | Phase 4 management reporting and analyst review (Operational Stage 5)

**Version:** 1.1 · **Revision date:** December 28, 2026 · **Status:** Built and tested with fictional data; local prototype, not production-certified · **Authority:** [Phase 4 decision](../../business/decision-log.md#2026-12-21--phase-4-management-reporting-and-analyst-review), [Operational Stage 0-7 decision](../../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), [agent rule](../../agent-rule.md), and [automation backtest rule](../../automation-rule.md)

**Operational role ([Stages 0–7](../../agents/agent-lifecycle.md#operational-lifecycle-stages-07-how-throughline-runs-and-learns-from-itself)):** Build Phase 4 sits at **Stage 5 — Briefing Assembly, Human Review & Controlled Release**, immediately after Stage 4 verification/synthesis and immediately before Stage 6 Decisions, Outcomes & Continuous Learning. Why this stage sits here: management reports arrange already-verified findings without computing new numbers, enforce two-person analyst approval before release, and lock immutable fingerprints so Stage 6 outcome checks and the Calibration Ledger (`TL-ANL-008`, fictional Tier 1 prototype operational) always know exactly what was presented to the client.

**Decision this serves:** Can ThroughLine turn verified results and monitoring evidence into a management report that a manager can read in minutes, an analyst can check line by line, and nobody can change silently after approval?

**New terms.** A **management report** is a versioned document arranged from results ThroughLine already verified; it calculates nothing new. A **version** is one saved, fingerprinted copy; a correction makes a new version and leaves the old one intact. A **percentage point** is the plain difference between two rates (80% to 85% is +5 points); **relative change** divides that by the starting rate (+6.25%). An **analyst** is an organization member who reviews and approves reports but cannot manage members or run intake.

## What was built

| Requirement | Evidence |
|---|---|
| Authorization recorded before the work | [Decision log](../../business/decision-log.md#2026-12-21--phase-4-management-reporting-and-analyst-review) |
| Reports center in the workspace | **Reports** tab: Generate report, Report history, management summary, findings by class, performance overview with chart, data quality, considerations, review history, review and approval, effort minutes, Print |
| Deterministic generation, sections A to G | [`reports.py`](../../throughline/reports.py) `build`: identification with versions, summary (no health score), performance with counts and both kinds of change, findings with evidence, data quality, considerations, limitations |
| Findings classification with no new policy | Alert → Attention required; held, missing or withheld → Insufficient information; quiet → No action indicated (founder confirmed). Favorable change waits for the margin the founder will set |
| Analyst recommendations | Free text by analysts only, visible to the admin and analysts only, append-only and stored beside the report so its fingerprint never changes |
| Investigation guidance, never a cause | Ten fields for every Attention required finding, copied from the hypotheses and steps already recorded with the monitoring rule ([TL-CON-002](../../agents/consulting/recommendation-agent.md)) |
| Analyst review workflow | [TL-CON-006](../../agents/consulting/report-review-agent.md): seven states, append-only history, approval refused on stale evidence, admin cannot approve |
| Analyst role, operators still excluded | Accounts database version 2 (users table rebuilt to allow `analyst`; tested on a version 1 database); fictional `org1.analyst` |
| Approved reports never change silently | Database triggers refuse edits and deletes; every read checks the saved fingerprint |
| Three backtests inside the shared run lock | Empty history, today's reports, repeat. One reporting task per organization at a time, shared with the Phase 3 orchestrator. No way to skip them |
| Twelve deliberately broken scenarios | [`tests/test_reports.py`](../../tests/test_reports.py) `test_broken_01` to `test_broken_12` |
| Cross-phase rows | [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py) `Phase4`: 1→4, 2→4, 2.5→4, 3→4, 3.5→4, 4→recovery, 4→5 |
| Backup covers reports | [`backup.py`](../../throughline/backup.py) copies `reports.sqlite`; a restored copy keeps each version's fingerprint |
| Gateway tools (documented, not exposed) | `list_management_reports`, `get_management_summary`, `get_report_findings`, `get_report_evidence`, `get_historical_comparison`, `get_report_quality`, `get_investigation_questions`, `get_report_versions` in the [registry](../../agents/agent-registry.md) |
| Live auto-test check | **Server: management reports by role** (read-only, so it never writes into the workspace people use) |

### How the twelve broken cases are caught

Each case edits a saved report and asks `reports.quality` whether it still matches its sources. All twelve are refused; the intact report passes.

| # | Broken on purpose | What catches it |
|---:|---|---|
| 1 | A rate changed | Rebuild from the verified report |
| 2 | A count changed | Rebuild |
| 3 | An unknown shown as zero | Rebuild; unknown stays unknown |
| 4 | Evidence reference removed | Evidence comparison |
| 5 | Evidence fingerprint stale | Evidence comparison |
| 6 | A finding listed twice | Duplicate check |
| 7 | A finding dropped | Completeness check |
| 8 | A finding reclassified | Classification comparison |
| 9 | A causal claim added ("because of") | Wording check |
| 10 | A property outside the person's scope | Scope check |
| 11 | Another organization | Organization check |
| 12 | An unsupported template version | Template check |

## Phase 3.5 reconciliation

| Phase 3.5 item | Phase 4 result |
|---|---|
| TL-CON-001 and TL-CON-002 proposed | Now operational, with tests, backtests and specifications; TL-CON-006 added for review. TL-CON-003 to 005 stay proposed |
| Gateway listed reads for Phases 1 to 3 | Eight report tools added; still read-only and not exposed |
| No human review time recorded | Reports record preparation, review and correction minutes per version and activity |
| Only one fictional client mapping | Unchanged in Phase 4; [Phase 4.5](../phase-4.5/README.md) added two |
| Agile and discovery-to-backlog not explicit | [Sprint plan](#dual-track-sprint-plan) and [discovery materials](discovery-and-feedback.md) below |

## Check it yourself

1. Sign in as `org1.admin`, open **Reports**, choose the 2026-10-05 cutoff and press **Generate draft**. Expect 1 Attention required (R01 first-visit wait, 32 of 75 open against 22 of 67), 4 Insufficient information and 31 No action indicated.
2. Press **Generate draft** again. The message says no new version was made.
3. Press **Send for review**. Then sign in as `org1.analyst`: **Start review**, **Mark verified**, **Approve**. Try **Request corrections** with no note and read the refusal.
4. Open **Verify this finding** on the R01 finding and see the same figures.
5. Sign in as `org1.rentals` or `operator`: there is no Reports tab, and `/api/reports` refuses.
6. Run `python3 -m unittest tests.test_reports` and read twelve `test_broken_` cases pass.

## Efficiency measurements

Machine time and human time are recorded separately and never per person. In the fictional run, one generation with three backtests took about 1.5 seconds on the tested Mac. Human preparation, review and correction minutes start empty. Compare with a manual report built from the same evidence before assessing [delivery economics](../../business/pricing.md#what-to-measure).

## Readiness

| Area | Assessment |
|---|---|
| Fictional demonstration | Ready: generation, review, approval, verification and backup work end to end |
| Founder decisions open | None from Phase 4. The margin was approved for occupancy and rent collection in [Phase 4.5](../phase-4.5/README.md), which lists its own open questions |
| Pilot with a real firm | Not ready: needs approved data use, a client mapping, real analyst accounts and a security review ([risk register](../phase-2.5/risk-register.md)) |
| Phase 5 | Contracts and tests ready; implementation not started |

## Dual-track sprint plan

Use the [customer validation plan](../../business/validation-plan.md#weekly-capacity) for Richard and Lloyd’s 30 combined weekly hours. It supersedes the earlier split. These exercises contribute to that plan; they are not additional quotas.

| Sprint | Discovery | Delivery | Done when |
|---|---|---|---|
| 1 | Walk two consulting or professional services firms through a [fictional review](../phase-4.5/demo-walkthrough.md) | Assess [feedback](discovery-and-feedback.md) and agree priorities | Two feedback forms recorded; decisions logged |
| 2 | Time a manual report on the same fictional evidence | Record review and correction minutes in the workspace | Machine and human time compared on equal evidence |
| 3 | Test whether managers act on Insufficient information items | Phase 5 decision record design review | Founder authorizes or defers Phase 5 |

## Phase 5 plan (not started)

**Operational Stage 6 (Decisions, Outcomes & Continuous Learning).** Phase 5 closes ThroughLine's self-learning feedback loop by connecting management decisions, later actual outcomes, and continuous forecast calibration back to Stage 5 (Phase 4) reports and Stage 3 detection. The [COO interview](../../business/brief.md#current-discovery-interviews) satisfies the interview prerequisite only. Phase 4.5 has a separate fictional engagement outcome check. Stage 6 / Phase 5 implementation is not started and needs a separate founder decision.

**Contract already tested.** A decision references an approved report by report id, version, fingerprint and finding id. The cross-phase test shows a later generation adds no version and the approved report, its fingerprint and the finding stay unchanged.

| # | User story | Acceptance |
|---:|---|---|
| 1 | As an organization admin, I record the decision taken on an approved finding, with owner, baseline, expected effect and review date | The decision links to the report version; the report is unchanged |
| 2 | As an analyst, I see decisions due for review | List filtered to the organization; employees see their properties only |
| 3 | As an analyst, I compare a later verified result with the preserved baseline | Uses existing verified reports; states that before-and-after cannot establish cause |
| 4 | As an admin, I close a decision with the actual outcome | Append-only; closing does not claim improvement |
| 5 | As the founder, I see delivery time and cost per report against pricing assumptions | Setup and recurring costs separate; estimates labeled |
| 6 | As an analyst, I review always-on Calibration Ledger scores and backtested rule/model upgrade proposals (`TL-ANL-008`, fictional Tier 1 prototype operational; live workspace UI proposed) | Calibration continuously grades prior forecasts against newly verified records; rule/model promotions require explicit human approval and never alter history |

Stage 6 / Phase 5 dependencies: [TL-CON-003](../../agents/consulting/decision-agent.md) decision tracking, [TL-CON-004](../../agents/consulting/outcome-agent.md) outcome measurement, [TL-CON-005](../../agents/consulting/roi-agent.md) value tracking, [TL-ANL-008](../../agents/analytics/continuous-learning-agent.md) Continuous Learning Engine, and [TL-GOV-007](../../agents/governance/learning-review-center-agent.md) Internal Learning Review Center are operational today on fictional local data in the [registry](../../agents/agent-registry.md) (with all 14 Intelligence Scorecard KPIs kept proposed/inactive until interview validation).

## Permanent backlog

| # | Item | Type | Next step |
|---:|---|---|---|
| 1 | Favorable change | Policy | Done in [Phase 4.5](../phase-4.5/README.md#5-direction-and-target-status-kept-apart) for occupancy and rent collection, shown beside the findings; other measures wait for a margin |
| 2 | Analyst recommendations are not checked for causal wording | Known limitation | They are labeled as judgment, not findings; revisit before client release |
| 3 | Reports are generated only on demand | By design | Keep unless a founder decision approves a schedule |
| 4 | Print view uses the browser's print to PDF | Known limitation | A dedicated renderer if a client needs one |
| 5 | Release to a client channel is outside the workspace | By design | Pilot uses the firm's existing portals |

## Tested environment

macOS 26.2 on arm64 (Apple silicon), Python 3.12.7, SQLite 3.45.3, the built-in browser of the Claude desktop app. No other environment was tested in Phase 4.
