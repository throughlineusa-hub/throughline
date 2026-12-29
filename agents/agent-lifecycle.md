# ThroughLine | Operational Stage 0–7 lifecycle, capability engineering, and cross-phase testing

**Version:** 2.1 · **Revision date:** December 28, 2026 · **Status:** Fictional prototype & operational lifecycle blueprint · **Authority:** [Phase 3.5 decision](../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture), [December 26 AI-native foundation](../business/decision-log.md#2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance), [December 28 operational lifecycle & continuous learning decision](../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), [December 28 sensitivity-tier, Continuous Learning prototype & Sandbox MCP decision](../business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter), and [agent rule](../agent-rule.md)

## Operational lifecycle (Stages 0–7: how ThroughLine runs and learns from itself)

ThroughLine's **operational order** is distinct from the chronological order in which prototype features were built. Every client engagement starts with governance and **data intake, screening, and organization first**, then closes a continuous learning loop so ThroughLine improves systematically from its own verified track record without silent drift:

| Stage | Operational stage | Why this stage sits here | Capabilities mapped here |
|---|---|---|---|
| **Stage 0** | **Governance, Policy & Scope** *(entry gate)* | Establishes who may see what, what data is forbidden (`CP-PRIV-*`), sensitivity-tiered AI routing (`CP-AI-001`), agreed comfort bands, configurable statistical guardrails, negotiated workflow automation rules, and signed scope **before** any file touches disk. | `TL-GOV-001`, `TL-GOV-004`, `TL-GOV-006`, `TL-CON-007`, `TL-CON-013` |
| **Stage 1** | **Data Intake, Screening & Organization** *(first execution step)* | Raw client files must be screened for prohibited fields, profiled, mapped into shared definitions, reconciled against control totals, and quarantined whole if broken **before** any calculation, alert, or learning happens. | `TL-DATA-001`, `TL-DATA-002`, `TL-DATA-003`, `TL-ORC-001` *(entry stages)* |
| **Stage 2** | **Verified Modeling & Immutable History** *(Tier 1)* | Converts accepted, organized records into reproducible metrics, baselines, prior-window `σ`, suppression, and immutable dated cutoffs—guarded by three disposable backtests so earlier truth never shifts. | `TL-DATA-004` *(legacy regression fixture)*, `TL-DATA-005`, `TL-DATA-006`, `TL-ANL-001`, `TL-ANL-006`, `TL-ORC-002` |
| **Stage 3** | **Signal Detection, Risk Scoring & Predictive Discovery** | Runs rules-based monitoring, `σ`/ERM risk scoring, direction/target assessment, and deterministic predictive blind-spot scanners (lead-lag divergence, walk-forward-backtested trajectory forecasts, structural anomaly scans) strictly on verified Stage 2 history. | `TL-ANL-002`, `TL-ANL-003`, `TL-ANL-005`, `TL-CON-009`, `TL-GOV-006` *(risk scorer)*, `TL-ANL-008` *(fictional Tier 1 operational)* |
| **Stage 4** | **Verification, MCP Packaging & Governed AI Synthesis** *(Stage A offline sandbox built; Tier 2 live AI proposed)* | Independently replays and verifies findings (`Verify this finding`), packages scoped read-only MCP payloads ([MCP scope requirements](mcp-scope-requirements.md)), optionally fetches isolated public regulatory/macro context, and drafts plain-English explanations and risk heat maps via certified runtime agents. | `TL-ANL-004`, `TL-GOV-002` *(gateway & Stage A offline sandbox)*, `TL-CON-014` *(proposed)* |
| **Stage 5** | **Briefing Assembly, Human Review & Controlled Release** | Assembles 1-page decision briefings, management reports, quarterly board views, and recommendation records; enforces two-person analyst approval; keeps approved versions immutable with versioned corrections and same-day disclosure tracking. | `TL-CON-001`, `TL-CON-002`, `TL-CON-006`, `TL-CON-008`, `TL-CON-010`, `TL-CON-011`, `TL-GOV-005`, `TL-ANL-007` |
| **Stage 6** | **Decisions, Outcomes & Continuous Learning** | Closes the loop: records implementation status (`TL-CON-003`), measures and persists actual later outcomes (`TL-CON-004`), compares setup/recurring economics (`TL-CON-005`), runs the **ThroughLine Continuous Learning Engine** (`TL-ANL-008`: always-on Calibration Ledger, structured feedback, self-evaluation, 9-state governed improvements), manages searchable Institutional Memory (`TL-CON-007`), and surfaces client-data-free vs. engagement-scoped review in the **Internal Learning Review Center** (`TL-GOV-007`). | `TL-CON-012`, `TL-CON-003`–`005`, `TL-CON-007`, `TL-ANL-008`, `TL-GOV-007` *(all fictional local operational; 14 Scorecard KPIs proposed/inactive)* |
| **Stage 7** | **Platform Ops, Release & Closeout** *(cross-cutting)* | Keeps the platform verified, backed up, recoverable, and releasable (`autotest`, `release`, `backup`, `keepalive`), enforces documentation consistency, and executes closeout archive handover (`CP-RET-001`) and revocation. | `TL-OPS-001`–`005`, `TL-GOV-003` |

### How the self-learning feedback loop works

- **Forward flow (Stages 0 → 5):** Policy & Scope → Intake, Screening & Organization → Verified Tier 1 History → Signal Detection & Predictive Discovery → Verification & Governed Synthesis → Analyst-Approved Briefing.
- **Continuous feedback loop (Stage 6 → Stages 0, 1, 2, 3):** Whenever newly verified records land in Stage 2 (not only at monthly cutoffs), the **always-on Calibration Ledger** (`TL-ANL-008`, operational today as an offline fictional Tier 1 prototype in `throughline/learning_engine.py`) grades prior forecasts and early-warning signals against reality, pairs those scores with analyst signal triage (useful vs. false alarm) and recorded decision outcomes (`TL-CON-003`/`004`), and proposes backtested updates—upgrading client rule/window versions (Stage 0/3) and data-free Methodology Templates (`TL-CON-007`) only after human approval.

## Capability engineering lifecycle

Every capability moves through this permanent engineering lifecycle:

Business requirement → customer discovery or engineering evidence → specification → architecture assessment → dependency assessment → implementation → independent verification → integration testing → controlled release → operational monitoring → feedback and measurement → continuous improvement → versioning or controlled retirement.

| Engineering stage | Where it happens in ThroughLine |
|---|---|
| Requirement and evidence | [Decision log](../business/decision-log.md), [brief](../business/brief.md), discovery notes |
| Specification | A file in this folder, registered in [registry.json](registry.json) |
| Architecture and dependencies | `depends_on` in the registry; cycle and status checks |
| Implementation | `throughline/`, reviewed SQL in `throughline/sql/` |
| Independent verification | `python3 -m throughline.validation`, Verify this finding |
| Integration testing | [`tests/test_cross_phase.py`](../tests/test_cross_phase.py) |
| Controlled release | `python3 -m throughline release` |
| Operational monitoring | Auto-test issue reports, keep-alive uptime, run records |
| Feedback and improvement | Always-on Calibration Ledger (`TL-ANL-008`, fictional Tier 1 operational), phase backlogs, limitations to the founder |
| Versioning and retirement | Engine, policy, and rules versions; retirement checklist below |

## Historical build phases mapped to operational stages (permanent maintenance backlogs)

Prototype features were originally built in numbered sprints (`Phase 0` through `Phase 4.5`) before the operational stage order was unified. Those historical build labels stay solely as build history and permanent maintenance backlogs:

| Build phase | Operational Stage(s) | Permanent engineering responsibility | Backlog |
|---|---|---|---|
| **0 (Foundation)** | **Stages 0 & 7** | Accounts, access control, local hosting, keep-alive, auto-tests, docs check | [Phase 3.5 README](../docs/phase-3.5/README.md#permanent-backlogs) |
| **3 (Intake & Orchestration)** | **Stage 1** *(front door)* + **Stage 7** | Messy data intake, client mappings, validation/quarantine, run orchestration, pre-release gate | [Phase 3.5 README](../docs/phase-3.5/README.md#permanent-backlogs) |
| **1 (Reporting Automation)** | **Stage 2** | Reporting accuracy, deterministic automation reliability, historical continuity (legacy pinned loader pending unification with Stage 1) | [Phase 1](../docs/phase-1/backlog.md) |
| **2 (KPI Monitoring)** | **Stage 3** | Monitoring accuracy, alert quality, detection effectiveness | [Phase 2](../docs/phase-2/backlog.md) |
| **2.5 (Buyer Trust & Integrity)** | **Stages 4 & 7** | Finding verification (`Verify this finding`), independent validation, security, backup & recovery | [Phase 3.5 README](../docs/phase-3.5/README.md#permanent-backlogs) |
| **3.5 (Registry & MCP Readiness)** | **Cross-cutting (Stages 0–7)** | Capability registry, lifecycle governance, cross-phase contracts, read-only MCP gateway & Stage A offline sandbox (`throughline/mcp_sandbox.py`) | [Phase 3.5 README](../docs/phase-3.5/README.md#permanent-backlogs) |
| **4 (Management Reporting)** | **Stage 5** | Versioned management reports, investigation guidance, independent analyst review & approval | [Phase 4](../docs/phase-4/README.md#permanent-backlog) |
| **4.5 (Consulting Engagements)** | **Stages 0, 2, 5 & 6** | Multi-client engagement isolation, reusable data-free methods, 1-page briefings, scope/packages, corrections/incidents, outcome check demo | [Phase 4.5](../docs/phase-4.5/README.md#permanent-backlog) |
| **5+ (Governance, Advisory & Learning)** | **Stages 0, 3, 4, 5 & 6** | `TL-GOV-006` policy control points, sensitivity routing & `σ`/ERM scoring (operational Tier 1 subset); `TL-ANL-007` board view; `TL-ANL-008` Continuous Learning Engine & Calibration Ledger (operational fictional Tier 1 prototype); proposed decisions/outcomes/ROI (`TL-CON-003`–`005`) and `TL-CON-014` Ask ThroughLine | [Phase 3.5 README](../docs/phase-3.5/README.md#permanent-backlogs) & [Phase 4 README](../docs/phase-4/README.md#phase-5-plan-not-started) |

Every change checks its impact across operational stages: Stage 0 keeps policy and scope intact; Stage 1 screens and organizes inputs; Stage 2 preserves immutable baselines; Stage 3 detects shifts and early warnings; Stage 4 verifies evidence; Stage 5 preserves approved briefings; Stage 6 compares actual outcomes and calibrates future proposals without altering history.

## Cross-phase tests

| Integration (Operational Stages) | Shown by (`tests/test_cross_phase.py`) |
|---|---|
| Stage 1 → Stage 2 (Build Phase 3 → 1) | Accepted intake deliveries produce reports equal to the reviewed SQL |
| Stage 2 → Stage 3 (Build Phase 1 → 2) | Monitoring reads exactly the verified cutoffs and finds the six worked answers |
| Stage 3 → Stage 4 (Build Phase 2 → 2.5) | Every recorded alert check replays through Verify this finding |
| Stage 1 → Stage 7 (Build Phase 3 → 2.5) | Every accepted delivery is traceable by fingerprint; a backup restores it |
| Stage 2 → Stage 4 (Build Phase 1 → 2.5) | Rebuilding a cutoff after later loads gives the same report |
| Cross-cutting Gateway → Stages 1–5 (Build Phase 3.5 → earlier) | The gateway reads only through existing routes, and a repeat changes nothing |
| Stages 1–5 → Stage 6 (Build Phases 1–4 → 5) | Proposed consulting and continuous-learning capabilities depend only on registered, verified sources; reading through the gateway leaves reports and evidence unchanged |
| Broken dependencies | A held or policy-refused delivery stops downstream loading; a broken report stops monitoring with history untouched; an unavailable workspace gives a controlled failure; another organization is refused |

## Retirement checklist

1. List dependents from the registry's "Used by" section.
2. Keep the historical evidence and the version that produced it readable.
3. Provide a replacement or a manual fallback.
4. Mark the capability `retired` in the registry; never reuse its identifier.
5. Pass the release check.
