# ThroughLine | Technical Background & AI Architecture

**Version:** 0.19 · **Revision date:** December 26, 2026 · **Status:** For IT reviewers

This document describes ThroughLine’s data flows, trust boundaries, controls and failure handling for IT and security reviewers.

It assumes working knowledge of relational data, access control and release management. Section numbers follow the build, test and acceptance sequence. Nothing here authorizes a connection, an account or a transfer of client records. The prototype is single-host, uses fictional data only and is not production-certified.

### Implementation status

Treat each section as a proposed design unless the text describes the fictional demonstration.

**What runs today.** A web server bound to the loopback interface, with separate database files per organization and per engagement. Salted scrypt password hashes, optional time-based one-time codes, a 15-minute lockout after five failed sign-ins, and HttpOnly, SameSite=Strict session cookies. File intake, reconciliation, rules-based monitoring and versioned reports run on demand.

**What is proposed.** Read-only source connectors, deterministic `TL-GOV-006` refusal control points ([policies-agent.md](../agents/governance/policies-agent.md)), certified Tier 2 MCP-bounded local runtime agents (data organization, blind-spot observations, and visualization drafting), isolated outbound public regulatory/macroeconomic reference fetches (e.g., `https://www.sec.gov/`), separate environments and a hosted client workspace. None is active.

**What is undecided.** Hosting and jurisdiction, encryption and key ownership, identity provider, subprocessors, recovery objectives and retention periods. The IT security draft tracks these decisions.

### Processing boundary

The hybrid model separates external public work from internal client analysis. Outbound cloud/web requests (including allowlisted public regulatory references) may carry zero client records, prompts or drafts. Internal records stay on approved local infrastructure. Locked Tier 1 deterministic code produces every number and enforces all policy gates—no AI agent can overturn hard-coded logic or infer outside scoped MCP payloads. An analyst approves each release, and the workflow completes without AI.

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

### Worked example used throughout

**Fictional example.** In a maintenance event log, the count of missing visit times rises while the rate falls. Page 5 calculates both. Page 8 traces a result to its events. Page 10 shows how a one-to-many join corrupts the denominator.

---

## 1. Document scope

Approved records enter, and analyst-reviewed aggregates leave. This document covers the components, controls and environments between those two points. The unit of analysis is a process step, never an employee.

### System boundary

**In scope.** Ingestion, field mapping, reconciliation, calculation, access control, analyst review, release, retention, recovery, and development and test controls.

**Out of scope.** Writing to client systems, tenant screening, eviction, decisions about an individual tenant or unit owner, employee ranking, contract terms and pricing.

### What the engagement delivers

| Control | What it protects in a client decision |
|---|---|
| Reusable method | Client mappings translate local fields without changing business rules. Engagement isolation lets teams reuse definitions without sharing records. |
| Verified briefing | Reconcile totals and run three backtests before automation. Deterministic calculations and versioned evidence let a reviewer reproduce a finding and detect drift. |
| Decision record | Independent review challenges unsupported advice. Preserve the approved version so the client can compare later outcomes with the original baseline and assumptions. |

### Where the design applies

**Fictional examples.** Two configurations exercise the same intake, calculation and review path through separate client mappings. The consulting configuration reconciles a monthly income statement to a job list and isolates each engagement. The property configuration reconciles maintenance events and aggregate totals. Units and rentable area remain separate denominators. The [key performance indicator register](kpi-register.md) defines its measures. Neither configuration authorizes client access.

---

## 2. Overall technical architecture

### 2.1 System context diagram

The client controls the records and recipients. The diagram shows the internal path only. External requests use a separate component with no route to internal data.

```mermaid
flowchart LR
    A[Client business] -->|Goals and definitions| C[Internal analysis]
    B[Approved records] -->|Approved data| C
    C -->|Weekly report| D[Decision owner]
    D -->|Choice and owner| E[Client workspace]
    E -->|Outcomes| C
```

**External work.** An outbound component may call an approved cloud API for public research or drafting from cleared sources. A person reviews the payload before transmission and the response before use.

