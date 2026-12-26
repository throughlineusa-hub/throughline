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

**Hybrid model: cloud APIs for external uses, local AI for internal uses.** An application programming interface (API) lets software request information or a service. Classify both the task and the material. Keep uncertain inputs internal.

**External work.** An approved cloud API could retrieve public information. A cloud artificial intelligence (AI) service could help draft a public FAQ from cleared public material. Check the source and review the wording before use. Keep private records, internal prompts, findings and client drafts out of cloud AI, even if the eventual reader is outside ThroughLine.

**Approved records in.** Accept a file or use a separate importer to request agreed fields from the business’s system through a read-only data API. Agree on sources, fields, access, storage and deletion first. Permission to retrieve records does not authorize AI processing. For the fictional property exercise, use coded maintenance events and, when authorized and already available, non-identifying property-level counts, lease dates, aggregate rent-due and rent-collected totals, and aggregate survey scores.

**Internal work.** Reviewed calculations establish the numbers. With permission, local AI on an approved computer could help an analyst investigate or draft from verified group summaries screened for identifying details. Block model access to source systems, external services and publication. If the model fails, finish manually without cloud fallback. An analyst verifies each release and the business controls recipients. Never send internal analysis to a cloud model.

The [feature guide](mvp-skeleton.md#hybrid-model) describes the proposed safeguards. The [offline demonstration](../docs/property-backend.md) turns fictional maintenance events and property totals into charts and tables for analyst review. It and the one-week calculation example use neither an API nor an AI model.

## Current discovery interviews

Use the founder's own interview script, kept outside this project, with firms matching the three fit conditions. Hear one recent decision before suggesting a solution. Count firms separately from people.

**What we have heard so far.** One interview, with the operating lead of a small consulting firm. The notes were partly unclear, so treat this as provisional and customer-reported, not as evidence about other firms:

- Clients choose a smaller package and expect the results of a larger one. This was the strongest frustration.
- Client information arrives as Word documents, PDFs and Excel sheets. Which of them hold figures and which hold agreements is not known yet.
- Time goes to work outside the firm's core service, and the firm would rather spend it winning business.
- Confirm whether shared folders feed an informal comparison of current and desired states, and what client values constrain the options.
- Ask whether an AI agent would help, and with which step. No one has been asked yet, so this is the founder's idea and not a customer need.
- Verify whether repeat work is the only measure of impact. Frequency, cost and willingness to pay are unknown.

No property-management interview is recorded, and no measured result exists. The [Phase 4.5 guide](../docs/phase-4.5/README.md#what-we-heard-and-what-this-phase-does-about-it) shows which of these the fictional prototype addresses and which it does not. Learn the volume of work, current reports, data availability, approval paths, cost of the problem and willingness to pay. Ask separately about external services, data access and local AI. [Research](sources.md) suggests questions; it cannot establish what any firm needs.

## Retired property example

The [commercial decision](decision-log.md#2026-12-21--blind-spot-review-and-commercial-focus) retired the proposal. Keep fictional residential, commercial, mixed-use and association exercises separate; units and leased area are different denominators.

The historical design used rental and condominium maintenance with conditional occupancy, leasing, turnover, rent collection and resident satisfaction. See the [KPI register](kpi-register.md) and [feature guide](mvp-skeleton.md).

**Evidence needed and limits:** Confirm maintenance timestamps and the definitions, periods, and source totals for any added measures. Use existing authorized data only. For collection rate, permit aggregate rent due and collected by property and period; do not import transaction ledgers, tenant balances or unit-level delinquency. Exclude personal identifiers, addresses, notes, photos, individual survey responses and free text. Suppress small groups. Agree on a baseline, targets, effort limit, recipients and review dates. Existing portals restrict each owner to their properties and each board to its association.

Use only property-level rent-due and rent-collected totals in that exercise. No client intake or outreach is authorized by it.

See the founder decisions on [small businesses across industries](decision-log.md#2026-12-20--small-businesses-across-industries), the [hybrid model](decision-log.md#2026-12-20--hybrid-model) and [project-wide verification](decision-log.md#2026-12-20--verify-every-markdown-file).
