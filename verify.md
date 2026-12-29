# ThroughLine Information Systems Management & Verification Standard

**Role:** Project Information Systems Manager (ISM) control standard. This file is the main change-control and consistency authority for ThroughLine's project structure. It is loaded into project coding-assistant instructions alongside [working rules](AGENTS.md), [agent-rule.md](agent-rule.md), and [policies-agent.md](agents/governance/policies-agent.md). Its job is to keep business decisions, risk control points, data, measures, lifecycles, architecture, access, instructions, code, tests, and published documents aligned.

**Authority boundary:** `verify.md` governs how changes are checked; it does not invent business policy, authorize client access, approve a price change, sign a client agreement, activate live AI/MCP, or release a report. The founder's current decision in [decision-log.md](business/decision-log.md) and its governing business source remain authoritative. If sources conflict or a material fact is missing, stop and ask the founder. Do not mark a change verified by assumption.

## 1. Information Systems Manager responsibilities

For each project change, the ISM control function must:

1. Maintain an accurate inventory of project information, systems, capabilities, runtime agents, interfaces, owners, status, dependencies, permissions, policy control points, and verification methods.
2. Record the requested change, its business authority, its owner, affected systems and documents, its risks, and its acceptance checks.
3. Keep one authoritative source for each business decision. Propagate approved changes to every affected Markdown file, code path, configuration, example, test, renderer, and PDF.
4. Verify that data meanings, deterministic calculation rules, `"We will not engage"` refusal control points ([policies-agent.md](agents/governance/policies-agent.md)), MCP/AI boundaries, privacy, access, costs, publication, and current-versus-proposed status remain consistent end to end.
5. Record test evidence and unresolved exceptions. A passing script is evidence about the checks it runs, not a certificate that the service is secure, HIPAA/SEC-compliant, legally approved, or ready for a live client.

The founder is the decision owner. A named reviewer verifies the change. These roles can be performed by the same founder on a small change, but a second-person review is preferable for material pricing, privacy, access, financial, AI-activation, or production changes.

## 2. Source-of-truth register

Use the source in the first column to decide what is approved. The other systems and documents must agree with it; they do not silently override it.

| Information area | Authoritative source | Required consistency checks |
|---|---|---|
| Audience and service | [Business brief](business/brief.md) and [founder decision log](business/decision-log.md) | Industry-agnostic analytical and risk-governance framework; active outreach to micro/small management consulting and professional services firms (including firms advising regulated sectors); Family Health Center of Worcester single-organization exception (Health Center Profile planned); property exercise retired to offline fictional regression fixture; no invented customer evidence. |
| Approved decisions and limits | [Decision log](business/decision-log.md) | Owner, date, basis, limitations, affected files, and review trigger are recorded. |
| Risk & compliance control points | [Policies agent spec](agents/governance/policies-agent.md) (`TL-GOV-006`) and decision log | Explicit `"We will not engage in this activity"` refusals (no credit cards, SSNs, prohibited PII, unauthorized PHI, autonomous hard-code overrides, non-MCP inference, cloud egress of client data, online weight training, legal/clinical/investment advice, or individual ranking) enforced across all eight operational stages (Stages 0–7). |
| Fees and offer | [Pricing](business/pricing.md) | No public fees. Confirm founder approval before discussing a private range. Verify scope and measurement plan against the [commercial rule](business-development-rule.md). |
| Feature and operating status | [Feature guide](business/mvp-skeleton.md) | Label implemented, proposed, conditional, later, and excluded accurately (including zero live AI / no active MCP server today). |
| Client measures & risk models | [KPI register](business/kpi-register.md) and industry profiles | Definitions, denominators, baselines, sample standard deviations, agreed comfort thresholds (never invented live targets), missing/suppressed values, cadence (monthly interim → quarterly board where agreed), access, and audience agree. |
| Evidence and research limits | [Sources](business/sources.md) | HappyCo, Deltek, and Buildium are measure-idea sources only; single-firm discovery interviews (COO, CCO) are customer-reported input only, not proof of broad market demand or measured outcomes. |
| Data, MCP and AI requirements | Decision log, [brief](business/brief.md), [agent-rule.md](agent-rule.md), [policies-agent.md](agents/governance/policies-agent.md), and [technical design](business/technical-background.md) | Tier 1 deterministic code is never overturned by AI; Tier 2 runtime agents operate strictly on scoped MCP payloads; external public regulatory fetches (e.g., `https://www.sec.gov/`) stay strictly isolated with zero private client data; source import is separately authorized and read-only. |
| Architecture and system lifecycles | [Technical design](business/technical-background.md), [architecture overview](architecture/00-system-overview.md), [agent-rule.md](agent-rule.md), and feature guide | Diagrams, lifecycles, interfaces, current/proposed states, failure modes, permissions, and tests agree. |
| Stakeholder publications | Approved business Markdown | PDFs are generated copies; their version, contact, links, contents, page counts, and wording match the sources. |

