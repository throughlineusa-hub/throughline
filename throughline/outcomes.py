"""Phase 4.5 & Phase 5 (TCLE): recommendation decision implementation (TL-CON-003), persistent outcome measurement
(TL-CON-004), delivery value & cost tracking (TL-CON-005), outcome check demonstration (TL-CON-012), and CP-RET-001
closeout archive handover verification.

Every record is append-only inside the engagement's reports.sqlite. Acceptance, implementation, observed improvement,
and demonstrated effectiveness are kept strictly separate. A before-and-after comparison never establishes causation,
and unknown values never become zero.
"""

from contextlib import closing
import re
from statistics import median

from . import assessments, engagement_report, recommendations, reports, services

CAVEAT = ("This compares one month before with one month after. It does not show that the recommendation caused the "
          "change: prices, demand and other work also changed during these months.")

IMPLEMENTATION_STATUSES = ("not_started", "in_progress", "implemented", "deferred", "abandoned")
IMPLEMENTATION_NOTE_CODES = (
    "planned", "work_started", "completed_as_planned", "completed_with_adjustments",
    "deferred_by_client", "abandoned_by_client", "blocked_resource", "blocked_dependency",
)
UNINTENDED_CONSEQUENCES = (
    "none_observed", "cost_increase", "capacity_strain", "quality_dip", "client_friction", "unknown_unassessed",
)
ALTERNATIVE_EXPLANATIONS = (
    "none_recorded", "market_demand_shift", "pricing_change", "seasonality",
    "unrelated_initiative", "staffing_change", "data_reclassification", "multiple_confounders",
)


def _error(status, message):
    raise reports.ReportError(status, message)


def _value(folder, engagement, measure, period):
    """The measure for one month from the latest verified cutoff that contains it, with where it came from."""
    for cutoff in reversed(services.cutoffs(folder)):
        data = services.figures(folder, cutoff)
        month = next((i for i, m in enumerate(data["months"]) if m["month"] == period), None)
        if month is None:
            continue
        data["months"] = data["months"][: month + 1]
        rows = {r["measure"]: r for r in engagement_report._performance(data, engagement)}
        row = rows.get(measure)
        return (row["current"] if row else None), cutoff, (row or {}).get("label"), (row or {}).get("unit")
    return None, None, None, None


def _compare(value, comparison, expected):
    if value is None or comparison is None or expected is None:
        return "Unknown"
    return "Met" if (value >= expected if comparison == "at_least" else value <= expected) else "Not met"


def _observed_direction(baseline, actual, comparison):
    if baseline is None or actual is None:
        return "unknown"
    if actual == baseline:
        return "unchanged"
    if comparison == "at_most":
        return "improved" if actual < baseline else "worsened"
    return "improved" if actual > baseline else "worsened"


def check(folder):
    """Every accepted recommendation with an expected result, compared with the verified records (TL-CON-012)."""
    info = services.marker(folder)
    out = []
    listing = reports.listing(folder)
    for report in listing["reports"]:
        for rec in recommendations.for_report(folder, report["id"]):
            current = rec["current"]
            if current["measure"] is None or current["decision"] not in recommendations.TAKEN_UP:
                continue
            base_report = reports.detail(folder, report["id"], current["report_version"])
            baseline = next((r for r in base_report["body"]["performance"] if r["measure"] == current["measure"]), None)
            actual, cutoff, label, unit = _value(folder, info["id"], current["measure"], current["by_period"])
            target = assessments.targets(folder).get((info["id"], current["measure"]))
            words = f"{assessments.COMPARISONS[current['comparison']]} {current['expected_value']:g}{'%' if (unit or (baseline or {}).get('unit')) == '%' else ''}"
            out.append({
                "recommendation": rec["id"], "version": current["version"], "action": current["action"],
                "decision_owner": current["decision_owner"], "response": recommendations.DECISIONS[current["decision"]],
                "suggestions": current["suggestions"], "measure": current["measure"],
                "label": label or (baseline or {}).get("label") or current["measure"], "unit": unit or (baseline or {}).get("unit"),
                "baseline": {"period": (baseline or {}).get("period"), "value": (baseline or {}).get("current"),
                             "report": report["id"], "version": current["report_version"], "cutoff": report["cutoff"]},
                "expected": {"comparison": current["comparison"], "value": current["expected_value"],
                             "period": current["by_period"], "text": words, "benefit": current["expected_benefit"],
                             "label": recommendations.HYPOTHESIS},
                "actual": {"value": actual, "period": current["by_period"], "cutoff": cutoff,
                           "text": "Unknown: that month is not in the verified records yet." if actual is None else None},
                "result": _compare(actual, current["comparison"], current["expected_value"]),
                "basis_outdated": current["report_outdated"],  # shown as a warning; the client answered on that version
                "target": assessments.target_status(actual, target and {k: v for k, v in target.items() if k != "replaces"}),
                "caveat": CAVEAT})
    return {"engagement": info["id"], "client": info["client_name"], "title": info["title"], "checks": out,
            "empty": None if out else "No accepted recommendation with an expected result has been recorded for this engagement."}


