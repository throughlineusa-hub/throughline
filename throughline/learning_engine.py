"""TL-ANL-008: Tier 1 Continuous Learning Engine & Always-On Calibration Ledger (fictional local prototype).

Implements two governed loops strictly inside each organization/engagement boundary:
  - Loop A (Stage 3 — Predictive & Blind-Spot Discovery):
      * Versioned, fast-to-update per-client statistical guardrails (`GuardrailConfig`).
      * Cross-metric divergence & lead-lag scanner (`scan_divergence`) — always labeled as an
        association/hypothesis to investigate, never proof of cause.
      * Walk-forward-backtested damped-trend trajectory forecaster (`forecast_trajectory`) with
        empirical uncertainty intervals, provisional short-window flags, and unreliable-model suppression.
  - Loop B (Stage 6 — Always-On Calibration Ledger & Governed Proposals):
      * Append-only SQLite `calibration.sqlite` with SQL triggers refusing edits/deletions on
        recorded signals, calibrations, analyst triage tags, human proposal decisions, and runs.
      * Continuous actual-vs-forecast grading across any cadence (not restricted to monthly periods).
      * Backtested improvement proposals (per-client guardrail updates + data-free TL-CON-007
        methodology recipes screened against client data leakage under CP-AI-002).
      * Explicit human-only approval gate (`decide_proposal` refuses agent approval under CP-PUB-001).
      * Three mandatory disposable backtests before live ledger commits (`run_learning_cycle`).

Fictional local prototype only. Never invents targets, never treats unknown as zero, never alters
historical records, and never trains shared AI model weights across clients.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import sqlite3
import tempfile
import time
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Iterable, Sequence

ENGINE_VERSION = "1.0.0"
DB = "calibration.sqlite"

BACKTESTS = (
    ("empty_ledger", "From an empty calibration ledger"),
    ("current_copy", "From a copy of today's saved ledger"),
    ("repeat_copy", "Repeat on that same copy"),
)

TRIAGE_TAGS = frozenset({
    "actionable_blind_spot",
    "already_known",
    "false_alarm",
    "missing_context",
})

PROHIBITED_AUTO_WORKFLOWS = frozenset({
    "promote_rule",
    "promote_model",
    "promote_methodology",
    "approve_report",
    "publish_report",
    "bottom_line_decision",
    "alter_signed_scope",
    "train_shared_weights",
})

_CLIENT_DATA_LEAK = re.compile(
    r"(\$[\d,]+|@|\b(?:ENG|FICTIONAL|R0\d|A0\d|C0\d|M0\d)-\w*\b|\b20\d{2}-\d{2}(?:-\d{2})?\b|"
    r"\b(?:Fictional Services Co|Fictional Studio LLC|Fictional Property Group)\b)",
    re.IGNORECASE,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY,
    signal_id TEXT NOT NULL UNIQUE,
    recorded_at TEXT NOT NULL,
    scope TEXT NOT NULL,
    detector TEXT NOT NULL,
    metric TEXT NOT NULL,
    emitted_at_period TEXT NOT NULL,
    target_period TEXT NOT NULL,
    status TEXT NOT NULL,
    predicted_value REAL,
    interval_low REAL,
    interval_high REAL,
    provisional INTEGER NOT NULL CHECK (provisional IN (0, 1)),
    backtest_mae REAL,
    backtest_mape REAL,
    band_status TEXT NOT NULL,
    config_version TEXT NOT NULL,
    engine_version TEXT NOT NULL,
    evidence_json TEXT NOT NULL,
    digest TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_learning_signals_no_update BEFORE UPDATE ON signals
BEGIN SELECT RAISE(ABORT, 'calibration ledger signals cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_learning_signals_no_delete BEFORE DELETE ON signals
BEGIN SELECT RAISE(ABORT, 'calibration ledger signals cannot be deleted'); END;

CREATE TABLE IF NOT EXISTS calibrations (
    id INTEGER PRIMARY KEY,
    calibration_key TEXT NOT NULL UNIQUE,
    signal_id TEXT NOT NULL REFERENCES signals (signal_id),
    recorded_at TEXT NOT NULL,
    scope TEXT NOT NULL,
    metric TEXT NOT NULL,
    target_period TEXT NOT NULL,
    predicted_value REAL,
    actual_value REAL NOT NULL,
    abs_error REAL,
    pct_error REAL,
    within_interval INTEGER CHECK (within_interval IN (0, 1)),
    direction_hit INTEGER CHECK (direction_hit IN (0, 1)),
    verified_source_ref TEXT NOT NULL,
    digest TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_calibrations_no_update BEFORE UPDATE ON calibrations
BEGIN SELECT RAISE(ABORT, 'calibration ledger grades cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_calibrations_no_delete BEFORE DELETE ON calibrations
BEGIN SELECT RAISE(ABORT, 'calibration ledger grades cannot be deleted'); END;

CREATE TABLE IF NOT EXISTS triage_feedback (
    id INTEGER PRIMARY KEY,
    triage_key TEXT NOT NULL UNIQUE,
    signal_id TEXT NOT NULL REFERENCES signals (signal_id),
    recorded_at TEXT NOT NULL,
    detector TEXT NOT NULL,
    tag TEXT NOT NULL CHECK (tag IN ('actionable_blind_spot', 'already_known', 'false_alarm', 'missing_context')),
    note TEXT NOT NULL,
    digest TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_triage_no_update BEFORE UPDATE ON triage_feedback
BEGIN SELECT RAISE(ABORT, 'triage feedback cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_triage_no_delete BEFORE DELETE ON triage_feedback
BEGIN SELECT RAISE(ABORT, 'triage feedback cannot be deleted'); END;

CREATE TABLE IF NOT EXISTS proposals (
    id INTEGER PRIMARY KEY,
    proposal_id TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    scope TEXT NOT NULL,
    proposal_kind TEXT NOT NULL CHECK (proposal_kind IN ('client_guardrail_update', 'methodology_recipe')),
    detector TEXT NOT NULL,
    title TEXT NOT NULL,
    rationale TEXT NOT NULL,
    recommended_change_json TEXT NOT NULL,
    backtest_proof_json TEXT NOT NULL,
    data_free_verified INTEGER NOT NULL CHECK (data_free_verified IN (0, 1)),
    digest TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_proposals_no_update BEFORE UPDATE ON proposals
BEGIN SELECT RAISE(ABORT, 'learning proposals cannot be edited; append a decision instead'); END;
CREATE TRIGGER IF NOT EXISTS keep_proposals_no_delete BEFORE DELETE ON proposals
BEGIN SELECT RAISE(ABORT, 'learning proposals cannot be deleted'); END;

CREATE TABLE IF NOT EXISTS proposal_decisions (
    id INTEGER PRIMARY KEY,
    proposal_id TEXT NOT NULL REFERENCES proposals (proposal_id),
    decided_at TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('approved', 'rejected')),
    decided_by TEXT NOT NULL,
    actor_type TEXT NOT NULL CHECK (actor_type = 'human'),
    promoted_version TEXT,
    rationale TEXT NOT NULL,
    digest TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_proposal_decisions_no_update BEFORE UPDATE ON proposal_decisions
BEGIN SELECT RAISE(ABORT, 'proposal decisions cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_proposal_decisions_no_delete BEFORE DELETE ON proposal_decisions
BEGIN SELECT RAISE(ABORT, 'proposal decisions cannot be deleted'); END;

CREATE TABLE IF NOT EXISTS learning_runs (
    id INTEGER PRIMARY KEY,
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL,
    actor TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('success', 'failed')),
    signals_added INTEGER NOT NULL DEFAULT 0,
    calibrations_added INTEGER NOT NULL DEFAULT 0,
    proposals_added INTEGER NOT NULL DEFAULT 0,
    state_digest TEXT NOT NULL,
    message TEXT NOT NULL,
    backtests_json TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_learning_runs_no_update BEFORE UPDATE ON learning_runs
BEGIN SELECT RAISE(ABORT, 'learning run history cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_learning_runs_no_delete BEFORE DELETE ON learning_runs
BEGIN SELECT RAISE(ABORT, 'learning run history cannot be deleted'); END;

-- Phase 5 (TCLE Module 3): Structured User Feedback (strictly boolean/enum, zero free-text PII).
CREATE TABLE IF NOT EXISTS structured_feedback (
    id INTEGER PRIMARY KEY,
    feedback_id TEXT NOT NULL UNIQUE,
    recorded_at TEXT NOT NULL,
    scope TEXT NOT NULL,
    target_type TEXT NOT NULL CHECK (target_type IN ('finding', 'recommendation', 'explanation', 'briefing')),
    target_id TEXT NOT NULL,
    understandable INTEGER CHECK (understandable IN (0, 1)),
    relevant INTEGER CHECK (relevant IN (0, 1)),
    actionable INTEGER CHECK (actionable IN (0, 1)),
    evidence_sufficient INTEGER CHECK (evidence_sufficient IN (0, 1)),
    unanswered_question_cat TEXT NOT NULL CHECK (unanswered_question_cat IN (
        'none', 'missing_data_source', 'causal_driver', 'cost_impact',
        'benchmark_comparison', 'workflow_bottleneck', 'regulatory_requirement', 'other_structured'
    )),
    mistake_flagged INTEGER NOT NULL CHECK (mistake_flagged IN (0, 1)),
    clarification_needed INTEGER NOT NULL CHECK (clarification_needed IN (0, 1)),
    submitted_role TEXT NOT NULL,
    digest TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_structured_feedback_no_update BEFORE UPDATE ON structured_feedback
BEGIN SELECT RAISE(ABORT, 'structured feedback cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_structured_feedback_no_delete BEFORE DELETE ON structured_feedback
BEGIN SELECT RAISE(ABORT, 'structured feedback cannot be deleted'); END;

-- Phase 5 (TCLE Module 4): Analytical Self-Evaluation (10 failure classes).
CREATE TABLE IF NOT EXISTS self_evaluations (
    id INTEGER PRIMARY KEY,
    eval_id TEXT NOT NULL UNIQUE,
    recorded_at TEXT NOT NULL,
    scope TEXT NOT NULL,
    cutoff TEXT NOT NULL,
    eval_class TEXT NOT NULL CHECK (eval_class IN (
        'false_alarm', 'missed_risk', 'incorrect_interpretation', 'unsupported_conclusion',
        'calculation_discrepancy', 'unnecessary_recommendation', 'repeated_correction',
        'inconsistent_explanation', 'missing_evidence', 'policy_violation'
    )),
    target_ref TEXT NOT NULL,
    ground_truth_ref TEXT,
    severity TEXT NOT NULL CHECK (severity IN ('low', 'medium', 'high')),
    detected_by TEXT NOT NULL,
    digest TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_self_evaluations_no_update BEFORE UPDATE ON self_evaluations
BEGIN SELECT RAISE(ABORT, 'self evaluations cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_self_evaluations_no_delete BEFORE DELETE ON self_evaluations
BEGIN SELECT RAISE(ABORT, 'self evaluations cannot be deleted'); END;

-- Phase 5 (TCLE Module 1 & Organizational Memory): Investigations & recurring problem linkage.
CREATE TABLE IF NOT EXISTS investigations (
    id INTEGER PRIMARY KEY,
    investigation_id TEXT NOT NULL UNIQUE,
    opened_at TEXT NOT NULL,
    scope TEXT NOT NULL,
    problem_code TEXT NOT NULL,
    source_ref TEXT NOT NULL,
    recurring_of_id TEXT REFERENCES investigations (investigation_id),
    digest TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_investigations_no_update BEFORE UPDATE ON investigations
BEGIN SELECT RAISE(ABORT, 'investigations cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_investigations_no_delete BEFORE DELETE ON investigations
BEGIN SELECT RAISE(ABORT, 'investigations cannot be deleted'); END;

CREATE TABLE IF NOT EXISTS investigation_events (
    id INTEGER PRIMARY KEY,
    investigation_id TEXT NOT NULL REFERENCES investigations (investigation_id),
    status TEXT NOT NULL CHECK (status IN ('open', 'investigating', 'closed', 'returned')),
    actor TEXT NOT NULL,
    reason_code TEXT NOT NULL,
    at TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_investigation_events_no_update BEFORE UPDATE ON investigation_events
BEGIN SELECT RAISE(ABORT, 'investigation events cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_investigation_events_no_delete BEFORE DELETE ON investigation_events
BEGIN SELECT RAISE(ABORT, 'investigation events cannot be deleted'); END;

-- Phase 5 (TCLE Module 5): Governed 11-Field Methodology Improvement Proposals & 9-State Workflow.
CREATE TABLE IF NOT EXISTS improvement_proposals (
    id INTEGER PRIMARY KEY,
    proposal_id TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    target_area TEXT NOT NULL CHECK (target_area IN (
        'analytical_framework', 'investigation_procedure', 'risk_model', 'kpi_definition',
        'data_validation_rule', 'recommendation_framework', 'explanation_pattern',
        'visualization_technique', 'verification_procedure'
    )),
    problem_identified TEXT NOT NULL,
    supporting_evidence_json TEXT NOT NULL,
    proposed_improvement TEXT NOT NULL,
    expected_benefit TEXT NOT NULL,
    unintended_consequences TEXT NOT NULL,
    affected_capabilities_json TEXT NOT NULL,
    required_tests_json TEXT NOT NULL,
    author TEXT NOT NULL,
    rollback_procedure TEXT NOT NULL,
    data_free_verified INTEGER NOT NULL CHECK (data_free_verified IN (0, 1)),
    digest TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_improvement_proposals_no_update BEFORE UPDATE ON improvement_proposals
BEGIN SELECT RAISE(ABORT, 'improvement proposals cannot be edited; append a workflow transition instead'); END;
CREATE TRIGGER IF NOT EXISTS keep_improvement_proposals_no_delete BEFORE DELETE ON improvement_proposals
BEGIN SELECT RAISE(ABORT, 'improvement proposals cannot be deleted'); END;

CREATE TABLE IF NOT EXISTS improvement_transitions (
    id INTEGER PRIMARY KEY,
    proposal_id TEXT NOT NULL REFERENCES improvement_proposals (proposal_id),
    from_state TEXT NOT NULL,
    to_state TEXT NOT NULL CHECK (to_state IN (
        'detected', 'investigating', 'proposed', 'independent_review', 'testing',
        'approved', 'rejected', 'controlled_release', 'performance_monitoring',
        'retained', 'revised', 'retired'
    )),
    actor TEXT NOT NULL,
    actor_type TEXT NOT NULL CHECK (actor_type IN ('human', 'system')),
    rationale TEXT NOT NULL,
    version TEXT,
    test_receipt_json TEXT NOT NULL,
    at TEXT NOT NULL,
    digest TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_improvement_transitions_no_update BEFORE UPDATE ON improvement_transitions
BEGIN SELECT RAISE(ABORT, 'improvement transitions cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_improvement_transitions_no_delete BEFORE DELETE ON improvement_transitions
BEGIN SELECT RAISE(ABORT, 'improvement transitions cannot be deleted'); END;
"""

