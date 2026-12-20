# ThroughLine | Residential property management decision log

Record approved decisions about ThroughLine here. For each entry, give the date, owner, choice, basis, limits and reason to revisit. Link to the document that governs the work. Keep client decisions in the client's approved workspace and raw interview notes outside this project.

## 2026-12-20 — Residential property management only

**Owner:** ThroughLine founder. **Basis:** The founder directed the entire project toward residential property management. The buyer is the management firm. The decision to test is whether to change maintenance routing or follow-up for rental properties or condominium common areas.

Use the [business brief](brief.md) for the market and the [mixed-portfolio proposal](executive-summary-property-condos.md) for the single proposed engagement. Retire documents, publishing targets and examples outside that market. Show how the same method works for different property decisions: start with a known problem or an overlooked change, check the records, consider an action and measure what happens. Keep the [general introduction](executive-summary-property-management.md) separate from the offer.

**Limits and review:** This replaces earlier directions about the range of examples and interviews. It does not confirm a buyer, an interview finding or a client result. Revisit the market only on a new founder decision supported by evidence.

## 2026-12-20 — Local AI and external data access

**Owner:** ThroughLine founder. **Basis:** Reduce disclosure of property information while allowing the firm to use records held in its existing systems.

For ThroughLine analysis and reporting, use **local AI only**. Any artificial intelligence (AI) model must run on an approved computer, with external services and cloud fallback disabled. With the firm's permission, it may assist an analyst using approved, verified summaries only. Keep individual records, credentials and source access away from the model. If AI is unavailable, unnecessary or unreliable, the analyst finishes from verified calculations. The analyst reviews every release; the firm makes the decision.

An approved export or a separate, read-only connection to an external application programming interface (API) may supply data. An API is a way for software to request information from another system. Authorize each source, purpose, field, period and recipient before use. A data connection does not authorize external AI processing, changes to source records or access to unrelated data. The [intake and local review requirements](mvp-skeleton.md#external-data-and-local-ai) define the checks.

**Limits and review:** These are requirements. No live connection, model, device for client work or subscriber platform has been approved or deployed. Both founders develop and consult; their two Macs are for testing with fictional data. The choice of coding assistant is separate from client analysis. Test reproducibility, offline operation, access limits and time per accepted report before adopting tools. Revisit a source if permissions, cost or completeness change. A failed test calls for manual review, not a switch to cloud AI.

## 2026-12-19 — One property management pilot

**Owner:** ThroughLine founder. **Basis:** The prospective firm manages both rentals and condominium associations. The same management team could act on findings for either portfolio.

Propose **one pilot with one firm**, covering both portfolios. Start with full-service residential property managers with 2–10 employees in Greater Boston and surrounding Massachusetts communities. Prioritize property management in [discovery](brief.md#current-discovery-interviews); leave unit and property count tiers open. Use [maintenance measures](kpi-register.md) as interview hypotheses. Do not rank technicians.

**Limits and review:** No interview result, signed engagement or client outcome is recorded. Confirm the recurring decision, usable records and permitted audiences with the firm. Revisit scope if the two portfolios need different decisions or the evidence cannot support a useful test.

## 2026-12-19 — Offer and delivery

**Owner:** ThroughLine founder. **Basis:** Final fee clarification and preference to use the firm's existing tools while testing the service.

Charge one setup fee including the assessment and one fixed fee covering both months, as specified in [pricing](pricing.md#property-management-pilot). Offer consulting first. Use the firm's existing portals for approved owner and board summaries. The [general property introduction](executive-summary-property-management.md) and [mixed-portfolio proposal](executive-summary-property-condos.md) serve different readers of the same service. Only the latter asks the prospect to consider this pilot.

**Limits and review:** Select the subscriber platform's technology after the pilot. The [local AI requirement](#2026-12-20--local-ai-and-external-data-access) applies regardless of that choice. The monthly amount in pricing is a hypothesis. Review it against buyer feedback, measured setup and delivery effort, and value to the firm. The two founders each have 15 hours per week across the business; that is not a billable allowance.

## 2026-12-19 — Property data and review boundaries

**Owner:** ThroughLine founder. **Basis:** The firm, individual landlords and association boards need different information. The founder approved the exclusions and access limits below.

Exclude personal identifiers, free-text notes, photos, Social Security and driver's license numbers, and financial account numbers from pilot inputs. Use approved codes and structured events. Limit each audience to its authorized properties or associations. Unit-level delinquency is outside this pilot; in any future financial reporting restrict it to authorized firm staff and board officers, with aggregates only for owners.

AI must not screen tenants, inform evictions, decide matters about an individual tenant or unit owner, or rank employees. An analyst verifies all findings before release to any audience. Clients decide what to change. See the [feature and access guide](mvp-skeleton.md#who-can-see-what) and [technical requirements](technical-background.md#221-architectural-requirements).

**Limits and review:** These are requirements, not evidence of deployed controls. Recheck authorization, field exclusions and access tests before any real transfer or change of scope.

## 2026-12-19 — Feature documentation and portability

**Owner:** ThroughLine founder. **Basis:** Request for consistent pilot documentation and instructions for moving the code between machines with different hardware, operating systems and software.

Keep the [feature guide](mvp-skeleton.md) clear about what runs, what requires a person and what is proposed. Connect the [measure definitions](kpi-register.md) to fictional records and known answers. Document how to obtain the same revision, reproduce the checks and recognize an unsupported environment in the [machine guide](../docs/running-on-different-machines.md).

**Limits and review:** Moving project code does not authorize moving client data or deploying a service. Recheck instructions when a feature, dependency, supported environment or release process changes. Test tools do not select a production technology.

## 2026-12-18 — Current interview scope

**Owner:** ThroughLine founder. **Basis:** Founder direction on whom to interview.

**Historical scope, superseded December 19.** Retain the interview method: start with the firm, then follow one recurring problem to a decision. The [guide](../discovery/interview-guide.md) asks how people do the work before proposing a solution.

**Limits and review:** There were no interview findings in this entry. Review the [current scope](brief.md#current-discovery-interviews) when the firm identifies who can change the workflow.

## 2026-12-18 — Measurement and review

**Owner:** ThroughLine founder. **Basis:** Approved service and reporting rules.

Measure process steps, not individual staff performance. A ThroughLine analyst verifies AI-assisted work against sources and agreed calculations before release. Clients decide what to change. This keeps the findings verifiable and focused on the workflow. Architecture documents describe requirements while implementation choices remain open.

**Limits and review:** These are design requirements, not evidence of a live service. Revisit the design when a documented client need or a tested constraint changes what the service must do.

## 2026-12-18 — Publishing and project records

**Owner:** ThroughLine founder. **Basis:** Founder approval of the stakeholder formats, contact details and publishing process.

Use a two-page [Product Overview](product-overview.md) and a 12-page [Technical Background](technical-background.md). Label fictional examples, protect identities, and include version, revision date, status and the shared contact line: Richard Casimir and Lloyd Walter · throughlineusa@gmail.com. Keep client records and raw interviews out of the project, including documents loaded as AI instructions.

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
