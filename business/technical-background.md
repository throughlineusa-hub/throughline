# ThroughLine | Technical Background & AI Architecture

**Version:** 0.2 · **Revision date:** December 18, 2026 · **Status:** Proposed design

ThroughLine is an analytics consulting practice for small and growing organizations. We help leaders decide where to invest staff time and money, then measure the result.

### What a client can expect

Every weekly review starts with three questions: **What changed? What evidence supports a decision? How will we know whether it helped?** ThroughLine connects approved records, checks the numbers with staff and presents the findings in a visual report. The client chooses what to do. We record that choice and review the outcome together.

### Who stands behind the analysis

Software calculates the measures. With the client’s permission, artificial intelligence (AI) agents can investigate patterns and draft explanations. A ThroughLine analyst must verify every finding before release. Only the client can authorize a change to its operations.

> **Our standard for evidence.** If we cannot reproduce a figure, we withhold it. If the evidence supports several explanations, we identify the next check that would distinguish them.

### Document approval

This document defines design requirements. The examples are fictional. No approval has been recorded. A signature confirms agreement with this revision; access to client systems requires separate authorization.

| Approver name | Title | Signature | Date |
|---|---|---|---|
| | | | |
| | | | |
| | | | |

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

### Should the factory stop the line?

A plant manager sees more units failing inspection. Page 5 shows how the inspection volume changes the interpretation. Page 8 shows which records support the calculation. Page 10 shows how a reviewer can catch a counting error before it influences the decision.

---

## 1. Document scope

This document explains how ThroughLine proposes to build, test and operate its analytics service. It tells a client what information we need, how we check it, when AI may assist and who is accountable for the result.

### Two ways an investigation starts

**A leader brings a question.** A plant manager sees 18 failed units this week, up from 12. Stopping the line costs production time. Before recommending an adjustment, the analyst must compare the volume inspected, the test conditions and the repair workload.

**The weekly review exposes a problem.** A factory meets its output target while unsold inventory grows. Comparing production, shipments and stock by product can reveal a mismatch that each department’s report misses. The manager can test smaller batches and monitor unfilled orders.

### What the engagement delivers

| Deliverable | What the client can verify |
|---|---|
| Agreed measures | The goal, source, calculation, period and exclusions for each measure. Staff confirm what each field means in daily work. |
| Weekly visual report | Counts alongside rates, comparisons with the starting point, gaps in coverage and a recommended next step when the evidence supports one. |
| Decision record | The client’s choice, owner, starting point, expected benefit, cost, review date and actual outcome. The record also states what would justify revisiting the decision. |

### Where the design applies

The method fits decisions about staffing, production, marketing and contract terms. ThroughLine can work through the client’s existing reporting tools. The proposed first health center pilot would test the method on patient waiting time.

> **Scope of this revision.** This design sets the requirements for a future implementation. ThroughLine and the client must agree on access, reporting deadlines, capacity and recovery targets before live use. Technology choices remain open.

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

**Before the first import.** The client names the decision owner, identifies the source of record and approves the fields, location, users and retention period. Staff can run the calculations internally and provide approved totals when detailed records must stay on site.

#### One method, different decisions

| Decision | Evidence, possible action and follow-up |
|---|---|
| Healthcare: add reception staff? | Compare waits before check-in and after nursing. If staff confirm missed handoffs, test a room-ready signal. Review median wait and overtime together. |
| Community access: change follow-up? | Compare requests, callbacks and bookings. Assign stalled requests to a coordinator. Count how many eligible requests receive a timely offer and flag gaps in the records. |
| Digital marketing: move spending? | Check cookie behavior against consent choices. Match recorded submissions to sales inquiries, fix duplicate events and recheck how many eligible leads have a reliable source. |
| Professional services: change a fee? | Compare contract terms, revisions and labor costs. Test an approval step for extra work. Review unbilled hours, margin and client feedback at renewal. |

> **The client can decline AI assistance.** An analyst can prepare the same measures, review the evidence and deliver the report without sending any information to an AI service.

---

### 2.2 System architecture model

The system calculates each measure before an agent can request it. The analyst must be able to trace a chart back to the exact source period and calculation used to produce it.

```mermaid
flowchart LR
    A[Approved import] --> B[Validation and storage] --> C[Verified measures]
    C --> D[Optional AI draft] --> E[Analyst review] --> F[Weekly report]
    C --> E
```

**How the factory measure works.** One row in the inspection log represents one test. A unit can have several tests. Find each unit’s first completed inspection across its history, then assign that result to the week it occurred. Divide the number of units that failed by the number with a known first result.

