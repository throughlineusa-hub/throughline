# ThroughLine — System architecture overview

**Status:** Proposed industry-agnostic, foundationally AI-native and lifecycle-driven architecture for ThroughLine's business analytics, risk governance, and advisory service. Active commercial focus is micro and small management consulting and professional services firms (including firms advising regulated sectors such as investment management), plus one approved single-organization exception for Family Health Center of Worcester (where a dedicated Health Center Profile is planned). The retired property-management exercise is retained strictly as an offline fictional test fixture. The [hybrid model](../business/decision-log.md#2026-12-20--hybrid-model) separates external public-reference tools from internal client analysis. The [policies agent specification](../agents/governance/policies-agent.md) (`TL-GOV-006`) defines explicit refusal control points, and the [feature guide](../business/mvp-skeleton.md) separates these design requirements from what runs today.

The [Technical Background & AI Architecture report](../business/technical-background.md) details trust boundaries, environments, and verification checks. The [KPI register](../business/kpi-register.md) defines provisional calculation rules, and the [machine guide](../docs/running-on-different-machines.md) covers the offline prototype that runs today.

## Foundational two-tier architecture

ThroughLine is architected as a **foundationally AI-native system** built around two strictly separated tiers and explicit **system lifecycles**:

1. **Tier 1 — Deterministic Core (never overturned by AI):** Reviewed code and SQL handle data intake, schema mapping, prohibited-data blocking ([policies control points](../agents/governance/policies-agent.md)), reconciliation, metric calculations (counts, rates, baselines, sample standard deviations, suppression, ERM risk scores, and Risk-Reduction ROI), client/engagement isolation, versioned history, and three-backtest safety checks. **No runtime AI agent may ever overturn, edit, or bypass hard-coded deterministic code, access controls, or policy gates.**
2. **Tier 2 — Governed Runtime Agent Swarm (MCP-bounded):** Specialized runtime AI agents operate *above* Tier 1 through a governed Model Context Protocol (MCP) capability gateway (`capabilities.Gateway`), coordinated by a policy-gated orchestration layer inside a real-time governance loop. Agents help clients with:
   - **Data organization:** proposing structured field mappings and flagging schema/definition gaps from messy multi-format client inputs (spreadsheets, documents, exports) without altering business rules.
   - **MCP-bounded data inference:** analyzing **only** verified, scoped, policy-cleared data delivered through the MCP gateway—never raw unauthorized files, cross-client memory, or unverified assumptions.
   - **Proactive blind-spot observations:** surfacing overlooked shifts, concentration patterns, scope drifts, or operational bottlenecks the client was not yet asking about—labeled clearly as observations and hypotheses, never unproven causes.
   - **Client visualization & risk heat-map drafting:** helping clients develop decision-focused charts, **5-tier ERM scorecards**, and **industry-agnostic risk heat maps** grounded strictly in verified Tier 1 metrics, baselines, and sample standard-deviation (`σ`) bands.
   - **Compliance & policy control support:** working with the [policies agent](../agents/governance/policies-agent.md) (`TL-GOV-006`) to help compliance teams define auditable control points, explicit *"We will not engage in this activity"* exclusions, and monthly-to-quarterly governance packets.

**Public regulatory & macroeconomic reference (separate external route):** Where approved for an engagement, an isolated external read-only component may retrieve cleared public regulatory and macroeconomic documents from an industry-agnostic allowlist (`https://www.sec.gov/`, `https://fred.stlouisfed.org/`, `https://www.bls.gov/`, `https://www.census.gov/`, `https://www.hhs.gov/`, `https://www.hrsa.gov/`) to help firms see where they stand on integration or operational risk. Outbound requests carry **zero** private client data, identifiers, positions, or prompts. Retrieved material is cited with source URL and date and labeled as **public reference only, not legal, clinical, or investment advice**.

## Industry-agnostic risk & governance lifecycle

ThroughLine organizes every capability, dataset, model, and client engagement into explicit **lifecycles** so the same core system serves any industry without rebuilding trust controls:

