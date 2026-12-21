# ThroughLine — Consulting for small businesses

**Mission:** Help small business owners and managers use the records they already keep to decide what needs attention, what to change and whether it helped.

## Who we serve

ThroughLine serves **small businesses across industries**, including small property management businesses. Property management can cover residential rentals and multifamily housing, condominium or community associations, commercial buildings and mixed-use properties. Adapt decisions, records and measures to the asset and service type; occupancy by unit does not compare directly with leased commercial area or common-area maintenance.

Start with an owner or manager who makes a recurring decision, can act on the answer and can authorize access or bring in someone who can. Look for a meaningful cost of delay, rework or missed opportunities. Confirm the buyer, staff time and available evidence before proposing work.

Another small consulting firm is also a possible client. ThroughLine would analyze its client engagements with the same care, one engagement at a time. This is an [early direction being tested with fictional data](decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis), not an offer.

**Fictional examples.** A retailer deciding when to reorder needs to know which items run out before delivery. A design firm deciding when to review project scope needs to see hours used against work delivered. A property manager may ask why repairs remain open, whether vacant space is taking longer to lease, or whether owners receive clear reporting. The [Product Overview](product-overview.md) connects questions to possible tests.

## The service

**Consulting comes first.** Analysts investigate a known problem or look for overlooked changes, then advise the client. The client chooses what to do.

1. **Onboard personally.** Learn the client's goals, recurring decisions, systems and permissions. Assess which questions the records can answer.
2. **Check the records.** Agree on what counts as one order, project or request. Reconcile totals to the source and flag missing information. Measure process steps, not individual staff performance.
3. **Report in time for the decision.** Show trends, counts and gaps in charts. Check explanations with staff. A ThroughLine analyst verifies every finding and recommends a next step only when the evidence supports it. Match cadence to the measure: maintenance may be weekly; leasing, collections and satisfaction are usually reviewed by month or lease cycle if records support it.
4. **Follow up.** Record what the client chose and review outcomes against an agreed baseline.

**Subscriber platform, planned after the pilot.** The aim is for subscribers to explore verified measures, review recommendations and follow decisions. Use the firm's existing tools during the pilot. Validate recurring value and delivery costs before selecting the platform technology or making a subscription offer.

## How information would move

**Hybrid model: cloud APIs for external uses, local AI for internal uses.** An application programming interface (API) lets software request information or a service. Classify the task and its inputs before sending anything. If the boundary is unclear, keep the material internal.

**External work.** An approved cloud API could retrieve public information. A cloud artificial intelligence (AI) service could help draft a public FAQ from cleared public material. Check the source and review the wording before use. Keep private records, internal prompts, findings and client drafts out of cloud AI, even if the eventual reader is outside ThroughLine.

**Approved records in.** Accept a file or use a separate importer to request agreed fields from the business’s system through a read-only data API. Agree on sources, fields, access, storage and deletion first. Permission to retrieve records does not authorize AI processing. For the proposed property pilot, use coded maintenance events and, when authorized and already available, non-identifying property-level counts, lease dates, aggregate rent-due and rent-collected totals, and aggregate survey scores.

**Internal work.** Reviewed calculations establish the numbers. With permission, local AI on an approved computer could help an analyst investigate or draft from verified group summaries screened for identifying details. Block model access to source systems, external services and publication. If the model fails, finish manually without cloud fallback. An analyst verifies each release and the business controls recipients. Never send internal analysis to a cloud model.

The [feature guide](mvp-skeleton.md#hybrid-model) describes the proposed safeguards. The [offline demonstration](../docs/property-backend.md) turns fictional maintenance events and property totals into charts and tables for analyst review. It and the one-week calculation example use neither an API nor an AI model.

## Current discovery interviews

Interview small business owners, managers and staff across industries. Ask what the business does, who relies on it and how one recent decision unfolded before suggesting a solution. For the property proposal, seek the perspectives of the buyer, coordinator, rental owners and board representatives. Use the [interview guide](../discovery/interview-guide.md). Count distinct firms separately from people interviewed.

**What we have heard so far.** One interview, with the operating lead of a small consulting firm. The notes were partly unclear, so treat this as provisional and customer-reported, not as evidence about other firms:

- Clients choose a smaller package and expect the results of a larger one. This was the strongest frustration.
- Time goes to work outside the firm's core service, and the firm would rather spend it winning business.
- There is no formal framework for analyzing client data, which arrives through shared folders.
- Impact is judged informally, by whether clients come back.

No property-management interview is recorded, and no measured result exists. The [Phase 4.5 guide](../docs/phase-4.5/README.md#what-we-heard-and-what-this-phase-does-about-it) shows which of these the fictional prototype addresses and which it does not. Learn the volume of work, current reports, data availability, approval paths, cost of the problem and willingness to pay. Ask separately about external services, data access and local AI. [Research](sources.md) suggests questions; it cannot establish what any firm needs.

## Proposed pilot: one firm managing rentals and condos

**Starting profile for property outreach:** Small, full-service property managers in Greater Boston and surrounding Massachusetts communities, including firms with 2–10 employees. Property types may include residential rentals, multifamily, condominium or community associations, commercial and mixed-use buildings. The management firm is the prospective buyer. Owners and boards are stakeholders. No unit-count tiers are assumed.

**One proposed pilot** covers rental maintenance and condominium common-area work at the same firm. **Question to validate:** Where do requests spend the most time, and should the manager test a change to routing or follow-up? Measure elapsed time between recorded steps. Where existing authorized data support it, also review occupancy and vacancy, lease renewal and days to lease, turnover, property-level rent collection, and aggregate resident satisfaction. Select priorities with the firm; do not pool property types or audiences.

**Evidence needed and limits:** Confirm maintenance timestamps and the definitions, periods, and source totals for any added measures. Use existing authorized data only. For collection rate, permit aggregate rent due and collected by property and period; do not import transaction ledgers, tenant balances or unit-level delinquency. Exclude personal identifiers, addresses, notes, photos, individual survey responses and free text. Suppress small groups. Agree on a baseline, targets, effort limit, recipients and review dates. Existing portals restrict each owner to their properties and each board to its association.

**Status:** The prospect has not been confirmed as a participant. The [pilot terms](pricing.md#property-management-pilot) cover one setup with assessment and two months of consulting. The [MVP feature guide](mvp-skeleton.md) describes the proposed test and the [KPI register](kpi-register.md) defines provisional measures. The consolidated [Executive Summary](executive-summary-property-management.md) introduces property management and presents this one proposed pilot; the [Product Overview](product-overview.md) is the general company introduction.

See the founder decisions on [small businesses across industries](decision-log.md#2026-12-20--small-businesses-across-industries), the [hybrid model](decision-log.md#2026-12-20--hybrid-model) and [project-wide verification](decision-log.md#2026-12-20--verify-every-markdown-file).
