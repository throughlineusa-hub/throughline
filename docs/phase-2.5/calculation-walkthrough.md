# ThroughLine | Calculation verification walkthrough

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Fictional teaching example · **Authority:** [Phase 2.5 decision](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity)

**Question:** Can Richard or Lloyd check a ThroughLine number with a pencil, without trusting the software? This walkthrough uses one invented week of eight repair requests, small enough to calculate by hand, then shows how the same checks run automatically. Definitions come from the [KPI register](../../business/kpi-register.md).

**Why this matters.** Running the software twice and getting the same answer only proves it is consistent. An **independent check** compares it with an answer worked out another way. That is how we caught a threshold that missed a real 0.6-point fall ([integrity assessment, D1](integrity-assessment.md#confirmed-defects-fixed-in-this-milestone)).

## 1. Eight fictional requests

Property X, week of February 2, 2026, cutoff February 9 at midnight (excluded). Hours are from when the request was created.

| Request | Acknowledged | Assigned | First visit | Completed | Notes |
|---|---:|---:|---:|---:|---|
| 0 | 1 | 2 | 2 | 14, then 20 | Reopened at 15; final completion counts |
| 1 | 1 | 2 | 3 | 14 | |
| 2 | 1 | 2 | 4 | 14 | |
| 3 | 1 | 2 | 6 | 14 | |
| 4 | 1 | 2 | 12 | 14 | |
| 5 | 1 | 2 | — | 14 | Closed without a recorded visit |
| 6 | 1 | 2 | — | 168 | Completed exactly at the cutoff, so still **open** |
| 7 | — | — | — | — | Canceled at 1 |

## 2. Work it by hand

**Counts.** 8 new requests = 6 closed + 1 open + 1 canceled. 1 reopened (request 0, an overlap, not a fourth status). Missing visit: 1 of 6 closed = 16.7%.

**First visit (assignment → visit).** Known waits: 0, 1, 2, 4, 10 hours (5 of 6 closed; request 5 is missing, never zero). Sorted, the middle of five is rank 3: **median 2 h**. P90 is rank ⌈0.9 × 5⌉ = 5: **10 h**.

**After visit (visit → final completion).** 18, 11, 10, 8, 2 → sorted 2, 8, 10, 11, 18: **median 10 h, P90 18 h**.

**Completion (created → final completion).** 20, 14, 14, 14, 14, 14 (six closed): median of ranks 3 and 4 = **14 h**; P90 rank ⌈5.4⌉ = 6: **20 h**.

**Never add the stage medians.** 1 + 2 + 10 does not equal the 14-hour completion median.

## 3. One month of property totals

| Measure | Numerator ÷ denominator | Result |
|---|---|---:|
| Occupancy | 73 occupied ÷ 90 known homes (10 unknown left out) | 81.1% |
| Vacancy | 17 ÷ 90 | 18.9% |
| Renewal | 7 renewed ÷ 10 eligible | 70% |
| Turnover | 6 move-outs ÷ 100 homes in stock | 6% |
| Days to lease | Six cycles: 2, 2, 2, 10, 10, 60 → mean of ranks 3 and 4 | 6 days |
| Collection | $1,800.00 ÷ $2,000.00 due | 90% |
| Satisfaction | 21 points ÷ 5 replies | 4.2 / 5 |
| Survey response | 5 ÷ 20 invited | 25% |

**Zero denominators.** With no rent due, no known homes or no replies, the rate is **unknown**, never 0% or 100%. SQL's `NULLIF(denominator, 0)` returns NULL instead of dividing by zero.

## 4. Check it with the software

```sh
python3 -m throughline.validation
```

Expect `40 matched`, the 54 rule-mechanics cases, the one remaining rule limitation and a final summary of the 29 named business scenarios. The code that builds this example is `example()` in [`validation.py`](../../throughline/validation.py); the hand answers are typed into `check_calculations()`, not copied from the engine.

## 5. Check a real workspace figure

1. Sign in as `org1.admin`, open **Maintenance**, choose R01 and the week of September 28, and select **Verify this finding**.
2. The dialog shows 11 of 11 closed requests timed, the rank used and **37.93 h**. Compare with the [worked automation checks](../../synthetic/expected-results.md#fictional-automation-checks): the middle value of 11 sorted waits is 2,276 minutes ÷ 60 = 37.93 hours.
3. Open **Alerts → Sustained increase in first-visit wait → Verify this finding**. Each of the eight weeks lists its count and median. Check that the lowest recent week (37.93 h) is above the highest earlier week (20.03 h).
4. Open **Property measures** for R02, July 2026, and verify: collection shows **Unknown**, because no rent totals were supplied.

If any figure differs, do not use it. Record what differed and run `python3 -m throughline autotest`.