1. **Define policy, scope, and control points.** Agree on the client's industry profile, decision owner, risk dimensions, agreed thresholds (or mark `Not established`), explicit *"We will not engage in this activity"* exclusions (such as no credit card numbers, SSNs, raw personal identifiers, or unauthorized PHI), retention/deletion schedule, and audience boundaries.
2. **Source and validate approved data.** Accept restricted exports or read-only authorized source feeds through a separate importer. Run deterministic prohibited-data blockers ([policies agent](../agents/governance/policies-agent.md)) before storage. Reconcile source control totals, dates, denominators, duplicates, and missing matches; quarantine bad deliveries whole.
3. **Model deterministically and package for MCP.** Run reviewed, versioned calculations in Tier 1 (counts, rates, baselines, sample standard deviations, concentration shares, small-group suppression). Expose only verified, non-identifying, engagement-scoped summaries through the governed MCP gateway.
4. **Orchestrate bounded AI assistance.** Under real-time policy governance (per-agent identity, delegated user session, tool allowlist/denylist, step/cost checkpoints), Tier 2 agents help organize inputs, run MCP-only inferences, surface blind-spot observations, and draft visualizations—including risk heat maps highlighting points of vulnerability.
5. **Review, report, and govern on cadence.** A human analyst verifies all numbers, visualizations, citations, and hypotheses before release. Support **monthly interim reporting** (tracking baseline and standard-deviation movement against comfort bounds) rolling into **quarterly board-level reporting** (tracking risk progress or reduction over time alongside recorded leadership decisions).
6. **Correct, handle incidents, and retire cleanly.** Keep approved versions immutable; issue versioned corrections with reasons; trigger same-day human disclosure notice on any access error; revoke access and verify deletion at engagement closeout while preserving versioned audit history.

### Fictional industry-agnostic examples

- **Fictional example — Risk heat map & board cadence (investment management / consulting):** Verified portfolio-level sector aggregates provided through MCP show exposure concentrated heavily in one sector beyond the board's agreed standard-deviation comfort band alongside shifting macroeconomic indicators. The visualization agent drafts a risk heat map flagging the sector as a **Very High vulnerability hotspot** for the monthly interim report, escalating to the quarterly board risk-progress review—prompting leadership to examine why exposure sits outside comfort bounds, without offering investment advice or ranking portfolio managers.
- **Fictional example — Engagement scope & margin review (management consulting):** A small consulting firm compares a client's purchased review package with incoming extra requests and verified monthly margins from reconciled exports, isolating each end client strictly and keeping reusable methodology templates free of client data.
- **Fictional example — Operational workflow review (health center exception, zero-PHI Path A):** A community health center exports Compliance-approved, pre-aggregated weekly visit-stage counts (booking lead time, check-in waits, follow-up completion) with a Compliance-set small-cell suppression floor and zero patient-level PHI, isolating process bottlenecks without evaluating clinical care or clinicians.
- **Retired fictional test fixture — Maintenance workflow (`W1`):** The offline rental/condominium maintenance dataset (`W1` assigned twice; condo closed, reopened, closed again at 32 hours) remains solely as a deterministic regression fixture to verify multi-scope isolation, event-grain joins, and missing-timestamp handling.

### What happens when a step fails?

| Condition | Required response |
|---|---|
| Prohibited data detected (e.g., credit card, SSN, unauthorized PHI) | Block before storage or MCP exposure under [policies-agent.md](../agents/governance/policies-agent.md); quarantine delivery whole and log sanitized refusal reason. |
| No API access | Use a permitted export if it preserves the needed history and passes the same deterministic checks. |
| Partial import, changed fields, or inconsistent control totals | Hold affected figures. Investigate the discrepancy before any analysis, MCP exposure, or visualization drafting. |
| Agent attempts to override hard-coded math, policy gate, or unauthorized tool | Deny immediately in deterministic runtime governance loop; log `agent_id` and session; alert reviewer. |
| Client declines AI, model fails, hits step cap, or invents a cause/figure | Halt agent safely; finish from verified Tier 1 figures manually. Never reroute internal work to cloud AI. |
| Unclear audience, missing consent, or failed authorization | Withhold the summary or heat map. Confirm recipient, end-client authority, and scope before release. |
| External public regulatory fetch fails, hits unallowlisted host, or contains private tokens | Block outbound request before transmission; complete regulatory lookup manually. |
| An aggregate is incomplete, unsafe to report (small cell), or cannot be reconciled | Omit/suppress that metric, report the gap, and continue only with unaffected verified measures. |

## What to investigate (technology-independent design questions)

