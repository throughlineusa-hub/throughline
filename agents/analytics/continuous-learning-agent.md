# Continuous Learning Engine and Always-On Calibration Ledger

**Version:** 1.1.0 · **Revision date:** December 28, 2026 · **Status:** Operational (Tier 1 fictional local prototype only; no live AI or live client MCP exposure) · **Authority:** [Operational Stage 0-7 lifecycle decision](../../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), [Sensitivity-tiered AI & sandbox decision](../../business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter), [agent rule](../../agent-rule.md), and [policies agent](../governance/policies-agent.md) (`TL-GOV-006`)

## Identity

- Agent ID: TL-ANL-008
- Capability ID: TL-ANL-008
- Version: 1.1.0 · interface 1
- Operational stage: Stage 3 (Predictive Discovery) & Stage 6 (Always-On Calibration Ledger & Continuous Learning)
- Originating build phase: 5 (Continuous Learning & Governance Foundation)
- Responsible role: ThroughLine Analytics & Governance Lead
- Status: Operational (Tier 1 fictional local prototype)
- Implementation reference: [`throughline/learning_engine.py`](../../throughline/learning_engine.py) (`CLI learn demo|status`)
- Last verified: 2026-12-28 by `tests/test_learning_engine.py`, `tests/test_mcp_sandbox.py`, and `python3 -m throughline capabilities check`
- Business authority: [2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter](../../business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter), [2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy](../../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy)

This is a ThroughLine capability specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). Deterministic Tier 1 code runs locally on fictional data only; it is not an active Tier 2 AI agent and grants no permission.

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

- `run_learning_demo` · state changing · `CLI learn demo|status` · roles: local_operator
- Offline fictional sandbox read tools (via `TL-GOV-002` `mcp_sandbox.py`, zero network exposure): `get_calibration_summary`, `list_learning_signals`, `list_learning_proposals`

## Prohibited Tools and Actions

- Direct access to raw unscreened files, prohibited PII/PHI/payment data (`CP-PRIV-001`–`003`), source credentials, or another organization's databases.
- Writing directly to client source systems, altering approved reports, or auto-promoting threshold/model changes without human approval.
- Sending high-sensitivity data or unauthorized private data to external cloud endpoints (`CP-AI-001`) or training shared model weights on client records (`CP-AI-002`).

## Permissions

Enforced deterministically by the server and sandbox session per organization and engagement (`TL-GOV-001`, `TL-GOV-004`). Calibration Ledger entries and per-client proposals remain strictly isolated inside each client/engagement boundary; operators see system health only, never client figures or blind-spot findings.

## Business Rules