**Private records.** Agree on source, fields, dates, storage, access and deletion. Use an export or a separate read-only data API. For this exercise accept coded maintenance events and authorized property-level aggregates. Rent collection is limited to reconciled rent-due and rent-collected totals by property and period. Exclude tenant balances, transaction ledgers, unit-level delinquency, personal details, addresses, notes, photos and individual survey answers. Limit every audience to its permitted properties or association.

#### Data flows and trust boundaries

| Flow | Direction, content and control |
|---|---|
| Source to importer | Inbound only. Authorized fields and dates, by approved file or read-only credentials. The importer sends no analysis back to the source. |
| Importer to calculation | Internal. Mapped, reconciled snapshots only. A delivery that fails a check is held whole. |
| Calculation to local AI | Optional and internal. Suppressed group summaries, with no source files, credentials or network egress. |
| Analyst to recipient | Outbound after approval. Aggregates within the recipient’s authorized scope, through the client’s channel. |

---

### 2.2 System architecture model

Only the importer holds source credentials. Calculation starts after control totals reconcile. The local AI step is optional, reads a suppressed summary and has no write path to results.

```mermaid
flowchart LR
    A[File or read-only API] --> B[Validation and calculation] --> C[Verified group measures]
    C --> D[Optional local AI draft] --> E[Analyst review] --> F[Weekly report]
    C --> E
```

**Measure definition.** **Fictional example.** Grain: one row per event. Aggregate to one row per request within a property before counting. Numerator: closed requests with a null first visit time. Denominator: all closed requests. Exclude open and canceled requests. A null never becomes zero.

#### What the maintenance log shows

Fictional comparison, November 2026. Both groups cover the same property and repair type. Each includes work requested and closed within its week.

| Request period | Missing time | Closed jobs | Missing share |
|---|---:|---:|---:|
| November 2–8 | 2 | 10 | 20% |
| November 9–15 | 3 | 20 | 15% |

**Finding.** One more request lacked a visit time. The number of closed requests doubled, so the missing share fell from 20% to 15%, a difference of **5 percentage points**.

**Interpretation limit.** A null shows a missing record, not a missed visit. Check whether the time is stored in another system. Elapsed time from request to completion remains measurable where both timestamps are reliable.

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
| Calculation engine | Run reviewed, versioned queries. Return the period, counts, units, exclusions, rule version and source reference. |
| Access controls | Check the firm, recipient and permitted detail. Before local AI or release, suppress small groups and comparisons that might identify a person. |
| Reporting workspace | Show verified charts and supporting evidence to the analyst. Record the approved report, the client’s decision and subsequent reviews. |

#### 2.3.1 AI agent responsibilities

No AI runs in the demonstration. A proposed **AI agent** would run locally with an allowlist of read-only tools over approved summaries. It would have no cloud API access, source retrieval or publishing rights.

| Role | Permitted work | What the analyst checks |
|---|---|---|
| Discovery | Compare approved summaries with goals and related measures. Flag a change or report no exception. | Did the agent identify the right period and distinguish a real change from a missing report? |
| Investigation | Use a read-only comparison tool to examine counts, rates and coverage. Suggest explanations and tests. | Does each explanation fit the evidence? What observation could rule it out? |
| Reporting | Draft text and propose a chart from approved measures. | Does each claim match its source? The analyst checks recipients before release. |

**Limits.** Stop on error or a time or cost limit. Never use AI for tenant screening, evictions, individual tenant or unit-owner decisions, or employee rankings. **Fictional example.** Reject “the missing rate rose 50%.” The count rose from two to three, but the rate fell.

---

#### 2.3.2 Logical database schema

The diagram shows logical entities, not physical tables. A snapshot is an immutable copy of one approved source. Every relationship is confined to one client.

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

Relationships are one-to-zero-or-many. Keys are scoped by client, so the same request code in two clients never joins.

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

Engineers build and test with synthetic data that has independently worked answers. The founder approves a hosted coding assistant for project code, documentation and fictional data only. It must not receive client records, interviews or private analyses. A developer checks the code and authorizes a release.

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

**Fictional example.** Measure: share of closed rental requests with a null visit time. The denominator must count distinct requests, not joined assignment rows.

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

Acceptance confirms definitions, access and recipients in a private preview with fictional records before any live import. The client also signs off the review schedule and action owner. ThroughLine records any changes and repeats the affected tests.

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