| Area | Question to answer before building or activating |
|---|---|
| 01. Frontend & visualizations | Which interactive views and risk heat maps (5-tier ERM scorecards, monthly interim vs. quarterly board views) best support 30-second comprehension and human-AI pairing while preserving provenance to Tier 1 figures? |
| 02. Backend & lifecycles | Which lifecycle transitions run on demand vs. on an agreed cadence, and how do checkpoints preserve prior verified reports on failure? |
| 03. Records, denominators & risk math | What does one row represent in each industry profile (engagement, transaction summary, sector rollup, clinic aggregate)? How are baselines, standard deviations, and unknown values kept exact? |
| 04. MCP & AI tool boundaries | How do we prove runtime agents see **only** scoped MCP payloads, hold distinct `agent_id` identities, and cannot overturn hard-coded logic, reach raw files, or leak to external networks? |
| 05. AI task limits & certification | What step, retry, and cost limits bound an agent run? Which fictional and deliberately broken test cases must an agent pass to be certified before activation? |
| 06. External public & source integrations | Which public regulatory/macro domains (such as `https://www.sec.gov/`) are allowlisted for isolated read-only fetch? What permissions, fees, and delays apply to approved read-only client data feeds? |
| 07. Governance & board reporting | How do monthly interim risk snapshots roll up into quarterly board progress reports while keeping agreed comfort thresholds separate from invented targets? |
| 08. Decisions, KPIs & control points | Who approves each industry profile's *"We will not engage"* control points, baseline, review date, and remediation owner? |
| 09. Security, privacy & regulated data | How do we enforce organization/engagement isolation, HIPAA/zero-PHI boundaries (Health Center Profile), NDA flow-downs, and verified deletion at closeout? |
| 10. Infrastructure & scaling | Can every test machine reproduce deterministic figures? What approved local or compliant hosted environment meets client security and turnaround requirements? |
| 11. Costs & economics | Which costs are setup vs. recurring? Does bounded agent assistance reduce net analyst hours *after* verification and correction under ThroughLine's margin floor? |
| 12. Organizational & compliance context | Who owns policy updates, suppression floors, and risk definitions as a client's regulatory posture evolves? |
| 13. Data quality & reconciliation | How do we detect missing, stale, duplicate, conflicting, or prohibited-field deliveries across CSV, Excel, Word, and PDF inputs? |
| 14. AI evaluation & drift prevention | Can an agent distinguish missing evidence from no action needed, preserve every Tier 1 figure verbatim, avoid inventing causes, and improve only through human-approved versioned methods (never autonomous online weight updates)? |
| 15. Onboarding & cross-industry portability | Which deterministic modules, risk templates, and policy tests carry over cleanly when onboarding a new industry profile or client system? |

## Prototype check for what runs today

- **[Tier 1 screening and scoring](../agents/governance/policies-agent.md):** Both fictional intake profiles screen original fields before selecting columns. Restricted deliveries stay at the input boundary. A read-only comparison can use a verified engagement check without updating its report. Wider governance integrations remain proposed.

Today's working software runs **locally and offline on fictional data only** with **zero live AI agents and no active MCP server**:

- **Reusable consulting engagements (Phase 4.5):** Isolates fictional consulting firms, consultants, end clients, and engagements; reconciles differing spreadsheets; produces a one-page briefing, recommendation records, corrections, disclosure-incident tracking, outcome checks, side-by-side packages, signed kickoff pages, and scope/goal tracking ([Phase 4.5 guide](../docs/phase-4.5/README.md)).
- **Ask ThroughLine fictional UI prototype (`TL-CON-014`, proposed):** A standalone fictional browser prototype at [ask-throughline.html](../docs/prototypes/ask-throughline.html) (with the [walkthrough guide](../docs/prototypes/ask-throughline-guide.md) and [assistant specification](../agents/advisory/throughline-assistant.md)) demonstrates the COO/CCO workspace, guided chat, risk visuals, and `TL-GOV-006` boundaries offline without live AI or MCP exposure.
- **[Readiness and board view](../agents/analytics/board-view.md) (`TL-ANL-007`, offline only):** The same demonstration separates project work and checks fixed, reviewed fictional evidence before printing. A person initiates printing. No chat, account state, file import or automated posting enters the summary.
- **Interactive workspace, intake, monitoring, and reporting (Phases 1–4):** Exercises password sign-in with optional two-step codes, per-organization read-only databases, messy CSV/XLSX intake quarantine, three mandatory backtests before automation, rules-based KPI monitoring with append-only audit trails, **Verify this finding**, versioned analyst-approved management reports, on-demand verified backups, and local keep-alive ([local workspace guide](../docs/local-workspace.md)).
- **Capability registry and read-only gateway (Phase 3.5):** Lists all built and proposed capabilities in the [capability registry](../agents/agent-registry.md) under the [agent rule](../agent-rule.md), tested locally through a fake transport with no live MCP server exposed ([MCP readiness](../agents/mcp-readiness.md)).
- **Retired property regression fixtures:** The one-week hand check ([fictional events](../synthetic/work-orders.csv) vs. [known answers](../synthetic/expected-results.md)) and the [offline backend](../docs/property-backend.md) remain as deterministic calculation and history-preservation regression tests.

Before any Tier 2 runtime AI agent, live MCP adapter, public regulatory fetcher, or real client data is activated, repeat the [acceptance checks](../business/mvp-skeleton.md#acceptance-and-review) (access denial, prohibited-data refusal, MCP boundary, offline verification, manual fallback, and no-action cases) and keep development, QA, acceptance, and production strictly separated.
