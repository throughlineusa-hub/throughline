# Rebuild and check ThroughLine's published PDFs

The Markdown files hold the wording. The Swift **renderers** turn that wording into pages, charts and links using the approved layouts. These tools run locally on macOS with the Xcode Command Line Tools (`swiftc`), AppKit, PDFKit, Helvetica and Georgia. No extra packages or online conversion service are required. See [running on different machines](../../docs/running-on-different-machines.md) for setup, Windows and Linux review, and transfer between computers.

These are publications about ThroughLine's small-business consulting service. The builder reads the Markdown in this project. It does not call an external service, connect to a client data API, run local AI or distribute reports to owners and boards.

## Update one document

From the project root, edit the Markdown, then run:

```sh
sh scripts/pdf.sh product
sh scripts/pdf.sh --check product
```

Replace `product` with any name below. You can pass several names separated by spaces. Omit the names to build or check all five PDFs. For the single pilot prospect use `condos`. The `property` summary is a general introduction.

| Name | Editable source | Output | Pages |
|---|---|---|---:|
| `product` | [Product Overview](../../business/product-overview.md) | [PDF](../../business/ThroughLine-Product-Overview.pdf) | 2 |
| `technical` | [Technical Background & AI Architecture](../../business/technical-background.md) | [PDF](../../business/ThroughLine-Technical-Background.pdf) | 12 |
| `condos` | [Rental and condominium pilot proposal](../../business/executive-summary-property-condos.md) | [PDF](../../business/ThroughLine-Executive-Summary-Property-Condos.pdf) | 1 |
| `property` | [General property management summary](../../business/executive-summary-property-management.md) | [PDF](../../business/ThroughLine-Executive-Summary-Property-Management.pdf) | 1 |
| `interview` | [Internal interview guide](../../discovery/interview-guide.md) | [PDF](../../discovery/ThroughLine-Interview-Guide.pdf) | 2 |

The [command](../pdf.sh) compiles the tools in a temporary directory. A build checks all selected documents before replacing any PDFs. `--check` renders in memory and exits with an error if a PDF is missing or differs. It does not write project files. A matching PDF is left in place even if its creation timestamp differs.

## Before sharing

1. Follow the [ISM verification standard](../../verify.md). Check the [service description](../../business/brief.md#how-information-would-move), [pilot terms](../../business/pricing.md#property-management-pilot) and approved KPI/ROI limits. Show the distinction between approved external cloud APIs, read-only source retrieval and internal local AI. Label examples fictional. Update version, revision date and status under each stakeholder document's title. Keep the contact line last. The renderer builds the email link from that address and checks it against [AGENTS.md](../../AGENTS.md).
2. Run `sh scripts/pdf.sh --check`. The [checks](Checks.swift) compare the Markdown and PDF word and number counts, page counts and contact links. They also check the technical report's bookmarks and contents links, and compare the saved pages, text and link destinations with the new render.
3. Open the changed pages in Preview. Read the columns in order, check headings and margins, compare the figures and diagram arrows with the source, and test the email and source links. Word counts alone cannot catch a misplaced label, a mistaken calculation or a broken external site.
4. Review the Git changes. Commit the Markdown, PDF and any template changes together.

## Changing a layout

These are document-specific templates. Keep the existing heading order, blank lines between blocks and `---` page breaks. For structural edits, update the relevant template: [Product](Product.swift), [Technical](Technical.swift), [Summary](Summary.swift) or [Interview](Interview.swift). Both executive summaries use the same template. If text overflows, shorten it or adjust the layout before publishing.

[Report.swift](Report.swift) handles shared typography, page headers and links. [Diagrams.swift](Diagrams.swift) positions the five technical diagrams: their labels come from the Markdown, but a change to the connections also requires updating the arrows in that file. [main.swift](main.swift) maps document names to templates and output paths.
