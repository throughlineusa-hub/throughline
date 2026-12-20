# ThroughLine | Technical Background & AI Architecture

**Version:** 0.4 · **Revision date:** December 19, 2026 · **Status:** Proposed design

ThroughLine is an analytics consulting practice. We help managers decide where work needs attention and measure whether a change helped. We are starting with residential property management.

This report describes a proposed design. A subscriber platform is planned after the pilot. Technology choices remain open. All examples are fictional.

### What to expect each week

**Fictional example.** A manager asks whether assigned repairs need earlier follow-up.

**What needs attention?** Three rental repairs took 8, 10 and 28 hours. A fourth request is still open. A fifth was canceled. The middle completion time of 10 hours says nothing about the open request.

**What evidence supports a decision?** The 28-hour repair took four hours to assign. Another 20 passed before the first visit. Check access and scheduling with staff before proposing a reminder.

**How would we judge a change?** Compare similar requests over equal periods. Check whether completion time falls without more open or reopened repairs. A comparison alone cannot prove the cause.

### Who stands behind the analysis

A ThroughLine analyst checks every finding against the source data and the agreed calculation before release. With the client’s permission, artificial intelligence (AI) agents can flag patterns and draft explanations. Only the client decides what to change.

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

This document explains how ThroughLine proposes to build, test and operate its analytics service. It covers the information we need, how we check it, when AI may assist and who is accountable. We measure process steps, not individual staff performance.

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

One proposed pilot covers rental properties and condominium associations at the same firm. Report rental and common-area work separately. Use the firm’s existing portals for approved owner and board summaries. Other industries illustrate how the method transfers.

---

## 2. Overall technical architecture

### 2.1 System context diagram

The client controls which records enter the review and who receives the findings. ThroughLine is responsible for the analysis. The decision owner is the person with authority to change staffing, spending or operations.

```mermaid
flowchart LR
    A[Client team] -->|Goals and definitions| C[ThroughLine analysis]
    B[Source systems] -->|Approved data| C
    C -->|Weekly report| D[Decision owner]
    D -->|Choice and owner| E[Client workspace]
    E -->|Outcomes| C
```

**Before the first import.** The client approves the source, fields, location, users, retention and deletion. Use coded maintenance events. Exclude personal identifiers, notes, photos and financial records. Limit each owner to their properties and each board to its association.

#### One method, different decisions

| Decision | Fictional examples: evidence, possible action and follow-up |
|---|---|
| Healthcare: hire a receptionist? | One patient waited 8 minutes in line and 24 after nursing. If staff confirm repeated missed handoffs, test a room-ready alert. Compare median wait and overtime on similar shifts. |
| Manufacturing: change a process? | A factory meets production targets while unsold stock grows. Compare output with orders. Test smaller batches and check inventory and late deliveries. |
| Digital marketing: increase ad spending? | A $1,200 campaign reports 60 leads at $20 each. Sales finds 20 duplicates. The 40 unique leads cost $30 each, above the $25 target. Fix tracking and recheck before spending more. |
| Professional services: raise the support fee? | One recurring login problem took 10 of 16 support hours last month. Test a fix before renewal. Compare monthly support hours and missed response deadlines before setting the fee. |

---

### 2.2 System architecture model

The system calculates each measure before an agent can request it. The analyst must be able to trace a chart back to the exact source period and calculation used to produce it.

