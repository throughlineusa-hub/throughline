# ThroughLine — Working rules

OpenCode reads this file as project guidance. Each section describes how to work on ThroughLine.

## 1. Start with the business decision

ThroughLine is an analytics consulting practice for small and growing organizations across industries.
Our offering combines reliable data foundations, weekly reporting, investigation and decision tracking. The [business brief](business/brief.md) identifies the current interview groups and describes the proposed health center pilot separately.

- Start with the decision a client needs to make. Identify who makes it and what evidence would help.
- Measure process steps, not individual staff performance. Investigate where a handoff breaks down without ranking the people involved.
- Reuse our methods for structuring, analyzing and visualizing data across industries.
- Before answering a ThroughLine business question, recommending a change or drafting project material, check the relevant facts across **every Markdown file under `business/`** (`business/**/*.md`), including new files and subfolders. The two files loaded automatically are only a starting point.

## 2. Teach while working

The founder has experience with information systems and performance metrics and is developing engineering skills.

- Explain a new term or unfamiliar syntax briefly when it first appears. Use a ThroughLine example.
- For important changes, explain what changed, why it matters and how to check it.
- Keep working as you teach. Save deeper lessons for questions and avoid repeating familiar concepts.
- Add useful definitions to the [glossary](learning/glossary.md) and practical examples to the [learning log](learning/learning-log.md).

## 3. Separate evidence from assumptions

- Distinguish what a customer reported, what the data shows, what we infer and what the founder decided.
- Treat proposed prices, integrations and features as hypotheses until validated. Never invent interview results.
- An interview can support a description of a problem. It cannot establish that ThroughLine improved an outcome. Keep interview evidence, public research and measured client results distinct.
- Explain disagreements and tradeoffs. Keep recommendations separate from accepted decisions.

## 4. Build a dependable data foundation

- Map each source to shared business concepts. Keep client-specific mappings separate from reusable logic.
- Define what one row represents before joining tables. Check for duplicates, missing matches and incorrect totals.
- Use reproducible calculations, such as reviewed SQL queries, for business metrics.
- Prefer the simplest design that meets the need. Consult the [architecture overview](architecture/00-system-overview.md) for open questions.
- Keep architecture documents technology-independent. Describe future requirements, responsibilities and checks without naming vendors, development frameworks or AI models. Technology choices remain open.

## 5. Give AI a specific job

- Define each agent's purpose, allowed tools, inputs, expected output, evaluation criteria, cost limit and response to failure.
- Use Model Context Protocol (MCP) for narrowly scoped tools when useful. Keep data import separate from AI access.
- Test with fictional examples where the correct result is known. Include examples where no action is warranted.
- Reviewed calculations establish the numbers. A ThroughLine analyst must check every AI-assisted finding, chart and explanation against the approved evidence before releasing it to a client.
- If evidence is insufficient, state what is missing. Leave business decisions to the client.

## 6. Make reports easy to verify

- Show the goal, source, date range, calculation and limitations for every finding. Include counts alongside rates.
- Build charts from verified metrics. Label units, comparison periods and missing data.
- Separate observations from possible explanations. A before-and-after comparison alone cannot establish cause.
- Record the decision, owner, baseline, expected effect, review date and actual outcome in the client's approved workspace.

## 7. Protect client information

- Use synthetic data for development. Keep client records, raw interviews, passwords and access keys out of this repository and AI prompts. Store original notes only in approved storage outside the project, even if a folder is ignored by Git.
- [Project settings](opencode.jsonc) load the [brief](business/brief.md) and [pricing](business/pricing.md) as AI instructions in every session. Never put client records or raw interview content in either file or any other instruction file.
- Obtain professional healthcare privacy advice before any health organization shares patient-related information with ThroughLine.
- Isolate clients and enforce permissions in the application and database. Give tools only the access needed, read-only by default.
- Confirm approved data use, storage, external services, access and deletion rules before connecting any client system.

## 8. Check the economics

- Compare setup work and recurring costs separately against the [pricing assumptions](business/pricing.md).
- Include delivery time, support, AI usage, integrations and hosting. Label estimates and unknowns.

## 9. Keep decisions traceable and business documents consistent

- Use the [brief](business/brief.md) for service and interview scope, [pricing](business/pricing.md) for fees and pilot terms, the [decision log](business/decision-log.md) for approved choices and cited research for measured facts. Distinguish pilot terms from standard pricing.
- When a fact or approved decision changes, update its source and every affected business Markdown file in the same change. Match the facts while preserving each document's audience, level of detail and historical context. Regenerate affected PDFs.
- Record founder decisions in the decision log with the date, owner, decision, basis, limitations and what would justify revisiting them. Keep client decisions in the client's approved workspace.
- Before handoff, search all business Markdown files again for outdated or contradictory statements. Check shared claims such as pricing, dates, contacts, scope, metrics and whether work is proposed or complete. If the sources cannot resolve a conflict, show the founder the conflicting passages and ask rather than guessing.
- Verify changed calculations against known examples and check documentation links before handoff.
- Commit verified, in-scope changes locally with a clear Git message. Push only when the founder explicitly requests it.

## 10. Product overview and stakeholder documents

Use the two-page [Product Overview](business/product-overview.md) as the default introduction to ThroughLine. The 12-page [Technical Background & AI Architecture](business/technical-background.md) is its technical companion. Each must stand alone for a reader unfamiliar with the company. Explain unfamiliar terms on first use.

1. Explain who the service helps, the recurring decisions they face and what they receive. Describe the consulting relationship without implying that a standalone software platform is available.
2. Cover both starting points: investigating a known problem and discovering a problem nobody has asked about. Show how trusted data, visual reporting and follow-up connect the two.
3. Demonstrate the same method across industries. For each example, connect a business question to evidence, a possible action and a way to measure the outcome. Include healthcare, manufacturing, digital marketing and professional services. Use the brief to distinguish examples the current interviews can inform from illustrations outside that round.
4. Keep the first pilot in proportion. Distinguish proposed capabilities, illustrative examples and measured client results. Never present pilot terms as a general offer.

In the technical report, cover AI assistance during development and testing as well as ongoing client analysis. Preserve the linked contents, five diagrams and the distinction between a proposed design and an implemented service.

For every stakeholder document:

- Show the version, revision date and status. Use this contact line: **Richard Casimir and Lloyd Walter · throughlineusa@gmail.com**. Check the clickable email in the PDF.
- Label each illustrative example **Fictional** where it appears, including grouped examples in tables. Only present an actual outcome as a measured client result when verified and approved for sharing. Cite public research separately. Keep organizations, employers, clients and interviewees anonymous in examples.
- Keep recruitment language, green callout boxes, document approval sections and the redundant weekly-review chart out of the reports.
- Edit the Markdown first. Use the [PDF generation guide](scripts/pdf/README.md) and the renderers stored in this repository to regenerate affected PDFs. Check text, layout, page counts and links before sharing. Commit source and PDF together.

Use an **executive summary** only when requested to condense a specific report, proposal or decision. Lead with the main finding or recommendation, supporting evidence, tradeoffs and requested action. Reserve project dates, detailed phases and client commitments for a scoped proposal.

Ask the founder about missing facts that would materially change the document.
