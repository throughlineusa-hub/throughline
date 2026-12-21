# Fictional property maintenance records | Hand calculations

One fictional firm, one routine repair category, two distinct reporting groups. The [CSV file](work-orders.csv) is a comma-separated table. Each row is an event, not a work order. `portfolio` and `scope` distinguish rental property P1 from condominium association A1. `request` codes repeat across groups. `event_id` is the sequence within a request. `event` is the step and `occurred_at` includes the local offset from universal time.

**Period:** December 7–13, 2026, Boston time. All events in this sample are from midnight on December 7 up to but not including midnight on December 14, at offset −05:00. This is an intake cohort, meaning requests received during the week. It cannot show the entire outstanding backlog.

## Expected counts

**Fictional example.** There are 36 source rows, 35 unique events and 8 requests. Reopened is an overlapping count. Missing visits are counted only among closed requests. The [example program](../scripts/pilot_example.py) compares its calculations directly with the data rows in both tables.

| Scope | Source rows | Requests | Closed | Open | Canceled | Reopened | Duplicate rows | Missing visit / closed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| rental P1 | 19 | 5 | 3 | 1 | 1 | 0 | 1 | 1/3 |
| condo A1 | 17 | 3 | 2 | 1 | 0 | 2 | 0 | 0/2 |

## Expected intervals

