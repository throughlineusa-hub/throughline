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

These are **fictional acceptance cases**, not features of the [current Python example](../scripts/pilot_example.py). The example reads only the bundled file. A future external data API would be a separate way to retrieve authorized events. The local AI model would see only permitted group summaries, never the event log.

| Test | Expected result |
|---|---|
| Return the 19 rental rows and 17 condominium rows as two simulated API pages. | Reconcile 36 source rows to 35 unique events after removing the repeated rental visit. Count five rental requests and three condo requests. Both tables above must match. |
| Omit the second page. | Detect an incomplete import. The missing association has an unknown count, not zero requests. Withhold the affected results. |
| Receive the second page again after retrying. | Detect the repeated page. Do not count the 17 events twice. Verify the source totals before accepting the snapshot. |
| Withhold local AI permission or stop the model. | No cloud fallback. The analyst can still verify the rental median of 10 hours for three closed requests and condo median of 19 hours for two. |
| A draft claims condo staff were slower. | Reject it. These tiny, different groups cannot establish a performance difference or a cause. Do not rank staff. |

For a separate [local drafting exercise](../docs/running-on-different-machines.md#4-optional-local-ai-evaluation-on-the-macs), use the fictional November totals from the technical report. Do not combine them with these December records.