# ---------------------------------------------------------------------------
# TL-CON-003: Decision & implementation tracking (fictional local operational)
# ---------------------------------------------------------------------------

def record_implementation(folder, rec_id, version, status, owner, actor, note_code, review_date=None, evidence_ref=None):
    """Append an implementation status entry for an accepted, reviewed recommendation (TL-CON-003)."""
    if status not in IMPLEMENTATION_STATUSES:
        _error(400, f"implementation status must be one of {', '.join(IMPLEMENTATION_STATUSES)}")
    if note_code not in IMPLEMENTATION_NOTE_CODES:
        _error(400, f"note_code must be one of {', '.join(IMPLEMENTATION_NOTE_CODES)}")
    owner = str(owner or "").strip()
    if not 2 <= len(owner) <= 120:
        _error(400, "implementation owner must be 2 to 120 characters")
    if review_date is not None and not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])(?:-(0[1-9]|[12]\d|3[01]))?", str(review_date)):
        _error(400, "review_date must look like YYYY-MM or YYYY-MM-DD")
    found = recommendations.get(folder, rec_id)
    item = next((v for v in found["versions"] if v["version"] == version), None)
    if item is None:
        _error(404, "no such recommendation version")
    if not item["review"] or item["review"]["outcome"] != "reviewed":
        _error(409, "record implementation only after independent review")
    if item["decision"] not in recommendations.TAKEN_UP:
        _error(409, "record implementation only for a client-accepted recommendation")
    with closing(reports._db(folder)) as db, db:
        db.execute(
            "INSERT INTO rec_implementations (rec_id, version, status, owner, review_date, evidence_ref, note_code, recorded_by, at) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (rec_id, version, status, owner, review_date, (evidence_ref or None), note_code, actor, reports._now()),
        )
    return implementation_history(folder, rec_id=rec_id)


def implementation_history(folder, rec_id=None):
    """Return append-only implementation tracking records (TL-CON-003)."""
    with closing(reports._db(folder)) as db:
        if rec_id is not None:
            rows = [dict(r) for r in db.execute(
                "SELECT * FROM rec_implementations WHERE rec_id=? ORDER BY id", (rec_id,))]
        else:
            rows = [dict(r) for r in db.execute("SELECT * FROM rec_implementations ORDER BY id")]
    latest = {}
    for row in rows:
        latest[(row["rec_id"], row["version"])] = row
    return {"entries": rows, "latest": list(latest.values())}


# ---------------------------------------------------------------------------
# TL-CON-004: Persistent outcome measurement (fictional local operational)
# ---------------------------------------------------------------------------

