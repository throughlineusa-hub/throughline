"""Render a self-contained, offline analyst preview from screened results only."""

from datetime import date, timedelta
from html import escape
from pathlib import Path


TITLES = {
    "R01": "Residential rentals", "R02": "Multifamily rentals",
    "A01": "Condominium common areas", "C01": "Commercial building",
    "M01-U": "Mixed-use · residential", "M01-A": "Mixed-use · commercial",
}
STAGES = {
    "response": "Request → acknowledgment", "assignment": "Request → assignment",
    "first_visit": "Assignment → first visit", "after_visit": "First visit → closure",
    "completion": "Request → closure",
}


def _value(n, suffix=""):
    return "Unknown" if n is None else f"{n:,}{suffix}"


def _money(cents):
    return "Unknown" if cents is None else f"${cents // 100:,}.{cents % 100:02}"


def _date(iso, days=0):
    d = date.fromisoformat(iso[:10]) + timedelta(days=days)
    return "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[d.month - 1] + f" {d.day}"


def _table(headings, rows):
    head = "".join(f'<th scope="col">{escape(name)}</th>' for name in headings)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(cell))}</td>" for cell in row) + "</tr>" for row in rows)
    return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def _stats(items):
    return '<div class="stats">' + "".join(
        f"<div><span>{title}</span><strong>{value}</strong><small>{detail}</small></div>"
        for title, value, detail in items
    ) + "</div>"


def _chart(samples):
    if len(samples) != 8:
        return '<div class="panel">Eight full intake weeks are required for a comparison.</div>'
    values = [r["median_hours"] for r in samples]
    scale = max([1] + [v for v in values if v is not None])
    bars = []
    for i, row in enumerate(samples):
        value = row["median_hours"]
        known = row["known"]
        label = _value(value) if known is not None else "Held"
        coverage = f'{known}/{row["eligible"]}' if known is not None else "—"
        bars.append(f"""<div class="bar {'recent' if i >= 4 else ''}">
            <b>{label}</b><i style="height:{(value or 0) / scale * 110:.2f}px"></i>
            <span>{_date(row['week'])}</span><small>{coverage}</small></div>""")
    if None in values:
        observation = (f"Only {8 - values.count(None)} of 8 weeks have a reportable median. "
                       "Check visit records and group sizes before comparing periods.")
    elif min(values[4:]) > max(values[:4]):
        observation = ("Each of the last four medians exceeds all four earlier ones. "
                       "Ask the coordinator whether access, scheduling or missing records could explain the gap. "
                       "If scheduling is the issue, test earlier follow-up and track open and reopened repairs.")
    else:
        observation = ("The latest four weeks do not all exceed the earlier four. "
                       "This comparison alone gives no reason to change follow-up.")
    return f"""<div class="panel">
        <div class="eyebrow">Eight-week comparison &nbsp; / &nbsp; median hours</div>
        <h2>Assignment to first visit</h2>
        <div class="bars">{''.join(bars)}</div>
        <p class="note">Week starting Monday · Known waits / closed repairs below each bar.
        Held means too few records, not zero hours.</p>
        <div class="question"><b>Should we follow up sooner?</b> &nbsp; {observation}</div></div>"""


