"""Buyer-facing calculations. Inputs are screened, restricted snapshots, never source records."""

from . import monitoring, report


def review(data, scope):
    """The dashboard equivalent of review.sql over an already verified snapshot."""
    days = set(monitoring.calendar(data["batch"])[-8:])
    def selected(row):
        return row["scope"] == scope and row["urgency"] == "routine" and row["week"] in days

    times = {(r["week"], r["work_type"]): r for r in data["intervals"]
             if selected(r) and r["stage"] == "first_visit" and r["status"] == "known"}
    fields = ["week", "requests", "closed", "open", "canceled", "reopened"]
    rows = []
    for row in reversed(data["weekly"]):
        if selected(row):
            t = times.get((row["week"], row["work_type"]), {})
            rows.append({k: row[k] for k in fields} | {
                "visit_times": t.get("known"), "median_h": t.get("median_hours"), "p90_h": t.get("p90_hours")})
    return {"columns": fields + ["visit_times", "median_h", "p90_h"], "rows": rows,
            "stop_exclusive": data["batch"]["stop_exclusive"]}


def _rank(n):
    return f"rank {n // 2 + 1}" if n % 2 else f"mean of ranks {n // 2} and {n // 2 + 1}"


def _weekly(data, day, urgency, stage):
    row = next((w for w in data["weekly"] if w["week"] == day and w["urgency"] == urgency), None)
    if not row or stage not in report.STAGES:
        raise LookupError
    intervals = {r["stage"]: r for r in data["intervals"] if r["week"] == day and r["urgency"] == urgency
                 and r["work_type"] == row["work_type"]}
    rows = [
        ["New requests", f"{row['closed']} closed + {row['open']} open + {row['canceled']} canceled",
         f"{row['requests']} total · {row['reopened']} reopened (overlap)"],
        ["Missing visit", "Closed without a visit ÷ closed" if row["missing_visit"] is None
         else f"{row['missing_visit']} ÷ {row['closed']} × 100",
         "Withheld" if row["missing_visit"] is None else f"{row['missing_visit_pct']}%"],
    ]
    for name, label in report.STAGES.items():
        t = intervals.get(name, {"status": "unknown"})
        if t["status"] != "known":
            rows.append([label, "Below reporting minimum" if t["status"] == "withheld" else "No recorded pair",
                         t["status"].title()])
            continue
        n = t["known"]
        rows.append([label, f"{n} of {t['eligible']} eligible · {t['missing']} missing. Median: {_rank(n)}; "
                     f"P90: rank {(9 * n + 9) // 10}.", f"{t['median_hours']} h median · {t['p90_hours']} h P90"])
    focus = intervals.get(stage, {"status": "unknown"})
    return dict(title=report.STAGES[stage], status=focus["status"],
                result=(f"{focus['median_hours']} h median" if focus["status"] == "known" else focus["status"].title()),
                period=f"{urgency.title()} · {row['work_type'].replace('_', ' ')} · {day} to {row['cutoff'][:10]} (excluded)",
                formula="Count each new request once. Subtract the first start from the first end, using final closure "
                        "for completion. Sort elapsed seconds, including weekends. P90 uses rank 90% × n rounded up. "
                        "Convert to hours, round half up to two decimals.",
                exclusions="Response includes open work. Other times use closed requests only. Omit missing endpoints, "
                           "cancellations and events at or after the weekly cutoff. Never add stage medians.",
                baseline="One intake week. Use the eight-week review for a comparison.", rows=rows)


def _review(data, scope):
    weeks = {r["week"]: r for r in review(data, scope)["rows"]}
    days = monitoring.calendar(data["batch"])[-8:]
    values = [weeks.get(d, {}).get("median_h") for d in days]
    n = sum(v is not None for v in values)
    rows = []
    for i, day in enumerate(days):
        row = weeks.get(day)
        detail = "Group unavailable"
        if row:
            count = row["visit_times"]
            detail = (f"{count} of {row['closed']} timed" if count is not None else "Time not reportable")
            detail += f" · {row['open']} of {row['requests']} open · {row['reopened']} reopened"
        rows.append([("Earlier" if i < 4 else "Recent") + " · " + day, detail,
                     "Held" if values[i] is None else f"{values[i]} h"])
    held = n != 8
    result = "Comparison held" if held else ("Review first visits" if min(values[4:]) > max(values[:4]) else "No action needed")
    baseline = f"{n} of 8 weeks reportable."
    if not held:
        baseline += f" Lowest recent: {min(values[4:])} h. Highest earlier: {max(values[:4])} h."
    return dict(title="Routine first visits", period=f"{days[0]} through the week of {days[-1]}", result=result,
                status="held" if held else "known", baseline=baseline,
                formula="Compare the four latest weekly medians with the four before them. Review only if the lowest "
                        "recent wait exceeds the highest earlier one. This fixed report is separate from editable alert rules.",
                exclusions="Closed requests with a recorded first assignment and visit only. Open and reopened counts "
                           "use each week's own cutoff; they are not today's backlog.", rows=rows)


