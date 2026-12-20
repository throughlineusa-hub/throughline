# ThroughLine learning log

## 2026-12-17 — Reading project instructions

Open [AGENTS.md](../AGENTS.md). The title names the document, section headings group related rules and bullets describe individual actions.

```md
## 2. Teach while working

- Explain a new term or unfamiliar syntax briefly when it first appears. Use a ThroughLine example.
```

`##` starts a section. The `2.` is part of its name. The `-` starts a bullet. In preview mode the heading appears larger and the dash becomes a bullet.

**Try it:** Find the section on reports. If someone says the final stage accounts for 48% of waiting time, what numbers would let you check that claim? Compare your answer with the [deferred fictional clinic example](../business/overview.md#should-the-clinic-add-another-receptionist).

## 2026-12-17 — Instructions and settings

`AGENTS.md` explains how to work with you. `opencode.jsonc` sets the development model and names the business documents OpenCode should load. Changing the teaching style belongs in the first file; changing the default model belongs in the second.

## 2026-12-17 — Choosing a stakeholder document

Use the [Product Overview](../business/product-overview.md) for introductions. A clinic director and a factory manager can both see how ThroughLine would investigate delays and measure the effect of a change.

If the clinic director later asks, “Should we expand the handoff test to every shift?”, an executive summary of the pilot report would give the recommendation, wait times, staffing tradeoffs and limits of the evidence. That decision would require actual pilot results.

## 2026-12-17 — Checking a calculation before trusting an AI draft

**Fictional example from the original report.** A factory records four inspections for three units. One unit fails its first inspection and passes a retest. Counting events gives 1 failure in 4 inspections (25%). Counting first results gives 1 failure in 3 units (33.3%). The manager asked about units.

**Try it:** Move the retest into the next week. Should that week gain another first inspection? No. Select the first completed inspection for each unit across its history, then group by week. Filtering to the new week first can make the retest look like a first inspection.

## 2026-12-18 — Testing a report against the client’s decision

**Fictional example from the original report.** The first recorded event is check-in. A clinic manager considering another receptionist needs the wait **before** check-in. The correct report marks that wait as unknown. A zero would incorrectly suggest that nobody stood in line.

**Try it:** What extra observation would make the wait measurable? Record arrival and check-in start for the same visit, then subtract the arrival time from the check-in start time.

## 2026-12-18 — From an interview to a first test

The [interview guide](../discovery/interview-guide.md) starts with what the organization does, who it serves and how it delivers one product or service. Ask where the person fits into that work, then explore their priorities and one recent decision before suggesting a solution.

**Fictional practice case:** A planner asks for a weekly inventory chart. Ask, “When did you last change a production order? What did you know at that point?” If orders lock on Monday and stock counts arrive on Tuesday, even a perfect Tuesday chart comes too late. Check the timing with the people who prepare the counts.

**Try it:** Use fictional orders to compare what the planner could have known before Monday’s deadline with what became clear later. If the same order would have been placed either way, ask what else mattered before building a chart.

## 2026-12-18 — Checking a published report

The contact address appears twice in a PDF: as visible text and as the destination of a clickable email link. Our [PDF renderers](../scripts/pdf/README.md) use the Markdown contact line for both. The [decision log](../business/decision-log.md) explains why the team keeps these tools with the reports.

**Try it:** Run `sh scripts/pdf.sh --check product` from the project folder. Open the [Product Overview](../business/ThroughLine-Product-Overview.pdf) and click the address on page 2. Check the recipient in the draft, then close it without sending.

## 2026-12-19 — Counting requests instead of assignments

**Fictional example.** The [technical report](../business/technical-background.md#a-test-that-catches-the-wrong-denominator) counts three closed rental requests. One lacks a visit time. Counting the second assignment for W1 as another request would turn 1 of 3 (33.3%) into 1 of 4 (25%).

**Try it:** In the [event log](../synthetic/work-orders.csv), follow W1 in both groups. Which fields keep the two requests separate? Compare the [hand calculations](../synthetic/expected-results.md) with the [KPI definitions](../business/kpi-register.md). W2 in the rental group has no visit time; W2 in the condo group has a zero-hour response. Missing and zero answer different questions.

## 2026-12-19 — Moving the project to another machine

**Try it:** Follow the [machine guide](../docs/running-on-different-machines.md) to transfer a saved revision. Run the example in a folder whose name contains spaces. Compare the version, platform and both groups' completion times. The scripts find the input files relative to their own location, so your colleague does not have to copy your folder name. The PDF tool is less portable because it uses Mac-only libraries.