def _maintenance(data, scope):
    weekly = [r for r in data["weekly"] if r["scope"] == scope and r["urgency"] == "routine"]
    times = {(r["week"], r["stage"]): r for r in data["intervals"]
             if r["scope"] == scope and r["urgency"] == "routine"}
    last = weekly[-1]
    week = last["week"]
    stats = _stats([
        ("New requests", last["requests"], f'{last["canceled"]} canceled'),
        ("Closed", last["closed"], "At the weekly cutoff"),
        ("Still open", last["open"], "From this intake week"),
        ("Reopened", last["reopened"], "Overlaps other statuses"),
    ])
    detail = []
    for key, label in STAGES.items():
        r = times.get((week, key))
        if r is None or r["status"] == "withheld":
            detail.append([label, "Withheld" if r else "Unknown", "—", "—"])
        else:
            detail.append([label, f'{r["known"]}/{r["eligible"]}', _value(r["median_hours"]), _value(r["p90_hours"])])
    stages = _table(["Interval", "Known", "Median", "P90"], detail)
    periods = [r for r in data["periods"] if r["scope"] == scope]
    comparison = _table(
        ["Four weeks of intake", "New", "Closed", "Open", "Canceled", "Reopened"],
        ([f'{_date(r["start_week"])} – {_date(r["stop_exclusive"], -1)}',
          r["requests"], r["closed"], r["open"], r["canceled"], r["reopened"]] for r in periods),
    )
    history = _table(
        ["Week of", "New", "Closed", "Open", "Canceled", "Reopened", "Missing visit / closed", "Missing %"],
        ([r["week"], r["requests"], r["closed"], r["open"], r["canceled"], r["reopened"],
          f'{r["missing_visit"]}/{r["closed"]}' if r["missing_visit"] is not None else "Withheld",
          _value(r["missing_visit_pct"], "%") if r["missing_visit"] is not None else "Withheld"]
         for r in reversed(weekly)),
    )
    visits = [times[r["week"], "first_visit"] for r in weekly[-8:] if (r["week"], "first_visit") in times]
    chart = _chart(visits if len(periods) == 2 else [])
    return f"""<p class="subtitle">Routine repairs &nbsp; / &nbsp; {_date(week)} – {_date(last["cutoff"], -1)}, 2026
        &nbsp; / &nbsp; Boston time</p>{stats}
        <div class="grid">{chart}<div class="panel">
        <div class="eyebrow">Latest intake week &nbsp; / &nbsp; hours</div>
        <h2>Time at each step</h2>{stages}
        <p class="note">Known / eligible. Response includes open work. Other intervals use closed requests.
        P90 is the time at or below which 90% of known waits fall. Do not add the medians.</p>
        </div></div>
        <div class="panel"><h2>What was still open at each weekly cutoff?</h2>{comparison}
        <p class="note">Files: requests.csv + events.csv. Each row adds four weekly counts.
        New = closed + open + canceled. Reopened overlaps these counts. Status is frozen just before the
        next Monday at midnight. Open counts exclude older work. Waits include weekends.
        A missing time does not prove a visit was missed. The comparison cannot establish cause.</p></div>
        <details><summary>Weekly status history · {len(weekly)} weeks of routine repairs</summary>{history}</details>"""


def _monthly(data, scope):
    rows = [r for r in data["monthly"] if r["scope"] == scope]
    basis = "homes" if rows[0]["basis"] == "homes" else "sq ft"
    area = basis == "sq ft"
    occupancy = _table(
        ["Month", "Leased" if area else "Occupied", "Vacant", "Unknown", "Known / total", "Occupancy", "Vacancy"],
        ([r["month"], _value(r["occupied"]), _value(r["vacant"]), _value(r["unknown"]),
          f'{r["known"]:,} / {r["stock"]:,}', _value(r["occupancy_pct"], "%"), _value(r["vacancy_pct"], "%")]
         for r in rows),
    )
    body = f"""<h2>Month-end occupancy · {basis}</h2>
        <p class="note">File: monthly.csv · Occupied or leased and vacant shares use known {basis} only.
        Unknown status is excluded from both rates.</p>{occupancy}"""
    if scope not in ("R01", "R02"):
        return '<section><p class="eyebrow">Separate measurement exercise · outside the proposed pilot</p>' + body + "</section>"
    def cycle(days, count):
        return "Withheld" if count is None else f"{_value(days)} ({count})"

    leasing = _table(
        ["Month", "Renewed / eligible", "Renewal", "Moves / homes", "Turnover", "Ready days (n)", "Lease days (n)", "Unleased"],
        ([r["month"], f'{r["renewed"]}/{r["expiring"]}' if r["expiring"] is not None else "Withheld",
          _value(r["renewal_pct"], "%") if r["expiring"] is not None else "Withheld",
          f'{r["move_outs"]}/{r["stock"]}', _value(r["turnover_pct"], "%"),
          cycle(r["days_to_ready"], r["made_ready"]), cycle(r["days_to_lease"], r["signed"]), r["unleased"]]
         for r in rows),
    )
    experience = []
    for r in rows:
        survey = ["Withheld"] * 3 if r["survey_status"] == "withheld" else [
            _value(r["satisfaction"], " / 5"), f'{r["responses"]}/{r["invitations"]}', _value(r["response_pct"], "%")]
        experience.append([r["month"], _money(r["rent_due_cents"]), _money(r["rent_collected_cents"]),
                           _value(r["collection_pct"], "%"), *survey])
    collections = _table(["Month", "Rent due", "Collected", "Collection", "Mean score", "Replies / invited", "Response"], experience)
    return f"""<section><div class="eyebrow">Optional property totals &nbsp; / &nbsp; {rows[0]["month"]} – {rows[-1]["month"]}</div>
        {body}<h2>Leasing and turnover</h2>
        <p class="note">Files: monthly.csv + durations.csv · Turnover uses move-outs and month-end homes.
        Median days from move-out to ready and listing to signature use completed cycles (n) only.
        Unleased listings are still open.</p>{leasing}
        <h2>Rent collection and resident experience</h2>
        <p class="note">File: monthly.csv · Property totals in USD. Collection = collected / due.
        Survey mean uses valid replies. Withheld groups do not contribute to comparisons.</p>{collections}</section>"""


