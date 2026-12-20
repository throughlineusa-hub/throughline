# Verify every Markdown update

**Standing rule:** Whenever a shared fact, decision, requirement or instruction changes, apply it across **all project Markdown files in the same change**. Follow the [founder’s decision](business/decision-log.md#2026-12-20--verify-every-markdown-file) and [working rules](AGENTS.md). This file is loaded by [OpenCode](opencode.jsonc); it is a review procedure, not a background file editor.

## Before editing

1. Identify what changed, what it replaces and how to check it. Read the relevant passages across **every** `business/**/*.md` file, including newly added subfolders. Record a founder decision in the [decision log](business/decision-log.md) first. Ask the founder about unresolved conflicts rather than guessing.
2. Use the [brief](business/brief.md) for audience and service, [pricing](business/pricing.md) for terms, the [feature guide](business/mvp-skeleton.md) for what works, the [KPI register](business/kpi-register.md) for calculations and [sources](business/sources.md) for research. Keep plans, examples and measured results distinct.
3. Inventory `**/*.md` recursively from the project root, including root files, new files and nested project folders. Include this file and `AGENTS.md`. Use the current tree, not a saved list or only the files Git says changed. Exclude private data, dependencies and version-control internals.

## Apply the change everywhere

- Review every file for the old wording, synonyms, implied assumptions, headings, links, diagrams, examples and numbers. Update each affected passage for its audience. Preserve useful history by marking replaced decisions as superseded.
- Carry changes through business documents, discovery, architecture, learning, fictional examples, setup, publishing and project instructions. Check related code, settings and templates. Keep focused proposals specific; avoid pasting generic text into unrelated sections.
- **Example:** ThroughLine serves small businesses across industries. The property management proposal covers one firm. The hybrid model uses cloud APIs for approved external work and local AI for internal work. A client report stays internal during analysis even if a client will receive it. Check both the general introduction and the scoped proposal against those distinctions.

## Before handoff

1. Repeat the inventory and search the full Markdown set for conflicts and old links. Check scope, prices, dates, contacts, permissions, calculations and implementation status against the sources. Review every [business basis](AGENTS.md#9-keep-decisions-traceable-and-business-documents-consistent) when changing rules.
2. Run `python3 scripts/check_docs.py` and compare its file count with the inventory. Run `python3 scripts/pilot_example.py` for the fictional calculations. Verify new examples independently. The checker covers selected patterns and links; a person must still review meaning.
3. Rebuild affected PDFs from Markdown on macOS with `sh scripts/pdf.sh`, then run `sh scripts/pdf.sh --check`. Inspect layout, figures, page counts, navigation and contact links using the [publishing guide](scripts/pdf/README.md). See the [machine guide](docs/running-on-different-machines.md) for other environments.
4. Review the complete diff and `git diff --check`. Fix failures or report explicitly what remains unverified. Commit verified in-scope changes together locally. Push only on explicit request. Report the change, files reviewed, checks, tested environment and any unresolved conflicts.
