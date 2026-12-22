"""Phase 4.5: the outcome check. One view comparing what a recommendation expected with what the records show.

It reads one accepted recommendation with an expected result, finds the value of the same measure for the agreed
month in the latest verified ledger, and says Met, Not met or Unknown. It shows the client's target separately,
because reaching the expected result and reaching the target are different questions. It never says the
recommendation worked: a before-and-after comparison cannot establish cause, and that sentence is always shown.

Continuous outcome tracking stays in Phase 5; this is one view for one finished engagement.
"""

from . import assessments, engagement_report, recommendations, reports, services

CAVEAT = ("This compares one month before with one month after. It does not show that the recommendation caused the "
          "change: prices, demand and other work also changed during these months.")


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
    if value is None:
        return "Unknown"
    return "Met" if (value >= expected if comparison == "at_least" else value <= expected) else "Not met"


def check(folder):
    """Every accepted recommendation with an expected result, compared with the verified records."""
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
