# ThroughLine | Phase 2 engineering lifecycle and backlog (Operational Stage 3)

**Version:** 1.1 · **Revision date:** December 28, 2026 · **Status:** Permanent engineering backlog, fictional prototype · **Authority:** [Phase 3.5 decision](../../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture), [Operational Stage 0-7 decision](../../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), and [agent rule](../../agent-rule.md)

Build Phase 2 delivered fictional KPI monitoring and alert management on December 21, 2026. In the [Operational Stage 0–7 Lifecycle](../../agents/agent-lifecycle.md), it anchors **Stage 3 — Signal Detection, Risk Scoring & Predictive Discovery** (alongside `TL-GOV-006` `σ`/ERM risk scoring and the fictional Tier 1 `TL-ANL-008` predictive scanners). Its permanent responsibility is **monitoring accuracy, alert quality, and detection effectiveness**. Capabilities: [KPI monitoring](../../agents/analytics/monitoring-agent.md) (TL-ANL-002) and [alert management](../../agents/analytics/alert-agent.md) (TL-ANL-003), checked by [independent validation](../../agents/analytics/validation-scenarios-agent.md) (TL-ANL-005).

## Lifecycle assessment (December 21, 2026)

| Responsibility | Evidence today | Status |
|---|---|---|
| Monitoring accuracy | 54 mechanics cases: 0 false alarms, 0 misses | Holds |
| Detection coverage | 31 named business scenarios in 14 categories, all agree with hand answers | Holds |
| False positives and negatives | 0 and 0 on named scenarios; two must-stay-quiet cases added with the last rule change | Holds, fictional only |
| Threshold behavior | "More than" for the range, "at least" for trends; written in the rule file | Documented |
| Missing data | Held comparisons; unknown is never zero | Holds |
| Historical comparison | Baseline, robust baseline, longer trend with one better month | Holds |
| Seasonal behavior | Same month last year | Cannot run until 16 months of history (configurable per client under `TL-ANL-008`) |
| Trend detection | Short and longer trends | Holds |
| Recurrence | Resolved alerts reopen on a later detection | Holds |
| Alert evidence and lifecycle | Append-only evidence and audit; duplicates prevented | Holds |
| Performance | About 2 s for 108 checks | Measured, fictional scale only |
| Investigation guidance | Hypotheses and steps per rule, labeled as possibilities | Holds |
| Historical rule compatibility | Engine `2026-12-21.5`, rules `2026-12-21-v3`; earlier evidence keeps its version | Holds |

**Earlier limitations against later decisions.** The first validation found four limitations; the founder's [four rule changes](../../business/decision-log.md#2026-12-21--four-fictional-monitoring-rule-changes) fixed them. The fifth (a slide with one better month) was fixed by [allowing one better month](../../business/decision-log.md#2026-12-21--one-better-month-in-a-slow-slide). None is open.

**Scenario coverage.** Investigation needed, no action, insufficient information, missing periods, extreme values, gradual deterioration, seasonal behavior, reversal and recovery, conflicting indicators, duplicate alerts and recurring problems are each covered in [`validation.py`](../../throughline/validation.py) or [`tests/test_monitoring.py`](../../tests/test_monitoring.py).

**Acceptance gate.** Monitoring reads only verified Stage 2 (Phase 1) reports, keeps historical alert evidence and gives findings that verify independently: [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py) (Stage 2 → 3, Stage 3 → 4).

**Policy (connected to Stage 6 Continuous Learning).** Thresholds and statistical period windows are never silently adjusted from observed performance. Under the [December 28 decisions](../../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), statistical windows are rapidly configurable per client profile (versioned), and the Stage 6 always-on Calibration Ledger (`TL-ANL-008`, fictional Tier 1 prototype operational) grades alert usefulness and forecast accuracy to **propose** backtested rule updates for explicit human approval.

## Backlog

| # | Item | Type | Next step |
|---:|---|---|---|
| 1 | Seasonal check untested on real history (needs 16 months) | Known limitation | Make lookback/seasonal windows configurable per client profile; review with the first client's history |
| 2 | All rule settings are fictional teaching settings | Known limitation | Client chooses settings after reviewing its history |
| 3 | Alert usefulness is not yet measured with analysts | Measurement | Feed analyst triage (actionable vs. false alarm, by rule, never by person) into the Stage 6 Calibration Ledger (`TL-ANL-008`) |
| 4 | The one-better-month allowance is tested on fictional cases only | Known limitation | Review slide alerts with the first client's history |
| 5 | Stage 5 (Phase 4) reports must cite the alert and its evidence version | Future dependency | Part of the TL-CON-001 contract |
| 6 | Stage 6 outcomes and Calibration Ledger must keep the alert that found the problem | Future dependency | Tested in the cross-phase suite when TL-CON-004 is built alongside `TL-ANL-008` |
| 7 | Monitoring engine and Phase 5 `risk_engine.py` (`σ`/ERM scoring) run separately | Architectural consolidation | Unify deterministic monitoring rules, prior-window `σ`/ERM scoring, and predictive blind-spot scanners under Stage 3 |
