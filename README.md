# ThroughLine

ThroughLine helps leaders use their data to decide what needs attention, what to change and how to measure the result. We are starting with small full-service residential property management firms in Greater Boston and nearby Massachusetts communities.

**One proposed pilot.** One firm manages rental properties and condominium associations. The two-month consulting engagement would investigate maintenance delays and test one change if warranted. Results stay separate by property and association. The [pilot terms](business/pricing.md#property-management-pilot) cover both portfolios. Participation and results are unconfirmed.

**[All features and pilot workflow](business/mvp-skeleton.md) · [Running on different machines](docs/running-on-different-machines.md) · [KPI definitions](business/kpi-register.md)**

## What to share

| Reader | Editable source | Ready to read |
|---|---|---|
| First introduction | [Product Overview](business/product-overview.md) | [2-page PDF](business/ThroughLine-Product-Overview.pdf) |
| The prospective firm | [Rental and condominium pilot proposal](business/executive-summary-property-condos.md) | [1-page PDF](business/ThroughLine-Executive-Summary-Property-Condos.pdf) |
| General property management audience | [Service introduction](business/executive-summary-property-management.md) | [1-page PDF](business/ThroughLine-Executive-Summary-Property-Management.pdf) |
| Technical reviewers | [Technical Background & AI Architecture](business/technical-background.md) | [12-page PDF](business/ThroughLine-Technical-Background.pdf) |
| Interviewers, internal | [Discovery interview guide](discovery/interview-guide.md) | [2-page PDF](discovery/ThroughLine-Interview-Guide.pdf) |

The general summary introduces the service. Only the mixed-portfolio proposal quotes the pilot. The [healthcare overview](business/overview.md), [earlier summary](business/executive-summary.md) and [healthcare research](business/healthcare-research.md) are deferred reference material.

## Run the local checks

From the folder containing this README, with Python 3.9 or newer:

```sh
python3 scripts/pilot_example.py
python3 scripts/check_docs.py
```

On Windows use `py -3` in place of `python3`. The first command checks [fictional work orders](synthetic/work-orders.csv) against [hand-calculated answers](synthetic/expected-results.md). The second checks local links and selected shared facts. Neither needs client records or a network connection. A subscriber platform is planned after the pilot; there is no web server to start.

## Start here

1. Read the [working rules](AGENTS.md) to see how OpenCode collaborates with you.
2. Review the [business brief](business/brief.md), [pricing](business/pricing.md) and [founder decisions](business/decision-log.md).
3. Use the [research notes](business/sources.md) and [interview guide](discovery/interview-guide.md). Confirm the decision before selecting a measure.
4. Trace the [workflow](business/mvp-skeleton.md#proposed-pilot-workflow) through the [KPI register](business/kpi-register.md), [15 architecture questions](architecture/00-system-overview.md) and fictional checks.
5. Record a new founder decision first, then update affected sources, working rules, guides, examples and reports together. Links point to the source; they do not copy changes automatically.

## Updating PDFs

Edit the Markdown, then run `sh scripts/pdf.sh` on macOS. Run `sh scripts/pdf.sh --check` to verify the saved copies. The [PDF generation guide](scripts/pdf/README.md) covers all seven documents, layout checks and individual commands.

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
