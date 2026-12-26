# ThroughLine | Consulting for small businesses

**Better decisions. Fewer blind spots.** ThroughLine provides analytical help to small businesses. Active outreach focuses on micro and small management consulting and professional services firms.

**Current priority:** [Customer validation](business/validation-plan.md). Interview firms about a recent decision before showing the fictional example. Measure delivery effort before quoting.

Start with the [Blind Spot Review demo](docs/phase-4.5/demo-walkthrough.md). Use the [business development rule](business-development-rule.md), [sales playbook](business/playbook.md) and [private scope and measurement kit](business/engagement-kit.md). The [discussion record](business/go-to-market-discussion.md) shows how the commercial choices were reached and what is still open. The property proposal is retired; its fictional exercise remains available.

**[All features and pilot workflow](business/mvp-skeleton.md) · [KPI catalog](business/kpi-register.md) · [Running on different machines](docs/running-on-different-machines.md) · [ISM verification standard](verify.md)**

## Run the fictional property review

**Should a manager follow up sooner after assigning a repair?** The [backend walkthrough for Richard and Lloyd](docs/property-backend.md) takes you from five fictional source files through the database to a chart you can check by hand. From this folder, use Python 3.9+ with SQLite 3.28+:

```sh
python3 -m throughline demo
python3 -m throughline check
python3 -m throughline review R01
```

Open `build/throughline/index.html` in a browser. On a Mac, run `open build/throughline/index.html`. On Windows substitute `py -3` for `python3`. Expect 1,143 requests over 26 weeks and 30 property-month summaries. For R01's final routine week, verify 11 closed, 6 open and 1 canceled, with a median of **37.93 hours** from assignment to first visit among 11 known waits.

The demonstration creates its own fictional data, local database and reports. Regenerate them on each computer. The preview contains all fictional scopes and is for analyst practice only.

## Practice file ingestion and history

This second exercise simulates a business sending the same cumulative records in two different file layouts. It accepts only the invented files pinned in the project; it does not read client exports or connect to a source system.

```sh
python3 -m throughline prepare
python3 -m throughline automate
python3 -m throughline automate --status
python3 -m throughline review R01 --as-of 2026-09-28
```

