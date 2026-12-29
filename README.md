# ThroughLine | Analytics, risk governance, and advisory for small businesses

**Better decisions. Fewer blind spots.** ThroughLine builds **industry-agnostic**, verifiable analytical and risk-governance workflows for small businesses—designed as a **foundationally AI-native, lifecycle-driven system** backed by a hard-coded deterministic core that AI agents can never overturn.

Active outreach focuses on micro and small management consulting and professional services firms (including firms advising regulated sectors such as investment management). Family Health Center of Worcester is an approved single-organization exception while a reusable **Health Center Profile** is designed.

**Current priority:** [Customer validation](business/validation-plan.md). Interview firms about a recent decision or risk/governance problem before showing fictional examples. Measure delivery effort before quoting.

Start with the [Blind Spot Review consulting demo](docs/phase-4.5/demo-walkthrough.md) or open the standalone [Ask ThroughLine fictional UI prototype](docs/prototypes/ask-throughline.html). Use [policies-agent.md](agents/governance/policies-agent.md) (`TL-GOV-006`), [agent-rule.md](agent-rule.md), [business-development-rule.md](business-development-rule.md), [sales playbook](business/playbook.md), and the [private scope and measurement kit](business/engagement-kit.md). The [discussion record](business/go-to-market-discussion.md) shows how commercial choices were reached and what remains open. The property-management offer is retired; its fictional exercise remains available strictly as an offline regression fixture.

**[Architecture overview](architecture/00-system-overview.md) · [Policies & control points](agents/governance/policies-agent.md) · [All features and workflow](business/mvp-skeleton.md) · [KPI catalog](business/kpi-register.md) · [Running on different machines](docs/running-on-different-machines.md) · [ISM verification standard](verify.md)**

**Ask ThroughLine · fictional UI prototype.** Open the [offline dashboard](docs/prototypes/ask-throughline.html) or follow the [five-minute COO and CCO walkthrough](docs/prototypes/ask-throughline-guide.md). Try **Operations → Readiness & Export Checklist** and **Risk & Compliance → Export Quarterly Board Summary**. Guided answers and the printable quarter use a fixed example, independent of workspace accounts and live AI.

## How the proposed architecture and service work (Operational Stages 0–7)

ThroughLine separates **hard-coded deterministic truth** from **governed AI assistance** across an eight-stage **operational lifecycle** that puts governance and **data intake, screening, and organization first** and closes a self-learning loop ([December 28 decision](business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy)):

| Operational stage | Responsibility & self-learning role |
|---|---|
| **Stage 0. Governance, Policy & Scope** | Agree on org/engagement isolation, industry profile, decision owner, configurable statistical window settings, negotiated workflow automation boundaries, agreed comfort bands (default `Not established`), and explicit `"We will not engage in this activity"` control points ([policies-agent.md](agents/governance/policies-agent.md))—blocking credit cards, SSNs, prohibited PII, and unauthorized PHI before any data moves. |
| **Stage 1. Data Intake, Screening & Organization** *(first execution step)* | Accept approved exports or a separate read-only data API via client-specific mappings. Screen prohibited fields **first** (`TL-GOV-006`), profile and organize messy inputs, reconcile control totals, and quarantine bad deliveries whole. |
| **Stage 2. Verified Modeling & Immutable History** *(Tier 1)* | Run reviewed, hard-coded Python and SQL calculations (counts, rates, baselines, prior-window sample standard deviations `σ`, concentration shares, small-group suppression) after three disposable backtests. **No AI agent can overturn hard-coded logic.** Produces the immutable ground truth that Stage 6 grades forecasts against. |
| **Stage 3. Signal Detection, Risk Scoring & Predictive Discovery** | Run deterministic monitoring rules, `σ`/5-tier ERM risk heat-map scoring, and the fictional Tier 1 predictive blind-spot scanners ([continuous-learning-agent.md](agents/analytics/continuous-learning-agent.md), `TL-ANL-008`)—emitting early-warning signals with uncertainty bands into the always-on Calibration Ledger. |
| **Stage 4. Verification, MCP Packaging & Governed AI Synthesis** *(Tier 2, proposed; Stage A offline sandbox built)* | Replay and independently verify every finding (`Verify this finding`), package scoped read-only MCP payloads ([MCP scope requirements](agents/mcp-scope-requirements.md) and offline sandbox `CLI mcp-sandbox`), optionally pull isolated allowlisted public regulatory/macroeconomic references (`sec.gov`, `fred.stlouisfed.org`, `bls.gov`, `census.gov`, `hhs.gov`, `hrsa.gov`, carrying **zero** private client data outbound), and invoke certified runtime agents strictly over verified MCP data. |
| **Stage 5. Briefing Assembly, Human Review & Controlled Release** | A ThroughLine analyst verifies every figure, visualization, citation, and hypothesis before release—supporting one-page Blind Spot Reviews, versioned management reports, and **monthly interim → quarterly board risk-progress reporting** with immutable versions, versioned corrections, and same-day disclosure tracking. Manual fallback always works without AI. |
| **Stage 6. Decisions, Outcomes & Continuous Learning** | Record client decisions (`TL-CON-003`), measure actual later outcomes (`TL-CON-004`), track delivery economics (`TL-CON-005`), and run the **always-on Calibration Ledger** (`TL-ANL-008`, fictional Tier 1 prototype operational via `CLI learn`) constantly comparing prior forecasts/early warnings against newly verified Stage 2 records—proposing backtested rule/model upgrades (per client, human-approved) and data-free Methodology Template improvements (`TL-CON-007`) back into Stages 0–3. |
| **Stage 7. Platform Ops, Release & Closeout** *(cross-cutting)* | Run `autotest`, enforce pre-release checks (`release`), verified backups/recovery, local keep-alive, closeout archive handover (`CP-RET-001`), verified deletion, and immediate access revocation. |