FEEDBACK_TARGET_TYPES = frozenset({"finding", "recommendation", "explanation", "briefing"})
UNANSWERED_QUESTION_CATS = frozenset({
    "none", "missing_data_source", "causal_driver", "cost_impact",
    "benchmark_comparison", "workflow_bottleneck", "regulatory_requirement", "other_structured",
})
SELF_EVAL_CLASSES = frozenset({
    "false_alarm", "missed_risk", "incorrect_interpretation", "unsupported_conclusion",
    "calculation_discrepancy", "unnecessary_recommendation", "repeated_correction",
    "inconsistent_explanation", "missing_evidence", "policy_violation",
})
IMPROVEMENT_TARGET_AREAS = frozenset({
    "analytical_framework", "investigation_procedure", "risk_model", "kpi_definition",
    "data_validation_rule", "recommendation_framework", "explanation_pattern",
    "visualization_technique", "verification_procedure",
})
IMPROVEMENT_STATES = (
    "detected", "investigating", "proposed", "independent_review", "testing",
    "approved", "rejected", "controlled_release", "performance_monitoring",
    "retained", "revised", "retired",
)
WORKFLOW_TRANSITIONS: dict[str, frozenset[str]] = {
    "detected": frozenset({"investigating"}),
    "investigating": frozenset({"proposed", "rejected"}),
    "proposed": frozenset({"independent_review", "rejected"}),
    "independent_review": frozenset({"testing", "rejected"}),
    "testing": frozenset({"approved", "rejected"}),
    "approved": frozenset({"controlled_release", "rejected"}),
    "controlled_release": frozenset({"performance_monitoring", "retired"}),
    "performance_monitoring": frozenset({"retained", "revised", "retired"}),
    "retained": frozenset({"revised", "retired"}),
    "revised": frozenset(),
    "rejected": frozenset(),
    "retired": frozenset(),
}
HUMAN_GATED_STATES = frozenset({
    "independent_review", "approved", "rejected", "controlled_release",
    "performance_monitoring", "retained", "revised", "retired",
})


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _digest(payload: object) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _finite_decimal(value: object, label: str) -> Decimal:
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float, Decimal, str)):
        raise ValueError(f"{label} must be a finite number (got {value!r}); unknown never becomes zero")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{label} must be finite (got {value!r})")
    dec = value if isinstance(value, Decimal) else Decimal(str(value))
    if not dec.is_finite():
        raise ValueError(f"{label} must be finite (got {value!r})")
    return dec


def _is_valid_number(value: object) -> bool:
    if value is None or isinstance(value, bool):
        return False
    if isinstance(value, Decimal):
        return value.is_finite()
    if isinstance(value, (int, float)):
        return math.isfinite(value)
    return False


@dataclass(frozen=True)
class GuardrailConfig:
    """Fast-to-update, versioned per-client statistical guardrails and autonomy limits."""

    config_version: str
    adverse_direction: str = "down"
    min_history_for_forecast: int = 4
    provisional_below: int = 6
    lookback_window: int = 6
    damping: Decimal = Decimal("0.85")
    max_forecast_error_pct: Decimal = Decimal("15.0")
    divergence_min_points: int = 4
    divergence_min_rel_shift_a_pct: Decimal = Decimal("10.0")
    divergence_min_abs_shift_b: Decimal = Decimal("2.0")
    warning_band: Decimal | None = None
    critical_band: Decimal | None = None
    negotiated_auto_workflows: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.config_version or not self.config_version.strip():
            raise ValueError("config_version is required so every forecast remains traceable")
        if self.adverse_direction not in ("up", "down"):
            raise ValueError("adverse_direction must be 'up' or 'down'")
        if self.min_history_for_forecast < 3:
            raise ValueError("min_history_for_forecast must be at least 3 verified observations")
        if self.provisional_below < self.min_history_for_forecast:
            raise ValueError("provisional_below cannot be smaller than min_history_for_forecast")
        if self.lookback_window < self.min_history_for_forecast:
            raise ValueError("lookback_window must be >= min_history_for_forecast")
        damping = _finite_decimal(self.damping, "damping")
        if not (Decimal("0") < damping <= Decimal("1")):
            raise ValueError("damping must be in (0, 1]")
        max_err = _finite_decimal(self.max_forecast_error_pct, "max_forecast_error_pct")
        if max_err <= 0:
            raise ValueError("max_forecast_error_pct must be positive")
        if self.divergence_min_points < 3:
            raise ValueError("divergence_min_points must be at least 3")
        _finite_decimal(self.divergence_min_rel_shift_a_pct, "divergence_min_rel_shift_a_pct")
        _finite_decimal(self.divergence_min_abs_shift_b, "divergence_min_abs_shift_b")
        if self.warning_band is not None:
            _finite_decimal(self.warning_band, "warning_band")
        if self.critical_band is not None:
            _finite_decimal(self.critical_band, "critical_band")
        if self.warning_band is not None and self.critical_band is not None:
            w, c = Decimal(str(self.warning_band)), Decimal(str(self.critical_band))
            if self.adverse_direction == "down" and not (c < w):
                raise ValueError("for adverse_direction='down', critical_band must be below warning_band")
            if self.adverse_direction == "up" and not (c > w):
                raise ValueError("for adverse_direction='up', critical_band must be above warning_band")
        bad_auto = sorted(set(self.negotiated_auto_workflows) & PROHIBITED_AUTO_WORKFLOWS)
        if bad_auto:
            raise ValueError(
                f"CP-PUB-001 refusal: high-impact actions cannot be unattended auto-workflows: {', '.join(bad_auto)}"
            )

    def to_dict(self) -> dict[str, object]:
        raw = asdict(self)
        for key, val in list(raw.items()):
            if isinstance(val, Decimal):
                raw[key] = float(val)
            elif isinstance(val, tuple):
                raw[key] = list(val)
        return raw


def _damped_linear_predict(values: Sequence[Decimal], damping: Decimal, horizon: int = 1) -> Decimal:
    """Deterministic OLS linear trend with horizon damping using exact Decimal arithmetic."""
    n = len(values)
    with localcontext() as ctx:
        ctx.prec = 28
        xs = [Decimal(i) for i in range(n)]
        mean_x = sum(xs) / Decimal(n)
        mean_y = sum(values) / Decimal(n)
        denom = sum((x - mean_x) ** 2 for x in xs)
        if denom == 0:
            return mean_y
        slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, values)) / denom
        intercept = mean_y - slope * mean_x
        last_fit = intercept + slope * Decimal(n - 1)
        damp_factor = sum(damping ** step for step in range(1, horizon + 1))
        return last_fit + slope * damp_factor


def _classify_band(
    predicted: Decimal,
    low: Decimal,
    high: Decimal,
    config: GuardrailConfig,
) -> str:
    if config.warning_band is None and config.critical_band is None:
        return "Not established"
    warn = Decimal(str(config.warning_band)) if config.warning_band is not None else None
    crit = Decimal(str(config.critical_band)) if config.critical_band is not None else None
    if config.adverse_direction == "down":
        if crit is not None and predicted <= crit:
            return "Critical trajectory"
        if warn is not None and predicted <= warn:
            return "Warning trajectory"
        if warn is not None and low <= warn:
            return "Uncertainty band touches warning"
        return "Within comfort band"
    if crit is not None and predicted >= crit:
        return "Critical trajectory"
    if warn is not None and predicted >= warn:
        return "Warning trajectory"
    if warn is not None and high >= warn:
        return "Uncertainty band touches warning"
    return "Within comfort band"