#### What the inspection log shows

Fictional inspection log, December 2026. Both weeks cover the same line, product and test. All first results are available. No units were excluded.

| Inspection period | Failed units | Units inspected | Failure rate |
|---|---:|---:|---:|
| December 1–7 | 12 | 600 | 2.0% |
| December 8–14 | 18 | 1,200 | 1.5% |

**Finding.** Six more units failed, yet the failure rate fell by **0.5 percentage points** as volume doubled. Two weeks of inspection results cannot establish a machine fault or tell us how long the repairs took.

**Recommendation.** Keep the line running while the shift lead verifies the test settings and checks the repair queue. If failures cluster around one machine or a recent change in materials, investigate that pattern before scheduling a shutdown.

> **Decision record · December 15.** The plant manager keeps the settings for one week to avoid downtime without raising the failure rate. On December 22, compare December 15–21 with the baseline of 18 failures in 1,200 units (1.5%). Record repair hours separately. Outcome pending.

---

#### 2.2.1 Architectural requirements

The design must protect each client’s records, expose errors early and give the analyst a reliable way to repeat the work. The following requirements apply regardless of which tools an engagement uses.

##### Platform and operating requirements

| Area | Required behavior |
|---|---|
| Platform design | Separate the rules that translate each client’s fields from the shared calculations. A replacement data source must pass the same tests before it takes over. |
| Security | Verify identity with a second factor. Enforce client and role permissions in both the application and database. Encrypt records in transit and storage. Grant read-only access by default. |
| Monitoring | Check arrival times, row counts, duplicates, missing matches and totals. Alert the analyst when an import fails. Mark the period unavailable until the records reconcile. |
| Storage and deletion | Keep only approved data. Record source versions, calculation rules, exclusions and reviewers. Exclude sensitive content from logs. Revoke access and verify deletion on the agreed schedule. |
| Reliability and recovery | Rerunning an import must not count it twice. Test restoration from a protected backup. Agree on the maximum tolerable interruption and data loss before launch. |
| Capacity and speed | Size the workload by records per period, history retained and simultaneous reports. Time a full run at expected peak volume, including review. Confirm it fits the client’s decision deadline. |
| Local conventions | Confirm the reporting language, time zone, week boundary, units and currency. Preserve original values and record conversions so a local date change cannot silently move an event. |

##### When a control fails

If an access check fails, deny the request and log the reason. If a calculation fails, hold the affected finding. If an AI tool fails, the analyst can continue from verified measures. A missed deadline never justifies publishing an unchecked figure.

> **Approval before connection.** The client must agree to the purpose, fields, storage, outside services, access and deletion rules. Live processing remains blocked until those decisions are recorded.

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

**Factory example.** A fictional threshold of 15 failed units prompts a review when the count reaches 18. The comparison tool returns both weeks’ totals. The draft must explain why a higher count can accompany a lower rate.

> **Agent limits.** Every task needs a spending cap, time limit and maximum number of tool calls. Missing evidence, denied access or an exhausted budget stops the task. Return the reason to the analyst. Agents cannot query raw client records, alter source data or publish findings.

---

#### 2.3.2 Logical database schema

A **schema** describes what one record represents and how it connects to other records. This example uses a complete copy of the factory log at a specific time, called a snapshot. Every link must stay within one client.

```mermaid
erDiagram
    UNIT ||--o{ INSPECTION : undergoes
    SNAPSHOT ||--o{ INSPECTION : contains
    SNAPSHOT ||--o{ RESULT : supports
    RULE ||--o{ RESULT : defines
    RESULT ||--o{ DECISION : anchors
    DECISION ||--o{ REVIEW : receives
    RESULT ||--o{ REVIEW : measures
```

Each line connects one parent record to zero or more related records. For example, one unit can have several inspections, but an inspection belongs to only one unit.

| Record | One row represents | Key fields and links |
|---|---|---|
| Unit | One manufactured item | Site and unit identifier. Include the site when numbers repeat across locations. |
| Inspection | One test in one snapshot | Snapshot, event identifier, unit, completion time, test type and outcome. |
| Snapshot | One frozen source export | Source, version, capture time, coverage dates and original totals. |
| Rule | One version of a measure | Definition, eligible records, exclusions, calculation and effective date. |
| Result | One measure for a group and period | Snapshot, rule version, group, dates and counts of failed, eligible and missing results. |
| Decision | One choice by the client | Baseline result, action, owner, expected effect, cost and review date. |
| Review | One follow-up on a choice | Decision, comparison result, date, actual outcome and next step. |

