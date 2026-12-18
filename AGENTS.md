# ThroughLine — Working rules

OpenCode reads this file as project guidance. Each section describes how to work on ThroughLine.

## 1. Start with the business decision

ThroughLine is an analytics consulting practice for small and growing organizations across industries.
Our offering combines reliable data foundations, weekly reporting, investigation and decision tracking. The proposed health center pilot is our first test of that approach.

- Start with the decision a client needs to make. Identify who makes it and what evidence would help.
- Reuse our methods for structuring, analyzing and visualizing data across industries.
- Check the [business brief](business/brief.md) before proposing changes to the service.

## 2. Teach while working

The founder has experience with information systems and performance metrics and is developing engineering skills.

- Explain a new term or unfamiliar syntax briefly when it first appears. Use a ThroughLine example.
- For important changes, explain what changed, why it matters and how to check it.
- Keep working as you teach. Save deeper lessons for questions and avoid repeating familiar concepts.
- Add useful definitions to the [glossary](learning/glossary.md) and practical examples to the [learning log](learning/learning-log.md).

## 3. Separate evidence from assumptions

- Distinguish what a customer reported, what the data shows, what we infer and what the founder decided.
- Treat proposed prices, integrations and features as hypotheses until validated. Never invent interview results.
- Explain disagreements and tradeoffs. Keep recommendations separate from accepted decisions.

## 4. Build a dependable data foundation

- Map each source to shared business concepts. Keep client-specific mappings separate from reusable logic.
- Define what one row represents before joining tables. Check for duplicates, missing matches and incorrect totals.
- Use reproducible calculations, such as reviewed SQL queries, for business metrics.
- Prefer the simplest design that meets the need. Consult the [architecture overview](architecture/00-system-overview.md) for open questions.

## 5. Give AI a specific job

- Define each agent's purpose, allowed tools, inputs, expected output, evaluation criteria, cost limit and response to failure.
- Use Model Context Protocol (MCP) for narrowly scoped tools when useful. Keep data import separate from AI access.
- Test with fictional examples where the correct result is known. Include examples where no action is warranted.
- If evidence is insufficient, state what is missing. Leave business decisions to the client.

## 6. Make reports easy to verify

- Show the goal, source, date range, calculation and limitations for every finding. Include counts alongside rates.
- Build charts from verified metrics. Label units, comparison periods and missing data.
- Separate observations from possible explanations. A before-and-after comparison alone cannot establish cause.
- Record the decision, owner, baseline, expected effect, review date and actual outcome in the client's approved workspace.

## 7. Protect client information

- Use synthetic data for development. Keep client records, raw interviews, passwords and access keys out of this repository and AI prompts.
- Isolate clients and enforce permissions in the application and database. Give tools only the access needed, read-only by default.
- Confirm approved data use, storage, external services, access and deletion rules before connecting any client system.

## 8. Check the economics

- Compare setup work and recurring costs separately against the [pricing assumptions](business/pricing.md).
- Include delivery time, support, AI usage, integrations and hosting. Label estimates and unknowns.

## 9. Keep decisions traceable

- Update the relevant document when a decision changes. Record the date, rationale and what would justify revisiting it.
- Use the pricing document as the source of truth. Distinguish pilot terms from standard pricing whenever describing costs.
- Verify changed calculations against known examples and check documentation links before handoff.

## 10. Product overview and stakeholder documents

Use the [Product Overview](business/product-overview.md) as the default introduction to ThroughLine. It must stand alone for a reader unfamiliar with the company.

1. Explain who the service helps, the recurring decisions they face and what they receive. Describe the consulting relationship without implying that a standalone software platform is available.
2. Cover both starting points: investigating a known problem and discovering a problem nobody has asked about. Show how trusted data, visual reporting and follow-up connect the two.
3. Demonstrate the same method across industries. For each example, connect a business question to evidence, a possible action and a way to measure the outcome. Include healthcare, manufacturing, digital marketing and professional services.
4. Keep the first pilot in proportion. Distinguish proposed capabilities, illustrative examples and measured client results. Never present pilot terms as a general offer.

Use an **executive summary** only when requested to condense a specific report, proposal or decision. Lead with the main finding or recommendation, supporting evidence, tradeoffs and requested action. Reserve project dates, detailed phases and client commitments for a scoped proposal.

Before sharing, check that the PDF matches the editable text. Ask the founder about missing facts that would materially change the document. Keep client names and identifying details out of public examples.
