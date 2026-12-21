# ThroughLine | Technical Background & AI Architecture

**Version:** 0.15 · **Revision date:** December 21, 2026 · **Status:** Proposed design

ThroughLine helps small businesses across industries use existing records to decide where work slows down, what to change and whether it helped. Property-management work can cover residential, commercial, mixed-use and association portfolios.

The offline demonstration turns fictional repair histories and property totals into charts and tables. A practice administrator can run and check three dated reports in the local Automation Center, then review rules-based alerts in a local Alert Center and rebuild any result with Verify this finding. A local intake step translates fictional spreadsheet exports, holds a bad delivery whole with reasons and runs the checks, reports and alerts in one recorded step. It accepts only fictional files from a folder on the same computer and keeps the last verified reports available on failure. Live connections and artificial intelligence (AI) integrations are proposed. A subscriber platform is planned after the pilot.

### What to expect each week

**Fictional example.** A manager asks whether assigned repairs need earlier follow-up.

**What needs attention?** Three rental repairs took 8, 10 and 28 hours. A fourth request is still open. A fifth was canceled. The middle completion time of 10 hours says nothing about the open request.

**What evidence supports a decision?** The 28-hour repair took four hours to assign. Another 20 passed before the first visit. Check access and scheduling with staff before proposing a reminder.

**How would we judge a change?** Compare similar requests over equal periods. Check whether completion time falls without more open or reopened repairs. A comparison alone cannot prove the cause.

### Who stands behind the analysis

Our hybrid model uses cloud services for approved external work and local AI for internal analysis. Private findings stay out of cloud AI. A ThroughLine analyst checks every finding and can finish without AI. The client decides what to change.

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

Start with a decision an owner or manager can make. Define the unit of work, the evidence available by the deadline and what a useful change would look like. Measure the process without ranking employees.

### Two ways an investigation starts

**A leader brings a question.** **Fictional example.** A retailer asks when to reorder. Compare stock counts with delivery dates. Test an earlier order and check days out of stock alongside unsold inventory.

**A review exposes a problem.** **Fictional example.** A design firm reports faster delivery, but late projects are still open. Check all projects due, then test earlier scope reviews. Track on-time delivery and rework.

### What the engagement delivers

| Deliverable | What the client can verify |
|---|---|
| Agreed measures | The goal, source, calculation, period and exclusions for each measure. Staff confirm what each field means in daily work. |
| Visual report | Counts alongside rates, comparisons with the starting point, gaps in coverage and a recommended next step in time for the decision. |
| Decision record | The client’s choice, owner, starting point, expected benefit, cost, review date and actual outcome. The record also states what would justify revisiting the decision. |

### Where the design applies

One proposed pilot would cover rentals and condominium associations at one firm. Weekly reports would cover maintenance. With reliable, authorized property summaries, the firm could also review occupancy, leasing, turnover, rent collection and resident satisfaction monthly or by lease cycle. Keep units, rentable area, property types and associations separate. The [key performance indicator register](kpi-register.md) defines these measures. Participation and source access are unconfirmed.

---

## 2. Overall technical architecture

### 2.1 System context diagram

The business controls the records and recipients. The diagram follows a private maintenance review. Public research is a separate external task.

```mermaid
flowchart LR
    A[Client business] -->|Goals and definitions| C[Internal analysis]
    B[Approved records] -->|Approved data| C
    C -->|Weekly report| D[Decision owner]
    D -->|Choice and owner| E[Client workspace]
    E -->|Outcomes| C
```

**External work.** An application programming interface (API) lets software request a service. An approved cloud API could look up public guidance. A cloud AI API could draft public text from cleared sources. A person checks the request, sources and result.

**Private records.** Agree on source, fields, dates, storage, access and deletion. Use an export or a separate read-only data API. For the pilot accept coded maintenance events and authorized property-level aggregates. Rent collection is limited to reconciled rent-due and rent-collected totals by property and period. Exclude tenant balances, transaction ledgers, unit-level delinquency, personal details, addresses, notes, photos and individual survey answers. Limit every audience to its permitted properties or association.

#### Maintenance decisions by audience