> **Prevent double counting.** Use one complete snapshot for each calculation. Reject duplicate event identifiers within it. If a first result is missing, a later pass cannot replace it. Count affected units and withhold a comparison if the gaps could reverse the conclusion.

---

## 3. System construction environments

Development, quality assurance, acceptance and production serve different purposes. Each environment must have its own access rules and credentials. Only production may process authorized live client records.

### 3.1 Development environment

Engineers build and test changes with **synthetic data**: invented records with known answers. Development agents can propose changes. A developer must review the code, run the checks and authorize a release.

#### 3.1.1 Developer workstation

The developer works in an isolated copy of the project with a code editor, change history, a local test database and a test runner. The workstation must reproduce the reference calculations without a live client connection. Production credentials, patient records and raw interviews stay out of the workspace and AI prompts.

#### How AI assists the engineering team

| Stage | Agent assignment | Human responsibility |
|---|---|---|
| Requirements | Read approved field definitions and draft a rule for which inspection counts. | The process owner confirms how staff distinguish a first inspection from a retest. |
| Design | Use fictional records to map units, events and source identifiers. | The engineer checks that units stay distinct and retests remain traceable. |
| Coding | Edit a working copy of the import and calculation code. Explain the change. | The developer reviews logic, permissions and the effect on prior reports. |
| Testing | Run tests for missing results, duplicate events and denied access. | A reviewer compares outputs with independently calculated answers. |
| Maintenance | Suggest fixes from error reports stripped of client details. | The engineer reviews the fix and verifies that it corrects the original failure. |

> **Limits on development agents.** Allow only the files and test tools needed for the task. Set time, tool and spending limits before work starts. On failure, preserve the proposed changes and the test evidence for a developer. An agent cannot approve or deploy its own work.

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

The manager wants the share of units that failed their first inspection. The denominator, the number we divide by, must count units rather than tests.

| Unit | First inspection | Retest | First result counted |
|---|---|---|---|
| A | Fail | Pass | Fail |
| B | Pass | None | Pass |
| C | Pass | None | Pass |

**Expected result: 1 of 3 units failed (33.3%).** Counting all four inspection events produces 1 of 4 (25%). That answers a different question and must fail the test.

> **Test the week boundary.** Move the retest into the following week. It must add zero first inspections to that week. Filtering by week before finding the first inspection would incorrectly count the retest as a new unit.

---

### 3.2 Quality assurance environment

Quality assurance (QA) checks whether the proposed release produces the right answer, respects permissions and stops safely when information is incomplete.

#### 3.2.1 Tester workstation

The reviewer needs the release candidate, independent expected answers, a report viewer and test accounts with different permissions. Use fictional organizations to test access across clients. The reviewer must be able to inspect a calculation without relying on the agent’s explanation.

#### 3.2.2 Test infrastructure

Run the candidate in an isolated environment with the same calculation and permission rules planned for production. Use simulated sources, resettable test records and a destination that cannot send reports to clients.

| Test case | Required result |
|---|---|
| A unit passes a retest next week. | Count the unit once, in its original week. Preserve the failed first result. |
| A total disagrees with the source. | Flag the difference, record the affected period and hold the finding. Never treat missing data as zero. |
| Another client’s result is requested. | Test the application and database separately. Both must deny access. Return no figures and log the denial. |
| A label tells an agent to ignore a rule. | Treat the label as data. It cannot change permissions or authorize another tool. |
| Results stay within the agreed range. | With complete records and no other exception, report no action warranted. |
| A draft invents a cause or a figure. | Reject the draft. Identify the unsupported claim and send it to the analyst. |
| An agent stops or exceeds its budget. | Preserve verified figures. The analyst must be able to complete the review without the agent. |

> **Release test.** Every required case must pass. Track supported claims out of all claims checked, missed issues out of known issues and false alarms out of no-action cases. Unauthorized access or an incorrect calculation blocks release until the reviewer verifies the fix.

---

### 3.3 Acceptance environment

Acceptance is the client’s opportunity to check that the proposed report supports a real decision. Use a private preview with fictional records. The client confirms the definitions, report recipients, review schedule and action owner. ThroughLine records any changes and repeats the affected tests.

**Example: patient access.** If the first timestamp is check-in, the report must label the wait before check-in as unknown. The clinic manager can then decide whether to sample arrival times. A claim of zero waiting would fail acceptance.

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

> **The client’s test of value.** Did the report change a decision, and did the outcome justify the cost? A clinic needs to know whether shorter waits came with more staff overtime. Compare both with the starting point and check for other explanations. A before-and-after comparison alone cannot establish cause.