- [Sensitivity-tiered AI routing & Continuous Learning Engine prototype](../../business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter)
- [Operational Stage 0-7 lifecycle and Continuous Learning Engine](../../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy)
- [AI-native governance foundation](../../business/decision-log.md#2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance)
- [Automation backtest rule](../../automation-rule.md)

## Execution Procedure

1. Verify Stage 0 policy scope, client statistical guardrail version (`GuardrailConfig`), and `TL-GOV-006` clearance.
2. Read newly verified Stage 2 records (triggered on every verified update, not restricted only to monthly periods).
3. Run three mandatory disposable operational backtests (`empty_ledger`, `current_copy`, `repeat_copy`) before modifying the live `calibration.sqlite`.
4. **Update always-on Calibration Ledger:** match every open prior forecast and early-warning signal against newly verified actuals; compute exact calibration error, coverage, and directional hits append-only.
5. **Run Stage 3 predictive & blind-spot scanners:** execute walk-forward backtesting on prior verified history; emit projections with empirical uncertainty bands only where backtest error stays below `max_forecast_error_pct` (otherwise report `insufficient_history` or `unreliable_suppressed`).
6. **Generate governed improvement proposals:** combine calibration scores and analyst triage tags to propose per-client guardrail updates or data-free `TL-CON-007` methodology recipes screened by `assert_methodology_data_free`, held strictly for human approval (`decide_proposal`).

## Validation Requirements

- Walk-forward historical backtests reproduce deterministic Decimal forecasts and error metrics.
- Short-history and noisy fictional series trigger `provisional`, `insufficient_history`, or `unreliable_suppressed` rather than overconfident alerts.
- Quiet fictional businesses (Fictional Studio LLC) produce zero false-alarm predictive signals.
- Cross-client isolation and `assert_methodology_data_free` tests block any client names, dates, emails, or dollar amounts from shared methodology proposals (`CP-AI-002`).

## Backtest Requirements

Enforces both (1) the mandatory **three disposable operational backtests** under the [automation backtest rule](../../automation-rule.md) (`empty_ledger`, `current_copy` preserving prior evidence byte-for-byte, and `repeat_copy` adding zero duplicates) and (2) **walk-forward historical accuracy backtests** over prior verified periods before surfacing any trajectory forecast.

## Failure Handling

Fail closed. If any backtest fails, if verified Stage 2 history is missing/held, or if walk-forward accuracy breaches the client ceiling, stop without modifying the live ledger, suppress affected projections, preserve all prior Calibration Ledger records unchanged, and allow manual analyst review from deterministic Tier 1 metrics.

## Recovery Procedure

Because `calibration.sqlite` is append-only and idempotent by deterministic `signal_id`, `calibration_key`, `triage_key`, and `proposal_id`, rerunning after an interruption resumes cleanly without duplicating calibration entries or overwriting prior scores.

## Evidence and Audit Trail

Append-only `calibration.sqlite` per organization/engagement with SQL `BEFORE UPDATE` and `BEFORE DELETE` triggers on `signals`, `calibrations`, `triage_feedback`, `proposals`, `proposal_decisions`, and `learning_runs`.

## Communication Protocol

Exchanges validated structured envelopes per [agent communication](../agent-communication.md) and offline sandbox MCP frames per [MCP scope requirements](../mcp-scope-requirements.md).

## Human Oversight

- Client and ThroughLine agree in writing in Stage 0 on statistical window preferences, comfort bands, and which low-risk workflow automations may run unattended.
- An independent analyst reviews every blind-spot observation, predictive warning, and client-facing briefing before release.
- `decide_proposal` enforces `actor_type == "human"` (`CP-PUB-001`) so no AI agent can ever approve or promote a rule, model, or methodology update.

## Security and Privacy

Strictly isolated per organization and engagement. Prohibited PII/PHI/payment data are blocked in Stage 1 before storage. Sensitivity-tiered AI routing (`CP-AI-001`) keeps `high_sensitivity` data strictly on local AI servers and permits single-tenant, zero-training enterprise cloud AI only for opt-in `standard_business` clients with written consent. `CP-AI-002` permanently prohibits training shared AI weights on client data.

## Performance and Cost Limits

Tier 1 deterministic scanners and Calibration Ledger scoring run locally in milliseconds with zero external LLM cost. Any future Tier 2 narrative assistance must obey explicit token, step, and cost caps tracked against ThroughLine's 50% recurring margin floor.

## Testing

- [`tests/test_learning_engine.py`](../../tests/test_learning_engine.py): unit, short-window provisional, unreliable-model suppression, quiet-series no-action, SQL immutability trigger, `CP-AI-002` data-free leak block, `CP-PUB-001` human-only approval, 3-backtest idempotency, and deliberately broken horizon tests.
- [`tests/test_mcp_sandbox.py`](../../tests/test_mcp_sandbox.py): read-only sandbox MCP access, cross-scope denial, operator isolation, sensitivity-tier routing, and step/size caps.

## Evaluation Criteria

- Calibration Ledger accurately matches 100% of verified actuals against prior signals with zero duplicate or altered history entries.
- Walk-forward backtest error and false-alarm rates are measured openly on every detector before surfacing warnings.
- Net analyst time after reviewing discovered blind spots and calibration proposals improves over manual inspection.

## MCP Readiness

Readable strictly through the **offline fictional Sandbox MCP Adapter** ([`throughline/mcp_sandbox.py`](../../throughline/mcp_sandbox.py), Stage A — zero network sockets) per [MCP scope requirements](../mcp-scope-requirements.md). Not exposed to any live network transport or real client.

## Versioning and Compatibility

Version 1.1.0, interface 1. Every client guardrail update, statistical model change, or methodology template update writes a new immutable version so prior forecasts and calibration records remain reproducible under the exact version that produced them.

## Continuous Improvement

Discovery interviews (including this week's consulting COO follow-up and CCO compliance reviews) will prioritize which predictive blind-spot scanners and negotiated workflow automations expand next. Record findings as coded themes without raw interview notes.

## Retirement Procedure

Before retiring a predictive detector or model version, retain its historical Calibration Ledger records and version metadata for audit replay, ensure manual/deterministic monitoring fallback remains operational, update the registry, and pass the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Fictional local Tier 1 prototype only (`CLI learn demo|status`); not wired to live client exports, workspace UI tabs, or live Tier 2 AI runtimes yet.
- Small businesses often have short or uneven operating histories; statistical projections over short windows carry wider uncertainty and remain clearly labeled provisional.
- Statistical divergence and lead-lag patterns are associations to investigate, never proof of causation.