| Decision | Fictional examples: evidence, possible action and follow-up |
|---|---|
| Manager: change routing? | Check creation and assignment times for similar repairs. If requests sit unassigned, test a daily queue review. Track assignment time and open work. |
| Coordinator: follow up sooner? | Compare assignments with first visits. Test reminders for unconfirmed appointments. Check time to visit and extra staff effort. |
| Rental owner: question repeat work? | Compare final closures and reopenings at one property. Ask the manager to test a completion check. Monitor repeat work and completion times. |
| Board: review approvals earlier? | Match common-area requests to recorded approvals. If work stalls, test earlier review. Compare elapsed time for similar jobs at that association. |

---

### 2.2 System architecture model

Only the importer can read the business’s data API. After totals reconcile, reviewed rules produce the numbers. With permission, local AI can draft from a checked summary. The analyst can also go straight to review.

```mermaid
flowchart LR
    A[File or read-only API] --> B[Validation and calculation] --> C[Verified group measures]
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

Trace every finding to the source, period and calculation. Choose the route by task and information. A private report remains internal work even when the recipient is a client.

##### Platform and operating requirements

| Area | Required behavior |
|---|---|
| External cloud APIs | Approve the task, provider, inputs, retention and cost limit. Send only cleared material to cloud AI. Block private summaries, internal prompts and drafts. Check outputs before use. |
| Source connections | Keep each firm’s mapping separate. Restrict the importer to authorized sources, fields and dates, including property-level aggregate totals only where approved. Send only read-only authentication and required query parameters. |
| Internal local AI | Require permission. Block external requests and cloud fallback. Keep source files, credentials and publishing tools inaccessible to the model. |
| Security | Verify identity with a second factor. Enforce firm, role and property or association limits in the application and database. Encrypt records in transit and storage. |
| Completeness | Check freshness, all pages of API results, row counts, unit/area denominators, duplicates, missing matches and independent totals. Hold affected measures until sources reconcile. |
| Storage and deletion | Track source and rule versions, exclusions and reviewers. Keep sensitive values out of logs. Include temporary files, prompts and drafts in retention and deletion checks. Revoke unused access. |
| Reliability and recovery | Repeating an import must not increase counts. Test recovery from a protected backup. Agree on tolerable data loss and interruption. |
| Capacity and speed | Test peak volume, memory use and elapsed time through analyst review. Confirm the report arrives before the decision deadline. |
| Reporting conventions | Confirm time zone, week boundary and units. Preserve original event times and check that conversions do not move work into another period. |

##### When a control fails

Deny unauthorized access. Stop a failed external task. Hold findings on bad inputs. If local AI fails, finish manually from verified figures.

---

### 2.3 Component definitions

External services have no access to internal analysis. The importer checks files and data API responses against the same definitions.

| Component | Responsibility and output |
|---|---|
| External requests | Check the approved destination and outgoing fields. Return public material for review. Keep this connection separate from the importer. |
| Import and validation | Read the authorized file, API response or aggregate return. Map events and measures, reconcile totals and separate each firm’s records. |
| Calculation engine | Run reviewed database queries, the saved instructions for selecting and counting records. Return the period, counts, units, exclusions, rule version and source reference. |
| Access controls | Check the firm, recipient and permitted detail. Before local AI or release, suppress small groups and comparisons that might identify a person. |
| Reporting workspace | Show verified charts and supporting evidence to the analyst. Record the approved report, the client’s decision and subsequent reviews. |

#### 2.3.1 AI agent responsibilities

An **AI agent** can select permitted tools for an assignment. Internal agents run locally with approved summaries and read-only comparisons. They cannot use cloud APIs, retrieve records or publish reports.

| Role | Permitted work | What the analyst checks |
|---|---|---|
| Discovery | Compare approved summaries with goals and related measures. Flag a change or report no exception. | Did the agent identify the right period and distinguish a real change from a missing report? |
| Investigation | Use a read-only comparison tool to examine counts, rates and coverage. Suggest explanations and tests. | Does each explanation fit the evidence? What observation could rule it out? |
| Reporting | Draft text and propose a chart from approved measures. | Does each claim match its source? The analyst checks recipients before release. |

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
| Snapshot | One fixed file, API extract or approved aggregate return | Source, version, capture time, coverage dates, unit/area basis and original totals. |
| Rule | One version of a measure | Definition, eligible records, exclusions, calculation and effective date. |
| Result | One measure for a group and period | Snapshot, rule version, audience scope, dates, value, units, eligible and missing counts. |
| Decision | One choice by the client | Baseline result, action, owner, expected effect, cost and review date. |
| Review | One follow-up on a choice | Decision, comparison result, date, actual outcome and next step. |

---

## 3. System construction environments

Development, quality assurance, acceptance and production serve different purposes. Each environment must have its own access rules and credentials. Only production may process authorized live client records.

### 3.1 Development environment

Engineers build and test with **synthetic data**: invented records with known answers. The founder approves a hosted coding assistant for project code, documentation and fictional data only. It must not receive client records, interviews or private analyses. A developer checks the code and authorizes a release.

#### 3.1.1 Developer workstation

Each developer uses a separate project copy and individual access. Record the hardware, system, tools and versions needed to reproduce the fictional checks on the other computer. Share code, definitions and tests. Keep credentials, client records and raw interviews out of the project and AI prompts.

#### How AI assists the engineering team

| Stage | Agent assignment | Human responsibility |
|---|---|---|
| Requirements | Draft a rule for the first visit based on approved event definitions. | The process owner confirms how staff distinguish a visit from an assignment. |
| Design | Map fictional requests and events within each property or association. | The engineer checks that repeated codes do not merge unrelated work. |
| Coding | Propose a mapping from a fictional API response to the same events as an export. | The developer checks allowed fields, duplicate handling and permissions. |
| Testing | Simulate a missing page, a blocked cloud request and an offline model. | A reviewer checks expected totals, denied transfers and the manual reporting path. |
| Maintenance | Suggest fixes from error reports stripped of client details. | The engineer reviews the fix and verifies that it corrects the original failure. |

---

#### 3.1.2 Development infrastructure

**Fictional demonstration.** The program checks 1,143 requests over 26 weeks and six months of property totals. One on-demand run reconciles three cumulative deliveries in two file layouts. It checks the reports against a fresh build and hand calculations. The administrator can inspect a failure and retry without duplicating records. The local history is not tamper-proof. An analyst still reviews findings.

```mermaid
flowchart LR
    A[Reviewed change] --> B[Isolated build] --> C[Automated tests]
    C -->|Pass| D[Release candidate]
    C -->|Fail| E[Return to developer]
