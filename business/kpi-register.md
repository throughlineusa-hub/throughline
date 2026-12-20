# ThroughLine | Residential property maintenance KPI register

**Draft v0.2 · December 20, 2026 · Internal.** A key performance indicator (KPI) connects a measure to a management decision. These are provisional definitions for [one mixed-portfolio pilot](brief.md#proposed-pilot-one-firm-managing-rentals-and-condos). No targets, measured results or data availability have been confirmed.

The [HappyCo guide](sources.md#maintenance-measures) suggests candidates. The time rules, exclusions and summaries below are ThroughLine proposals. The firm's decision owner confirms meaning and targets with staff. The analyst records the source, group, observation date, rule version, counts, exclusions and gaps with each result. Revisit after interviews and the assessment. Version any change and recalculate comparisons consistently.

## Which records qualify

Use the same definitions for an approved file export and an external data API (a software connection that reads selected source records). Confirm the [source and access rules](mvp-skeleton.md#external-data-and-local-ai) before retrieval. Restrict pilot inputs to coded maintenance events.

| Source question | Measurement consequence |
|---|---|
| Does the source preserve each change or only the current status? | A latest-status report cannot establish first assignment, the first actual visit or a prior reopening without that history. Flag unavailable measures. |
| Does the recorded time mean scheduled, entered or performed? | Use the agreed event time with its time-zone offset. A planned appointment is not a completed visit. |
| Did the export or API return all pages for the same period and scope? | Reconcile source rows, unique events and distinct requests to the firm's counts. Hold affected measures on partial results, unexplained differences or stale data. |
| Can a request code repeat across properties or associations? | Use the full request key below. Reconcile before combining events from different systems. |

Reviewed calculations establish each number. Optional **local AI** may help describe an approved, non-identifying summary. It cannot fill a missing time, select the denominator, change a result or call an external API. With AI turned off, the figures must be identical.

## Working definitions for the fictional example

**Decision:** Which handoff, if any, merits a change? Review weekly by rental property or condominium association, request type and urgency. Never pool common-area work with rental-unit work. The [event file](../synthetic/work-orders.csv) represents one firm, one routine repair category and one week. Its [expected results](../synthetic/expected-results.md) are known examples, not targets.

- **One event per row.** A request is unique within firm, portfolio, scope and request code. A scope is a property for rentals and an association for condo common areas. Remove identical copies of an event with the same event code within a request. Hold conflicting copies. Count a request once even when assigned twice or reopened.
- **Period.** Start with requests created during the reporting week. Evaluate events through the specified cutoff, excluding the cutoff itself. Use offset-aware event times and elapsed hours, including nights and weekends. Confirm the local week with the firm and compare cohorts with equal time to finish. This weekly intake does not count older outstanding work.
- **Status.** Canceled requests count in volume only. An unfinished request or one reopened without a later completion is open. A reclosed request ends at its final recorded completion; show whether it reopened. Use the first assignment and first visit, regardless of later changes. Acknowledgment is a separate recorded response, not an alias for assignment.
- **Coverage.** Show known / eligible and missing counts per interval. A missing endpoint makes that interval unknown, never zero. A real same-time pair is zero. Investigate contradictory ordering or totals before publication. Do not sum stage medians, infer fault or treat all elapsed time as idle time.
- **Summary.** For known values report the median (middle, averaging the middle pair for even counts) and 90th percentile (P90: sorted value at position 0.90 × count, rounded up, starting at 1). With no known values report unknown. In tiny groups P90 can be the maximum; do not infer a pattern or publish identifiable groups.

| Measure | Eligible records and calculation | How to use it |
|---|---|---|
| Work order volume and status | Distinct requests created; show closed, open and canceled counts. Reopened at least once is a separate overlapping count. | Check whether incomplete work is hidden by completed-job statistics. |
| Maintenance response | First acknowledgment minus creation for noncanceled requests, including open ones. | Check the initial response separately from scheduling. |
| Assignment | First assignment minus creation, closed requests. | Check routing. |
| First visit | First visit minus first assignment, closed requests. | Check scheduling, access and other possible constraints. |
| Completion after visit | Final completion minus first visit, closed requests. | Follow up on parts, return visits or closeout. |
| Work order completion | Final completion minus creation, closed requests. | Compare the whole cycle alongside the open count. |
| Missing first visit | Closed requests without a first visit time / all closed requests. Show counts, and multiply by 100 for percent. | Decide whether to improve recording before recommending a workflow change. |

## Additional candidates to validate

These measures are not calculated by the local example. The availability of a field through an API does not expand the pilot. Conditional measures need reliable, authorized maintenance records; later measures require a separate scope. Use a rate only with a known, nonzero denominator. State the reporting period, units, coverage and count beside each rate. A scheduled task is not necessarily a service request.

| Candidate and timing | Definition and required source | Decision or limit |
|---|---|---|
| First-time fix, conditional | First-visit resolutions with no linked return or callback in an agreed window / eligible completed repairs with full follow-up × 100. Requires visit and callback links. | Check repeat work. A missing link cannot establish success. |
| Preventive vs. reactive, conditional | Count scheduled preventive tasks and unplanned repairs from reliable work types. Report both counts and their ratio, preventive divided by reactive. Show unclassified work separately. | Check the mix; do not confuse a ratio with a percentage of all work. |
| Common-area maintenance compliance, conditional | Scheduled common-area tasks completed by their due time / eligible tasks due that period × 100, by association. Requires schedule and completion history. | Identify missed commitments for board review. |
| Maintenance cost, later | Monthly reconciled maintenance charges / eligible managed rental units for that period. For common areas, show association spend separately using its own ledger. | Assess budget pressure. Do not divide association costs by rental units. |
| Occupancy and vacancy, later | Occupied or vacant rental units / total rental units on an agreed date × 100, from inventory and lease status. Show unknown status separately. | Check availability and leasing delays. |
| Turnover and renewal, later | Move-outs / rental units in the period × 100; renewed leases / eligible expiring leases × 100. Confirm unit-count date and renewal window. | Review retention with lease and move-out records. |
| Make-ready and days to lease, later | Move-out to ready date; listing to signed lease, in days. Track unfinished intervals separately. | Distinguish preparation delays from market time. |
| Rent collection and net operating income, later | Collected against period charges / rent due × 100; operating revenue less operating expenses before debt service. Requires reconciled accounting records. | Owner financial review, outside the maintenance pilot. |
| Resident satisfaction, later | Average valid scores on an agreed scale, with responses / invitations and period. Requires authorized aggregate survey results. | Check experience and response bias. |

**Excluded:** individual technician productivity and staff rankings. Track process steps and outcomes instead. ThroughLine's own [commercial measures](pricing.md#what-to-measure) serve a different decision and stay out of client KPIs.
