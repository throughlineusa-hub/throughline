# ThroughLine | Glossary

Use the [feature guide](../business/mvp-skeleton.md) to see which features work today. The terms below also describe proposed controls for approved external services, reading records and drafting internal reports locally.

| Term | Meaning in this project |
|---|---|
| Operational stage (Stages 0–7) | The logical order ThroughLine executes for a client—starting with Stage 0 Governance/Policy and Stage 1 Data Intake, Screening & Organization first, and closing at Stage 6 Continuous Learning—distinct from historical build phases (`Phase 0`–`4.5`). |
| Continuous Learning Engine (`TL-ANL-008`) | Stage 3/6 capability (fictional Tier 1 prototype operational in `throughline/learning_engine.py`; live client activation proposed) that discovers predictive blind spots inside each client's boundary, grades its own prior forecasts via an always-on Calibration Ledger, and proposes backtested rule/model upgrades for human approval. |
| Calibration ledger | An always-on, append-only scoreboard (`calibration.sqlite` with SQLite immutability triggers) that constantly compares prior forecasts and early-warning signals against newly verified records (not restricted to fixed monthly cutoffs), measuring accuracy and false-alarm rates over time. |
| Sandbox MCP Adapter (`TL-GOV-002`) | Stage A offline in-process adapter (`throughline/mcp_sandbox.py`) speaking JSON-RPC 2.0 MCP frames on fictional data behind `TL-GOV-006` and `capabilities.Gateway`, proving tool allowlists, delegated scope, sensitivity-tier routing, step/payload caps, and sanitized audits before any live network transport exists. |
| Sensitivity-tiered AI routing (`CP-AI-001`) | ThroughLine's inference routing rule: High-Sensitivity / Regulated Data stays strictly on local AI servers (zero cloud egress), while Standard-Sensitivity Small-Business Operational Data may optionally use an opt-in, single-tenant, zero-data-retention / no-vendor-training enterprise cloud AI endpoint only with explicit written client consent. Consumer cloud AI and cross-client weight training (`CP-AI-002`) remain blocked. |
| Walk-forward backtesting | Testing a forecast model on a client's past before trusting it on the future—hiding later historical periods, forecasting them from earlier ones, and measuring actual error so unreliable models stay suppressed. |
| Lead-lag divergence | A statistical pattern where a shift in one measure consistently appears before a change in another (for example, extra requests spiking before gross margin falls) or two paired measures split apart. Always labeled as an association to investigate, never a proven cause. |
| Tiered workflow autonomy | Allowing negotiated low-risk operational tasks agreed in writing with a client to run automatically under deterministic guardrails, while always requiring explicit human approval for bottom-line decisions, rule/model promotions, and client report releases. |
| Single-tenant cloud storage vs. shared model training | Storing files in Google Workspace or Microsoft OneDrive isolates one business from another; training shared AI model weights on Client A's records risks leaking confidential patterns into Client B's outputs and breaching NDAs (`CP-AI-002`). |
| Quarter-end value | The final monthly reading in a quarter. For example, September margin is neither an average of three percentages nor the margin on all quarterly revenue. |
| Prior-window sample deviation (σ) | How much earlier values typically vary around their mean. Divide the sum of squared differences by the number of earlier observations minus one, then take the square root. Exclude the current period. |
| Signed z-score | The current value minus the prior mean, divided by σ. A negative score means below average. Whether that is adverse depends on the measure. |
| Markdown (`.md`) | Plain text with formatting marks for titles, lists, links and tables. |
| JSONC | A settings format that allows comments. OpenCode reads `opencode.jsonc` for project settings. |
| Git | A tool for recording versions of project files. A saved version is called a commit. |
| Private GitHub repository | A shared copy of project history limited to invited users. It can carry code, documents and fictional tests between the founders' Macs. It is not a client workspace. |
| Commit ID | The identifier of one saved version. Compare it on two machines before investigating different results. |
| Environment | The hardware, operating system, tools and settings available to run a program. |
| Portability | How easily the same source runs in another environment. The fictional calculation uses standard Python; the PDF builder needs Mac frameworks. |
| Dependency | Something a program needs to run. The PDF builder needs the PDFKit framework supplied by macOS. |
| Server | A program that waits for requests and answers them. `python3 -m throughline serve` starts a local server for the fictional workspace. |
| Front end and back end | The front end runs in the browser: pages, buttons and charts. The back end runs on the server: it checks who is asking and returns only their data. |
| API endpoint | One address a program calls for data, such as `/api/maintenance?scope=R01`. The workspace page calls endpoints rather than reading the database itself. |
| Session (environment) variable | A named setting a terminal passes to the programs it starts, such as `THROUGHLINE_PORT=8800`. It lasts for that terminal session unless saved in a file such as `.env`. |
| Loopback address | An address that reaches only the same computer, such as 127.0.0.1 or localhost. The workspace refuses any other address. |
| Password hash | A one-way scramble of a password, stored instead of the password. The workspace uses scrypt with a random salt, so two people with the same password still get different hashes. |
| Two-step sign-in | A second check after the password: a six-digit code from an authenticator app that changes every 30 seconds (time-based one-time password, TOTP). |
| Lockout | Refusing further sign-in attempts for a while after repeated wrong passwords. The workspace locks an account for 15 minutes after 5 failures. |
| Audit trail | An append-only record of who did what and when, such as sign-ins, resets and assignment changes. The database refuses edits and deletions to it. |
| Database-level isolation | Keeping each organization's records in its own database file, so a query for one organization cannot reach another's file. |
| Role-based access | Permissions given by role rather than by person. In the workspace, an organization admin sees all of its properties and an employee only assigned ones; the server enforces both. |
| Auto-test | A script that runs checks without a person and records the result. `python3 -m throughline autotest` writes an issue report for the admin team on this device. |
| Backtest | Replaying an automation on the same inputs in a disposable copy and checking the result against known answers before the real run. Every reporting run passes three backtests first ([automation rule](../automation-rule.md)). |
| Monitoring rule | A fixed, written test on a measure. The R01 first-visit rule fires when every one of the last four weekly medians is above every one of the four before them. Rules live in [monitoring-rules.json](../synthetic/monitoring-rules.json). |
| Baseline | The earlier periods a new value is compared with, such as the three months before the latest month. A baseline describes the property's own history; it is not a target. |
| Threshold (margin) | How far beyond the baseline a value must be before a rule fires. In ThroughLine's exercise it is a teaching setting an admin may adjust, never a goal. |
| Alert | A check that needs a person: an operational problem, missing information or a withheld result. A check with no alert is recorded as no action needed. |
| Held comparison | A comparison that is not made because a period is unknown, withheld or fails a data check. The alert says what is missing instead of guessing. |
| Hypothesis | A possible explanation to test, such as "visit times may be recorded late." The Alert Center labels these so they are never read as findings. |
| Alert lifecycle | The states an alert moves through: new, acknowledged, under review, resolved and reopened. Resolving records that the review is finished; it does not show the outcome improved. |
| Idempotent | Giving the same result however many times it runs. Monitoring the same cutoffs again adds no alert and no evidence. |
| Fingerprint (digest) | A short code computed from content (SHA-256). If any character of recorded evidence changed, its fingerprint would differ, so the backtests can prove nothing was rewritten. |
| Database trigger | A rule inside the database that runs on a change. Triggers refuse any edit or deletion of alert evidence and the audit trail. |
| Traceability | Being able to follow a number back to its source file, reporting cutoff, calculation version and rule version. **Verify this finding** shows this for every ThroughLine result. |
| Independent check | Comparing a result with an answer worked out another way, such as by hand. Running the same code twice only proves it is consistent, not correct. |
| Rule limitation | A case where the code follows the written rule exactly, but the rule misses something a careful reviewer would want, such as a seasonal dip. It needs a founder decision, not a bug fix. |
| False alarm and miss | A false alarm (false positive) flags something that needs no action; a miss (false negative) stays quiet about something that does. The validation counts both against a reviewer's view. |
| Floating point | How computers store decimals in binary. 94.0 − 94.6 comes out as −0.5999…, so ThroughLine compares reported decimals with Python's `Decimal` at thresholds. |
| Zero denominator | Dividing by nothing, such as collection with no rent due. ThroughLine returns unknown, using SQL's `NULLIF(x, 0)`, never 0% or 100%. |
| Session revision | A counter of security events for an account. A password reset or disable raises it, so sessions opened earlier stop working at once. |
| Recovery time and data loss | How long it takes to be working again after damage, and what was written after the last good copy and is gone. |
| Readiness | Whether the evidence supports a use: development, fictional demonstration, pilot or production. Each needs its own evidence. |
| Seasonal pattern | A change that repeats at the same time each year, such as a summer dip in occupancy. ThroughLine compares with the same month last year once 16 months exist, and records a matching dip without an alert. |
| Robust baseline | A baseline that one unusual month cannot distort. ThroughLine sets aside a month more than three margins beyond the baseline median on the adverse side. |
| Open work | Requests not yet closed. Closure times count only finished jobs, so ThroughLine watches how many requests from each week are still open at that week's cutoff. |
| Client mapping | A file that translates one client's column names, codes, date formats and units into ThroughLine's standard records. It holds no business rules: "On Site" becomes `visited`, but what counts as slow is decided elsewhere. |
| Quarantine | Holding a whole delivery aside with plain-language reasons and what to fix, so nothing from it is loaded. A partly loaded delivery would mix good and bad weeks without anyone noticing. |
| Idempotent | Giving the same result however many times it runs. Sending the same FixDesk export twice adds no work orders and no alerts. |
| Resumable run | A run that can be stopped part-way, for example by a power cut, and finished by the next run without losing or doubling anything. |
| Run orchestrator | The program that runs intake, validation, three backtests, reporting, monitoring and the issue report in order, one run per organization at a time, recording each stage. |
| Release | A copy of the code that passed the pre-release check. The keep-alive runs the workspace from the current release, so an untested edit never reaches it. |
| Excel serial date | How a spreadsheet stores a date: the number of days since December 30, 1899. 46266 is September 1, 2026. |
| Health check | A quick request that asks a server whether it is working. The keep-alive asks `/api/health` every 10 seconds. |
| Keep-alive | A small program that keeps the workspace running: it starts the server when nothing answers, restarts one it started after a crash or 3 failed health checks, and records outages on the device. |
| Login agent | A definition the Mac runs when you sign in. `python3 -m throughline keepalive install` adds one for the keep-alive; `keepalive uninstall` removes it. |
| Reporting run | One attempt to check, load and report the prepared fictional deliveries. `python3 -m throughline automate` records a new attempt even if every delivery was already accepted. |
| Lock | A way for programs to take turns. While one reporting run owns the lock, another cannot start in the same folder. The file can remain after the lock is released. |
| Staging | Building an output in a temporary location so it can be checked before anyone follows a link to it. The automation stages all three dated reports before updating the timeline. |
| Standard library | The collection of features installed with a programming language, such as Python's CSV reader. |
| Push | Sending local Git commits to a remote repository. A local commit saves the work on this computer; pushing shares the commits with the remote. |
| Renderer | A program that turns source material into a finished document. Our PDF renderers lay out the text, tables and diagrams from Markdown. |
| Decision log | A record of what was decided, by whom, why and when to reconsider. ThroughLine's project log is separate from clients’ decision records. |
| Repository | The project files and the version history Git manages. |
| Product overview | A standalone introduction to an offering. It explains who it helps, how it works and when to use it. |
| Scope card | A short record of the decision, included work, exclusions and acceptance criteria. The buyer explains the package back before work starts. |
| Executive summary | A short account of a specific report, proposal or offer. It highlights the main finding or recommendation, the evidence, tradeoffs and the decision requested. |
| MVP | Minimum viable product: the smallest service or product that can test a useful decision. Here, one firm's maintenance review covers two portfolios. |
| Data-readiness assessment | A check during setup of whether approved records contain reliable information for the decision. |
| Work order | A request to perform maintenance. One request can have many recorded steps, including reassignments. |
| Scope | The records an analysis or recipient is allowed to include. A rental owner may see one property; a board sees only its association’s common-area work. |
| Common area | A shared part of a condominium property, such as a lobby, roof or elevator. Its repairs are tracked separately from rental-unit work. |
| Event | One recorded step, such as assigning a repair. Two assignments of one request are two events, but still one work order. |
| Snapshot | A fixed copy of records as of a stated cutoff. It lets an analyst reproduce the same report after the source changes. The history exercise accepts fictional snapshots only. |
| Cumulative export | A file set that repeats earlier records and includes newer records through its cutoff. Compare it with the saved history so retries do not add the same records again. |
| Cutoff | The exact end point for a reporting period. A record at the exclusive cutoff is not included in that period. |
| Timestamp | The date and time a step occurred, including its time zone or offset. It may differ from when someone entered it. |
| Median | Middle of sorted values, averaging the middle pair if there is an even number. The median of 8, 10 and 28 hours is 10 hours. |
| P90 | The 90th percentile. For this project, sort known durations and take the value at 90% of the count rounded up, counting from 1. |
| KPI | Key performance indicator: a measure chosen to track progress toward a decision or goal. |
| Status label | The [KPI register](../business/kpi-register.md#how-to-use-the-catalog) distinguishes prototype, proposed pilot, conditional pilot, later and excluded. A measure tested on fictional records can also be proposed for the pilot. |
| Benchmark | A comparison value reported by another organization. ThroughLine uses vendor sources only to suggest measures, not to choose customer targets. |
| Target | A value a firm sets after reviewing its own history and decision. |
| Baseline | The starting value measured before a change, such as hours spent preparing a report each week. |
| Balancing measure | A check for an unintended consequence, such as whether repairs reopen more often when they are closed faster. |
| SQL | Structured Query Language: a way to ask a database for results, such as how many requests closed at one property. |
| Backend | The code behind the report. In the [fictional exercise](../docs/property-backend.md), Python checks the exports and SQL calculates the measures. |
| Data pipeline | A repeatable sequence of steps. In the history exercise, prepare fictional exports, map two layouts, validate, reconcile, load new records, calculate, screen and rebuild a dated report. Data engineering makes those steps dependable. |
| ETL | Extract, transform, load: read source files, convert them to shared record definitions, then store checked records. The project simulates this only with pinned fictional files. |
| Mapping | Converting one source's column names and values to shared business definitions without changing what each record means. |
| Idempotent retry | Repeating a checked delivery without changing stored totals. The history exercise recognizes an already loaded cutoff and adds no records. |
| Transaction | A database operation that commits all checked changes together or rolls them all back on failure. |
| Append-oriented history | A workflow that adds newly seen records without updating prior rows. The local exercise checks its history, but the file is not tamper-proof. |
| Source fingerprint | A SHA-256 digest that detects whether a saved exercise file changed. It is not a signature, permission check or protection against a person who can edit the database. |
| As-of report | A report reconstructed using only records accepted by a stated cutoff, so a later delivery does not provide hindsight. |
| SQLite | A database engine that reads and writes a file locally. Python's `sqlite3` module runs the exercise without a separate server. |
| Grain | What one row means. An event, a whole request and one property's monthly totals each have different grain. |
| Composite key | Several fields that identify one row together. Within the fictional firm, a scope, request code and sequence identify an event. |
| SQL view | A saved query you can read like a table. `request_facts` returns one row per request at the weekly cutoff. |
| Window function | A calculation across related rows that preserves each row. Ranking waits within a property, week, urgency and stage helps find the median. |
| NULL | A missing database value. A missing visit time makes the wait unknown; a recorded immediate visit gives zero. |
| Intake cohort | Requests that arrived during a defined period. Open requests from this week are only part of the outstanding workload. |
| Frequency table | A count for each distinct value. Two leases taking 29 days contribute two observations to a median, even if they occupy one row. |
| Suppression | Withholding a result and related values that could reveal it. The demonstration hides the small survey group's count, score total, mean and response rate. |
| Join | Linking related records using shared fields. A request code alone is insufficient if two properties use the same code. |
| External data API | An application programming interface lets programs exchange information. A separate importer could ask the firm's system for specified maintenance events. |
| Local interface | A way for programs on the same computer to communicate. A reporting tool could ask a local model to explain a verified summary without contacting an outside service. |
| Read-only access | Permission to retrieve allowed records without changing them. The importer cannot close a work order or publish a report. |
| Pagination | A source returns results in several pages. An importer that reads just the first page can undercount requests. |
| Reconciliation | Comparing imported rows, distinct events and requests with independent source totals and explaining the differences. |
| Aggregate | A group result such as the share of closed requests missing a visit time. A very small group can still reveal a person, so check before use. |
| Synthetic data | Invented records designed to exercise realistic situations without using client information. |
| Local AI | Artificial intelligence running on an approved computer. In ThroughLine's proposed service, the model receives only permitted summaries and cannot reach external services. |
| Hybrid model | ThroughLine's rule for AI: cloud APIs may serve approved external tasks, such as public research. Internal analysis uses local AI on an approved computer when permitted. Source access is separate from both. |
| Cloud API | A service a program calls over the internet, such as a hosted AI or public research service. Under the hybrid model it may receive only cleared material. |
| Cleared material | Content reviewed and approved for an external task. Client records, internal summaries, prompts and drafts are never cleared for cloud use. |
| Inference | Using a trained model to produce an answer, such as drafting one sentence about a change in response times. This is different from training a model. |
| Cloud fallback | Sending a failed internal task to a remote model. ThroughLine does not allow this for internal analysis; the analyst finishes manually instead. |
| AI agent | Software that can select permitted tools for a specific job, such as comparing missing counts with the share missing. It has no access to the external data API. |
| MCP | Model Context Protocol: a standard for connecting an AI application to tools. A connection does not grant permission to access client records. |
| Denominator | The number below the line in a fraction. For the share of closed requests missing a visit time, count all closed requests, not assignment events. |
| Percentage point | The difference between percentages. A drop from 20% to 15% is a decrease of 5 percentage points. |
| Occupancy rate | For residential property, occupied dwellings divided by dwellings with known status, times 100. For commercial property, use leased rentable area divided by area with known status. Keep the denominator type visible. |
| Rentable area | The area a landlord may lease in a commercial or mixed-use property. Area-based occupancy must not be mixed with residential unit counts. |
| Turnover rate | A property-specific measure. Residential move-outs use a stated unit-count denominator; commercial lease turnover uses eligible expiring leases. Do not compare them as one rate. |
| Rent collection rate | Authorized aggregate rent collected divided by aggregate rent due for the agreed property and period, times 100. The pilot excludes ledger entries, tenant balances and unit-level delinquency. |
| Incremental cost | The extra cost of making a change compared with continuing as before, including any additional service and implementation costs. |
| Return on investment (ROI) | (Verified benefit − incremental cost) ÷ incremental cost × 100. If the benefit, its attribution to the change or the cost is unknown, or incremental cost is zero, report ROI as unknown. |
| First-time fix rate | Repairs resolved on the first visit with no linked callback, divided by eligible completed repairs, times 100. |
| Make-ready cycle time | Days from a unit's move-out to its move-in-ready date. |
| Net operating income (NOI) | Operating revenue minus operating expenses, before debt service. |
| Orchestration | Coordinating tasks, such as checking data before generating a report and routing exceptions for review. |
| Database schema | A description of the records in a database and how they relate. One work order can have several event records. |
| Acceptance testing | The client checks a proposed report against a real decision using fictional records before authorizing live use. |
| Leading question | A question that suggests the answer you want. “Would a dashboard save you time?” steers the conversation toward a dashboard. “How did you get that answer last time?” leaves the solution open. |
| Capability | One bounded piece of ThroughLine's work, such as intake or monitoring, with a permanent identifier like TL-DATA-001 in the [registry](../agents/agent-registry.md). |
| Agent specification | The Markdown file that says what a capability may and may not do. It is not an AI and grants no permission; the server checks access. |
| Model Context Protocol (MCP) | A standard way for an AI application to discover and call tools. ThroughLine is prepared for it but runs no MCP server. |
| Cross-phase test | A test that runs a whole workflow across phases, such as intake through verification, including a deliberately broken step. |
| Management report | A versioned report arranged from results ThroughLine already verified. It calculates nothing new; an analyst approves it. |
| Percentage point | The plain difference between two rates. From 80% to 85% is +5 points, which is a 6.25% relative increase. |
| Analyst (role) | An organization member who reviews and approves reports but cannot manage members or run intake. Not an operator. |
| Engagement | One piece of work a consulting firm does for one client. In the workspace each has its own folder, and a consultant opens only the ones assigned. |
| Method (template) | A saved question with its definitions, checks and steps, holding no client data, so the next engagement does not start from a blank page. |
| Gross margin | (Revenue − direct cost) ÷ revenue × 100. Fictional Services Co. leaves subcontractors out of its own version, so its figure rises while the standard one falls. |
| Target status | Whether the latest value reaches a goal the client stated: Met, Not met, Not established or Unknown. Separate from whether the measure improved. |
| Hypothesis (expected benefit) | What we think a change may do, written down before trying it. It is not a promise or a result. |
| Disclosure incident | The record opened when someone saw a report they should not have: who, what, how it was closed and when the client was told. |
| Conversational Memory | Temporary, local session scratchpad keeping selected finding IDs and open question codes for one signed-in user and engagement; cleared automatically on logout or after 30 minutes idle, with zero free-text transcripts. |
| Organizational Memory | Engagement-isolated history (`reports.sqlite` + `calibration.sqlite`) storing baselines, recommendations, decisions, implementation status, outcomes, investigations, and structured feedback; deletion is locked until a `CP-RET-001` closeout archive handover receipt is recorded. |
| Institutional Memory | Searchable, version-controlled library of approved, client-data-free methodologies, checklists, explanation patterns, and generalized lessons (`TL-CON-007`); every promotion requires independent human review and a `CP-AI-002` leak scan. |
| Learning Review Center | Internal ThroughLine workspace (`TL-GOV-007`) separating client-data-free methodology history and 9-state improvement proposals from authorized engagement-scoped learning evidence. |