```mermaid
flowchart LR
    A[Approved import] --> B[Validation and storage] --> C[Verified measures]
    C --> D[Optional AI draft] --> E[Analyst review] --> F[Weekly report]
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

The design must protect each client’s records, expose errors early and give the analyst a reliable way to repeat the work. The following requirements apply regardless of which tools an engagement uses.

##### Platform and operating requirements

| Area | Required behavior |
|---|---|
| Platform design | Separate the rules that translate each client’s fields from the shared calculations. A replacement data source must pass the same tests before it takes over. |
| Security | Verify identity with a second factor. Enforce client, role and property or association scope in the application and database. Encrypt records in transit and storage. Default to read-only access. |
| Monitoring | Check arrival times, row counts, duplicates, missing matches and totals. Alert the analyst when an import fails. Mark the period unavailable until the records reconcile. |
| Storage and deletion | Keep only approved data. Record source versions, calculation rules, exclusions and reviewers. Exclude sensitive content from logs. Revoke access and verify deletion on the agreed schedule. |
| Reliability and recovery | Rerunning an import must not count it twice. Test restoration from a protected backup. Agree on the maximum tolerable interruption and data loss before launch. |
| Capacity and speed | Size the workload by records per period, history retained and simultaneous reports. Time a full run at expected peak volume, including review. Confirm it fits the client’s decision deadline. |
| Local conventions | Confirm the reporting language, time zone, week boundary, units and currency. Preserve original values and record conversions so a local date change cannot silently move an event. |

##### When a control fails

If an access check fails, deny the request and log the reason. If a calculation fails, hold the affected finding. If an AI tool fails, the analyst can continue from verified measures. A missed deadline never justifies publishing an unchecked figure.

---

### 2.3 Component definitions

Each component has one responsibility and a defined output. A client can replace a source or change a reporting tool without changing the meaning of an approved measure.

| Component | Responsibility and output |
|---|---|
| Import and validation | Read an authorized export, map its fields and check totals. Send exceptions to the analyst and store accepted records separately for each client. |
| Calculation engine | Run reviewed database queries, the saved instructions for selecting and counting records. Return the period, counts, units, exclusions, rule version and source reference. |
| Access controls | Check the requester, client, measure and permitted detail. AI tools receive only approved summaries. Suppress small groups and comparisons that could reveal a hidden value. |
| Reporting workspace | Show verified charts and supporting evidence to the analyst. Record the approved report, the client’s decision and subsequent reviews. |

#### 2.3.1 AI agent responsibilities

An **AI agent** is software that can select permitted tools to complete an assignment. **Orchestration** is the set of rules that starts a task, passes its results to the next step and stops it when a limit is reached.

| Role | Permitted work | What the analyst checks |
|---|---|---|
| Discovery | Compare approved summaries with goals and related measures. Flag a change or report no exception. | Did the agent identify the right period and distinguish a real change from a missing report? |
| Investigation | Use a read-only comparison tool to examine counts, rates and coverage. Suggest explanations and tests. | Does each explanation fit the evidence? What observation could rule it out? |
| Reporting | Draft a narrative and propose a chart from approved measures and definitions. | Does each claim match its source? The analyst alone releases the report. |

**Limits.** Set a cost limit and stop on failure. Never use AI for tenant screening, evictions, decisions about an individual tenant or unit owner, or employee rankings. **Fictional example.** Reject “the missing rate rose 50%.” The count rose from two to three, but the rate fell.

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
| Snapshot | One frozen source export | Source, version, capture time, coverage dates and original totals. |
| Rule | One version of a measure | Definition, eligible records, exclusions, calculation and effective date. |
| Result | One measure for a group and period | Snapshot, rule version, audience scope, dates, value, units, eligible and missing counts. |
| Decision | One choice by the client | Baseline result, action, owner, expected effect, cost and review date. |
| Review | One follow-up on a choice | Decision, comparison result, date, actual outcome and next step. |

---

## 3. System construction environments

Development, quality assurance, acceptance and production serve different purposes. Each environment must have its own access rules and credentials. Only production may process authorized live client records.

### 3.1 Development environment

Engineers build and test changes with **synthetic data**: invented records with known answers. Development agents can propose changes. A developer must review the code, run the checks and authorize a release.

#### 3.1.1 Developer workstation

Use an isolated project copy. Record the hardware, operating system, tools and versions needed to repeat the checks on another machine. Recreate the environment from source and compare the fictional results with known answers. Keep credentials, client records and raw interviews out of the project and AI prompts.

#### How AI assists the engineering team

| Stage | Agent assignment | Human responsibility |
|---|---|---|
| Requirements | Draft a rule for the first visit based on approved event definitions. | The process owner confirms how staff distinguish a visit from an assignment. |
| Design | Map fictional requests and events within each property or association. | The engineer checks that repeated codes do not merge unrelated work. |
| Coding | Edit a working copy of the import and calculation code. Explain the change. | The developer reviews logic, permissions and the effect on prior reports. |
| Testing | Run tests for missing results, duplicate events and denied access. | A reviewer compares outputs with independently calculated answers. |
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

**Versioned inputs.** Record the code revision, field mappings, rule definitions, agent instructions and test data. Keep client-specific settings separate from reusable logic. Each test run starts with a clean database.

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

Run the candidate in an isolated environment with the same calculation and permission rules planned for production. Use simulated sources, resettable test records and a destination that cannot send reports to clients.

| Fictional test case | Required result |
|---|---|
| A closed request reopens. | Count it once in its original group. Show it as open until closed again. Preserve earlier events. |
| A total disagrees with the source. | Flag the difference, record the affected period and hold the finding. Never treat missing data as zero. |
| A board requests another association’s totals. | Test the application and database separately. Both must deny access. Return no figures and log the denial. Also test across clients. |
| A label tells an agent to ignore a rule. | Treat the label as data. It cannot change permissions or authorize another tool. |
| Results stay within the agreed range. | With complete records and no other exception, report no action warranted. |
| A draft invents a cause or a figure. | Reject the draft. Identify the unsupported claim and send it to the analyst. |
| An agent stops or exceeds its budget. | Preserve verified figures. The analyst must be able to complete the review without the agent. |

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

**Before launch.** Confirm the approved data location, outside services, retention schedule, access list and recovery test. An engineer releases the accepted version. The analyst verifies the first live totals against the source before sending a report.

**During operation.** Monitor import status, exceptions, review time and delivery deadlines. If a change breaks a calculation, pause affected reports and restore the last verified version. Notify recipients of incorrect figures, issue a dated correction and revisit decisions that relied on them.

**At handover or closeout.** Give the client the agreed measure definitions, reports and decision history in its approved workspace. Revoke unused permissions and confirm which records were deleted and which must be retained.

#### When to expand the service

Compare analyst-only and AI-assisted work on the same approved summaries. Count preparation time, corrections and reviewer effort per accepted report. Separate one-time setup and connection costs from recurring analysis, support, AI, hosting and integration costs.

Expand automation only when it passes the access and accuracy tests and saves enough work to justify its cost. If correcting drafts takes longer than writing them, keep the analyst-led process.

**Contact:** Richard Casimir and Lloyd Walter · throughlineusa@gmail.com