```

##### What travels with a change

**Versioned inputs.** Record code, field mappings, rules, fictional data, permitted cloud request fields and model and instruction versions. Keep client settings separate. Repeat the same tests on both computers. Numbers must match even if draft wording differs.

**Registered capabilities.** Each capability, such as intake, monitoring or reporting, has a permanent identifier and its own specification in one registry; a change is tested against every capability that depends on it. An analyst-approved management report is a fingerprinted version that never changes; a correction is a new version with its reason. In a fictional consulting firm, each client engagement has separate storage and only assigned consultants can open it.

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

Simulate exports and cloud APIs. Inspect outgoing requests without contacting real services. Test local AI offline and with networking enabled so unexpected traffic is detectable.

| Fictional test case | Required result |
|---|---|
| Public draft includes internal figures. | Block the cloud request before transmission. Retry only with cleared public material and a reviewer. |
| An aggregate is unauthorized, incomplete or identifying. | Reject source details, reconcile approved totals, show coverage and suppress unsafe groups. |
| A closed request reopens. | Count it once in its original group. Show it as open until closed again. Preserve earlier events. |
| An API page is missing or totals differ. | Hold affected results. Retrieve a complete, authorized copy and reconcile. A retry must not inflate counts. |
| A field or permission changes. | Stop the import. Record the issue without storing the unexpected value. |
| A board requests another association’s totals. | Deny access in the application and database. Log the denial without figures. Also test across clients. |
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

**Before launch.** Confirm the device, access, retention, deletion and recovery test. Check external services, source retrieval and local AI permissions separately. Reconcile the first live totals before sharing any report.

**During operation.** Monitor import status, exceptions, review time and delivery deadlines. If a change breaks a calculation, pause affected reports and restore the last verified version. Notify recipients of incorrect figures, issue a dated correction and revisit decisions that relied on them.

**At handover or closeout.** Give the client the agreed measure definitions, reports and decision history in its approved workspace. Revoke unused permissions and confirm which records were deleted and which must be retained.

#### When to expand the service

Compare manual and local AI drafts using the same approved summaries. Count preparation, corrections and review. Separate setup from recurring analysis, support, local computing, hosting, data access and external cloud API charges.

Expand automation only when it passes the access and accuracy tests and saves enough work to justify its cost. If correcting drafts takes longer than writing them, keep the analyst-led process.

**Contact:** Richard Casimir and Lloyd Walter · throughlineusa@gmail.com
