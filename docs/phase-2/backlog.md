# ThroughLine | Phase 2 engineering lifecycle and backlog

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Permanent engineering backlog, fictional prototype · **Authority:** [Phase 3.5 decision](../../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture) and [agent rule](../../agent-rule.md)

Phase 2 delivered fictional KPI monitoring and alert management on December 21, 2026. Its permanent responsibility is **monitoring accuracy, alert quality and detection effectiveness**. Capabilities: [KPI monitoring](../../agents/analytics/monitoring-agent.md) (TL-ANL-002) and [alert management](../../agents/analytics/alert-agent.md) (TL-ANL-003), checked by [independent validation](../../agents/analytics/validation-scenarios-agent.md) (TL-ANL-005).

## Lifecycle assessment (December 21, 2026)

| Responsibility | Evidence today | Status |
|---|---|---|
| Monitoring accuracy | 54 mechanics cases: 0 false alarms, 0 misses | Holds |
| Detection coverage | 31 named business scenarios in 14 categories, all agree with hand answers | Holds |
| False positives and negatives | 0 and 0 on named scenarios; two must-stay-quiet cases added with the last rule change | Holds, fictional only |
| Threshold behavior | "More than" for the range, "at least" for trends; written in the rule file | Documented |
| Missing data | Held comparisons; unknown is never zero | Holds |
| Historical comparison | Baseline, robust baseline, longer trend with one better month | Holds |
| Seasonal behavior | Same month last year | Cannot run until 16 months of history |
| Trend detection | Short and longer trends | Holds |
| Recurrence | Resolved alerts reopen on a later detection | Holds |
| Alert evidence and lifecycle | Append-only evidence and audit; duplicates prevented | Holds |
| Performance | About 2 s for 108 checks | Measured, fictional scale only |
| Investigation guidance | Hypotheses and steps per rule, labeled as possibilities | Holds |
| Historical rule compatibility | Engine `2026-12-21.5`, rules `2026-12-21-v3`; earlier evidence keeps its version | Holds |

**Earlier limitations against later decisions.** The first validation found four limitations; the founder's [four rule changes](../../business/decision-log.md#2026-12-21--four-fictional-monitoring-rule-changes) fixed them. The fifth (a slide with one better month) was fixed by [allowing one better month](../../business/decision-log.md#2026-12-21--one-better-month-in-a-slow-slide). None is open.

**Scenario coverage.** Investigation needed, no action, insufficient information, missing periods, extreme values, gradual deterioration, seasonal behavior, reversal and recovery, conflicting indicators, duplicate alerts and recurring problems are each covered in [`validation.py`](../../throughline/validation.py) or [`tests/test_monitoring.py`](../../tests/test_monitoring.py).

**Acceptance gate.** Monitoring reads only verified Phase 1 reports, keeps historical alert evidence and gives findings that verify independently: [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py) (Phase 1 → 2, Phase 2 → 2.5).

**Policy.** Thresholds are never adjusted automatically from observed performance. Proposed rule changes go to the founder with the evidence, as the last two did.

## Backlog

| # | Item | Type | Next step |
|---:|---|---|---|
| 1 | Seasonal check untested on real history (needs 16 months) | Known limitation | Review with the first client's history |
| 2 | All rule settings are fictional teaching settings | Known limitation | Client chooses settings after reviewing its history |
| 3 | Alert usefulness is not yet measured with analysts | Measurement | Record which alerts analysts act on, by rule, never by person |
| 4 | The one-better-month allowance is tested on fictional cases only | Known limitation | Review slide alerts with the first client's history |
| 5 | Phase 4 reports must cite the alert and its evidence version | Future dependency | Part of the TL-CON-001 contract |
| 6 | Phase 5 outcomes must keep the alert that found the problem | Future dependency | Tested in the cross-phase suite when TL-CON-004 is built |
