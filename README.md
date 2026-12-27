# ThroughLine | Analytics, risk governance, and advisory for small businesses

**Better decisions. Fewer blind spots.** ThroughLine builds **industry-agnostic**, verifiable analytical and risk-governance workflows for small businesses—designed as a **foundationally AI-native, lifecycle-driven system** backed by a hard-coded deterministic core that AI agents can never overturn.

Active outreach focuses on micro and small management consulting and professional services firms (including firms advising regulated sectors such as investment management). Family Health Center of Worcester is an approved single-organization exception while a reusable **Health Center Profile** is designed.

**Current priority:** [Customer validation](business/validation-plan.md). Interview firms about a recent decision or risk/governance problem before showing fictional examples. Measure delivery effort before quoting.

Start with the [Blind Spot Review consulting demo](docs/phase-4.5/demo-walkthrough.md) or open the standalone [interactive fictional Risk & Consulting UI prototype](docs/prototypes/risk-governance-demo.html). Use [policies-agent.md](agents/governance/policies-agent.md) (`TL-GOV-006`), [agent-rule.md](agent-rule.md), [business-development-rule.md](business-development-rule.md), [sales playbook](business/playbook.md), and the [private scope and measurement kit](business/engagement-kit.md). The [discussion record](business/go-to-market-discussion.md) shows how commercial choices were reached and what remains open. The property-management offer is retired; its fictional exercise remains available strictly as an offline regression fixture.

**[Architecture overview](architecture/00-system-overview.md) · [Policies & control points](agents/governance/policies-agent.md) · [All features and workflow](business/mvp-skeleton.md) · [KPI catalog](business/kpi-register.md) · [Running on different machines](docs/running-on-different-machines.md) · [ISM verification standard](verify.md)**

**Ask ThroughLine · fictional UI prototype.** Open the [offline dashboard](docs/prototypes/ask-throughline.html) in a browser or follow the [five-minute COO and CCO walkthrough](docs/prototypes/ask-throughline-guide.md). The chat uses guided answers and a fixed example, independent of workspace accounts and live AI.

## How the proposed architecture and service work

ThroughLine separates **hard-coded deterministic truth** from **governed AI assistance** across explicit system **lifecycles**:

| Lifecycle stage | Responsibility |
|---|---|
| 1. Policy & Scope | Agree on industry profile, decision owner, cadence, and explicit `"We will not engage in this activity"` control points ([policies-agent.md](agents/governance/policies-agent.md))—blocking credit cards, SSNs, prohibited PII, and unauthorized PHI before any data moves. |
| 2. Source & Validate | Accept approved exports or a separate read-only data API via client-specific mappings. Enforce prohibited-field checks, reconcile control totals, and quarantine bad deliveries whole. |
| 3. Model & Package (Tier 1) | Run reviewed, hard-coded Python and SQL calculations (counts, rates, baselines, sample standard deviations, concentration shares, small-group suppression). **No AI agent can overturn hard-coded logic.** Package verified, scoped summaries for the Model Context Protocol (MCP) gateway. |
| 4. Assist & Visualize (Tier 2, proposed) | Bounded local runtime agents—operating **strictly on verified MCP data** with per-agent IDs and certification tests—help clients organize data, surface blind-spot observations, and draft visualizations including **industry-agnostic risk heat maps and 5-tier ERM scorecards**. |
| 5. Regulatory Reference (External, proposed) | A separate outbound public-only adapter may retrieve allowlisted public regulatory and macroeconomic documents (for example, from `https://www.sec.gov/`, `https://fred.stlouisfed.org/`, `https://www.bls.gov/`, `https://www.census.gov/`, `https://www.hhs.gov/`, `https://www.hrsa.gov/`) with **zero** private client data sent outbound, labeled strictly as public reference only, never legal advice. |
| 6. Review & Govern | A ThroughLine analyst verifies every figure, visualization, citation, and hypothesis before release—supporting one-time Blind Spot Reviews as well as **monthly interim risk reporting** rolling into **quarterly board risk-progress reporting**. Manual fallback always works without AI. |

