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


ROLE_FOCUS_MATRIX: tuple[dict[str, str], ...] = (
    {"area": "Business overview",         "ceo": "★", "coo": "✓", "cco": "✓", "cfo": "✓"},
    {"area": "Operational performance",   "ceo": "✓", "coo": "★", "cco": "✓", "cfo": "✓"},
    {"area": "Financial performance",     "ceo": "✓", "coo": "✓", "cco": "◐", "cfo": "★"},
    {"area": "Risk heat map",             "ceo": "✓", "coo": "✓", "cco": "★", "cfo": "✓"},
    {"area": "Compliance controls",       "ceo": "✓", "coo": "✓", "cco": "★", "cfo": "◐"},
    {"area": "Process bottlenecks",       "ceo": "✓", "coo": "★", "cco": "✓", "cfo": "◐"},
    {"area": "Monthly risk monitoring",   "ceo": "✓", "coo": "✓", "cco": "★", "cfo": "✓"},
    {"area": "Quarterly board reporting", "ceo": "★", "coo": "✓", "cco": "★", "cfo": "✓"},
    {"area": "Recommendations",           "ceo": "✓", "coo": "✓", "cco": "✓", "cfo": "✓"},
    {"area": "Progress tracking",         "ceo": "✓", "coo": "✓", "cco": "✓", "cfo": "✓"},
)


def starting_tab_for(responsibilities: Sequence[str]) -> str:
    """Choose the default starting tab among the five primary tabs from server-assigned responsibilities."""
    resp = [str(r).lower() for r in (responsibilities or ())]
    if not resp or "ceo" in resp or "cfo" in resp:
        return "overview"
    if "coo" in resp and "cco" not in resp:
        return "operations"
    if "cco" in resp and "coo" not in resp:
        return "risk"
    return "overview"


def _fmt_pct(val: float | None) -> str:
    return "Unknown" if val is None else f"{val:.1f}%"


def _fmt_hrs(val: float | None) -> str:
    return "Not recorded" if val is None else f"{val:g} hrs"