If two authoritative business sources conflict, do not choose whichever is newer or more convenient. Show the founder both passages and obtain a decision before editing downstream material.

## 3. Controlled system inventory

Keep the following status accurate in the [feature guide](business/mvp-skeleton.md), [technical design](business/technical-background.md), and any affected handoff.

| System or component | Present status | ISM control |
|---|---|---|
| Project Markdown and decision records | Present; editable sources | Inventory recursively. Never store client records, client names, or raw interview notes here. |
| [Policies & risk control-points agent](agents/governance/policies-agent.md) (`TL-GOV-006`) | [Tier 1](business/decision-log.md#2026-12-27--tier-1-intake-screening-and-sigma-scoring) fictional intake, read-only scoring, and [sensitivity-tiered policy gate](business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter) | Run `python3 -m unittest tests.test_policies tests.test_mcp_sandbox tests.test_cross_phase`. Check sanitized holds before staging, blocked retries and backups, verified evidence, prior-only sample spread, favorable moves, missing data, unset thresholds, and sensitivity-tiered AI routing (`CP-AI-001` & `CP-AI-002`). Wider live governance, board reporting, and public integrations remain proposed. |
| [Ask ThroughLine fictional UI prototype](docs/prototypes/ask-throughline.html) | Standalone offline illustration; [readiness and board view](agents/analytics/board-view.md) only, runtime assistant proposed | Run `python3 -m unittest tests.test_ask_throughline tests.test_cross_phase` and [check print output](docs/prototypes/ask-throughline-guide.md#print-and-verify). Confirm consistent COO/CCO totals, no external URLs, held broken evidence, one page, no chat or accounts. No live AI, server or client data. |
| [Phase 4.5 reusable engagement analysis](business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis) | Present; fictional consulting firm and two services clients; [Phase 4.5 guide](docs/phase-4.5/README.md) | Confirm `python3 -m unittest tests.test_engagements` passes with every broken case; both clients match the [hand-worked answers](synthetic/services/expected-results.md); an unassigned, revoked, or finished engagement is refused like a missing one; methods hold no client data; a briefing stays within one page and shows no unreviewed recommendation; approved reports never change; an incident cannot close before the client is recorded as informed; an earlier check keeps the rule version it was made under; and the [founder's four answers](business/decision-log.md#2026-12-21--phase-45-policy-answers) match settings in `synthetic/`. |
| [Engagement scope](business/decision-log.md#2026-12-21--engagement-scope-kickoff-page-tracker-and-goal-view) | Present; fictional; **Scope and goals** in each engagement; [`scope.py`](throughline/scope.py) | [`packages.py`](throughline/packages.py) and [`consulting.json`](packages/consulting.json) hold the packages. Confirm `python3 -m unittest tests.test_scope tests.test_packages` passes: a package file with a price, client name, or line without evidence is refused; new packages never change a signed page; a kickoff page counts only with both sign-offs; new requests are never auto-sorted by software; unrecorded hours are not zero; an unassigned consultant is refused; and a finished engagement is read-only. Word and PDF intake is planned only. |
| [Phase 4 management reporting](business/decision-log.md#2026-12-21--phase-4-management-reporting-and-analyst-review) | Present; [`reports.py`](throughline/reports.py), **Reports** tab, analyst role | Confirm `python3 -m unittest tests.test_reports` passes all twelve broken cases, cross-phase `Phase4` rows pass, approved version fingerprints survive backup/restore, and no report claims a cause, health score, or labor saving. |
| [Phase 3.5 capability registry, gateway & Stage A/B local MCP](business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture) | Present; [agent rule](agent-rule.md), [`agents/`](agents/README.md), [`registry.json`](agents/registry.json), [MCP scope requirements](agents/mcp-scope-requirements.md), Stage A [`mcp_sandbox.py`](throughline/mcp_sandbox.py) (`CLI mcp-sandbox`), and Stage B local-AI-only [`mcp_local.py`](throughline/mcp_local.py) (`CLI mcp-local check\|stdio\|serve`); no external network or live client MCP | Run `python3 -m throughline capabilities check`, `python3 -m throughline mcp-sandbox`, `python3 -m throughline mcp-local check`, and `python3 -m unittest tests.test_capabilities tests.test_mcp_sandbox tests.test_mcp_local tests.test_cross_phase`: confirm every module/route/command is registered, non-loopback binds and cloud destinations are refused in Stage B, short-lived Bearer tokens expire/revoke cleanly, and gateway/sandbox enforce `agent_id`, delegated sessions, step/payload caps, and sanitized audits while refusing identity fields. |
| [Phase 3 intake, validation and run orchestration](business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration) | Present; local intake folder per organization; fictional exports and client mappings only; [Phase 3 checklist](docs/phase-3/README.md) | Confirm messy exports map to approved records for their cutoff; missing columns, unknown codes, wrong units, blank counts, truncated/stale/empty/oversized files, conflicting duplicates, conflicting resubmissions, or out-of-order deliveries are held whole; repeated deliveries add no records/alerts; killed runs resume cleanly; one run per organization at a time; org admin sees **Runs** tab, operators see run health only. |
| [Phase 2.5 traceability, validation and recovery](business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity) | Present; fictional only; [integrity assessment](docs/phase-2.5/integrity-assessment.md) and [release procedure](docs/phase-2.5/release-procedure.md) | Confirm **Verify this finding** rebuilds every result within scope and holds on mismatch; `python3 -m throughline.validation` matches every hand answer; `python3 -m throughline.recovery` refuses damaged restores and preserves reports, assignments, decisions, and evidence. |
| [Phase 2 KPI monitoring and Alert Center](business/decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management) | Present; on demand; fictional rules and records only | Verify worked answers (`R01`, `R02`, `A01`), idempotent repeats, failed-backtest protection, immutable evidence/audit trail, and role limits. Thresholds in `synthetic/monitoring-rules.json` are exercise settings, not targets. No notification leaves the device. |
| [Phase 1 reporting automation (Automation Center)](business/decision-log.md#2026-12-20--phase-1-fictional-reporting-automation) | Present; on demand; fictional property regression fixture only | Verify three prepared exports, hand-checked medians, last verified timeline, refused overlaps, retry, role limits, and three backtests ([automation backtest rule](automation-rule.md)). No scheduled business imports or report delivery. |
| Retired property backend, history & maintenance example | Present; offline fictional regression fixtures only | Check [fixed batch](synthetic/property-controls.json), [history controls](synthetic/history-controls.json), SQL, cutoffs, withheld values, and repeat runs against [known examples](synthetic/expected-results.md#fictional-backend-checks). Not a live importer, active commercial offer, or tamper-proof archive. |
| Pre-release check, local workspace, accounts DB, keep-alive, autotest, doc checker, PDF tools | Present; local loopback / device-only; fictional practice accounts only | Run `python3 -m throughline serve`, `python3 -m throughline autotest`, `python3 -m throughline release` checks, `python3 -m throughline keepalive status`, `python3 scripts/check_docs.py`, and macOS PDF checks where applicable. Keep `accounts.sqlite` and `practice-logins.md` local only. |
| Configured hosted coding assistant | Hosted; founder-approved for project code, documentation, and fictional data only | Check prompts and attachments before sending. Never include client records, client names, raw interviews, private reports, credentials, or live client analysis. |
| Health Center Profile (FHCW exception) | Planned; zero-PHI pre-aggregated operational design only | No patient-level PHI, charts, MRNs, exact patient-linked visit dates, small-cell identifying groups, or 42 CFR Part 2 records without a separate founder decision, signed BAA, and verified HIPAA controls. |
| Authorized client-source importer | Proposed; not implemented | Requires written permission, end-client authority, least privilege, approved fields, `TL-GOV-006` refusal checks, reconciliation, retention, and deletion controls. |
| Tier 2 governed runtime AI agents & visualization/heat-map drafting | Proposed design direction; not activated | Requires founder decision, `TL-GOV-006` policy gate, per-agent `agent_id` + delegated session, MCP-only verified data inputs, no overturning of hard-coded deterministic code, no online model weight training (`CP-AI-002`), sensitivity-tiered routing (`CP-AI-001`), skill certification tests, human approval, and manual fallback. |
| [Continuous Learning Engine & Calibration Ledger](agents/analytics/continuous-learning-agent.md) (`TL-ANL-008`) | Present; fictional Tier 1 prototype operational ([`learning_engine.py`](throughline/learning_engine.py), `CLI learn demo\|status`); live client & Tier 2 AI activation proposed | Run `python3 -m throughline learn demo` and `python3 -m unittest tests.test_learning_engine`. Confirm configurable per-client statistical guardrails, walk-forward backtests, provisional/unreliable suppression, cross-metric divergence/lead-lag detection, append-only SQLite Calibration Ledger triggers across any cadence, `CP-AI-002` leak block, human-only proposal approval (`CP-PUB-001`), and three mandatory disposable backtests. |
| Isolated public regulatory reference adapter (e.g., `https://www.sec.gov/`) | Proposed design direction; not implemented | Read-only allowlisted public domains only; physically/logically separated from client stores and MCP payloads; zero private client data outbound; URL/date citation required; labeled public reference only, never legal advice. |
| Subscriber platform or live client workspace | Planned after pilot validation; not implemented here | Do not imply production hosting, HIPAA/SOC2 certification, live authentication, or automated client delivery exists until built and independently tested. |

Do not treat an external client data API, an isolated public regulatory fetcher, a cloud AI API, a local Tier 2 MCP runtime agent, and a hosted coding assistant as the same interface. Each has a separate purpose, data classification, approval, and control.

## 4. Change-control procedure

### A. Register the request

Write down:

- The exact requested change, who requested it, and the business decision it serves.
- The previous approved state and the new requested state.
- The founder decision that authorizes it, or the unanswered question requiring approval.
- The affected business lines, industry profiles, systems, lifecycles, control points ([policies-agent.md](agents/governance/policies-agent.md)), data classes, user roles, agent IDs, interfaces, calculations, fees, and publications.
- The tests or evidence that will demonstrate the change is correctly applied.

For a new business decision, update the decision log first. Do not silently convert a proposal, source idea, or interview statement into policy.

### B. Inventory and trace dependencies

Enumerate **every project Markdown file recursively**, including new files, nested directories, this file, `agents/governance/policies-agent.md`, `agent-rule.md`, and `AGENTS.md`. Also inspect affected non-Markdown project files. Exclude `.git`, dependencies, caches, virtual environments, and all private/client-data locations. Never read or copy private data as part of the inventory.

For each shared fact, trace its path through:

`decision/source → business brief & pricing → policies control points & feature/KPI definitions → architecture, lifecycles & access rules → implementation/settings → tests/examples → stakeholder Markdown → generated PDF`

Not every change affects every stage. Mark each stage affected or not affected and give a reason; do not omit a stage by habit.

### C. Assess impact and risk

Review at least the following:

- Audience, industry profile, workflow lifecycle, and engagement scope.
- Fee, included work, founder capacity (30 combined hours/week), and delivery costs.
- KPI and risk-model names, formulas, denominators, baselines, sample standard deviations, units, sources, cadences (monthly interim / quarterly board), cutoffs, and missing/suppressed data.
- Data categories, prohibited `"We will not engage"` fields (`TL-GOV-006`), identifiability, HIPAA/PHI or NDA boundaries, permissions, retention, deletion, and audience visibility.
- MCP boundaries, per-agent IDs, hard-coded deterministic immutability, local AI isolation, isolated public regulatory fetches (`https://www.sec.gov/`), and source-import read-only credentials.
- Report and visualization claims (including risk heat maps), ROI assumptions, causality limits, legal/clinical/fiduciary disclaimers, and whether the result is an idea, discovery input, proposal, test, or measured outcome.
- Code, configuration, paths, assistant instructions, links, diagrams, PDF layout, and machine portability.

If a change adds a data type, recipient, integration, regulatory source, runtime agent, workflow, automation, or cost beyond an approved scope, pause for founder approval and, where applicable, client authorization.

### D. Propagate from the authority

Edit the authoritative decision/source first, then update all dependent files in the same change. Preserve meaningful history with an explicit "superseded" label and link. Keep audience-specific detail, but do not let an executive summary, architecture, README, or learning example contradict the decision.

The current cross-document contract is:

- **Commercial focus & exception:** Active outreach only to micro and small management consulting and professional services firms (including firms advising regulated sectors such as investment management) through relationships, referrals, and consulting partnerships. Family Health Center of Worcester remains a single-organization exception for now (active proposal and discovery) while ThroughLine designs a reusable Health Center Profile: zero patient-level PHI, Compliance-confirmed small-cell suppression, and no outreach to other health centers without a new founder decision.
- **Value proposition & offers:** Apply the [value proposition decision](business/decision-log.md#2026-12-22--value-proposition-and-customer-validation). Free discovery, one combined founder hour maximum for free readiness work, then a paid fixed-scope Blind Spot Review (per-engagement structure suited to uneven workloads). Verify inclusions, change terms, control points, evidence, and separate publication consent. No public prices.
- **Foundationally AI-native, two-tier boundary:** Tier 1 hard-coded deterministic code establishes all calculations, baselines, standard deviations, suppression floors, and permissions and **can never be overturned by any AI agent**. Proposed Tier 2 runtime agents assist clients with data organization, inferences strictly from MCP-provided verified data ([MCP scope requirements](agents/mcp-scope-requirements.md)), proactive blind-spot observations, and client visualizations (including industry-agnostic risk heat maps and 5-tier ERM scorecards), subject to per-agent identity, skill certification, step/cost checkpoints, no autonomous online model weight training, human approval, and manual fallback. Stage A offline fictional MCP sandbox (`throughline/mcp_sandbox.py`) runs in-process only; no live AI agent or network MCP server is active today.
- **Operational Stage 0–7 lifecycle & Continuous Learning Engine ([Operational Stage 0-7 decision](business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy) & [Prototype decision](business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter)):** Separate logical operational stages (Stage 0 Governance/Scope → Stage 1 Data Intake, Screening & Organization first → Stage 2 Verified Modeling & Immutable History → Stage 3 Signal Detection, Risk Scoring & Predictive Discovery → Stage 4 Verification, MCP Packaging & Governed AI Synthesis → Stage 5 Briefing Assembly, Human Review & Controlled Release → Stage 6 Decisions, Outcomes & Continuous Learning via the always-on Calibration Ledger → Stage 7 Platform Ops, Release & Closeout) from historical build phases (`Phase 0` through `Phase 4.5`, kept as build history and permanent backlogs). Keep statistical guardrails and minimum-period windows configurable and versioned per client (`TL-ANL-008`, fictional Tier 1 prototype operational). Allow negotiated low-risk workflow automations when agreed in writing, while requiring explicit human approval for high-impact bottom-line decisions, rule/model promotions, and external report releases.
- **Policies, sensitivity-tiered AI routing & lifecycles (`TL-GOV-006`):** Develop the system into explicit lifecycles. Enforce hard `"We will not engage in this activity"` control points before storage or MCP exposure (no credit card numbers, payment credentials, SSNs, government IDs, raw personal identifiers, unauthorized PHI, legal/SEC rulings, investment advice, clinical decisions, or individual ranking). Under updated `CP-AI-001`, High-Sensitivity / Regulated Data stays strictly on local AI servers (zero cloud egress), while Standard-Sensitivity Small-Business Operational Data may optionally use an opt-in, single-tenant, zero-data-retention / no-vendor-training enterprise cloud AI endpoint only with explicit written client consent. Under preserved `CP-AI-002`, never train or fine-tune shared AI model weights on client data; cross-client learning occurs strictly through data-free Methodology Templates (`TL-CON-007`) and Signal Recipes.
- **Governance cadence & public regulatory reference:** Support industry-agnostic monthly interim risk reporting (baseline + standard-deviation variance tracking) rolling into quarterly board risk-progress reporting where agreed. Keep external public regulatory fetching (such as `https://www.sec.gov/`) strictly isolated from private client data, citation-tracked, and labeled as public reference only, never legal advice.
- **Capability lifecycle & agent rule:** Every feature follows [agent-rule.md](agent-rule.md): a registered identifier, its own specification, cross-phase tests, and a permanent lifecycle. Specifications never grant permission. `python3 -m throughline capabilities check` runs in the documentation check, auto-test, and release.
- **Intake, monitoring, and reporting integrity:** Intake reads only from each organization's local intake folder via client mappings holding no business rules; deliveries are accepted or held whole; blanks never become zero; accepted history is never silently replaced. KPI/risk monitoring reads only verified dated reports, never treats unknown as zero, never invents a target, and never claims resolving an alert proves an outcome improved.
- **Hybrid model & coding assistant:** External cloud/web tools handle only cleared public tasks (including allowlisted public regulatory reference) with zero private client data. Internal client analysis follows sensitivity-tiered routing (`CP-AI-001` & `CP-AI-002`). Hosted coding assistants may receive project code, documentation, and fictional data only—never raw interviews or live client records.
- **Analyst verification & ROI:** An analyst verifies every finding, chart, heat map, and recipient and can complete internal work manually. [Return on investment (ROI)](business/kpi-register.md#evaluating-the-return-on-a-change) uses verified benefit and incremental cost for the same period; report ROI as unknown if inputs are missing or incremental cost is zero. Never promise a return. A before-and-after comparison alone does not establish cause.
- **Publications:** Route stakeholder documents by audience. Client-facing PDFs print the month instead of a revision number and status ([decision](business/decision-log.md#2026-12-22--pdf-update-stronger-value-clearer-audiences)). Keep the Technical Background for IT readers only. Raw interview scripts and notes stay outside this project.
- **Retired fictional property regression fixture only:** Property pilot terms and outreach are retired. Within the offline fictional property exercise only, maintenance remains the base fixture measure set, occupancy/leasing/turnover/rent collection/resident satisfaction remain conditional fixture measures, rent collection uses property-level rent-due and rent-collected totals only (no ledgers, balances, or unit-level delinquency), and the three prepared cutoffs test history preservation and rollback.

If the founder changes any item above, update this contract and its source documents in the same change.

## 5. Verification gates

The change is ready for handoff only after all applicable gates pass:

1. **Authority:** The change is supported by a current founder decision or clearly marked as a proposal. Buyer acceptance and client permission are not assumed.
2. **Completeness:** Every Markdown file was inventoried; each affected path was updated; old wording, broken links, and contradictory values were searched across the full tree.
3. **Data, policies, and access:** Every input and output respects `TL-GOV-006` refusal control points and has an owner, purpose, lifecycle stage, scope, permission, storage, and deletion rule. Client data and raw interviews do not enter project files, instructions, or hosted development prompts.
4. **Measures, risk math, and economics:** Recalculate examples independently. Verify denominators, baselines, standard deviations, periods, units, suppressed/unknown cases, costs, and ROI arithmetic. Label benefit assumptions and attribution limits.
5. **AI, MCP, and external interfaces:** Verify hard-coded Tier 1 logic cannot be overturned by agents. Confirm MCP payloads contain only scoped verified data; confirm external cloud/regulatory requests (e.g., `sec.gov`) contain zero private client data; confirm internal local AI blocks external egress and cloud fallback; confirm manual fallback works.
6. **Current status:** Tests and documents distinguish what runs today from proposed and conditional capabilities.
7. **Publications:** Rebuild affected PDFs from Markdown when publication sources change; run the PDF checker; inspect layout, page counts, links, contents navigation, diagrams, contact details, and disclaimers.
8. **Handoff:** Run applicable checks below, inspect the complete diff, record the tested environment and unresolved exceptions, and commit verified in-scope changes locally. Push only when explicitly requested.

## 6. Required project checks

From the repository root:

```sh
python3 scripts/check_docs.py
python3 -m throughline capabilities check
python3 -m throughline engagements demo
python3 scripts/pilot_example.py
python3 -m throughline demo
python3 -m throughline check
python3 -m throughline prepare --replace
python3 -m throughline ingest
python3 -m throughline history
python3 -m throughline check-history
python3 -m throughline automate
python3 -m throughline automate --status
python3 -m throughline monitor
python3 -m throughline monitor --status
python3 -m throughline.validation
python3 -m throughline.recovery
python3 -m throughline.backup
python3 -m throughline intake prepare
python3 -m throughline run
python3 -m throughline intake status
python3 -m throughline keepalive status
python3 -m unittest discover -s tests -v
python3 -m throughline serve
python3 -m throughline autotest
git diff --check
sh scripts/pdf.sh --check
```

After changing publication sources, render affected PDFs first:

```sh
sh scripts/pdf.sh
sh scripts/pdf.sh --check
```

Use `py -3` instead of `python3` on Windows. All local checks run on fictional inputs only. Inspect the consulting engagement walkthrough (`engagements demo`), confirm `capabilities check` reports zero registry errors, confirm the retired property regression checks match hand-calculated answers, and verify `autotest` tests live workspace isolation and writes its report locally to `build/throughline/issues/`. Repeatability alone cannot establish a correct calculation.

Install new code with `python3 -m throughline release` only after the checks above pass, and follow the [release procedure](docs/phase-2.5/release-procedure.md) for every important change.

The PDF renderer requires macOS and the repository's Apple toolchain. Automated checkers do not verify every claim, external regulatory site, client authorization, HIPAA/SEC legal posture, privacy control, AI isolation, or visual readability—record manual checks as well.

## 7. Exceptions, evidence and sign-off

Maintain a short change record in the handoff or commit description:

| Field | Record |
|---|---|
| Decision/source | Link to the founder decision and authoritative business document. |
| Impact | Markdown inventory; policies, systems, interfaces, settings, code, and PDFs affected. |
| Evidence | Commands, calculated examples, visual/PDF checks, and environment tested. |
| Reviewer | Person who checked the work and any independent review performed. |
| Exceptions | Conflicts, untested platforms, unverified assumptions, or remaining approvals. |
| Release state | Local commit ID; whether working tree is clean; push status. |

If a gate fails, mark the change **not verified**, explain why, and do not describe the affected system or report as ready. Only the founder can accept a business risk or approve a scope change. Client data-use permissions must come from the client through its approved process.