The [founder decisions](business/decision-log.md#2026-12-20--hybrid-model) set the hybrid AI boundary and [AI-native governance foundation](business/decision-log.md#2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance). Vendor references are measure ideas only, not targets or evidence of local demand. Discovery interviews (such as with a consulting firm COO and Chief Compliance Officer) guide design hypotheses, not claims of measured outcomes. Today's prototype runs **offline on fictional data only** with **zero live AI agents and no active MCP server**.

## Start with the consulting engagement workspace (Phase 4.5)

Run the fictional consulting firm exercise first (two services clients, differing spreadsheets, engagement isolation, one-page decision briefing, recommendation records, corrections, disclosure-incident tracking, outcome check, side-by-side packages, signed kickoff page, scope tracker, and goal view):

```sh
python3 -m throughline engagements demo
```

Then follow the [5-minute demo walkthrough](docs/phase-4.5/demo-walkthrough.md), or open [docs/prototypes/risk-governance-demo.html](docs/prototypes/risk-governance-demo.html) (plus the separate Compliance/Foundation view at [docs/prototypes/privacy-and-policies.html](docs/prototypes/privacy-and-policies.html)) in any browser to explore the standalone fictional Risk Scorecard, Standard Deviation (`σ`), CIS Risk-Reduction ROI, and Control-Points UI prototype.

## Explore the interactive workspace (all phases in order)

- **[Phase 1 — Reporting automation](docs/phase-1/README.md):** Run the deterministic workflow, check fictional figures and permissions, and reproduce a failure and safe retry.
- **[Phase 2 — KPI monitoring and Alert Center](docs/phase-2/README.md):** Run `python3 -m throughline monitor` to check rules-based monitoring, worked alerts, held comparisons, append-only audit trail, access limits, failed backtest, and recovery.
- **[Phase 2.5 — Buyer trust, traceability, and recovery](docs/phase-2.5/README.md):** Verify any finding with **Verify this finding**, check independent answers (`python3 -m throughline.validation`), run recovery (`python3 -m throughline.recovery`), and review the release procedure.
- **[Phase 3 — Messy intake, validation, and run orchestration](docs/phase-3/README.md):** Process messy CSV and XLSX exports through one pipeline (`python3 -m throughline intake prepare` and `python3 -m throughline run`), watch invalid deliveries quarantine whole in the **Runs** tab, and release code only after `python3 -m throughline release` passes.
- **[Phase 3.5 — Continuous lifecycle engineering and capability registry](docs/phase-3.5/README.md):** Every built capability has a specification in [`agents/`](agents/README.md) under [agent-rule.md](agent-rule.md), a permanent registry ID, and cross-phase tests (`python3 -m throughline capabilities check`). A read-only gateway prepares for future MCP integration; nothing is exposed yet.
- **[Phase 4 — Management reporting and analyst review](docs/phase-4/README.md):** Build versioned management reports from verified results after three backtests. Analysts review and approve; approved versions never change.
- **[Phase 4.5 — Reusable consulting engagement analysis](docs/phase-4.5/README.md):** Isolated consulting engagements, methodology templates free of client data, one-page briefings, signed kickoff pages, and scope/goal tracking.
- **Phase 5, Tier 1 (fictional only):** [TL-GOV-006](throughline/policies.py) screens CSV and workbook intake before staging. Its read-only risk scorer excludes the latest period from the baseline. Run `python3 -m unittest tests.test_policies -v` or try the [worked example](docs/running-on-different-machines.md#tier-1-screening-and-risk-scoring).
- **Proposed:** Wider lifecycle controls, Health Center Profile (zero-PHI Path A), risk heat maps, monthly/quarterly board reporting, isolated public regulatory reference and Tier 2 MCP-bounded runtime agents.

After generating the local fictional data, start the local workspace server (requires a [Python build with `hashlib.scrypt`](docs/running-on-different-machines.md#choose-the-task)). Use a second Terminal window for automated checks:

```sh
python3 -m throughline serve
python3 -m throughline autotest
```

Open `http://127.0.0.1:8765` and sign in with a fictional practice account from `build/throughline/practice-logins.md` (stored on this computer only; each user sets a new password on first sign-in and can enable two-step codes). Each role sees only what the server allows, and each organization reads only its own database file:

- **`org1.admin` → [Automation Center](docs/local-workspace.md#automation-center), [Alert Center](docs/local-workspace.md#alert-center), [Runs](docs/local-workspace.md#runs-intake-validation-and-the-whole-pipeline):** Run deterministic workflows, inspect held deliveries, and manage alerts (employees see assigned scopes only).
- **Keep it running:** `python3 -m throughline keepalive install` (macOS) restarts the local server after a crash; `keepalive status` reports uptime locally.
- **`operator` → Issues:** Inspect software checks and system health without access to client rows (`build/throughline/issues/latest.md` stays local).

## Retired fictional property regression fixture

The property-management offer is retired; these offline commands remain as deterministic calculation, multi-scope isolation, and history-preservation regression tests (Python 3.9+ with SQLite 3.28+):

```sh
python3 -m throughline demo
python3 -m throughline check
python3 -m throughline review R01
python3 -m throughline prepare
python3 -m throughline automate
python3 -m throughline automate --status
python3 -m throughline review R01 --as-of 2026-09-28
```

See the [backend walkthrough](docs/property-backend.md) for the expected hand-checked values (1,143 fictional requests over 26 weeks; 30 property-month summaries; R01 final routine week: 11 closed, 6 open, 1 canceled, median **37.93 hours** among 11 known waits).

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

Send one relevant item at a time. The IT draft awaits hosting decisions. The Technical Background is for IT readers only, never a business reader.

## Run the local checks

From the repository root:

```sh
python3 -m unittest discover -s tests -v
python3 -m throughline capabilities check
python3 scripts/pilot_example.py
python3 scripts/check_docs.py
```

None of these commands needs an AI model, a network connection, or real client records.

## Start here

1. Read [AGENTS.md](AGENTS.md) to see ThroughLine's working rules and how coding assistants collaborate with you.
2. Read [policies-agent.md](agents/governance/policies-agent.md) (`TL-GOV-006`) and [agent-rule.md](agent-rule.md) to understand control points, explicit refusals, and the two-tier lifecycle architecture.
3. Review the [business brief](business/brief.md), [pricing](business/pricing.md), and [founder decisions](business/decision-log.md).
4. Review the [system architecture overview](architecture/00-system-overview.md) and [feature guide](business/mvp-skeleton.md).
5. For every shared update, follow [verify.md](verify.md): record the founder decision first, then apply it across all project Markdown, examples, settings, and PDFs in the same change.

## Updating PDFs

Edit the Markdown first, then run `sh scripts/pdf.sh` on macOS and verify with `sh scripts/pdf.sh --check`. See the [PDF generation guide](scripts/pdf/README.md).

## How to read Markdown files

Markdown (`.md`) is plain text with lightweight formatting marks (`#` headings, `-` bullets, `**bold**`, `[links](path)`). Look up terms in the [glossary](learning/glossary.md) or practical examples in the [learning log](learning/learning-log.md).

## Working across machines and with coding assistants

Richard and Lloyd both develop software and consult. Use the [machine guide](docs/running-on-different-machines.md#working-together-on-two-macs) to share the same version through an authorized private GitHub repository or archive, and compare fictional checks on both machines.

Project instruction files (`AGENTS.md`, `verify.md`, `agents/governance/policies-agent.md`, `agent-rule.md`, `business/brief.md`, `business/pricing.md`, and any coding-assistant configuration such as [`opencode.jsonc`](opencode.jsonc)) govern development assistance. Under the [founder decision](business/decision-log.md#2026-12-20--hosted-coding-assistant-for-project-materials), hosted coding assistants may receive project code, documentation, and fictional data only. Keep client records, raw interviews, private reports, and credentials out of the shared project and coding-assistant prompts. Development assistants are completely separate from ThroughLine's proposed local client-analysis agents.
