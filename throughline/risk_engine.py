"""Tier 1 deterministic ERM risk scorecard, illustrative CIS Risk-Reduction ROI, and governance rollups.

Delegates all prior-window standard deviation (σ) calculations directly to `throughline.policies.score_risk`
so there is one single source of truth using exact Decimal arithmetic (`prec=40`).
"""

from __future__ import annotations

import math
from decimal import Decimal, localcontext
from typing import Sequence

from . import policies

RISK_ENGINE_VERSION = "1.0.0"

ERM_TIERS: tuple[dict[str, object], ...] = (
    {
        "level": 5,
        "min_score": 81,
        "max_score": 100,
        "label": "Very High",
        "symbol": "▲",
        "action": "Escalate immediately to leadership and board; assign an owner and mitigation plan now.",
    },
    {
        "level": 4,
        "min_score": 61,
        "max_score": 80,
        "label": "High",
        "symbol": "▲",
        "action": "Prioritize mitigation; track monthly and include in the quarterly board review.",
    },
    {
        "level": 3,
        "min_score": 41,
        "max_score": 60,
        "label": "Moderate",
        "symbol": "●",
        "action": "Watch closely next month; agree on trigger levels before exposure climbs.",
    },
    {
        "level": 2,
        "min_score": 21,
        "max_score": 40,
        "label": "Low",
        "symbol": "✓",
        "action": "No urgent change needed; review on the regular schedule.",
    },
    {
        "level": 1,
        "min_score": 1,
        "max_score": 20,
        "label": "Very Low",
        "symbol": "✓",
        "action": "Within agreed comfort zone; no action indicated.",
    },
)


def _valid_decimal(val: object, name: str) -> Decimal:
    if val is None or isinstance(val, bool) or not isinstance(val, (int, float, Decimal)):
        raise ValueError(f"{name} must be a finite number (got {val!r}); unknown values are never treated as zero")
    if isinstance(val, float) and not math.isfinite(val):
        raise ValueError(f"{name} must be finite (got {val!r})")
    dec = val if isinstance(val, Decimal) else Decimal(str(val))
    if not dec.is_finite():
        raise ValueError(f"{name} must be finite (got {val!r})")
    return dec


def erm_risk_score(
    impacts: dict[str, int] | Sequence[int],
    likelihood: int,
) -> dict[str, object]:
    """Compute 5-tier ERM Risk Score = (Financial + Reputation + Operations + Compliance) * Likelihood (4-100)."""
    areas = ("financial", "reputation", "operations", "compliance")
    if isinstance(impacts, dict):
        vals = []
        for area in areas:
            if area not in impacts:
                raise ValueError(f"missing required impact area '{area}'")
            vals.append(impacts[area])
    elif isinstance(impacts, Sequence) and not isinstance(impacts, (str, bytes)) and len(impacts) == 4:
        vals = list(impacts)
    else:
        raise ValueError("impacts must supply 4 ratings (financial, reputation, operations, compliance)")

    checked = []
    for area, v in zip(areas, vals):
        if isinstance(v, bool) or not isinstance(v, int) or not (1 <= v <= 5):
            raise ValueError(f"impact '{area}' must be an integer 1..5 (got {v!r})")
        checked.append(v)

    if isinstance(likelihood, bool) or not isinstance(likelihood, int) or not (1 <= likelihood <= 5):
        raise ValueError(f"likelihood must be an integer 1..5 (got {likelihood!r})")

    impact_sum = sum(checked)
    score = impact_sum * likelihood
    tier = next(t for t in ERM_TIERS if t["min_score"] <= score <= t["max_score"])

    return {
        "engine_version": RISK_ENGINE_VERSION,
        "impacts": dict(zip(areas, checked)),
        "impact_sum": impact_sum,
        "likelihood": likelihood,
        "score": score,
        "max_score": 100,
        "tier_level": tier["level"],
        "tier_label": tier["label"],
        "symbol": tier["symbol"],
        "action": tier["action"],
    }


