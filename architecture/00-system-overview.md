# ThroughLine — Architecture questions

**Status:** Proposed design for a small-business consulting service, including property managers of residential, commercial, mixed-use and association portfolios. The first proposed pilot is one firm managing rentals and condominium associations, with other KPI groups conditional on available, approved aggregates. The [hybrid model](../business/decision-log.md#2026-12-20--hybrid-model) uses cloud APIs for approved external tasks and local AI for internal analysis. Source retrieval is separate. The [feature guide](../business/mvp-skeleton.md) separates these requirements from what runs today.

The [Technical Background & AI Architecture report](../business/technical-background.md) shows how a manager could trace a maintenance finding to records and an analyst could complete the review with or without AI. The [KPI register](../business/kpi-register.md) defines the proposed calculations. The [machine guide](../docs/running-on-different-machines.md) covers the tools that actually run.

## Fictional maintenance example

A manager asks whether to change follow-up on assigned repairs. The fictional rental property and condominium association both have a request coded W1. Use firm, portfolio, property or association and request code together. Otherwise, combining unrelated events can create a false timeline and expose another audience's information.

**Fictional example:** Rental W1 was assigned twice. The first assignment was two hours after creation. The first visit came four hours later. Condo W1 was closed, reopened and closed again. Its total duration is 32 hours. Confirm what a recorded visit means before attributing a delay to scheduling.

## Proposed flow

1. **Approve the scope.** Agree on asset type, decision, source, fields, period, storage, recipients, deletion schedule, suppression and independent totals. For the pilot, permit coded maintenance events and only the authorized property-level aggregates in the [KPI register](../business/kpi-register.md). The rent-collection exception is limited to aggregate rent due and collected by property and period.
2. **Retrieve approved data.** Accept a restricted export or use a separate importer to read a source through an application programming interface (API). Restrict calls to the agreed system and fields. Only the importer holds read-only source credentials. It cannot change records or send reports.
3. **Verify the snapshot.** Preserve a fixed copy for each reporting period. Check every page, period, unit/area denominator, aggregate total, duplicate and missing match. Map each source to the same definitions. Hold incomplete or conflicting measures.
4. **Prepare a summary.** Enforce the permitted audience and suppress groups that could identify someone. If the firm agrees, local artificial intelligence (AI) may draft internal text from verified, non-identifying aggregates. Block external access, raw records and publication by the model. A local draft must work offline.
5. **Review and follow up.** An analyst verifies figures, explanations and recipients. The firm posts approved summaries in its existing portals. Record the manager’s decision, owner, baseline, expected effect, review date, implementation and actual outcome in the approved workspace.

**External tasks.** A cloud API may serve approved public tasks, such as public research or a public-facing draft. It receives only cleared material. It never receives client records, internal summaries, prompts or drafts.

### What happens when a step fails?

| Condition | Required response |
|---|---|
| No API access | Use a permitted export if it preserves the needed history and passes the same checks. |
| Partial import, changed fields or inconsistent totals | Hold affected figures. Investigate the discrepancy before any analysis or drafting. |
| The firm declines AI, the model fails or a draft invents a cause | Finish from verified figures manually. Never reroute internal work to a cloud AI service. |
| Unclear audience or failed authorization | Withhold the summary. Confirm the recipient and scope before release. |
| Cloud service fails, exceeds its limit or would receive internal material | Stop or complete the external task manually. Block the request before transmission. |
| An aggregate is incomplete, unsafe to report or cannot be reconciled | Omit that KPI, report the gap and continue only with unaffected verified measures. |

## What to investigate

| Area | Question to answer before building |
|---|---|
| 01. Frontend | What can each existing portal display? What does the manager present to a board? |
| 02. Backend | What must run on a schedule, and what happens if a report fails? |
| 03. Records and calculations | Does a row represent a request, event, unit, lease or area total? How do we avoid mixing denominators and periods? |
| 04. AI tool access | How do we prove the internal local model sees only approved summaries and cannot reach the importer, network, portals or cloud services? |
| 05. AI task limits | Which comparisons help the analyst? What time and cost limits should stop a run? |
| 06. External services and integrations | Which cloud APIs are approved for public tasks, and what material may they receive? Can a read-only source return authorized property-level aggregates? What are its permissions, limits, fees and update delays? |
| 07. Dynamic dashboards | Which charts answer each role's questions using verified metrics? |
| 08. Decisions and KPIs | Who owns each target, what is the baseline and when will results be reviewed? |
| 09. Security and privacy | Can we deny access across firms, properties and associations and verify record deletion? |
| 10. Infrastructure and scaling | Can each test machine reproduce the figures? Which approved device could meet the report deadline and recovery requirements? |
| 11. Costs | Which costs belong to setup? Does local drafting save time after checks and corrections? What would a data connection add each month? |
| 12. Organizational context | Who approves goals, definitions and relevant decision history as they change? |
| 13. Data quality | How do we detect missing, stale, duplicate or unmatched records? |
| 14. AI evaluation | Can a draft distinguish missing evidence from no action needed, preserve the numbers and avoid inventing a cause? |
| 15. Onboarding and maintenance | Which tests and measures carry over when another business uses a different system? |

## Prototype check for the fictional example

Compare the [fictional events](../synthetic/work-orders.csv) with the [known answers](../synthetic/expected-results.md). A missing first visit must not erase a known completion. Formula checks cover property aggregates too. Repeated exports must not inflate counts; conflicting or incomplete inputs block affected results.

The [larger offline demonstration](../docs/property-backend.md) builds a local snapshot from five fictional files. Its separate import exercise maps two prepared cumulative file layouts to shared records, reconciles three cutoffs and retains local reporting history. Dated reports are rebuilt from records available at their own cutoff. This does not connect to a business system or authorize client access. The analyst preview includes all fictional scopes. Filtering the display does not enforce client or recipient permissions.

Future tests should compare a file with simulated API pages, including a missing page and a repeated page. Check the local model with the network disconnected and observe network activity when connected. Stop the model and reproduce the same figures manually.

The [local interactive workspace](../docs/local-workspace.md) exercises questions 01, 07 and 09 with fictional organizations: an employee sees only assigned scopes, an organization admin sees all of its scopes and the same scope code in another organization returns nothing. People sign in with passwords and optional two-step codes. Dashboard queries open each organization's own database read-only. These are practice accounts, and employee limits inside an organization are enforced in the application. Automated checks record issues on the same computer.

The [Automation Center](../docs/local-workspace.md#automation-center) exercises the failure part of question 02. Only the fictional property firm's admin can start its fixed workflow in the workspace. A separate importer checks and stores each delivery once. The workflow records each attempt separately, checks draft reports before updating the timeline and preserves the previous reports on failure. A successful run means ready for analyst review. Under the [automation backtest rule](../automation-rule.md), every run first replays the workflow three times in disposable copies and stops before changing anything if a replay fails. A keep-alive on the same computer restarts the local server after a crash and records outages there. The [Alert Center](../docs/local-workspace.md#alert-center) adds rules-based KPI monitoring over the verified cutoffs, with its own three backtests, an append-only alert history in each organization's folder and server-enforced roles. Scheduling business imports, scheduled monitoring, notification channels, hosting and delivering reports remain open questions.

The [acceptance checks](../business/mvp-skeleton.md#acceptance-and-review) cover access denial, review, delivery, failure and no-action cases. Repeat them against the proposed implementation before live use. Keep development, quality testing and client preview separate from production; only the latter may use approved live records.

Every prototype capability is listed in the [capability registry](../agents/agent-registry.md) with its own specification under the [agent rule](../agent-rule.md). The registry describes responsibilities, dependencies and permissions in technology-independent terms; a future coordinator could discover approved capabilities there without reading the code.
