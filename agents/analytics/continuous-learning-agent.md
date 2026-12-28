# Continuous Learning Engine and Always-On Calibration Ledger (Proposed)

**Version:** 1.0.0 · **Revision date:** December 28, 2026 · **Status:** Proposed (specification only; nothing is built or exposed) · **Authority:** [Operational Stage 0-7 lifecycle and Continuous Learning Engine decision](../../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), [agent rule](../../agent-rule.md), and [policies agent](../governance/policies-agent.md) (`TL-GOV-006`)

## Identity

- Agent ID: TL-ANL-008
- Capability ID: TL-ANL-008
- Version: 1.0.0 · interface 1
- Operational stage: Stage 3 (Predictive Discovery) & Stage 6 (Always-On Calibration Ledger & Continuous Learning)
- Originating build phase: 5 (Continuous Learning & Governance Foundation)
- Responsible role: To be assigned when approved (ThroughLine Analytics & Governance Lead)
- Status: Proposed (specification only; nothing is built or exposed)
- Implementation reference: None (proposed)
- Last verified: 2026-12-28 (specification review only)
- Business authority: [2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy](../../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), [2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance](../../business/decision-log.md#2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). It is not an active runtime AI agent and grants no permission.

## Mission

Routine monitoring only flags problems after a threshold has already broken, and static rules do not learn from experience. The Continuous Learning Engine would run two governed loops so ThroughLine continuously surfaces predictive blind spots clients were not yet asking about **and** systematically learns from its own verified track record without silent drift or cross-client data leakage.

## Responsibilities

- **Loop A — Per-client predictive & blind-spot discovery (Stage 3, strictly inside one client's boundary):**
  - Run transparent, reproducible Tier 1 statistical scanners over verified Stage 2 history: cross-metric divergence and lead-lag indicators, short-horizon trajectory projections with uncertainty bands, and structural/mix-shift/variance-widening scans across authorized business dimensions (never individual staff).
  - Adapt statistical guardrails and minimum-period windows via **configurable, fast-to-update versioned client settings** so businesses with shorter or uneven histories are supported cleanly while short-window projections remain transparently labeled provisional.
  - Support each client's specific metric priorities—covering both known pain points (including negotiated workflow automations) and emerging blind spots (such as compliance bounded-color risk heat-map trajectories).
- **Loop B — Always-on Calibration Ledger & governed improvement proposals (Stage 6):**
  - Maintain a permanent, append-only **Calibration Ledger** that constantly compares prior forecasts, trajectory warnings, and monitoring signals against newly verified Tier 1 records as soon as new verified data arrives (not restricted only to fixed monthly periods).
  - Track walk-forward historical accuracy, error rates, directional hit rates, false-alarm rates, and analyst signal-triage feedback (actionable vs. already known vs. noise, recorded by rule/signal type and never by person).
  - Pair calibration scores with recorded client decisions (`TL-CON-003`) and actual outcomes (`TL-CON-004`) to generate **backtested upgrade proposals**:
    1. Per-client rule, window, or detector upgrades (promoted to a new version only after explicit human approval, preserving prior versions unchanged).
    2. De-identified structural lessons for shared, data-free **Methodology Templates (`TL-CON-007`)** reviewed by the founder and tested for zero client data.
- **Tiered workflow autonomy:** Allow negotiated, low-risk workflow tasks agreed in writing with a client to run automatically under deterministic guardrails and append-only audit logs, while keeping **all bottom-line decisions, rule/model promotions, and external client releases strictly human-approved**.

## Out-of-Scope Responsibilities

- Overturning, editing, or bypassing Tier 1 deterministic calculations, access controls, or `TL-GOV-006` policy gates (`CP-CODE-001`).
- Silently modifying client thresholds, model parameters, or earlier approved reports without explicit human approval and versioning.
- Training or fine-tuning shared AI model weights on client data (`CP-AI-002`).
- Ranking individual employees, clinicians, or portfolio managers; issuing legal, clinical, or investment advice (`CP-DEC-001`).
- Publishing forecasts, alerts, or recommendations directly to clients without analyst verification (`CP-PUB-001`).

## Activation Conditions

Not active. Requires a founder authorization decision specifying the implementation scope, passing walk-forward and three-backtest safety checks, certification tests on fictional data (including quiet, noisy, and short-history cases), and (for any Tier 2 narrative integration) completion of both ThroughLine and client MCP readiness prerequisites ([MCP readiness](../mcp-readiness.md)).

## Inputs

- Verified Stage 2 immutable history and cutoffs (`TL-DATA-005`, `TL-DATA-006`, `TL-ANL-001`)—never unverified or quarantined intake files.
- Stage 3 monitoring alerts and risk scores (`TL-ANL-002`, `TL-ANL-003`, `TL-GOV-006`).
- Versioned per-client statistical guardrail configuration (configurable lookback windows, minimum sample floors, provisional labels, adverse directions, agreed comfort bands, and negotiated workflow automation flags).
- Append-only analyst signal-triage tags and Stage 6 decision/outcome records (`TL-CON-003`, `TL-CON-004`).

All current design checks use fictional data only. Unknown or missing values remain unknown and never become zero.

## Outputs

- **Early-warning & blind-spot candidates:** structured Tier 1 statistical signals with verified inputs, forecast range/uncertainty band, historical walk-forward accuracy score, provisional flag when history is short, and labeled hypotheses to investigate (never proven causes).
- **Always-on Calibration Ledger entries:** append-only scorecards linking each prior signal/forecast ID to newly verified actuals, error metrics, and calibration status.
- **Backtested improvement proposals:** versioned candidate changes to client statistical windows/rules or data-free Methodology Templates (`TL-CON-007`), accompanied by before/after historical backtest proof for human review.

Results use the shared classifications in [agent communication](../agent-communication.md).

## Dependencies

- **Upstream:** [TL-DATA-005 Reporting history](../data/history-agent.md), [TL-ANL-001 Reporting](reporting-agent.md), [TL-ANL-002 KPI monitoring](monitoring-agent.md), [TL-ANL-003 Alert management](alert-agent.md), [TL-ANL-004 Finding verification](verification-agent.md), [TL-GOV-006 Policies and risk control points](../governance/policies-agent.md), [TL-CON-007 Methodology templates](../consulting/method-agent.md)
- **Downstream (used by):** Future Stage 4 synthesis (`TL-CON-014` Ask ThroughLine) and Stage 5 analyst workbench/briefings (`TL-CON-001`, `TL-CON-008`), plus Stage 6 decision and outcome tracking (`TL-CON-003`, `TL-CON-004`) once approved.

## Authorized Tools

- `proposed` · human approval · `none yet` · roles: org_admin, org_analyst

## Prohibited Tools and Actions

- Direct access to raw unscreened files, prohibited PII/PHI/payment data (`CP-PRIV-001`–`003`), source credentials, or another organization's databases.
- Writing directly to client source systems, altering approved reports, or auto-promoting threshold/model changes without human approval.
- Sending private client data to unauthorized external cloud endpoints (`CP-AI-001`) or training shared model weights on client records (`CP-AI-002`).

## Permissions

Enforced deterministically by the server per organization and engagement (`TL-GOV-001`, `TL-GOV-004`). Calibration Ledger entries and per-client proposals remain strictly isolated inside each client/engagement boundary; operators see system health only, never client figures or blind-spot findings.

## Business Rules

- [Operational Stage 0-7 lifecycle and Continuous Learning Engine](../../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy)
- [AI-native governance foundation](../../business/decision-log.md#2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance)
- [Hybrid model](../../business/decision-log.md#2026-12-20--hybrid-model)
- [Automation backtest rule](../../automation-rule.md)

## Execution Procedure

1. Verify Stage 0 policy scope, client statistical guardrail version, and `TL-GOV-006` clearance.
2. Read newly verified Stage 2 records (triggered on every verified update, not restricted only to monthly periods).
3. **Update always-on Calibration Ledger:** match every open prior forecast and early-warning signal against newly verified actuals; compute exact calibration error, coverage, and false-alarm rates append-only.
4. **Run Stage 3 predictive & blind-spot scanners:** execute walk-forward backtesting on the client's prior verified history; emit projections with uncertainty bands only where backtest checks meet the client's configured reliability threshold (otherwise report `Insufficient history` or `Provisional`).
5. **Generate governed improvement proposals:** combine calibration scores, analyst triage tags, and Stage 6 outcome checks to propose backtested rule/window updates (per client) or de-identified structural candidates for `TL-CON-007` (zero client data).
6. Route negotiated low-risk workflow automations only as authorized in writing; hold all rule/model promotions, bottom-line recommendations, and client briefings for explicit human approval.

## Validation Requirements

- Walk-forward historical backtests must reproduce hand-checked fictional forecasts and error metrics deterministically.
- Short-history and noisy fictional series must trigger `Provisional` or `Insufficient history` rather than overconfident alerts.
- Quiet fictional businesses (no real drift) must produce zero false-alarm predictive signals.
- Cross-client isolation tests must prove zero data or learned weights cross organization/engagement boundaries, and methodology proposals must fail closed if any client name, date, amount, or code appears.

## Backtest Requirements

Required before activation: must pass both (1) the mandatory **three disposable operational backtests** under the [automation backtest rule](../../automation-rule.md) (empty ledger, copy of current ledger preserving prior entries byte-for-byte, repeat adding zero duplicates) and (2) **walk-forward historical accuracy backtests** over prior verified periods before surfacing any trajectory forecast.

## Failure Handling

Fail closed. If verified Stage 2 history is missing, held, or conflicting, or if a predictive model fails walk-forward accuracy checks, suppress affected projections, state clearly what is missing or unreliable, preserve all prior Calibration Ledger records unchanged, and allow manual analyst review from deterministic Tier 1 metrics.

## Recovery Procedure

Because the Calibration Ledger is append-only and idempotent by `(signal_id, verified_cutoff, model_version)`, rerunning after an interruption resumes cleanly without duplicating calibration entries or overwriting prior scores.

## Evidence and Audit Trail

Append-only `calibration.sqlite` (proposed, per organization/engagement) with SQL triggers refusing edits or deletes, recording signal ID, model/config version, prediction timestamp, uncertainty band, walk-forward accuracy score, matched actual verification reference, analyst triage tag (by rule/signal type only), and human approval record for any promoted rule/window change.

## Communication Protocol

Exchanges validated structured envelopes per [agent communication](../agent-communication.md). Identity, organization, and engagement scope come strictly from the server-verified session (plus registered `agent_id` for any future Tier 2 narrator).

## Human Oversight

- Client and ThroughLine agree in writing in Stage 0 on statistical window preferences, comfort bands, and which low-risk workflow automations may run unattended.
- An independent analyst reviews every blind-spot observation, predictive warning, and client-facing briefing before release.
- A founder or authorized human reviewer explicitly approves every client rule/model promotion and every shared Methodology Template (`TL-CON-007`) update.

## Security and Privacy

Strictly isolated per organization and engagement. Prohibited PII/PHI/payment data are blocked in Stage 1 before storage. Existing rules `CP-AI-001` (local AI only for private client data) and `CP-AI-002` (no shared weight training on client data) remain in force unless updated by a separate founder decision clarifying sensitivity-tiered enterprise zero-training cloud processing.

## Performance and Cost Limits

Tier 1 deterministic scanners and Calibration Ledger scoring must run locally in seconds with zero external LLM cost. Any future Tier 2 narrative assistance must obey explicit token, step, and cost caps tracked against ThroughLine's 50% recurring margin floor.

## Testing

- None yet (proposed). Required before implementation is promoted from `proposed`: unit tests for walk-forward backtests, configurable period guardrails, calibration ledger immutability, false-discovery suppression, quiet-series no-action cases, cross-tenant denial, data-free methodology checks, cross-phase integration tests (`tests/test_cross_phase.py`), and a live auto-test check.

## Evaluation Criteria

- Calibration Ledger accurately matches 100% of verified actuals against prior signals with zero duplicate or altered history entries.
- Walk-forward backtest error and false-alarm rates are measured openly on every detector before surfacing warnings.
- Net analyst time after reviewing discovered blind spots and calibration proposals improves over manual inspection.

## MCP Readiness

Not exposed (`not exposed`). Any future read-only MCP tools (such as `list_blind_spot_candidates` or `get_calibration_summary`) require implementation, certification, `TL-GOV-006` gating, completion of ThroughLine and client readiness prerequisites ([MCP readiness](../mcp-readiness.md)), and a separate founder decision.

## Versioning and Compatibility

Version 1.0.0, interface 1. Every client guardrail update, statistical model change, or methodology template update writes a new immutable version so prior forecasts and calibration records remain reproducible under the exact version that produced them.

## Continuous Improvement

Discovery interviews (including this week's consulting COO follow-up and CCO compliance reviews) will prioritize which predictive blind-spot scanners and negotiated workflow automations are built first. Record findings as coded themes without raw interview notes.

## Retirement Procedure

Before retiring a predictive detector or model version, retain its historical Calibration Ledger records and version metadata for audit replay, ensure manual/deterministic monitoring fallback remains operational, update the registry, and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Proposed specification only; nothing is built or activated yet.
- Small businesses often have short or uneven operating histories; statistical projections over short windows carry wider uncertainty and must remain clearly labeled provisional.
- Statistical divergence and lead-lag patterns are associations to investigate, never proof of causation.
- Sensitivity-tiered cloud AI processing rules for lower-sensitivity small-business data remain open for explicit founder confirmation; `CP-AI-001` and `CP-AI-002` stay unchanged until decided.
