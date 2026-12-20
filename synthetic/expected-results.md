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

## Future import and local AI checks

These are **fictional acceptance cases**, not features of the [current Python example](../scripts/pilot_example.py). The example reads only the bundled file. A future external data API would be a separate way to retrieve authorized events. The local AI model would see only permitted group summaries, never the event log. A cloud API for an approved external task would receive only cleared material.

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
