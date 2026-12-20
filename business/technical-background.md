# ThroughLine | Technical Background & AI Architecture

**Version:** 0.5 · **Revision date:** December 20, 2026 · **Status:** Proposed design

ThroughLine helps residential property managers decide when a repair needs attention, where work slows down and whether a change to routing or follow-up helped.

This is a proposed design for a consulting service. The current example uses fictional records. Live data connections and local artificial intelligence (AI) are not deployed. A subscriber platform is planned after the pilot.

### What to expect each week

**Fictional example.** A manager asks whether assigned repairs need earlier follow-up.

**What needs attention?** Three rental repairs took 8, 10 and 28 hours. A fourth request is still open. A fifth was canceled. The middle completion time of 10 hours says nothing about the open request.

**What evidence supports a decision?** The 28-hour repair took four hours to assign. Another 20 passed before the first visit. Check access and scheduling with staff before proposing a reminder.

**How would we judge a change?** Compare similar requests over equal periods. Check whether completion time falls without more open or reopened repairs. A comparison alone cannot prove the cause.

### Who stands behind the analysis

A ThroughLine analyst verifies every finding. With permission, a local AI model running on an approved computer could draft text from verified summaries. No cloud AI service receives the work. The analyst can finish without AI. The firm decides what to change.

---

## Contents

