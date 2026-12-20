# ThroughLine — Architecture questions

**Status:** Proposed design. One firm, one pilot covering rentals and condominium associations. The [feature guide](../business/mvp-skeleton.md) distinguishes available project tools from proposed services. Platform technology choices follow the pilot.

The [Technical Background & AI Architecture report](../business/technical-background.md) shows how a manager could trace a maintenance finding to records and an analyst could complete the review with or without AI. The [KPI register](../business/kpi-register.md) defines the proposed calculations. The [machine guide](../docs/running-on-different-machines.md) covers the tools that actually run.

## Fictional maintenance example

A manager asks whether to change follow-up on assigned repairs. The fictional rental property and condominium association both have a request coded W1. Use firm, portfolio, property or association and request code together. Otherwise, combining unrelated events can create a false timeline and expose another audience's information.

**Fictional example:** Rental W1 was assigned twice. The first assignment was two hours after creation. The first visit came four hours later. Condo W1 was closed, reopened and closed again. Its total duration is 32 hours. Confirm what a recorded visit means before attributing a delay to scheduling.

## Proposed flow

1. Agree on a decision, approved fields, destination, audience, deletion schedule and independent source totals. Keep personal details, notes, photos and financial records out of the pilot.
2. Preserve a fixed export. Map each source to events. Check time offsets, duplicates, missing matches and totals before calculating one result per measure, group and period. Keep incomplete work visible.
3. Grant access only to approved results within the audience's scope. Optional AI can explain approved aggregates. A failed tool must not prevent manual review.
4. An analyst verifies figures, explanations and recipients. The firm uses its existing portals for approved summaries. Do not automate release.
5. Link the manager's decision to its baseline and review date in the approved workspace. Record implementation separately from acceptance and later outcomes.

## What to investigate

| Area | Question to answer before building |
|---|---|
| 01. Frontend | What can each existing portal display? What does the manager present to a board? |
| 02. Backend | What must run on a schedule, and what happens if a report fails? |
| 03. Records and calculations | Does a row represent a request, event or visit? How do we avoid counting reassignments as new jobs? |
| 04. AI tool access | Which approved tools would AI need, and what may each return? |
| 05. AI agent orchestration | Which tasks need reasoning, which need fixed rules, and when should a person review the result? |
| 06. Third-party integrations | Which system holds the history? Can an approved export preserve event times without personal details? |
| 07. Dynamic dashboards | Which charts answer each role's questions using verified metrics? |
| 08. Decisions and KPIs | Who owns each target, what is the baseline and when will results be reviewed? |
| 09. Security and privacy | Can we deny access across firms, properties and associations and verify record deletion? |
| 10. Infrastructure and scaling | Where should the work run, and how will we handle more clients, failures and recovery? |
| 11. Costs | Which hours belong to assessment and setup, which to delivery, and how much time does each audience add? |
| 12. Organizational context | Who approves goals, definitions and relevant decision history as they change? |
| 13. Data quality | How do we detect missing, stale, duplicate or unmatched records? |
| 14. AI evaluation | Can the system identify the longest delay without inventing a cause? |
| 15. Onboarding and maintenance | What can we reuse when the next organization uses different tools? |

## Prototype check for the fictional example

Compare the [fictional events](../synthetic/work-orders.csv) with the [known answers](../synthetic/expected-results.md). A missing first visit must not erase a known completion. Repeated exports must not inflate counts. A conflicting duplicate or reversed interval must block the affected result.

The separate [acceptance checks](../business/mvp-skeleton.md#acceptance-and-review) cover access denial, review, delivery, failure and no-action cases. Repeat them against the proposed implementation before live use. Keep development, quality testing and client preview separate from production; only the latter may use approved live records.
