# ThroughLine | Consulting for small businesses

ThroughLine helps small business owners and managers use their records to decide what needs attention, what to change and whether it helped. We work across industries, including property management for residential, commercial, mixed-use and association portfolios. The first proposal remains a single firm managing rentals and condominium associations.

**One proposed pilot.** One property management firm manages rental properties and condominium associations. The two-month consulting engagement would review maintenance and, where existing authorized aggregates are ready, occupancy/leasing, turnover, rent collection and resident satisfaction. Results stay separate by property type and audience. The [pilot terms](business/pricing.md#property-management-pilot) remain $1,000 for both portfolios. Participation and results are unconfirmed.

**[All features and pilot workflow](business/mvp-skeleton.md) · [KPI catalog](business/kpi-register.md) · [Running on different machines](docs/running-on-different-machines.md) · [ISM verification standard](verify.md)**

## How the proposed service works

| Step | Responsibility |
|---|---|
| Retrieve | The firm approves a file or a read-only data API, a way to request selected fields from another system. A separate importer handles that connection. |
| Calculate | Reconcile source counts. Calculate maintenance times, plus approved property-level occupancy, leasing, turnover, collection and resident measures where records support them. Keep missing values unknown. |
| Draft | **Hybrid model:** cloud APIs may support approved external tasks, such as public research. Internal analysis may use local AI on an approved computer, with no external connection, source access or publishing rights. If a draft fails, the analyst finishes manually. |
| Review | A ThroughLine analyst verifies every finding and recipient. The client decides what to change and reviews the outcome. |

The [founder decisions](business/decision-log.md#2026-12-20--hybrid-model) set the AI boundary and [expanded pilot measure scope](business/decision-log.md#2026-12-20--broader-property-management-and-pilot-measures). Vendor references are measure ideas only, not targets or evidence of local demand. **Today the project runs an offline maintenance example with fictional records and document checks.** Cloud integrations, source imports and local AI are proposed. The subscriber platform is planned after the pilot.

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
4. Trace the [workflow](business/mvp-skeleton.md#proposed-pilot-workflow) through the [KPI catalog](business/kpi-register.md), [15 architecture questions](architecture/00-system-overview.md) and fictional checks. The pilot metrics beyond maintenance require approved, reconciled, aggregate source data.
5. For every shared update, follow [verify.md](verify.md): record the founder decision first, then apply it across all project Markdown, examples, settings and PDFs in the same change.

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

[opencode.jsonc](opencode.jsonc) selects the development assistant and adds the brief, pricing and [ISM verification standard](verify.md) to OpenCode's project instructions. `AGENTS.md` is discovered automatically. Under the [founder decision](business/decision-log.md#2026-12-20--hosted-coding-assistant-for-project-materials), the hosted assistant may receive project code, documentation and fictional data only. Keep client records, interviews, private reports and credentials out of the shared project and coding assistant. These settings do not run ThroughLine's proposed local AI.
