# ThroughLine | Founder decision log

Record approved decisions about ThroughLine here. For each entry, give the date, owner, choice, basis, limits and reason to revisit. Link to the document that governs the work. Keep client decisions in the client's approved workspace and raw interview notes outside this project.

## 2026-12-29 — MVP completion, integration, and stabilization

**Owner and basis:** ThroughLine founder, reviewing the MVP Completion, Integration and Stabilization Audit on December 29, 2026 and approving all five P0 + P1 stabilization decisions so ThroughLine finishes its local fictional MVP as a stable, configuration-driven platform before customer discovery interviews.

**Decision:**
1. **Execute all P0 + P1 stabilization sprints now:** Close all 5 P0 blockers (`backup.py` coverage of `learning_center/` and multi-org folders, loopback `Origin`/CSRF guards on mutating routes, `accounts.create_organization()` `data_folder` provisioning, removing `org["firm"] == "FICTIONAL"` hard-coding, and `CP-RET-001` archive-before-delete closeout route) and all P1 integration/configuration items.
2. **Adopt a centralized, version-controlled `config/` architecture:** Separate stable Tier 1 Python business logic from changeable integrations and settings under [`config/`](../config/platform.json) (`platform.json`, `profiles/`, `organizations/`, `mappings/`, `thresholds/`, `workflows/`, `mcp-and-models.json`), validated fail-closed by [`throughline/config_registry.py`](../throughline/config_registry.py) with SHA-256 digests stamped on runs. Keep `synthetic/` strictly for fictional sample data generators and hand-checked expected results. Require 100% manual platform operation when AI and MCP are disabled or unavailable.
3. **Complete local workspace UI wiring & read-only `TL-GOV-006` views:** Add interactive Learning Review Center forms (implementation tracking, outcome evaluation, delivery economics, 7-field structured feedback, 9-state proposals/transitions, Institutional Memory promotion/rollback) plus read-only local Policy Charter (`GET /api/policies/charter`) and Risk Score (`GET /api/engagements/risk`) views inside [`throughline/web/app.js`](../throughline/web/app.js).
4. **Extend operator tabs into the Internal System Management Center:** Extend existing `Organizations` and `Issues` views with validated config digests, backup verification health, AI/MCP manual-fallback status, and multi-org onboarding (`GET /api/admin/system-management`) while maintaining strict zero-client-row isolation for operators.
5. **Prove zero-code onboarding with a second fictional consulting organization (`ORG-4` — Fictional Beacon Consulting):** Onboard `ORG-4` purely through `config/` JSON files (distinct export mapping, 4-month `GuardrailConfig`, stricter thresholds) with zero edits to core Python business logic, verified by an end-to-end Operational Stage 0–7 MVP acceptance test (`tests/test_mvp_stage0_to_7.py`) with AI and MCP disabled.

**Limits and review:** Local and fictional data only. Zero commercial scope expansion, zero real client processing, zero live cloud AI or live network MCP activation, and zero active Intelligence Scorecard KPI thresholds (`activated_kpis: 0` remains in force pending COO/CCO discovery interviews). An opt-in, loopback-only local Ollama briefing draft test (`POST /api/engagements/draft-ai`, disabled by default unless started with `THROUGHLINE_LOCAL_OLLAMA_MODEL=<approved local model>`) is permitted strictly for fictional Stage B evaluation with Tier 1 draft verification, mandatory human review, and automatic manual fallback. Revisit after discovery interviews before configuring live client exports or hosting.

## 2026-12-29 — ThroughLine Continuous Learning Engine (TCLE) Phase 5 local fictional activation

**Owner and basis:** ThroughLine founder, reviewing the TCLE Phase 5 Design & Gap Assessment Package on December 29, 2026 and approving all six implementation decisions (with the Intelligence Scorecard KPIs intentionally kept **Proposed / Inactive** until customer discovery interviews confirm which indicators matter).

**Decision:**
1. **Activate `TL-CON-003`, `TL-CON-004`, and `TL-CON-005` on fictional local data:** Move Decision Tracking (`TL-CON-003`), Outcome Measurement (`TL-CON-004`), and Value & Cost Tracking (`TL-CON-005`) from *Proposed* to *Operational (fictional local)* inside existing engagement databases (`reports.sqlite`) without creating duplicate engines or databases. Distinguish recommendation acceptance, implementation, observed improvement, and unproven causation (reusing `REC-0001`: `33.39%` start, `38%` expected, `39.66%` actual, `40%` goal, `0.34` pt remaining gap).
2. **Keep the 14 Intelligence Scorecard KPIs Proposed / Inactive:** Do not activate or assign targets to the 14 proposed internal Intelligence Scorecard KPIs until upcoming customer discovery interviews establish buyer-validated priorities. Record the underlying verified facts and expose a read-only proposed/inactive definition catalog only; never invent ground truth or evaluate/rank individual employees (`CP-DEC-001`).
3. **Structured User Feedback only (Module 3):** Capture initial fictional user feedback strictly through 7 structured boolean/enum fields (understandable, relevant, actionable, evidence sufficient, unanswered question category, mistake flagged, clarification needed) with **no unrestricted free-text box** to prevent accidental PII or client-note leakage.
4. **Extend existing capabilities and add `TL-GOV-007` (Internal Learning Review Center):** Extend `TL-ANL-008` (Modules 1, 3, 4, 5: variability/recurrence detection, structured feedback, 10-class analytical self-evaluation, 11-field / 9-state governed self-improvement workflow with independent reviewer separation, mandatory 3-backtest gate, and controlled rollback) and `TL-CON-007` (Module 6: searchable, version-controlled, client-data-free Institutional Memory library). Register one new capability ID, **`TL-GOV-007`** (Internal Learning Review Center).
5. **Place the Internal Learning Review Center in [`throughline/web/app.js`](../throughline/web/app.js):** Build the internal reviewer workspace inside the local web workspace with server-enforced isolation (engagement evidence stays inside authorized engagement scope; system-level views access only client-data-free methodologies, regression results, and operational health). Preserve [`docs/prototypes/ask-throughline.html`](../docs/prototypes/ask-throughline.html) and its five primary views; do **not** resume the paused chatbot redesign.
6. **Three Memory Layers & Retention Controls:** Keep Conversational Memory strictly temporary and local (auto-cleared on logout or 30-minute expiry; no unrestricted free text), enforce per-engagement isolation and `CP-RET-001` archive-receipt checks before deleting Organizational Memory working copies, and enforce `CP-AI-002` leak scans plus independent human review before promoting any generalized lesson into Institutional Memory.

**Limits and review:** Local and fictional data only. No live AI activation, live MCP server activation, external integrations, cloud hosting, real client data, or scheduled automation is authorized here. All essential functionality must run without AI. Revisit after upcoming COO/CCO discovery interviews before activating any Intelligence Scorecard KPIs or moving beyond local fictional exercises.

## 2026-12-28 — Sensitivity-tiered AI routing, Continuous Learning Engine prototype, and fictional Sandbox MCP Adapter

**Owner and basis:** ThroughLine founder, answering both follow-up confirmations on December 28, 2026: approving the sensitivity-tiered AI inference boundary while preserving zero shared-weight cross-client training (`CP-AI-002`), requesting a dedicated MCP extension scope document, and authorizing local fictional prototypes of the Continuous Learning Engine / Calibration Ledger (`TL-ANL-008`) and an offline Sandbox MCP Adapter (`TL-GOV-002`).

**Decision:**
1. **Sensitivity-tiered AI inference (updating `CP-AI-001`, preserving `CP-AI-002`):**
   - **High-Sensitivity / Regulated Data** (for example, investment-management end-client financials, regulated health center records, or any client requiring strict on-device isolation) stays strictly on **local AI servers only** with zero cloud egress.
   - **Standard-Sensitivity Small-Business Operational Data** (clients already comfortable operating in cloud productivity suites such as Google Workspace or Microsoft OneDrive) may optionally use an **opt-in, single-tenant, zero-data-retention / no-vendor-training enterprise cloud AI endpoint** *only* with explicit written client consent, continuing to block SSNs, credit cards, payment credentials, raw PII, and unauthorized PHI (`CP-PRIV-001`–`003`).
   - **Cross-client learning stays strictly under `CP-AI-002`:** Never train or fine-tune shared AI model weights on client data. Capture cross-client lessons strictly through human-reviewed, versioned, data-free **Methodology Templates (`TL-CON-007`)** and Signal Recipes so Client A's records never leak into Client B's outputs or breach end-client NDAs (`CP-AUTH-001`).