def forecast_trajectory(
    series: Sequence[tuple[str, float | int | Decimal | None]],
    config: GuardrailConfig,
    *,
    scope: str,
    metric: str,
    next_period: str,
    horizon: int = 1,
) -> dict[str, object]:
    """Loop A: Walk-forward-backtested trajectory forecast with client-configurable guardrails.

    Never fills missing periods with zero. Suppresses forecasts when history is shorter than
    `config.min_history_for_forecast` or when walk-forward MAPE exceeds `config.max_forecast_error_pct`.
    """
    if horizon < 1 or horizon > 6:
        raise ValueError("horizon must be between 1 and 6 periods")
    ordered = list(series)
    missing_periods = [p for p, v in ordered if not _is_valid_number(v)]
    valid = [(p, Decimal(str(v))) for p, v in ordered if _is_valid_number(v)]
    emitted_at = ordered[-1][0] if ordered else "none"

    base = {
        "scope": scope,
        "detector": "trajectory_forecast",
        "metric": metric,
        "emitted_at_period": emitted_at,
        "target_period": next_period,
        "horizon": horizon,
        "observed_count": len(valid),
        "missing_count": len(missing_periods),
        "missing_periods": missing_periods,
        "provisional": len(valid) < config.provisional_below,
        "config_version": config.config_version,
        "engine_version": ENGINE_VERSION,
        "predicted_value": None,
        "interval_low": None,
        "interval_high": None,
        "backtest_n": 0,
        "backtest_mae": None,
        "backtest_mape": None,
        "band_status": "Not established" if config.warning_band is None and config.critical_band is None else "Held",
        "hypotheses": [],
        "disclaimer": (
            "Statistical trajectory projection grounded strictly in verified Tier 1 history — "
            "an early-warning signal to investigate, never a guarantee or proven cause."
        ),
    }

    if not ordered or not _is_valid_number(ordered[-1][1]):
        return {**base, "status": "held_missing_latest",
                "summary": "Latest verified period is missing or unknown; forecast held."}

    if len(valid) < config.min_history_for_forecast:
        return {
            **base,
            "status": "insufficient_history",
            "summary": (
                f"Only {len(valid)} verified observations available; client config '{config.config_version}' "
                f"requires at least {config.min_history_for_forecast} before forecasting."
            ),
        }

    # Walk-forward historical backtesting on prior verified periods before forecasting forward.
    damping = Decimal(str(config.damping))
    abs_errors: list[Decimal] = []
    pct_errors: list[Decimal] = []
    start_k = max(3, config.min_history_for_forecast - 1)
    with localcontext() as ctx:
        ctx.prec = 28
        for k in range(start_k, len(valid)):
            window_vals = [v for _, v in valid[max(0, k - config.lookback_window):k]]
            pred_k = _damped_linear_predict(window_vals, damping, horizon=1)
            actual_k = valid[k][1]
            err = abs(actual_k - pred_k)
            abs_errors.append(err)
            if actual_k != 0:
                pct_errors.append((err / abs(actual_k)) * Decimal(100))

        mae = sum(abs_errors) / Decimal(len(abs_errors)) if abs_errors else Decimal(0)
        mape = sum(pct_errors) / Decimal(len(pct_errors)) if pct_errors else None
        max_err = max(abs_errors) if abs_errors else Decimal(0)

        if mape is not None and mape > Decimal(str(config.max_forecast_error_pct)):
            return {
                **base,
                "status": "unreliable_suppressed",
                "backtest_n": len(abs_errors),
                "backtest_mae": float(round(mae, 4)),
                "backtest_mape": float(round(mape, 2)),
                "summary": (
                    f"Forecast suppressed: walk-forward backtest error ({float(round(mape, 2))}%) "
                    f"exceeded client ceiling ({float(config.max_forecast_error_pct)}%)."
                ),
            }

        recent_vals = [v for _, v in valid[-config.lookback_window:]]
        predicted = _damped_linear_predict(recent_vals, damping, horizon=horizon)
        # Empirical uncertainty band widened slightly for short provisional windows and multi-step horizons.
        spread_base = max(max_err, mae * Decimal("1.5"), abs(recent_vals[-1] - recent_vals[-2]) * Decimal("0.25"))
        if spread_base == 0:
            spread_base = abs(predicted) * Decimal("0.01")
        provisional_mult = Decimal("1.25") if len(valid) < config.provisional_below else Decimal("1.0")
        horizon_mult = Decimal(str(math.sqrt(horizon)))
        half_width = spread_base * provisional_mult * horizon_mult
        low = predicted - half_width
        high = predicted + half_width

        band_status = _classify_band(predicted, low, high, config)
        drift = predicted - recent_vals[-1]
        is_adverse_drift = (drift < 0) if config.adverse_direction == "down" else (drift > 0)
        is_flat = abs(drift) <= Decimal("0.25") and band_status in ("Within comfort band", "Not established")

        if band_status in ("Critical trajectory", "Warning trajectory", "Uncertainty band touches warning"):
            status = "early_warning"
        elif is_adverse_drift and not is_flat:
            status = "watch_drift"
        else:
            status = "no_action"

        hypotheses = []
        if status in ("early_warning", "watch_drift"):
            hypotheses = [
                f"Recent directional trend in {metric} may continue into {next_period} if underlying mix or staffing remains unchanged.",
                "Verify whether a one-time event, seasonal cycle, or definition change explains the recent move before acting.",
            ]

        return {
            **base,
            "status": status,
            "latest_verified_value": float(round(recent_vals[-1], 4)),
            "predicted_value": float(round(predicted, 4)),
            "interval_low": float(round(low, 4)),
            "interval_high": float(round(high, 4)),
            "projected_delta": float(round(drift, 4)),
            "backtest_n": len(abs_errors),
            "backtest_mae": float(round(mae, 4)),
            "backtest_mape": float(round(mape, 2)) if mape is not None else None,
            "band_status": band_status,
            "hypotheses": hypotheses,
            "summary": (
                f"{metric} projected to {float(round(predicted, 2))} for {next_period} "
                f"(range {float(round(low, 2))} to {float(round(high, 2))}; "
                f"walk-forward MAE {float(round(mae, 2))}; band: {band_status})."
            ),
        }


def scan_divergence(
    series_a: Sequence[tuple[str, float | int | Decimal | None]],
    series_b: Sequence[tuple[str, float | int | Decimal | None]],
    config: GuardrailConfig,
    *,
    scope: str,
    metric_a: str,
    metric_b: str,
    adverse_b: str = "down",
) -> dict[str, object]:
    """Loop A: Deterministic cross-metric divergence and 1-period lead-lag blind-spot scanner.

    Example: revenue rises strongly while subcontractor-inclusive gross margin falls, or
    extra-request volume rises 1 period before margin erodes. Never claims causation.
    """
    if adverse_b not in ("up", "down"):
        raise ValueError("adverse_b must be 'up' or 'down'")
    map_a = {p: v for p, v in series_a}
    map_b = {p: v for p, v in series_b}
    ordered_periods = [p for p, _ in series_a if p in map_b]
    aligned = [
        (p, Decimal(str(map_a[p])), Decimal(str(map_b[p])))
        for p in ordered_periods
        if _is_valid_number(map_a[p]) and _is_valid_number(map_b[p])
    ]
    missing = [p for p in ordered_periods if not (_is_valid_number(map_a[p]) and _is_valid_number(map_b[p]))]
    emitted_at = ordered_periods[-1] if ordered_periods else "none"

    base = {
        "scope": scope,
        "detector": "cross_metric_divergence",
        "metric": f"{metric_a} vs {metric_b}",
        "metric_a": metric_a,
        "metric_b": metric_b,
        "emitted_at_period": emitted_at,
        "target_period": emitted_at,
        "observed_count": len(aligned),
        "missing_count": len(missing),
        "provisional": len(aligned) < config.provisional_below,
        "config_version": config.config_version,
        "engine_version": ENGINE_VERSION,
        "predicted_value": None,
        "interval_low": None,
        "interval_high": None,
        "backtest_mae": None,
        "backtest_mape": None,
        "band_status": "Not applicable",
        "disclaimer": (
            "Statistical cross-metric association only — highlights a blind spot to investigate, "
            "never proves that changes in one measure caused the other."
        ),
    }

    if len(aligned) < config.divergence_min_points:
        return {
            **base,
            "status": "insufficient_history",
            "rel_shift_a_pct": None,
            "abs_shift_b": None,
            "lead_lag_hits": 0,
            "lead_lag_opportunities": 0,
            "hypotheses": [],
            "summary": (
                f"Only {len(aligned)} aligned periods for {metric_a} vs {metric_b}; "
                f"need at least {config.divergence_min_points}."
            ),
        }

    with localcontext() as ctx:
        ctx.prec = 28
        first_a, last_a = aligned[0][1], aligned[-1][1]
        first_b, last_b = aligned[0][2], aligned[-1][2]
        if first_a == 0:
            return {
                **base,
                "status": "held_zero_baseline",
                "rel_shift_a_pct": None,
                "abs_shift_b": float(round(last_b - first_b, 4)),
                "lead_lag_hits": 0,
                "lead_lag_opportunities": 0,
                "hypotheses": [],
                "summary": f"Starting baseline for {metric_a} is zero; relative change held as unknown.",
            }
        rel_shift_a = ((last_a - first_a) / abs(first_a)) * Decimal(100)
        abs_shift_b = last_b - first_b
        adverse_shift_b = -abs_shift_b if adverse_b == "down" else abs_shift_b

        # Check 1-period lead-lag consistency: when A rises at t-1, does B move adversely at t?
        lead_opportunities = 0
        lead_hits = 0
        for idx in range(1, len(aligned) - 1):
            delta_a_prev = aligned[idx][1] - aligned[idx - 1][1]
            delta_b_next = aligned[idx + 1][2] - aligned[idx][2]
            if delta_a_prev > 0:
                lead_opportunities += 1
                if (delta_b_next < 0 and adverse_b == "down") or (delta_b_next > 0 and adverse_b == "up"):
                    lead_hits += 1

        diverged = (
            rel_shift_a >= Decimal(str(config.divergence_min_rel_shift_a_pct))
            and adverse_shift_b >= Decimal(str(config.divergence_min_abs_shift_b))
        )
        lead_lag_signal = lead_opportunities >= 2 and lead_hits == lead_opportunities and adverse_shift_b > 0

        if diverged or lead_lag_signal:
            status = "blind_spot_detected"
            hypotheses = [
                f"Growth in {metric_a} ({float(round(rel_shift_a, 2)):+.2f}%) coincided with an adverse shift in {metric_b} ({float(round(abs_shift_b, 2)):+.2f}).",
                f"Check whether service mix, unbilled extra requests, or delivery costs shifted alongside {metric_a} growth.",
                "Verify definitions and exclusions before inferring any operational cause.",
            ]
            summary = (
                f"Divergence blind spot: {metric_a} shifted {float(round(rel_shift_a, 2)):+.2f}% "
                f"while {metric_b} moved {float(round(abs_shift_b, 2)):+.2f} "
                f"({aligned[0][0]} to {aligned[-1][0]}; 1-period lead-lag hits: {lead_hits}/{lead_opportunities})."
            )
        else:
            status = "no_action"
            hypotheses = []
            summary = (
                f"No adverse divergence detected between {metric_a} ({float(round(rel_shift_a, 2)):+.2f}%) "
                f"and {metric_b} ({float(round(abs_shift_b, 2)):+.2f})."
            )

        return {
            **base,
            "status": status,
            "rel_shift_a_pct": float(round(rel_shift_a, 2)),
            "abs_shift_b": float(round(abs_shift_b, 4)),
            "lead_lag_hits": lead_hits,
            "lead_lag_opportunities": lead_opportunities,
            "hypotheses": hypotheses,
            "summary": summary,
        }


def assert_methodology_data_free(payload: object) -> None:
    """Enforce CP-AI-002: shared methodology recipes must contain zero client identifiers, dates, or dollar amounts."""
    text = json.dumps(payload, sort_keys=True)
    match = _CLIENT_DATA_LEAK.search(text)
    if match:
        raise ValueError(
            "CP-AI-002 refusal: shared methodology recipe contains potential client-specific data "
            f"(matched restricted pattern class); strip all client identifiers, dates, and amounts."
        )


