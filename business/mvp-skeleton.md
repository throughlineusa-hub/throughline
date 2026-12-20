# ThroughLine | Small business consulting and pilot feature guide

**Internal working design · December 20, 2026.** A minimum viable product (MVP) is the smallest version that can test whether a service helps someone make a decision. For small businesses across industries, start with one recurring decision, an owner who can act and a result that can be checked.

**One proposed pilot:** A residential property management firm managing both rentals and condominium associations would consider changing how it assigns or follows up on maintenance requests. Identify the longest measurable interval for comparable requests and check possible explanations. Participation, usable records and outcomes are unconfirmed.

See the [business brief](brief.md), [fixed pilot terms](pricing.md#property-management-pilot), [founder decisions](decision-log.md) and [evidence limits](sources.md). For installation, commands and expected output, use the [machine guide](../docs/running-on-different-machines.md).

## What works today

| Feature | How to use it | Result and limits |
|---|---|---|
| Discovery and scoping | Use the [30-minute interview guide](../discovery/interview-guide.md) and ask about one recent decision. | A manual record of evidence, assumptions and questions, kept in approved storage outside this project. |
| Fictional calculation example | Run the [example](../scripts/pilot_example.py) against the bundled [event log](../synthetic/work-orders.csv). | Checks the event format, duplicates, chronology and status; prints counts, coverage, medians and long waits for two scopes. Compares against [hand calculations](../synthetic/expected-results.md). No client import. |
| Documentation checks | Follow [verify.md](../verify.md) and run the [local checker](../scripts/check_docs.py). | Identifies broken internal links and selected inconsistencies in project scope, model use, fees and publication details. A person reviews meaning and external sources. |
| Stakeholder documents | Start with the [Product Overview](product-overview.md). Use the [general summary](executive-summary-property-management.md) for a management discussion and the [mixed-portfolio summary](executive-summary-property-condos.md) for this proposal. | Editable Markdown and shareable PDFs, including a [technical design](technical-background.md) for reviewers. The [publishing tools](../scripts/pdf/README.md) rebuild and check them on a Mac. |

**Decided:** The [hybrid model](#hybrid-model) uses cloud APIs for external work and local artificial intelligence (AI) for internal work. Analyst review is required with or without AI.

**Proposed software:** An external service for approved public tasks, a separate importer for authorized exports or data APIs and a local drafting tool. The Python example calculates fictional measures offline without AI. There is no live connection, integrated model, account system, automatic delivery or subscriber application.

## Adapting the service to a business

Ask the owner to walk through the last decision. Identify what was known by the deadline, agree on a starting comparison, check the records and present a chart before the next decision. Record the choice, expected effect, review date and actual outcome. Choose timing and permissions with each business.

**Fictional examples.** A retailer could test an earlier reorder for items that run out, checking excess inventory as well as availability. A design firm could review project scope earlier, checking on-time delivery and rework. The [KPI register](kpi-register.md#choosing-a-measure-for-a-small-business) explains what each test requires. These examples illustrate discovery; the proposal below is specific to property management.

## Proposed pilot workflow

The following is a **consulting workflow to confirm with the firm**. The proposed steps can be performed by people. A passing fictional example does not authorize live data.

| Feature and user | Input and action | Output and check |
|---|---|---|
| 1. Qualification — firm principal | Describe a recurring problem, urgency, buyer, budget, decision deadline and alternatives. | Agree on one decision owner, scope, available staff time and review date. If there is no decision to influence, stop. |
| 2. Assessment — analyst and coordinator | Review a blank export layout or the source's field definitions. Confirm which times are real events, who can authorize a connection and whether local drafting is permitted. | Field map and gap list for each portfolio. Identify what can be measured, what needs recording and whether to proceed. Resolve any scope or fee change in writing. |
| 3. Authorized data intake — analyst | Agree on fields, tools, storage, retention, deletion and access. Reconcile the approved export or read-only API response to independent source counts. | Versioned snapshot, meaning a fixed copy for a reporting period. Flag missing matches and duplicate events. Hold affected measures on conflicting records or totals. |
| 4. Baseline — analyst and manager | Apply the [KPI register](kpi-register.md) to comparable work. Separate rentals by property and common-area work by association. Review open, canceled and reopened requests. | Confirm starting values, missing records, target and an unintended effect to monitor, such as more reopened work. Record where there is too little evidence. |
| 5. Weekly review — analyst | Investigate a reported issue and look for less visible changes. Check observations with staff. Compare like request types, urgency and observation periods. | A proposed one-page chart with source, dates, units, counts, exclusions, uncertainty, change from baseline and a next step or “no action warranted.” |
| 6. Release — analyst and firm | Reproduce the numbers, check claims and audience, and review any local AI draft against the evidence. Verify permissions with a fictional preview. | Record report version, reviewer and recipients. Have the firm post approved summaries in its existing portals. Hold an unverified result or an audience with unclear access. |
| 7. Decision and follow-up — manager | Choose whether to test one change. Record the decision, owner, due date, baseline, expected effect, cost, review date and any remaining uncertainty. | Track acceptance, implementation and actual outcome separately in the client's approved workspace. Compare with baseline and side effects. Keep, adjust, stop or collect more evidence. |
| 8. Closeout — firm and ThroughLine | Review findings, delivery hours, costs, corrections and willingness to continue. Return agreed reports and definitions. | Record what helped, what failed and what remains unknown. Revoke access and document retention or deletion. Any continuation needs separate terms. |

**Fictional example.** A rental request is assigned in two hours. Four more hours pass before the first visit. Ask whether an access window, parts or scheduling explains that interval. If follow-up was repeatedly missed, test a check for assignments without a confirmed visit. Compare elapsed time and reopened work before deciding to keep it.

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

Map source fields to the [event definitions](kpi-register.md#working-definitions-for-the-fictional-example). Reviewed calculations produce the counts, intervals and charts. Record the source version and rule used. Keep individual work orders in the approved data workspace. Apply audience limits and suppress small groups and comparisons that could reveal a person before preparing any AI input.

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

The management firm confirms the authorized recipients and boundaries for each audience. Pilot outputs are aggregate maintenance summaries; suppress small groups or comparisons that could identify a person. Enforce the same boundaries for downloads and presentations.

| Audience | Proposed delivery | Scope |
|---|---|---|
| Authorized firm staff | Internal operating review in the firm's approved workspace | Portfolio overview with separate property and association groups, request queues, process delays, gaps and decisions. |
| Landlord or rental owner | Existing owner portal | Only approved maintenance measures for that owner's properties. No other owner's totals or board records. |
| Condominium board | Existing board portal and management-led presentation | Only that association's common-area activity and agreed follow-up. No rental portfolio, private unit details or other association. |

**Input exclusions:** No free text, photos, names, contact details, street addresses, personal identifiers, Social Security or driver's license numbers, account numbers or financial records. Use nonpersonal codes assigned by the firm. The firm retains any lookup. Keep real records and raw notes out of this project and AI prompts.

**Decision limits:** Never use AI for tenant screening, eviction, individual tenant or unit-owner decisions, or employee ranking. The [technical report](technical-background.md#231-ai-agent-responsibilities) explains review responsibilities. The firm decides what to change.

## Acceptance and review

| Test before relying on a feature | Passing behavior |
|---|---|
| External FAQ request uses only cleared text | Inspect the simulated cloud API request. Verify the source, cost limit and human review. No private context or automatic publication. |
| External request includes an internal summary or private instruction | Block the request before transmission. Keep the work internal, even when an eventual recipient is a client. |
| Cloud service fails or exceeds its limit | Stop the external task or complete it manually. Verified internal calculations remain available. |
| Fictional records, including duplicate, missing and reopened events | Match the [worked example](../synthetic/expected-results.md) and explain exclusions. A missing visit must not erase a known completion time. |
| Conflicting duplicate, mismatched total or unexplained time reversal | Hold the affected calculation, locate the problem, correct the mapping or source and rerun. |
| An API omits a page or repeats it on retry | Detect the gap or repetition against source totals. Repeating a completed import cannot increase request counts. |
| Access is revoked or an unexpected field appears | Stop the import. Do not log sensitive values. Require a corrected, authorized source before proceeding. |
| Wrong client, owner, association or role | Deny access without disclosing totals. Test the delivery destination and any future application and database independently. |
| Network disconnected after a verified import | The local model can draft from the approved summary offline. With networking restored, check that the model still makes no external requests. |
| Local model stopped or AI permission withheld | Complete the report manually with the same figures. No remote AI request or automatic release. |
| No exception or insufficient data | Recommend no change when evidence is adequate and within expectations. If evidence is incomplete, state exactly what is missing instead. |
| Unsupported AI claim, failed tool or exceeded budget | Reject the draft and continue with reviewed calculations. Record corrections and time. |
| End-of-pilot review | Can the manager explain a decision and its evidence? Can the analyst repeat the report within agreed effort? Compare actual delivery cost with [pricing](pricing.md#what-to-measure). Document unmet conditions even if the outcome is unknown. |

Only the bundled calculation and document checks run locally. The remaining acceptance checks require a later implementation or a review with the firm. A single engagement tests feasibility; it cannot establish causation, repeatability across firms or market demand.

## After the pilot

| Candidate feature | Purpose | Evidence needed first |
|---|---|---|
| Subscriber workspace alongside consulting | Let subscribers filter verified measures, inspect sources, review recommendations and track actions and outcomes. | Repeated user need, permissions by role and portfolio, price and cost evidence. No product or stack is selected. |
| Scheduled imports, alerts and local AI assistance | Reduce repetitive preparation and flag changes for analysts. | Stable definitions, repeatable exports or approved API reads, reconciled totals, failure tests and measured savings after review and rework. |
| Owner financial reporting | Summarize income, expenses, operating income and maintenance cost. | Approved ledgers, unit counts and reconciled periods. No financial import in the pilot. |
| Association financial reporting | Compare budget to expenses, reserves, outstanding fees and capital projects. | Confirm who keeps the books and approves access. Unit-level delinquency is restricted to authorized firm staff and board officers; owners receive only permitted aggregates. |
| Leasing and occupancy reporting | Show occupancy, vacancy, turnover, renewals and days to lease from approved unit and lease records. | Unit inventory, lease status, move-out and listing dates, owner-level permissions and reconciled counts for each date. Show unknown status separately. |
| Resident experience reporting | Show aggregate satisfaction results and follow-through on service requests. | Authorized survey design, response counts, suppression rules and bias checks. No individual responses. |

Resident-facing services, dispatch automation, staff scorecards and cross-client comparisons are outside the pilot. Revisit the [architecture questions](../architecture/00-system-overview.md) with observed needs before expanding.