| Section | Page |
|---|---:|
| [1. Document scope](#1-document-scope) | 3 |
| [2. Overall technical architecture](#2-overall-technical-architecture) | 4 |
| [2.1 System context diagram](#21-system-context-diagram) | 4 |
| [2.2 System architecture model](#22-system-architecture-model) | 5 |
| [2.2.1 Architectural requirements](#221-architectural-requirements) | 6 |
| [2.3 Component definitions](#23-component-definitions) | 7 |
| [2.3.1 AI agent responsibilities](#231-ai-agent-responsibilities) | 7 |
| [2.3.2 Logical database schema](#232-logical-database-schema) | 8 |
| [3. System construction environments](#3-system-construction-environments) | 9 |
| [3.1 Development environment](#31-development-environment) | 9 |
| [3.1.1 Developer workstation](#311-developer-workstation) | 9 |
| [3.1.2 Development infrastructure](#312-development-infrastructure) | 10 |
| [3.2 Quality assurance environment](#32-quality-assurance-environment) | 11 |
| [3.2.1 Tester workstation](#321-tester-workstation) | 11 |
| [3.2.2 Test infrastructure](#322-test-infrastructure) | 11 |
| [3.3 Acceptance environment](#33-acceptance-environment) | 12 |
| [3.3.1 Production configuration](#331-production-configuration) | 12 |

### Can we trust the first visit times?

**Fictional example.** More repairs lack visit times, yet the missing share fell. Page 5 explains why. Page 8 traces results to events. Page 10 shows how counting a reassignment twice can hide a gap.

---

## 1. Document scope

ThroughLine focuses on full-service residential property management firms with 2–10 employees in Greater Boston and nearby Massachusetts communities. This design shows how to check maintenance records, protect access and evaluate the process without ranking employees.

### Two ways an investigation starts

**A leader brings a question.** **Fictional example.** “Owners say repairs are slow. When should we follow up?” Compare time to assignment, first visit and completion for similar requests. Check which steps the system actually records.

**The weekly review exposes a problem.** **Fictional example.** Completed jobs look faster, but more common-area requests remain open. Check whether approvals or missing records explain the pattern before changing the association’s process.

### What the engagement delivers

| Deliverable | What the client can verify |
|---|---|
| Agreed measures | The goal, source, calculation, period and exclusions for each measure. Staff confirm what each field means in daily work. |
| Weekly visual report | Counts alongside rates, comparisons with the starting point, gaps in coverage and a recommended next step when the evidence supports one. |
| Decision record | The client’s choice, owner, starting point, expected benefit, cost, review date and actual outcome. The record also states what would justify revisiting the decision. |

### Where the design applies

One proposed pilot covers rental properties and condominium associations at the same firm. Report rentals by property and common-area work by association. Use the firm’s existing portals for approved owner and board summaries. Participation and source access are unconfirmed.

---

## 2. Overall technical architecture

### 2.1 System context diagram

The management firm controls which records enter the review and who receives the findings. The decision owner can change the maintenance process. ThroughLine checks the evidence and advises that person.

```mermaid
flowchart LR
    A[Management firm] -->|Goals and definitions| C[ThroughLine analysis]
    B[Work orders] -->|Approved data| C
    C -->|Weekly report| D[Decision owner]
    D -->|Choice and owner| E[Client workspace]
    E -->|Outcomes| C
```

**Where data comes from.** Use a firm-approved file or, if available, a read-only external application programming interface (API). An API lets a separate importer request specified data from the firm’s software. The AI model cannot use that connection.

**Before retrieval.** Agree on fields, period, storage, users and deletion. Accept only coded maintenance events. Exclude identifiers of people, street addresses, notes, photos and financial records. Limit each owner to their properties and each board to its association.

#### Maintenance decisions by audience

| Decision | Fictional examples: evidence, possible action and follow-up |
|---|---|
| Manager: change routing? | Check creation and assignment times for similar repairs. If requests sit unassigned, test a daily queue review. Track assignment time and open work. |
| Coordinator: follow up sooner? | Compare assignments with first visits. Test reminders for unconfirmed appointments. Check time to visit and extra staff effort. |
| Rental owner: question repeat work? | Compare final closures and reopenings at one property. Ask the manager to test a completion check. Monitor repeat work and completion times. |
| Board: review approvals earlier? | Match common-area requests to recorded approvals. If work stalls, test earlier review. Compare elapsed time for similar jobs at that association. |

---

### 2.2 System architecture model

Only the importer can read an approved data API. After the records reconcile, fixed calculation rules produce the numbers. The analyst can go straight to review or request a local draft using a permitted summary.

```mermaid
flowchart LR
    A[Approved file or API read] --> B[Validation and calculation] --> C[Verified group measures]
    C --> D[Optional local AI draft] --> E[Analyst review] --> F[Weekly report]
    C --> E
```

**How the measure works.** **Fictional example.** Each row records an event. Group events by request within the same property. Count closed requests missing a first visit time, divide by all closed requests and multiply by 100. Exclude open and canceled requests from this measure.

#### What the maintenance log shows

Fictional comparison, November 2026. Both groups cover the same property and repair type. Each includes work requested and closed within its week.

| Request period | Missing time | Closed jobs | Missing share |
|---|---:|---:|---:|
| November 2–8 | 2 | 10 | 20% |
| November 9–15 | 3 | 20 | 15% |

**Finding.** One more request lacked a visit time. The number of closed requests doubled, so the missing share fell from 20% to 15%, a difference of **5 percentage points**.

**Recommendation.** Check whether visits were recorded elsewhere or never needed. Missing times cannot establish that visits were missed. Where request and completion times are reliable, the total elapsed time can still be measured.

---

#### 2.2.1 Architectural requirements

Every finding must be traceable to the source, reporting period and calculation. Separate the network access needed to retrieve data from the offline work of interpreting it.

##### Platform and operating requirements

| Area | Required behavior |
|---|---|
| Data connections | Isolate each firm’s field mapping from shared rules. Limit the importer to approved sources, fields and dates. Use read-only credentials. Send only required authentication and request parameters. |
| Local AI only | Block external connections, web searches and cloud fallback. Keep source files, credentials and publishing tools inaccessible to the model. Require separate permission for drafting. |
| Security | Verify identity with a second factor. Enforce firm, role and property or association limits in the application and database. Encrypt records in transit and storage. |
| Completeness | Check freshness, all pages of API results, row counts, duplicates, missing matches and independent totals. Hold the period until the records reconcile. |
| Storage and deletion | Track source and rule versions, exclusions and reviewers. Keep sensitive values out of logs. Include temporary files, prompts and drafts in retention and deletion checks. Revoke unused access. |
| Reliability and recovery | Repeating an import must not increase counts. Test recovery from a protected backup. Agree on tolerable data loss and interruption. |
| Capacity and speed | Test peak volume, memory use and elapsed time through analyst review. Confirm the report arrives before the decision deadline. |
| Reporting conventions | Confirm time zone, week boundary and units. Preserve original event times and check that conversions do not move work into another period. |

##### When a control fails

Deny unauthorized access and record the reason. Hold a finding if its source or calculation fails. If only the local model fails, finish manually from verified figures.

---

### 2.3 Component definitions

The source of a work order can change without changing the meaning of a measure. Both intake methods must pass the same checks.

| Component | Responsibility and output |
|---|---|
| Import and validation | Read the authorized file or API response. Map events, check totals and separate each firm’s records. Send exceptions to the analyst. |
| Calculation engine | Run reviewed database queries, the saved instructions for selecting and counting records. Return the period, counts, units, exclusions, rule version and source reference. |
| Access controls | Check the firm, recipient and permitted detail. Before local AI or release, suppress small groups and comparisons that might identify a person. |
| Reporting workspace | Show verified charts and supporting evidence to the analyst. Record the approved report, the client’s decision and subsequent reviews. |

#### 2.3.1 AI agent responsibilities

An **AI agent** is software that can select permitted tools for an assignment. Here it runs locally with approved summaries and read-only local comparisons. It cannot contact an external service, retrieve work orders or send a report.

| Role | Permitted work | What the analyst checks |
|---|---|---|
| Discovery | Compare approved summaries with goals and related measures. Flag a change or report no exception. | Did the agent identify the right period and distinguish a real change from a missing report? |
| Investigation | Use a read-only comparison tool to examine counts, rates and coverage. Suggest explanations and tests. | Does each explanation fit the evidence? What observation could rule it out? |
| Reporting | Draft a narrative and propose a chart from approved measures and definitions. | Does each claim match its source? The analyst alone releases the report. |

**Limits.** Stop on error or a time or cost limit. Never use AI for tenant screening, evictions, individual tenant or unit-owner decisions, or employee rankings. **Fictional example.** Reject “the missing rate rose 50%.” The count rose from two to three, but the rate fell.

---

#### 2.3.2 Logical database schema

A **schema** describes what one record represents and how it connects to others. **Fictional example.** A snapshot is a fixed copy of an approved maintenance log. Every link must stay within one client.

```mermaid
erDiagram
    REQUEST ||--o{ EVENT : has
    SNAPSHOT ||--o{ EVENT : contains
    SNAPSHOT ||--o{ RESULT : supports
    RULE ||--o{ RESULT : defines
    RESULT ||--o{ DECISION : anchors
    DECISION ||--o{ REVIEW : receives
    RESULT ||--o{ REVIEW : measures
```

Each line connects one parent record to zero or more related records. A request can have several events, but each event belongs to one request.

| Record | One row represents | Key fields and links |
|---|---|---|
| Request | One maintenance request | Portfolio, property or association code and request code. Include type and urgency if available. |
| Event | One recorded step in a snapshot | Snapshot, request, event code, step and time with local offset. |
| Snapshot | One fixed file or API extract | Source, version, capture time, coverage dates and original totals. |
| Rule | One version of a measure | Definition, eligible records, exclusions, calculation and effective date. |
| Result | One measure for a group and period | Snapshot, rule version, audience scope, dates, value, units, eligible and missing counts. |
| Decision | One choice by the client | Baseline result, action, owner, expected effect, cost and review date. |
| Review | One follow-up on a choice | Decision, comparison result, date, actual outcome and next step. |

---

## 3. System construction environments

Development, quality assurance, acceptance and production serve different purposes. Each environment must have its own access rules and credentials. Only production may process authorized live client records.

### 3.1 Development environment

Engineers build and test changes with **synthetic data**: invented records with known answers. Coding assistants work on development materials only. They do not process client reports. A developer reviews the code, runs the checks and authorizes a release.

#### 3.1.1 Developer workstation

Each developer uses a separate project copy and individual access. Record the hardware, system, tools and versions needed to reproduce the fictional checks on the other computer. Share code, definitions and tests. Keep credentials, client records and raw interviews out of the project and AI prompts.

#### How AI assists the engineering team

| Stage | Agent assignment | Human responsibility |
|---|---|---|
| Requirements | Draft a rule for the first visit based on approved event definitions. | The process owner confirms how staff distinguish a visit from an assignment. |
| Design | Map fictional requests and events within each property or association. | The engineer checks that repeated codes do not merge unrelated work. |
| Coding | Propose a mapping from a fictional API response to the same events as an export. | The developer checks allowed fields, duplicate handling and permissions. |
| Testing | Simulate a missing page, an offline model and a denied board request. | A reviewer checks expected totals, holds and the manual reporting path. |
| Maintenance | Suggest fixes from error reports stripped of client details. | The engineer reviews the fix and verifies that it corrects the original failure. |

---

#### 3.1.2 Development infrastructure

The build process must show exactly which change produced a result. A reviewer should be able to start with the same code, calculation rules and fictional records and reproduce the same figures.

```mermaid
flowchart LR
    A[Reviewed change] --> B[Isolated build] --> C[Automated tests]
    C -->|Pass| D[Release candidate]
    C -->|Fail| E[Return to developer]
```

##### What travels with a change

**Versioned inputs.** Record code, field mappings, rules, fictional data and any local model and instruction versions. Keep client settings separate. Compare the same test records on both computers. The numbers must match even if draft wording differs.

**Release candidate.** Package the proposed change and its test evidence together. Assign a version so the quality reviewer can test the exact package that would reach the client. A new edit requires a new build.

##### A test that catches the wrong denominator

**Fictional example.** The manager wants the share of closed rental requests missing a visit time. The denominator, the number we divide by, must count requests rather than assignments.

| Request | Assignments | Visit time | Count as missing? |
|---|---|---|---|
| W1 | 2 | Recorded | No |
| W2 | 1 | Unknown | Yes |
| W3 | 1 | Recorded | No |

**Expected result: 1 of 3 closed requests (33.3%).** A second assignment on W1 does not create a fourth request. Counting assignment rows would give 1 of 4 (25%) and understate the missing share by 8.3 percentage points.

---

### 3.2 Quality assurance environment

Quality assurance (QA) checks whether the proposed release produces the right answer, respects permissions and stops safely when information is incomplete.

#### 3.2.1 Tester workstation

The reviewer needs the release candidate, independent expected answers, a report viewer and test accounts with different permissions. Use fictional organizations to test access across clients. The reviewer must be able to inspect a calculation without relying on the agent’s explanation.

#### 3.2.2 Test infrastructure

Simulate exports and API responses in isolation. Keep test reports away from real recipients. Test local AI both offline and with the computer online so an attempted external request is detectable.

| Fictional test case | Required result |
|---|---|
| A closed request reopens. | Count it once in its original group. Show it as open until closed again. Preserve earlier events. |
| An API page is missing or totals differ. | Hold affected results. Retrieve a complete, authorized copy and reconcile. A retry must not inflate counts. |
| A field or permission changes. | Stop the import. Record the issue without storing the unexpected value. |
| A board requests another association’s totals. | Test the application and database separately. Both must deny access. Return no figures and log the denial. Also test across clients. |
| A source field contains instructions. | Reject unexpected content. It cannot grant access, change a calculation or direct a model. |
| Results stay within the agreed range. | With complete records and no other exception, report no action warranted. |
| A draft invents a cause or a figure. | Reject the draft. Identify the unsupported claim and send it to the analyst. |
| The computer goes offline, then reconnects. | The model uses only the approved summary. Verify that it makes no external requests in either case. |
| Local AI stops or exceeds its budget. | Preserve the figures. The analyst finishes manually without any cloud request. |

---

### 3.3 Acceptance environment

Acceptance is the client’s opportunity to check that the proposed report supports a real decision. Use a private preview with fictional records. The client confirms the definitions, report recipients, review schedule and action owner. ThroughLine records any changes and repeats the affected tests.

**Fictional example: first visit.** A request was assigned at 9 a.m. Without a visit time, the interval is unknown. Add a noon visit to the same test request. The report must now show three hours. Zero in either case fails the test.

#### 3.3.1 Production configuration

```mermaid
flowchart LR
    A[Approved source] --> B[Client workspace] --> C[Verified report]
    C --> D[Analyst release] --> E[Authorized recipients]
```

**Before launch.** Confirm the source, device, access, retention, deletion and recovery test. Check API permission separately from local AI permission. Release the accepted version and reconcile the first live totals before sharing any report.

**During operation.** Monitor import status, exceptions, review time and delivery deadlines. If a change breaks a calculation, pause affected reports and restore the last verified version. Notify recipients of incorrect figures, issue a dated correction and revisit decisions that relied on them.

**At handover or closeout.** Give the client the agreed measure definitions, reports and decision history in its approved workspace. Revoke unused permissions and confirm which records were deleted and which must be retained.

#### When to expand the service

Compare manual and local AI drafts using the same approved summaries. Count preparation, corrections and review per accepted report. Separate setup from recurring analysis, support, local computing, hosting and data API fees.

Expand automation only when it passes the access and accuracy tests and saves enough work to justify its cost. If correcting drafts takes longer than writing them, keep the analyst-led process.

**Contact:** Richard Casimir and Lloyd Walter · throughlineusa@gmail.com