def risk_reduction_roi(
    sle: float | int | Decimal | None,
    aro: float | int | Decimal | None,
    mitigation_pct: float | int | Decimal | None,
    control_cost: float | int | Decimal | None,
) -> dict[str, object]:
    """Calculate illustrative CIS Risk-Reduction ROI using exact Decimal arithmetic.

    Returns status='Unknown' (roi_pct=None) if any input is None or if control_cost == 0.
    Never divides by zero and never promises guaranteed financial returns.
    """
    disclaimer = "Illustrative estimate only — not a guaranteed financial return or legal/investment advice."
    if any(x is None for x in (sle, aro, mitigation_pct, control_cost)):
        return {
            "engine_version": RISK_ENGINE_VERSION,
            "illustrative": True,
            "status": "Unknown",
            "verdict": "Unknown (missing input)",
            "ale": None,
            "avoided_loss": None,
            "remaining_risk": None,
            "total_with_fix": None,
            "net_benefit": None,
            "roi_pct": None,
            "avoided_per_dollar": None,
            "disclaimer": disclaimer,
        }

    sle_d = _valid_decimal(sle, "sle")
    aro_d = _valid_decimal(aro, "aro")
    mit_d = _valid_decimal(mitigation_pct, "mitigation_pct")
    cost_d = _valid_decimal(control_cost, "control_cost")

    if sle_d < 0 or aro_d < 0 or cost_d < 0 or not (Decimal(0) <= mit_d <= Decimal(100)):
        raise ValueError("sle, aro, control_cost must be >= 0 and mitigation_pct must be between 0 and 100")

    with localcontext() as ctx:
        ctx.prec = 28
        ale = sle_d * aro_d
        avoided = ale * (mit_d / Decimal(100))
        remaining = ale - avoided
        total_with_fix = remaining + cost_d
        net_benefit = avoided - cost_d

        if cost_d == 0:
            return {
                "engine_version": RISK_ENGINE_VERSION,
                "illustrative": True,
                "status": "Unknown",
                "verdict": "Unknown (control cost is $0 — cannot divide by zero)",
                "ale": float(round(ale, 2)),
                "avoided_loss": float(round(avoided, 2)),
                "remaining_risk": float(round(remaining, 2)),
                "total_with_fix": float(round(total_with_fix, 2)),
                "net_benefit": None,
                "roi_pct": None,
                "avoided_per_dollar": None,
                "disclaimer": disclaimer,
            }

        roi_pct = (net_benefit / cost_d) * Decimal(100)
        per_dollar = avoided / cost_d

    if net_benefit > 0 and roi_pct >= Decimal(50):
        verdict = "Worth doing"
    elif net_benefit >= 0:
        verdict = "Close call — weigh priorities"
    else:
        verdict = "Costs more than expected risk"

    return {
        "engine_version": RISK_ENGINE_VERSION,
        "illustrative": True,
        "status": "calculated",
        "verdict": verdict,
        "ale": float(round(ale, 2)),
        "avoided_loss": float(round(avoided, 2)),
        "remaining_risk": float(round(remaining, 2)),
        "total_with_fix": float(round(total_with_fix, 2)),
        "net_benefit": float(round(net_benefit, 2)),
        "roi_pct": float(round(roi_pct, 2)),
        "avoided_per_dollar": float(round(per_dollar, 2)),
        "disclaimer": disclaimer,
    }


def evaluate_risk_packet(
    items: Sequence[dict[str, object]],
    *,
    cadence: str = "monthly",
    bands: policies.RiskBands | None = None,
) -> dict[str, object]:
    """Build a verified, read-only monthly interim or quarterly board risk summary packet."""
    if cadence not in {"monthly", "quarterly"}:
        raise ValueError("cadence must be 'monthly' or 'quarterly'")
    evaluated = []
    for item in items:
        stats = policies.score_risk(
            item["series"],
            adverse=str(item.get("adverse", "up")),
            bands=bands,
        )
        erm = erm_risk_score(item["impacts"], int(item["likelihood"]))
        evaluated.append({
            "code": item["code"],
            "question": item["question"],
            "risk_type": item.get("risk_type", "Firm-specific"),
            "unit": item.get("unit", ""),
            "stats": stats,
            "erm": erm,
        })

    high_count = sum(1 for x in evaluated if x["erm"]["score"] >= 61)
    moderate_count = sum(1 for x in evaluated if 41 <= x["erm"]["score"] < 61)
    low_count = sum(1 for x in evaluated if x["erm"]["score"] < 41)
    peak = max(evaluated, key=lambda x: x["erm"]["score"]) if evaluated else None

    return {
        "engine_version": RISK_ENGINE_VERSION,
        "policy_version": policies.VERSION,
        "cadence": cadence,
        "count": len(evaluated),
        "distribution": {"high_or_very_high": high_count, "moderate": moderate_count, "low_or_very_low": low_count},
        "peak_code": peak["code"] if peak else None,
        "peak_score": peak["erm"]["score"] if peak else None,
        "items": evaluated,
    }
