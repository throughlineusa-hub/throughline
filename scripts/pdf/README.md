# Rebuild and check ThroughLine's published PDFs

The Markdown files hold the wording. The Swift **renderers** turn that wording into pages, charts and links using the approved layouts. These tools run locally on macOS with the Xcode Command Line Tools (`swiftc`), AppKit, PDFKit, Helvetica and Georgia. No extra packages or online conversion service are required. See [running on different machines](../../docs/running-on-different-machines.md) for setup, Windows and Linux review, and transfer between computers.

These are publications about ThroughLine's small-business consulting service. The builder reads the Markdown in this project. It does not call an external service, connect to a client data API, run local AI or distribute reports to owners and boards.

## Update one document

From the project root, edit the Markdown, then run:

```sh
sh scripts/pdf.sh product
sh scripts/pdf.sh --check product
```

Select one or more names below, or omit names to build or check all ten PDFs.

| Name | Editable source | Output | Pages |
|---|---|---|---:|
| `intro` | [ThroughLine at a glance](../../business/at-a-glance.md) · [layout](Introduction.swift) | [PDF](../../business/ThroughLine-At-a-Glance.pdf) | 1 |
| `summary` | [Executive Summary](../../business/executive-summary.md) | [PDF](../../business/ThroughLine-Executive-Summary.pdf) | 1 |
| `product` | [Company Overview](../../business/product-overview.md) | [PDF](../../business/ThroughLine-Company-Overview.pdf) | 2 |
| `technical` | [Technical Background & AI Architecture](../../business/technical-background.md) | [PDF](../../business/ThroughLine-Technical-Background.pdf) | 12 |
| `review` | [Blind Spot Review](../../business/blind-spot-review.md) | [PDF](../../business/ThroughLine-Blind-Spot-Review.pdf) | 1 |
| `consulting` | [Consulting Firms](../../business/consulting-firms.md) | [PDF](../../business/ThroughLine-Consulting-Firms.pdf) | 1 |
| `kickoff` | [Sample kickoff page](../../business/kickoff-page-sample.md) | [PDF](../../business/ThroughLine-Kickoff-Page-Sample.pdf) | 1 |
| `health` | [Family Health Center of Worcester](../../business/family-health-center-worcester.md) · [layout](HealthCenter.swift) | [PDF](../../business/ThroughLine-Family-Health-Center-of-Worcester.pdf) | 1 |
| `analyst` | [Analyst Guide](../../business/analyst-guide.md) | [PDF](../../business/ThroughLine-Analyst-Guide.pdf) | 2 |
| `security` | [IT Security](../../business/it-security.md) | [PDF](../../business/ThroughLine-IT-Security.pdf) | 2 |

The [one-sheeter](../../business/one-sheeter.md) is built separately: `python3 scripts/pdf/one_sheeter.py` writes [its PDF](../../business/ThroughLine-One-Sheeter.pdf) using Google Chrome, the bundled Noto Sans font ([Apache 2.0](fonts/LICENSE-Apache-2.0.txt)) and the [logo](../../business/brand/ThroughLine-logo.svg). `scripts/pdf.sh --check` does not cover it, so compare the page with the Markdown by eye.

The [command](../pdf.sh) compiles the tools in a temporary directory. A build checks all selected documents before replacing any PDFs. `--check` renders in memory and exits with an error if a PDF is missing or differs. It does not write project files. A matching PDF is left in place even if its creation timestamp differs.

## Before sharing

1. Follow the [ISM verification standard](../../verify.md). Check the [service description](../../business/brief.md#how-information-would-move), [commercial boundaries](../../business-development-rule.md) and approved KPI/ROI limits. Show the distinction between approved external cloud APIs, read-only source retrieval and internal local AI. Label examples fictional. Update version, revision date and status under each stakeholder document's title. The PDF prints them only for a draft or IT document; a client-facing page prints the month ([decision](../../business/decision-log.md#2026-12-22--pdf-update-stronger-value-clearer-audiences)). Keep the contact line last. The renderer builds the email link from that address and checks it against [AGENTS.md](../../AGENTS.md).
2. Run `sh scripts/pdf.sh --check`. The [checks](Checks.swift) compare the Markdown and PDF word and number counts, page counts and contact links. They also check the technical report's bookmarks and contents links, and compare the saved pages, text and link destinations with the new render.
3. Open the changed pages in Preview. Read the columns in order, check headings and margins, compare the figures and diagram arrows with the source, and test the email and source links. Word counts alone cannot catch a misplaced label, a mistaken calculation or a broken external site.
4. Review the Git changes. Commit the Markdown, PDF and any template changes together.

## Changing a layout

Keep blank lines between blocks and `---` page breaks. Use [Guide and infographic](Guide.swift), [Technical](Technical.swift) or [Sample](Sample.swift). In a guide, `> ` marks the lead line, `- **Label.** text` a labeled point, a table starting with `2026` the two-measure chart, two columns a comparison and three columns the summary figures. Check both sides of a comparison for wrapping. Shorten overflowing text before publishing.

[Report.swift](Report.swift) handles shared typography, page headers and links. [Diagrams.swift](Diagrams.swift) positions the five technical diagrams: their labels come from the Markdown, but a change to the connections also requires updating the arrows in that file. [main.swift](main.swift) maps document names to templates and output paths.
