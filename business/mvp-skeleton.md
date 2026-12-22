# ThroughLine | Small business consulting and pilot feature guide

**Internal working design · December 21, 2026.** A minimum viable product (MVP) is the smallest version that can test whether a service helps someone make a decision. For small businesses across industries, start with one recurring decision, an owner who can act and a result that can be checked.

**Current offer:** [Blind Spot Review](brief.md#the-service) for micro and small consulting and professional services firms. Discovery, scope confirmation, the change log and outcome plan are manual. Use the [agreement kit](engagement-kit.md) and [fictional demonstration](../docs/phase-4.5/demo-walkthrough.md). Phase 5 implementation requires separate approval.

**Readiness:** Check engineering against tests and demonstration readiness in a timed rehearsal. One provisional interview does not establish customer validation. Pilot readiness still requires security, permissions and agreement; commercial validation requires observed demand, repeat work and sustainable margin. Property pilot references below document a retired design and fictional exercises only.

See the [business brief](brief.md), [private costing](pricing.md#blind-spot-review), [founder decisions](decision-log.md) and [evidence limits](sources.md). For installation, commands and expected output, use the [machine guide](../docs/running-on-different-machines.md).

## What works today

| Feature | How to use it | Result and limits |
|---|---|---|
| Discovery and scoping | Use the [30-minute interview guide](../discovery/interview-guide.md) and ask about one recent decision. | A manual record of evidence, assumptions and questions, kept in approved storage outside this project. |
| Fictional calculation example | Run the [example](../scripts/pilot_example.py) against the bundled [event log](../synthetic/work-orders.csv). | Checks the event format, duplicates, chronology and status; prints counts, coverage, medians and long waits for two scopes. Compares against [hand calculations](../synthetic/expected-results.md). No client import. |
| Fictional property reporting backend | Follow the [operator walkthrough](../docs/property-backend.md). Run `python3 -m throughline demo` to generate five source files, check them and build a local database and browser report. | Covers 26 maintenance weeks and six months of totals. The [SQL calculations](../throughline/sql/metrics.sql) support a first-visit review and separate property measures. The preview, spreadsheet tables and structured results are internal exercises. |
| Fictional export mapping and history | Run `python3 -m throughline prepare` then `python3 -m throughline ingest`. The prepared inbox contains three cumulative snapshots in two sample CSV layouts. | Maps only pinned fictional records into shared definitions, checks totals and cutoffs, and keeps accepted rows plus source receipts in a separate local history database. No client file, external connection or arbitrary export is accepted. |
| Rebuild dated reviews | Run `python3 -m throughline history`; use `python3 -m throughline review R01 --as-of 2026-09-28` to inspect one accepted cutoff. Run `python3 -m throughline check-history` to audit source receipts and repeat the reports. | The history view distinguishes each cumulative file's row count from distinct events already stored and new records added. Each dated report is reconstructed from that cutoff; a retry adds nothing. The local database is an exercise, not a tamper-proof archive or client workspace. |
| [Phase 1 reporting automation](decision-log.md#2026-12-20--phase-1-fictional-reporting-automation) | After `prepare`, run `python3 -m throughline automate` or use **Run now** in the [Automation Center](../docs/local-workspace.md#automation-center) as `org1.admin`. Inspect with `python3 -m throughline automate --status`. | Checks all three fictional deliveries, loads in order, builds temporary reports and checks them against receipts, a fresh build and worked answers before refreshing the timeline. Shows progress, times and recovery steps. A retry counts only new deliveries. A stopped run keeps earlier verified reports available. Every run first passes [three backtests](../automation-rule.md) in disposable copies; if one fails, the live workflow does not run. On demand, for analyst review only. |
| [Phase 2 KPI monitoring and alerts](decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management) | Use **Alerts** in the [Alert Center](../docs/local-workspace.md#alert-center) as `org1.admin`, or run `python3 -m throughline monitor` (and `monitor --status`). A successful `automate` run starts it too. | Applies the [fictional monitoring rules](../synthetic/monitoring-rules.json) to every verified cutoff and classifies each check as an operational problem, missing information, a withheld result or no action needed. Each alert shows the evidence, calculation, completeness, hypotheses and investigation steps; admins acknowledge, review, resolve or reopen it with an audit trail; employees see their assigned properties only; operators see run health only. Unknown is never zero and thresholds are exercise settings, not targets. Every run first passes three backtests; a repeat adds no duplicate alert. Resolving does not show an outcome improved. On demand, fictional only, no notifications. |
| [Phase 2.5 buyer trust and data integrity](decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity) | **Verify this finding** on any weekly, monthly, review or alert result; `python3 -m throughline.validation`; `python3 -m throughline.recovery`; the [Phase 2.5 checklist](../docs/phase-2.5/README.md). | Rebuilds each result from the verified dated report within the person's scope and shows source, cutoff, calculation and rule versions, counts, numerators and denominators. Holds a finding when a report changed. Independent hand answers check the engines. The founder approved [four rule changes](decision-log.md#2026-12-21--four-fictional-monitoring-rule-changes) (longer trend, seasonal check, robust baseline, open-work rule); one limitation remains for review. A recovery exercise restores a disposable copy. Each alert answers eight plain-language questions. The [integrity assessment](../docs/phase-2.5/integrity-assessment.md) records defects fixed, security evidence and readiness: development and fictional demonstration ready; pilot and production not ready. Not production-certified. |
| [Phase 3 data intake and run orchestration](decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration) | `python3 -m throughline intake prepare`, then **Runs → Run the pipeline** as `org1.admin` or `python3 -m throughline run`; `python3 -m throughline release` before new code replaces the workspace. See the [Phase 3 checklist](../docs/phase-3/README.md). | Takes fictional CSV and XLSX exports from a local intake folder, translates them through a client mapping, holds a bad delivery whole with reasons and fixes, and runs validation, three backtests, reporting, monitoring and the issue report in one recorded, repeatable run. Three fictional client mappings; no uploads, client data, schedules or notifications. |
| [Phase 3.5 continuous engineering and capability registry](decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture) | `python3 -m throughline capabilities check`; specifications in [`agents/`](../agents/README.md); [Phase 3.5 checklist](../docs/phase-3.5/README.md) | Every feature is registered with its own specification and cross-phase tests. The read-only gateway prepares for a future MCP integration but exposes nothing. Specifications grant no permission. |
| [Phase 4 management reporting and analyst review](decision-log.md#2026-12-21--phase-4-management-reporting-and-analyst-review) | **Reports** tab; [Phase 4 guide](../docs/phase-4/README.md); `python3 -m unittest tests.test_reports` | Built with fictional data. Reports arrange verified results and recorded alerts; an analyst approves; approved versions never change. Classification confirmed by the founder; analyst recommendations visible to the admin and analysts only. Phase 5 decision tracking is planned only. |
| [Phase 4.5 reusable engagement analysis](decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis) | **Engagements**, **Methods** and **Incidents** tabs as `advisory.partner`; `python3 -m throughline engagements demo`; [Phase 4.5 guide](../docs/phase-4.5/README.md) and [demo walkthrough](../docs/phase-4.5/demo-walkthrough.md) | A fictional consulting firm with two fictional services clients. Loads their differing exports, finds a falling gross margin in one and no action in the other, and adds a one-page briefing, direction and target status, recommendation records, corrections, disclosure incidents and one outcome check. Consultants reach only assigned engagements. The founder [settled the four policy questions](decision-log.md#2026-12-21--phase-45-policy-answers) on December 21, 2026. No live connection, AI, hosting or client sign-in. |
| [Engagement scope](decision-log.md#2026-12-21--engagement-scope-kickoff-page-tracker-and-goal-view) | **Engagements → Scope and goals** as `advisory.partner`; [guide](../docs/phase-4.5/README.md#9-scope-and-goals) | Built with fictional data. A kickoff page signed by both sides, a tracker of what is delivered, left and extra, and a view of the client's current state, goal and gap. A person sorts every request. No prices, invoices or messages. Word, PDF and further Excel intake is a [plan](../docs/phase-4.5/README.md#file-intake-plan) only; a workload view is on hold. |
| Reproduce and test a report | Run `python3 -m throughline check`, then `python3 -m unittest discover -s tests -v`. | Checks saved outputs against a fresh run. [Backend tests](../tests/test_backend.py) check calculations and reporting; [history tests](../tests/test_history.py) check both layouts, retries, cutoffs, rollback, preserved history and file receipts. |
| Interactive workspace with organization roles | Run `python3 -m throughline serve` and open `http://127.0.0.1:8765`. The [workspace guide](../docs/local-workspace.md) explains the session-variable settings and each fictional role. | Fictional organizations with admins and employees. The server returns only each user's permitted scopes: employees see assigned properties, an organization admin sees and assigns all of that organization's scopes, and operator admins see test reports without client rows. Interactive charts, filters, sortable tables and dated cutoffs. Password sign-in with lockout, optional two-step codes and admin resets; organizations, users, assignments and an audit trail saved in a local accounts database; each organization reads only its own database file. Loopback only. Practice accounts, not client accounts; employee scopes inside an organization are enforced by the application. |
| Keep the workspace running | Run `python3 -m throughline keepalive install` on a Mac (or `keepalive run` in an open Terminal elsewhere), then `python3 -m throughline keepalive status`. See the [workspace guide](../docs/local-workspace.md#keep-the-workspace-running). | Checks the local server's health every 10 seconds, starts it when nothing is listening, restarts a server it started after a crash or 3 failed checks in a row, starts again at login and shows outages, restarts and out-of-date code in the operator's Issues panel. Records stay on this device. Not hosting, backups or outside monitoring. |
| Automated tests and issue reports | Run `python3 -m throughline autotest`, or set `THROUGHLINE_AUTOTEST_MINUTES` while the server runs. | Runs all project checks plus live server checks, including role limits and isolation between organizations. Writes dated JSON and Markdown reports to `build/throughline/issues/` and shows them in the operator's Issues panel. Reports stay on this device; nothing is emailed or posted. Passing checks cover only what they test. |
| Documentation checks | Follow [verify.md](../verify.md) and run the [local checker](../scripts/check_docs.py). | Identifies broken internal links and selected inconsistencies in project scope, model use, fees and publication details. A person reviews meaning and external sources. |
| Stakeholder documents | Use the [playbook](playbook.md) to select one relevant introduction or guide. | IT material remains draft pending hosting and verification. |

**Decided:** The [hybrid model](#hybrid-model) uses cloud APIs for external work and local artificial intelligence (AI) for internal work. Analyst review is required with or without AI.

**Fictional scope.** The [backend decision](decision-log.md#2026-12-20--fictional-property-reporting-backend) covers two rental properties and one condominium association for weekly maintenance. The rentals also have monthly figures. Commercial and mixed-use occupancy are separate denominator exercises outside the proposed engagement. The analyst file contains all six fictional scopes. Choosing a tab changes the display; it does not restrict access. The separate [interactive workspace](../docs/local-workspace.md) does restrict each fictional user to their organization and assigned scopes on the server, as a practice exercise for the access rules below.

**Proposed software:** Cloud APIs for approved public tasks, a separate importer for authorized source data and local AI for internal drafting. All current calculation and ingestion exercises run offline without AI. The history exercise accepts only prepared, pinned fictional files; it is not the proposed client importer. There is no live connection, integrated model, scheduled business import, automatic delivery or subscriber application. The local workspace has practice accounts with passwords for fictional organizations only; it is not a client account system or hosted service.

## Adapting the service to a business

Ask the owner to walk through the last decision. Identify what was known by the deadline, agree on a starting comparison, check the records and present a chart before the next decision. Record the choice, expected effect, review date and actual outcome. Choose timing and permissions with each business.

**Fictional examples.** A retailer could test an earlier reorder for items that run out, checking excess inventory as well as availability. A design firm could review project scope earlier, checking on-time delivery and rework. The [KPI register](kpi-register.md#choosing-a-measure-for-a-small-business) explains what each test requires. These examples illustrate discovery; the proposal below is specific to property management.

## Proposed pilot workflow

Historical property design only. These steps describe the retired scenario for engineering reference.

| Feature and user | Input and action | Output and check |
|---|---|---|
| 1. Qualification — firm principal | Describe a recurring problem, urgency, buyer, budget, decision deadline and alternatives. | Agree on one decision owner, scope, available staff time and review date. If there is no decision to influence, stop. |
| 2. Assessment — analyst and coordinator | Review available field definitions and aggregate reports. Confirm asset types, definitions, source permissions, privacy, cadence, client effort and whether local drafting is permitted. | Readiness and gap list by property type. Proceed only with authorized, reconciled, non-identifying sources and work that fits the fixed offer. |
| 3. Authorized data intake — analyst | Agree on fields, storage, retention, deletion, recipients and source totals. Import coded maintenance events and only approved property-level aggregates. | Versioned snapshot for each source and reporting period. Reconcile dates, records, units/area, rent totals and survey counts. Hold conflicting or incomplete measures. |
| 4. Baseline — analyst and manager | Apply the [KPI register](kpi-register.md). Keep rental, commercial, mixed-use and association measures in their own denominators and periods. | Confirm baseline, coverage, target and a side-effect check. Mark unavailable measures unknown; do not impute. |
| 5. Review — analyst | Review maintenance weekly. Review occupancy, leases, turnover, aggregate rent collection and satisfaction at a suitable monthly or lease-cycle cadence when source updates support it. Check interpretations with staff. | A report with source, dates, units, counts, exclusions, uncertainty, baseline comparison and a next step or “no action warranted.” |
| 6. Release — analyst and firm | Reproduce the numbers, check claims and audience, and review any local AI draft against the evidence. Verify permissions with a fictional preview. | Record report version, reviewer and recipients. Have the firm post approved summaries in its existing portals. Hold an unverified result or an audience with unclear access. |
| 7. Decision and follow-up — manager | Choose whether to test one change. Record the decision, owner, due date, baseline, expected effect, cost, review date and any remaining uncertainty. | Track acceptance, implementation and actual outcome separately in the client's approved workspace. Compare with baseline and side effects. Keep, adjust, stop or collect more evidence. |
| 8. Closeout — firm and ThroughLine | Review findings, delivery hours, costs, corrections and willingness to continue. Return agreed reports and definitions. | Record what helped, what failed and what remains unknown. Revoke access and document retention or deletion. Any continuation needs separate terms. |

**Fictional examples.** A rental repair is assigned in two hours; four more hours pass before the first visit. Check access and scheduling before testing a reminder. A separate monthly property summary shows 44 occupied and 2 vacant homes, with 2 unknown. Keep the 2 unknown out of both occupancy and vacancy denominators. These examples do not establish client outcomes.

## Hybrid model

The [founder decision](decision-log.md#2026-12-20--hybrid-model) separates external work, source retrieval and internal analysis. An **application programming interface (API)** lets software request information or a service. Classify the task and inputs first. A business may allow import and decline AI assistance. A report for an outside reader still requires internal analysis.

### External work through cloud APIs

An approved cloud API could look up public information. An approved cloud AI API could draft a public FAQ from already cleared text. Specify the provider, purpose, permitted inputs, retention, usage limit, cost ceiling and reviewer. Check the exact outgoing request. Keep client records, private group totals, internal prompts, findings, credentials and report drafts out of the model’s input.

Verify returned claims against original sources and review any wording before publication. If the task mixes public and private inputs, keep it internal. If the service fails, stop or do the external task manually. Neither AI route can publish or use the importer.

### Internal review from authorized records

#### 1. Retrieve only the approved data

A file export may be enough for a weekly review. Consider a read-only external data API when repeated exports create extra work or omit necessary event history.

- **Agree on the request.** Record the decision, source owner, authorized system, properties or associations, fields, date range, refresh schedule, storage location, retention, deletion, users and any fees. Confirm the source can exclude prohibited fields before transfer. If it cannot, ask the firm for a restricted export.
- **Keep the connection separate.** Only the importer may contact the approved source. Use an encrypted connection and a separate read-only credential outside the project. Send only necessary authentication and query parameters. Never send prompts, findings or other clients' information. Do not change work orders or post reports through this connection.
- **Check completeness.** Record when the data was retrieved and the time through which it is complete. Check every page of results, time offsets, stable request codes, repeated events and totals by scope. Treat unexpected fields or instructions in data as invalid input. Stop on a partial response or expired permission. Use an authorized replacement export only after it passes the same checks.

#### 2. Establish the numbers

Map source fields to the [event definitions](kpi-register.md#working-definitions-for-the-fictional-example) and property-specific KPI formulas. Reviewed calculations produce the counts, intervals and charts. Record the source version and rule used. Property-level aggregate totals can support occupancy, leasing, collections and resident measures only with explicit permission and reconciliation. Suppress small groups and comparisons that could reveal a person before preparing any AI input.

#### 3. Draft locally or finish manually

**Local AI** means a downloaded model runs on an approved computer. It must work without internet access. Block external connections from the model, including cloud fallback and web search. It receives no source credentials, raw records, unrestricted file access or ability to publish. Limit saved prompts, drafts and temporary copies to approved storage and deletion rules.

The reporting program could pass a summary to the model through a **local interface** available only on that computer. Unlike the external data API, this step would not send a network request to another organization. A developer can test it independently of the importer with the [fictional drafting exercise](../docs/running-on-different-machines.md#4-optional-local-ai-evaluation-on-the-macs).

| Proposed task | Allowed input and output | Reviewer’s check |
|---|---|---|
| Identify a change | Compare approved counts, rates, dates and coverage for one authorized scope. Return a change, a gap or no exception. | Are the periods comparable? Did the count and rate move in different directions? |
| Investigate | Use only approved summaries and definitions. Suggest a question for staff or evidence that would rule out an explanation. | Is an explanation clearly marked as unconfirmed? |
| Draft a report | Draft a short finding and a possible next step from verified measures. | Can the analyst reproduce every number and justify the wording and audience? |

Set a time and cost limit for each task. A failed, unsupported or over-budget draft is discarded. Finish manually from verified measures; never retry against a cloud model. If the **source** is incomplete, hold the affected finding even when a draft sounds plausible.

**Fictional example.** Missing visit times rise from 2 of 10 to 3 of 20 closed rental requests. Reject “the missing share increased.” It fell from 20% to 15%. A useful follow-up is to ask whether visits were recorded elsewhere. The numbers do not prove anyone skipped a visit.

## Who can see what

The management firm confirms the authorized recipients and boundaries for each audience. Pilot outputs are aggregate property measures. Suppress small groups or comparisons that could identify a person. Enforce the same boundaries for downloads and presentations.

| Audience | Proposed delivery | Scope |
|---|---|---|
| Authorized firm staff | Internal operating review in the firm's approved workspace | Only approved property groups, measures, gaps and decisions; separate property types and associations. |
| Landlord or rental owner | Existing owner portal | Only approved measures and aggregates for that owner's properties. No tenant-level records or another owner's totals. |
| Condominium or community board | Existing board portal and management-led presentation | Only that association's approved common-area activity and agreed aggregates. No rental portfolio, unit-level delinquency or another association. |
| Commercial property owner | Existing approved channel | Only approved measures for that owner's building or portfolio. Keep area-based occupancy separate from residential unit rates. |

**Fictional consulting-firm workspace.** For [Phase 4.5](decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis), the firm's partner sees all of its engagements, a consultant only assigned ones until the engagement ends or access is revoked, and an analyst reviews and approves. A consultant cannot change a client's source systems or manage its employees. End clients do not sign in; a person shares the approved briefing. The firm keeps approved results. These rules are practiced with fictional records and need the client's agreement before any real engagement.

**Input exclusions:** No free text, photos, names, contact details, street addresses, personal identifiers, Social Security or driver's license numbers, account numbers, transaction-level ledgers, tenant balances, unit-level delinquency, individual survey responses or survey comments. The sole financial-input exception is an explicitly authorized aggregate of rent due and collected by property and period. The firm retains any lookup. Keep client records and raw notes out of this project and AI prompts.

**Decision limits:** Never use AI for tenant screening, eviction, individual tenant or unit-owner decisions, or employee ranking. The [technical report](technical-background.md#231-ai-agent-responsibilities) explains review responsibilities. The firm decides what to change.

## Acceptance and review

| Test before relying on a feature | Passing behavior |
|---|---|
| External FAQ request uses only cleared text | Inspect the simulated cloud API request. Verify the source, cost limit and human review. No private context or automatic publication. |
| External request includes an internal summary or private instruction | Block the request before transmission. Keep the work internal, even when an eventual recipient is a client. |
| Cloud service fails or exceeds its limit | Stop the external task or complete it manually. Verified internal calculations remain available. |
| Rent collection data are requested | Accept only explicitly authorized, reconciled rent-due and rent-collected totals by property and period. Reject ledger lines, tenant balances, account identifiers or unit-level delinquency. |
| Occupancy or leasing records have unknown units, area or status | Reconcile the eligible denominator and show coverage. Keep the unknown portion out of both occupied and vacant rates. |
| Resident survey group is small or includes comments | Suppress the result or request only an approved aggregate score and counts. Do not send individual answers or free text to the local model. |
| Fictional records, including duplicate, missing and reopened events | Match the [worked example](../synthetic/expected-results.md) and explain exclusions. A missing visit must not erase a known completion time. |
| Conflicting duplicate, mismatched total or unexplained time reversal | Hold the affected calculation, locate the problem, correct the mapping or source and rerun. |
| An API omits a page or repeats it on retry | Detect the gap or repetition against source totals. Repeating a completed import cannot increase request counts. |
| Access is revoked or an unexpected field appears | Stop the import. Do not log sensitive values. Require a corrected, authorized source before proceeding. |
| Wrong client, owner, association or role | Deny access without disclosing totals. Test the delivery destination and any future application and database independently. |
| Network disconnected after a verified import | The local model can draft from the approved summary offline. With networking restored, check that the model still makes no external requests. |
| Local model stopped or AI permission withheld | Complete the report manually with the same figures. No remote AI request or automatic release. |
| No exception or insufficient data | Recommend no change when evidence is adequate and within expectations. If evidence is incomplete, state exactly what is missing instead. |
| Unsupported AI claim, failed tool or exceeded budget | Reject the draft and continue with reviewed calculations. Record corrections and time. |
| End-of-pilot review | Can the manager explain each decision and its evidence? Can the analyst repeat the report within the fixed scope? Compare actual delivery cost with [pricing](pricing.md#what-to-measure). Document unavailable measures and unmet conditions. |

Local checks cover the fictional calculations, source validation, demonstration thresholds, repeat runs and publications. Simulated gaps in the data do not test client permissions. API, AI, access, delivery and client acceptance checks require a later implementation or a review with the firm. A single engagement tests feasibility; it cannot establish causation, repeatability across firms or market demand.

## After the pilot

| Candidate feature | Purpose | Evidence needed first |
|---|---|---|
| Subscriber workspace alongside consulting | Let subscribers filter verified measures, inspect sources, review recommendations and track actions and outcomes. | Repeated user need, permissions by role and portfolio, price and cost evidence. No product or stack is selected. |
| Scheduled imports, alerts and local AI assistance | Reduce repetitive preparation and flag changes for analysts. | Stable definitions, repeatable exports or approved API reads, reconciled totals, failure tests and measured savings after review and rework. |
| Owner financial reporting | Summarize net operating income, expenses and broader financial results. | Separate approval and reconciled financial records. The pilot's only financial input is authorized aggregate rent due/collected totals; no ledgers or statements. |
| Association financial reporting | Compare budget to expenses, reserves, outstanding fees and capital projects. | Confirm who keeps the books and approves access. Unit-level delinquency is restricted to authorized firm staff and board officers; owners receive only permitted aggregates. |
| NOI and property operating-cost reporting | Summarize net operating income and maintenance costs by appropriate unit or area. | Separate approval, ledger reconciliation and financial scope. Not included in the proposed pilot. |
| Association dues and delinquency reporting | Assess association collections or balances. | Outside the pilot. Requires separate authorization, audience controls and decision-log review. No unit-level delinquency for owners. |

Resident-facing services, dispatch automation, staff scorecards and cross-client comparisons are outside the pilot. Revisit the [architecture questions](../architecture/00-system-overview.md) with observed needs before expanding.
