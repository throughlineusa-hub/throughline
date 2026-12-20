# ThroughLine decision log

Record approved decisions about ThroughLine here. For each entry, give the date, owner, choice, basis, limits and reason to revisit. Link to the document that governs the work. Keep client decisions in the client's approved workspace and raw interview notes outside this project.

## 2026-12-19 — One property management pilot

**Owner:** ThroughLine founder. **Basis:** The prospective firm manages both rentals and condominium associations. The founder's final clarification replaces the earlier two-firm idea and moves healthcare out of the active plan.

Propose **one pilot with one firm**, covering both portfolios. Start with full-service residential property managers with 2–10 employees in Greater Boston and surrounding Massachusetts communities. Prioritize property management in [discovery](brief.md#current-discovery-interviews); leave unit and property count tiers open. Use [maintenance measures](kpi-register.md) as interview hypotheses. Do not rank technicians.

**Limits and review:** No interview result, signed engagement or client outcome is recorded. Confirm the recurring decision, usable records and permitted audiences with the firm. Revisit scope if the two portfolios need different decisions or the evidence cannot support a useful test. The earlier [healthcare proposal](overview.md) is deferred.

## 2026-12-19 — Offer and delivery

**Owner:** ThroughLine founder. **Basis:** Final fee clarification and preference to use the firm's existing tools while testing the service.

Charge one setup fee including the assessment and one fixed fee covering both months, as specified in [pricing](pricing.md#property-management-pilot). Offer consulting first. Use the firm's existing portals for approved owner and board summaries. The [general property introduction](executive-summary-property-management.md) and [mixed-portfolio proposal](executive-summary-property-condos.md) serve different readers of the same service. Only the latter asks the prospect to consider this pilot.

**Limits and review:** The subscriber platform and choice of implementation tools come after the pilot. The monthly amount in pricing is a hypothesis. Review it against buyer feedback, measured setup and delivery effort, and value to the firm. The two founders each have 15 hours per week across the business; that is not a billable allowance.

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

**Historical scope, superseded December 19.** The original plan named four groups: professional services consulting, business operations, product marketing and senior software engineering. The [guide](../discovery/interview-guide.md) starts with the organization and follows one recurring problem to a decision. This lets us compare how people do the work before proposing a solution.

**Limits and review:** There were no interview findings in this entry. That round could not validate the healthcare or manufacturing examples. The health center proposal was separate. See the [current scope](brief.md#current-discovery-interviews).

## 2026-12-18 — Measurement and review

**Owner:** ThroughLine founder. **Basis:** Approved service and reporting rules.

Measure process steps, not individual staff performance. A ThroughLine analyst verifies AI-assisted work against sources and agreed calculations before release. Clients decide what to change. This keeps the findings verifiable and focused on the workflow. Architecture documents describe requirements while implementation choices remain open.

**Limits and review:** These are design requirements, not evidence of a live service. Revisit the design when a documented client need or a tested constraint changes what the service must do. Obtain professional healthcare privacy advice before any patient-related information is shared with ThroughLine.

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
