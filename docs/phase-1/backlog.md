# ThroughLine | Phase 1 engineering lifecycle and backlog (Operational Stage 2)

**Version:** 1.1 · **Revision date:** December 28, 2026 · **Status:** Permanent engineering backlog, fictional prototype · **Authority:** [Phase 3.5 decision](../../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture), [Operational Stage 0-7 decision](../../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), and [agent rule](../../agent-rule.md)

Build Phase 1 delivered fictional reporting automation on December 20, 2026. In the [Operational Stage 0–7 Lifecycle](../../agents/agent-lifecycle.md), it serves **Stage 2 — Verified Modeling & Immutable History** (running *after* Stage 1 Data Intake, Screening & Organization). Its permanent responsibility is **reporting accuracy, deterministic automation reliability, and historical continuity**, supplying the immutable ground truth that Stage 3 monitoring and Stage 6 continuous learning (`TL-ANL-008`, fictional Tier 1 prototype operational) measure actuals against. Capabilities: [delivery loading](../../agents/data/ingestion-agent.md) (TL-DATA-004, legacy pinned loader queued for unification with Stage 1 intake), [reporting history](../../agents/data/history-agent.md) (TL-DATA-005), [reporting](../../agents/analytics/reporting-agent.md) (TL-ANL-001), [property dashboard](../../agents/analytics/dashboard-agent.md) (TL-ANL-006), and [reporting automation](../../agents/orchestration/reporting-automation-agent.md) (TL-ORC-002).

## Lifecycle assessment (December 21, 2026)

| Responsibility | Evidence today | Status |
|---|---|---|
| Reporting accuracy | 40 independent calculations match (`python3 -m throughline.validation`); December hand example | Holds |
| Calculation consistency | One reporting boundary (`results.py`); review rows equal reviewed SQL for every cutoff | Holds |
| Historical continuity | Earlier reports survive later loads ([history tests](../../tests/test_history.py)); cross-phase repeat run | Holds |
| Source reconciliation | Control totals in `synthetic/history-controls.json`; `check` | Holds |
| Cutoff integrity | Out-of-order deliveries refused; intake date-order limit | Holds |
| Historical version compatibility | Engine and rules versions on evidence; release backtest 2 | Holds |
| Independent verification | **Verify this finding** replays all 108 checks | Holds |
| Performance | Reporting about 1.6 s; backtests about 4.5 s | Measured, fictional scale only |
| Automation reliability | Three backtests; live run must match | Holds |
| Duplicate prevention | Repeat run adds nothing (orchestrator and cross-phase tests) | Holds |
| Failure recovery and reprocessing | Failed reporting keeps the last verified results; next run finishes | Holds |
| Downstream dependencies | Used by monitoring, verification, dashboard, orchestration and proposed Phases 4 and 5 ([registry](../../agents/agent-registry.md#used-by)) | Registered |

**Acceptance gate.** Reporting still runs on its own (`python3 -m throughline automate`, the Automation Center) and gives verified results to downstream capabilities without duplicating calculations: [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py) (Phase 3 → 1, Phase 1 → 2, Phase 1 → 2.5).

## Rules for anything that consumes Phase 1 results

Reference the verified dated report; keep its cutoff, calculation and source versions; respect organization and property permissions; say what is missing or unreliable; never rewrite earlier results; pass the cross-phase and regression tests.

## Backlog

| # | Item | Type | Next step |
|---:|---|---|---|
| 1 | History is append-oriented but not a tamper-proof archive | Known limitation | Founder decision on archive integrity before real data |
| 2 | Delivery loading accepts only the pinned fictional exports | Known limitation | Replaced for clients by Phase 3 intake and a client mapping |
| 3 | Reporting performance is measured only at fictional scale | Measurement | Measure with the first client's volume |
| 4 | Two loading paths (pinned inbox and Phase 3 intake) | Technical debt | Retire the pinned path once intake covers every exercise, through the retirement checklist |
| 5 | Phase 4 management reports will need a stable report contract | Future dependency | Define it in the TL-CON-001 specification before building |
| 6 | Phase 5 outcomes need the original baseline preserved | Future dependency | Baseline already kept by cutoff; add a test when TL-CON-003 is built |