def evaluate_outcome(folder, rec_id, actor, version=None,
                     unintended_consequences_code="unknown_unassessed",
                     alternative_explanations_code="none_recorded",
                     actual_override=None):
    """Compare a recommendation's baseline, expectation, actual verified result, and client goal, then persist (TL-CON-004).

    `actual_override` is reserved strictly for deterministic fictional test scenarios where a synthetic cutoff
    value is injected alongside an explicit cutoff label tuple `(value, period, cutoff)`.
    """
    if unintended_consequences_code not in UNINTENDED_CONSEQUENCES:
        _error(400, f"unintended_consequences_code must be one of {', '.join(UNINTENDED_CONSEQUENCES)}")
    if alternative_explanations_code not in ALTERNATIVE_EXPLANATIONS:
        _error(400, f"alternative_explanations_code must be one of {', '.join(ALTERNATIVE_EXPLANATIONS)}")

    info = services.marker(folder)
    found = recommendations.get(folder, rec_id)
    item = found["current"] if version is None else next((v for v in found["versions"] if v["version"] == version), None)
    if item is None:
        _error(404, "no such recommendation version")
    if item["measure"] is None:
        _error(400, "this recommendation has no stated quantitative measure to evaluate")

    base_report = reports.detail(folder, found["report_id"], item["report_version"])
    baseline_row = next((r for r in base_report["body"]["performance"] if r["measure"] == item["measure"]), None)
    baseline_value = (baseline_row or {}).get("current")
    baseline_period = (baseline_row or {}).get("period")

    if actual_override is not None:
        actual_value, actual_period, actual_cutoff = actual_override
    else:
        actual_value, actual_cutoff, _, _ = _value(folder, info["id"], item["measure"], item["by_period"])
        actual_period = item["by_period"]

    target_spec = assessments.targets(folder).get((info["id"], item["measure"]))
    target_eval = assessments.target_status(
        actual_value, target_spec and {k: v for k, v in target_spec.items() if k != "replaces"}
    )
    target_value = target_spec["value"] if target_spec else None
    target_status = target_eval["status"]
    remaining_gap = target_eval.get("gap")
    if remaining_gap is None and actual_value is not None and target_value is not None:
        remaining_gap = round(abs(target_value - actual_value), 4)

    expected_result = _compare(actual_value, item["comparison"], item["expected_value"])
    direction = _observed_direction(baseline_value, actual_value, item["comparison"])

    decision_status = item["decision"] or "no_response"
    impl_entries = [e for e in implementation_history(folder, rec_id=rec_id)["entries"] if e["version"] == item["version"]]
    impl_status = impl_entries[-1]["status"] if impl_entries else ("not_started" if decision_status in recommendations.TAKEN_UP else "unknown")

    reasons = []
    if actual_value is None:
        reasons.append("insufficient_evidence_missing_actual")
    if decision_status in recommendations.TAKEN_UP and impl_status in ("not_started", "abandoned"):
        reasons.append(f"accepted_but_{impl_status}")
    if impl_status == "implemented" and direction == "worsened":
        reasons.append("implemented_but_performance_worsened")
    if impl_status == "implemented" and expected_result == "Not met":
        reasons.append("expected_result_not_met")
    if expected_result == "Met" and target_status == "Not met":
        reasons.append("expected_met_but_client_goal_not_met")
    if direction == "improved" and (impl_status in ("not_started", "abandoned") or alternative_explanations_code in ("unrelated_initiative", "market_demand_shift", "pricing_change", "seasonality")):
        reasons.append("improved_with_unrelated_or_confounding_factor")
    if unintended_consequences_code not in ("none_observed", "unknown_unassessed"):
        reasons.append(f"unintended_consequence:{unintended_consequences_code}")

    needs_investigation = 1 if reasons else 0
    investigation_reason = "; ".join(reasons) if reasons else None

    with closing(reports._db(folder)) as db, db:
        cur = db.execute(
            "INSERT INTO outcome_evaluations (rec_id, version, decision_status, implementation_status, "
            "baseline_period, baseline_value, expected_comparison, expected_value, expected_period, "
            "actual_value, actual_period, actual_cutoff, expected_result, target_value, target_status, "
            "remaining_gap, observed_direction, causation_status, unintended_consequences_code, "
            "alternative_explanations_code, needs_investigation, investigation_reason, recorded_by, at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                rec_id, item["version"], decision_status, impl_status,
                baseline_period, baseline_value, item["comparison"], item["expected_value"], item["by_period"],
                actual_value, actual_period, actual_cutoff, expected_result, target_value, target_status,
                remaining_gap, direction, "unproven_before_after", unintended_consequences_code,
                alternative_explanations_code, needs_investigation, investigation_reason, actor, reports._now(),
            ),
        )
        row_id = cur.lastrowid
        row = dict(db.execute("SELECT * FROM outcome_evaluations WHERE id=?", (row_id,)).fetchone())
    row["caveat"] = CAVEAT
    row["demonstrated_effectiveness"] = False  # before-and-after alone never establishes causation
    row["hypothesis_label"] = recommendations.HYPOTHESIS
    return row