`prepare` sets up the fictional inbox once. **`automate`** first passes [three backtests](automation-rule.md) in disposable copies, then checks the inputs, loads the three deliveries, rebuilds and verifies the reports, then refreshes `build/throughline/history/index.html`. After a successful run it starts KPI monitoring, which passes its own three backtests. Run it again: expect zero new deliveries. `--status` lists attempts without starting a run. The [walkthrough](docs/property-backend.md#practice-file-ingestion-and-history) also shows how to run `ingest`, `history` and `check-history` separately.

## Explore the interactive workspace

**[Phase 1 testing checklist and screenshots](docs/phase-1/README.md)** — run the workflow, check the fictional figures and permissions, and reproduce a failure and successful retry.

**[Phase 2.5 testing checklist, integrity assessment and screenshots](docs/phase-2.5/README.md)** — verify a finding yourself with **Verify this finding**, check the independent answers (`python3 -m throughline.validation`), run the recovery exercise (`python3 -m throughline.recovery`) and read the risk register, readiness assessment and release procedure.

**[Phase 3 testing checklist and screenshots](docs/phase-3/README.md)** — take three fictional messy exports (CSV and XLSX) through one pipeline with `python3 -m throughline intake prepare` and `python3 -m throughline run`, watch a bad delivery held with plain-language reasons in the **Runs** tab, and release new code only after `python3 -m throughline release` passes.

**[Phase 3.5 continuous engineering and capability registry](docs/phase-3.5/README.md)** — every feature has its own specification in [`agents/`](agents/README.md) under the [agent rule](agent-rule.md), a permanent identifier in the registry and cross-phase tests. Check it with `python3 -m throughline capabilities check`. A read-only gateway prepares for a future MCP integration; nothing is exposed.

**[Phase 4 management reporting](docs/phase-4/README.md)** — the **Reports** tab builds versioned management reports from verified results after three backtests. An organization analyst reviews and approves; approved versions never change. Phase 5 is planned, not started.

**[Phase 4.5 reusable engagement analysis](docs/phase-4.5/README.md)** — a fictional consulting firm analyzes two fictional services clients, from differing spreadsheets to a one-page briefing, recommendation records, corrections, an outcome check, and packages side by side that fill in a signed kickoff page with a scope tracker and goal view. Run `python3 -m throughline engagements demo`, then follow the [5-minute walkthrough](docs/phase-4.5/demo-walkthrough.md).

**[Phase 2 testing checklist and screenshots](docs/phase-2/README.md)** — check KPI monitoring in the Alert Center: the worked alerts, held comparisons, review and audit trail, access limits, a failed backtest and recovery.

After the exercises above, start the server. Sign-in and the full tests need a [Python build with `hashlib.scrypt`](docs/running-on-different-machines.md#choose-the-task), the function used to protect practice passwords. Use a second Terminal window for the software checks.

```sh
python3 -m throughline serve
python3 -m throughline autotest
```

Open `http://127.0.0.1:8765` and sign in with a fictional practice account. The first `serve` creates the accounts and writes their temporary passwords to `build/throughline/practice-logins.md` on this computer only; each person chooses a new password at first sign-in and can turn on two-step codes. Each role sees only what the server allows, and each organization reads only its own database file.

- **`org1.admin` → [Automation Center](docs/local-workspace.md#automation-center):** Run the reporting workflow, inspect failures, retry and review maintenance at the last verified cutoff. Try the [isolated recovery exercise](docs/property-backend.md#practice-a-failure-and-retry).
- **`org1.admin` → [Alert Center](docs/local-workspace.md#alert-center):** See which measures need attention, which are held for missing or withheld data and which need no action; open the evidence; acknowledge, review and resolve alerts; adjust the fictional rule settings. `python3 -m throughline monitor` runs the same monitoring from Terminal after three backtests, and `monitor --status` lists runs and alerts. Employees see alerts for their own properties only.
- **`org1.admin` → [Runs](docs/local-workspace.md#runs-intake-validation-and-the-whole-pipeline):** Run intake, validation, three backtests, reporting, monitoring and the issue report in one go; see each stage, held deliveries with what to fix, and links to the reports and alerts each run produced. Employees have no Runs tab; operators see run health only.
- **Keep it running:** `python3 -m throughline keepalive install` (Mac) restarts the server after a crash and at every login; `keepalive status` shows outages and restarts. See the [workspace guide](docs/local-workspace.md#keep-the-workspace-running).
- **`operator` → Issues:** Inspect software checks and whether the workspace is up. `autotest` writes `build/throughline/issues/latest.md` on this computer only. The [workspace guide](docs/local-workspace.md) lists settings and roles.

## How the proposed service works

| Step | Responsibility |
|---|---|
| Retrieve | The firm approves a file or a read-only data API, a way to request selected fields from another system. A separate importer handles that connection. |
| Calculate | Reconcile source counts. Calculate maintenance times, plus approved property-level occupancy, leasing, turnover, collection and resident measures where records support them. Keep missing values unknown. |
| Draft | **Hybrid model:** cloud APIs may support approved external tasks, such as public research. Internal analysis may use local AI on an approved computer, with no external connection, source access or publishing rights. If a draft fails, the analyst finishes manually. |
| Review | A ThroughLine analyst verifies every finding and recipient. The client decides what to change and reviews the outcome. |

The [founder decisions](business/decision-log.md#2026-12-20--hybrid-model) set the AI boundary and [expanded pilot measure scope](business/decision-log.md#2026-12-20--broader-property-management-and-pilot-measures). Vendor references are measure ideas only, not targets or evidence of local demand. The fictional backend and one-week maintenance example run offline. Cloud integrations, client imports and local AI are proposed. The subscriber platform is planned after the pilot.

## What to share

| Reader | Editable source | Ready to read |
|---|---|---|
| Owner or partner, one page | [Executive Summary](business/executive-summary.md) | [1-page PDF](business/ThroughLine-Executive-Summary.pdf) |
| First introduction | [ThroughLine at a glance](business/at-a-glance.md) | [1-page PDF](business/ThroughLine-At-a-Glance.pdf) |
| Interested in more detail | [Company Overview](business/product-overview.md) | [2-page PDF](business/ThroughLine-Company-Overview.pdf) |
| Decision owner | [Blind Spot Review](business/blind-spot-review.md) | [1-page PDF](business/ThroughLine-Blind-Spot-Review.pdf) |
| Consulting partner | [Consulting Firms](business/consulting-firms.md) | [1-page PDF](business/ThroughLine-Consulting-Firms.pdf) |
| Consulting partner, sample | [Kickoff page, fictional](business/kickoff-page-sample.md) | [1-page PDF](business/ThroughLine-Kickoff-Page-Sample.pdf) |
| Family Health Center of Worcester only | [Health center page](business/family-health-center-worcester.md) | [1-page PDF](business/ThroughLine-Family-Health-Center-of-Worcester.pdf) |
| Analyst | [Analyst Guide](business/analyst-guide.md) | [2-page PDF](business/ThroughLine-Analyst-Guide.pdf) |
| IT reviewer, client questions | [IT Security](business/it-security.md) | [2-page draft](business/ThroughLine-IT-Security.pdf) |
| IT and engineering readers only | [Technical Background & AI Architecture](business/technical-background.md) | [12-page PDF](business/ThroughLine-Technical-Background.pdf) |

Send one relevant item. The IT draft awaits hosting decisions. The Technical Background is for IT readers only, never a business reader.

## Run the local checks

From the folder containing this README, with the same Python as the workspace:

```sh
python3 -m unittest discover -s tests -v
python3 scripts/pilot_example.py
python3 scripts/check_docs.py
```

The [calculation tests](tests/test_backend.py) check known answers, failures and repeat runs. The [history tests](tests/test_history.py) check both file layouts, retries, cutoffs, rollback and preserved reports. The [workspace tests](tests/test_server.py) check settings, organization roles, isolation and issue reports; the [monitoring tests](tests/test_monitoring.py) check alert detection, held comparisons, the alert lifecycle, access, recovery and preserved evidence; `python3 -m throughline autotest` runs all of these plus live server checks. The separate December example checks [fictional work orders](synthetic/work-orders.csv) against [hand-calculated answers](synthetic/expected-results.md). Expect median completion times of 10 hours for rentals and 19 hours for common areas. The documentation checker checks local links and selected shared facts. None of these commands needs a model, a network connection or client records.

## Start here

1. Read the [working rules](AGENTS.md) to see how OpenCode collaborates with you.
2. Review the [business brief](business/brief.md), [pricing](business/pricing.md) and [founder decisions](business/decision-log.md).
3. Use the [research notes](business/sources.md) and the founder's own interview script, kept outside this project. Confirm the decision before selecting a measure.
4. Trace the [historical property workflow](business/mvp-skeleton.md#proposed-pilot-workflow) through the [KPI catalog](business/kpi-register.md), [15 architecture questions](architecture/00-system-overview.md) and fictional checks.
5. For every shared update, follow [verify.md](verify.md): record the founder decision first, then apply it across all project Markdown, examples, settings and PDFs in the same change.

## Updating PDFs

Edit the Markdown, then run `sh scripts/pdf.sh` on macOS. Run `sh scripts/pdf.sh --check` to verify the saved copies. The [PDF generation guide](scripts/pdf/README.md) covers all ten documents, layout checks and individual commands.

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

[opencode.jsonc](opencode.jsonc) selects the development assistant and adds the brief, pricing, [ISM verification standard](verify.md) and [platform development rule](platform-rule.md) to OpenCode's project instructions. `AGENTS.md` is discovered automatically. Under the [founder decision](business/decision-log.md#2026-12-20--hosted-coding-assistant-for-project-materials), the hosted assistant may receive project code, documentation and fictional data only. Keep client records, interviews, private reports and credentials out of the shared project and coding assistant. These settings do not run ThroughLine's proposed local AI.
