# ThroughLine learning log

## 2026-12-17 — Reading project instructions

Open [AGENTS.md](../AGENTS.md). The title names the document, section headings group related rules and bullets describe individual actions.

```md
## 2. Teach while working

- Explain a new term or unfamiliar syntax briefly when it first appears. Use a ThroughLine example.
```

`##` starts a section. The `2.` is part of its name. The `-` starts a bullet. In preview mode the heading appears larger and the dash becomes a bullet.

**Try it:** Find the section on reports. If someone says the final stage accounts for 48% of waiting time, what numbers would let you check that claim? Compare your answer with the [fictional clinic example](../architecture/00-system-overview.md).

## 2026-12-17 — Instructions and settings

`AGENTS.md` explains how to work with you. `opencode.jsonc` sets the development model and names the business documents OpenCode should load. Changing the teaching style belongs in the first file; changing the default model belongs in the second.

## 2026-12-17 — Choosing a stakeholder document

Use the [Product Overview](../business/product-overview.md) for introductions. A clinic director and a factory manager can both see how ThroughLine would investigate delays and measure the effect of a change.

If the clinic director later asks, “Should we expand the handoff test to every shift?”, an executive summary of the pilot report would give the recommendation, wait times, staffing tradeoffs and limits of the evidence. That decision would require actual pilot results.

## 2026-12-17 — Checking a calculation before trusting an AI draft

In the [technical report](../business/technical-background.md), a factory records four inspections for three units. One unit fails its first inspection and passes a retest. Counting events gives 1 failure in 4 inspections (25%). Counting first results gives 1 failure in 3 units (33.3%). The manager asked about units.

**Try it:** Move the retest into the next week. Should that week gain another first inspection? No. Select the first completed inspection for each unit across its history, then group by week. Filtering to the new week first can make the retest look like a first inspection.

## 2026-12-18 — Testing a report against the client’s decision

In the [technical report](../business/technical-background.md#33-acceptance-environment), the first recorded event is check-in. A clinic manager considering another receptionist needs the wait **before** check-in. The correct report marks that wait as unknown. A zero would incorrectly suggest that nobody stood in line.

**Try it:** What extra observation would make the wait measurable? Record arrival and check-in start for the same visit, then subtract the arrival time from the check-in start time.

## 2026-12-18 — From an interview to a first test

The [interview guide](../discovery/interview-guide.md) starts with what the organization does, who it serves and how it delivers one product or service. Ask where the person fits into that work, then explore their priorities and one recent decision before suggesting a solution.

**Fictional practice case:** A planner asks for a weekly inventory chart. Ask, “When did you last change a production order? What did you know at that point?” If orders lock on Monday and stock counts arrive on Tuesday, even a perfect Tuesday chart comes too late. Check the timing with the people who prepare the counts.

**Try it:** Use fictional orders to compare what the planner could have known before Monday’s deadline with what became clear later. If the same order would have been placed either way, ask what else mattered before building a chart.

## 2026-12-18 — Checking a published report

The contact address appears twice in a PDF: as visible text and as the destination of a clickable email link. Our [PDF renderers](../scripts/pdf/README.md) use the Markdown contact line for both. The [decision log](../business/decision-log.md) explains why the team keeps these tools with the reports.

**Try it:** Run `sh scripts/pdf.sh --check product` from the project folder. Open the [Product Overview](../business/ThroughLine-Product-Overview.pdf) and click the address on page 2. Check the recipient in the draft, then close it without sending.
