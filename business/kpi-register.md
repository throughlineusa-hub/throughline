# ThroughLine | KPI register

**Draft v0.4 · December 20, 2026 · Internal.** A key performance indicator (KPI) connects a measure to a decision someone can make. This register is the working catalog for [small-business consulting](brief.md#who-we-serve). Property management is the first sector. Its provisional property list follows the [HappyCo guide](sources.md#property-management-kpi-list) that the founder provided. Business-level measures follow the [Deltek handbook](sources.md#professional-services-and-project-work). Both sources give reference points, not targets. No target, measured result or data availability has been confirmed. The [catalog decision](decision-log.md#2026-12-20--broad-property-kpi-catalog) sets the scope.

## How to use the catalog

- **Start with a decision.** Name the owner, the choice, the deadline and the change that could follow. Keep a measure only if it could change that choice. HappyCo advises focusing on 6 to 10 actionable measures. Interviews set the priorities.
- **Use one status label.** **Pilot:** calculated from coded maintenance events in the proposed rental and condominium pilot. **Conditional:** needs a linked record the firm may not have, such as callbacks, schedules or work classifications. **Later:** needs separate scope, records and approval. **Excluded:** not used.
- **Match each denominator to its portfolio.** Rental measures use rental homes or units with known status. Association measures use that association's common areas and ledger. Never divide association costs by rental units. Do not report occupancy for common areas.
- **Treat unknown as unknown.** A missing date, status or cost is not zero. Show counts beside each rate and state coverage. Suppress groups too small to identify a person.
- **Keep benchmarks apart from targets.** HappyCo's 93–95% occupancy and 70–80% first-time fix guidance, and Deltek's business figures, describe other companies. A firm sets its own target after reviewing its history and the decision.
- **Match cadence to speed.** HappyCo suggests weekly review for operational measures, monthly for financial measures and quarterly for portfolio trends. Use the cadence the decision needs.

## Choosing a measure for a small business

Ask what the owner could change and by when. Pick one outcome and one check for side effects. Confirm the source, one unit of work, eligibility, time window, cutoff, missing data, exclusions and review date. Show counts with rates. If a required input is missing or a divisor is zero, mark the result unknown. Version any change and recalculate comparisons consistently.

**Fictional examples for discovery.** These are proposed definitions, not a universal scorecard or additional pilot work. The [Deltek handbook](sources.md#professional-services-and-project-work) informs the project questions. Its benchmarks are not targets.

| Decision | Candidate calculation and evidence | What else to check |
|---|---|---|
| Project firm: review deadlines earlier? | On-time delivery = jobs delivered by their original agreed deadline / eligible jobs due in the period × 100. Use a deadline history and actual delivery log, with a cutoff after all deadlines. Count known unfinished jobs as late. | Exclude jobs canceled before the deadline and show them separately. Flag missing dates or uncertain status. Check rework after delivery. |
| Retailer: change reorder timing? | Stockout share = item-days with zero stock at close / observed item-days × 100. One item-day is one stocked product at one location on an open day. Use the active product list, store calendar and daily counts. | Show missing counts against expected item-days. A missing count is not zero stock. Track excess stock too. |
| Service business: add a completion check? | Repeat work = distinct completed jobs with a linked return for the same issue within an agreed window / completed jobs with full follow-up × 100. Use job and return records. | Separate planned return visits, incomplete follow-up and broken links. Check total time to completion. |

**Fictional calculation.** Of ten jobs due this week, eight arrived on time, one was late and one is still open after its deadline. The on-time share is 8/10 = 80%. Counting only delivered work gives 8/9 = 88.9% and hides the open job.

## Which records qualify

Use the same definitions for an approved file export and a read-only data API (a software connection that reads selected source records). Confirm the [source and access rules](mvp-skeleton.md#hybrid-model) before retrieval. Restrict pilot inputs to coded maintenance events.

| Source question | Measurement consequence |
|---|---|
| Does the source preserve each change or only the current status? | A latest-status report cannot establish first assignment, the first actual visit or a prior reopening without that history. Flag unavailable measures. |
| Does the recorded time mean scheduled, entered or performed? | Use the agreed event time with its time-zone offset. A planned appointment is not a completed visit. |
| Did the export or API return all pages for the same period and scope? | Reconcile source rows, unique events and distinct requests to the firm's counts. Hold affected measures on partial results, unexplained differences or stale data. |
| Can a request code repeat across properties or associations? | Use the full request key below. Reconcile before combining events from different systems. |

Record the source, group, observation date, rule version, counts, exclusions and gaps with every result. With AI turned off, the figures must be identical.

## Pilot measures from coded maintenance events

These measures use only the coded event format in the [fictional event file](../synthetic/work-orders.csv). The local example calculates them. They are not client results.

| Pilot measure | Eligible records and calculation | HappyCo KPI it supports | How to use it |
|---|---|---|---|
| Work order volume and status | Distinct requests created; show closed, open and canceled counts. Reopened at least once is a separate overlapping count. | Work order volume | Check whether incomplete work is hidden by completed-job statistics. |
| Maintenance response | First acknowledgment minus creation for noncanceled requests, including open ones. | Maintenance response time | Check the initial response separately from scheduling. |
| Assignment | First assignment minus creation, closed requests. | Work order completion time, by stage | Check routing. |
| First visit | First visit minus first assignment, closed requests. | Work order completion time, by stage | Check scheduling, access and other constraints. |
| Completion after visit | Final completion minus first visit, closed requests. | Work order completion time, by stage | Follow up on parts, return visits or closeout. |
| Work order completion | Final completion minus creation, closed requests. | Work order completion time | Compare the whole cycle alongside the open count. |
| Missing first visit | Closed requests without a first visit time / all closed requests × 100. Show counts. | Data check, not a HappyCo measure | Decide whether to improve recording before recommending a workflow change. |

## Working definitions for the fictional example

**Decision:** Which handoff, if any, merits a change? Review weekly by rental property or condominium association, request type and urgency. Never pool common-area work with rental-unit work. The [event file](../synthetic/work-orders.csv) represents one firm, one routine repair category and one week. Its [expected results](../synthetic/expected-results.md) are known examples, not targets.

- **One event per row.** A request is unique within firm, portfolio, scope and request code. A scope is a property for rentals and an association for condo common areas. Remove identical copies of an event with the same event code within a request. Hold conflicting copies. Count a request once even when assigned twice or reopened.
- **Period.** Start with requests created during the reporting week. Evaluate events through the specified cutoff, excluding the cutoff itself. Use offset-aware event times and elapsed hours, including nights and weekends. Confirm the local week with the firm and compare cohorts with equal time to finish. This weekly intake does not count older outstanding work.
- **Status.** Canceled requests count in volume only. An unfinished request or one reopened without a later completion is open. A reclosed request ends at its final recorded completion; show whether it reopened. Use the first assignment and first visit, regardless of later changes. Acknowledgment is a separate recorded response, not an alias for assignment.
- **Coverage.** Show known / eligible and missing counts per interval. A missing endpoint makes that interval unknown, never zero. A real same-time pair is zero. Investigate contradictory ordering or totals before publication. Do not sum stage medians, infer fault or treat all elapsed time as idle time.
- **Summary.** For known values report the median (middle, averaging the middle pair for even counts) and 90th percentile (P90: sorted value at position 0.90 × count, rounded up, starting at 1). With no known values report unknown. In tiny groups P90 can be the maximum; do not infer a pattern or publish identifiable groups.

## HappyCo property KPI catalog (provisional)

HappyCo's guide was written for multifamily operators. For rental homes and condominium associations, define the denominator and records before using any measure. Its example values, benchmarks and customer stories are not targets.

### Maintenance operations

| HappyCo KPI | ThroughLine definition and records | Status | Limits |
|---|---|---|---|
| Work order completion time | Pilot measure above, by request type and urgency. Show median and P90 with known and eligible counts. | Pilot | Open work counts separately. An open request is not completed. |
| Maintenance response time | Pilot measure above. If the source records acknowledgment and starting work separately, define each before comparing. | Pilot | HappyCo describes response as acknowledging and starting action. A scheduled appointment does not start work. |
| Work order volume | Pilot measure above, by status, scope and request type. | Pilot | Volume alone says little about performance. Show it with status and age. |
| First-time fix rate | Repairs resolved on the first visit with no linked callback in an agreed window ÷ eligible completed repairs with full follow-up × 100. | Conditional | Needs visit and callback links. A missing link cannot show success. HappyCo's 70–80% is a benchmark only. |
| Preventive vs. reactive ratio | Scheduled preventive tasks ÷ unplanned repairs, from reliable work types. Show both counts and unclassified work. | Conditional | Needs work classification. Report the ratio with both counts, not as a percentage of all work. |
| Common-area maintenance compliance | Scheduled common-area tasks completed by due date ÷ eligible tasks due in the period × 100, by association. | Conditional | Needs schedule and completion history. Use it for board review of commitments. |
| Maintenance cost per unit | Reconciled maintenance spend ÷ eligible rental units in the period. Associations use their own ledger and denominator. | Later | Needs accounting records. Segment by property or building age only when groups are large enough. |
| Technician productivity | Work orders per technician per day and individual quality scores. | Excluded | Measures individuals and invites ranking. Use process steps instead. |

### Leasing and occupancy (rental portfolios)

| HappyCo KPI | ThroughLine definition and records | Status | Limits |
|---|---|---|---|
| Occupancy rate | Occupied rental units ÷ rental units with known status on the agreed date × 100. | Later | Needs unit inventory and lease status. Show unknown status and coverage. Not used for common areas. |
| Vacancy rate | Vacant rental units ÷ rental units with known status on the agreed date × 100. | Later | Show recorded reasons in aggregate. Do not infer a cause from the rate. |
| Resident turnover rate | Move-outs in the stated period ÷ rental units on the agreed date × 100. | Later | Needs move-out records. Compare like periods. Reasons are reviewed only in aggregate. |
| Lease renewal rate | Renewed leases ÷ leases eligible to renew in the period × 100. | Later | Define the renewal window and exclusions before counting. |
| Days to lease | Days from listing to signed lease for units leased in the period. Units still unleased are listed separately as unfinished. | Later | Needs listing and signing dates. Separate market time from preparation time. |
| Make-ready cycle time | Days from move-out to move-in ready, for each turn. | Later | Needs move-out and ready dates. Coded make-ready work orders alone cannot show when a unit became vacant. |

### Financial (outside the pilot)

| HappyCo KPI | ThroughLine definition and records | Status | Limits |
|---|---|---|---|
| Rent collection rate | Rent collected ÷ rent due for the period × 100, reconciled to the ledger. | Later | Unit-level delinquency is restricted to authorized firm staff and board officers. Owners see aggregates only. |
| Net operating income (NOI) | Operating revenue minus operating expenses, before debt service, for the period. | Later | Needs reconciled accounting records. Owner financial review only. |

### Resident experience (outside the pilot)

| HappyCo KPI | ThroughLine definition and records | Status | Limits |
|---|---|---|---|
| Resident satisfaction score | Average valid score on an agreed scale, with responses ÷ invitations and the period. | Later | Authorized aggregate survey results only. Check response bias. No individual responses. |

## KPI record template

HappyCo's template asks for a name, definition, target, current value and data source. ThroughLine adds the fields below so that each result can be reproduced and checked.

| Field | What to record |
|---|---|
| Measure and decision | KPI name, the decision it informs and the person who owns it. |
| Formula and denominator | Numerator, denominator, units and exclusions. |
| Records and source | System, export or API, fields, retrieval time and an independent total. |
| Period and cadence | Reporting period, cutoff and review schedule. |
| Coverage | Known and eligible counts, with unknown counts shown separately. |
| Baseline | Starting value, period and rule version. |
| Target | Blank until the firm sets it after reviewing its history. |
| Current value | Result, counts, status label and reviewer. |
| Restrictions | Audience, suppression rules and excluded fields. |

## Deltek business KPIs

These 17 measures describe the management firm itself. They are reference measures for discovery and later business reporting. They are not pilot inputs. Deltek's survey data came from UK and ANZ professional services firms, so its figures are not Massachusetts property management benchmarks.

| Deltek KPI | Adaptation for a property management firm | Status | Limits |
|---|---|---|---|
| Net revenue growth | Change in reconciled fee revenue between periods, with new and existing portfolios shown separately. | Later | Firm finance only. Not part of client reports. |
| Client profitability | Reconciled fee revenue less direct service cost for one owner, association or portfolio. | Later | Internal. Do not publish owner or board profitability. |
| Employee billable utilisation | Not used. It measures individual time use. | Excluded | Excluded because it ranks individuals. |
| Deal pipeline relative to bookings forecast | Value of qualified management prospects ÷ bookings forecast for the same period. | Later | Unknown until buyer, budget, urgency and access are defined. Deltek's 200% is a reference only. |
| Annual revenue per billable resource | Not used to compare staff. | Excluded | A firm-level total may be discussed if the firm asks, without comparing people. |
| Projects on budget | Budgeted cost ÷ actual cost for capital or common-area projects. 1.00 is on budget; below 1.00 is an overrun. | Later | A ratio, not a percentage over budget. |
| Time overrun (projects on schedule) | Projects completed by the agreed date ÷ eligible projects due in the period × 100. Projects open past their date count as late. | Later | Only projects with agreed dates. Keep common-area projects separate from rental work. |
| Effective billing rate | Project revenue ÷ all hours worked on the project, including nonbillable work. | Later | A planning check for fixed fees, not a quoted rate. Exclude sales time. |
| Project margin | Gross margin = (revenue − direct costs) ÷ revenue × 100. | Later | Deltek's page divides revenue by cost, which is a different ratio. Label the formula. |
| Employee turnover rate | Leavers in the period ÷ average headcount × 100, firm-level only. | Later | Never reported by person or by a team of one. |
| Staff growth or decline | Change in headcount ÷ starting headcount × 100. | Later | Headcount alone does not show workload. |
| Employee satisfaction | Aggregate survey results with responses ÷ invitations. | Later | Suppress small groups. No individual responses. |
| Net-new sales | Revenue from new owners or associations ÷ total revenue × 100. | Later | Deltek's 30% is a reference only. |
| Win rate | Won proposals ÷ decided proposals × 100. | Later | List open proposals separately. Deltek's 60% is a reference only. |
| Marketing budget percentage | Marketing spend ÷ revenue × 100, with included costs stated. | Later | Deltek's 10% is a reference only. |
| Overall profitability | Net profit ÷ revenue × 100 for the firm, reconciled to the ledger. | Later | Internal. |
| Client satisfaction or reference | Clients willing to be referenced ÷ clients asked × 100, with consent. | Later | No client names without permission. Deltek's 75% is a reference only. |

## Hybrid model in the catalog

- **External (cloud APIs):** A cloud API may retrieve public benchmarks, definitions or public research. It never receives client values, denominators, unit lists or drafts.
- **Source retrieval:** A read-only importer may retrieve approved coded fields. Its results pass the same definition and reconciliation checks as a file export.
- **Internal (local AI):** After calculations are verified, local AI may explain a permitted group summary. It cannot choose a denominator, fill a missing value or change a measure.

## Excluded

- Individual technician or employee productivity, utilization and rankings.
- Any measure used to screen tenants, decide evictions or make decisions about an individual tenant or unit owner. AI is never used for those decisions.
- Unit-level delinquency in any pilot report.
- ThroughLine's own commercial measures, which stay in [pricing](pricing.md#what-to-measure) and do not appear in client KPIs.