**Fictional example.** All durations are elapsed hours. Response includes open work; other intervals use closed requests. See the [rules and exclusions](../business/kpi-register.md#working-definitions-for-the-fictional-example). These groups are tiny: the 90th percentile (P90) is the largest known observation in each row.

| Scope | Interval | Known/eligible | Missing | Median (h) | P90 (h) |
|---|---|---:|---:|---:|---:|
| rental P1 | Response | 3/4 | 1 | 1 | 2 |
| rental P1 | Assignment | 3/3 | 0 | 2 | 4 |
| rental P1 | First visit | 2/3 | 1 | 12 | 20 |
| rental P1 | After visit | 2/3 | 1 | 3 | 4 |
| rental P1 | Completion | 3/3 | 0 | 10 | 28 |
| condo A1 | Response | 2/3 | 1 | 1 | 2 |
| condo A1 | Assignment | 2/2 | 0 | 2.5 | 3 |
| condo A1 | First visit | 2/2 | 0 | 2 | 2 |
| condo A1 | After visit | 2/2 | 0 | 14.5 | 27 |
| condo A1 | Completion | 2/2 | 0 | 19 | 32 |

## Trace the numbers

- **Rental P1:** W1's second assignment does not restart the clock. W2 has no visit time but still took 10 hours to complete. W3's identical visit appears twice. W4 was canceled; W5 remains open. The three completion times are 8, 10 and 28 hours: the middle is 10. The two known assignment-to-visit times are 4 and 20 hours: their middle is (4 + 20) / 2 = 12. Do not add medians calculated on different requests.
- **Condo A1:** W1 took 32 hours through its final closure, including 27 hours after the first visit. W2 was acknowledged immediately (zero hours) and closed after 6 hours. The median completion time is (6 + 32) / 2 = 19 hours. W3 reopened and has no final closure or recorded acknowledgment. It stays open; its response time is unknown.

These examples check calculations only. They cannot support a claim about a client, a vendor or the relative performance of the two portfolios.

## Fictional backend checks

The [offline backend](../docs/property-backend.md) generates a separate April–October exercise. Do not append the December rows above. The [tests](../tests/test_backend.py) also run the SQL against that small December case in isolation, including a closure at exactly the next week's cutoff. It must stay out of the previous week.

| Fictional check | Expected answer |
|---|---|
| Source controls | [Five files](property-controls.json). R01 has 512 requests and 2,596 unique events; R02 has 345 and 1,753; A01 has 286 and 1,447. Total 1,143 requests, 5,816 event rows less 20 identical copies = 5,796 unique events. |
| R01 routine intake, September 28–October 4, 2026 | 18 requests = 11 closed + 6 open + 1 canceled. Three reopened (overlapping). Cutoff October 5 at 00:00 Boston time, excluded. All 11 closures had visit times. |
| Assignment to first visit, same group | Sorted minutes: 2,100; 2,114; 2,178; 2,186; 2,203; 2,276; 2,324; 2,348; 2,580; 2,616; 2,790. Median is position 6: 2,276 ÷ 60 = 37.93 hours. P90 is position 10: 2,616 ÷ 60 = 43.6 hours. |
| R01 routine intake, two four-week periods | August 10–September 6: 41 closed + 22 open + 4 canceled = 67, with 8 reopened. September 7–October 4: 40 + 32 + 3 = 75, with 5 reopened. These sum weekly intake counts, not the entire backlog. |
| R01 April signed leases | Days: 12, 18, 19, 24, 25, 29, 29, 33. The middle pair gives 24.5 days. Removing the repeated 29 would incorrectly give 24 days. |
| R01 September rental totals | 22 renewals ÷ 30 eligible = 73.3%; 10 move-outs ÷ 264 homes = 3.8%; $547,154.10 collected ÷ $571,500 due = 95.7%. Median days to lease: 12 for 13 signed leases. Keep 10 unleased listings separate. |
| R02 and A01 reporting gaps | R02: withhold the August 10 intake week's visit median and associated missing-visit figures. Mark July rent collection unknown and withhold August survey statistics. A01: only four of the final eight weekly visit medians are reportable. |

These checks apply to fictional records only. The [demonstration rule](../business/kpi-register.md#larger-fictional-exercise) uses five observations as a practice minimum. A missing visit does not erase a recorded closure. A small group must not be reconstructed from a hidden count and a visible rate.

## Fictional import and history checks

The [historical exercise](../docs/property-backend.md#practice-file-ingestion-and-history) simulates three cumulative file deliveries for the same fictional records. The [pinned controls](history-controls.json) specify each cutoff, source row count and normalized data fingerprint. One layout uses the standard headings and commas; the office layout reorders and renames columns, uses semicolons and presents dates and dollar totals differently. Both must produce the same business records.

| Exclusive cutoff (Boston time) | Input layout | Requests (+ new) | Event file rows − identical copies = unique (+ new) | Property-month rows (+ new) |
|---|---|---:|---:|---:|
| Sep 21, 2026 00:00 | standard | 1,052 (+1,052) | 5,338 − 18 = 5,320 (+5,320) | 25 (+25) |
| Sep 28, 2026 00:00 | office | 1,098 (+46) | 5,578 − 19 = 5,559 (+239) | 25 (+0) |
| Oct 5, 2026 00:00 | standard | 1,143 (+45) | 5,816 − 20 = 5,796 (+237) | 30 (+5) |

These are **cumulative** exports. Do not add the request, event or property-month totals from separate rows. For example, 5,559 unique events in the second delivery minus 5,320 already stored equals 239 newly inserted events. The five property-month rows added in October are September totals for five scopes; September is incomplete at the earlier cutoffs. The condominium common-area scope has no monthly row.

An event can update a request created in an earlier intake week. At each weekly maintenance cutoff, however, the reported status remains frozen at the original week's cutoff. Loading later records must not give an earlier report hindsight. `check-history` recreates each report, checks the database, and checks the original files against their recorded SHA-256 fingerprints. These fingerprints detect accidental changes; they are not signatures or tamper protection.

**Rounding example.** For R01's week starting September 14, the median first-visit time is exactly 44.275 hours before display. The documented half-up rule rounds to **44.28** hours (not 44.27). On the September 28 historical report, the week of September 21 has a **41.54**-hour median. On the October 5 report, the new week starting September 28 has a **37.93**-hour median. These exercise values are fictional.

**Failure and retry checks.** `python3 -m unittest discover -s tests -v` includes tests that:

- load cutoffs in order, then retry an accepted delivery without increasing stored counts;
- compare the same three cutoffs imported from the two file layouts;
- reject a skipped cutoff, missing file, unexpected manifest field or changed record;
- verify a failed load leaves prior history unchanged and the archive opens read-only;
- rebuild every dated report from stored records and detect changed source files or report outputs.

The code is intentionally pinned to invented input values. This is a learning example, not acceptance of a real property system export or proof of a tamper-proof archive.

### Fictional automation checks

Compare the latest R01 routine week in each staged `metrics.json` with the source events. Count closed requests with a known first assignment and first visit before the following Monday. Sort elapsed minutes, then divide the middle value (or average of the middle pair) by 60. Round only at the end.

| Exclusive cutoff | Intake week | Known / closed | Middle minute values | Median hours |
|---|---|---:|---|---:|
| September 21 | September 14 | 8 / 8 | (2,654 + 2,659) / 2 | 44.28 |
| September 28 | September 21 | 10 / 10 | (2,480 + 2,505) / 2 | 41.54 |
| October 5 | September 28 | 11 / 11 | 2,276 | 37.93 |

On an empty archive expect three new deliveries. On a second run expect zero and the same 5,796 events. A missing file before loading is **incomplete**; an altered accepted layout is **failed** even if it maps to the same figures. The [automation tests](../tests/test_automation.py) also stop a consistently wrong calculation, a damaged draft and a failed timeline replacement. Confirm the previous links still open and that a retry creates a new attempt without duplicating records.

### Fictional monitoring checks

The [Phase 2 monitoring rules](monitoring-rules.json) evaluate every scope at each accepted cutoff: 36 checks per cutoff, 108 across the three (33 and 99 before the [December 21 rule changes](../business/decision-log.md#2026-12-21--four-fictional-monitoring-rule-changes) added the open-work rule). At the **October 5** cutoff with the default settings, expect:

| Property and measure | Result | Why |
|---|---|---|
| R01 · first-visit wait, routine repairs | **Operational problem** · high | Weekly medians for September 7 to 28 are 41.83, 44.28, 41.54 and 37.93 hours; every one is above the earlier four (19.75, 18.13, 20.03 and 16.52). The closest pair is 37.93 against 20.03, a gap of 17.9 hours. Still open at the weekly cutoffs: 32 of 75 recent requests against 22 of 67 earlier; reopened 5 against 8. |
| R01 · open routine repairs | No action needed | Requests still open at each intake week's own cutoff: 6, 12, 8 and 6 for September 7 to 28 against 8, 7, 6 and 1 for August 10 to 31. The lowest recent week (6) is not above the highest earlier week (8), so the periods overlap. |
| R02 · first-visit wait, routine repairs | **Missing information** · medium | 7 of 8 weekly medians reportable: in the week of August 10 fewer than 5 of the 5 closed requests have a recorded visit time. The comparison is held. |
| R02 · rent collection rate | **Missing information** · medium | No rent totals were supplied for July 2026, so July is unknown, never 0%. The comparison is held. |
| R02 · resident satisfaction | **Withheld result** · low | August 2026 had fewer than 5 replies. The comparison is held. |
| A01 · first-visit wait, routine common-area repairs | **Withheld result** · low | Only 4 of 8 weekly medians are reportable (three weeks with 4 closed requests, one with too few recorded visit times). No comparison is made. |
| R01 · make-ready time | Raised at September 21 and 28, **not detected** at October 5 | May to August medians of 3, 6, 7 and 8 days rose three months in a row by 5 days in total. At October 5 the window moves to June to September; September's 6 days is inside the 6 to 8-day baseline, so the rule no longer fires. The alert stays for review. Not being detected is an observation, not proof of improvement. |
| R01 · occupancy | **No action needed** | September is 96.2%, above the June to August range of 94.3% to 95.4%. A fall is the adverse direction, so nothing is raised. |
| C01, M01-U and M01-A | **No action needed** | Every occupancy, vacancy and monthly data check passes. |

The other checks need no action, for 28 in total. Running monitoring again adds no alert and no evidence. If a verified dated report no longer matches the history it was built from, backtest 1 stops the run and the alert history does not change. The [monitoring tests](../tests/test_monitoring.py) also cover conflicting and stale records, short history, resolution and recurrence, interrupted runs and access limits.

## Future client import and local AI checks

These remain **future client-facing acceptance cases**, not features of the [current Python example](../scripts/pilot_example.py) or historical exercise. Both read pinned fictional inputs only. A future external data API would be a separate way to retrieve authorized events. The local AI model would see only permitted group summaries, never the event log. A cloud API for an approved external task would receive only cleared material.

| Test | Expected result |
|---|---|
| Return the 19 rental rows and 17 condominium rows as two simulated API pages. | Reconcile 36 source rows to 35 unique events after removing the repeated rental visit. Count five rental requests and three condo requests. Both tables above must match. |
| Omit the second page. | Detect an incomplete import. The missing association has an unknown count, not zero requests. Withhold the affected results. |
| Receive the second page again after retrying. | Detect the repeated page. Do not count the 17 events twice. Verify the source totals before accepting the snapshot. |
| Withhold local AI permission or stop the model. | No cloud fallback for internal work. The analyst can still verify the rental median of 10 hours for three closed requests and condo median of 19 hours for two. |
| A simulated cloud request includes a condo count, prompt or draft. | Block the request before transmission. Only cleared public material may be sent. |
| A draft claims condo staff were slower. | Reject it. These tiny, different groups cannot establish a performance difference or a cause. Do not rank staff. |

For a separate [local drafting exercise](../docs/running-on-different-machines.md#4-optional-local-ai-evaluation-on-the-macs), use the fictional November totals from the technical report. Do not combine them with these December records.

## Property KPI formula checks (fictional)

These hand-checked examples test formulas in the [KPI register](../business/kpi-register.md#happyco-property-kpi-catalog-provisional) and the [Deltek business measures](../business/kpi-register.md#deltek-business-kpis). They use invented numbers, not pilot results, client data or a performance comparison. Vendor sources are used only for measure ideas, not targets or evidence. Each rejected answer shows a common mistake. A reviewer still confirms each definition with the firm before use.

| Measure | Fictional inputs | Expected result | Reject |
|---|---|---|---|
| Occupancy and vacancy | 48 rental homes: 44 occupied, 2 vacant, 2 with unknown status. | Occupancy 95.7% of known-status homes (44 ÷ 46); vacancy 4.3%; coverage 46 of 48 homes. | 91.7% (44 ÷ 48), which treats unknown homes as not occupied. |
| Turnover rate | 6 move-outs in one quarter; 48 rental homes on the agreed date. | 12.5% for the quarter. | A quarterly figure compared with an annual benchmark without converting the period. |
| Maintenance cost per rental home | March rental maintenance charges of $9,600 for 48 homes; association common-area spend of $3,000 on its own ledger. | $200.00 per rental home. Association spend is reported separately. | $262.50, which divides association spend by rental homes. |
| First-time fix rate | 14 completed repairs; 2 still inside the callback window; 9 fixed on the first visit with no callback, among 12 eligible. | 75.0% (9 ÷ 12). | 64.3% (9 ÷ 14), which counts incomplete follow-up as a failure. |
| Preventive vs. reactive | 60 preventive tasks; 40 reactive repairs; 8 unclassified. | Ratio 1.5 (60 ÷ 40); 60% of classified work; 8 shown separately. | 150% preventive, which turns a ratio into a percentage of all work. |
| Common-area compliance | 20 scheduled tasks in the period; 2 not yet due at the cutoff; 15 completed by their due date. | 83.3% (15 ÷ 18 eligible). | 75.0% (15 ÷ 20), which counts tasks not yet due as missed. |
| Days to lease | Three units leased in the period at 12, 20 and 33 days; one listed unit still unleased at the cutoff. | Median 20 days for 3 leased units; 1 unfinished interval shown separately. | Median 16 days, which treats the unfinished unit as 0 days. |
| Commercial occupancy | 7,200 sq ft leased; 800 sq ft vacant; 500 sq ft has unknown status. | 90% of known rentable area (7,200 ÷ 8,000); coverage 8,000 of 8,500 sq ft. | 84.7% (7,200 ÷ 8,500), which treats unknown area as vacant. |
| Commercial lease nonrenewal | 5 leases due to expire; 1 ends without renewal. | 20% (1 ÷ 5) for this fictional cohort. | Divide by all leases, including leases not due to expire. |
| Rent collection | Authorized property-level totals: $45,600 collected and $48,000 due for the period. | 95% (45,600 ÷ 48,000), reported only for an approved property and period. | Use tenant ledger rows or include tenant-level balances. |
| Resident satisfaction | Existing aggregate survey: 40 valid responses; scores sum to 168 on a 1–5 scale; 50 invitations. | Mean 4.2/5; response coverage 80% (40 ÷ 50). Suppress if the group is below the firm's safe threshold. | Publish responses without invitation count or expose individual scores/comments. |
| Net operating income | Revenue $120,000; operating expenses $78,000; debt service $30,000. | NOI $42,000, before debt service. | $12,000, which subtracts debt service. |
| Win rate | 15 decided proposals, 6 won; 4 proposals still open. | 40.0% (6 ÷ 15). | 31.6% (6 ÷ 19), which counts open proposals as lost. |
| Projects on budget | Budgeted cost $50,000; actual cost $53,000. | Ratio 0.94 (50,000 ÷ 53,000), a 6.0% overrun. | “94% on budget”, which misreads the ratio. |

**Fictional ROI arithmetic—not a client result.** If the firm separately verifies $3,600 in benefit and $1,200 in incremental change cost, ROI = ($3,600 − $1,200) ÷ $1,200 × 100 = 200%. This arithmetic alone does not establish that the change caused the benefit. If benefit, attribution or cost is unknown—or incremental cost is zero—report ROI as unknown.
