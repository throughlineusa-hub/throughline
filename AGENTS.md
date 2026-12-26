# ThroughLine — Working rules

The [business documents](business/brief.md) define what ThroughLine does and why. This file translates those decisions into working instructions. The [founder's decision on working rules](business/decision-log.md#2026-12-18--business-basis-for-working-rules) applies to every section.

- **Before any task**, check the relevant facts across every Markdown file under `business/` (`business/**/*.md`), including new files and subfolders. Identify the business decision, requirement or open question the work serves and how to verify the result.
- **For every feature**, follow the [agent rule](agent-rule.md): register it, give it its own specification under `agents/` and keep it in a permanent lifecycle (section 12).
- **For every shared update**, follow [verify.md](verify.md), the project's central Information Systems Manager (ISM) control standard. Apply the change across all project Markdown and affected systems, including new and nested files, as required by the [founder's verification decision](business/decision-log.md#2026-12-20--verify-every-markdown-file).
- **Every rule must have a business basis.** The links under each heading apply to all instructions in that section. Add a more specific business link wherever a rule needs one. Code, settings, guides and learning materials explain how to carry out the work; they cannot establish business policy.
- **Keep the link valid in both directions.** When adding, changing or retiring a rule, check its business source. Record a new founder decision there first, then update this file in the same change. When a business document changes, review the rules it supports. If no source supports a proposed rule, flag the gap and ask the founder before treating it as approved.

## 1. Start with the business decision

**Business basis:** [Commercial focus](business/decision-log.md#2026-12-21--blind-spot-review-and-commercial-focus), [who we serve](business/brief.md#who-we-serve) and [discovery](business/brief.md#current-discovery-interviews).

- Start with the decision a client needs to make. Identify who makes it and what evidence would help.
- Measure process steps, not individual staff performance. Investigate where a handoff breaks down without ranking the people involved.
- Follow the [business development rule](business-development-rule.md). Actively approach only micro and small management consulting and professional services firms. Confirm one of the three needs before pitching. The [Family Health Center of Worcester page](business/decision-log.md#2026-12-25--family-health-center-of-worcester-page) is a one-time exception.
- Start with the paid Blind Spot Review after free discovery and a readiness check capped at one combined founder hour. Test package expectations, non-core work and impact using the [agreement kit](business/engagement-kit.md). Property work is an internal fictional exercise only.

## 2. Teach while working

**Business basis:** [Founder review of the work](business/decision-log.md#2026-12-18--business-basis-for-working-rules) and [engineering review responsibilities](business/technical-background.md#how-ai-assists-the-engineering-team).

- Build on the founder's experience with information systems and performance metrics. Teach the engineering skills needed to verify ThroughLine's work.
- Explain a new term or unfamiliar syntax briefly when it first appears. Use a ThroughLine example.
- For important changes, explain what changed, why it matters and how to check it.
- Keep working as you teach. Save deeper lessons for questions and avoid repeating familiar concepts.
- Add useful definitions to the [glossary](learning/glossary.md) and practical examples to the [learning log](learning/learning-log.md).

## 3. Separate evidence from assumptions

**Business basis:** [Discovery scope](business/brief.md#current-discovery-interviews), [research and limits](business/sources.md), [open pricing questions](business/pricing.md#questions-to-resolve) and [founder decisions](business/decision-log.md).

- Distinguish what a customer reported, what the data shows, what we infer and what the founder decided.
- Distinguish founder-approved proposal terms from buyer acceptance, standard prices and future features. HappyCo, Deltek and Buildium are measure-idea sources only, not evidence of local market conditions, buyer priorities, targets or results. Never invent interview findings.
- An interview can support a description of a problem. It cannot establish that ThroughLine improved an outcome. Keep interview evidence, public research and measured client results distinct.
- Explain disagreements and tradeoffs. Keep recommendations separate from accepted decisions.

## 4. Build a dependable data foundation

**Business basis:** [Operating requirements](business/technical-background.md#221-architectural-requirements), [record definitions](business/technical-background.md#232-logical-database-schema), [source checks](business/kpi-register.md#which-records-qualify), [fictional property reporting backend](business/decision-log.md#2026-12-20--fictional-property-reporting-backend), [fictional ingestion and history](business/decision-log.md#2026-12-20--fictional-ingestion-and-reporting-history), [property KPI catalog](business/decision-log.md#2026-12-20--broad-property-kpi-catalog), [expanded pilot measures](business/decision-log.md#2026-12-20--broader-property-management-and-pilot-measures) and [measurement decisions](business/decision-log.md#2026-12-18--measurement-and-review).

- Map each source to shared business concepts. Keep client-specific mappings separate from reusable logic.
- Apply the same definitions and completeness checks to approved exports and read-only external data APIs. Reconcile source totals and the reporting cutoff before analysis. Hold affected findings on incomplete, stale or conflicting records.
- Define what one row represents before joining tables. Check for duplicates, missing matches and incorrect totals.
- Use reproducible calculations, such as reviewed SQL queries, for business metrics.
- Use the [offline backend](docs/property-backend.md) only with its fictional data. Check a result against the source rows, repeat the run and test failures. Keep the one-week hand check as an independent reference. The history exercise accepts only its pinned fictional exports; it is neither a live importer nor a tamper-proof archive. Reconcile each cumulative delivery, retry and cutoff, and show that an earlier report survives a later load.
- Use the provisional KPI register for definitions, eligible records, missing data and exclusions. Choose measures for the workflow and property type. In the property exercise, reconcile maintenance events to requests and added property measures to approved aggregate source totals. Do not treat an unknown value as zero.
- Prefer the simplest design that meets the need. Consult the [architecture overview](architecture/00-system-overview.md) for open questions.
- Keep architecture documents technology-independent. Describe future requirements, responsibilities and checks without naming vendors, development frameworks or AI models. Choose the platform stack [after the pilot](business/decision-log.md#2026-12-19--offer-and-delivery).

## 5. Give AI a specific job

**Business basis:** [Hybrid model](business/decision-log.md#2026-12-20--hybrid-model), [AI agent responsibilities](business/technical-background.md#231-ai-agent-responsibilities), [failure and accuracy tests](business/technical-background.md#322-test-infrastructure), [property boundaries](business/decision-log.md#2026-12-19--property-data-and-review-boundaries) and [when to expand automation](business/technical-background.md#when-to-expand-the-service).

- Define each agent's purpose, allowed tools, inputs, expected output, evaluation criteria, cost limit and response to failure.
- Follow the hybrid model: cloud APIs for approved external uses and local AI for internal uses. Classify both the task and the material. Keep uncertain inputs internal until resolved.
- For external work such as public research or public-facing copy, check the service and exact data allowed before sending. Cloud AI receives only material cleared for external use. Verify its output against sources before use. Keep client records, private summaries, internal prompts and drafts out of cloud AI.
- For internal analysis and reporting, use local AI with permission on an approved computer. Block the model's external connections, web access and cloud fallback. Verify offline operation and check for external requests when connected.
- Give internal AI only reviewed, authorized group summaries and narrowly scoped local tools. Suppress small groups and revealing comparisons. Never give either model source credentials, individual records, importer access or publishing rights. The analyst must be able to finish without AI.
- Never use AI for tenant screening, eviction, decisions about an individual tenant or unit owner, or ranking employees.
- Test with fictional examples where the correct result is known. Include examples where no action is warranted.
- Reviewed calculations establish the numbers. A ThroughLine analyst must check every AI-assisted finding, chart and explanation against the approved evidence before releasing it to a client.
- If evidence is insufficient, state what is missing. Leave business decisions to the client.

## 6. Make reports easy to verify

**Business basis:** [What clients receive](business/product-overview.md#what-clients-receive), [what clients can verify](business/technical-background.md#what-the-engagement-delivers) and [pilot acceptance and review](business/mvp-skeleton.md#acceptance-and-review).

- Show the goal, source, date range, calculation and limitations for every finding. Include counts alongside rates.
- Build charts from verified metrics. Label units, comparison periods and missing data.
- Separate observations from possible explanations. A before-and-after comparison alone cannot establish cause.
- Record the decision, owner, baseline, expected effect, review date and actual outcome in the client's approved workspace.
- Verify each report and recipient before release. Use the client's approved channel. For the historical property scenario, use the firm's existing portals, restricted to each [owner or board's scope](business/mvp-skeleton.md#who-can-see-what).

## 7. Protect client information

**Business basis:** [Access and retention requirements](business/technical-background.md#221-architectural-requirements), [development safeguards](business/technical-background.md#311-developer-workstation), [project records](business/decision-log.md#2026-12-18--publishing-and-project-records), [property data limits](business/decision-log.md#2026-12-19--property-data-and-review-boundaries), [expanded pilot data scope](business/decision-log.md#2026-12-20--broader-property-management-and-pilot-measures) and [authorized data intake](business/mvp-skeleton.md#hybrid-model).

- Use synthetic data for development. Keep client records, raw interviews, passwords and access keys out of this repository and AI prompts. Store original notes only in approved storage outside the project, even if a folder is ignored by Git.
- [Project settings](opencode.jsonc) load the [brief](business/brief.md), [pricing](business/pricing.md), [verification rule](verify.md), [platform development rule](platform-rule.md) and [automation backtest rule](automation-rule.md) as AI instructions. Never put client records or raw interview content in any instruction file.
- For the fictional property exercise, use coded maintenance events and only the authorized property-level aggregates described in the [expanded scope](business/decision-log.md#2026-12-20--broader-property-management-and-pilot-measures). The rent-collection KPI permits property-level rent-due and rent-collected totals only. Exclude transaction ledgers, tenant balances, account numbers, unit-level delinquency, free text, photos, personal identifiers and individual survey responses. Any future unit-level delinquency reporting is restricted to authorized firm staff and board officers.
- Keep development assistants separate from client analysis. The founder permits the hosted coding assistant to receive project code, documentation and fictional data only ([decision](business/decision-log.md#2026-12-20--hosted-coding-assistant-for-project-materials)). Keep client workspaces and secrets out of prompts and handoffs.
- Only a separate importer may request approved fields from an authorized external data API. Use read-only credentials, restrict the request to the agreed source and scope, and never send analysis or prompts to that source.
- Isolate clients and enforce permissions in the application and database. Give tools only the access needed, read-only by default.
- Confirm approved data use, storage, external services, access and deletion rules before connecting any client system.

## 8. Check the economics

**Business basis:** [Review economics](business/pricing.md#blind-spot-review), [subscription hypothesis](business/pricing.md#subscription-hypothesis) and [cost and value measures](business/pricing.md#what-to-measure).

- Compare setup work and recurring costs separately against the pricing assumptions.
- Treat free readiness as acquisition. Track combined founder effort and the 50% recurring margin floor. Never count one-time fees as recurring. No public prices. Use only an approved private range on the first call; obtain written agreement before extra work.
- Include delivery time, corrections, support, local computing costs, external cloud API and data access fees, integrations and hosting. Attribute costs once to the activity that generated them. Compare local drafting with manual review on the same evidence. Label estimates and unknowns.

## 9. Keep decisions traceable and business documents consistent

**Business basis:** [Project-wide verification](business/decision-log.md#2026-12-20--verify-every-markdown-file), [document consistency](business/decision-log.md#2026-12-18--consistency-across-business-documents), [publishing and project records](business/decision-log.md#2026-12-18--publishing-and-project-records) and [feature documentation and portability](business/decision-log.md#2026-12-19--feature-documentation-and-portability).

- Use the [brief](business/brief.md) for service and interview scope, [pricing](business/pricing.md) for fees and pilot terms, the [decision log](business/decision-log.md) for approved choices, the [feature guide](business/mvp-skeleton.md) for implementation status, the [KPI register](business/kpi-register.md) for measures and cited research for measured facts.
- Apply [verify.md](verify.md) to every shared change. Discover and review every project Markdown file recursively. Update the source and all affected passages together. Match the facts while preserving each document's audience, level of detail and historical context. Regenerate affected PDFs.
- Record founder decisions in the decision log with the date, owner, decision, basis, limitations and what would justify revisiting them. Keep client decisions in the client's approved workspace.
- Before handoff, search all project Markdown files again for outdated or contradictory statements. Check shared claims such as pricing, dates, contacts, scope, hybrid model, metrics and whether work is proposed or complete. If the sources cannot resolve a conflict, show the founder the conflicting passages and ask rather than guessing.
- Verify changed calculations against known examples and check documentation links before handoff. For changes to this file, verify that every section links to business Markdown and that the cited passages support its rules.
- Follow dependencies into discovery, architecture, learning materials and the README. Keep the [machine guide](docs/running-on-different-machines.md) current when features or prerequisites change. Run the applicable example, [backend](business/decision-log.md#2026-12-20--fictional-property-reporting-backend), document and PDF checks there and report which environments were actually tested.
- Commit verified, in-scope changes locally with a clear Git message. Push only when the founder explicitly requests it.

## 10. Company overview and stakeholder documents

**Business basis:** [Commercial focus](business/decision-log.md#2026-12-21--blind-spot-review-and-commercial-focus), [publishing standards](business/decision-log.md#2026-12-18--publishing-and-project-records) [PDF update](business/decision-log.md#2026-12-22--pdf-update-stronger-value-clearer-audiences) and [distribution](business/playbook.md#route-one-item-at-a-time).

Use [At a glance](business/at-a-glance.md) for a [quick introduction](business/decision-log.md#2026-12-23--client-introduction), the two-page [Company Overview](business/product-overview.md) for more detail and the one-page [Executive Summary](business/executive-summary.md) for an owner or partner, limited to the current offer. Send one relevant item at a time. Write the 12-page Technical Background for IT readers only and never send it to a business reader. The two-page IT draft awaits hosting and control verification.

1. Apply the [value proposition decision](business/decision-log.md#2026-12-22--value-proposition-and-customer-validation). Show accessible, proactive and verifiable help through the reader’s decision. Treat the four customer tests as goals, never testimonials. Promise no growth or return.
2. Cover both starting points: investigating a known problem and discovering a problem nobody has asked about. Show how trusted data, visual reporting and follow-up connect the two.
3. Use “Schedule a discovery call” as the sole public invitation, except on the [Family Health Center of Worcester page](business/decision-log.md#2026-12-25--family-health-center-of-worcester-page). Keep fees private. Use the fictional margin example without attributing the change to scope creep. For consulting firms, compare the purchased review with later requests instead.
4. Distinguish proposals, demonstrations and measured results. Require a measurement plan in the agreement and separate written permission for publication.

In the Technical Background, assume technical knowledge, say what runs today, what is proposed and what is undecided, and cover AI assistance during development and testing as well as ongoing client analysis. Preserve the linked contents, five diagrams and the distinction between a proposed design and an implemented service.

For every stakeholder document:

- Keep the version, revision date and status in the Markdown. Print them only on drafts and IT documents; client-facing PDFs print the month. Use this contact line: **Richard Casimir and Lloyd Walter · throughlineusa@gmail.com**. Check the clickable email in the PDF.
- Label each illustrative example **Fictional** where it appears, including grouped examples in tables. Only present an actual outcome as a measured client result when verified and approved for sharing. Cite public research separately. Keep organizations, employers, clients and interviewees anonymous in examples.
- Keep recruitment language, green callout boxes, document approval sections and the redundant weekly-review chart out of the reports.
- Edit the Markdown first. Use the [PDF generation guide](scripts/pdf/README.md) and the renderers stored in this repository to regenerate affected PDFs. Check text, layout, page counts and links before sharing. Commit source and PDF together.

Beyond that document, use an **executive summary** only when requested to condense a specific report, proposal or decision. Lead with the main finding or recommendation, supporting evidence, tradeoffs and requested action. Reserve project dates, detailed phases and client commitments for a scoped proposal.

Ask the founder about missing facts that would materially change the document.

## 11. Build the interactive platform and test it automatically

**Business basis:** [Local interactive workspace, organization roles and auto-tests](business/decision-log.md#2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests), [password sign-in, saved accounts and per-organization databases](business/decision-log.md#2026-12-20--password-sign-in-saved-accounts-and-per-organization-databases), [Phase 1 reporting automation](business/decision-log.md#2026-12-20--phase-1-fictional-reporting-automation), [three backtests and a workspace that stays up](business/decision-log.md#2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up), [Phase 2 KPI monitoring and alert management](business/decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management), [Phase 2.5 buyer trust and data integrity](business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity), [on-demand verified backup](business/decision-log.md#2026-12-21--on-demand-verified-backup), [four rule changes](business/decision-log.md#2026-12-21--four-fictional-monitoring-rule-changes), [Phase 3 intake and run orchestration](business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration), [Phase 3 intake limits](business/decision-log.md#2026-12-21--phase-3-intake-limits), [Phase 4 management reporting and analyst review](business/decision-log.md#2026-12-21--phase-4-management-reporting-and-analyst-review), [Phase 4.5 reusable engagement analysis](business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis), [engagement scope](business/decision-log.md#2026-12-21--engagement-scope-kickoff-page-tracker-and-goal-view), [who can see what](business/mvp-skeleton.md#who-can-see-what) and [fictional property reporting backend](business/decision-log.md#2026-12-20--fictional-property-reporting-backend).

- Follow the standing [platform development rule](platform-rule.md): develop the front end and back end for user interaction, host them on a server configured by session variables and keep automated tests that report issues to the admin team.
- Model users as organizations with admins and employees. Employees see only assigned scopes; an organization admin sees and assigns all of that organization's scopes; operator admins see test reports, not client rows. Enforce every limit on the server and test it, including the same scope code in another organization.
- Keep the server on this computer and the data fictional until a founder decision approves deployment, real users or client data. Store only salted password hashes, open each organization's own database read-only for dashboard queries, and describe the accounts as practice accounts, not client accounts ([password and isolation decision](business/decision-log.md#2026-12-20--password-sign-in-saved-accounts-and-per-organization-databases)).
- Keep [reporting automation](docs/local-workspace.md#automation-center) on demand and separate from software tests. In the workspace only the fictional property firm's admin can start or inspect it. Use the existing importer for the three prepared deliveries. Check retries, interruptions, access and preservation of earlier reports. Success means ready for analyst review.
- Keep [KPI monitoring](docs/local-workspace.md#alert-center) rules-based, deterministic and on demand. Read only verified dated reports; never invent a target, treat unknown as zero or present a hypothesis as a finding. Keep evidence and the audit trail append-only, prevent duplicate alerts and state that resolving an alert does not show an outcome improved. Org admins manage their organization's alerts; employees see assigned properties only; operators see run health only.
- Make every finding verifiable: keep **Verify this finding** scoped to the person's properties, rebuild from verified reports, hold on a mismatch and never expose source records. Check engines against independent hand answers (`python3 -m throughline.validation`), report rule limitations for founder decision instead of changing rules, and follow the [release procedure](docs/phase-2.5/release-procedure.md) so no change silently invalidates earlier reports, evidence or permissions.
- Keep the [backup](docs/local-workspace.md#back-up-the-workspace) on demand: copy outside the project, verify every copy before trusting it, restore only into an empty folder and never copy practice logins. Add no schedule or off-site copy without a new founder decision.
- Take exports only from each organization's local [intake folder](docs/local-workspace.md#runs-intake-validation-and-the-whole-pipeline). Translate them through a client mapping that holds no business rules. Accept or hold each delivery whole, with plain-language reasons and fixes, and never turn a blank into zero. Apply the approved size, freshness, order and resubmission limits; change them only with a new founder decision. Keep runs idempotent, resumable and one per organization at a time. Only the organization's admin sees its Runs tab; operators see run health only. Measure processing time apart from human review and correction time, by step, never by person. Install new code only through `python3 -m throughline release`, which must pass the tests, documentation checks and three backtests; never add a way to skip it.
- Follow the standing [automation backtest rule](automation-rule.md): every automation passes three backtests in disposable copies before it executes, and a failed backtest stops the live run. Never add a way to skip them. A new automation needs its own three backtests, a deliberately broken case and a live check before it can be turned on.
- Keep the local server running with the [keep-alive](docs/local-workspace.md#keep-the-workspace-running). It restarts only a server it started, never stops another program and records outages on the device only.
- Keep issue reports on the device: dated JSON and Markdown files plus the operator's Issues panel. Add no email, chat or other outbound channel without a new founder decision.
- Build [management reports](docs/local-workspace.md#reports-management-reports-and-analyst-review) only from verified reports and recorded monitoring evidence; add no KPI, target or classification without a founder decision. Generate on demand after three backtests. Only an organization analyst reviews, verifies and approves; the admin prepares and cannot approve their own draft; operators see no reports. Keep review history append-only, never change an approved version and recheck evidence before approval. Record machine time apart from human minutes, never per person, and claim no labor saving.
- Keep [engagements](docs/phase-4.5/README.md) isolated as strictly as organizations: a consultant reaches only assigned engagements, and revoking or finishing ends access at once with a reason on record. Keep methods free of client data. Keep direction (approved margins only) apart from target status (client-stated targets only). Release a recommendation to a briefing only after an independent review, and label its expected benefit a hypothesis.
- Keep [engagement scope](docs/phase-4.5/README.md#9-scope-and-goals) [fictional and person-led](business/decision-log.md#2026-12-21--engagement-scope-kickoff-page-tracker-and-goal-view): a person sorts every request, an extra stays "not agreed yet" until the written answer is recorded, and the tracker follows only a kickoff page both sides signed. Keep [packages as data](business/decision-log.md#2026-12-22--packages-side-by-side-coverage-and-hours-on-extra-requests) with the evidence behind each line, never interview notes, and never change what a signed page was signed against. Record hours by request, never by person, and keep unrecorded hours apart from zero. Add no price, hourly rate, invoice, message or AI agent. Build no Word or PDF intake and no workload view without a new founder decision.
- Never change an approved report: open a correction with its category and reason, and show **client not yet informed** until a person records it. An access error opens a disclosure incident, and a person tells the client [the same day](business/decision-log.md#2026-12-21--phase-45-policy-answers). Send nothing automatically. Label settings that await the founder as proposed, and rebuild an earlier check with the rule version it was made under.
- Run `python3 -m throughline autotest` before handoff and report its result. When a feature changes, add a live check for it and confirm a deliberately broken case is reported. Use the [workspace guide](docs/local-workspace.md) for commands and expected answers.

## 12. Keep every capability connected and maintained

**Business basis:** [Phase 3.5 continuous engineering and agent-ready architecture](business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture), [feature documentation and portability](business/decision-log.md#2026-12-19--feature-documentation-and-portability) and the [hybrid model](business/decision-log.md#2026-12-20--hybrid-model).

- Follow the standing [agent rule](agent-rule.md). Finishing a phase delivers its first capabilities; responsibility for Phases 1, 2, 2.5, 3 and every later phase continues. Keep each phase's backlog current ([Phase 1](docs/phase-1/backlog.md), [Phase 2](docs/phase-2/backlog.md), [Phases 2.5 to 3.5](docs/phase-3.5/README.md#permanent-backlogs), [Phase 4](docs/phase-4/README.md#permanent-backlog), [Phase 4.5](docs/phase-4.5/README.md#permanent-backlog)).
- Build no isolated feature. Answer the Definition of Ready questions in the agent rule before building. A feature is done only when it is registered in [`agents/registry.json`](agents/registry.json), has its own specification following the [agent standard](agents/agent-standard.md), passes its unit and [cross-phase tests](tests/test_cross_phase.py) and a deliberately broken case, and `python3 -m throughline capabilities check` passes. After editing the registry, run `python3 -m throughline capabilities render`.
- Specifications describe; code does the work; the server decides access. Never treat a Markdown file as permission, and load a specification only when the work touches that capability.
- Keep business logic, capability interfaces, specifications and future adapters separate. Add no separate service, database, AI model or process per capability without a verified need. Extend the Phase 3 orchestrator instead of building another.
- Exchange the [communication contract](agents/agent-communication.md) between capabilities: identity comes from the signed-in session, never the request.
- Prepare for MCP only as [documented](agents/mcp-readiness.md). Install, configure or start no MCP server and expose no tool without a new founder decision. Never connect the hosted coding assistant to client-analysis capabilities.
- Assess every change against earlier phases and the registered dependents; preserve historical evidence and its version.