2. **MCP Extensions Scope Requirements document:** Maintain [`agents/mcp-scope-requirements.md`](../agents/mcp-scope-requirements.md) as the authoritative technical and commercial scope specification for MCP tool classes, identity/session delegation, `TL-GOV-006` policy gates, sensitivity-tier routing, execution limits, audit trails, and the three-stage maturity path from offline sandbox to certified live MCP.
3. **Fictional local Tier 1 prototype of `TL-ANL-008` (Continuous Learning Engine & Always-On Calibration Ledger):** Implement [`throughline/learning_engine.py`](../throughline/learning_engine.py) (`CLI learn`) on fictional data only: versioned, fast-to-update client statistical guardrails; deterministic cross-metric divergence/lead-lag discovery; walk-forward-backtested trajectory forecasting with empirical uncertainty bands and provisional flags; an append-only SQLite **Calibration Ledger** (`calibration.sqlite` with no-edit/no-delete triggers, preserved by [`backup.py`](../throughline/backup.py)) continuously grading prior forecasts against newly verified observations across any cadence; analyst signal-triage tags; governed improvement proposals requiring explicit human approval; three mandatory disposable backtests before live ledger commits; and an automatic always-on background hook in [`throughline/orchestrator.py`](../throughline/orchestrator.py) so every verified Stage 2/3 run updates and grades the Calibration Ledger automatically.
4. **Offline fictional Sandbox MCP Adapter (`TL-GOV-002` extension) & Stage B local-AI-first path:** Implement [`throughline/mcp_sandbox.py`](../throughline/mcp_sandbox.py) (`CLI mcp-sandbox`) speaking JSON-RPC 2.0 MCP frames **strictly in-process and offline on fictional data** behind `TL-GOV-006` and `capabilities.Gateway`—enforcing registered `agent_id`, server-verified delegated session scope, sensitivity-tier routing checks, read-only tool allowlists, step/payload caps, and sanitized append-only audit logging. For **Stage B** loopback testing on fictional data, the founder chose to test a **local AI model first** (rather than enterprise cloud AI) while keeping customer discovery (COO/CCO walkthroughs) as the top commercial priority.

**Limits and review:** Local and fictional data only. No network MCP server is opened, no live cloud AI API is called, no live client data is processed, and no rule or model promotion occurs without explicit human approval. Revisit after upcoming COO/CCO discovery interviews, before selecting a specific local model for Stage B loopback testing, or before exposing any live MCP transport outside the offline sandbox.

## 2026-12-28 — Operational Stage 0-7 lifecycle, Continuous Learning Engine, and tiered workflow autonomy