def workspace_bundle(
    folder,
    engagement: dict[str, object],
    org_name: str,
    responsibilities: Sequence[str],
    *,
    cadence: str = "monthly",
) -> dict[str, object]:
    """Assemble the read-only five-tab advisor payload from verified local engagement records.

    Reads only verified SQLite files inside `folder` (services, scope, reports, outcomes,
    recommendations, intake). Never modifies files, never invents live client targets, and
    never treats unknown values as zero.
    """
    from pathlib import Path
    from . import intake, outcomes, recommendations as recs_mod, reports, scope as scope_mod, services

    if cadence not in {"monthly", "quarterly"}:
        raise ValueError("cadence must be 'monthly' or 'quarterly'")

    where = Path(folder)
    cutoffs = services.cutoffs(where)
    latest_cutoff = cutoffs[-1] if cutoffs else None
    margin = None
    margin_series: list[dict[str, object]] = []
    if latest_cutoff:
        try:
            margin = services.margin_risk(where, latest_cutoff, bands=policies.FICTIONAL_BANDS)
        except (LookupError, services.LedgerError):
            margin = None
        try:
            figs = services.figures(where, latest_cutoff)
            for row in figs.get("months", []):
                margin_series.append({
                    "period": row.get("period"),
                    "revenue": row.get("revenue"),
                    "gross_margin_pct": row.get("gross_margin_pct"),
                })
        except services.LedgerError:
            pass

    scope_data = scope_mod.view(where)
    tracker = scope_data.get("tracker")
    counts = (tracker or {}).get("counts") or {}
    goals = scope_data.get("goals") or []

    rep_listing = reports.listing(where)
    rep_list = rep_listing.get("reports") or []
    rep_summaries = []
    for r in rep_list:
        vers = r.get("versions") or []
        latest_v = vers[0] if vers else {}
        rep_summaries.append({
            "id": r["id"],
            "cutoff": r["cutoff"],
            "state": latest_v.get("state") or "draft",
            "version": latest_v.get("version") or 1,
            "approved": any(v.get("state") == "approved" for v in vers),
        })
    approved_reports = [r for r in rep_summaries if r["approved"]]

    out_data = outcomes.check(where)
    outcome_checks = out_data.get("checks") or []

    # Check quarantined intake count without ever leaking filenames or source text.
    q_dir = where / intake.FOLDER / "quarantine"
    held_deliveries = sum(1 for p in q_dir.iterdir() if p.name != ".DS_Store") if q_dir.is_dir() else 0

    # --- 1. Build unified verified risk items (used by Overview + Operations + Risk & Compliance) ---
    # Item 1: Profit margin (from real verified services.margin_risk)
    if margin and margin.get("current") is not None:
        m_band = margin["band"]
        m_adverse = bool(margin.get("is_adverse"))
        m_mean = margin.get("mean")
        m_cur = margin.get("current")
        m_sig = margin.get("sigma")
        m_z = margin.get("z")
        if m_band == "Red":
            m_imp, m_lik, m_status, m_tone = 4, 5, "Needs attention", "orange"
        elif m_band == "Yellow":
            m_imp, m_lik, m_status, m_tone = 3, 4, "Keep an eye on", "yellow"
        else:
            m_imp, m_lik, m_status, m_tone = 2, 2, "Low risk", "blue"
        prev_margin = None
        prev_cutoff = None
        if cadence == "quarterly" and len(cutoffs) >= 2:
            for cand in cutoffs[:-1]:
                try:
                    cand_risk = services.margin_risk(where, cand, bands=policies.FICTIONAL_BANDS)
                except (LookupError, services.LedgerError):
                    continue
                if cand_risk and cand_risk.get("current") is not None:
                    prev_margin = cand_risk
                    prev_cutoff = cand
                    break
        m_erm = erm_risk_score([m_imp, 3, m_imp, 2], m_lik)
        if prev_margin and prev_cutoff is not None:
            m_changed = f"{_fmt_pct(prev_margin.get('current'))} ({prev_cutoff}) → {_fmt_pct(m_cur)} ({latest_cutoff})"
            delta_pts = round(float(m_cur) - float(prev_margin["current"]), 2)
            direction_txt = "improved" if delta_pts > 0 else "fell" if delta_pts < 0 else "held steady"
            m_plain = (
                f"Quarterly rollup across verified cutoffs ({prev_cutoff} to {latest_cutoff}): "
                f"gross margin {direction_txt} by {abs(delta_pts):.2f} percentage points "
                f"from {_fmt_pct(prev_margin.get('current'))} to {_fmt_pct(m_cur)}."
            )
            m_detail = (
                f"Quarterly verified cutoff comparison ({len(cutoffs)} cutoffs): "
                f"{prev_cutoff} margin = {_fmt_pct(prev_margin.get('current'))} ({prev_margin['band']}); "
                f"{latest_cutoff} margin = {_fmt_pct(m_cur)} ({m_band}), "
                f"prior-window μ = {_fmt_pct(m_mean)}, σ = ±{m_sig:.2f} pts, "
                f"z = {f'{m_z:+.2f}σ' if m_z is not None else 'n/a'} (direction: adverse down, "
                f"{'provisional (<6)' if margin['provisional'] else 'established'}). "
                f"Rule: {margin['bands']['version']} (live client limits stay Not established until agreed). "
                f"Evidence digest: {str(margin.get('evidence_digest', ''))[:12]}."
            )
        else:
            m_changed = f"{_fmt_pct(m_mean)} → {_fmt_pct(m_cur)}"
            m_plain = (
                f"Profit margin moved from a prior baseline of {_fmt_pct(m_mean)} to {_fmt_pct(m_cur)} "
                f"({'an unusually large drop' if m_band == 'Red' else 'notable drift' if m_band == 'Yellow' else 'within normal prior swings'})."
            )
            m_detail = (
                f"Exact Decimal prior-window calculation over {margin['n']} verified periods "
                f"({'provisional (<6)' if margin['provisional'] else 'established'}): "
                f"μ = {_fmt_pct(m_mean)}, σ = ±{m_sig:.2f} pts, latest = {_fmt_pct(m_cur)}, "
                f"z = {f'{m_z:+.2f}σ' if m_z is not None else 'n/a'} (direction: adverse down). "
                f"Band: {m_band} under {margin['bands']['version']} (live client limits stay Not established until agreed). "
                f"Evidence digest: {str(margin.get('evidence_digest', ''))[:12]}."
            )
    else:
        m_imp, m_lik, m_status, m_tone = 2, 2, "Waiting for data", "blue"
        m_erm = erm_risk_score([2, 2, 2, 2], 2)
        m_changed = "No verified periods loaded yet"
        m_plain = "Load and verify the engagement's exports before comparing margin changes."
        m_detail = "No verified gross margin check is recorded in services.sqlite yet."
        m_adverse = False

    # Item 2: Scope & approval gaps (shared COO/CCO finding from real scope.sqlite)
    extra_cnt = int(counts.get("extra") or 0)
    not_agreed = int(counts.get("not_agreed") or 0)
    unpaid_hrs = counts.get("hours_without_agreement")
    total_extra_hrs = counts.get("hours")
    if not_agreed > 0:
        s_imp, s_lik, s_status, s_tone = 4, 4, "Needs attention", "orange"
    elif extra_cnt > 0:
        s_imp, s_lik, s_status, s_tone = 3, 3, "Keep an eye on", "yellow"
    else:
        s_imp, s_lik, s_status, s_tone = 2, 2, "Low risk", "blue"
    s_erm = erm_risk_score([s_imp, 3, s_imp, 4 if not_agreed else 2], s_lik)
    s_changed = f"{extra_cnt} extra request(s) · {not_agreed} awaiting written decision"
    s_plain = (
        f"{extra_cnt} additional client request(s) recorded on this engagement"
        + (f", with {not_agreed} still lacking a written client decision." if not_agreed else ", all with recorded decisions.")
    )
    s_detail = (
        f"Read directly from append-only scope.sqlite (kickoff v{(tracker or {}).get('version', '—')}). "
        f"Extra requests: {extra_cnt}; not yet agreed in writing: {not_agreed}; "
        f"recorded extra hours: {_fmt_hrs(total_extra_hrs)}; hours without agreement: {_fmt_hrs(unpaid_hrs)}; "
        f"requests missing recorded hours: {int(counts.get('hours_unknown') or 0)} (never treated as zero)."
    )

    # Item 3: Data intake & control-point hygiene (from real intake/quarantine + TL-GOV-006)
    if held_deliveries > 0:
        i_imp, i_lik, i_status, i_tone = 3, 4, "Keep an eye on", "yellow"
    else:
        i_imp, i_lik, i_status, i_tone = 2, 2, "Low risk", "blue"
    i_erm = erm_risk_score([2, 3, i_imp, 4 if held_deliveries else 2], i_lik)
    i_changed = f"{held_deliveries} held delivery(ies) · {len(cutoffs)} verified cutoff(s)"
    i_plain = (
        f"{held_deliveries} incoming delivery(ies) were held safely before loading so incomplete or unapproved files never alter verified reports."
        if held_deliveries else
        f"All {len(cutoffs)} verified cutoff(s) passed pre-storage privacy and total checks."
    )
    i_detail = (
        f"Enforced by TL-GOV-006 v{policies.VERSION} (CP-PRIV-001/002/003 allowlist screen + reconciliation). "
        f"Verified cutoffs: {len(cutoffs)}; quarantined deliveries: {held_deliveries}; "
        f"approved reports: {len(approved_reports)} of {len(rep_list)}."
    )

    risk_items = [
        {
            "id": "profit-margin", "num": "1", "category": "financial", "title": "Profit margin",
            "status": m_status, "tone": m_tone, "imp": m_imp, "lik": m_lik,
            "score": m_erm["score"], "tier": m_erm["tier_label"],
            "changed": m_changed, "plain_found": m_plain, "detail_found": m_detail,
            "recommendation": "Review work completed outside agreed packages and compare cost drivers.",
            "why_matters": "Unplanned work absorbed into fixed-fee packages can shrink real margin even while top-line revenue grows.",
            "shared_with_ops": True,
            "sigma": margin,
            "series": [row["gross_margin_pct"] for row in margin_series if row.get("gross_margin_pct") is not None],
        },
        {
            "id": "missing-approvals", "num": "2", "category": "compliance", "title": "Scope & written approvals",
            "status": s_status, "tone": s_tone, "imp": s_imp, "lik": s_lik,
            "score": s_erm["score"], "tier": s_erm["tier_label"],
            "changed": s_changed, "plain_found": s_plain, "detail_found": s_detail,
            "recommendation": "Confirm package boundaries and obtain a written decision before starting extra requests.",
            "why_matters": "Unapproved additions create unplanned workload for Operations and contractual exposure for Compliance.",
            "shared_with_ops": True,
            "sigma": None,
            "series": [],
        },
        {
            "id": "data-intake", "num": "3", "category": "operational", "title": "Data intake & controls",
            "status": i_status, "tone": i_tone, "imp": i_imp, "lik": i_lik,
            "score": i_erm["score"], "tier": i_erm["tier_label"],
            "changed": i_changed, "plain_found": i_plain, "detail_found": i_detail,
            "recommendation": "Use a standard export checklist and verify totals before intake.",
            "why_matters": "Clean, reconciled exports eliminate manual rework and keep every decision defensible.",
            "shared_with_ops": False,
            "sigma": None,
            "series": [],
        },
    ]

    summary_counts = {
        "needs_attention": sum(1 for r in risk_items if r["tone"] == "orange"),
        "watch": sum(1 for r in risk_items if r["tone"] == "yellow"),
        "low": sum(1 for r in risk_items if r["tone"] == "blue"),
    }

    # --- 2. Operations (COO workspace — category workload + delivery + shared finding) ---
    delivered = int(counts.get("delivered") or 0)
    bought = int(counts.get("bought") or 0)
    left = int(counts.get("left") or 0)
    unplanned_val = round(float(unpaid_hrs), 1) if unpaid_hrs is not None else 0.0
    # Category workload bars (strictly process categories, never by person; explicitly notes recorded vs illustrative)
    workload_bars = [
        {"label": "Agreed deliverables completed", "value": delivered, "unit": "items",
         "pct": round((delivered / max(bought, 1)) * 100) if bought else 0, "tone": "primary"},
        {"label": "Deliverables still remaining", "value": left, "unit": "items",
         "pct": round((left / max(bought, 1)) * 100) if bought else 0, "tone": "muted"},
        {"label": "Extra requests recorded", "value": extra_cnt, "unit": "requests",
         "pct": min(100, extra_cnt * 20), "tone": "warn"},
        {"label": "Unplanned hours without written agreement", "value": unpaid_hrs, "unit": "hrs",
         "pct": min(100, round(unplanned_val * 10)), "tone": "orange"},
    ]

    shared_finding = {
        "headline": "Additional client requests are tracked across both Operations and Risk & Compliance using the same verified scope record.",
        "extra_requests": extra_cnt,
        "not_agreed": not_agreed,
        "hours_without_agreement": unpaid_hrs,
        "coo": {
            "primary_concern": "Unplanned work and profitability",
            "evidence": f"{extra_cnt} extra request(s); {_fmt_hrs(unpaid_hrs)} without written agreement",
            "business_risk": "Reduced delivery capacity and hidden margin drag",
            "action": "Review package boundaries before assigning additional work",
            "progress_measure": "Unplanned hours recorded by request (never by person)",
        },
        "cco": {
            "primary_concern": "Authorization and contractual exposure",
            "evidence": f"{not_agreed} request(s) awaiting written client decision on kickoff v{(tracker or {}).get('version', '—')}",
            "business_risk": "Weak change-control trail outside signed exclusions",
            "action": "Require a written decision before out-of-scope work begins",
            "progress_measure": "Share of scope additions with documented written approval",
        },
    }

    # --- 3. Recommendations (real recorded recommendations + verified workspace guidance) ---
    rec_items: list[dict[str, object]] = []
    for rep in rep_list:
        for rec in recs_mod.for_report(where, rep["id"]):
            cur = rec["current"]
            cat = "now" if cur.get("decision") is None else "monitor"
            rec_items.append({
                "id": rec["id"],
                "category": cat,
                "category_label": "Consider now" if cat == "now" else "Continue monitoring",
                "title": cur.get("action") or f"Recommendation {rec['id']}",
                "relevant_to": "Operations · Risk & Compliance",
                "what_we_found": f"Recorded on report {rep['id']} (cutoff {rep['cutoff']}).",
                "why_it_matters": cur.get("rationale") or "Linked to a verified finding requiring leadership review.",
                "steps": [cur.get("action") or "Review finding with engagement owner."],
                "expected_benefit": f"{cur.get('expected_benefit') or 'Potential improvement.'} This would need to be measured.",
                "how_to_measure": f"Measure: {cur.get('measure') or 'To be agreed'} · Review period: {cur.get('by_period') or 'Next cycle'}.",
                "decision_status": recs_mod.DECISIONS.get(cur.get("decision"), "Awaiting leadership decision"),
                "evidence": f"Report {rep['id']} v{cur.get('report_version')} · Recorded by {cur.get('actor') or 'analyst'}.",
            })

    # Always include the verified scope-boundary guidance if extra requests exist or no formal recs yet
    if extra_cnt > 0 or not rec_items:
        rec_items.insert(0, {
            "id": "REC-SCOPE",
            "category": "now" if not_agreed > 0 else "later",
            "category_label": "Consider now" if not_agreed > 0 else "Plan for later",
            "title": "Review additional client requests before starting work",
            "relevant_to": "Operations · Risk & Compliance",
            "what_we_found": s_plain,
            "why_it_matters": "Unplanned work may affect profitability, delivery capacity, and agreed contractual responsibilities.",
            "steps": [
                "Confirm the signed kickoff package boundaries before accepting an additional request.",
                "Classify each request as included, a correction, or extra work.",
                "Record a written client decision before assigning extra work.",
            ],
            "expected_benefit": "Potentially fewer misunderstandings and less unplanned work. This would need to be measured.",
            "how_to_measure": "Compare extra requests, documented approvals, and recorded hours over comparable periods.",
            "decision_status": "Client retains decision",
            "evidence": s_detail,
        })

    if held_deliveries > 0:
        rec_items.append({
            "id": "REC-INTAKE",
            "category": "now",
            "category_label": "Consider now",
            "title": "Resolve held exports and standardize client file checklists",
            "relevant_to": "Operations · Risk & Compliance",
            "what_we_found": i_plain,
            "why_it_matters": "Incomplete totals or prohibited fields pause reporting until fixed at the source.",
            "steps": [
                "Check the quarantine reason and request a clean export without personal/payment fields.",
                "Confirm source control totals match before re-submitting.",
            ],
            "expected_benefit": "Potentially faster preparation and fewer quarantined deliveries. This would need to be measured.",
            "how_to_measure": "Track first-pass intake acceptance rate across deliveries.",
            "decision_status": "Client retains decision",
            "evidence": i_detail,
        })

    # --- 4. Progress (real outcomes + real goals, 7-part decision records) ---
    progress_rows: list[dict[str, object]] = []
    for chk in outcome_checks:
        unit = "%" if chk.get("unit") == "%" else (f" {chk['unit']}" if chk.get("unit") else "")
        b_val = chk["baseline"]["value"]
        a_val = chk["actual"]["value"]
        exp_txt = chk["expected"]["text"]
        res_state = chk.get("result") or "Unknown"
        tone = "green" if res_state == "Met" else "yellow" if a_val is not None else "blue"
        progress_rows.append({
            "area": chk["label"],
            "before": f"{b_val}{unit}" if b_val is not None else "Unknown",
            "current": f"{a_val}{unit}" if a_val is not None else "Pending",
            "goal": exp_txt,
            "status": res_state,
            "tone": tone,
            "where_we_started": f"{chk['label']} was {b_val}{unit} in {chk['baseline']['period']} (report {chk['baseline']['report']} v{chk['baseline']['version']}).",
            "what_we_recommended": chk["action"],
            "what_decided": f"{chk['response']} (owner: {chk['decision_owner']}).",
            "what_implemented": chk.get("suggestions") or "Recorded on the engagement decision log.",
            "what_changed": (
                f"Verified reading in {chk['actual']['period']} is {a_val}{unit} vs. expected {exp_txt} ({res_state})."
                if a_val is not None else chk["actual"]["text"]
            ),
            "what_uncertain": chk["caveat"],
            "next_review": chk["expected"]["period"],
        })

    for g in goals:
        rec_g = g.get("records")
        if not rec_g:
            continue
        unit = "%" if rec_g.get("unit") == "%" else (f" {rec_g['unit']}" if rec_g.get("unit") else "")
        start_v = (rec_g.get("start") or {}).get("value")
        now_v = (rec_g.get("now") or {}).get("value")
        tgt = rec_g.get("target")
        tgt_txt = (
            f"{'≥' if tgt['comparison'] == 'at_least' else '≤'} {tgt['value']}{unit}"
            if tgt else "Not established"
        )
        st_lbl = rec_g.get("status") or "Not established"
        tone = "green" if st_lbl == "Met" else "yellow" if st_lbl == "Not met" else "blue"
        progress_rows.append({
            "area": g.get("text") or rec_g["label"],
            "before": f"{start_v}{unit}" if start_v is not None else "Unknown",
            "current": f"{now_v}{unit}" if now_v is not None else "Unknown",
            "goal": tgt_txt,
            "status": st_lbl,
            "tone": tone,
            "where_we_started": f"Starting verified reading: {start_v}{unit} ({(rec_g.get('start') or {}).get('period') or 'n/a'}).",
            "what_we_recommended": "Track verified monthly records against the client-stated goal.",
            "what_decided": f"Target stated by: {tgt['source']}." if tgt else "No numeric target recorded yet.",
            "what_implemented": f"Kickoff scope v{(tracker or {}).get('version', '—')} active; {delivered} of {bought} deliverables completed.",
            "what_changed": f"Latest verified reading ({(rec_g.get('now') or {}).get('period') or 'n/a'}): {now_v}{unit}.",
            "what_uncertain": "A before-and-after change alone does not establish cause; review alongside scope and market changes.",
            "next_review": "Next verified monthly cutoff",
        })

    # --- 5. Control points summary for Risk & Compliance ---
    charter = policies.export_control_charter(org_name)
    controls_status = [
        {"ok": held_deliveries == 0, "label": "Data handling checks completed" if held_deliveries == 0 else f"{held_deliveries} delivery(ies) held by intake checks",
         "control": "CP-PRIV-001/002/003"},
        {"ok": not_agreed == 0, "label": "Written approvals recorded" if not_agreed == 0 else f"Written approvals require review ({not_agreed} waiting)",
         "control": "Scope change control"},
        {"ok": len(approved_reports) > 0, "label": f"Report review recorded ({len(approved_reports)} approved)" if approved_reports else "No report approved yet (awaiting analyst sign-off)",
         "control": "CP-PUB-001"},
    ]

    return {
        "engine_version": RISK_ENGINE_VERSION,
        "policy_version": policies.VERSION,
        "fictional": True,
        "engagement": {
            "id": engagement["id"],
            "client_name": engagement["client_name"],
            "title": engagement["title"],
            "status": engagement["status"],
            "latest_cutoff": latest_cutoff,
            "cutoffs": cutoffs,
        },
        "cadence": cadence,
        "responsibilities": list(responsibilities),
        "starting_tab": starting_tab_for(responsibilities),
        "role_matrix": list(ROLE_FOCUS_MATRIX),
        "overview": {
            "counts": summary_counts,
            "items": risk_items,
        },
        "operations": {
            "workload_note": "Grouped by operational work category only — never by individual staff member. Missing hours remain Not recorded, never zero.",
            "workload_bars": workload_bars,
            "margin_series": margin_series,
            "counts": counts,
            "shared_finding": shared_finding,
        },
        "risk_compliance": {
            "items": risk_items,
            "controls_status": controls_status,
            "charter": charter,
            "shared_finding": shared_finding,
            "reports_count": len(rep_summaries),
            "approved_reports_count": len(approved_reports),
            "reports": [{"id": r["id"], "cutoff": r["cutoff"], "state": r["state"], "version": r["version"]} for r in rep_summaries],
        },
        "recommendations": rec_items,
        "progress": {
            "note": "Illustrative or client-stated goals only. Completing an action is tracked separately from outcome improvement.",
            "rows": progress_rows,
        },
    }
