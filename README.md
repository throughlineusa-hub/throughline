# ThroughLine | Residential property management

ThroughLine helps property managers decide when to follow up on a repair, which handoff needs attention and whether a change helped. We focus on full-service residential property management firms with 2–10 employees in Greater Boston and nearby Massachusetts communities.

**One proposed pilot.** One firm manages rental properties and condominium associations. The two-month consulting engagement would investigate maintenance delays and test one change if warranted. Results stay separate by property and association. The [pilot terms](business/pricing.md#property-management-pilot) cover both portfolios. Participation and results are unconfirmed.

**[All features and pilot workflow](business/mvp-skeleton.md) · [Running on different machines](docs/running-on-different-machines.md) · [KPI definitions](business/kpi-register.md)**

## How the proposed service works

| Step | Responsibility |
|---|---|
| Retrieve | The firm approves a coded maintenance export or a read-only connection to an external data API, a way to request selected fields from another system. A separate importer handles the connection. |
| Calculate | Reconcile source counts. Calculate response, assignment, first visit and completion times. Keep open, canceled and reopened work visible. Mark missing times as unknown. |
| Draft | If authorized, **local AI only** may help explain verified group summaries on an approved computer. The model gets no individual records, internet access, source credentials or publishing rights. If it fails, finish manually. |
| Review | A ThroughLine analyst verifies every finding and recipient. The firm posts approved summaries in its existing portals, decides what to change and reviews the outcome. |

The [founder decision](business/decision-log.md#2026-12-20--local-ai-and-external-data-access) sets the privacy requirement. The [design and checks](business/mvp-skeleton.md#external-data-and-local-ai) describe how to meet it. **Today the project runs an offline example with fictional records and document checks.** Local AI and external data imports are proposed features. The subscriber platform is planned after the pilot.

## What to share

| Reader | Editable source | Ready to read |
|---|---|---|
| First introduction | [Product Overview](business/product-overview.md) | [2-page PDF](business/ThroughLine-Product-Overview.pdf) |
| The prospective firm | [Rental and condominium pilot proposal](business/executive-summary-property-condos.md) | [1-page PDF](business/ThroughLine-Executive-Summary-Property-Condos.pdf) |
| General property management audience | [Service introduction](business/executive-summary-property-management.md) | [1-page PDF](business/ThroughLine-Executive-Summary-Property-Management.pdf) |
| Technical reviewers | [Technical Background & AI Architecture](business/technical-background.md) | [12-page PDF](business/ThroughLine-Technical-Background.pdf) |
| Interviewers, internal | [Discovery interview guide](discovery/interview-guide.md) | [2-page PDF](discovery/ThroughLine-Interview-Guide.pdf) |

Use the general summary for an introduction and the mixed-portfolio proposal for the prospective firm. Only the latter quotes this engagement.

## Run the local checks

From the folder containing this README, with Python 3.9 or newer:

```sh
python3 scripts/pilot_example.py
python3 scripts/check_docs.py
```

On Windows use `py -3` in place of `python3`. The first command checks [fictional work orders](synthetic/work-orders.csv) against [hand-calculated answers](synthetic/expected-results.md). Expect median completion times of 10 hours for rentals and 19 hours for common areas. The second checks local links and selected shared facts. Neither needs a model, a network connection or client records.

## Start here

1. Read the [working rules](AGENTS.md) to see how OpenCode collaborates with you.
2. Review the [business brief](business/brief.md), [pricing](business/pricing.md) and [founder decisions](business/decision-log.md).
3. Use the [research notes](business/sources.md) and [interview guide](discovery/interview-guide.md). Confirm the decision before selecting a measure.
4. Trace the [workflow](business/mvp-skeleton.md#proposed-pilot-workflow) through the [KPI register](business/kpi-register.md), [15 architecture questions](architecture/00-system-overview.md) and fictional checks.
5. Record a new founder decision first, then update affected sources, working rules, guides, examples and reports together. Links point to the source; they do not copy changes automatically.

## Updating PDFs

Edit the Markdown, then run `sh scripts/pdf.sh` on macOS. Run `sh scripts/pdf.sh --check` to verify the saved copies. The [PDF generation guide](scripts/pdf/README.md) covers all five documents, layout checks and individual commands.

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

## Working from two Macs

Richard and Lloyd both develop software and consult. Use the [machine guide](docs/running-on-different-machines.md#working-together-on-two-macs) to share the same version through an authorized private GitHub repository or ZIP. Compare the fictional calculations on both Macs before testing any local drafting tool.

[opencode.jsonc](opencode.jsonc) selects the development assistant and adds the brief and pricing to OpenCode's project instructions. `AGENTS.md` is discovered automatically. These settings do not run ThroughLine's proposed local AI. Use fictional examples here. Keep client records, interview notes, reports and credentials out of the shared project and coding assistant.
