# ThroughLine | KPI register

**Draft v0.7 · December 20, 2026 · Internal.** A key performance indicator (KPI) connects a measure to a decision someone can make. This catalog supports ThroughLine's [small-business consulting](brief.md#who-we-serve), including property management across residential rentals, multifamily, condominium or community associations, commercial and mixed-use property. HappyCo, Deltek and Buildium are **measure-idea sources only**. ThroughLine definitions below are proposals; source examples, survey findings and benchmarks do not set targets or establish local demand. No client results or data availability are confirmed.

## How to use the catalog

- Start with a decision, its owner and deadline. Keep only measures that could inform that decision and a check for unintended effects.
- **Prototype** means calculated with fictional records. **Proposed pilot** and **Conditional pilot** describe the retired property scenario only: base measures and additional measures requiring reliable, authorized aggregates respectively. **Later** requires separate scope and approval. **Excluded** is not used.
- Match definitions to property type. Residential occupancy is usually counted by dwelling units; commercial occupancy is usually calculated by rentable area. Association common areas do not have rental occupancy. Do not mix units, rentable area or unrelated portfolios.
- Confirm source, unit of work, denominator, eligible period, cutoff, exclusions, missing data and review date. Show counts and coverage beside rates. Unknown is not zero. Suppress small groups and comparisons that could identify a person.
- The client sets its own target after reviewing its records. This project adopts no vendor benchmark. Match reporting cadence to the decision and the source's update schedule.

## Choosing a measure for a small business

Ask what the owner could change and by when. Pick one outcome and one check for side effects. Confirm the source, one unit of work, eligibility, time window, cutoff, missing data, exclusions and review date. Show counts with rates. If a required input is missing or a divisor is zero, mark the result unknown. Version any change and recalculate comparisons consistently.