def list_outcome_evaluations(folder, rec_id=None):
    """List persisted outcome evaluations (TL-CON-004)."""
    with closing(reports._db(folder)) as db:
        if rec_id is not None:
            rows = [dict(r) for r in db.execute("SELECT * FROM outcome_evaluations WHERE rec_id=? ORDER BY id", (rec_id,))]
        else:
            rows = [dict(r) for r in db.execute("SELECT * FROM outcome_evaluations ORDER BY id")]
    for r in rows:
        r["caveat"] = CAVEAT
        r["demonstrated_effectiveness"] = False
    return {"evaluations": rows}


# ---------------------------------------------------------------------------
# TL-CON-005: Value and cost tracking (fictional local operational)
# ---------------------------------------------------------------------------

def record_economics(folder, engagement_id, period, activity_type, workflow_mode,
                     analyst_minutes, review_minutes, actor,
                     compute_cost_cents=0, external_fee_cents=0, is_estimate=True):
    """Record delivery effort and cost, keeping setup and recurring costs strictly separate (TL-CON-005)."""
    if activity_type not in ("setup", "recurring"):
        _error(400, "activity_type must be setup or recurring")
    if workflow_mode not in ("manual", "ai_assisted"):
        _error(400, "workflow_mode must be manual or ai_assisted")
    if not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", str(period)):
        _error(400, "period must look like YYYY-MM")
    for label, val in (("analyst_minutes", analyst_minutes), ("review_minutes", review_minutes),
                       ("compute_cost_cents", compute_cost_cents), ("external_fee_cents", external_fee_cents)):
        if not isinstance(val, int) or isinstance(val, bool) or val < 0:
            _error(400, f"{label} must be a non-negative integer")
    with closing(reports._db(folder)) as db, db:
        cur = db.execute(
            "INSERT INTO engagement_economics (engagement_id, period, activity_type, workflow_mode, "
            "analyst_minutes, review_minutes, compute_cost_cents, external_fee_cents, is_estimate, recorded_by, at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (engagement_id, period, activity_type, workflow_mode, analyst_minutes, review_minutes,
             compute_cost_cents, external_fee_cents, 1 if is_estimate else 0, actor, reports._now()),
        )
        row = dict(db.execute("SELECT * FROM engagement_economics WHERE id=?", (cur.lastrowid,)).fetchone())
    return row