**Owner and basis:** ThroughLine founder, following review of the historical build phases and autonomous learning architecture. The historical build phases (Phases 0 through 4.5) reflected the chronological order in which prototype components were built rather than the logical order in which ThroughLine should ingest, organize, model, monitor, report, and learn from client work. Discovery interviews remain provisional (one firm's COO and CCO so far; further COO discovery scheduled this week).

**Decision:**
1. **Separate operational stages from historical build phases (Stage 0 → Stage 7):** Organize ThroughLine's architecture, capability specifications, and phase documentation around an eight-stage operational lifecycle so every stage sits in logical execution order and closes a self-improving feedback loop:
   - **Stage 0 — Governance, Policy & Scope** (cross-cutting entry gate: isolation, roles, industry profile, `"We will not engage"` control points, NDA/4th-party authority, agreed comfort bands).
   - **Stage 1 — Data Intake, Screening & Organization** (first execution step: screen prohibited fields first, profile messy inputs, map and organize unfamiliar data, reconcile totals, quarantine bad deliveries whole).
   - **Stage 2 — Verified Modeling & Immutable History** (Tier 1 deterministic calculations, baselines, prior-window `σ`, suppression, immutable cutoffs, three-backtest gate).
   - **Stage 3 — Signal Detection, Risk Scoring & Predictive Discovery** (unified monitoring rules, `σ`/ERM risk heat-map scoring, and proposed predictive blind-spot scanners).
   - **Stage 4 — Verification, MCP Packaging & Governed AI Synthesis** (`Verify this finding` replay, scoped read-only MCP payloads, isolated public reference fetch, and proposed Tier 2 local AI narrative/heat-map drafting).
   - **Stage 5 — Briefing Assembly, Human Review & Controlled Release** (one-page briefings, management/monthly/quarterly board packs, two-person analyst approval, immutable versions, versioned corrections, same-day disclosure tracking).
   - **Stage 6 — Decisions, Outcomes & Continuous Learning** (decision tracking, outcome measurement, ROI tracking, always-on Calibration Ledger, analyst triage, and backtested improvement proposals feeding back into Stages 0–3).
   - **Stage 7 — Platform Ops, Release & Closeout** (cross-cutting `autotest`, `release` gate, backups/recovery, keep-alive, closeout archive handover under `CP-RET-001`, verified deletion and revocation).
   Historical build labels (`Phase 0` through `Phase 4.5`) remain strictly as build history and permanent maintenance backlogs mapped onto Stages 0–7.
2. **Continuous Learning Engine & Always-On Calibration Ledger (`TL-ANL-008`, proposed):** Design ThroughLine to learn from itself continuously through a permanent, always-on **Calibration Ledger** that constantly compares prior forecasts and early-warning signals against newly verified records (not restricted only to fixed monthly periods). Statistical guardrails and minimum-period windows must be **configurable and fast to update per client profile/engagement** (versioned per client; short windows remain explicitly labeled provisional with uncertainty ranges). Keep each client build adaptable to the metrics that matter to that business—covering both known pain points (including client-agreed workflow automations) and emerging blind spots.
3. **Tiered workflow autonomy boundary:** Low-risk operational or workflow tasks negotiated and agreed in writing with a client may run automatically under deterministic guardrails and append-only audit trails. **High-impact decisions that could affect a client's bottom line, external report releases, and rule/model promotions always require explicit human approval.**
4. **Discovery-driven predictive priorities:** Bounded-color compliance risk heat maps remain a confirmed CCO design direction; COO and broader predictive blind-spot priorities will be guided by upcoming customer discovery interviews.

**Limits, open questions, and review:**
- **No live AI, live MCP server, forecasting engine, or client data transfer is activated by this decision.** All current code runs locally on fictional data only.
- **Open for founder confirmation before weakening `CP-AI-001` or `CP-AI-002`:** The founder intends to use authorized client business data (continuing to exclude SSNs, credit cards, and highly sensitive PII/PHI) and route highly sensitive data to local AI servers while considering cloud processing for small businesses already operating in Google Workspace or Microsoft OneDrive. Existing control points `CP-AI-001` (no cloud egress of private client records) and `CP-AI-002` (no training shared model weights on client data) remain **in force unchanged** until the founder explicitly confirms (a) whether standard-sensitivity clients with written consent may use single-tenant, zero-data-retention / no-training enterprise cloud AI endpoints, and (b) that cross-client learning remains restricted to data-free Methodology Templates (`TL-CON-007`) so Client A's records never leak into Client B's outputs or breach end-client NDAs (`CP-AUTH-001`).
- **Live AI + MCP activation:** Requires completing both the ThroughLine and client readiness prerequisites (documented in [`architecture/00-system-overview.md`](../architecture/00-system-overview.md)), passing certification and security checks, and recording a separate founder approval decision. Revisit after this week's COO discovery interview and before building `TL-ANL-008` in code or activating live MCP/AI.

## 2026-12-28 — Client one-sheeter

**Owner and basis:** ThroughLine founder, who approved the page and asked to save it. It restates the current offer from the [client introduction](#2026-12-23--client-introduction) and [value proposition](#2026-12-22--value-proposition-and-customer-validation) in plain words.

**Decision:** Add the [one-sheeter](one-sheeter.md) as a client introduction, in the colors of the [offline dashboard](../docs/prototypes/ask-throughline.html). Send one item at a time.

**Limits and review:** No fee, pilot offer, audience or service change. The ring-and-line logo appears on this page only; the founder has not chosen it as the official logo, and it has not been checked for trademark conflicts.

## 2026-12-27 — Fictional readiness and board summary

**Owner and basis:** ThroughLine founder. The [COO and CCO interviews](brief.md#current-discovery-interviews) at one firm suggest testing uneven project work and board oversight together. Neither demand nor impact is established.

**Decision:** Add the [export checklist and client charter](engagement-kit.md), clarify [open IT decisions](it-security.md), and demonstrate a single fixed-scope review and a manually printed fictional quarter in the [offline prototype](../docs/prototypes/ask-throughline.html). Separate planned work, administrative effort and extra requests. Show measured movement separately from illustrative map ratings. Client bands need prior written agreement.

**Limits and review:** No live intake, folder access, connectors, AI, MCP, hosting, automated reporting or distribution. Revisit after the [walkthrough](../docs/prototypes/ask-throughline-guide.md), before new data or any client release. No pricing or audience change.

## 2026-12-27 — Tier 1 intake screening and sigma scoring

**Owner and basis:** ThroughLine founder, requesting the Python engine, automated tests and GitHub save. This authorizes the first implementation of [TL-GOV-006](../agents/governance/policies-agent.md) under the [two-tier decision](#2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance).

**Decision:** Screen local fictional intake before staging, hold the entire delivery on prohibited fields or patterns, and record sanitized reasons. Test the [prior-window sample deviation](kpi-register.md#industry-agnostic-risk-and-variance-measures) against hand answers and verified fictional summaries. Use explicit adverse direction and versioned bands; no assumed thresholds.

**Limits and review:** This slice only. Revisit before expanding profiles, setting live thresholds, exposing tools or adding reporting automation. No client records, external services, live MCP, AI or production rollout.

## 2026-12-26 — Foundational AI-native two-tier architecture, risk policies agent, and lifecycle governance

**Owner:** ThroughLine founder. **Basis:** Architectural direction aligning ThroughLine with governed AI-native multi-agent design, informed by provisional discovery interviews with a consulting firm's COO and Chief Compliance Officer (noting package-expectation mismatch, non-core time drain, uneven workloads, lack of a standardized current-to-desired framework, OneDrive Word/PDF/Excel prep, informal impact measurement, pro-AI regulatory posture in investment management, risk heat maps, monthly/quarterly board reporting, and explicit refusal control points). Discovery inputs guide design; they do not establish broad market demand or measured outcomes.

**Decision:**
1. **Two-tier AI-native foundation:** Tier 1 hard-coded deterministic code establishes all calculations, baselines, standard deviations (σ), suppression floors, and permissions and may never be overturned by any AI agent. Tier 2 governed runtime agents (proposed) operate strictly on verified, scoped data provided through the MCP gateway to help clients organize data, make bounded inferences, surface overlooked blind-spot observations, and draft client visualizations including industry-agnostic risk heat maps and 5-tier ERM scorecards.
2. **Lifecycles and policies agent (`TL-GOV-006`):** Develop the system into explicit lifecycles and add [`agents/governance/policies-agent.md`](../agents/governance/policies-agent.md) (`TL-GOV-006`, proposed) enforcing hard "We will not engage in this activity" control points (prohibiting credit cards, SSNs, raw PII, unauthorized PHI, autonomous weight training, cloud egress of client data, and legal/SEC/investment/clinical/individual-ranking decisions).
3. **Quantitative risk scoring, governance cadence, and isolated public regulatory reference:** Use sample standard deviation (σ) as the base variance metric alongside Systematic vs. Unsystematic classification, client-configured risk bands (with a clearly labeled fictional demo template `±1σ Yellow / ±2σ Red` for demonstrations only), monthly interim reporting rolling into quarterly board risk-progress reporting, and optional illustrative CIS Risk-Reduction ROI comparisons (reporting `Unknown` if cost is zero or inputs are missing). Permit a separate, isolated outbound read-only adapter for allowlisted public regulatory and macroeconomic sources (`https://www.sec.gov/`, `https://fred.stlouisfed.org/`, `https://www.bls.gov/`, `https://www.census.gov/`, `https://www.hhs.gov/`, `https://www.hrsa.gov/`) carrying zero private client data and labeled strictly as public reference, never legal or investment advice.
4. **Commercial focus, exception, and prototype:** Maintain active outreach to micro and small management consulting and professional services firms; keep Family Health Center of Worcester as a single-organization exception while designing a reusable zero-PHI Health Center Profile. Generalize coding-assistant documentation beyond OpenCode alone. Standalone fictional interactive UI prototype now lives at [`docs/prototypes/ask-throughline.html`](../docs/prototypes/ask-throughline.html) (replacing the earlier `risk-governance-demo.html` prototype).

**Limits and review:** Local and fictional only today; no live MCP server, runtime AI agent, external regulatory fetcher, hosting, or real client data transfer is activated here. Revisit before implementing `TL-GOV-006` in code, exposing any MCP tool, activating a runtime agent, adding regulatory domains, or approaching another health center.

## 2026-12-25 — Family Health Center of Worcester page

**Owner:** ThroughLine founder. **Basis:** The founder asked for a health center version of [At a glance](at-a-glance.md), directed its wording on December 23 and approved saving it on December 25 as a one-time exception. No one at the center has been interviewed, so its needs are unknown.

**Decision:** Use the [one-page introduction](family-health-center-worcester.md) with Family Health Center of Worcester only. It differs from the usual rules in three ways: outreach to a health center, the tagline “Let’s improve care through data analytics.” and “Let’s find the right place to start.” in place of the discovery invitation. It shows five steps of a patient’s visit as questions, with no fictional example or figures. This adds a tenth publication, not a new service.

**Limits and review:** The [outreach rule](../business-development-rule.md) is unchanged for everyone else. Improving care is a shared aim, not a promised or measured result. Accept no patient information, and have the center confirm that small groups in summary data cannot identify anyone. Any work with protected health information needs a separate founder decision, a [business associate agreement](https://www.hhs.gov/hipaa/for-professionals/privacy/guidance/business-associates/index.html) and verified security first. Revisit after the first team meeting, or before approaching another health center.

## 2026-12-23 — Client introduction

**Owner:** ThroughLine founder. **Basis:** Request for a single page any interested client can understand. Use [ThroughLine at a glance](at-a-glance.md) for a quick introduction and the Company Overview for more detail. Keep the owner summary focused on its decision. This adds a ninth publication, not a new service. Use a fictional comparison rounded to dollars per hundred, no public fees and one discovery invitation. Revisit if readers cannot describe the service, deliverable and next step after a short read.

## 2026-12-22 — Value proposition and customer validation

**Owner:** ThroughLine founder. **Basis:** Approval of the complete eight-document revision and interview-first plan following the positioning discussion. One provisional COO account motivates the package example; it does not establish demand or results.

**Decision:** Use the [four customer tests](brief.md#what-customers-should-be-able-to-say) as intended benefits, never testimonials. Show how independent analytical capacity complements existing tools, how a client can defend a finding and how follow-up works. Keep the eight audiences, lengths, privacy limits and distribution rules below. The consulting sheet now leads with capacity and expectations and compares a fictional purchase with later requests instead of repeating the revenue chart. This supersedes the shared opening and chart requirement for that sheet only.

**Next work:** Adopt the [validation plan](validation-plan.md) as a temporary allocation of 30 combined hours, superseding the earlier 10/20 sprint split. Test the offer through interviews, demonstrations and qualified proposal conversations while maintaining existing capabilities. Targets are planning estimates. No fee, hosting, client access, new software or publication of client evidence is authorized here.

**Review:** Compare coded evidence weekly, after the COO follow-up and before a proposal. Revisit positioning if buyers misunderstand the offer, cannot identify a recurring cost or prefer a simpler solution. Review actual effort and willingness to pay before approving a range.

## 2026-12-22 — PDF update: stronger value, clearer audiences

**Update:** The [consulting sheet exception](#2026-12-22--value-proposition-and-customer-validation) replaces its opening and chart.

**Owner:** ThroughLine founder. **Basis:** The founder asked how to make the PDFs better, then answered the recommendations: "Yes please amplify the value proposition as well", "Executive summary: Please only have relevant information", "Product Overview: Do recommendations", "KickOff Page: DO recommendation", "Interview Guide: Dont worry about an interview guide I already have one so delete it" and "Tech Background: this document is specifially for IT, no regular people".

1. **Client-facing PDFs.** The Executive Summary, Company Overview and consulting version open with “Better decisions. Fewer blind spots.”, show one fictional finding as a chart or figures, keep the caveats in one short section and end with the one invitation. Every client-facing PDF, including the Blind Spot Review and Analyst Guide, prints the month, not a revision number or status. The Markdown keeps version, date and status, and internal or draft documents still print them.
2. **Executive Summary.** A new one-page [Executive Summary](executive-summary.md) for a firm's owner or partner covers the current offer only. The retired $1,000 property pilot stays retired; this is not that document.
3. **Product Overview.** The two-page [Company Overview](product-overview.md) is updated, and the one-page [consulting version](consulting-firms.md) is rewritten.
4. **Kickoff page.** A polished one-page [fictional sample](kickoff-page-sample.md) shows the package, dates and what happens with extra requests. The workspace's printed page gains the same parts.
5. **Interview guide removed.** The founder uses their own. Interview notes stay in approved storage outside this project, and only coded themes and counts come back.
6. **Technical Background is for IT readers only.** It assumes technical knowledge and says what runs today, what is proposed and what is undecided. Do not send it to a business reader.

**Limits and review:** Every example is fictional. No price, growth, return or time saving is promised. The review fee, the first-call range and a fee credit are still open. The Technical Background is a design, not proof of a hosted or certified service, and the [IT security draft](it-security.md) still waits for a hosting decision. Revisit after the consulting firm's COO reacts to the one-page version and the sample.

## 2026-12-22 — Packages side by side, coverage and hours on extra requests

**Owner:** ThroughLine founder. **Basis:** The founder asked for four additions to [engagement scope](#2026-12-21--engagement-scope-kickoff-page-tracker-and-goal-view), built "with the idea that interview data will get added onto this so build a good foundation". The need still rests on [one provisional interview](brief.md#current-discovery-interviews).

1. **Compare.** Two or three packages side by side, showing what each includes and leaves out.
2. **Choose.** The client's choice fills in the kickoff page, and the client signs off on what is excluded.
3. **Cover.** When a request falls outside the client's package, show which package would have covered it.
4. **Count hours.** Record hours on extra requests so the firm can see what scope creep costs it. Hours belong to a request, never to a person.
5. **Built to change.** Packages are data in one file. Each line says whether it is our assumption, customer-reported or a founder decision. Only coded themes and interview counts go in; interview notes stay in approved storage outside this project. A signed page keeps the packages it was signed against.
6. **AI agent: not decided.** The founder thinks one might be useful, has not asked an interviewee about it and will ask in the next interview. Nothing is built or activated.

**Limits and review:** Fictional data only. The three example packages and their contents are ThroughLine's assumption, not an offer and not something a firm confirmed. The screen shows hours, not money, because no hourly rate has been approved. Revisit the package contents after each interview, and the AI question after the next one.

## 2026-12-21 — Engagement scope: kickoff page, tracker and goal view

**Owner:** ThroughLine founder. **Basis:** The founder proposed five features and answered three questions about them: "First bullet point is good", "COO gets word documents, pdfs, excel sheets" and "Yes we have to receive more interview information in order to complete third bullet point so hold 5". The need rests on [one provisional interview](brief.md#current-discovery-interviews).

1. **Build three features as one, with fictional data only,** inside the two fictional consulting engagements. The **kickoff page** sets goals, deliverables, exclusions and sign-off. The **package tracker** shows what the client bought, what is delivered, what is left and which requests are extra. The **goal view** shows where the client is, where they want to be and the gap.
2. **A person decides.** A person says whether a request is included, a correction or extra. An extra stays "not agreed yet" until someone records the client's written answer. The feature holds no price or invoice and sends nothing to a client.
3. **File intake: plan only.** The COO receives Word documents, PDFs and Excel sheets. Nothing new is built until the founder approves a [plan](../docs/phase-4.5/README.md#file-intake-plan).
4. **Workload view: on hold** until there is more interview information.

**Limits and review:** This replaces one limit in the [entry below](#2026-12-21--blind-spot-review-and-commercial-focus), "not … a scope-management application", for this fictional demonstration only. Its other limits stay: no hosting, client data, AI, live connection or distribution. It is something to show the COO, not evidence that other firms need it. Revisit after the COO has seen it and after a second firm has been interviewed.

## 2026-12-21 — Blind Spot Review and commercial focus

**Owner:** ThroughLine founder. **Basis:** Founder positioning interview and approval of all eight closing recommendations. One provisional [discovery account](brief.md#current-discovery-interviews) suggests mismatched expectations and time diverted from core work. Demand, hours saved, interest in a case study and willingness to pay are unknown.

1. **Better decisions. Fewer blind spots.** A business analytics and advisory firm: “Your analyst, or an extension of your analytical team.” Lead with accessible help, proactive investigation and verifiable evidence. Independent judgment and adapting to existing systems support those promises. Actively pursue only micro and small management consulting and professional services firms (roughly 1–49 employees). Use the three fit conditions in the [brief](brief.md). No promise of growth or exclusive capability.
2. **Offer and boundaries.** Free discovery, then a free preliminary readiness check capped at one combined founder hour outside the call. Further assessment needs written paid scope. The paid, fixed-scope Blind Spot Review addresses one decision. Set inclusions, exclusions, evidence, review effort, change handling, agreed cadence and measurement before starting. Consultant-led onboarding; reconsider a tutorial only after observed friction. Close each engagement with a handover and review. Use the [commercial process](../business-development-rule.md).
3. **Superseded:** All earlier directions to pursue property firms, quote or publish the property pilot, or maintain its Executive Summary and property-focused collateral. Remove the offer and publication. Keep the underlying fictional exercises, definitions and data restrictions. Earlier property outreach, fees and delivery terms below are history only. [Pricing](pricing.md) now governs private models, the 50% recurring floor and first-call range; no range has been approved yet. Exact terms only in a qualified private proposal. Value scenarios are illustrations.
4. **Go to market.** Relationships, referrals and consulting partnerships only. Contact → discovery → demo → readiness check → pilot → renewal. Use “Schedule a discovery call” as the sole public call to action. Keep the overview broad, route only relevant documents, keep detailed engineering internal. Start with short pitches, an infographic and a fictional demo. Defer animation until the full MVP works. IT material stays draft until hosting and controls are verified.
5. **Permission and proof.** Treat information as private by default. The client selects specific authorized records, with separate permission for AI. Agree on a measurement plan in the pilot agreement. Seek a mutually useful case study separately; require written publication permission and retain anonymity unless separately authorized by both founder and relevant parties. Track renewals separately from actual outcomes.

**Limits and review:** This authorizes documentation, sales materials and controls, not hosting, client intake, AI activation, distribution or a scope-management application. Keep the prototype local and fictional. Revisit after the next discovery conversation, costed demonstration and first paid engagement; change audience, price, integrations or scope only on a new decision. The [discussion record](go-to-market-discussion.md) lists all 32 proposals, where they differ from this entry and four points still open.

## 2026-12-21 — Phase 4.5 policy answers

**Owner:** ThroughLine founder. **Basis:** The founder answered the four questions left open by [Phase 4.5](#2026-12-21--phase-45-reusable-engagement-analysis): "1) yes 2) 5 3) Yes 4) Accepted with suggestions".

1. **Access errors: tell the client the same day.** The day is counted from when the incident is opened. The workspace shows the date the client must be told by and marks a notice late when it is not recorded that day. A person tells the client; nothing is sent automatically.
2. **Gross margin: 5 points is a favorable change.** The founder chose 5 percentage points against the previous consecutive month, not the 2 points recommended. As with occupancy and rent collection, the same size the other way is an adverse movement.
3. **A falling gross margin is a problem at 2 points in total over three months of decline.** The question named the three-month slide. The same 2-point setting also drives the existing range test (the latest month more than 2 points below every one of the three months before it), as it does for the property measures.
4. **Client's response: add "Accepted with suggestions".** Read as a fourth response beside Accepted, Declined and Pending. It needs the client's suggestions in writing. It counts as accepted in the outcome check, which shows the suggestions because what was tried may differ from what was recommended.

**Limits and review:** Fictional settings, not client targets. A gross-margin fall of 2 to 5 points in one month shows No qualifying change for direction, while the separate three-month check can still raise it as a problem. Checks and approved reports recorded before these answers keep the settings and labels they were made with. Revisit with a client's own history.

## 2026-12-21 — Phase 4.5 reusable engagement analysis

**Owner:** ThroughLine founder. **Basis:** The founder authorized Phase 4.5, Reusable Engagement Analysis: "prove ThroughLine can take an unfamiliar client's exports, establish trustworthy measures, find a meaningful problem, produce a defensible report and save the method for reuse, for a consulting firm's engagement as well as for property management." It builds on [Phase 4](#2026-12-21--phase-4-management-reporting-and-analyst-review), the [three-backtest rule](../automation-rule.md), the [agent rule](../agent-rule.md) and the founder's own design questions on favorable change (Q14 to Q18), recommendations (Q35) and corrections (Q36). Context, treated as provisional because the interview notes were partly unclear: a boutique consulting firm's COO said they have no formal analytical framework, receive client data through shared OneDrive folders, measure impact informally, struggle to align clients' expectations with package scope, and would rather spend time winning business than on non-core work. These are customer-reported problems from one discovery interview, not measured results.

The founder listed eight must-haves and asked that nothing else be built:

1. **A second fictional configuration.** A small services business whose revenue rises while its margin falls, with spreadsheet layouts and definitions unlike the property firm's, loaded through the existing intake and a client mapping.
2. **A minimal hierarchy.** Consulting firm, consultant, end client, engagement, then datasets and findings. A consultant sees only assigned engagements; access is revocable and audited; engagements are isolated as strictly as organizations.
3. **Reusable methodology templates.** Saved KPI definitions and analysis steps that contain no client data and can be reused across engagements.
4. **A one-page, decision-focused briefing** with at most three charts.
5. **Favorable-change detection and a separate target status** (Met, Not met, Not established, Unknown). The approved favorable-change margins are those the founder proposed in Q16 and named "approved margins" in this authorization: occupancy up at least 2 percentage points and rent collection up at least 1 point against the previous consecutive eligible month. If that month is held or missing, the comparison is Unknown rather than reaching further back. Other measures keep their existing behavior until a margin is approved.
6. **Recommendation records** with permanent identifiers, version history, a client decision owner and an expected benefit labeled a hypothesis.
7. **A report correction and versioning policy,** with a disclosure-incident path for access errors.
8. **An outcome check** comparing an expected result with the actual result for one finished fictional engagement, as the pilot demonstration.

**Out of scope:** live integrations, AI or MCP activation, hosting, self-service dashboards, scenario modeling and branding.

**Founder questions, [answered the same day](#2026-12-21--phase-45-policy-answers):** whether the client must be told of an access error the same day; the favorable-change margin for gross margin (recommended: 2 points); the size of a gross-margin slide that counts as a problem (recommended: 2 points in total over three months of decline, labeled proposed until approved); and whether a recommendation records the client's response as Accepted, Declined or Pending. Each was first built on the recommended answer and labeled as awaiting the founder.

**Limits and review:** Local and fictional only. No real client data, cloud AI, external notifications, hosting, scheduled processing or live MCP server. Phase 5 decision tracking stays a written plan; the outcome check here is a single demonstration for one finished fictional engagement. Revisit before a consulting firm's real engagement data, any new KPI or threshold, or any client-facing release.

## 2026-12-21 — Phase 4 management reporting and analyst review

**Owner:** ThroughLine founder. **Basis:** The founder's Phase 4 implementation prompt (automated management reporting, business intelligence and consulting delivery), with the founder's own recommendations: an organization-scoped analyst role distinct from operators, explicit human approval, deterministic on-demand generation, and interactive reports first with a printable view second. It builds on [Phase 3.5](#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture), the [three-backtest rule](../automation-rule.md) and [what clients receive](product-overview.md#what-clients-receive).

1. **Reports arrange, they do not calculate.** A management report is built only from verified dated reports and recorded monitoring evidence. It adds no KPI, target or threshold, shows counts with rates, keeps percentage-point change apart from relative change (80% to 85% is +5 points and a 6.25% relative increase), and shows an unknown value as unknown.
2. **Deterministic and on demand.** The organization admin generates a draft from a button. Three backtests run in disposable copies first; the live report must equal them; the same inputs never add a duplicate version. There is no schedule.
3. **Explicit human approval.** A report version moves through Draft, Ready for Review, Under Review, Corrections Required, Verified, Approved and Archived. The admin prepares and sends for review; only an analyst reviews, verifies and approves, so no one approves their own draft. Approval reruns the quality checks and is refused when evidence has changed. History is append-only and an approved version never changes; a correction is a new version.
4. **Analyst role.** Each client organization may have analysts who see all of that organization's properties read-only and review its reports. Analysts cannot manage members or run intake. Operators still see no client rows or reports.
5. **Classification mapped from existing monitoring results** (founder confirmed December 21, 2026: "Keep this"): an alert becomes Attention required; a held, missing or withheld comparison becomes Insufficient information; a quiet check becomes No action indicated. No Favorable change class yet: the founder intends to set its margin, and the class will be added only once that margin is decided.
6. **Investigation guidance, never causes.** Each finding that needs attention carries the hypotheses and review steps already recorded with its monitoring rule, labeled as possible explanations, not verified causes. Management makes the decision.
7. **Efficiency is measured, not claimed.** Machine generation time is recorded per version; human preparation, review and correction minutes are recorded per version and activity, never per person. No labor saving is claimed. The $1,000 pilot terms are unchanged and the $300 subscription stays an unvalidated hypothesis.

**Limits and review:** Local and fictional only. No real client data, cloud AI, external notifications, public hosting, scheduled processing or live MCP server; the eight report gateway tools are documented and read-only. Analyst recommendations are free text, written only by the organization's analysts and visible only to its admin and analysts (founder decision: "Visible only to admin and analysts"). They are kept beside a report, never inside it, so the approved content and its fingerprint never change; they are an analyst's judgment, not a verified finding. Phase 5 decision tracking and outcome measurement are planned in the [Phase 4 guide](../docs/phase-4/README.md#phase-5-plan-not-started) and not started. Revisit before a report is shared with a real client, before any new classification, or when AI-assisted drafting is proposed.

## 2026-12-21 — Phase 3.5 continuous engineering and agent-ready architecture

**Owner:** ThroughLine founder. **Basis:** The founder's Phase 3.5 directive (sections 14 to 27) and the review of it in this project's thread; the founder answered "Yes complete everything in the prompt please that makes sense." It builds on the [standing working rules](#2026-12-18--business-basis-for-working-rules), [feature documentation and portability](#2026-12-19--feature-documentation-and-portability) and the [hybrid model](#2026-12-20--hybrid-model).

1. **Phases are lifecycles, not projects.** Finishing a phase delivers its first approved capabilities; engineering responsibility for it never ends. This applies back to Phases 1, 2, 2.5 and 3 and forward to every later phase. Each phase keeps a permanent backlog.
2. **No isolated features.** A feature is complete only with a business purpose, its own capability specification under [`agents/`](../agents/README.md), a permanent identifier in the registry, a defined interface, dependencies, permissions, tests including cross-phase tests, failure and recovery handling, historical compatibility, and a maintenance and retirement path. The [agent rule](../agent-rule.md) holds the Definition of Ready and Done.
3. **Specifications, not running agents.** An "agent" here is a Markdown specification of a bounded capability. Deterministic code does the work. Markdown never grants permission; the server checks access on every request. No separate service, database or AI model per agent without a verified engineering need.
4. **One registry.** [`agents/registry.json`](../agents/registry.json) is authoritative; the [Markdown table](../agents/agent-registry.md) is generated from it. An automated check refuses duplicates, missing specs, broken references, cycles, unregistered routes, modules or commands, and proposed features marked as built. It runs in the documentation check, the auto-test and the release.
5. **MCP readiness only.** A local, read-only capability gateway and fictional tests show how a future Model Context Protocol (MCP) adapter would call existing server routes as the signed-in person. No MCP server is installed or started, nothing is exposed and no AI executes. Exposing anything needs a separate founder decision.

**Limits and review:** Local and fictional only. The registry, gateway and specifications change no business rule, threshold or permission. Consulting capabilities for Phases 4 and 5 are proposed specifications only. Revisit when MCP or local AI execution is proposed, or when a capability is added, replaced or retired.

## 2026-12-21 — One better month in a slow slide

**Owner:** ThroughLine founder. **Basis:** After the [four rule changes](#2026-12-21--four-fictional-monitoring-rule-changes), one [independent scenario](../docs/phase-2.5/integrity-assessment.md#4-independent-validation) remained a rule limitation: occupancy of 96.4%, 96.0%, 95.6%, 95.8%, 95.2% and 94.8% fell 1.6 points over five months but raised no alert, because the longer trend required a fall in every month. Offered three options (keep it, allow one better month, or use the total drop only), the founder chose: "Allow one better month."

Change the longer trend in [`monitoring-rules.json`](../synthetic/monitoring-rules.json) so that over the last five months a measure must still move the adverse way by at least the margin in total, with at most one month better rather than worse (setting `long_better`, default 1, adjustable from 0 to 2 by the organization admin). Two safeguards keep normal ups and downs quiet, as the founder intended: the better month must move by less than the margin (a small bump, not a swing back), and a latest month read as seasonal does not count toward a slide. The first safeguard came from testing: without it, the fictional R02 turnover, swinging between 3.6% and 6.5%, would have raised a new alert.

**Limits and review:** Fictional teaching settings, not targets. Earlier evidence stays under monitoring engine `2026-12-21.4`; new checks use `2026-12-21.5` and rules version `2026-12-21-v3`. Revisit with the first client's history or if analysts find slide alerts noisy.

## 2026-12-21 — Phase 3 intake limits

**Owner:** ThroughLine founder. **Basis:** The [Phase 3 build](#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration) needed four limits to decide which deliveries are accepted automatically and which are held. They were set as engineering defaults and put to the founder, who answered: "Yes keep all four."

1. **Size:** each export may be at most 50 MB and 1,000,000 rows; a larger one is held.
2. **Freshness:** a delivery is held as stale when its latest work-order activity is more than 7 days before its cutoff.
3. **Order:** deliveries load in date order; a delivery whose earlier week has not been accepted is held.
4. **Resubmissions:** a delivery that differs from one already accepted for the same cutoff, or that changes an earlier accepted week, is held for ThroughLine review and never replaces accepted history.

**Limits and review:** These apply to the fictional intake exercise. Every held delivery still names the reason and what to fix. Revisit when a client's normal exports exceed the size limit, deliver on a different cadence than weekly, or need corrections to accepted weeks, and before real client exports are accepted.

## 2026-12-21 — Phase 3 fictional data intake, validation and run orchestration

**Owner:** ThroughLine founder. **Basis:** The founder authorized Data Intake, Validation and Run Orchestration after [Phase 2.5](#2026-12-21--phase-25-buyer-trust-and-data-integrity). Can ThroughLine accept a small business's messy exports safely and turn them into verified reports and alerts through one controlled, recoverable pipeline?

Give each fictional organization a local intake folder on this Mac; nothing is uploaded from elsewhere. Accept CSV and XLSX exports for work orders, occupancy, leasing and rent collection. Translate client columns, codes, date formats and units through per-client mapping files kept separate from business rules. Create at least three fictional messy exports with different layouts, separate from the pinned deliveries. Check required fields, types, units, date ranges, duplicates, unknown codes, conflicts with earlier deliveries and stale or incomplete files; quarantine a bad delivery whole, with plain-language reasons the organization admin can read and act on, and never substitute zero for a missing value. Run intake, validation, three backtests, reporting, monitoring and issue reporting from one command and one button, with a run record of inputs, versions, stage status, timings and outcome. Runs are idempotent and resumable, process a delivery once, allow one run per organization at a time and leave the last verified results intact on failure. Add a Runs tab: organization admins see their own runs, employees none, operators run health without business data. Add a local pre-release check (full tests, documentation checks and three backtests) that must pass before new code replaces the running workspace under the keep-alive; a failure blocks the release and writes a device-only issue report. Measure processing time separately from human review and correction time.

**Limits and review:** Local and fictional only. No hosting, external notifications, scheduled business processing, paid services, client data or cloud AI. Keep Phase 1, 2 and 2.5 behavior, the [three-backtest rule](../automation-rule.md) and analyst review. Ask the founder before any new business policy. Revisit before real client exports, a second client mapping in live use, or any change to who may run intake. The four intake limits (size, freshness, order and resubmissions) were first set as engineering defaults and then approved by the founder as the [Phase 3 intake limits](#2026-12-21--phase-3-intake-limits).

## 2026-12-21 — On-demand verified backup

**Owner:** ThroughLine founder. **Basis:** The [Phase 2.5 recovery exercise](../docs/phase-2.5/recovery-exercise.md) showed that a restore works, but nothing kept a copy of the workspace. Told that reports can be rebuilt while human decisions (alert reviews, notes, rule settings and assignments) cannot, the founder answered: "I would say most definitely do it then."

Add the [proposed backup](../docs/phase-2.5/pre-production-checklist.md#on-demand-backup-approved) as a command a person runs: copy every workspace database with SQLite's online backup, plus reports and source files, into a dated folder outside the project; compare the copy with the workspace, rebuild every dated report from it and record a manifest of every file; refuse a damaged or changed backup; restore only into a new empty folder, never over the workspace. Leave practice logins and issue reports out.

**Limits and review:** On demand only, with no schedule, no network and no cloud service. Fictional data only. The command cannot confirm that the destination drive is encrypted; the person running it chooses an encrypted drive. Possible data loss is everything after the last verified backup. Revisit before real client data, more than one person relying on the workspace, or any scheduled or off-site copy.

## 2026-12-21 — Four fictional monitoring rule changes

**Owner:** ThroughLine founder. **Basis:** The [Phase 2.5 independent scenarios](../docs/phase-2.5/integrity-assessment.md#4-independent-validation) showed four cases where the fictional rules worked as written but missed what a careful reviewer would want. Asked whether to build the proposed changes, the founder answered "Yes".

Change the fictional monitoring rules in [`monitoring-rules.json`](../synthetic/monitoring-rules.json): (1) a **longer trend** flags a measure that moved the adverse way in every one of the last five months by at least the margin in total; (2) a **seasonal check** records, without an alert, a range break that the same month last year also showed when this year is no worse by more than the margin, once 16 months of history exist; (3) a **robust baseline** sets aside a baseline month more than three margins beyond the baseline median on the adverse side, keeping at least two months; (4) an **open-work rule** compares routine requests still open at each intake week's own cutoff, so faster closures cannot hide a growing backlog. Raise the rule-file and engine versions so earlier evaluations and evidence stay readable under their own versions. Update the hand answers before relying on the rules.

**Limits and review:** Fictional teaching settings, not targets, benchmarks or client decisions; a client chooses its own settings after reviewing its history. The longer trend requires a fall in every month, so a slide interrupted by one better month is still not flagged; that case is reported for review. (Superseded the same day: the founder [allowed one better month](#2026-12-21--one-better-month-in-a-slow-slide).) The "more than" and "at least" edges of the range and trend tests are unchanged. Revisit with the first client's history or if analysts find the new checks noisy. The backup is a separate decision, recorded above.

## 2026-12-21 — Phase 2.5 buyer trust and data integrity

**Owner:** ThroughLine founder. **Basis:** The founder authorized Buyer Trust, Data Integrity and Engineering Excellence as the foundation after [Phase 2](#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management). Can a manager independently verify a finding before acting? Can Richard and Lloyd operate, demonstrate and recover the fictional workspace without losing evidence?

Audit the baseline and correct demonstrated defects. Add scoped **Verify this finding** controls for reports, measures and alerts. Preserve historical calculations, settings, evidence, human decisions and access limits. Check the [KPI definitions](kpi-register.md) independently on additional fictional cases, counting detections, misses, false alarms and held comparisons separately. Strengthen security, recovery, automated tests, measured performance, accessibility, release checks and operating documentation. Keep both on-demand workflows subject to [three mandatory backtests](../automation-rule.md). Demonstrate failures and restores only in disposable copies. Record remaining risks, untested environments and readiness separately for development, demonstration, pilot and production.

**Limits and review:** Local fictional work only. No new business rule, ongoing backup, client data, external notifications, public hosting, scheduled business processing, paid infrastructure, cloud AI, production stack selection or Phase 3. Keep analyst review, the existing pilot proposal and [pricing](pricing.md) separate from these engineering checks. Revisit after founder review of the evidence, before any of those changes or a live pilot.

## 2026-12-21 — Phase 2 fictional KPI monitoring and alert management

**Owner:** ThroughLine founder. **Basis:** The founder authorized Phase 2 of the fictional MVP, intelligent KPI monitoring and alert management, after [Phase 1](#2026-12-20--phase-1-fictional-reporting-automation). The decision for a manager is which measures need attention now, which are held because evidence is missing or withheld, and which need no action. The [Alert Center guide](../docs/local-workspace.md#alert-center) describes operation.

Build a reusable, rules-based monitoring engine over the verified fictional history. Monitor weekly maintenance and, where the records support them, monthly occupancy, vacancy, leasing, turnover, rent collection and resident satisfaction, using the [KPI register](kpi-register.md) definitions and the accepted reporting cutoffs. Compare each property only with its own earlier periods. Classify every check as an **operational problem**, **missing information**, a **withheld result** or **no action needed**. Never treat unknown as zero or invent a target: the thresholds in the [fictional rule file](../synthetic/monitoring-rules.json) are exercise settings that an organization admin may adjust, not goals. Each alert explains what happened, where and when, the current value and baseline, the size and direction of the change, the calculation, source and period, completeness and limits, why the rule fired, possible explanations labeled as hypotheses, investigation steps and the measure to review afterward. Calculations are deterministic Python and SQL; no AI or outside service is used.

Keep a persistent alert history in each organization's own data folder: new, acknowledged, under review, resolved and reopened states; first-detected, last-detected and resolution times; an append-only audit trail and evidence snapshots that cannot be edited; and no duplicate alert when the same cutoff is processed again. A condition detected at a later cutoff reopens a resolved alert. **Resolving an alert records that the review is finished; it does not show that the business outcome improved.** Organization admins manage their organization's alerts and rule settings; employees view alerts for their assigned properties only; ThroughLine operators see monitoring run health without business records; organizations never see one another's alerts. The server enforces each limit.

Monitoring runs on demand from the Alerts tab or after a successful Phase 1 reporting run, and always passes three backtests first under the [automation backtest rule](../automation-rule.md). A failed backtest stops the live run and is recorded for the firm's admin; software failures also appear in the operator's Issues panel and auto-test report. Record processing, review and correction times by process step, never by person.

**Limits and review:** Fictional organizations and records on this computer only. No external notifications, client data, scheduled business processing, paid services or cloud AI. Alerts prepare evidence for analyst review; they do not approve a finding, establish cause or decide an action, and a before-and-after comparison cannot prove a change worked. The rule settings are teaching values; any client's settings would be chosen with that client after reviewing its own history. Review before real data, scheduled monitoring, any notification channel, new industries or rule types, or use of a threshold as a target.

## 2026-12-20 — Three backtests before automation and a workspace that stays up

**Owner:** ThroughLine founder. **Basis:** After completing [Phase 1](#2026-12-20--phase-1-fictional-reporting-automation), the founder asked that the workspace website stay up and set a standing rule that automation must **backtest three times before it executes**. The [automation rule](../automation-rule.md) records the standing instruction.

Before the reporting workflow changes the fictional firm's history or reports, replay it three times in disposable copies: from an empty archive with copies of the prepared deliveries, from a copy of the current saved history, and once more on that copy. Each replay must succeed and match the worked answers. The saved-history replay must leave earlier reports unchanged, the repeat must add nothing, and all three must produce identical reports. The live run then publishes only reports identical to the backtested ones. If any backtest fails, or the live files change while backtesting, the live workflow does not run and the attempt records which backtest stopped and why. Every future automation needs its own three backtests before it can be turned on.

Keep the [local workspace](../docs/local-workspace.md#keep-the-workspace-running) running with a keep-alive on this computer. It checks the server's health every 10 seconds, restarts a server it started after a crash or 3 failed checks in a row, starts again at login and records outages, restarts and out-of-date code in the operator's **Issues** panel and in files on the device. The server still listens only on this computer.

**Limits and review:** Backtests use the same fictional deliveries and code as the live run. They catch problems that repeat in a copy, not every live-only failure such as a locked file, and they do not approve findings or send reports. The keep-alive works only while this Mac is on and the user is signed in. It is not hosting, backups or outside monitoring, and no alert leaves the device. Review before adding automations, scheduled runs, hosting or external alerts.

## 2026-12-20 — Phase 1 fictional reporting automation

**Owner:** ThroughLine founder. **Basis:** The founder requested Phase 1 of the automation plan after reviewing how admins would monitor it. The decision is whether a new maintenance review is ready to inspect or a failed step needs attention. Combine the existing [fictional ingestion and reporting history](#2026-12-20--fictional-ingestion-and-reporting-history) into one on-demand run with visible progress, history and recovery instructions.

Use only the three prepared fictional deliveries. Check the inputs, load in order, rebuild the dated previews and verify them before refreshing the timeline. Keep the last verified reports available on failure. Prevent overlapping runs and duplicate records on retry. Distinguish success, failure and incomplete work, including interrupted runs. Record the initiating practice account or Terminal, times, step and result locally, without source rows or secrets.

Follow the [workspace roles](#2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests) and [database boundaries](#2026-12-20--password-sign-in-saved-accounts-and-per-organization-databases). The fictional firm's admin can run and inspect its workflow in the [Automation Center](../docs/local-workspace.md#automation-center); employees keep their assigned dashboards and operators monitor software tests in Issues. The separate importer does the loading. Test failures, recovery, isolation and repeat runs.

**Limits and review:** This is a local exercise. A successful run prepares evidence for review; it does not approve a finding or send a report. Review before scheduled business imports, additional workflows, new permissions, external alerts, live data or deployment. Compare preparation and correction time before expanding. The [proposed pilot and fees](pricing.md#property-management-pilot) are unaffected.

## 2026-12-20 — Password sign-in, saved accounts and per-organization databases

**Owner:** ThroughLine founder. **Basis:** Of the proposed steps toward serving about 20 organizations, the founder chose to build steps 1 to 3 only: real sign-in with passwords and optional two-step codes, a lasting store for organizations, users and assignments, and database-level separation between organizations. Cloud hosting, client data intake, backups and monitoring, and legal documents were not approved in this step.

Extend the [local workspace](#2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests). Store organizations, users, property assignments and an audit trail in a local accounts database that survives a restart. Store only salted, slow password hashes. Lock an account after repeated failures, let users change their password and turn on time-based two-step codes, and let an organization admin add, reset and disable their own employees. Operator admins create organizations and their first admin. Give each organization its own data folder and database file. Open it read-only, refuse attaching any other file and resolve it from the signed-in user's organization only. Keep employee filtering inside an organization in the application. Extend the automated tests to cover each control. The [workspace guide](../docs/local-workspace.md) describes operation.

**Limits and review:** Fictional organizations and records only, on this computer only. The accounts are practice accounts with generated passwords, not client accounts. There is no email or text delivery for codes or resets, no single sign-on and no recovery codes. Separate database files prevent one organization's queries from reaching another's file; they are not encryption and do not protect against someone with access to the computer. Within an organization, the application enforces employee scopes. Review before any real user, client data, network exposure or hosted service, and obtain a security review then.

## 2026-12-20 — Local interactive workspace, organization roles and auto-tests

**Owner:** ThroughLine founder. **Basis:** The founder set a standing rule for development work: build the front end and back end with a focus on user interaction, host them on a server configured through session variables, and run automated tests that report any issue to the admin team. The founder stated that ThroughLine's users are **organizations with admins and employees**, and chose to send issue reports **only to the device**, with no email or chat delivery. The [platform development rule](../platform-rule.md) records the standing instruction.

Build a local interactive workspace over the existing [fictional backend](#2026-12-20--fictional-property-reporting-backend) and [history exercise](#2026-12-20--fictional-ingestion-and-reporting-history). Model users as organizations with two roles: an employee sees only the property scopes assigned to them; an organization admin sees all of that organization's scopes and assigns them to employees. ThroughLine's own operator admins see platform test reports but no client rows. Enforce these limits on the server for every request. Configure the server through `THROUGHLINE_*` session variables or an ignored local `.env` file. Run project, data, documentation and live server checks with one command and on an optional schedule. Save each result as dated JSON and Markdown in the local report folder and show it in the operator's Issues panel. The [workspace guide](../docs/local-workspace.md) explains operation and verification.

**Limits and review:** Fictional organizations, users and records only. The server listens only on this computer (loopback). The practice sign-in has no passwords and is not authentication; assignments live in memory until restart. Access is enforced in the application, not yet in the database. The [later password and isolation decision](#2026-12-20--password-sign-in-saved-accounts-and-per-organization-databases) replaces these three limits. This exercise does not select the [subscriber platform](#2026-12-19--offer-and-delivery) technology, authorize client data or deployment, change [fees](pricing.md#property-management-pilot) or create a delivery channel. Measure process steps, never individual employees. Review before any real account, network exposure, external report delivery, client data or second-person access test.

## 2026-12-20 — Fictional ingestion and reporting history

**Owner:** ThroughLine founder. **Basis:** The founder requested the next two engineering steps, data ingestion and a historical database, with explanations, operator instructions and the [verification standard](../verify.md) applied. Extend the [fixed demonstration](#2026-12-20--fictional-property-reporting-backend) so the founders can check what a manager could have known about first visits at successive weekly cutoffs.

Use differently formatted fictional file exports. Map them to the same [record definitions](kpi-register.md#which-records-qualify), reconcile each delivery and retain its source evidence and reporting cutoff. Test that retries cannot inflate counts, incomplete or conflicting deliveries cannot replace good history and an earlier review can be reproduced after a later load. Document the [working features](mvp-skeleton.md#what-works-today) and make the automated project checks repeatable. The exercise pins three cumulative cutoffs: September 21, September 28 and October 5, 2026.

**Limits and review:** This extends offline development with invented records only. Live imports, client workspaces, AI use, access controls for recipients and deployment remain separate decisions. Review actual export layouts, correction rules, cost and permissions with the firm before designing a live process. The [proposed terms](pricing.md#property-management-pilot) and reporting definitions still apply.

## 2026-12-20 — Fictional property reporting backend

**Owner:** ThroughLine founder. **Basis:** The founder requested a realistic fictional property dataset, a working backend using Python and SQL, and instructions both founders can use to verify it. Extend the one-week exercise into a repeatable offline demonstration. The manager's question is whether to test earlier follow-up between assignment and first visit. Check open and reopened work alongside elapsed time.

Use the [feature guide](mvp-skeleton.md#what-works-today) and [KPI register](kpi-register.md) to distinguish working demonstrations from conditional pilot measures. Use invented events and property totals only. Keep the [original hand check](../synthetic/expected-results.md), show coverage and gaps, and verify repeat runs and failure cases before demonstrating a report.

**Limits and review:** The development database, fictional scenarios and example reporting thresholds are for learning and testing. They do not select the subscriber platform, authorize client data, change [fees](pricing.md#property-management-pilot) or establish client results. Revisit after discovery confirms a decision, export capabilities, effort and permissions. Review any live implementation separately.

## 2026-12-20 — Small businesses across industries

**Owner:** ThroughLine founder. **Basis:** Small businesses in different industries face recurring decisions about time, costs and service. The founder wants the market broad enough to learn which problems are worth solving. This supersedes the earlier December 20 restriction to one industry.

Lead with consulting for **small businesses across industries**. Use the [brief](brief.md) and [Product Overview](product-overview.md) for the common method: find a recurring decision, check the evidence, advise the owner and follow up. Adapt interviews, measures, examples and training to the business. The initial property management profile is a starting point for that sector, not an eligibility test for everyone.

**Limits and review:** Keep [one proposed property management pilot](#2026-12-19--one-property-management-pilot) and its specific terms, access rules and separate rental and association results. No additional engagement, general price, market size or proven demand follows from wider discovery. Review focus after comparing actual decisions, access, willingness to pay and delivery effort by business type.

## 2026-12-20 — Hybrid model

**Owner:** ThroughLine founder. **Decision:** Use **cloud APIs for external uses and local AI for internal uses**. This replaces the earlier December 20 model policy. The purpose is to use outside services where appropriate while keeping private analysis under the business’s control. An application programming interface (API) lets programs exchange requests and responses. Artificial intelligence (AI) is optional for any given task.

- **External:** Use an approved cloud API for an external task. Examples include looking up public information or using a cloud AI API to draft public-facing text from material cleared for external use. Review the request before sending and the result before use. Do not send client records, private summaries, internal prompts or drafts to a cloud model. A report intended for a client is still private work.
- **Source access:** A separate importer may read agreed fields from the client’s authorized system through a read-only data API. An approved export is also possible. This permission covers retrieval alone. Keep the source credentials and individual records away from both AI routes.
- **Internal:** With permission, use local AI on an approved device for internal investigation and drafting from verified, non-identifying group summaries. Block its external connections and cloud fallback. If unavailable or unauthorized, finish manually from reviewed calculations. An analyst checks every finding and recipient; the client decides and controls release.

**Limits and review:** The [workflow and tests](mvp-skeleton.md#hybrid-model) describe proposed controls. No live integration, provider, production device or subscriber platform is approved or deployed. Both founders develop and consult; the two development Macs use fictional tests. Development tools do not authorize processing client data. Recheck permissions, outbound requests, accuracy and costs before adoption and when a source, provider or task changes.

## 2026-12-20 — Verify every Markdown file

**Owner:** ThroughLine founder. **Basis:** A change in direction must reach every project document, system, interface and publication, including instructions that guide future work. This extends the [December 18 consistency decision](#2026-12-18--consistency-across-business-documents) to the entire project and gives `verify.md` the central project ISM role.

Apply each shared update across **all project Markdown files** in the same change. Discover them recursively, including new and nested files. Check every file against the business source, update every affected passage, and follow the change into examples, code, tests, settings, system interfaces and published PDFs. [verify.md](../verify.md) is the central change-control and consistency standard: it maintains the source-of-truth register, system inventory, dependency review, test gates and exceptions. OpenCode loads it as a standing project instruction alongside the [working rules](../AGENTS.md).

**Limits and review:** Preserve audience-specific scope and clearly labeled history. `verify.md` governs verification, not business policy or client authorization; the founder remains the business decision owner. Resolve material conflicts with the founder. Review the control when systems, sources, interfaces or publishing change.

## 2026-12-20 — Broad property KPI catalog

**Owner:** ThroughLine founder. **Basis:** Founder direction to make property management broad and to use the KPI sources provided for the work. The [HappyCo guide](sources.md#property-management-kpi-list) lists maintenance, leasing, financial and resident measures.

Use HappyCo, Deltek and Buildium only as **ideas for measures**. Their benchmarks, surveys, examples and customer stories do not establish ThroughLine goals, buyer priorities, local demand or results. The [KPI register](kpi-register.md) gives ThroughLine's proposed definitions and labels. Do not copy vendor targets.

**Limits and review:** HappyCo's guide is written for multifamily operators; Deltek's measures come from professional services. No benchmark or survey finding is adopted as a target or customer finding. Interviews and the assessment set priorities. Revisit when a firm supplies its own definitions, a measure needs new records or data access changes. Recheck restricted measures against the [property data boundaries](#2026-12-19--property-data-and-review-boundaries).

## 2026-12-20 — Broader property management and pilot measures

**Owner:** ThroughLine founder. **Decision:** Serve small property management businesses across residential rentals, multifamily, condominium and community associations, commercial and mixed-use property. The initial proposed engagement remains one firm managing rentals and condominium associations. In addition to maintenance, the proposed pilot may include leasing and occupancy, turnover and renewals, rent collection rate and aggregate resident satisfaction when the firm already has reliable, authorized data.

Use the [KPI register](kpi-register.md) to define the property type, denominator, reporting period and limits for each measure. Do not combine units with rentable area or pool unrelated properties. Keep maintenance weekly; report other measures at a cadence supported by their records, commonly monthly or at lease-cycle reviews. Treat each added measure as conditional on data readiness, permission, reconciliation, a non-identifying group and the agreed pilot effort.

**Data exception:** For rent collection rate only, the firm may authorize aggregate rent-due and rent-collected totals by property and period. This narrowly replaces the earlier blanket exclusion of all financial information. Do not intake transaction-level ledgers, tenant balances, account identifiers, unit-level delinquency or payment histories. For leasing, turnover and resident measures, use approved property-level counts, dates or aggregate scores. Do not include tenant identities, individual survey responses, free-text comments or small groups that could identify a person. Keep property- and audience-level reporting separate.

The existing **$1,000 proposal terms do not change**. Added measures use approved records already available within the agreed fixed scope. Custom integrations, new survey collection, extensive data preparation or work beyond the quoted scope require a separate written agreement before work begins.

**Limits and review:** The prospect remains unconfirmed. This does not authorize an import, AI use, financial decision or publication. Confirm source, purpose, fields, access, retention, recipients, suppression threshold, effort and timing during assessment. If an aggregate cannot be safely produced or reconciled, omit it and state the gap. Revisit the exception before using a new financial measure.

## 2026-12-20 — Hosted coding assistant for project materials

**Owner:** ThroughLine founder. **Decision:** A hosted OpenCode development model is acceptable only for project code, project documentation and fictional data. This permission covers development materials only. It does not authorize the assistant to receive client records, raw interviews, private reports, credentials, source exports or internal analysis.

Keep client analysis on the approved internal path in the [hybrid-model decision](#2026-12-20--hybrid-model). Review project instructions and attachments before sending them to the coding assistant. The [machine guide](../docs/running-on-different-machines.md) describes the two-Mac workflow.

**Limits and review:** This approves the current hosted development assistant for the stated project materials; it does not select or approve a client-analysis model or provider. Revisit if the coding assistant receives different data or its service terms change.

## 2026-12-20 — Consolidated property-management executive summary

**Superseded** by [commercial focus](#2026-12-21--blind-spot-review-and-commercial-focus).

**Owner:** ThroughLine founder. **Decision:** Combine the general property-management introduction and the rental/condominium pilot proposal into one standalone Executive Summary. The [Product Overview](product-overview.md) remains the general introduction across small businesses and property-management asset types.

The consolidated summary introduces the service and KPI framework, then presents the single proposed pilot, its conditional measures, ROI approach, data limits, approved terms and next step. Keep one editable executive-summary Markdown file and one generated PDF. Retire the duplicate mixed-portfolio summary and its separate PDF selector.

**Limits and review:** The summary does not promise outcomes, ROI, data availability or buyer acceptance. The pilot remains unconfirmed and costs $1,000 under the [approved pricing](pricing.md#property-management-pilot). Property measures and ROI remain conditional on authorized, reliable evidence. Revisit this format if the audience or offer changes.

## 2026-12-19 — One property management pilot

**Superseded** by [commercial focus](#2026-12-21--blind-spot-review-and-commercial-focus).

**Owner:** ThroughLine founder. **Basis:** The prospective firm manages both rentals and condominium associations. The same management team could act on findings for either portfolio.

Propose **one pilot with one firm**, covering both portfolios. Start discovery with small, full-service property managers in Greater Boston and surrounding Massachusetts communities, including firms with 2–10 employees. Ask which property types they manage; do not limit the broader property-management service to residential. Prioritize property management in [discovery](brief.md#current-discovery-interviews); leave unit and property count tiers open. Use the [KPI catalog](kpi-register.md) as measure ideas. Do not rank technicians.

**Limits and review:** No interview result, signed engagement or client outcome is recorded. Confirm the recurring decision, usable records and permitted audiences with the firm. Revisit scope if the two portfolios need different decisions or the evidence cannot support a useful test.

## 2026-12-19 — Offer and delivery

**Commercial terms superseded** by [commercial focus](#2026-12-21--blind-spot-review-and-commercial-focus).

**Owner:** ThroughLine founder. **Basis:** Final fee clarification and preference to use the firm's existing tools while testing the service.

The retired proposal charged $500 for setup including assessment and $500 for both months. The firm would have used existing portals for approved owner and board summaries.

**Limits and review:** Select the subscriber platform's technology after the pilot. Follow the current [hybrid model](#2026-12-20--hybrid-model) regardless of that choice. The monthly amount in pricing is a hypothesis. Review it against buyer feedback, measured setup and delivery effort, and value to the firm. The two founders each have 15 hours per week across the business; that is not a billable allowance.

## 2026-12-19 — Property data and review boundaries

**Owner:** ThroughLine founder. **Basis:** The firm, individual landlords and association boards need different information. The founder approved the exclusions and access limits below.

Exclude personal identifiers, free-text notes, photos, Social Security and driver's license numbers, and financial account numbers from pilot inputs. Use approved codes and aggregate measures. For the expanded pilot only, the separate [2026-12-20 decision](#2026-12-20--broader-property-management-and-pilot-measures) permits authorized property-level rent-due and rent-collected totals; it does not permit transaction-level ledgers, tenant balances or unit-level delinquency. Limit each audience to its authorized properties or associations and suppress groups that could identify a person. Any future unit-level delinquency reporting remains restricted to authorized firm staff and board officers.

AI must not screen tenants, inform evictions, decide matters about an individual tenant or unit owner, or rank employees. An analyst verifies all findings before release to any audience. Clients decide what to change. See the [feature and access guide](mvp-skeleton.md#who-can-see-what) and [technical requirements](technical-background.md#221-architectural-requirements).

**Limits and review:** These are requirements, not evidence of deployed controls. Recheck authorization, field exclusions and access tests before any real transfer or change of scope.

## 2026-12-19 — Feature documentation and portability

**Owner:** ThroughLine founder. **Basis:** Request for consistent pilot documentation and instructions for moving the code between machines with different hardware, operating systems and software.

Keep the [feature guide](mvp-skeleton.md) clear about what runs, what requires a person and what is proposed. Connect the [measure definitions](kpi-register.md) to fictional records and known answers. Document how to obtain the same revision, reproduce the checks and recognize an unsupported environment in the [machine guide](../docs/running-on-different-machines.md).

**Limits and review:** Moving project code does not authorize moving client data or deploying a service. Recheck instructions when a feature, dependency, supported environment or release process changes. Test tools do not select a production technology.

## 2026-12-18 — Current interview scope

**Owner:** ThroughLine founder. **Basis:** Founder direction on whom to interview.

**Historical scope, superseded December 19.** Retain the interview method: start with the firm, then follow one recurring problem to a decision. The interview guide ([removed December 22, 2026](#2026-12-22--pdf-update-stronger-value-clearer-audiences)) asked how people did the work before proposing a solution.

**Limits and review:** There were no interview findings in this entry. Review the [current scope](brief.md#current-discovery-interviews) when the firm identifies who can change the workflow.

## 2026-12-18 — Measurement and review

**Owner:** ThroughLine founder. **Basis:** Approved service and reporting rules.

Measure process steps, not individual staff performance. A ThroughLine analyst verifies AI-assisted work against sources and agreed calculations before release. Clients decide what to change. This keeps the findings verifiable and focused on the workflow. Architecture documents describe requirements while implementation choices remain open.

**Limits and review:** These are design requirements, not evidence of a live service. Revisit the design when a documented client need or a tested constraint changes what the service must do.

## 2026-12-18 — Publishing and project records

**Owner:** ThroughLine founder. **Basis:** Founder approval of the stakeholder formats, contact details and publishing process.

**Printed revision labels on client-facing PDFs superseded [December 22, 2026](#2026-12-22--pdf-update-stronger-value-clearer-audiences).** Use a two-page [Product Overview](product-overview.md) and a 12-page [Technical Background](technical-background.md). Label fictional examples, protect identities, and include version, revision date, status and the shared contact line: Richard Casimir and Lloyd Walter · throughlineusa@gmail.com. Keep client records and raw interviews out of the project, including documents loaded as AI instructions.

Keep the [PDF generation tools](../scripts/pdf/README.md) with the editable text so a later revision can be reproduced and checked. Commit verified changes locally and push only on explicit request.

**Review:** Revisit these standards if the audience, contact details, document format or publishing process changes. The [pricing document](pricing.md) remains the authority on pilot terms and pricing.

## 2026-12-18 — Consistency across business documents

**Owner:** ThroughLine founder. **Basis:** Founder request to check shared facts across all business Markdown files.

The [working rules](../AGENTS.md) require checking the full `business/` folder before giving business advice and updating every affected document and PDF when a shared fact changes. This prevents an old price, contact or service description from surviving in another report.

**Limits and review:** Preserve historical decisions and audience-specific detail. Revisit the rule if authoritative business records move outside `business/`.

## 2026-12-18 — Business basis for working rules

**Owner:** ThroughLine founder. **Basis:** Founder direction that every rule and action in [AGENTS.md](../AGENTS.md) must serve a documented business purpose.

Each rule must link to the business decision, requirement or question it serves. This includes internal work. For example, the founder needs to understand how a calculation was made to check a [weekly report](product-overview.md#what-clients-receive). Explain unfamiliar steps with a ThroughLine example and record useful definitions and exercises so the founder can repeat the check.

**Limits and review:** A working instruction cannot turn a proposal into an approved commitment. Review the links whenever a rule or its business source changes. If a decision is missing or disputed, record the founder's resolution before adopting a new rule.