The [founder decisions](business/decision-log.md#2026-12-20--hybrid-model) set the hybrid AI boundary, [AI-native governance foundation](business/decision-log.md#2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance), [Operational Stage 0–7 lifecycle](business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), and [sensitivity-tiered AI routing, Continuous Learning prototype, and Sandbox MCP Adapter](business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter) (high-sensitivity data on local AI only; standard-sensitivity small-business data optionally on opt-in single-tenant zero-training enterprise cloud AI with written consent; zero shared-weight model training on client data under `CP-AI-002`). Vendor references are measure ideas only, not targets or evidence of local demand. Discovery interviews (such as with a consulting firm COO and Chief Compliance Officer) guide design hypotheses, not claims of measured outcomes. Today's prototype runs **offline on fictional data only** with **zero live AI agents and no network MCP server**.

## Start with the consulting engagement workspace (Phase 4.5)

Run the fictional consulting firm exercise first (two services clients, differing spreadsheets, engagement isolation, one-page decision briefing, recommendation records, corrections, disclosure-incident tracking, outcome check, side-by-side packages, signed kickoff page, scope tracker, and goal view):

```sh
python3 -m throughline engagements demo
```

Then follow the [5-minute demo walkthrough](docs/phase-4.5/demo-walkthrough.md), or open [docs/prototypes/ask-throughline.html](docs/prototypes/ask-throughline.html) (with the [COO and CCO walkthrough](docs/prototypes/ask-throughline-guide.md)) in any browser to explore the standalone fictional Ask ThroughLine UI prototype.

## Explore the interactive workspace (in Operational Stage 0–7 order)

The prototype's historical build phases (`Phase 0`–`4.5`) are linked below in **logical operational execution order** (see [agent-lifecycle.md](agents/agent-lifecycle.md) for the complete Stage 0–7 mapping):

- **Stage 0 — Governance, Policy & Scope (`TL-GOV-006`, Build Phase 5 Tier 1):** [TL-GOV-006](throughline/policies.py) screens CSV and workbook intake before staging, enforces sensitivity-tiered AI routing, and its read-only risk scorer computes prior-window `σ` and ERM scores. Run `python3 -m unittest tests.test_policies -v` or try the [worked example](docs/running-on-different-machines.md#tier-1-screening-and-risk-scoring).
- **Stage 1 — Data Intake, Screening & Organization ([Build Phase 3](docs/phase-3/README.md)):** The true front door of the pipeline. Process messy CSV and XLSX exports through one pipeline (`python3 -m throughline intake prepare` and `python3 -m throughline run`), watch invalid or policy-refused deliveries quarantine whole in the **Runs** tab, and release code only after `python3 -m throughline release` passes.
- **Stage 2 — Verified Modeling & Immutable History ([Build Phase 1](docs/phase-1/README.md)):** Run the deterministic reporting workflow (`python3 -m throughline automate --status`), check fictional figures and permissions, and reproduce a failure and safe retry.
- **Stage 3 — Signal Detection, Risk Scoring & Predictive Discovery ([Build Phase 2](docs/phase-2/README.md)):** Run `python3 -m throughline monitor` to check rules-based monitoring, worked alerts, held comparisons, append-only audit trail, access limits, failed backtest, and recovery, or run `python3 -m throughline learn demo` to exercise the fictional Tier 1 Continuous Learning Engine (`TL-ANL-008`).
- **Stage 4 — Verification, Integrity & MCP Readiness ([Build Phase 2.5](docs/phase-2.5/README.md) & [Build Phase 3.5](docs/phase-3.5/README.md)):** Independently verify any finding with **Verify this finding**, check independent answers (`python3 -m throughline.validation`), run recovery (`python3 -m throughline.recovery`), check every registered capability (`python3 -m throughline capabilities check`) under [agent-rule.md](agent-rule.md) and [`agents/`](agents/README.md), and run the offline fictional Sandbox MCP Adapter (`python3 -m throughline mcp-sandbox`, governed by [mcp-scope-requirements.md](agents/mcp-scope-requirements.md); zero network sockets exposed).
- **Stage 5 — Briefing Assembly, Management Reporting & Analyst Review ([Build Phase 4](docs/phase-4/README.md) & [Build Phase 4.5](docs/phase-4.5/README.md)):** Build versioned management reports after three backtests where analysts review and approve and approved versions never change, plus isolated consulting engagements, reusable data-free methodology templates, one-page briefings, signed kickoff pages, and scope/goal tracking.
- **Stage 6 — Decisions, Outcomes & Continuous Learning (`TL-ANL-008`, `TL-CON-003`–`005`, `TL-CON-007`, `TL-GOV-007` operational on fictional local data; Intelligence Scorecard KPIs & live Tier 2 AI proposed):** Run `python3 -m throughline learn demo` and `python3 -m throughline learn status` or open the **Learning Center** tab in the local workspace to inspect decision implementation tracking (`TL-CON-003`), persisted outcome evaluations (`TL-CON-004`, including `REC-0001`), delivery economics (`TL-CON-005`), structured 7-field user feedback, 10-class analytical self-evaluation, recurring investigations, the 9-state governed methodology improvement workflow, searchable Institutional Memory (`TL-CON-007`), and the Proposed/Inactive 14-KPI Intelligence Scorecard catalog ([Continuous Learning Engine](agents/analytics/continuous-learning-agent.md), [Internal Learning Review Center](agents/governance/learning-review-center-agent.md)). Live AI inference, live MCP servers, active Scorecard KPI thresholds, and client data remain unactivated.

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