def summarize_economics(folder, engagement_id=None, recurring_revenue_cents=None, hourly_rate_cents=None):
    """Summarize setup vs recurring economics and manual vs AI-assisted effort (TL-CON-005)."""
    with closing(reports._db(folder)) as db:
        if engagement_id is not None:
            rows = [dict(r) for r in db.execute(
                "SELECT * FROM engagement_economics WHERE engagement_id=? ORDER BY id", (engagement_id,))]
        else:
            rows = [dict(r) for r in db.execute("SELECT * FROM engagement_economics ORDER BY id")]

    def _bucket(subset):
        return {
            "count": len(subset),
            "analyst_minutes": sum(r["analyst_minutes"] for r in subset),
            "review_minutes": sum(r["review_minutes"] for r in subset),
            "total_minutes": sum(r["analyst_minutes"] + r["review_minutes"] for r in subset),
            "compute_cost_cents": sum(r["compute_cost_cents"] for r in subset),
            "external_fee_cents": sum(r["external_fee_cents"] for r in subset),
            "contains_estimates": any(r["is_estimate"] == 1 for r in subset),
        }

    setup = _bucket([r for r in rows if r["activity_type"] == "setup"])
    recurring_rows = [r for r in rows if r["activity_type"] == "recurring"]
    recurring = _bucket(recurring_rows)
    manual_totals = [r["analyst_minutes"] + r["review_minutes"] for r in recurring_rows if r["workflow_mode"] == "manual"]
    ai_totals = [r["analyst_minutes"] + r["review_minutes"] for r in recurring_rows if r["workflow_mode"] == "ai_assisted"]

    margin_pct = None
    margin_floor_met = "Unknown"
    if recurring_revenue_cents is not None and recurring_revenue_cents > 0 and hourly_rate_cents is not None:
        labor_cents = round((recurring["total_minutes"] / 60.0) * hourly_rate_cents)
        total_rec_cost = labor_cents + recurring["compute_cost_cents"] + recurring["external_fee_cents"]
        margin_pct = round(((recurring_revenue_cents - total_rec_cost) / recurring_revenue_cents) * 100.0, 2)
        margin_floor_met = "Met" if margin_pct >= 50.0 else "Below 50% floor"

    return {
        "setup": setup,
        "recurring": recurring,
        "effort_comparison": {
            "manual_count": len(manual_totals),
            "manual_median_minutes": median(manual_totals) if manual_totals else None,
            "ai_assisted_count": len(ai_totals),
            "ai_assisted_median_minutes": median(ai_totals) if ai_totals else None,
            "status": "Comparable" if (manual_totals and ai_totals) else "Unknown",
        },
        "recurring_margin_pct": margin_pct,
        "recurring_margin_floor_status": margin_floor_met,
        "note": "Setup and one-time fees are never counted as recurring revenue; estimates remain labeled.",
    }


# ---------------------------------------------------------------------------
# CP-RET-001: Closeout archive handover lock before Organizational Memory delete
# ---------------------------------------------------------------------------

def record_closeout_archive(folder, engagement_id, archive_digest, archive_ref, actor):
    """Record an immutable closeout archive handover receipt before working-copy deletion (CP-RET-001)."""
    if not archive_digest or len(str(archive_digest).strip()) < 8:
        _error(400, "archive_digest must be a valid fingerprint")
    if not archive_ref or len(str(archive_ref).strip()) < 3:
        _error(400, "archive_ref must name the delivered closeout archive")
    with closing(reports._db(folder)) as db, db:
        cur = db.execute(
            "INSERT INTO closeout_archives (engagement_id, archive_digest, archive_ref, handed_over_by, handed_over_at) "
            "VALUES (?,?,?,?,?)",
            (engagement_id, str(archive_digest).strip(), str(archive_ref).strip(), actor, reports._now()),
        )
        return dict(db.execute("SELECT * FROM closeout_archives WHERE id=?", (cur.lastrowid,)).fetchone())


def verify_deletion_allowed(folder, engagement_id):
    """Enforce CP-RET-001: refuse Organizational Memory deletion until a closeout archive receipt exists."""
    with closing(reports._db(folder)) as db:
        row = db.execute(
            "SELECT * FROM closeout_archives WHERE engagement_id=? ORDER BY id DESC LIMIT 1",
            (engagement_id,),
        ).fetchone()
    if row is None:
        return {
            "allowed": False,
            "control_id": "CP-RET-001",
            "reason": "Working-copy deletion is blocked until an immutable closeout archive handover receipt is recorded.",
            "receipt": None,
        }
    return {
        "allowed": True,
        "control_id": "CP-RET-001",
        "reason": "Immutable closeout archive handover verified; working-copy deletion may proceed.",
        "receipt": dict(row),
    }
