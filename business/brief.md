# ThroughLine — Consulting for small businesses

**Better decisions. Fewer blind spots.** ThroughLine is a business analytics and advisory firm. **Your analyst, or an extension of your analytical team.** Make help accessible, look proactively for overlooked changes and show verifiable evidence. Offer independent judgment and adapt to existing tools.

## What customers should be able to say

These are design goals from the positioning discussion, **not customer quotes**. ThroughLine offers an independent analyst without requiring a firm to build a department. We start with existing tools and approved information, investigate a question and check for overlooked changes within scope. The client controls the records, decision and implementation.

| Intended experience | What to demonstrate |
|---|---|
| They catch things we miss. | Show how a different definition changes the decision, or explain why no action is indicated. |
| Their numbers are right. | Reconcile totals and let the reader reproduce the calculation. Withhold unsupported findings. |
| They make us look good. | Give the consultant a briefing they can defend, a clear account of uncertainty and a method they can reuse. |
| They’re easy to work with. | Start without files or passwords. Confirm scope, use authorized exports where feasible and walk through the evidence personally. |

Test immediate understanding, the next decision and longer-term measurement separately in [customer validation](validation-plan.md).

## Who we serve

Our method can help small businesses across industries. **Active outreach only to micro and small management consulting and professional services firms** (roughly 1–49 employees, a working segment). Use relationships, referrals and consulting partnerships. No paid ads. The founder approved [one exception](decision-log.md#2026-12-25--family-health-center-of-worcester-page), Family Health Center of Worcester.

Start with an owner or manager who makes a recurring decision, can act on the answer and can authorize access or bring in someone who can. Look for a meaningful cost of delay, rework or missed opportunities. Confirm the buyer, staff time and available evidence before proposing work.

Look for at least one of three needs: growing without an analyst, having reports but struggling to interpret them, or needing extra analytical capacity for consulting engagements. Confirm the need with an example. Google Workspace may make exports convenient; prevalence and ease are hypotheses. A provider never determines sensitivity or authorization.

Use [ThroughLine at a glance](at-a-glance.md) for a quick introduction and the [Company Overview](product-overview.md) for more detail. Follow the [business development rule](../business-development-rule.md) and [playbook](playbook.md) for qualification and distribution.

## The service

**Blind Spot Review.** Free discovery, then a free feasibility check capped at one combined founder hour. Use the [scope card and measurement plan](engagement-kit.md) to agree a paid, fixed-scope review of one decision. Confirm the package in the buyer’s own words. Obtain written agreement before extra work. Agree cadence with the client.

Lead with a one-page briefing and consultant walkthrough, then supporting charts and evidence on request. Test comprehension at 30 seconds, three minutes and 10–15 minutes. A second person checks findings and advice before release. A valid review may find no material issue. Keep onboarding personal until actual client difficulty warrants reconsideration.

Include detection within the authorized scope. Track preliminary diagnosis against one combined hour per client per month in a private spreadsheet, separate from presales readiness. Deeper investigation requires permission and separate agreed scope. The client owns implementation and stakeholder distribution.

**Consulting comes first.** Analysts investigate a known problem or look for overlooked changes, then advise the client. The client chooses what to do.

1. **Onboard personally.** Learn the client's goals, recurring decisions, systems and permissions. Assess which questions the records can answer.
2. **Check the records.** Agree on what counts as one order, project or request. Reconcile totals to the source and flag missing information. Measure process steps, not individual staff performance.
3. **Report in time for the decision.** Show trends, counts and gaps in charts. Check explanations with staff. A ThroughLine analyst verifies every finding and recommends a next step only when the evidence supports it. Match cadence to the measure: maintenance may be weekly; leasing, collections and satisfaction are usually reviewed by month or lease cycle if records support it.
4. **Follow up.** Record what the client chose and review outcomes against an agreed baseline.

**Subscriber platform, planned after the pilot.** The aim is for subscribers to explore verified measures, review recommendations and follow decisions. Use the firm's existing tools during the pilot. Validate recurring value and delivery costs before selecting the platform technology or making a subscription offer.

## How information would move

**Private by default.** Public means explicitly cleared. Approved business information stays private and limited to the documented purpose. Restricted or uncertain material waits for further authorization and safeguards. Excluded information is never collected. Confirm end-client permission independently. The [IT draft](it-security.md) lists unresolved controls. Only fictional data is authorized today.

**Hybrid model & sensitivity-tiered routing: cloud APIs for cleared external work; local AI or opt-in zero-training enterprise AI for internal work.** An application programming interface (API) lets software request information or a service. Classify both the task and the material. Keep uncertain inputs internal. Under the [December 28 sensitivity-tier decision](decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter), **High-Sensitivity / Regulated Data** stays strictly on **local AI servers only** (zero cloud egress), while **Standard-Sensitivity Small-Business Operational Data** may optionally use an **opt-in, single-tenant, zero-data-retention / no-vendor-training enterprise cloud AI endpoint** *only* with explicit written client consent. Consumer cloud AI remains blocked for all client data, and ThroughLine never trains shared model weights on client data (`CP-AI-002`).

**External work.** An approved cloud API could retrieve public information. A cloud artificial intelligence (AI) service could help draft a public FAQ from cleared public material. Check the source and review the wording before use. Keep private records, internal prompts, findings and client drafts out of public/consumer cloud AI, even if the eventual reader is outside ThroughLine.

**Approved records in.** Accept a file or use a separate importer to request agreed fields from the business’s system through a read-only data API. Agree on sources, fields, access, storage and deletion first. Permission to retrieve records does not authorize AI processing. For the fictional property exercise, use coded maintenance events and, when authorized and already available, non-identifying property-level counts, lease dates, aggregate rent-due and rent-collected totals, and aggregate survey scores.

**Internal work.** Reviewed hard-coded calculations establish the numbers and can never be overturned by AI. Across ThroughLine's [Operational Stage 0–7 Lifecycle](../agents/agent-lifecycle.md) (starting with governance and data intake/organization first and closing a continuous learning loop via the always-on Calibration Ledger, [TL-ANL-008](../agents/analytics/continuous-learning-agent.md), operational today as an offline fictional Tier 1 prototype), proposed Tier 2 runtime agents—operating strictly on verified, engagement-scoped summaries provided through the Model Context Protocol (MCP) gateway ([MCP scope requirements](../agents/mcp-scope-requirements.md)) and gated by [policies-agent.md](../agents/governance/policies-agent.md) (`TL-GOV-006`)—could help an analyst organize data, surface overlooked blind-spot observations, and draft client visualizations (including industry-agnostic risk heat maps). Low-risk operational workflow automations negotiated in writing with a client may run under deterministic guardrails, while bottom-line decisions, rule/model promotions, and client report releases always require human approval. Block model access to source systems, prohibited personal/payment/PHI fields, unauthorized external services, and publication. If the model fails, finish manually without unauthorized cloud fallback. An analyst verifies each release and the business controls recipients.

The [feature guide](mvp-skeleton.md#hybrid-model), [AI-native governance foundation](decision-log.md#2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance), [Operational Stage 0-7 lifecycle decision](decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), and [Sandbox MCP & Continuous Learning prototype decision](decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter) describe the safeguards. The [offline demonstration](../docs/property-backend.md), [Phase 4.5 consulting workspace](../docs/phase-4.5/README.md), fictional Tier 1 learning demo (`CLI learn demo`), offline Stage A Sandbox MCP Adapter (`CLI mcp-sandbox`), and standalone fictional prototype ([ask-throughline.html](../docs/prototypes/ask-throughline.html)) run locally without live AI or a network MCP server.

## Current discovery interviews

Use the founder's own interview script, kept outside this project, with firms matching the three fit conditions. Hear one recent decision before suggesting a solution. Count firms separately from people.

**What we have heard so far.** Two discovery interviews at one ~1-year-old small management consulting firm (its COO and its Chief Compliance Officer). Treat all points below as provisional and customer-reported from one firm, not as evidence about broader market demand or measured outcomes:

- **Client expectations and scope creep (COO's strongest frustration):** Clients buy lower-priced packages and expect premium results, creating unplanned work that hurts profitability.
- **Time diverted from business development (COO):** Non-core work (such as website updates and manual prep) pulls time away from winning clients; workload is uneven after a recent operational overhaul.
- **No standardized analytical framework (COO):** Consultants compare current vs. desired states informally, shaped by client values and leadership beliefs, without a documented reusable methodology.
- **Shared OneDrive intake & public AI use (COO):** Client financials and documents arrive as Word, PDF, and Excel files in shared OneDrive folders (manual prep hours unknown); the team already uses AI for external market research.
- **Informal impact measurement (COO):** Repeat projects serve as an informal satisfaction signal; no formal baseline-vs-outcome measurement process exists yet.
- **Risk heat maps, board cadence & pro-AI regulatory context (CCO):** Many clients in regulated industries (such as investment management) operate under pro-AI regulatory expectations yet do not know how to engage AI safely. The CCO highlighted industry-agnostic risk heat maps, monthly interim standard-deviation checks rolling into quarterly board risk-progress reporting, public regulatory reference awareness (such as `https://www.sec.gov/`), lifecycle structure, and explicit `"We will not engage in this activity"` privacy control points.
- **Still unknown:** How often scope problems happen and what they cost in hours/money; which exact OneDrive files hold numbers vs. signed agreements; and whether the firm has paid for analytics help before or will pay for ThroughLine.

No health-center interview and no property-management interview are recorded yet, and no measured client result exists. The [Phase 4.5 guide](../docs/phase-4.5/README.md#what-we-heard-and-what-this-phase-does-about-it) shows which of these the fictional prototype addresses and which it does not. Learn the volume of work, current reports, data availability, approval paths, cost of the problem and willingness to pay. Ask separately about external services, data access and local AI. [Research](sources.md) suggests questions; it cannot establish what any firm needs.

## Retired property example

The [commercial decision](decision-log.md#2026-12-21--blind-spot-review-and-commercial-focus) retired the proposal. Keep fictional residential, commercial, mixed-use and association exercises separate; units and leased area are different denominators.

The historical design used rental and condominium maintenance with conditional occupancy, leasing, turnover, rent collection and resident satisfaction. See the [KPI register](kpi-register.md) and [feature guide](mvp-skeleton.md).

**Evidence needed and limits:** Confirm maintenance timestamps and the definitions, periods, and source totals for any added measures. Use existing authorized data only. For collection rate, permit aggregate rent due and collected by property and period; do not import transaction ledgers, tenant balances or unit-level delinquency. Exclude personal identifiers, addresses, notes, photos, individual survey responses and free text. Suppress small groups. Agree on a baseline, targets, effort limit, recipients and review dates. Existing portals restrict each owner to their properties and each board to its association.

Use only property-level rent-due and rent-collected totals in that exercise. No client intake or outreach is authorized by it.

See the founder decisions on [small businesses across industries](decision-log.md#2026-12-20--small-businesses-across-industries), the [hybrid model](decision-log.md#2026-12-20--hybrid-model) and [project-wide verification](decision-log.md#2026-12-20--verify-every-markdown-file).