**Fictional examples for discovery.** These are proposed definitions, not a universal scorecard or additional pilot work. The [Deltek handbook](sources.md#professional-services-and-project-work) suggests project and business-measure ideas; its figures are not targets.

| Decision | Candidate calculation and evidence | What else to check |
|---|---|---|
| Project firm: review deadlines earlier? | On-time delivery = jobs delivered by their original agreed deadline / eligible jobs due in the period × 100. Use a deadline history and actual delivery log, with a cutoff after all deadlines. Count known unfinished jobs as late. | Exclude jobs canceled before the deadline and show them separately. Flag missing dates or uncertain status. Check rework after delivery. |
| Retailer: change reorder timing? | Stockout share = item-days with zero stock at close / observed item-days × 100. One item-day is one stocked product at one location on an open day. Use the active product list, store calendar and daily counts. | Show missing counts against expected item-days. A missing count is not zero stock. Track excess stock too. |
| Service business: add a completion check? | Repeat work = distinct completed jobs with a linked return for the same issue within an agreed window / completed jobs with full follow-up × 100. Use job and return records. | Separate planned return visits, incomplete follow-up and broken links. Check total time to completion. |

**Fictional calculation.** Of ten jobs due this week, eight arrived on time, one was late and one is still open after its deadline. The on-time share is 8/10 = 80%. Counting only delivered work gives 8/9 = 88.9% and hides the open job.

## Evaluating the return on a change

**Return on investment (ROI)** = (verified benefit − incremental cost) ÷ incremental cost × 100.

For the same period, compare the monetary benefit the firm can attribute to the change with the extra costs it incurred to make it, including implementation and service fees. Count each cost once. If benefit, attribution or cost is unknown, or incremental cost is zero, report ROI as unknown. A before-and-after comparison alone cannot establish cause.

The [Blind Spot Review](brief.md#the-service) promises no return. The firm would verify the inputs separately; this calculation does not expand the [permitted financial inputs](decision-log.md#2026-12-20--broader-property-management-and-pilot-measures). See the [fictional calculation](../synthetic/expected-results.md#property-kpi-formula-checks-fictional).

## Which records qualify

Use the same agreed definitions for an approved file export and a read-only data API. Confirm the [source and access rules](mvp-skeleton.md#hybrid-model) before retrieval. The property exercise uses coded maintenance events plus authorized property-level aggregates; custom collection or source work is not assumed.

| Source question | Measurement consequence |
|---|---|
| Does the source preserve each change or only current status? | A current-status report cannot establish earlier assignment, first visit, reopening, move-out or lease history. Flag unavailable measures. |
| Does a timestamp represent a real event, a plan or the time it was entered? | Use the agreed event time and time zone. A planned visit is not a completed visit. |
| Are all pages, periods and aggregate totals complete? | Reconcile rows, distinct records and property-level totals. Hold affected measures on partial results, unexplained differences or stale data. |
| Can codes repeat across properties or associations? | Include business, portfolio and property/association in the record key. Do not merge unrelated records. |
| Can a small group expose a tenant or resident? | Suppress the result or do not report it. Keep individual responses and unit-level delinquency out of reports and AI input. |

Record the source, group, observation date, rule version, counts, exclusions and gaps with every result. With AI turned off, the figures must be identical.

## Pilot measures from coded maintenance events

The [one-week fictional file](../synthetic/work-orders.csv) supports only maintenance calculations. The [larger demonstration](../docs/property-backend.md) uses separate fictional records and also calculates selected monthly measures. Its [historical exercise](../synthetic/expected-results.md#fictional-import-and-history-checks) maps two prepared export layouts at three fixed cutoffs; it does not connect to a business system or accept client files. None of these examples contains client results.

| Measure | Eligible records and calculation | Measure idea adapted | Status and use |
|---|---|---|---|
| Work order volume and status | Distinct requests created; show closed, open and canceled counts. Reopened at least once is a separate overlapping count. | Work-order volume | **Prototype.** Check whether incomplete work is hidden by completion reports. |
| Maintenance response | First acknowledgment minus creation for noncanceled requests, including open ones. | Response time | **Prototype.** Check initial response separately from scheduling. |
| Assignment | First assignment minus creation for closed requests. | Completion time by stage | **Prototype.** Check routing. |
| First visit | First visit minus first assignment for closed requests. | Completion time by stage | **Prototype.** Check scheduling and access. |
| Completion after visit | Final completion minus first visit for closed requests. | Completion time by stage | **Prototype.** Check parts, return visits or closeout. |
| Work order completion | Final completion minus creation for closed requests. | Work-order completion time | **Prototype / proposed pilot.** Compare like requests and show open work separately. |
| Missing first visit | Closed requests without a first visit time ÷ all closed requests × 100. Show counts. | Data quality | **Prototype / proposed pilot.** The one-week example shows counts; the backend adds the percentage. Check recording before changing workflow. |

## Working definitions for the fictional example

**Decision:** Which handoff, if any, merits a change? Review weekly by rental property or condominium association, request type and urgency. Never pool common-area work with rental-unit work. The [event file](../synthetic/work-orders.csv) represents one firm, one routine repair category and one week. Its [expected results](../synthetic/expected-results.md) are known examples, not targets.

- **One event per row.** A request is unique within firm, portfolio, scope and request code. A scope is a property for rentals and an association for condo common areas. Remove identical copies of an event with the same event code within a request. Hold conflicting copies. Count a request once even when assigned twice or reopened.
- **Period.** Start with requests created during the reporting week. Evaluate events through the specified cutoff, excluding the cutoff itself. Use offset-aware event times and elapsed hours, including nights and weekends. Confirm the local week with the firm and compare cohorts with equal time to finish. This weekly intake does not count older outstanding work.
- **Status.** Canceled requests count in volume only. An unfinished request or one reopened without a later completion is open. A reclosed request ends at its final recorded completion; show whether it reopened. Use the first assignment and first visit, regardless of later changes. Acknowledgment is a separate recorded response, not an alias for assignment.
- **Coverage.** Show known / eligible and missing counts per interval. A missing endpoint makes that interval unknown, never zero. A real same-time pair is zero. Investigate contradictory ordering or totals before publication. Do not sum stage medians, infer fault or treat all elapsed time as idle time.
- **Summary.** For known values report the median (middle, averaging the middle pair for even counts) and 90th percentile (P90: sorted value at position 0.90 × count, rounded up, starting at 1). With no known values report unknown. In tiny groups P90 can be the maximum; do not infer a pattern or publish identifiable groups.

### Larger fictional exercise

The [working backend](decision-log.md#2026-12-20--fictional-property-reporting-backend) applies the same weekly rules to 26 intake weeks. The chart compares the last four routine weekly medians with the preceding four for one scope. Show open and reopened counts at each week's cutoff alongside the comparison. Investigate if every recent median exceeds every earlier one; hold the comparison if a median is unavailable. This is a teaching rule, not a target or evidence of a cause.

**Prototype coverage of conditional measures.** The [SQL views](../throughline/sql/metrics.sql) calculate monthly rental occupancy and vacancy, renewal, residential turnover, days to lease, make-ready time, collection rate and satisfaction with response coverage. Use month-end stock for residential turnover, eligible expirations for renewal, completed cycles in the month for duration medians and a 1–5 rating scale. The commercial and mixed-use exercises cover occupancy and vacancy only. No commercial lease turnover or association occupancy is calculated. The catalog below describes engagement eligibility; the prototype does not expand the retired scenario.

The [exercise checks](../synthetic/expected-results.md#fictional-backend-checks) use a demonstration minimum of five requests per weekly group and five observations for a time, cycle, renewal or survey statistic. Withhold related values that would reveal the screened result. The firm would have to confirm its own reporting groups, suppression and audience rules before any live use.

### Monitoring the measures (fictional)

The [Phase 2 decision](decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management) applies these definitions automatically at each accepted cutoff. The [fictional rule file](../synthetic/monitoring-rules.json) holds one rule per measure: the weekly first-visit rule above for rentals and associations, and a monthly rule for occupancy, vacancy, renewal, days to lease, turnover, make-ready time, collection rate and satisfaction. A weekly open-work rule watches routine requests still open at each intake week's own cutoff, so faster closures cannot hide a growing backlog. A monthly rule fires when the latest month is beyond every month of a three-month baseline by more than a margin, or moves in the adverse direction for three months in a row, or for five months in a row, by at least that margin in total. A baseline month more than three margins beyond the baseline median on the adverse side is set aside as extreme. Once 16 months exist, a range break that the same month last year also showed, and that is no worse by more than the margin, is recorded as seasonal without an alert. These four additions follow the [founder's December 21 decision](decision-log.md#2026-12-21--four-fictional-monitoring-rule-changes). Each margin is an exercise setting, never a target, and an organization admin may adjust it within the file's limits. Before any comparison, data checks reconcile new = closed + open + canceled, period totals with weekly sums, known + missing times with eligible closures, occupied + vacant + unknown with stock, and renewals with eligible leases, and confirm the latest period is present. A failed data check holds every comparison for that property. A withheld or unknown period holds the comparison too; it is never filled in or treated as zero. Every check ends as an operational problem, missing information, a withheld result or no action needed, so a quiet week is recorded rather than assumed. The [expected results](../synthetic/expected-results.md#fictional-monitoring-checks) list the worked answers.

### Direction and target status (fictional)

Under the [Phase 4.5 decision](decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis), a report shows two separate answers beside a measure.

- **Direction:** the latest month against the month directly before it. A favorable change or adverse movement needs at least the approved margin: 2 percentage points for occupancy, 1 point for rent collection and [5 points for gross margin](decision-log.md#2026-12-21--phase-45-policy-answers). If the earlier month is missing or held, direction is Unknown. Every other measure shows Not assessed until the founder approves a margin.
- **Target status:** Met, Not met, Not established or Unknown against a target the client stated. ThroughLine never sets the target.

### Services measures for the fictional engagements

| Measure | Definition | Check |
|---|---|---|
| Revenue | P&L revenue accounts for the month | Must equal the job list's invoices for each service line |
| Direct cost | Staff time on client work plus subcontractors | Both must agree between the P&L and the job list. Rent and software are overhead |
| Gross margin | (Revenue − direct cost) ÷ revenue × 100 | The client's own definition is shown beside it when it differs |
| Service-line margin and share | The same formula per service line; line revenue ÷ total revenue × 100 | Locates a change; does not explain it. Never reported per person |

A fall in gross margin counts as a problem when the latest month is more than 2 points below every one of the three months before it, or falls three months running by 2 points or more in total. The founder [approved this size](decision-log.md#2026-12-21--phase-45-policy-answers) on December 21, 2026. It is separate from direction: a fall of 2 to 5 points in one month is No qualifying change for direction, yet the three-month check can still raise a problem. The [worked answers](../synthetic/services/expected-results.md) show each case.

## HappyCo property KPI catalog (provisional)

The user-provided HappyCo guide is written mainly for multifamily operators. It supplies **measure ideas**; the definitions below adapt them to different property types and the historical design. Do not adopt its examples, survey results or target percentages.

### Maintenance operations

| Measure idea | ThroughLine definition and records | Status | Limits |
|---|---|---|---|
| Work-order completion time | Pilot measure above, by request type and urgency. Show median, P90 if useful, and known/eligible counts. | Prototype / proposed pilot | Open work is shown separately. |
| Maintenance response time | Time from request creation to first acknowledged response; if available, separately measure time to first action. | Prototype / proposed pilot | Define response and action distinctly. |
| Work-order volume | Distinct work orders by property, association, type and status. | Prototype / proposed pilot | Volume alone is not a performance result. |
| First-time fix rate | Repairs resolved on the first visit with no linked callback within an agreed window ÷ completed repairs with full follow-up × 100. | Conditional pilot | Needs reliable visit and callback links. |
| Preventive vs. reactive | Count scheduled preventive tasks and unplanned repairs by comparable property and period. Report the ratio and both counts; show unclassified work. | Conditional pilot | Needs consistent work-type codes. A ratio is not a percentage of all work. |
| Common-area maintenance compliance | Scheduled common-area tasks completed by due date ÷ eligible tasks due in period × 100, by association. | Conditional pilot | Needs schedule and completion history. |
| Maintenance cost | Reconciled maintenance spend divided by the agreed residential unit count or commercial rentable area. Keep associations separate. | Later | Needs finance approval, reconciled expense totals and a relevant denominator. |
| Technician productivity | Individual work orders per day or individual quality score. | Excluded | Do not rank staff. Examine process and workload at a safe aggregate level instead. |

### Occupancy, leasing and turnover

| Measure idea | ThroughLine definition and property-type rule | Status | Limits |
|---|---|---|---|
| Occupancy | Residential: occupied dwellings ÷ dwellings with known status × 100. Commercial/mixed-use: leased rentable area ÷ rentable area with known status × 100. | Conditional pilot | Report unknown coverage. Do not compare unit-based and area-based rates. Not applicable to common areas. |
| Vacancy | Residential: vacant dwellings ÷ dwellings with known status × 100. Commercial: vacant rentable area ÷ rentable area with known status × 100. | Conditional pilot | Show unknown status. A rate alone does not establish why space is vacant. |
| Residential resident turnover | Move-outs during the period ÷ agreed residential unit count × 100. State the denominator date and period. | Conditional pilot | Requires move-out records; not directly comparable with commercial lease turnover. |
| Commercial tenant turnover | Leases ending without renewal ÷ eligible leases expiring in the period × 100. | Conditional pilot | Define expirations, renewals and exclusions. Do not count individual tenant performance. |
| Lease renewal | Renewed leases ÷ leases eligible for renewal in the period × 100, separated by property type. | Conditional pilot | Define renewal window and lease type before counting. |
| Days to lease | Median days from active listing to signed lease for leased units or spaces. Show unleased listings as unfinished at cutoff. | Conditional pilot | Separate time to make-ready from market time; use the relevant lease area/type. |
| Make-ready / turnover cycle | Days from move-out or vacancy to documented ready-for-occupancy date, by agreed property type. | Conditional pilot | Requires reliable start and ready events; do not treat a listing date as ready. |

### Collections and financial measures

| Measure idea | ThroughLine definition and records | Status | Limits |
|---|---|---|---|
| Rent collection rate | Aggregate rent collected ÷ aggregate rent due for the agreed rent-bearing properties and period × 100. | Conditional pilot | Requires explicit permission and reconciled property-level totals. No ledger lines, tenant balances, account identifiers or unit-level delinquency. Not association dues. |
| Net operating income (NOI) | Operating revenue minus operating expenses before debt service. | Later | Outside this pilot. Requires separate authorization and reconciled financial records. |
| Maintenance cost per unit/area | Reconciled maintenance charges ÷ agreed unit count or rentable area. | Later | Outside this pilot unless separately agreed; do not mix asset types or expense scopes. |

### Resident and tenant experience

| Measure idea | ThroughLine definition and records | Status | Limits |
|---|---|---|---|
| Resident satisfaction | Average valid rating on an agreed scale, with response count ÷ invitations and period; aggregate by sufficiently large residential group. | Conditional pilot | Use an existing authorized survey. No names, respondent-level data, free-text comments or unsafe small groups. Commercial tenant surveys need a separate definition. |
| Follow-through | Requests updated within an agreed interval ÷ eligible requests, if the system reliably records updates. | Conditional pilot | Define the expected update and interval; report counts and missingness. No individual tenant or staff scoring. |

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

The founder-supplied Deltek handbook suggests business and project measure ideas for a small firm. These are **internal management measures**, not property-owner or resident KPIs. Its examples and benchmarks are not targets. The ideas below are adapted for a property management firm or ThroughLine only when that firm asks and records support them.

| Deltek KPI | Adaptation for a property management firm | Status | Limits |
|---|---|---|---|
| Net revenue growth | Change in reconciled fee revenue between periods, with new and existing portfolios shown separately. | Later | Firm finance only. Not part of client reports. |
| Client profitability | Reconciled fee revenue less direct service cost for one owner, association or portfolio. | Later | Internal. Do not publish owner or board profitability. |
| Employee billable utilisation | Individual billable hours ÷ available hours. | Excluded | Individual productivity and ranking. |
| Deal pipeline relative to bookings forecast | Qualified proposal value ÷ bookings goal for the same period. | Later | Define qualification and goal. |
| Annual revenue per billable resource | Firm revenue divided by the agreed resource count. | Later | Firm-level capacity planning only, never staff ranking. |
| Projects on budget | Budgeted cost ÷ actual cost; show the ratio and direct dollar variance. | Later | Keep project types separate. |
| Time overrun (projects on schedule) | Projects delivered by agreed deadline ÷ eligible projects due × 100. | Later | Include late unfinished projects. |
| Effective billing rate | Project revenue ÷ all project hours, including nonbillable project work. | Later | Internal pricing estimate, not a quoted rate. |
| Project margin | (Project revenue − direct cost) ÷ project revenue × 100. | Later | Do not confuse with revenue divided by cost. |
| Employee turnover rate | Leavers in the period ÷ average headcount × 100, firm-level only. | Later | Never reported by person or by a team of one. |
| Staff growth or decline | Change in headcount ÷ starting headcount × 100. | Later | Headcount alone does not show workload. |
| Employee satisfaction | Aggregate survey results with responses ÷ invitations. | Later | Suppress small groups. No individual responses. |
| Net-new sales | Revenue from new owners or associations ÷ total fee revenue. | Later | Firm-level only. |
| Win rate | Won proposals ÷ decided proposals × 100. | Later | Show open proposals separately. |
| Marketing budget percentage | Agreed marketing spend ÷ fee revenue. | Later | Internal, with included costs defined. |
| Overall profitability | Net profit ÷ revenue × 100 for the firm, reconciled to the ledger. | Later | Internal. |
| Client satisfaction or reference | Clients consenting to be referenced ÷ clients asked. | Later | No names without consent. |

## Industry-agnostic risk and variance measures (proposed)

Authorized as design direction in the [December 26, 2026 founder decision](decision-log.md#2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance) and governed by [policies-agent.md](../agents/governance/policies-agent.md) (`TL-GOV-006`). Status: **Later** (demonstrated with fictional data only in [risk-governance-demo.html](../docs/prototypes/risk-governance-demo.html)).

| Measure | Proposed definition & deterministic guardrail | Status | Limits |
|---|---|---|---|
| Baseline-excluded sample standard deviation (`σ`) and z-score (`z`) | Compute Baseline Mean (`μ`) and Sample Std Dev (`σ`, denominator `n − 1`) strictly on the **prior baseline periods excluding the period under review**. `z = (Current − Baseline μ) ÷ Baseline σ`. Apply an explicit **adverse-direction** flag (`up` or `down`) so favorable moves never trigger risk alerts. | Later | Mark baselines with `< 6` prior periods provisional. If `Baseline σ = 0` (flat baseline), never divide by zero; report `Shift from flat baseline` or `Flat at baseline`. |
| 5-tier ERM Risk Score (`1–100`) | `Impact Sum (Financial + Reputation + Mission/Operations + Compliance, each 1–5) × Likelihood (1–5)`, tagged **Systematic** (market-wide) vs. **Unsystematic** (firm/process-specific) and mapped to Very Low (`1–20`) through Very High (`81–100`). | Later | Live thresholds are strictly client/board-configured (`Not established` until agreed); `±1σ` / `±2σ` bands are a fictional demo template only. |
| Illustrative Risk-Reduction ROI (pre-decision control comparison) | `ALE = SLE × ARO`; `Expected Avoided Loss = ALE × Mitigation %`; `Risk-Reduction ROI = ((Expected Avoided Loss − Cost of Control) ÷ Cost of Control) × 100`. | Later | Pre-decision estimate only, separate from verified post-hoc ROI above. Always label illustrative, never promise a return, and report `Unknown` if cost is zero or any input is missing. |

## Hybrid model in the catalog

- **External (cloud APIs):** Public queries, cleared public material, and isolated allowlisted public regulatory/macroeconomic references (`sec.gov`, `fred.stlouisfed.org`, `bls.gov`, `census.gov`, `hhs.gov`, `hrsa.gov`) only. Do not send client values, denominators, unit lists, findings, private prompts or drafts to cloud AI or external fetches.
- **Source retrieval:** A separate read-only importer may retrieve approved coded events or authorized aggregate values. It cannot change source records or publish reports.
- **Internal (local AI):** After locked Tier 1 calculations are verified, proposed Tier 2 local runtime agents reading strictly through the MCP gateway may organize inputs, surface blind-spot observations, and draft visualizations/explanations. They cannot overturn hard-coded logic, choose a denominator, fill a missing value, or change a measure.

## Excluded

- Individual technician or employee productivity, utilization and rankings.
- Any measure used to screen tenants, decide evictions or make decisions about an individual tenant or unit owner. AI is never used for those decisions.
- Unit-level delinquency in any pilot report.
- ThroughLine's own commercial measures, which stay in [pricing](pricing.md#what-to-measure) and do not appear in client KPIs.
