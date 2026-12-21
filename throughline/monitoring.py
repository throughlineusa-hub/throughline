"""Phase 2 KPI monitoring engine: deterministic rules over screened, verified results.

The engine never reads raw records. It receives the same screened snapshot that the
verified dated reports use (results.snapshot), so a withheld value can never reach an
alert. Every rule compares one property with its own earlier periods; no rule holds a
business target. Each check ends in one of these kinds:

- problem   an operational problem: the measure moved beyond the rule's setting
- missing   missing information: unknown, stale, conflicting or too little history
- withheld  a withheld result: too few records to report safely
- no_action evaluated, and nothing warrants an alert
- held      not evaluated because a data check failed for that property (see its alert)

To add a measure, add a rule to synthetic/monitoring-rules.json that names an existing
provider and method. To add an industry, register a provider that turns its screened
results into a series of periods; the methods, alert store and screens stay the same.
"""

import copy
import hashlib
import json
from datetime import date, timedelta
from decimal import Decimal

from . import database, report


RULES = database.ROOT / "synthetic" / "monitoring-rules.json"
KINDS = {
    "problem": "Operational problem", "missing": "Missing information", "withheld": "Withheld result",
    "no_action": "No action needed", "held": "Held for data checks",
}
ALERT_KINDS = ("problem", "missing", "withheld")
PRIORITIES = ("high", "medium", "low")
EDITABLE = ("enabled", "priority", "params")
SOURCE = "history.sqlite rebuilt at the cutoff, screened by results.py, matched to the verified report history/{day}/metrics.json"
DATA_CHECKS = {
    "data.maintenance": ("Data checks · weekly maintenance", "maintenance"),
    "data.monthly": ("Data checks · monthly totals", "monthly"),
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

PROVIDERS = {}
METHODS = {}


def provider(name):
    def register(function):
        PROVIDERS[name] = function
        return function
    return register


def method(name):
    def register(function):
        METHODS[name] = function
        return function
    return register


# ---- formatting: the same text on every machine ------------------------------------
def day_label(iso, days=0, year=False):
    d = date.fromisoformat(iso[:10]) + timedelta(days=days)
    return f"{MONTHS[d.month - 1]} {d.day}" + (f", {d.year}" if year else "")


def month_label(month):
    return f"{MONTHS[int(month[5:7]) - 1]} {month[:4]}"


def fmt(value, unit):
    if value is None:
        return "Unknown"
    if unit == "hours":
        return f"{value:.2f} h"
    if unit == "%":
        return f"{value:.1f}%"
    if unit == "days":
        return f"{value:g} day{'' if value == 1 else 's'}"
    if unit == "/ 5":
        return f"{value:.2f} / 5"
    return f"{value:g} {unit}"


def change_unit(unit):
    return {"%": " points", "hours": " h", "days": " days", "/ 5": " points"}.get(unit, f" {unit}")


def amount(value, unit):
    text = f"{abs(value):.2f}".rstrip("0").rstrip(".")
    suffix = change_unit(unit)
    if text == "1" and suffix in (" days", " points"):
        suffix = suffix[:-1]  # 1 day, 1 point
    return text + suffix


# ---- rules -----------------------------------------------------------------------
def load_rules(path=RULES):
    data = json.loads(path.read_text(encoding="utf-8"))
    ids = [r["id"] for r in data["rules"]]
    if len(set(ids)) != len(ids) or set(ids) & set(DATA_CHECKS):
        raise ValueError("monitoring rules: rule ids must be unique and not reuse a data check id")
    for rule in data["rules"]:
        if rule["method"] not in METHODS or rule["source"]["provider"] not in PROVIDERS:
            raise ValueError(f"monitoring rules: {rule['id']} names an unknown method or provider")
        _check(rule, rule)
    return data


WHOLE = ("weeks", "recent", "baseline_months", "trend_moves", "long_moves", "long_better")


def _check(rule, setting):
    """Settings must stay inside the rule file's own limits."""
    if not isinstance(setting, dict) or any(not isinstance(setting.get(k, {}), dict) for k in ("priority", "params")):
        raise ValueError(f"{rule['id']}: settings, priority and params must be objects")
    if not isinstance(setting.get("enabled", True), bool):
        raise ValueError(f"{rule['id']}: enabled must be true or false")
    for kind, level in (setting.get("priority") or {}).items():
        if kind not in ALERT_KINDS or level not in PRIORITIES:
            raise ValueError(f"{rule['id']}: priority must map problem, missing or withheld to high, medium or low")
    for name, value in (setting.get("params") or {}).items():
        low, high = rule["limits"].get(name, (None, None))
        if low is None or isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
            raise ValueError(f"{rule['id']}: {name} must be a number from {low} to {high}")
        if name in WHOLE and value != int(value):
            raise ValueError(f"{rule['id']}: {name} must be a whole number")
    params = dict(rule["params"], **(setting.get("params") or {}))
    if rule["method"] == "separated_periods" and not 1 <= params["recent"] < params["weeks"]:
        raise ValueError(f"{rule['id']}: recent weeks must be fewer than the weeks compared")


def effective(defaults, settings):
    """Overlay one organization's saved settings on the fictional rule file."""
    rules = []
    for rule in defaults["rules"]:
        setting = settings.get(rule["id"], {})
        _check(rule, setting)
        if set(setting) - set(EDITABLE):
            raise ValueError(f"{rule['id']}: only {', '.join(EDITABLE)} can be changed")
        merged = copy.deepcopy(rule)
        merged["enabled"] = setting.get("enabled", rule["enabled"])
        merged["priority"] = dict(rule["priority"], **(setting.get("priority") or {}))
        merged["params"] = dict(rule["params"], **{k: (int(v) if k in WHOLE else v)
                                                      for k, v in (setting.get("params") or {}).items()})
        rules.append(merged)
    return {"version": defaults["version"], "rules": rules}


# Raise when a code change alters what an already evaluated cutoff produces (wording or calculation),
# so earlier evidence is kept under the old version instead of being rewritten.
ENGINE = "2026-12-21.5"


def fingerprint(rules, engine=ENGINE):
    """Identifies the exact settings and engine version an evaluation used, so its evidence can be compared later."""
    text = json.dumps({"engine": engine, "rules": rules}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


# ---- series providers: screened results to periods ------------------------------------
def calendar(batch):
    """Every complete intake week before the cutoff, oldest first."""
    start, stop = date.fromisoformat(batch["first_week"]), date.fromisoformat(batch["stop_exclusive"][:10])
    weeks = []
    while start + timedelta(days=7) <= stop:
        weeks.append(start.isoformat())
        start += timedelta(days=7)
    return weeks


@provider("weekly_interval")
def weekly_interval(snap, rule, scope):
    src, minimum = rule["source"], snap["batch"]["minimum_group"]
    rows = {(r["work_type"], r["week"]): r for r in snap["weekly"]
            if r["scope"] == scope and r["urgency"] == src["urgency"]}
    times = {(r["work_type"], r["week"]): r for r in snap["intervals"]
             if r["scope"] == scope and r["urgency"] == src["urgency"] and r["stage"] == src["stage"]}
    portfolio = next(s["portfolio"] for s in snap["scopes"] if s["scope"] == scope)
    for work_type in sorted({key[0] for key in rows} or {"common_repair" if portfolio == "condo" else "repair"}):
        points = []
        for week in calendar(snap["batch"]):
            row, time = rows.get((work_type, week)), times.get((work_type, week))
            point = {"period": week, "label": day_label(week), "value": None, "status": "known", "cause": None,
                     "detail": None}
            if row is None:
                point.update(status="withheld", cause="small_group",
                             reason=f"fewer than {minimum} requests in this intake week")
            else:
                point["detail"] = {k: row[k] for k in ("requests", "closed", "open", "canceled", "reopened", "missing_visit")}
                if time is None or row["closed"] < minimum:
                    point.update(status="withheld", cause="small_group",
                                 reason=f"{row['closed']} closed requests, fewer than {minimum}")
                elif time["status"] == "withheld":
                    point.update(status="withheld", cause="coverage",
                                 reason=f"fewer than {minimum} of the {time['eligible']} closed requests have a recorded visit time")
                elif time["status"] == "unknown":
                    point.update(status="unknown", cause="coverage",
                                 reason=f"none of {time['eligible']} closed requests has a recorded time")
                else:
                    point.update(value=time["median_hours"], known=time["known"], eligible=time["eligible"],
                                 p90=time["p90_hours"])
            points.append(point)
        yield work_type.replace("_", " "), points


@provider("weekly_open")
def weekly_open(snap, rule, scope):
    """Requests from each intake week still open at that week's own cutoff (same lag for every week)."""
    src, minimum = rule["source"], snap["batch"]["minimum_group"]
    rows = {(r["work_type"], r["week"]): r for r in snap["weekly"]
            if r["scope"] == scope and r["urgency"] == src["urgency"]}
    portfolio = next(s["portfolio"] for s in snap["scopes"] if s["scope"] == scope)
    for work_type in sorted({key[0] for key in rows} or {"common_repair" if portfolio == "condo" else "repair"}):
        points = []
        for week in calendar(snap["batch"]):
            row = rows.get((work_type, week))
            point = {"period": week, "label": day_label(week), "value": None, "status": "known", "cause": None,
                     "detail": None}
            if row is None:
                point.update(status="withheld", cause="small_group",
                             reason=f"fewer than {minimum} requests in this intake week")
            else:
                point["detail"] = {k: row[k] for k in ("requests", "closed", "open", "canceled", "reopened", "missing_visit")}
                point["value"] = row["open"]
            points.append(point)
        yield work_type.replace("_", " "), points


def _month_after(month):
    year, number = int(month[:4]), int(month[5:7])
    return f"{year + number // 12}-{number % 12 + 1:02d}"


MONTHLY_PARTS = {
    "occupancy_pct": ("occupied", "known"), "vacancy_pct": ("vacant", "known"),
    "renewal_pct": ("renewed", "expiring"), "turnover_pct": ("move_outs", "stock"),
    "collection_pct": ("rent_collected_cents", "rent_due_cents"), "satisfaction": ("responses", "invitations"),
    "days_to_lease": ("signed", None), "days_to_ready": ("made_ready", None),
}


@provider("monthly")
def monthly(snap, rule, scope):
    field, count = rule["source"]["field"], rule["source"].get("count")
    rows = {r["month"]: r for r in snap["monthly"] if r["scope"] == scope}
    # Applicability comes from the portfolio rule, not the presence of non-null values.
    if not rows:
        yield None, []
        return
    month, last, points = min(rows), max(rows), []
    while month <= last:
        row = rows.get(month)
        point = {"period": month, "label": month_label(month), "value": None, "status": "known", "cause": None}
        if row is None:
            point.update(status="unknown", cause="coverage", reason="no monthly row was supplied")
        else:
            top, bottom = MONTHLY_PARTS[field]
            point["detail"] = {"numerator": row[top], "denominator": row[bottom] if bottom else None}
            value = row[field]
            if field == "satisfaction" and row["survey_status"] != "known":
                point.update(status=row["survey_status"], cause="small_group" if row["survey_status"] == "withheld" else "coverage",
                             reason="fewer than 5 replies; withheld" if row["survey_status"] == "withheld"
                             else "no survey totals were supplied")
            elif value is not None:
                point["value"] = value
            elif field == "collection_pct" and row["rent_due_cents"] is None:
                point.update(status="unknown", cause="coverage", reason="no rent totals were supplied for the month")
            elif count and row[count] is None:
                point.update(status="withheld", cause="small_group",
                             reason="not reportable: not supplied, or withheld because fewer than 5 records")
            else:
                point.update(status="unknown", cause="coverage", reason="no value for the month")
        points.append(point)
        month = _month_after(month)
    yield None, points


# ---- evaluation methods -------------------------------------------------------------
def _held(rule, points, needed, noun):
    """A comparison that cannot be made. Small groups are withheld; other gaps are missing information."""
    gaps = [p for p in points if p["status"] != "known"]
    small = sum(p["cause"] == "small_group" for p in gaps)
    kind = "withheld" if small > len(gaps) - small else "missing"
    reportable = needed - len(gaps)
    listed = "; ".join(f"{p['label']}: {p.get('reason', p['status'])}" for p in gaps)
    return kind, gaps, reportable, listed


def _insufficient(rule, points, needed, noun):
    have = len(points)
    return {
        "kind": "missing", "reason": "insufficient_history",
        "title": f"Not enough history: {have} of {needed} {noun} available",
        "what": f"The rule compares {needed} {noun}; only {have} are in the reporting history so far.",
        "why": "The comparison needs a full baseline before it can say anything about a change.",
        "current": None, "baseline": None, "change": {"direction": "unknown", "display": "Not compared"},
        "completeness": f"{have} of {needed} {noun} in history.",
    }


def _difference(left, right):
    """Compare reported decimals without binary subtraction changing equality at a margin."""
    return float(Decimal(str(left)) - Decimal(str(right)))


@method("separated_periods")
def separated_periods(rule, points, snap, scope, subject):
    p = rule["params"]
    n, r, unit = int(p["weeks"]), int(p["recent"]), rule["unit"]
    noun = "weekly medians" if rule["source"]["provider"] == "weekly_interval" else "weekly counts"
    if len(points) < n:
        return _insufficient(rule, points, n, "intake weeks")
    window = points[-n:]
    earlier, recent = window[:-r], window[-r:]
    period = (f"{day_label(window[0]['period'])} – {day_label(window[-1]['period'], 6, year=True)}")
    base = {"earlier": f"{day_label(earlier[0]['period'])} – {day_label(earlier[-1]['period'], 6)}",
            "recent": f"{day_label(recent[0]['period'])} – {day_label(recent[-1]['period'], 6)}"}
    result = {"period": period, "periods": base, "series": window, "split": len(earlier)}
    # Open and reopened counts at each week's own cutoff, summed per period (review_periods).
    totals = []
    for part in (earlier, recent):
        rows = [q["detail"] for q in part if q.get("detail")]
        totals.append(None if len(rows) < len(part) else {k: sum(row[k] for row in rows)
                                                          for k in ("requests", "closed", "open", "canceled", "reopened")})
    result["supporting"] = [{"label": f"{name} · {base[key]}",
                             "value": (f"{t['open']} of {t['requests']} still open at the weekly cutoffs · "
                                       f"{t['closed']} closed · {t['canceled']} canceled · {t['reopened']} reopened")
                             if t else "Not available: a week in this period was too small to report"}
                            for name, key, t in (("Earlier", "earlier", totals[0]), ("Recent", "recent", totals[1]))]
    result["counts"] = {"earlier": totals[0], "recent": totals[1]}
    latest = window[-1]
    result["current"] = {"label": f"Week of {latest['label']}", "value": latest["value"], "display": fmt(latest["value"], unit)}
    if any(q["status"] != "known" for q in window):
        kind, gaps, reportable, listed = _held(rule, window, n, "weeks")
        result.update(kind=kind, reason="coverage" if kind == "missing" else "small_group",
                      title=(f"Comparison held: insufficient reporting coverage ({reportable} of {n} {noun} "
                             "reportable)" if kind == "missing" else
                             f"Comparison held: only {reportable} of {n} {noun} reportable"),
                      what=(f"Only {reportable} of the {n} {noun} for {rule['label'].lower()} can be reported, "
                            f"so the {n}-week comparison is held. Not reportable: {listed}."),
                      why=f"The rule needs all {n} {noun}. A withheld or unknown week is never treated as zero.",
                      baseline=None, change={"direction": "unknown", "display": "Not compared"},
                      completeness=f"{reportable} of {n} weeks reportable. {listed}.")
        return result
    early_values, recent_values = [q["value"] for q in earlier], [q["value"] for q in recent]
    result["baseline"] = {"label": f"Earlier {len(earlier)} weeks · {base['earlier']}",
                          "display": f"{fmt(min(early_values), unit)} to {fmt(max(early_values), unit)}",
                          "low": min(early_values), "high": max(early_values)}
    if rule["adverse"] == "up":
        gap, edge = _difference(min(recent_values), max(early_values)), max(early_values)
    else:
        gap, edge = _difference(min(early_values), max(recent_values)), min(early_values)
    if all("known" in q for q in window):
        known = sum(q["known"] for q in window)
        eligible = sum(q["eligible"] for q in window)
        result["completeness"] = (f"All {n} weekly medians reportable. {known} of {eligible} closed requests have a "
                                  f"recorded time ({eligible - known} missing).")
    else:
        result["completeness"] = (f"All {n} {noun} reportable. Each week counts its own intake at its own cutoff, "
                                  "so every week is measured after the same delay.")
    if gap > p["min_gap"]:
        pct = f" ({gap / edge * 100:.1f}%)" if edge else ""
        result.update(kind="problem", reason="sustained_change",
                      title=f"Sustained {'increase' if rule['adverse'] == 'up' else 'decrease'} in "
                            f"{rule['label'].split(' · ')[0].lower()}",
                      what=(f"Each of the last {r} {noun} ({fmt(min(recent_values), unit)} to "
                            f"{fmt(max(recent_values), unit)}) is {'above' if rule['adverse'] == 'up' else 'below'} "
                            f"all {len(earlier)} earlier weeks ({result['baseline']['display']})."),
                      change={"direction": rule["adverse"], "magnitude": round(gap, 2),
                              "display": (f"{'Up' if rule['adverse'] == 'up' else 'Down'}: the closest recent week is "
                                          f"{amount(gap, unit)}{pct} {'above the highest' if rule['adverse'] == 'up' else 'below the lowest'} "
                                          f"earlier week.")})
    else:
        result.update(kind="no_action", reason="within_settings",
                      title=f"No sustained change in {rule['label'].split(' · ')[0].lower()}",
                      what=f"The latest {r} weeks do not all sit beyond the earlier {len(earlier)} weeks.",
                      change={"direction": "none" if gap <= 0 else rule["adverse"], "magnitude": round(gap, 2),
                              "display": "Recent and earlier weeks overlap." if gap <= 0 else
                              f"Separated by {amount(gap, unit)}, within the {amount(p['min_gap'], unit)} setting."})
    return result


@method("monthly_range")
def monthly_range(rule, points, snap, scope, subject):
    p = rule["params"]
    b, moves, margin, unit = int(p["baseline_months"]), int(p["trend_moves"]), p["margin"], rule["unit"]
    need = max(b, moves) + 1
    if len(points) < need:
        return _insufficient(rule, points, need, "months")
    window = points[-need:]
    latest, base = window[-1], window[-(b + 1):-1]
    result = {"period": f"{window[0]['label']} – {latest['label']}", "series": window, "split": need - 1,
              "current": {"label": latest["label"], "value": latest["value"], "display": fmt(latest["value"], unit)}}
    if any(q["status"] != "known" for q in window):
        kind, gaps, reportable, listed = _held(rule, window, need, "months")
        shown = [q for q in gaps if q["status"] == "unknown"]
        result.update(kind=kind, reason="unknown_value" if kind == "missing" else "small_group",
                      title=(f"{rule['label']} unknown for {', '.join(q['label'] for q in shown)}: comparison held"
                             if kind == "missing" and shown else
                             f"{rule['label']} withheld for {', '.join(q['label'] for q in gaps)}: comparison held"),
                      what=(f"{rule['label']} cannot be compared across {result['period']}. {listed}. "
                            "The value is reported as unknown or withheld, never as zero."),
                       why=f"The rule needs all {need} months to check both the baseline and trend.",
                      baseline=None, change={"direction": "unknown", "display": "Not compared"},
                      completeness=f"{reportable} of {need} months reportable. {listed}.")
        return result
    down = rule["adverse"] == "down"
    values = [q["value"] for q in base]
    middle = _median(values)
    # Robust baseline: a baseline month far beyond the others on the adverse side would widen the range
    # and hide a later change. Set it aside when at least two baseline months remain.
    reach = Decimal(str(p.get("extreme_margins", 3))) * Decimal(str(margin))
    extreme = [q for q in base
               if Decimal(str(_difference(middle, q["value"]) if down else _difference(q["value"], middle))) > reach]
    kept = [q for q in base if q not in extreme]
    if extreme and len(kept) < 2:
        extreme, kept = [], base
    used = [q["value"] for q in kept]
    low, high = min(used), max(used)
    result["baseline"] = {"label": f"Previous {b} months · {base[0]['label']} – {base[-1]['label']}",
                          "display": f"{fmt(low, unit)} to {fmt(high, unit)} (median {fmt(middle, unit)})"
                                     + ("; set aside as extreme: " + ", ".join(f"{q['label']} {fmt(q['value'], unit)}"
                                                                              for q in extreme) if extreme else ""),
                          "low": low, "high": high, "median": middle}
    if extreme:
        result["baseline"]["set_aside"] = [q["period"] for q in extreme]
    beyond = _difference(low, latest["value"]) if down else _difference(latest["value"], high)
    breach = beyond > margin
    trail = points[-(moves + 1):]
    steps = [_difference(y["value"], x["value"]) for x, y in zip(trail, trail[1:])]
    total = _difference(trail[-1]["value"], trail[0]["value"])
    trend = all((s < 0) if down else (s > 0) for s in steps) and abs(total) >= margin
    notes = [f"All {need} months reportable. Baseline: {b} months; trend: {moves} moves."]
    season_notes = []
    # Seasonality: the same month last year also broke its own range in the same direction, and this year
    # is no worse than last year by more than the margin. Needs 12 + baseline + 1 months of history.
    seasonal, prior = False, None
    if len(points) >= 13 + b:
        prior, prior_base = points[-13], points[-13 - b:-13]
        if prior["status"] == "known" and all(q["status"] == "known" for q in prior_base):
            then = [q["value"] for q in prior_base]
            dipped = (_difference(min(then), prior["value"]) if down else _difference(prior["value"], max(then))) > margin
            worse = _difference(prior["value"], latest["value"]) if down else _difference(latest["value"], prior["value"])
            seasonal = dipped and worse <= margin
            season_notes.append(f"Same month last year ({prior['label']}): {fmt(prior['value'], unit)}"
                                + (", also beyond its own range" if dipped else "") + ".")
        else:
            season_notes.append(f"Same month last year ({prior['label']}) not compared: its months are not all known.")
    else:
        season_notes.append(f"Same month last year not compared: {len(points)} of {13 + b} months in history.")
    # Longer window: a slow slide over the last long_moves months, at least the margin in total in the adverse
    # direction, with at most long_better months that were not worse (founder decision, December 21, 2026).
    longer, long_total, better, span = False, None, 0, int(p.get("long_moves", 5))
    allowed = int(p.get("long_better", 0))
    # A latest month that reads as seasonal does not count toward a slide: measure up to the month before.
    stretch = points[-(span + 2):-1] if seasonal else points[-(span + 1):]
    if span > moves:
        if len(stretch) < span + 1 or any(q["status"] != "known" for q in stretch):
            have = sum(q["status"] == "known" for q in stretch)
            notes.append(f"Longer trend not checked: {have} of {span + 1} months known.")
        else:
            moved = [_difference(y["value"], x["value"]) for x, y in zip(stretch, stretch[1:])]
            long_total = _difference(stretch[-1]["value"], stretch[0]["value"])
            bumps = [m for m in moved if not ((m < 0) if down else (m > 0))]
            better = len(bumps)
            # A better month must be a small bump (less than the margin), not a swing that undoes the slide.
            swing = any(abs(m) >= margin for m in bumps)
            slid = ((long_total < 0) if down else (long_total > 0)) and abs(long_total) >= margin
            longer = slid and better <= allowed and not swing
            sign = "+" if long_total > 0 else "−" if long_total < 0 else ""
            notes.append(f"Longer trend{' (before the seasonal month)' if seasonal else ''}: {span} moves, "
                         f"net {sign}{amount(long_total, unit)}"
                         + ("; every move adverse." if longer and not better else
                            f"; {better} of {span} months not worse, within the {allowed} allowed." if longer else
                            f"; {better} of {span} months not worse, more than the {allowed} allowed." if slid and better > allowed else
                            f"; a better month moved {amount(max(abs(m) for m in bumps), unit)}, a swing rather than a small bump."
                            if slid else "."))
    notes += season_notes
    result["completeness"] = " ".join(notes)
    if seasonal and prior:
        result["seasonal"] = {"period": prior["period"], "value": prior["value"]}
    shift = _difference(latest["value"], middle)
    change = {"direction": "up" if shift > 0 else ("down" if shift < 0 else "none"), "magnitude": round(shift, 2),
              "display": (f"{'Up' if shift > 0 else 'Down' if shift < 0 else 'No change'} {amount(shift, unit)} from the "
                          f"baseline median" + (f"; {amount(beyond, unit)} {'below the lowest' if down else 'above the highest'} "
                                                f"baseline month" if beyond > 0 else "") + ".")}
    result["change"] = change
    range_counts = breach and not seasonal
    if range_counts or trend or longer:
        because = []
        if range_counts:
            because.append(f"{latest['label']} is {amount(beyond, unit)} {'below' if down else 'above'} every baseline "
                           f"month{' kept' if extreme else ''}, beyond the {amount(margin, unit)} setting")
        if trend:
            because.append(f"it moved {'down' if down else 'up'} in each of the last {moves} months, "
                           f"{amount(total, unit)} in total")
        elif longer:
            because.append(f"it moved {'down' if down else 'up'} over the last {span} months, "
                           f"{amount(long_total, unit)} in total"
                           + (f", with {better} better month{'s' if better > 1 else ''} along the way" if better else ""))
        title = (f"{rule['label']} {'fell' if down else 'rose'} beyond its recent range" if range_counts else
                 f"{rule['label']} {'fell' if down else 'rose'} {moves} months in a row" if trend or not better else
                 f"{rule['label']} {'slid down' if down else 'crept up'} over {span} months")
        result.update(kind="problem", reason="range_breach" if range_counts else "trend" if trend else "long_trend",
                      title=title,
                      what=f"{rule['label']} was {fmt(latest['value'], unit)} in {latest['label']}: " + " and ".join(because) + ".")
    elif seasonal:
        result.update(kind="no_action", reason="seasonal",
                      title=f"{rule['label']} matches the same month last year",
                      what=(f"{rule['label']} was {fmt(latest['value'], unit)} in {latest['label']}, beyond its recent "
                            f"range, but {prior['label']} was {fmt(prior['value'], unit)} and also beyond its own range. "
                            f"This year is not worse by more than {amount(margin, unit)}, so it reads as a seasonal pattern."),
                      why="A seasonal pattern is recorded, not alerted. It is still a pattern to understand, not proof "
                          "that nothing changed.")
    else:
        result.update(kind="no_action", reason="within_settings",
                      title=f"{rule['label']} within its recent range",
                      what=(f"{rule['label']} was {fmt(latest['value'], unit)} in {latest['label']}, "
                            f"compared with {result['baseline']['display']} in the previous {b} months."))
    return result


def _median(values):
    ordered = sorted(values)
    half = len(ordered) // 2
    return ordered[half] if len(ordered) % 2 else (ordered[half - 1] + ordered[half]) / 2


# ---- data checks: stale and conflicting records hold a property's findings --------------
def _valid_interval(row, minimum):
    known, missing = row["known"], row["missing"]
    if row["status"] == "withheld":
        return all(row[k] is None for k in ("known", "missing", "median_hours", "p90_hours"))
    if row["status"] == "unknown":
        return known == 0 and missing == row["eligible"] and row["median_hours"] is row["p90_hours"] is None
    return (row["status"] == "known" and known is not None and known >= minimum and missing is not None
            and missing >= 0 and known + missing == row["eligible"] and row["median_hours"] is not None
            and row["p90_hours"] is not None and min(row["median_hours"], row["p90_hours"]) >= 0)


def data_checks(snap, scope):
    """Reconcile the screened figures for one property. Returns {family: [problems]} with an entry per family."""
    weeks = calendar(snap["batch"])
    weekly = [r for r in snap["weekly"] if r["scope"] == scope]
    monthly = [r for r in snap["monthly"] if r["scope"] == scope]
    found = {}
    portfolio = next(s["portfolio"] for s in snap["scopes"] if s["scope"] == scope)
    if weekly or portfolio in ("rental", "condo"):
        problems = []
        by_group = {(r["work_type"], r["urgency"], r["week"]): r for r in weekly}
        if len(by_group) != len(weekly):
            problems.append(("conflicting", "duplicate intake group"))
        if not weekly or (weeks and not any(r["week"] == weeks[-1] and r["urgency"] == "routine" for r in weekly)):
            problems.append(("stale", "latest routine intake week unavailable"))
        for r in weekly:
            if (r["week"] >= snap["batch"]["stop_exclusive"][:10]
                    or r["cutoff"][:10] != (date.fromisoformat(r["week"]) + timedelta(days=7)).isoformat()
                    or r["requests"] < snap["batch"]["minimum_group"]
                    or min(r["closed"], r["open"], r["canceled"], r["reopened"]) < 0
                    or r["reopened"] > r["requests"]):
                problems.append(("conflicting", "inconsistent cohort, status or cutoff"))
            if r["closed"] + r["open"] + r["canceled"] != r["requests"]:
                problems.append(("conflicting", f"week of {day_label(r['week'])}: {r['requests']} new requests but "
                                                f"{r['closed']} closed + {r['open']} open + {r['canceled']} canceled"))
            if r["missing_visit"] is not None and not 0 <= r["missing_visit"] <= r["closed"]:
                problems.append(("conflicting", f"week of {day_label(r['week'])}: missing visit count outside 0 to closed"))
        sums = {}
        for r in weekly:
            sums.setdefault((r["work_type"], r["urgency"]), []).append(r)
        for period in (p for p in snap["periods"] if p["scope"] == scope):
            rows = [r for r in sums.get((period["work_type"], period["urgency"]), [])
                    if period["start_week"] <= r["week"] and r["cutoff"] <= period["stop_exclusive"]]
            if len(rows) != 4 or any(sum(r[k] for r in rows) != period[k]
                                      for k in ("requests", "closed", "open", "canceled", "reopened")):
                problems.append(("conflicting", f"four weeks from {day_label(period['start_week'])}: period totals differ "
                                                "from the sum of the weekly rows"))
        seen = set()
        for r in snap["intervals"]:
            if r["scope"] != scope:
                continue
            group = (r["work_type"], r["urgency"], r["week"])
            row = by_group.get(group)
            key = group + (r["stage"],)
            if not row or key in seen or r["stage"] not in report.STAGES:
                problems.append(("conflicting", "duplicate or unmatched interval"))
                continue
            seen.add(key)
            eligible = row["closed"] + (row["open"] if r["stage"] == "response" else 0)
            if r["eligible"] != eligible or not _valid_interval(r, snap["batch"]["minimum_group"]):
                problems.append(("conflicting", f"week of {day_label(r['week'])}: interval coverage does not reconcile"))
        for key, row in by_group.items():
            for stage in report.STAGES:
                if (row["closed"] or (stage == "response" and row["open"])) and key + (stage,) not in seen:
                    problems.append(("conflicting", "missing interval for a reportable cohort"))
        found["maintenance"] = problems
    if monthly or portfolio != "condo":
        problems = []
        cutoff = snap["batch"]["stop_exclusive"][:7]
        expected = f"{int(cutoff[:4]) - (cutoff[5:7] == '01')}-{(int(cutoff[5:7]) - 2) % 12 + 1:02d}"
        months = sorted(r["month"] for r in monthly)
        if not months or months[-1] < expected:
            problems.append(("stale", f"missing {month_label(expected)} totals before this cutoff"))
        if ((months and months[-1] > expected) or
                any(_month_after(a) != b for a, b in zip(months, months[1:]))):
            problems.append(("conflicting", "duplicate, missing or unfinished monthly period"))
        for r in monthly:
            if r["known"] != r["occupied"] + r["vacant"] or min(r["occupied"], r["vacant"], r["unknown"]) < 0:
                problems.append(("conflicting", "known stock differs from occupied plus vacant"))
            if (r["rent_due_cents"] is None) != (r["rent_collected_cents"] is None):
                problems.append(("conflicting", "incomplete property rent totals"))
            if r["stock"] is not None and r["occupied"] + r["vacant"] + r["unknown"] != r["stock"]:
                problems.append(("conflicting", f"{month_label(r['month'])}: occupied + vacant + unknown "
                                                f"({r['occupied'] + r['vacant'] + r['unknown']:,}) differs from the stock "
                                                f"({r['stock']:,})"))
            if r["expiring"] is not None and r["renewed"] is not None and r["renewed"] > r["expiring"]:
                problems.append(("conflicting", f"{month_label(r['month'])}: more renewals than eligible leases"))
        found["monthly"] = problems
    return found


def _data_finding(snap, scope, family, problems, cutoff):
    rule = next(k for k, (_, f) in DATA_CHECKS.items() if f == family)
    label = DATA_CHECKS[rule][0]
    stale = [d for kind, d in problems if kind == "stale"]
    conflicting = [d for kind, d in problems if kind == "conflicting"]
    base = {"rule": rule, "kpi": "data_quality", "label": label, "family": family, "subject": None,
            "period": f"Records before {day_label(cutoff, year=True)}", "series": [], "split": 0,
            "current": None, "baseline": None, "change": {"direction": "unknown", "display": "Not compared"}}
    if not problems:
        return dict(base, kind="no_action", reason="reconciled", title=f"{label}: records reconcile",
                    what="Counts reconcile and the latest period is present.", completeness="All checks passed.")
    reason = "conflicting" if conflicting else "stale"
    title = (f"{label}: conflicting totals" if conflicting else f"{label}: records are stale")
    return dict(base, kind="missing", reason=reason, title=title,
                what=("The screened figures do not reconcile or are out of date, so every "
                      "comparison for this property is held. "
                      + " ".join(f"{d[0].upper()}{d[1:]}." for d in stale + conflicting)),
                why="Findings are held on incomplete, stale or conflicting records until the source is reconciled.",
                completeness=f"{len(conflicting)} conflicting and {len(stale)} stale check(s) failed.")


# ---- one complete evaluation --------------------------------------------------------
def evaluate(snap, rules):
    """Every check for every property in a screened snapshot, in a fixed order."""
    cutoff = snap["batch"]["stop_exclusive"]
    day = cutoff[:10]
    portfolios = {s["scope"]: s["portfolio"] for s in snap["scopes"]}
    findings = []
    for scope in (s["scope"] for s in snap["scopes"]):
        checks = data_checks(snap, scope)
        for family, problems in checks.items():
            findings.append(_finish(_data_finding(snap, scope, family, problems, cutoff), None, scope, day, rules))
        for rule in rules["rules"]:
            if not rule["enabled"] or portfolios[scope] not in rule["applies_to"]:
                continue
            for subject, points in PROVIDERS[rule["source"]["provider"]](snap, rule, scope):
                if any(checks.values()):
                    result = {"kind": "held", "reason": "data_check", "subject": subject,
                              "title": f"{rule['label']}: held until the data checks pass",
                              "what": "A data check failed for this property; see its data-check alert.",
                              "period": "", "series": [], "split": 0, "current": None, "baseline": None,
                              "change": {"direction": "unknown", "display": "Not compared"}, "completeness": ""}
                else:
                    result = METHODS[rule["method"]](rule, points, snap, scope, subject)
                findings.append(_finish(result, rule, scope, day, rules, subject))
    return findings


# Possible reasons for a gap, labeled as hypotheses in the Alert Center. None of them is a finding.
GAP_HYPOTHESES = {
    "conflicting": ["A delivery may have been edited, double-counted or cut at a different time than its totals.",
                    "Two systems may count the same records differently (for example, canceled work)."],
    "stale": ["The latest delivery may be late or may not include the most recent period.",
              "The property may have stopped reporting through this export."],
    "insufficient_history": ["The property or measure may be new to the reporting history.",
                             "Earlier periods may not have been delivered yet."],
    "missing": ["The source may not have supplied the records or totals for the period.",
                "The figures may be kept in another system or field that the export does not include.",
                "An absence of records is not evidence of zero activity."],
    "withheld": ["Too few records fell in the period to report safely; this is expected for a small property or a quiet week.",
                 "Work may be recorded under another work type or urgency for this property."],
}


def _finish(result, rule, scope, day, rules, subject=None):
    """Attach the investigation text so each alert explains itself."""
    rule_id = rule["id"] if rule else result["rule"]
    text = rule["text"] if rule else {}
    params = rule["params"] if rule else {}
    fill = dict(params, earlier=(params.get("weeks", 0) - params.get("recent", 0)))
    kind = result["kind"]
    priority = (rule["priority"].get(kind) if rule else ("medium" if kind != "no_action" else None))
    title = report.TITLES.get(scope, scope)
    evidence = {
        "what": result["what"],
        "where": f"{title} · {scope}" + (f" · {subject}" if subject else ""),
        "when": f"{result.get('period') or 'Reporting history'} · cutoff {day_label(day, year=True)} 00:00 Boston time, excluded",
        "current": result.get("current"), "baseline": result.get("baseline"), "change": result.get("change"),
        "calculation": text.get("calculation", "Reconciles the screened weekly and monthly figures: new = closed + open + "
                                               "canceled, period totals = weekly sums, known + missing times = eligible, "
                                               "occupied + vacant + unknown = stock, and the latest period is present."),
        "source": SOURCE.format(day=day),
        "completeness": result.get("completeness", ""),
        "limitations": [
            "Fictional records only. Thresholds are exercise settings, not targets.",
            "Screened results only: groups under five are withheld and never treated as zero.",
            "A comparison of periods shows a change, not its cause. Measure process steps, never individual staff.",
        ],
        "why": result.get("why") or (text.get("why", "").format(**fill) if kind == "problem" else
                                     "No rule setting was exceeded." if kind == "no_action" else ""),
        "hypotheses": text.get("hypotheses", []) if kind == "problem" else GAP_HYPOTHESES.get(
            result["reason"], GAP_HYPOTHESES.get(kind, [])),
        "steps": (text.get("steps", []) if kind == "problem" else
                  ["Check which records are missing or too small and whether the source can supply them.",
                   "Do not compare or report the held periods until they are complete."] if kind in ("missing", "withheld")
                  else []),
        "review_next": (text.get("review_next", "") if kind == "problem" else
                        f"{rule['label'] if rule else result['label']} again at the next cutoff, once the gap is filled."
                        if kind in ("missing", "withheld") else ""),
        "series": result.get("series", []), "split": result.get("split", 0),
        "supporting": result.get("supporting", []), "counts": result.get("counts"),
        "rule": {"id": rule_id, "version": rules["version"], "method": rule["method"] if rule else "data_checks",
                 "params": params, "unit": rule["unit"] if rule else None, "adverse": rule["adverse"] if rule else None},
    }
    return {
        "key": "|".join([rule_id, scope, subject or "", kind]),
        "rule": rule_id, "kpi": rule["kpi"] if rule else "data_quality",
        "label": rule["label"] if rule else result["label"], "family": rule["family"] if rule else result["family"],
        "scope": scope, "subject": subject, "kind": kind, "reason": result["reason"], "title": result["title"],
        "priority": priority, "cutoff": day, "evidence": evidence,
    }


def digest(finding):
    """A stable fingerprint of one finding's evidence."""
    text = json.dumps(finding["evidence"], sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