def timeline(receipts):
    """Operational counts only. Property performance stays inside each dated report."""
    css = Path(__file__).with_name("report.css").read_text(encoding="utf-8")
    cards = []
    for i, r in enumerate(receipts):
        day = r["stop_exclusive"][:10]
        label = "Initial load" if i == 0 else "Weekly update"
        cards.append(f"""<a class="delivery" href="{day}/index.html">
            <span class="eyebrow">{label} · {r["layout"]}</span><h2>{day}</h2>
            <span>{r["requests"]:,} requests · {r["events"]:,} unique events</span>
            <span>{r["property_months"]} property months</span>
            <b>Open dated report &nbsp; →</b></a>""")
    audit = _table(
        ["Cutoff", "Event rows", "Copies removed", "Already stored", "Events added", "Requests added", "Months added"],
        ([_date(r["stop_exclusive"]), _value(r["event_rows"]), r["duplicates"],
          _value(r["events"] - r["new_events"]), _value(r["new_events"]), _value(r["new_requests"]),
          r["new_property_months"]] for r in receipts),
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ThroughLine · Fictional reporting history</title><style>{css}</style></head>
<body><header><div><b class="logo"><i></i>ThroughLine</b><span>Reporting history</span>
<strong>Fictional · Analyst preview</strong></div></header><main>
<div class="eyebrow">Property review &nbsp; / &nbsp; 2026</div>
<h1>What did we know that week?</h1>
<p class="subtitle">Each report uses records available before its Monday cutoff at 00:00 Boston time.</p>
<div class="deliveries">{''.join(cards)}</div>
<section><h2>How each delivery reconciles</h2>
<p class="note">Each file covers the full period to date. Subtract repeated rows and events already stored
to find what was added. The first load establishes the starting point.</p>{audit}
<p class="note">Counts cover file processing across the fictional firm. A property month is one reporting scope
for one completed calendar month. An event can update a request received in an earlier week.</p></section>
<footer>Fictional history · {receipts[-1]["rule_version"]} · Source: history.sqlite, import_history view.
Open a report to review one property or association at a time.</footer></main></body></html>
"""


def render(data, historical=False):
    tabs, panels, selectors = [], [], []
    for i, item in enumerate(data["scopes"]):
        scope = item["scope"]
        title = TITLES[scope]
        tabs.append(f'<input type="radio" name="scope" id="s{i}" {"checked" if not i else ""}>'
                    f'<label for="s{i}">{scope}<small>{title}</small></label>')
        selectors.append(f"#s{i}:checked ~ #p{i} {{ display:block }}")
        content = _maintenance(data, scope) if item["portfolio"] in ("rental", "condo") else ""
        if item["basis"] != "common_area":
            content += _monthly(data, scope)
        panels.append(f'<article id="p{i}"><h1>{title} · {scope}</h1>{content}</article>')
    css = Path(__file__).with_name("report.css").read_text(encoding="utf-8")
    batch = data["batch"]
    cutoff = batch["stop_exclusive"][:10]
    back = '<a class="back" href="../index.html">← Reporting history</a>' if historical else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ThroughLine · Fictional property review · {cutoff}</title><style>{css} {''.join(selectors)}</style></head>
<body><header><div><b class="logo"><i></i>ThroughLine</b><span>Property review</span>
<strong>Fictional · Analyst preview</strong></div></header>
<main>{back}<div class="eyebrow">Choose one scope &nbsp; / &nbsp; Cutoff {cutoff} · 00:00 Boston time, excluded</div>
<div class="switch">{''.join(tabs)}{''.join(panels)}</div>
<footer>Fictional data · {batch["rule_version"]} · Demonstration minimum: {batch["minimum_group"]} observations.
Measures with missing evidence are unknown. No verified benefit or incremental cost: return on investment unknown.
Internal exercise for analyst review only. No client results.</footer></main></body></html>
"""
