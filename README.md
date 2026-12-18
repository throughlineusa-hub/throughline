# ThroughLine

ThroughLine helps leaders of small and growing organizations use their data to decide what needs attention, what to change and how to measure the result.

**Product Overview:** [Share the PDF](business/ThroughLine-Product-Overview.pdf) or [read the editable Markdown](business/product-overview.md). It explains the service through examples in healthcare, manufacturing, digital marketing and professional services.

**Technical Background & AI Architecture:** [Read the editable Markdown](business/technical-background.md) or [share the PDF](business/ThroughLine-Technical-Background.pdf). Follow a fictional factory’s inspection results from source records to a management decision. The report covers client control, AI responsibilities, the data model and the checks required before release.

**Proposed first pilot:** Patient wait times at one small health center. Read the [healthcare overview](business/overview.md), [healthcare PDF](business/ThroughLine-Healthcare-Overview.pdf), [market research and sources](business/healthcare-research.md) or [pilot executive summary](business/executive-summary.md) ([PDF](business/ThroughLine-Executive-Summary.pdf)). This proposal is separate from the [current discovery interviews](business/brief.md#current-discovery-interviews).

## Start here

1. Read the [working rules](AGENTS.md) to see how OpenCode collaborates with you.
2. Review the [business brief](business/brief.md) and [pilot terms](business/pricing.md).
3. Use the [interview guide](discovery/interview-guide.md) or [print the two-page guide](discovery/ThroughLine-Interview-Guide.pdf). Ask about one recent decision, then choose follow-ups that fit the person’s work.
4. Compare the evidence with the [15 architecture questions](architecture/00-system-overview.md).
5. Record founder decisions and reasons to revisit them in the [decision log](business/decision-log.md).

## Updating PDFs

Edit the Markdown, then run `sh scripts/pdf.sh` on macOS. Run `sh scripts/pdf.sh --check` to verify the saved copies. The [PDF generation guide](scripts/pdf/README.md) covers individual reports, layout checks and the interview guide.

## How to read these files

Markdown (`.md`) is plain text with formatting marks. In a preview, you see the formatting instead of the marks.

| In the source | In the preview |
|---|---|
| `# ThroughLine` | Document title |
| `## Start here` | Section heading |
| `- Check totals` | Bullet point |
| `**Goal**` | **Goal** |
| `[Working rules](AGENTS.md)` | [Working rules](AGENTS.md) |

Look up terms in the [glossary](learning/glossary.md) or try an example in the [learning log](learning/learning-log.md).

## Project settings

[opencode.jsonc](opencode.jsonc) selects the default development model and adds the brief and pricing to OpenCode's project instructions. `AGENTS.md` is discovered automatically.

Keep real client data and original interview notes in approved storage outside this project. Keep them out of AI instructions and prompts. Use fictional examples here.