def _monthly_rows(row, rental):
    units = "sq ft" if row["basis"] == "sq_ft" else "homes"
    def rate(label, top, bottom, field, suffix="", hidden=False):
        if hidden:
            return [label, "Below reporting minimum", "Withheld"]
        if row[top] is None or not row[bottom]:
            return [label, "Missing total or no denominator", "Unknown"]
        return [label, f"{row[top]:,} ÷ {row[bottom]:,} {suffix} × 100", monitoring.fmt(row[field], "%")]

    rows = [
        ["Stock", f"{row['occupied']:,} occupied or leased + {row['vacant']:,} vacant + {row['unknown']:,} unknown",
         f"{row['stock']:,} {units}"],
        rate("Occupancy", "occupied", "known", "occupancy_pct", units),
        rate("Vacancy", "vacant", "known", "vacancy_pct", units),
    ]
    if rental:
        rows.extend([
            rate("Renewal", "renewed", "expiring", "renewal_pct", "eligible", row["expiring"] is None),
            rate("Turnover", "move_outs", "stock", "turnover_pct", "homes"),
            rate("Collection", "rent_collected_cents", "rent_due_cents", "collection_pct", "cents due"),
        ])
        for label, count, field in (("Days to lease", "signed", "days_to_lease"),
                                    ("Make-ready", "made_ready", "days_to_ready")):
            n = row[count]
            rows.append([label, f"{n} completed cycles · {_rank(n)}" if n else "No reportable cycles",
                         monitoring.fmt(row[field], "days") if n is not None else "Withheld"])
        known = row["survey_status"] == "known"
        rows.append(["Satisfaction", f"{row['score_sum']} points ÷ {row['responses']} replies" if known else "No safe mean",
                     monitoring.fmt(row["satisfaction"], "/ 5") if known else row["survey_status"].title()])
        rows.append(rate("Survey response", "responses", "invitations", "response_pct", "invited",
                         row["survey_status"] == "withheld"))
    return rows


def _monthly(data, day, rental):
    row = next((r for r in data["monthly"] if r["month"] == day), None)
    if not row:
        raise LookupError
    rows = _monthly_rows(row, rental)
    gaps = sum(r[2] in ("Unknown", "Withheld") for r in rows)
    return dict(title="Property measures", period=day, rows=rows, status="partial" if gaps else "known",
                result=f"{len(rows) - gaps} of {len(rows)} measures reportable",
                formula="Divide each part by its labeled total. Round rates to one decimal and scores to two. "
                        "For days, sort completed cycles by duration, counting every cycle in each day group.",
                exclusions="Exclude unknown stock from occupancy and vacancy. Use move-outs over month-end stock for "
                           "turnover. Only aggregate sums enter rent and survey calculations." if rental else
                           "Exclude unknown stock from both rates. Compare only like units within this property.",
                baseline="Single completed month. Alert comparisons use their own prior months.")


def _check(data, record, query):
    body = record["body"]
    rule = body["rule"]
    if record["engine"] == monitoring.ENGINE:
        match = next((f for f in monitoring.evaluate(data, record["rules"]) if f["key"] == query["key"]), None)
        if not match or monitoring.digest(match) != record["digest"] or match["title"] != record["title"]:
            raise ValueError("stored finding differs from replay")
    rows = []
    monthly = {r["month"]: r for r in data["monthly"]}
    for point in body["series"]:
        day = point["period"]
        description = point.get("reason") or "No comparison input"
        if point["status"] == "known":
            if "known" in point:
                description = f"{point['known']} of {point['eligible']} closed timed · {_rank(point['known'])}"
            elif rule["id"] == "maintenance.open_work":
                d = point["detail"]
                description = f"{d['open']} of {d['requests']} still open at the week's cutoff · {d['closed']} closed"
            else:
                field = rule["id"].split(".")[-1]
                labels = {"occupancy": "Occupancy", "vacancy": "Vacancy", "renewal": "Renewal",
                          "turnover": "Turnover", "collection": "Collection", "days_to_lease": "Days to lease",
                          "make_ready": "Make-ready", "satisfaction": "Satisfaction"}
                description = next(r[1] for r in _monthly_rows(monthly[day], data["scopes"][0]["portfolio"] == "rental")
                                   if r[0] == labels[field])
        rows.append([day, description, monitoring.fmt(point["value"], rule["unit"])
                     if point["status"] == "known" else point["status"].title()])
    if not rows:
        rows.append(["Reconciliation", body["what"], body["completeness"] or "Held"])
    params = ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in rule["params"].items())
    return dict(title=record["title"], result=monitoring.KINDS[record["kind"]], status=record["kind"],
                period=body["when"], formula=body["calculation"], exclusions=body["completeness"] or body["what"],
                baseline=((body["baseline"] or {}).get("display", "Not compared") + " · " + body["change"]["display"]),
                reasoning=body["what"], rows=rows, recorded_at=record["recorded_at"],
                rule=f"{rule['id']} · {rule['version']} · {params or 'data checks'}",
                engine=record["engine"] or "Legacy Phase 2 · engine not saved", settings=query["settings"],
                replayed=record["engine"] == monitoring.ENGINE, digest=record["digest"])


def explain(data, stamp, view, query, record=None):
    scope, = data["scopes"]
    day = query.get("period")
    if view == "weekly":
        result = _weekly(data, day, query.get("urgency", "routine"), query.get("stage", "first_visit"))
    elif view == "monthly":
        result = _monthly(data, day, scope["portfolio"] == "rental")
    elif view == "review":
        if not data["weekly"]:
            raise LookupError
        result = _review(data, scope["scope"])
    else:
        result = _check(data, record, query)
    batch = data["batch"]
    source = ("requests.csv + events.csv" if view in ("weekly", "review") or result.get("rule", "").startswith(
        ("maintenance.", "data.maintenance")) else "scopes.csv + monthly.csv + durations.csv")
    origin = "Dated delivery" if query.get("as_of") else "Fixed demonstration"
    return dict(result, **stamp, scope=scope["scope"], cutoff=batch["stop_exclusive"],
                source=f"{origin} · {stamp['layout']} layout · {source}", calculation_version=batch["rule_version"],
                limitations=f"Fictional · groups below {batch['minimum_group']} are screened. Gaps are not zeros. "
                            "Thresholds are examples. A comparison cannot establish cause. Analyst review required.")
