# ThroughLine — Residential property management consulting

**Mission:** Help residential property managers decide which maintenance requests need attention, where a handoff is breaking down and whether a change helped.

## Who we serve

ThroughLine focuses on **full-service residential property management firms with 2–10 employees in Greater Boston and surrounding Massachusetts communities**. The management firm is the prospective buyer. Its clients include landlords, investors, rental property owners and condominium associations. Confirm who can authorize spending, data use and changes to the workflow.

**Fictional example.** A manager wants to know whether to follow up sooner after assigning a repair. Checking open requests alongside completed jobs might reveal a queue that a completion report alone would miss. The [Product Overview](product-overview.md) shows how the same review can support rental owners and association boards.

## The service

**Consulting comes first.** Analysts investigate a known problem or look for overlooked changes, then advise the client. The client chooses what to do.

1. **Onboard personally.** Learn the client's goals, recurring decisions, systems and permissions. Assess which questions the records can answer.
2. **Check the records.** Agree on definitions, reconcile work orders to source totals and flag missing events. Measure process steps, not individual staff performance.
3. **Investigate and report weekly.** Show open work, elapsed time and gaps in charts. Check explanations with staff. A ThroughLine analyst verifies every finding and recommends a next step only when the evidence supports it.
4. **Follow up.** Record what the client chose and review outcomes against an agreed baseline.

**Subscriber platform, planned after the pilot.** The aim is for subscribers to explore verified measures, review recommendations and follow decisions. Use the firm's existing tools during the pilot. Validate recurring value and delivery costs before selecting the platform technology or making a subscription offer.

## How information would move

**Approved data in.** Start with a file the firm can export. If useful and permitted, a separate importer could instead read selected fields through an external application programming interface (API), a way for software to request data from another system. Agree on sources, fields, access, storage and deletion first. For this pilot, use coded maintenance events only. Exclude names, addresses, other personal identifiers, notes, photos and financial records.

**Local AI only.** If the firm permits artificial intelligence (AI), the model would run on an approved computer. Block the model's external connections. It could draft an explanation from verified group totals after a check for identifying details. It could not fetch records, contact an external AI service or release reports. If unavailable, the analyst completes the review manually. Local processing reduces disclosure risk; access and retention controls still matter.

**Reviewed information out.** The firm controls who receives each summary through its existing portals. Rental owners see only their properties. Each board sees only its association's common-area results. The [feature guide](mvp-skeleton.md#external-data-and-local-ai) describes the proposed safeguards. The existing calculation example uses fictional data and calls neither an API nor an AI model.

## Current discovery interviews

Start with a property management professional. Ask about the firm, the person's role and a recent decision before suggesting a solution. Seek the perspectives of the person who approves spending, the maintenance coordinator, rental owners and board representatives as available. Use the [interview guide](../discovery/interview-guide.md). Count distinct firms separately from people interviewed.

No interview findings are recorded. Confirm actual portfolio sizes, current reports, export or API availability, approval paths, time costs and willingness to pay. Ask separately whether the firm permits local AI assistance. No unit-count tiers are assumed. [Public sources](sources.md) suggest questions; they cannot establish what this firm needs.

## Proposed pilot: one firm managing rentals and condos

**One proposed pilot** covers rental maintenance and condominium common-area work at the same firm. **Question to validate:** Where do requests spend the most time, and should the manager test a change to routing or follow-up? Measure elapsed time between recorded steps. Check explanations with staff before recommending a change.

**Evidence needed:** Confirm which request, acknowledgment, assignment, first visit and completion times are reliable. Keep rental property and association results separate. Agree on a baseline, target, staff time limit and review date. If evidence is thin, identify what to record next. Provide analyst-reviewed summaries through the firm's existing portals for authorized audiences only.

**Status:** The prospect has not been confirmed as a participant. The [pilot terms](pricing.md#property-management-pilot) cover one setup with assessment and two months of consulting. The [MVP feature guide](mvp-skeleton.md) describes the smallest proposed test and the [KPI register](kpi-register.md) defines provisional measures. The [mixed-portfolio executive summary](executive-summary-property-condos.md) is for the prospect; the [general summary](executive-summary-property-management.md) introduces property management consulting.

See the founder decisions on [property management scope](decision-log.md#2026-12-20--residential-property-management-only) and [local AI and external data access](decision-log.md#2026-12-20--local-ai-and-external-data-access).