class CalibrationLedger:
    """Loop B: Permanent, always-on append-only Calibration Ledger per organization/engagement."""

    def __init__(self, db_path: Path | str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.executescript(SCHEMA)
            conn.commit()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def state_digest(self) -> str:
        """Deterministic SHA-256 fingerprint of all immutable ledger evidence (excludes wall-clock timestamps)."""
        with closing(self._connect()) as conn:
            snapshot = {
                "signals": [
                    dict(r) for r in conn.execute(
                        "SELECT signal_id, scope, detector, metric, emitted_at_period, target_period, "
                        "status, predicted_value, interval_low, interval_high, provisional, "
                        "backtest_mae, backtest_mape, band_status, config_version, engine_version, digest "
                        "FROM signals ORDER BY signal_id"
                    ).fetchall()
                ],
                "calibrations": [
                    dict(r) for r in conn.execute(
                        "SELECT calibration_key, signal_id, scope, metric, target_period, predicted_value, "
                        "actual_value, abs_error, pct_error, within_interval, direction_hit, "
                        "verified_source_ref, digest FROM calibrations ORDER BY calibration_key"
                    ).fetchall()
                ],
                "triage": [
                    dict(r) for r in conn.execute(
                        "SELECT triage_key, signal_id, detector, tag, note, digest "
                        "FROM triage_feedback ORDER BY triage_key"
                    ).fetchall()
                ],
                "proposals": [
                    dict(r) for r in conn.execute(
                        "SELECT proposal_id, scope, proposal_kind, detector, title, rationale, "
                        "recommended_change_json, backtest_proof_json, data_free_verified, digest "
                        "FROM proposals ORDER BY proposal_id"
                    ).fetchall()
                ],
                "decisions": [
                    dict(r) for r in conn.execute(
                        "SELECT proposal_id, decision, decided_by, actor_type, promoted_version, rationale, digest "
                        "FROM proposal_decisions ORDER BY id"
                    ).fetchall()
                ],
            }
        return _digest(snapshot)

    def record_signal(self, signal: dict[str, object]) -> tuple[str, bool]:
        """Idempotently store an emitted Loop A signal. Returns (signal_id, inserted_new)."""
        key_body = {
            "scope": signal["scope"],
            "detector": signal["detector"],
            "metric": signal["metric"],
            "emitted_at_period": signal["emitted_at_period"],
            "target_period": signal["target_period"],
            "config_version": signal["config_version"],
            "engine_version": signal["engine_version"],
        }
        sig_id = f"SIG-{_digest(key_body)[:12].upper()}"
        evidence = json.dumps(signal, sort_keys=True, default=str)
        sig_digest = _digest({"signal_id": sig_id, "evidence": evidence})
        with closing(self._connect()) as conn:
            existing = conn.execute("SELECT signal_id FROM signals WHERE signal_id = ?", (sig_id,)).fetchone()
            if existing:
                return sig_id, False
            conn.execute(
                """INSERT INTO signals (
                    signal_id, recorded_at, scope, detector, metric, emitted_at_period, target_period,
                    status, predicted_value, interval_low, interval_high, provisional,
                    backtest_mae, backtest_mape, band_status, config_version, engine_version,
                    evidence_json, digest
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    sig_id,
                    _now(),
                    str(signal["scope"]),
                    str(signal["detector"]),
                    str(signal["metric"]),
                    str(signal["emitted_at_period"]),
                    str(signal["target_period"]),
                    str(signal["status"]),
                    signal.get("predicted_value"),
                    signal.get("interval_low"),
                    signal.get("interval_high"),
                    1 if signal.get("provisional") else 0,
                    signal.get("backtest_mae"),
                    signal.get("backtest_mape"),
                    str(signal.get("band_status") or "Not established"),
                    str(signal["config_version"]),
                    str(signal["engine_version"]),
                    evidence,
                    sig_digest,
                ),
            )
            conn.commit()
        return sig_id, True

    def record_verified_actual(
        self,
        *,
        scope: str,
        metric: str,
        target_period: str,
        actual_value: float | int | Decimal,
        verified_source_ref: str,
    ) -> list[dict[str, object]]:
        """Always-on calibration: immediately grade all matching prior signals against a newly verified actual."""
        actual_d = _finite_decimal(actual_value, "actual_value")
        if not verified_source_ref or not verified_source_ref.strip():
            raise ValueError("verified_source_ref is required to trace the actual observation to Tier 1")
        graded: list[dict[str, object]] = []
        with closing(self._connect()) as conn:
            matching = conn.execute(
                """SELECT * FROM signals
                   WHERE scope = ? AND metric = ? AND target_period = ? AND predicted_value IS NOT NULL
                   ORDER BY signal_id""",
                (scope, metric, target_period),
            ).fetchall()
            for row in matching:
                cal_key = f"CAL-{_digest({'signal_id': row['signal_id'], 'target_period': target_period, 'ref': verified_source_ref})[:12].upper()}"
                if conn.execute("SELECT 1 FROM calibrations WHERE calibration_key = ?", (cal_key,)).fetchone():
                    continue
                pred_d = Decimal(str(row["predicted_value"]))
                ev = json.loads(row["evidence_json"])
                prev_val = ev.get("latest_verified_value")
                with localcontext() as ctx:
                    ctx.prec = 28
                    abs_err = abs(actual_d - pred_d)
                    pct_err = (abs_err / abs(actual_d) * Decimal(100)) if actual_d != 0 else None
                    within = None
                    if row["interval_low"] is not None and row["interval_high"] is not None:
                        within = 1 if (Decimal(str(row["interval_low"])) <= actual_d <= Decimal(str(row["interval_high"]))) else 0
                    dir_hit = None
                    if prev_val is not None:
                        prev_d = Decimal(str(prev_val))
                        pred_delta = pred_d - prev_d
                        act_delta = actual_d - prev_d
                        if pred_delta == 0 and act_delta == 0:
                            dir_hit = 1
                        else:
                            dir_hit = 1 if (pred_delta * act_delta > 0) else 0
                cal_payload = {
                    "calibration_key": cal_key,
                    "signal_id": row["signal_id"],
                    "actual_value": float(round(actual_d, 4)),
                    "abs_error": float(round(abs_err, 4)),
                    "pct_error": float(round(pct_err, 2)) if pct_err is not None else None,
                    "within_interval": within,
                    "direction_hit": dir_hit,
                    "verified_source_ref": verified_source_ref,
                }
                cal_digest = _digest(cal_payload)
                conn.execute(
                    """INSERT INTO calibrations (
                        calibration_key, signal_id, recorded_at, scope, metric, target_period,
                        predicted_value, actual_value, abs_error, pct_error,
                        within_interval, direction_hit, verified_source_ref, digest
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        cal_key,
                        row["signal_id"],
                        _now(),
                        scope,
                        metric,
                        target_period,
                        row["predicted_value"],
                        cal_payload["actual_value"],
                        cal_payload["abs_error"],
                        cal_payload["pct_error"],
                        within,
                        dir_hit,
                        verified_source_ref,
                        cal_digest,
                    ),
                )
                graded.append({**cal_payload, "digest": cal_digest})
            conn.commit()
        return graded

    def record_triage(self, *, signal_id: str, tag: str, note: str) -> tuple[str, bool]:
        """Record structured analyst usefulness feedback by signal & detector (never per person)."""
        if tag not in TRIAGE_TAGS:
            raise ValueError(f"tag must be one of {sorted(TRIAGE_TAGS)}")
        if not note or not note.strip():
            raise ValueError("note is required for analyst triage auditability")
        with closing(self._connect()) as conn:
            sig = conn.execute("SELECT detector FROM signals WHERE signal_id = ?", (signal_id,)).fetchone()
            if not sig:
                raise ValueError(f"unknown signal_id: {signal_id}")
            triage_key = f"TRG-{_digest({'signal_id': signal_id, 'tag': tag, 'note': note.strip()})[:12].upper()}"
            if conn.execute("SELECT 1 FROM triage_feedback WHERE triage_key = ?", (triage_key,)).fetchone():
                return triage_key, False
            tr_digest = _digest({"triage_key": triage_key, "signal_id": signal_id, "tag": tag, "note": note.strip()})
            conn.execute(
                """INSERT INTO triage_feedback (triage_key, signal_id, recorded_at, detector, tag, note, digest)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (triage_key, signal_id, _now(), sig["detector"], tag, note.strip(), tr_digest),
            )
            conn.commit()
        return triage_key, True

    def generate_proposals(self, *, scope: str, config: GuardrailConfig) -> list[dict[str, object]]:
        """Generate governed, backtest-backed improvement proposals (always pending human approval)."""
        created: list[dict[str, object]] = []
        with closing(self._connect()) as conn:
            # 1. Per-client guardrail tuning proposal when false alarms or calibration misses accumulate.
            false_alarms = conn.execute(
                """SELECT s.detector, COUNT(*) AS n
                   FROM triage_feedback t JOIN signals s ON s.signal_id = t.signal_id
                   WHERE s.scope = ? AND t.tag = 'false_alarm'
                   GROUP BY s.detector""",
                (scope,),
            ).fetchall()
            cal_stats = conn.execute(
                """SELECT s.detector, COUNT(*) AS n, AVG(c.pct_error) AS avg_pct_err,
                          AVG(c.within_interval) AS coverage_rate
                   FROM calibrations c JOIN signals s ON s.signal_id = c.signal_id
                   WHERE c.scope = ?
                   GROUP BY s.detector""",
                (scope,),
            ).fetchall()
            cal_by_detector = {r["detector"]: dict(r) for r in cal_stats}

            for row in false_alarms:
                detector, n_false = row["detector"], row["n"]
                if n_false >= 2:
                    change = {
                        "target_config_version": config.config_version,
                        "suggested_next_version": f"{config.config_version}-calibrated",
                        "suggested_lookback_window": config.lookback_window + 1,
                        "suggested_damping": float(max(Decimal("0.65"), Decimal(str(config.damping)) - Decimal("0.10"))),
                    }
                    proof = {
                        "false_alarm_count": n_false,
                        "calibration_stats": cal_by_detector.get(detector, {}),
                        "human_approval_required": True,
                    }
                    prop = self._insert_proposal(
                        conn,
                        scope=scope,
                        proposal_kind="client_guardrail_update",
                        detector=detector,
                        title=f"Tighten {detector} guardrails after {n_false} false alarms",
                        rationale="Observed false alarms suggest stronger damping or a wider lookback window.",
                        recommended_change=change,
                        backtest_proof=proof,
                        data_free=False,
                    )
                    if prop:
                        created.append(prop)

            for detector, stats in cal_by_detector.items():
                avg_err = stats.get("avg_pct_err")
                if avg_err is not None and Decimal(str(avg_err)) > Decimal(str(config.max_forecast_error_pct)):
                    change = {
                        "target_config_version": config.config_version,
                        "suggested_next_version": f"{config.config_version}-widened",
                        "suggested_max_forecast_error_pct": float(config.max_forecast_error_pct),
                        "suggested_action": "Review seasonality or tighten damping before re-enabling trajectory warnings",
                    }
                    prop = self._insert_proposal(
                        conn,
                        scope=scope,
                        proposal_kind="client_guardrail_update",
                        detector=detector,
                        title=f"Recalibrate {detector}: observed error ({avg_err:.2f}%) exceeded ceiling",
                        rationale="Always-on Calibration Ledger detected forecast error above the configured ceiling.",
                        recommended_change=change,
                        backtest_proof=stats,
                        data_free=False,
                    )
                    if prop:
                        created.append(prop)

            # 2. Data-free Methodology Template recipe proposal (CP-AI-002 safe) when actionable blind spots or accurate hits occur.
            actionable = conn.execute(
                """SELECT s.detector, COUNT(*) AS n
                   FROM triage_feedback t JOIN signals s ON s.signal_id = t.signal_id
                   WHERE s.scope = ? AND t.tag = 'actionable_blind_spot'
                   GROUP BY s.detector""",
                (scope,),
            ).fetchall()
            for row in actionable:
                detector, n_act = row["detector"], row["n"]
                recipe = {
                    "target_capability": "TL-CON-007",
                    "signal_pattern": detector,
                    "recipe": (
                        "Pair revenue growth trend with fully-loaded direct-cost margin and monitor "
                        "cross-metric divergence across aligned periods before recommending expansion."
                    ),
                    "contains_client_data": False,
                }
                proof = {"verified_actionable_count": n_act, "data_free_screen": "passed"}
                assert_methodology_data_free({"recipe": recipe, "proof": proof})
                prop = self._insert_proposal(
                    conn,
                    scope="SHARED-METHOD-CANDIDATE",
                    proposal_kind="methodology_recipe",
                    detector=detector,
                    title=f"Promote data-free {detector} check to TL-CON-007 methodology library",
                    rationale="Verified actionable blind-spot pattern stripped of all client names, dates, and amounts.",
                    recommended_change=recipe,
                    backtest_proof=proof,
                    data_free=True,
                )
                if prop:
                    created.append(prop)
            conn.commit()
        return created

    def _insert_proposal(
        self,
        conn: sqlite3.Connection,
        *,
        scope: str,
        proposal_kind: str,
        detector: str,
        title: str,
        rationale: str,
        recommended_change: dict[str, object],
        backtest_proof: dict[str, object],
        data_free: bool,
    ) -> dict[str, object] | None:
        if data_free:
            assert_methodology_data_free({
                "title": title,
                "rationale": rationale,
                "recommended_change": recommended_change,
                "backtest_proof": backtest_proof,
            })
        change_json = json.dumps(recommended_change, sort_keys=True)
        proof_json = json.dumps(backtest_proof, sort_keys=True)
        prop_id = f"PROP-{_digest({'scope': scope, 'kind': proposal_kind, 'detector': detector, 'title': title, 'change': change_json})[:12].upper()}"
        if conn.execute("SELECT 1 FROM proposals WHERE proposal_id = ?", (prop_id,)).fetchone():
            return None
        prop_digest = _digest({"proposal_id": prop_id, "change": change_json, "proof": proof_json})
        conn.execute(
            """INSERT INTO proposals (
                proposal_id, created_at, scope, proposal_kind, detector, title, rationale,
                recommended_change_json, backtest_proof_json, data_free_verified, digest
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                prop_id, _now(), scope, proposal_kind, detector, title, rationale,
                change_json, proof_json, 1 if data_free else 0, prop_digest,
            ),
        )
        return {
            "proposal_id": prop_id,
            "scope": scope,
            "proposal_kind": proposal_kind,
            "detector": detector,
            "title": title,
            "status": "pending_human_approval",
            "data_free_verified": data_free,
            "digest": prop_digest,
        }

    def decide_proposal(
        self,
        *,
        proposal_id: str,
        decision: str,
        decided_by: str,
        rationale: str,
        actor_type: str = "human",
        promoted_version: str | None = None,
    ) -> dict[str, object]:
        """Enforce CP-PUB-001: only a named human reviewer may approve or reject rule/methodology promotions."""
        if actor_type != "human":
            raise PermissionError(
                "CP-PUB-001 refusal: runtime AI agents cannot approve or promote rule, model, or methodology updates."
            )
        if decision not in ("approved", "rejected"):
            raise ValueError("decision must be 'approved' or 'rejected'")
        if not decided_by or not decided_by.strip() or not rationale or not rationale.strip():
            raise ValueError("decided_by and rationale are required")
        with closing(self._connect()) as conn:
            prop = conn.execute("SELECT * FROM proposals WHERE proposal_id = ?", (proposal_id,)).fetchone()
            if not prop:
                raise ValueError(f"unknown proposal_id: {proposal_id}")
            if decision == "approved" and prop["proposal_kind"] == "methodology_recipe":
                assert_methodology_data_free({
                    "title": prop["title"],
                    "rationale": prop["rationale"],
                    "recommended_change": json.loads(prop["recommended_change_json"]),
                })
            dec_payload = {
                "proposal_id": proposal_id,
                "decision": decision,
                "decided_by": decided_by.strip(),
                "actor_type": "human",
                "promoted_version": promoted_version,
                "rationale": rationale.strip(),
            }
            dec_digest = _digest(dec_payload)
            conn.execute(
                """INSERT INTO proposal_decisions (
                    proposal_id, decided_at, decision, decided_by, actor_type,
                    promoted_version, rationale, digest
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    proposal_id, _now(), decision, decided_by.strip(), "human",
                    promoted_version, rationale.strip(), dec_digest,
                ),
            )
            conn.commit()
        return {**dec_payload, "digest": dec_digest}

    def summary(self, *, scope: str | None = None) -> dict[str, object]:
        """Read-only summary of signals, always-on calibration accuracy, triage counts, and proposals."""
        with closing(self._connect()) as conn:
            where = "WHERE scope = ?" if scope else ""
            params = (scope,) if scope else ()
            signals = [
                {**dict(r), "provisional": bool(r["provisional"]), "evidence": json.loads(r["evidence_json"])}
                for r in conn.execute(f"SELECT * FROM signals {where} ORDER BY id", params).fetchall()
            ]
            calibrations = [
                dict(r) for r in conn.execute(f"SELECT * FROM calibrations {where} ORDER BY id", params).fetchall()
            ]
            if scope:
                triage = [
                    dict(r) for r in conn.execute(
                        "SELECT t.* FROM triage_feedback t JOIN signals s ON s.signal_id = t.signal_id "
                        "WHERE s.scope = ? ORDER BY t.id",
                        (scope,),
                    ).fetchall()
                ]
                proposals_raw = conn.execute(
                    "SELECT * FROM proposals WHERE scope = ? OR scope = 'SHARED-METHOD-CANDIDATE' ORDER BY id",
                    (scope,),
                ).fetchall()
            else:
                triage = [dict(r) for r in conn.execute("SELECT * FROM triage_feedback ORDER BY id").fetchall()]
                proposals_raw = conn.execute("SELECT * FROM proposals ORDER BY id").fetchall()

            proposals = []
            for p in proposals_raw:
                latest_dec = conn.execute(
                    "SELECT * FROM proposal_decisions WHERE proposal_id = ? ORDER BY id DESC LIMIT 1",
                    (p["proposal_id"],),
                ).fetchone()
                proposals.append({
                    **dict(p),
                    "recommended_change": json.loads(p["recommended_change_json"]),
                    "backtest_proof": json.loads(p["backtest_proof_json"]),
                    "data_free_verified": bool(p["data_free_verified"]),
                    "status": latest_dec["decision"] if latest_dec else "pending_human_approval",
                    "latest_decision": dict(latest_dec) if latest_dec else None,
                })

            runs = [
                {**dict(r), "backtests": json.loads(r["backtests_json"])}
                for r in conn.execute("SELECT * FROM learning_runs ORDER BY id DESC LIMIT 10").fetchall()
            ]

        pct_errors = [c["pct_error"] for c in calibrations if c["pct_error"] is not None]
        abs_errors = [c["abs_error"] for c in calibrations if c["abs_error"] is not None]
        intervals = [c["within_interval"] for c in calibrations if c["within_interval"] is not None]
        directions = [c["direction_hit"] for c in calibrations if c["direction_hit"] is not None]

        return {
            "engine_version": ENGINE_VERSION,
            "scope": scope or "ALL",
            "counts": {
                "signals": len(signals),
                "calibrations": len(calibrations),
                "triage_entries": len(triage),
                "proposals": len(proposals),
                "pending_proposals": sum(p["status"] == "pending_human_approval" for p in proposals),
            },
            "calibration_metrics": {
                "mean_abs_error": round(sum(abs_errors) / len(abs_errors), 4) if abs_errors else None,
                "mean_pct_error": round(sum(pct_errors) / len(pct_errors), 2) if pct_errors else None,
                "interval_coverage_pct": round(100.0 * sum(intervals) / len(intervals), 1) if intervals else None,
                "direction_hit_pct": round(100.0 * sum(directions) / len(directions), 1) if directions else None,
            },
            "signals": signals,
            "calibrations": calibrations,
            "triage": triage,
            "proposals": proposals,
            "runs": runs,
            "state_digest": self.state_digest(),
        }

    # ------------------------------------------------------------------
    # Phase 5 (TCLE Module 3): Structured User Feedback (zero free text)
    # ------------------------------------------------------------------

    def record_structured_feedback(
        self,
        *,
        scope: str,
        target_type: str,
        target_id: str,
        submitted_role: str,
        understandable: bool | None = None,
        relevant: bool | None = None,
        actionable: bool | None = None,
        evidence_sufficient: bool | None = None,
        unanswered_question_cat: str = "none",
        mistake_flagged: bool = False,
        clarification_needed: bool = False,
        extra_fields: dict[str, object] | None = None,
    ) -> dict[str, object]:
        """Record structured 7-field user feedback with zero unrestricted free text (Module 3)."""
        if extra_fields:
            raise ValueError(
                f"Structured feedback rejects unrestricted or unknown fields ({', '.join(sorted(extra_fields))}); "
                "only the 7 approved structured boolean/enum fields are permitted."
            )
        if target_type not in FEEDBACK_TARGET_TYPES:
            raise ValueError(f"target_type must be one of {sorted(FEEDBACK_TARGET_TYPES)}")
        if unanswered_question_cat not in UNANSWERED_QUESTION_CATS:
            raise ValueError(f"unanswered_question_cat must be one of {sorted(UNANSWERED_QUESTION_CATS)}")
        if not scope or not target_id or not submitted_role:
            raise ValueError("scope, target_id, and submitted_role are required")
        for label, val in (
            ("understandable", understandable), ("relevant", relevant),
            ("actionable", actionable), ("evidence_sufficient", evidence_sufficient),
        ):
            if val is not None and not isinstance(val, bool):
                raise ValueError(f"{label} must be True, False, or None")
        if not isinstance(mistake_flagged, bool) or not isinstance(clarification_needed, bool):
            raise ValueError("mistake_flagged and clarification_needed must be booleans")

        recorded_at = _now()
        payload = {
            "scope": scope, "target_type": target_type, "target_id": target_id,
            "understandable": None if understandable is None else int(understandable),
            "relevant": None if relevant is None else int(relevant),
            "actionable": None if actionable is None else int(actionable),
            "evidence_sufficient": None if evidence_sufficient is None else int(evidence_sufficient),
            "unanswered_question_cat": unanswered_question_cat,
            "mistake_flagged": int(mistake_flagged),
            "clarification_needed": int(clarification_needed),
            "submitted_role": submitted_role,
            "recorded_at": recorded_at,
        }
        digest = _digest(payload)
        fb_id = f"FBK-{digest[:12].upper()}"
        with closing(self._connect()) as conn:
            conn.execute(
                """INSERT INTO structured_feedback (
                    feedback_id, recorded_at, scope, target_type, target_id,
                    understandable, relevant, actionable, evidence_sufficient,
                    unanswered_question_cat, mistake_flagged, clarification_needed,
                    submitted_role, digest
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    fb_id, recorded_at, scope, target_type, target_id,
                    payload["understandable"], payload["relevant"],
                    payload["actionable"], payload["evidence_sufficient"],
                    unanswered_question_cat, payload["mistake_flagged"],
                    payload["clarification_needed"], submitted_role, digest,
                ),
            )
            conn.commit()
        return {"feedback_id": fb_id, **payload, "digest": digest}

    def list_structured_feedback(self, *, scope: str | None = None) -> list[dict[str, object]]:
        with closing(self._connect()) as conn:
            if scope:
                rows = conn.execute(
                    "SELECT * FROM structured_feedback WHERE scope = ? ORDER BY id", (scope,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM structured_feedback ORDER BY id").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            for k in ("understandable", "relevant", "actionable", "evidence_sufficient"):
                d[k] = None if d[k] is None else bool(d[k])
            d["mistake_flagged"] = bool(d["mistake_flagged"])
            d["clarification_needed"] = bool(d["clarification_needed"])
            out.append(d)
        return out

    # ------------------------------------------------------------------
    # Phase 5 (TCLE Module 4): Analytical Self-Evaluation (10 classes)
    # ------------------------------------------------------------------

    def record_self_evaluation(
        self,
        *,
        scope: str,
        cutoff: str,
        eval_class: str,
        target_ref: str,
        severity: str,
        detected_by: str,
        ground_truth_ref: str | None = None,
    ) -> dict[str, object]:
        """Record one analytical self-evaluation finding against known ground truth where available (Module 4)."""
        if eval_class not in SELF_EVAL_CLASSES:
            raise ValueError(f"eval_class must be one of {sorted(SELF_EVAL_CLASSES)}")
        if severity not in ("low", "medium", "high"):
            raise ValueError("severity must be 'low', 'medium', or 'high'")
        if not scope or not cutoff or not target_ref or not detected_by:
            raise ValueError("scope, cutoff, target_ref, and detected_by are required")
        recorded_at = _now()
        payload = {
            "scope": scope, "cutoff": cutoff, "eval_class": eval_class,
            "target_ref": target_ref, "ground_truth_ref": ground_truth_ref,
            "severity": severity, "detected_by": detected_by, "recorded_at": recorded_at,
        }
        digest = _digest(payload)
        eval_id = f"SEVAL-{digest[:12].upper()}"
        with closing(self._connect()) as conn:
            conn.execute(
                """INSERT INTO self_evaluations (
                    eval_id, recorded_at, scope, cutoff, eval_class,
                    target_ref, ground_truth_ref, severity, detected_by, digest
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    eval_id, recorded_at, scope, cutoff, eval_class,
                    target_ref, ground_truth_ref, severity, detected_by, digest,
                ),
            )
            conn.commit()
        return {"eval_id": eval_id, **payload, "digest": digest}

    def list_self_evaluations(self, *, scope: str | None = None) -> list[dict[str, object]]:
        with closing(self._connect()) as conn:
            if scope:
                rows = conn.execute(
                    "SELECT * FROM self_evaluations WHERE scope = ? ORDER BY id", (scope,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM self_evaluations ORDER BY id").fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Phase 5 (TCLE Module 1 & Org Memory): Investigations & recurrence
    # ------------------------------------------------------------------

    def open_investigation(
        self,
        *,
        scope: str,
        problem_code: str,
        source_ref: str,
        actor: str,
        reason_code: str = "initial_detection",
    ) -> dict[str, object]:
        """Open a tracked investigation; automatically links to any prior closed investigation for the same problem."""
        if not scope or not problem_code or not source_ref or not actor:
            raise ValueError("scope, problem_code, source_ref, and actor are required")
        opened_at = _now()
        with closing(self._connect()) as conn:
            prior = conn.execute(
                """SELECT i.investigation_id FROM investigations i
                   JOIN investigation_events e ON e.investigation_id = i.investigation_id
                   WHERE i.scope = ? AND i.problem_code = ? AND e.status = 'closed'
                   ORDER BY i.id DESC LIMIT 1""",
                (scope, problem_code),
            ).fetchone()
            recurring_of_id = prior["investigation_id"] if prior else None
            payload = {
                "scope": scope, "problem_code": problem_code, "source_ref": source_ref,
                "recurring_of_id": recurring_of_id, "opened_at": opened_at,
            }
            digest = _digest(payload)
            inv_id = f"INV-{digest[:12].upper()}"
            conn.execute(
                """INSERT INTO investigations (
                    investigation_id, opened_at, scope, problem_code, source_ref, recurring_of_id, digest
                ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (inv_id, opened_at, scope, problem_code, source_ref, recurring_of_id, digest),
            )
            initial_status = "returned" if recurring_of_id else "open"
            conn.execute(
                "INSERT INTO investigation_events (investigation_id, status, actor, reason_code, at) VALUES (?, ?, ?, ?, ?)",
                (inv_id, initial_status, actor, reason_code, opened_at),
            )
            conn.commit()
        return {
            "investigation_id": inv_id,
            **payload,
            "status": initial_status,
            "is_recurring": recurring_of_id is not None,
            "digest": digest,
        }

    def update_investigation(self, *, investigation_id: str, status: str, actor: str, reason_code: str) -> dict[str, object]:
        if status not in ("open", "investigating", "closed", "returned"):
            raise ValueError("status must be open, investigating, closed, or returned")
        at = _now()
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM investigations WHERE investigation_id = ?", (investigation_id,)
            ).fetchone()
            if not row:
                raise ValueError(f"unknown investigation_id: {investigation_id}")
            conn.execute(
                "INSERT INTO investigation_events (investigation_id, status, actor, reason_code, at) VALUES (?, ?, ?, ?, ?)",
                (investigation_id, status, actor, reason_code, at),
            )
            conn.commit()
        return {"investigation_id": investigation_id, "status": status, "actor": actor, "reason_code": reason_code, "at": at}

    def list_investigations(self, *, scope: str | None = None) -> list[dict[str, object]]:
        with closing(self._connect()) as conn:
            if scope:
                rows = conn.execute("SELECT * FROM investigations WHERE scope = ? ORDER BY id", (scope,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM investigations ORDER BY id").fetchall()
            out = []
            for r in rows:
                events = [
                    dict(e) for e in conn.execute(
                        "SELECT status, actor, reason_code, at FROM investigation_events "
                        "WHERE investigation_id = ? ORDER BY id",
                        (r["investigation_id"],),
                    ).fetchall()
                ]
                out.append({
                    **dict(r),
                    "is_recurring": r["recurring_of_id"] is not None,
                    "status": events[-1]["status"] if events else "open",
                    "events": events,
                })
        return out

    # ------------------------------------------------------------------
    # Phase 5 (TCLE Module 5): 11-Field / 9-State Governed Improvement
    # ------------------------------------------------------------------

    def create_improvement_proposal(
        self,
        *,
        target_area: str,
        problem_identified: str,
        supporting_evidence: Sequence[str],
        proposed_improvement: str,
        expected_benefit: str,
        unintended_consequences: str,
        affected_capabilities: Sequence[str],
        required_tests: Sequence[str],
        author: str,
        rollback_procedure: str,
        initial_state: str = "detected",
    ) -> dict[str, object]:
        """Create an immutable, client-data-free 11-field methodology improvement proposal (Module 5)."""
        if target_area not in IMPROVEMENT_TARGET_AREAS:
            raise ValueError(f"target_area must be one of {sorted(IMPROVEMENT_TARGET_AREAS)}")
        if initial_state not in ("detected", "investigating", "proposed"):
            raise ValueError("initial_state must be detected, investigating, or proposed (cannot skip review)")
        for label, text in (
            ("problem_identified", problem_identified),
            ("proposed_improvement", proposed_improvement),
            ("expected_benefit", expected_benefit),
            ("unintended_consequences", unintended_consequences),
            ("author", author),
            ("rollback_procedure", rollback_procedure),
        ):
            if not text or not str(text).strip():
                raise ValueError(f"{label} is required")
        if not supporting_evidence or not affected_capabilities or not required_tests:
            raise ValueError("supporting_evidence, affected_capabilities, and required_tests must be non-empty")

        # CP-AI-002: Enforce zero private client data before persisting any institutional improvement proposal.
        assert_methodology_data_free({
            "target_area": target_area,
            "problem_identified": problem_identified,
            "supporting_evidence": list(supporting_evidence),
            "proposed_improvement": proposed_improvement,
            "expected_benefit": expected_benefit,
            "unintended_consequences": unintended_consequences,
            "rollback_procedure": rollback_procedure,
        })

        created_at = _now()
        payload = {
            "target_area": target_area,
            "problem_identified": problem_identified.strip(),
            "supporting_evidence": list(supporting_evidence),
            "proposed_improvement": proposed_improvement.strip(),
            "expected_benefit": expected_benefit.strip(),
            "unintended_consequences": unintended_consequences.strip(),
            "affected_capabilities": list(affected_capabilities),
            "required_tests": list(required_tests),
            "author": author.strip(),
            "rollback_procedure": rollback_procedure.strip(),
            "created_at": created_at,
        }
        digest = _digest(payload)
        prop_id = f"IMP-{digest[:12].upper()}"
        t_digest = _digest({"proposal_id": prop_id, "from": "none", "to": initial_state, "actor": author.strip(), "at": created_at})
        with closing(self._connect()) as conn:
            conn.execute(
                """INSERT INTO improvement_proposals (
                    proposal_id, created_at, target_area, problem_identified, supporting_evidence_json,
                    proposed_improvement, expected_benefit, unintended_consequences,
                    affected_capabilities_json, required_tests_json, author, rollback_procedure,
                    data_free_verified, digest
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)""",
                (
                    prop_id, created_at, target_area, payload["problem_identified"],
                    json.dumps(payload["supporting_evidence"]), payload["proposed_improvement"],
                    payload["expected_benefit"], payload["unintended_consequences"],
                    json.dumps(payload["affected_capabilities"]), json.dumps(payload["required_tests"]),
                    payload["author"], payload["rollback_procedure"], digest,
                ),
            )
            conn.execute(
                """INSERT INTO improvement_transitions (
                    proposal_id, from_state, to_state, actor, actor_type, rationale, version, test_receipt_json, at, digest
                ) VALUES (?, 'none', ?, ?, 'human', 'proposal created', NULL, '{}', ?, ?)""",
                (prop_id, initial_state, payload["author"], created_at, t_digest),
            )
            conn.commit()
        return self.get_improvement_proposal(prop_id)

    def transition_improvement_proposal(
        self,
        *,
        proposal_id: str,
        to_state: str,
        actor: str,
        rationale: str,
        actor_type: str = "human",
        version: str | None = None,
        test_receipt: dict[str, object] | None = None,
    ) -> dict[str, object]:
        """Advance a Module 5 proposal through the governed 9-state workflow with independent review & 3-backtest gates."""
        if to_state not in IMPROVEMENT_STATES:
            raise ValueError(f"unknown state: {to_state}")
        if not actor or not actor.strip() or not rationale or not rationale.strip():
            raise ValueError("actor and rationale are required")
        if to_state in HUMAN_GATED_STATES and actor_type != "human":
            raise PermissionError(
                f"CP-PUB-001 refusal: state '{to_state}' requires explicit human oversight; AI cannot self-approve or release."
            )
        current = self.get_improvement_proposal(proposal_id)
        from_state = current["state"]
        allowed = WORKFLOW_TRANSITIONS.get(from_state, frozenset())
        if to_state not in allowed:
            raise ValueError(f"illegal workflow transition {from_state!r} -> {to_state!r}; allowed: {sorted(allowed)}")

        actor_clean = actor.strip()
        if to_state in ("independent_review", "approved") and actor_clean == current["author"]:
            raise PermissionError("Independent review and approval must be performed by someone other than the author.")

        receipt = dict(test_receipt or {})
        if to_state == "approved":
            if receipt.get("passed") is not True:
                raise ValueError("Cannot approve proposal: regression tests did not pass.")
            if int(receipt.get("backtests_passed", 0)) < 3:
                raise ValueError("Cannot approve proposal: mandatory three-backtest requirement not met.")
            assert_methodology_data_free({
                "problem_identified": current["problem_identified"],
                "proposed_improvement": current["proposed_improvement"],
                "expected_benefit": current["expected_benefit"],
                "rollback_procedure": current["rollback_procedure"],
            })

        if to_state == "controlled_release":
            if not version or not re.fullmatch(r"20\d\d-\d\d-\d\d\.\d+", str(version)):
                raise ValueError("controlled_release requires a version matching YYYY-MM-DD.N")
            assert_methodology_data_free({
                "proposed_improvement": current["proposed_improvement"],
                "rollback_procedure": current["rollback_procedure"],
            })

        at = _now()
        t_payload = {
            "proposal_id": proposal_id, "from_state": from_state, "to_state": to_state,
            "actor": actor_clean, "actor_type": actor_type, "rationale": rationale.strip(),
            "version": version, "test_receipt": receipt, "at": at,
        }
        t_digest = _digest(t_payload)
        with closing(self._connect()) as conn:
            conn.execute(
                """INSERT INTO improvement_transitions (
                    proposal_id, from_state, to_state, actor, actor_type, rationale, version, test_receipt_json, at, digest
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    proposal_id, from_state, to_state, actor_clean, actor_type,
                    rationale.strip(), version, json.dumps(receipt, sort_keys=True), at, t_digest,
                ),
            )
            conn.commit()
        return self.get_improvement_proposal(proposal_id)

    def get_improvement_proposal(self, proposal_id: str) -> dict[str, object]:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM improvement_proposals WHERE proposal_id = ?", (proposal_id,)
            ).fetchone()
            if not row:
                raise ValueError(f"unknown improvement proposal: {proposal_id}")
            transitions = [
                {**dict(t), "test_receipt": json.loads(t["test_receipt_json"])}
                for t in conn.execute(
                    "SELECT * FROM improvement_transitions WHERE proposal_id = ? ORDER BY id", (proposal_id,)
                ).fetchall()
            ]
        reviewer = next((t["actor"] for t in reversed(transitions) if t["to_state"] in ("independent_review", "approved")), None)
        version = next((t["version"] for t in reversed(transitions) if t["version"]), None)
        return {
            "proposal_id": row["proposal_id"],
            "created_at": row["created_at"],
            "target_area": row["target_area"],
            "problem_identified": row["problem_identified"],
            "supporting_evidence": json.loads(row["supporting_evidence_json"]),
            "proposed_improvement": row["proposed_improvement"],
            "expected_benefit": row["expected_benefit"],
            "unintended_consequences": row["unintended_consequences"],
            "affected_capabilities": json.loads(row["affected_capabilities_json"]),
            "required_tests": json.loads(row["required_tests_json"]),
            "author": row["author"],
            "reviewer": reviewer,
            "state": transitions[-1]["to_state"] if transitions else "detected",
            "version": version,
            "rollback_procedure": row["rollback_procedure"],
            "data_free_verified": bool(row["data_free_verified"]),
            "transitions": transitions,
            "digest": row["digest"],
        }

    def list_improvement_proposals(self, *, state: str | None = None) -> list[dict[str, object]]:
        with closing(self._connect()) as conn:
            ids = [r[0] for r in conn.execute("SELECT proposal_id FROM improvement_proposals ORDER BY id").fetchall()]
        items = [self.get_improvement_proposal(pid) for pid in ids]
        if state:
            return [i for i in items if i["state"] == state]
        return items


def detect_variability_shift(
    series: Sequence[tuple[str, object]],
    *,
    scope: str,
    metric: str,
    min_window: int = 3,
    ratio_threshold: Decimal = Decimal("1.75"),
) -> dict[str, object]:
    """Deterministic Module 1 detector for changes in variability (sample std-dev ratio) without treating unknown as zero."""
    clean: list[tuple[str, Decimal]] = []
    skipped = 0
    for period, raw in series:
        if not _is_valid_number(raw):
            skipped += 1
            continue
        clean.append((str(period), _finite_decimal(raw, f"{metric}@{period}")))
    if len(clean) < min_window * 2:
        return {
            "scope": scope, "metric": metric, "detector": "variability_shift",
            "status": "insufficient_history", "observed_points": len(clean),
            "skipped_missing": skipped, "ratio": None,
            "note": f"Need at least {min_window * 2} verified observations to compare prior vs recent variability.",
        }

    def _sample_sd(vals: list[Decimal]) -> Decimal:
        n = Decimal(len(vals))
        mean = sum(vals) / n
        var = sum((v - mean) ** 2 for v in vals) / (n - Decimal(1))
        return var.sqrt() if var > 0 else Decimal("0")

    prior_vals = [v for _, v in clean[-min_window * 2:-min_window]]
    recent_vals = [v for _, v in clean[-min_window:]]
    prior_sd = _sample_sd(prior_vals)
    recent_sd = _sample_sd(recent_vals)
    if prior_sd == 0:
        status = "variability_emerged_from_flat" if recent_sd > 0 else "stable"
        ratio = None
    else:
        ratio = (recent_sd / prior_sd).quantize(Decimal("0.01"))
        if ratio >= ratio_threshold:
            status = "variability_increased"
        elif ratio <= (Decimal("1") / ratio_threshold).quantize(Decimal("0.01")):
            status = "variability_decreased"
        else:
            status = "stable"
    return {
        "scope": scope,
        "metric": metric,
        "detector": "variability_shift",
        "status": status,
        "prior_sd": float(prior_sd.quantize(Decimal("0.0001"))),
        "recent_sd": float(recent_sd.quantize(Decimal("0.0001"))),
        "ratio": float(ratio) if ratio is not None else None,
        "observed_points": len(clean),
        "skipped_missing": skipped,
        "hypothesis_note": "Observation only: a change in variability warrants investigation; cause is not established.",
    }


class ConversationalMemory:
    """Memory Layer A: temporary, local, session-scoped authorized context (auto-expires; zero unrestricted free text)."""

    ALLOWED_KEYS = frozenset({"selected_findings", "selected_recommendations", "open_question_codes", "explanation_versions"})

    def __init__(self, *, ttl_seconds: int = 1800) -> None:
        self.ttl_seconds = ttl_seconds
        self._sessions: dict[str, dict[str, object]] = {}

    def _purge_expired(self, now_ts: float | None = None) -> None:
        now_val = time.monotonic() if now_ts is None else now_ts
        expired = [sid for sid, rec in self._sessions.items() if now_val - rec["touched_at"] > self.ttl_seconds]
        for sid in expired:
            del self._sessions[sid]

    def update(
        self,
        *,
        session_id: str,
        user_id: str,
        organization: str,
        engagement_id: str,
        context: dict[str, Sequence[str]],
        now_ts: float | None = None,
    ) -> dict[str, object]:
        self._purge_expired(now_ts)
        extra = set(context) - self.ALLOWED_KEYS
        if extra:
            raise ValueError(f"ConversationalMemory rejects disallowed keys: {sorted(extra)}")
        now_val = time.monotonic() if now_ts is None else now_ts
        existing = self._sessions.get(session_id)
        if existing and (
            existing["user_id"] != user_id
            or existing["organization"] != organization
            or existing["engagement_id"] != engagement_id
        ):
            raise PermissionError("Session context cannot cross user, organization, or engagement boundaries.")
        data = dict(existing["context"]) if existing else {k: [] for k in sorted(self.ALLOWED_KEYS)}
        for k, vals in context.items():
            data[k] = [str(v) for v in vals][:50]
        rec = {
            "session_id": session_id,
            "user_id": user_id,
            "organization": organization,
            "engagement_id": engagement_id,
            "context": data,
            "touched_at": now_val,
        }
        self._sessions[session_id] = rec
        return {"session_id": session_id, "engagement_id": engagement_id, "context": data}

    def get(
        self,
        *,
        session_id: str,
        user_id: str,
        organization: str,
        engagement_id: str,
        now_ts: float | None = None,
    ) -> dict[str, object] | None:
        self._purge_expired(now_ts)
        rec = self._sessions.get(session_id)
        if rec is None:
            return None
        if rec["user_id"] != user_id or rec["organization"] != organization or rec["engagement_id"] != engagement_id:
            raise PermissionError("Cross-session or cross-engagement access to conversational memory is forbidden.")
        return {"session_id": session_id, "engagement_id": engagement_id, "context": dict(rec["context"])}

    def clear_session(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)


# ---------------------------------------------------------------------------
# ThroughLine Intelligence Scorecard — Proposed / Inactive Definition Catalog
# Per founder decision (2026-12-29): all 14 KPIs remain PROPOSED & INACTIVE
# until customer discovery interviews confirm buyer-validated priorities.
# ---------------------------------------------------------------------------

INTELLIGENCE_SCORECARD_CATALOG: tuple[dict[str, str], ...] = (
    {
        "id": "SC-01", "name": "Blind spot detection rate", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Measure how often ThroughLine surfaces real operational/risk issues not previously flagged by client.",
        "formula": "verified_novel_findings / (verified_novel_findings + confirmed_missed_risks)",
        "numerator": "Verified novel findings and predictive early warnings",
        "denominator": "Total verified novel issues plus confirmed missed risks",
        "eligible_records": "Verified Stage 3/5 findings with independent ground truth or post-cutoff confirmation",
        "data_source": "calibration.sqlite (signals, self_evaluations)",
        "review_frequency": "Monthly",
        "minimum_evidence": "At least 5 verified cases with independent ground truth",
        "missing_data_treatment": "Report Unknown when independent ground truth is absent; never treat unknown as 0",
        "limitations": "Cannot measure unknown unknowns that never surface in verified records",
        "verification_method": "Replay against known-answer benchmark fixtures (TL-ANL-005)",
    },
    {
        "id": "SC-02", "name": "False alarm rate", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Track signal noise so analysts and clients are not fatigued by invalid alerts.",
        "formula": "false_alarm_signals / total_triaged_signals",
        "numerator": "Signals triaged or confirmed as false_alarm",
        "denominator": "Total triaged deterministic alerts and predictive signals",
        "eligible_records": "Triaged alerts and predictive signals",
        "data_source": "calibration.sqlite (signals, triage_feedback, self_evaluations)",
        "review_frequency": "Monthly",
        "minimum_evidence": "At least 5 triaged signals",
        "missing_data_treatment": "Untriaged signals excluded from denominator and counted separately",
        "limitations": "Depends on timely, consistent analyst triage",
        "verification_method": "Reconcile triage audit log counts against signal IDs",
    },
    {
        "id": "SC-03", "name": "Missed risk rate", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Quantify known risks that materialized without prior ThroughLine detection.",
        "formula": "confirmed_missed_risks / (detected_materialized_risks + confirmed_missed_risks)",
        "numerator": "Confirmed missed_risk self-evaluation records",
        "denominator": "Total materialized risks within authorized scope (detected + missed)",
        "eligible_records": "Post-cutoff verified adverse events within engagement scope",
        "data_source": "calibration.sqlite (self_evaluations, signals)",
        "review_frequency": "Quarterly",
        "minimum_evidence": "At least 1 verified post-cutoff review cycle",
        "missing_data_treatment": "Report Unknown if post-cutoff records have not arrived",
        "limitations": "Covers only risks observable in authorized source data",
        "verification_method": "Reconcile against post-cutoff verified ledger and incident records",
    },
    {
        "id": "SC-04", "name": "Recommendation acceptance rate", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Gauge decision usefulness of independently reviewed recommendations.",
        "formula": "accepted_recommendations / decided_recommendations",
        "numerator": "Recommendations accepted or accepted with suggestions",
        "denominator": "Reviewed recommendations with a recorded client decision (excluding pending and info requests)",
        "eligible_records": "Reviewed REC-* records with recorded decisions",
        "data_source": "reports.sqlite (rec_records, rec_decisions)",
        "review_frequency": "Monthly",
        "minimum_evidence": "At least 3 decided recommendations",
        "missing_data_treatment": "Pending responses excluded from denominator and reported separately",
        "limitations": "Acceptance reflects client choice, not analytical proof of effectiveness",
        "verification_method": "Reconcile against append-only rec_decisions table",
    },
    {
        "id": "SC-05", "name": "Recommendation implementation rate", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Distinguish advice accepted on paper from actions actually executed.",
        "formula": "implemented_recommendations / accepted_recommendations",
        "numerator": "Accepted recommendations with latest implementation status = implemented",
        "denominator": "Total accepted recommendations past planned start",
        "eligible_records": "Accepted REC-* records tracked in TL-CON-003",
        "data_source": "reports.sqlite (rec_decisions, rec_implementations)",
        "review_frequency": "Monthly",
        "minimum_evidence": "At least 3 accepted recommendations",
        "missing_data_treatment": "Missing status remains Unknown, never counted as not implemented",
        "limitations": "Client controls execution; non-implementation does not imply poor advice",
        "verification_method": "Audit rec_implementations append-only log",
    },
    {
        "id": "SC-06", "name": "Expected outcome achievement rate", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Measure how often implemented recommendations met their stated hypothesis.",
        "formula": "implemented_outcomes_met / implemented_outcomes_with_verified_actuals",
        "numerator": "Implemented recommendations where expected_result = Met",
        "denominator": "Implemented recommendations with verified post-review-date actuals",
        "eligible_records": "Implemented REC-* with quantitative hypothesis and verified actual",
        "data_source": "reports.sqlite (outcome_evaluations)",
        "review_frequency": "Quarterly",
        "minimum_evidence": "At least 3 evaluated outcomes",
        "missing_data_treatment": "Missing actual cutoffs remain Unknown and excluded from denominator",
        "limitations": "Before-and-after comparison alone cannot establish causation",
        "verification_method": "Replay deterministic comparison in outcomes.py",
    },
    {
        "id": "SC-07", "name": "Analyst correction rate", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Detect recurring process or analytical errors caught in review or post-release (never ranks individuals).",
        "formula": "versions_requiring_correction / total_reviewed_versions",
        "numerator": "Report or recommendation versions requiring COR-* correction or review changes",
        "denominator": "Total reviewed report and recommendation versions",
        "eligible_records": "Submitted versions in reports.sqlite",
        "data_source": "reports.sqlite (transitions, corrections, rec_reviews)",
        "review_frequency": "Monthly",
        "minimum_evidence": "At least 5 reviewed versions",
        "missing_data_treatment": "Unreviewed drafts excluded",
        "limitations": "Measures process quality only; never evaluates or ranks individual employees (CP-DEC-001)",
        "verification_method": "Reconcile against corrections and transitions tables",
    },
    {
        "id": "SC-08", "name": "Evidence verification failure rate", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Track how often findings fail independent replay (Verify this finding).",
        "formula": "verification_failures / total_findings_verified",
        "numerator": "Findings failing deterministic replay or source reconciliation",
        "denominator": "Total findings checked by TL-ANL-004",
        "eligible_records": "All Stage 4 verification checks",
        "data_source": "verification.py / calibration.sqlite (self_evaluations)",
        "review_frequency": "Monthly",
        "minimum_evidence": "At least 5 verified findings",
        "missing_data_treatment": "Unverified findings counted separately",
        "limitations": "Does not detect upstream errors absent from source control totals",
        "verification_method": "Re-run TL-ANL-004 replay suite",
    },
    {
        "id": "SC-09", "name": "Unanswered question rate", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Surface blind spots where ThroughLine lacked data or methodology to answer a client question.",
        "formula": "feedback_with_unanswered_question / total_structured_feedback",
        "numerator": "Structured feedback entries with unanswered_question_cat != none",
        "denominator": "Total validated structured feedback submissions",
        "eligible_records": "Validated Module 3 structured feedback records",
        "data_source": "calibration.sqlite (structured_feedback)",
        "review_frequency": "Monthly",
        "minimum_evidence": "At least 5 feedback submissions",
        "missing_data_treatment": "Missing feedback is never counted as answered",
        "limitations": "Reflects only submitted structured feedback",
        "verification_method": "Aggregate enum counts directly from structured_feedback",
    },
    {
        "id": "SC-10", "name": "User comprehension rate", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Verify explanations are clear to non-technical decision-makers.",
        "formula": "feedback_understandable_true / feedback_with_non_null_understandable",
        "numerator": "Structured feedback entries with understandable = true",
        "denominator": "Structured feedback entries with non-null understandable response",
        "eligible_records": "Structured feedback on briefings and explanations",
        "data_source": "calibration.sqlite (structured_feedback)",
        "review_frequency": "Monthly",
        "minimum_evidence": "At least 5 non-null feedback submissions",
        "missing_data_treatment": "Null responses excluded and shown as missing count",
        "limitations": "Self-reported; interpret alongside clarification_needed count",
        "verification_method": "Recompute from structured_feedback table",
    },
    {
        "id": "SC-11", "name": "Time to verified insight", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Track turnaround from clean intake to independently verified finding.",
        "formula": "median(verified_at - intake_completed_at) in minutes",
        "numerator": "Ordered elapsed durations from Stage 1 verified intake to Stage 4 verified finding",
        "denominator": "N completed verified runs with both timestamps",
        "eligible_records": "Completed verified orchestrator runs",
        "data_source": "orchestrator.py (runs, stages) and intake.py",
        "review_frequency": "Monthly",
        "minimum_evidence": "At least 3 completed verified runs",
        "missing_data_treatment": "Runs missing either timestamp excluded and flagged",
        "limitations": "Includes human queue wait time unless broken out by stage",
        "verification_method": "Recompute median from immutable stage timestamps",
    },
    {
        "id": "SC-12", "name": "Recurring issue rate", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Detect operational problems that return after prior investigation or closure.",
        "formula": "investigations_with_recurring_of_id / total_investigations",
        "numerator": "Investigations linked to a prior closed investigation (recurring_of_id IS NOT NULL)",
        "denominator": "Total investigations opened in review period",
        "eligible_records": "All tracked investigations in calibration.sqlite",
        "data_source": "calibration.sqlite (investigations)",
        "review_frequency": "Quarterly",
        "minimum_evidence": "At least 3 investigations",
        "missing_data_treatment": "Unlinked investigations remain unlinked; never guessed",
        "limitations": "Depends on consistent problem_code tagging",
        "verification_method": "Verify foreign-key links to prior closed investigations",
    },
    {
        "id": "SC-13", "name": "Methodology improvement success rate", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Verify approved Module 5 updates perform as expected after controlled release.",
        "formula": "released_improvements_retained / released_improvements_evaluated_post_release",
        "numerator": "Released Module 5 proposals reaching state = retained",
        "denominator": "Released proposals completing performance_monitoring (retained, revised, or retired)",
        "eligible_records": "Versioned Module 5 proposals completing post-release check",
        "data_source": "calibration.sqlite (improvement_proposals, improvement_transitions)",
        "review_frequency": "Quarterly",
        "minimum_evidence": "At least 2 evaluated releases",
        "missing_data_treatment": "Still-monitoring releases excluded from denominator",
        "limitations": "Small sample sizes early on; requires benchmark stability",
        "verification_method": "Audit improvement_transitions and pre/post benchmark receipts",
    },
    {
        "id": "SC-14", "name": "AI-assisted versus manual review effort", "status": "proposed_inactive", "threshold": "Not established",
        "business_purpose": "Check whether optional AI drafting saves net analyst effort on equal evidence (TL-CON-005).",
        "formula": "median_minutes(ai_assisted) vs median_minutes(manual)",
        "numerator": "Median analyst + review minutes for ai_assisted workflow tasks",
        "denominator": "Median analyst + review minutes for manual workflow tasks on matched evidence",
        "eligible_records": "Matched engagement_economics records",
        "data_source": "reports.sqlite (engagement_economics)",
        "review_frequency": "Quarterly",
        "minimum_evidence": "At least 3 matched pairs per workflow",
        "missing_data_treatment": "Missing effort records stay Unknown, never 0",
        "limitations": "Internal estimates remain labeled until measured in live pilots",
        "verification_method": "Reconcile engagement_economics rows against effort table",
    },
)


def scorecard_catalog() -> dict[str, object]:
    """Return the read-only Proposed / Inactive Intelligence Scorecard catalog (awaiting interview validation)."""
    return {
        "status": "proposed_inactive",
        "activated_kpis": 0,
        "proposed_kpis": len(INTELLIGENCE_SCORECARD_CATALOG),
        "governance_note": (
            "Per founder decision (2026-12-29), all 14 Intelligence Scorecard KPIs remain Proposed / Inactive "
            "until customer discovery interviews validate buyer priorities. No individual employee is ever ranked."
        ),
        "indicators": list(INTELLIGENCE_SCORECARD_CATALOG),
    }


def _apply_cycle(
    ledger: CalibrationLedger,
    *,
    scope: str,
    config: GuardrailConfig,
    forecasts: Iterable[dict[str, object]],
    divergences: Iterable[dict[str, object]],
    verified_actuals: Iterable[dict[str, object]],
    triage_items: Iterable[dict[str, object]] = (),
) -> dict[str, int]:
    sig_added = 0
    cal_added = 0
    for item in forecasts:
        sig = forecast_trajectory(
            item["series"],
            config,
            scope=scope,
            metric=str(item["metric"]),
            next_period=str(item["next_period"]),
            horizon=int(item.get("horizon", 1)),
        )
        _, is_new = ledger.record_signal(sig)
        if is_new:
            sig_added += 1
    for item in divergences:
        sig = scan_divergence(
            item["series_a"],
            item["series_b"],
            config,
            scope=scope,
            metric_a=str(item["metric_a"]),
            metric_b=str(item["metric_b"]),
            adverse_b=str(item.get("adverse_b", "down")),
        )
        _, is_new = ledger.record_signal(sig)
        if is_new:
            sig_added += 1
    for act in verified_actuals:
        graded = ledger.record_verified_actual(
            scope=scope,
            metric=str(act["metric"]),
            target_period=str(act["target_period"]),
            actual_value=act["actual_value"],
            verified_source_ref=str(act["verified_source_ref"]),
        )
        cal_added += len(graded)
    for tr in triage_items:
        ledger.record_triage(signal_id=str(tr["signal_id"]), tag=str(tr["tag"]), note=str(tr["note"]))
    props = ledger.generate_proposals(scope=scope, config=config)
    return {"signals_added": sig_added, "calibrations_added": cal_added, "proposals_added": len(props)}


def _prior_digests(ledger: CalibrationLedger) -> dict[str, set[str]]:
    with closing(ledger._connect()) as conn:
        return {
            "signals": {r["digest"] for r in conn.execute("SELECT digest FROM signals").fetchall()},
            "calibrations": {r["digest"] for r in conn.execute("SELECT digest FROM calibrations").fetchall()},
            "triage": {r["digest"] for r in conn.execute("SELECT digest FROM triage_feedback").fetchall()},
            "proposals": {r["digest"] for r in conn.execute("SELECT digest FROM proposals").fetchall()},
            "decisions": {r["digest"] for r in conn.execute("SELECT digest FROM proposal_decisions").fetchall()},
        }


def run_learning_cycle(
    folder: Path | str,
    *,
    scope: str,
    config: GuardrailConfig,
    forecasts: Sequence[dict[str, object]] = (),
    divergences: Sequence[dict[str, object]] = (),
    verified_actuals: Sequence[dict[str, object]] = (),
    triage_items: Sequence[dict[str, object]] = (),
    actor: str = "Terminal",
) -> dict[str, object]:
    """Run one Continuous Learning Engine cycle guarded by three mandatory disposable backtests.

    Follows automation-rule.md: if any backtest fails, or if the live ledger changes during backtesting,
    the live calibration.sqlite is NOT modified.
    """
    started = _now()
    folder_path = Path(folder)
    live_db = folder_path / DB
    live_existed = live_db.is_file()
    live_before_digest = CalibrationLedger(live_db).state_digest() if live_existed else None
    live_before_rows = _prior_digests(CalibrationLedger(live_db)) if live_existed else None

    backtest_records: list[dict[str, object]] = []
    with tempfile.TemporaryDirectory(prefix="throughline-learn-bt-") as tmp:
        tmp_dir = Path(tmp)
        try:
            # Backtest 1: Empty ledger
            t0 = time.monotonic()
            bt1 = CalibrationLedger(tmp_dir / "bt1.sqlite")
            c1 = _apply_cycle(
                bt1, scope=scope, config=config, forecasts=forecasts,
                divergences=divergences, verified_actuals=verified_actuals, triage_items=triage_items,
            )
            d1 = bt1.state_digest()
            backtest_records.append({
                "attempt": 1, "scenario": "empty_ledger", "status": "pass",
                "duration_ms": round((time.monotonic() - t0) * 1000),
                "digest": d1, **c1,
            })

            # Backtest 2: Copy of today's saved ledger (must preserve every prior record unchanged)
            t0 = time.monotonic()
            bt2_path = tmp_dir / "bt2.sqlite"
            if live_existed:
                shutil.copy2(live_db, bt2_path)
            bt2 = CalibrationLedger(bt2_path)
            c2 = _apply_cycle(
                bt2, scope=scope, config=config, forecasts=forecasts,
                divergences=divergences, verified_actuals=verified_actuals, triage_items=triage_items,
            )
            if live_before_rows is not None:
                after_rows = _prior_digests(bt2)
                for table_name, prior_set in live_before_rows.items():
                    if not prior_set.issubset(after_rows[table_name]):
                        raise RuntimeError(f"Backtest 2 detected altered prior evidence in '{table_name}'")
            d2 = bt2.state_digest()
            backtest_records.append({
                "attempt": 2, "scenario": "current_copy", "status": "pass",
                "duration_ms": round((time.monotonic() - t0) * 1000),
                "digest": d2, **c2,
            })

            # Backtest 3: Repeat on Backtest 2's copy (must add nothing and keep identical digest)
            t0 = time.monotonic()
            c3 = _apply_cycle(
                bt2, scope=scope, config=config, forecasts=forecasts,
                divergences=divergences, verified_actuals=verified_actuals, triage_items=triage_items,
            )
            d3 = bt2.state_digest()
            if any(c3[k] != 0 for k in ("signals_added", "calibrations_added", "proposals_added")) or d3 != d2:
                raise RuntimeError("Backtest 3 failed idempotency check: repeat run mutated calibration ledger")
            backtest_records.append({
                "attempt": 3, "scenario": "repeat_copy", "status": "pass",
                "duration_ms": round((time.monotonic() - t0) * 1000),
                "digest": d3, **c3,
            })
        except Exception as exc:
            return {
                "status": "failed",
                "message": f"Learning backtests stopped before modifying live ledger: {exc}",
                "backtests": backtest_records,
                "live_touched": False,
            }

    # Check live ledger did not change while backtests ran.
    if live_existed and CalibrationLedger(live_db).state_digest() != live_before_digest:
        return {
            "status": "failed",
            "message": "Live calibration ledger changed during backtesting; run aborted without writing.",
            "backtests": backtest_records,
            "live_touched": False,
        }

    # Commit live cycle and verify final digest matches Backtest 2/3 exactly.
    live = CalibrationLedger(live_db)
    live_counts = _apply_cycle(
        live, scope=scope, config=config, forecasts=forecasts,
        divergences=divergences, verified_actuals=verified_actuals, triage_items=triage_items,
    )
    live_digest = live.state_digest()
    if live_digest != d2:
        raise RuntimeError("Live calibration ledger digest disagreed with backtested digest")

    msg = (
        f"3/3 backtests passed; added {live_counts['signals_added']} signal(s), "
        f"{live_counts['calibrations_added']} calibration(s), {live_counts['proposals_added']} proposal(s)."
    )
    with closing(live._connect()) as conn:
        conn.execute(
            """INSERT INTO learning_runs (
                started_at, finished_at, actor, status, signals_added, calibrations_added,
                proposals_added, state_digest, message, backtests_json
            ) VALUES (?, ?, ?, 'success', ?, ?, ?, ?, ?, ?)""",
            (
                started, _now(), actor, live_counts["signals_added"],
                live_counts["calibrations_added"], live_counts["proposals_added"],
                live_digest, msg, json.dumps(backtest_records),
            ),
        )
        conn.commit()
    return {
        "status": "success",
        "message": msg,
        "state_digest": live_digest,
        "backtests": backtest_records,
        "live_touched": True,
        **live_counts,
    }


def run_fictional_demo(folder: Path | str) -> dict[str, object]:
    """Self-contained fictional walkthrough exercising Fictional Services Co. (blind spot) and Fictional Studio LLC (quiet).

    Uses the exact hand-worked fictional services series from synthetic/services/expected-results.md:
      - Fictional Services Co.: revenue rises $60k -> $93k while subcontractor-inclusive gross margin falls
        45.42% -> 33.39% (Jan–Jun 2026); then verified Jul actual (31.40% fictional continuation) arrives and
        the always-on Calibration Ledger grades the prior projection automatically.
      - Fictional Studio LLC: healthy growing firm (52.86% -> 52.78%) where scanners stay cleanly quiet.
    """
    folder_path = Path(folder)
    services_rev = [
        ("2026-01", 60000), ("2026-02", 65000), ("2026-03", 73000),
        ("2026-04", 78000), ("2026-05", 86000), ("2026-06", 93000),
    ]
    services_margin = [
        ("2026-01", 45.42), ("2026-02", 43.31), ("2026-03", 41.15),
        ("2026-04", 38.01), ("2026-05", 36.21), ("2026-06", 33.39),
    ]
    studio_rev = [
        ("2026-01", 40000), ("2026-02", 42000), ("2026-03", 45000),
        ("2026-04", 46000), ("2026-05", 49000), ("2026-06", 51000),
    ]
    studio_margin = [
        ("2026-01", 52.86), ("2026-02", 52.71), ("2026-03", 52.94),
        ("2026-04", 52.68), ("2026-05", 52.82), ("2026-06", 52.78),
    ]

    cfg_services = GuardrailConfig(
        config_version="fictional-services-v1",
        adverse_direction="down",
        min_history_for_forecast=4,
        provisional_below=6,
        lookback_window=6,
        warning_band=Decimal("35.0"),
        critical_band=Decimal("32.0"),
    )
    cfg_studio = GuardrailConfig(
        config_version="fictional-studio-v1",
        adverse_direction="down",
        min_history_for_forecast=4,
        provisional_below=6,
        lookback_window=6,
        warning_band=Decimal("45.0"),
        critical_band=Decimal("40.0"),
    )

    run_1 = run_learning_cycle(
        folder_path,
        scope="ENG-101",
        config=cfg_services,
        forecasts=[{"metric": "gross_margin_pct", "series": services_margin, "next_period": "2026-07"}],
        divergences=[{
            "metric_a": "monthly_revenue", "series_a": services_rev,
            "metric_b": "gross_margin_pct", "series_b": services_margin,
            "adverse_b": "down",
        }],
        verified_actuals=[{
            "metric": "gross_margin_pct",
            "target_period": "2026-07",
            "actual_value": 31.40,
            "verified_source_ref": "FICTIONAL-ENG-101-2026-07",
        }],
        actor="CLI learn demo",
    )
    run_2 = run_learning_cycle(
        folder_path,
        scope="ENG-201",
        config=cfg_studio,
        forecasts=[{"metric": "gross_margin_pct", "series": studio_margin, "next_period": "2026-07"}],
        divergences=[{
            "metric_a": "monthly_revenue", "series_a": studio_rev,
            "metric_b": "gross_margin_pct", "series_b": studio_margin,
            "adverse_b": "down",
        }],
        actor="CLI learn demo",
    )
    ledger = CalibrationLedger(folder_path / DB)
    return {
        "eng_101_run": run_1,
        "eng_201_run": run_2,
        "summary": ledger.summary(),
    }
