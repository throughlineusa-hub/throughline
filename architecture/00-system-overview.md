# ThroughLine — Architecture questions

**Status:** Discovery. These questions guide interviews and prototypes. Technology choices remain open.

The [Technical Background & AI Architecture report](../business/technical-background.md) explains the proposed design to prospective clients. It uses a fictional factory to show how development agents work with synthetic records and how an analyst can review verified measures with or without AI assistance.

## Fictional healthcare example

A clinic manager asks, “Where are patients waiting?” Map arrival, check-in, rooming, nursing and clinician contact to one visit. Check when the events actually happened versus when someone entered them in the record.

**Fictional example:** The [pilot illustration](../business/overview.md) includes 50 minutes of waiting and 12 minutes of active registration and nursing. The wait after nursing accounts for 24 of 50 waiting minutes (48%). Staff would check clinician availability and the room-ready signal before recommending a change.

## Proposed flow

1. Import approved records and check their quality.
2. Link records in a structured database and calculate agreed metrics.
3. Give authorized staff access to approved results. If approved, AI tools can help explain aggregate findings. Keep patient records out of prompts.
4. Have an analyst verify each finding, including any AI-assisted work, before sharing a weekly report or dashboard with a decision to consider.
5. Record the client's decision and compare later results with the baseline.

## What to investigate

| Area | Question to answer before building |
|---|---|
| 01. Frontend | Where would the owner prefer to review findings: email, a dashboard or a meeting? |
| 02. Backend | What must run on a schedule, and what happens if a report fails? |
| 03. Records and calculations | What does one row represent, and how do we join records without counting work twice? |
| 04. AI tool access | Which approved tools would AI need, and what may each return? |
| 05. AI agent orchestration | Which tasks need reasoning, which need fixed rules, and when should a person review the result? |
| 06. Third-party integrations | Which systems hold the records, and are exports or direct connections available? |
| 07. Dynamic dashboards | Which charts answer each role's questions using verified metrics? |
| 08. Decisions and KPIs | Who owns each target, what is the baseline and when will results be reviewed? |
| 09. Security and privacy | How do we enforce roles, isolate clients and delete records when required? |
| 10. Infrastructure and scaling | Where should the work run, and how will we handle more clients, failures and recovery? |
| 11. Costs | What are the one-time development costs and monthly delivery costs per client? |
| 12. Organizational context | Who approves goals, definitions and relevant decision history as they change? |
| 13. Data quality | How do we detect missing, stale, duplicate or unmatched records? |
| 14. AI evaluation | Can the system identify the longest delay without inventing a cause? |
| 15. Onboarding and maintenance | What can we reuse when the next organization uses different tools? |

## Prototype check for the fictional example

Use synthetic visits. Include a complete visit, a missing arrival time, a duplicate event and an appointment canceled before arrival. Verify the calculations by hand. The report should count missing times separately, exclude canceled visits from on-site waits and flag duplicate events before summarizing.
