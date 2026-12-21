"""Independent fictional answers. No generator, deliveries, workspace or saved settings.

Run with python3 -m throughline.validation. Exit nonzero on a disagreement.
"""

import sqlite3
from collections import Counter
from contextlib import closing
from datetime import datetime, timedelta

from . import database, monitoring, results


def example(db):
    """Eight requests: six closed, one open at the boundary, one canceled. See the walkthrough."""
    database.initialize(db)
    db.row_factory = sqlite3.Row
    db.executescript("""
        INSERT INTO batches VALUES ('FICTIONAL','worked-example','2026-02-02',
                                    '2026-02-09T00:00:00-05:00',5,'standard',NULL);
        INSERT INTO weeks VALUES ('2026-02-02','2026-02-09T00:00:00-05:00');
        INSERT INTO scopes VALUES ('X','rental','homes',100);
        INSERT INTO monthly VALUES ('X','2026-01',73,17,10,10,7,6,6,3,5,200000,180000,20,5,21);
        INSERT INTO durations VALUES ('X','2026-01','to_lease',2,3), ('X','2026-01','to_lease',10,2),
                                     ('X','2026-01','to_lease',60,1), ('X','2026-01','make_ready',4,5);
    """)
    start = datetime.fromisoformat("2026-02-02T00:00:00-05:00")
    for i, wait in enumerate((0, 1, 2, 4, 10, None, None, None)):
        db.execute("INSERT INTO requests VALUES ('X', ?, '2026-02-02','repair','routine')", (str(i),))
        steps = [("created", 0)]
        if i == 7:
            steps.append(("canceled", 1))
        else:
            steps += [("acknowledged", 1), ("assigned", 2)]
            if wait is not None:
                steps.append(("visited", 2 + wait))
            steps.append(("completed", 168 if i == 6 else 14))
            if i == 0:
                steps += [("reopened", 15), ("completed", 20)]
        db.executemany("INSERT INTO events VALUES ('X', ?, ?, ?, ?)",
                       [(str(i), n, step, (start + timedelta(hours=h)).isoformat())
                        for n, (step, h) in enumerate(steps, 1)])
    return results.snapshot(db)


def check_calculations():
    with closing(sqlite3.connect(":memory:")) as db:
        data = example(db)
    cases = [
        (data["weekly"][0], dict(requests=8, closed=6, open=1, canceled=1, reopened=1, missing_visit=1,
                                 missing_visit_pct=16.7)),
        (data["monthly"][0], dict(known=90, occupancy_pct=81.1, vacancy_pct=18.9, renewal_pct=70, turnover_pct=6,
                                  days_to_lease=6, days_to_ready=4, collection_pct=90, satisfaction=4.2, response_pct=25)),
    ]
    stages = {r["stage"]: r for r in data["intervals"]}
    # After-visit durations in hours: 2, 8, 10, 11, 18. First visits: 0, 1, 2, 4, 10.
    for name, eligible, known, median, p90 in (("response", 7, 7, 1, 1), ("assignment", 6, 6, 2, 2),
                                             ("first_visit", 6, 5, 2, 10), ("after_visit", 6, 5, 10, 18),
                                             ("completion", 6, 6, 14, 20)):
        cases.append((stages[name], dict(eligible=eligible, known=known, median_hours=median, p90_hours=p90)))
    # Zero denominators: no rent due and no stock must give unknown rates, never 0% or 100%.
    with closing(sqlite3.connect(":memory:")) as db:
        example(db)
        db.execute("UPDATE monthly SET rent_due_cents=0, rent_collected_cents=0, occupied=0, vacant=0, unknown=100")
        empty = results.snapshot(db)["monthly"][0]
    cases.append((empty, dict(collection_pct=None, occupancy_pct=None, vacancy_pct=None)))
    for row, expected in cases:
        for k, v in expected.items():
            if row[k] != v:
                raise ValueError(f"Independent example: expected {k} {v}; got {row[k]}")
    return sum(len(expected) for _, expected in cases)


def check_services():
    """Phase 4.5: the services SQL and gross-margin check against small hand-worked examples (Fictional)."""
    from . import services
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.executescript(services.SCHEMA)
        db.executescript("""
            INSERT INTO batches VALUES (1, 'X', '2026-03-01', '2026-02-28', 'd', 'v', 't');
            INSERT INTO pl VALUES ('2026-01','revenue','A',1000000,1), ('2026-01','revenue','B',500000,1),
                                  ('2026-01','direct_labor','',600000,1), ('2026-01','subcontract','',150000,1),
                                  ('2026-02','revenue','A',1000000,1), ('2026-02','direct_labor','',400000,1),
                                  ('2026-02','subcontract','',0,1);
            INSERT INTO client_totals VALUES ('2026-01','total_revenue',1500000,1), ('2026-01','gross_profit',900000,1),
                                             ('2026-02','total_revenue',1000000,1), ('2026-02','gross_profit',600000,1);
            INSERT INTO jobs VALUES ('A1','A','2026-01',1000000,400000,0,1), ('B1','B','2026-01',500000,200000,150000,1),
                                    ('A2','A','2026-02',1000000,400000,0,1);
        """)
        months = {m["month"]: m for m in services._months(db, "2026-03-01")}
        # January: (15,000 − 6,000 − 1,500) ÷ 15,000 = 50%; the client's own: 9,000 ÷ 15,000 = 60%.
        # February: (10,000 − 4,000 − 0) ÷ 10,000 = 60%. Both months reconcile with the job list.
        cases = [(months["2026-01"]["gross_margin_pct"], 50.0), (months["2026-01"]["client_gross_margin_pct"], 60.0),
                 (months["2026-02"]["gross_margin_pct"], 60.0), (months["2026-01"]["reconciled"], 1)]
        db.execute("DELETE FROM jobs WHERE job='B1'")
        cases.append((services._months(db, "2026-03-01")[0]["reconciled"], 0))  # a missing job breaks reconciliation
    rule = services.load_rules()["rules"][0]
    for values, kind in (([41.15, 38.01, 36.21, 33.39], "problem"), ([38.01, 36.21, 33.39, 36.93], "no_action"),
                         ([45.42, 43.31, 41.15], "missing")):
        points = [dict(period=f"2026-{i + 1:02}", label=f"M{i + 1}", status="known", cause=None, value=v)
                  for i, v in enumerate(values)]
        cases.append((monitoring.METHODS[rule["method"]](rule, points, None, None, None)["kind"], kind))
    for actual, expected in cases:
        if actual != expected:
            raise ValueError(f"Services example: expected {expected}; got {actual}")
    return len(cases)


def scenarios():
    # The labels are specified independently of the direction and margin in the rule file.
    for name, base, adverse, favorable in (
        ("occupancy", 95, 92, 97), ("vacancy", 5, 8, 3), ("renewal", 70, 55, 88),
        ("days_to_lease", 12, 21, 3), ("turnover", 4, 7, 1), ("make_ready", 5, 10, 0),
        ("collection", 96, 93, 98), ("satisfaction", 4.1, 3.6, 4.6),
    ):
        for latest, expected in ((adverse, "problem"), (base, "no_action"), (favorable, "no_action"),
                                 (None, "missing"), ("small", "withheld")):
            yield "monthly." + name, [base, base, base, latest], expected, {}
    for values, expected, params in (
        ([94.7, 94.7, 94.7, 94.1], "no_action", {"margin": 0.6}),
        ([94.6, 94.4, 94.2, 94.0], "problem", {"margin": 0.6}),
        ([97, 96.5, 96, 95.6], "no_action", {}),
        ([97, 96.5, 96, 95.5], "problem", {}),
        ([96, 96, 96], "missing", {}),
        ([None, 95, 95, 95, 90], "missing", {"baseline_months": 2, "trend_moves": 4}),
        ([99, 98, 94, 96, 94], "no_action", {"baseline_months": 2, "trend_moves": 4}),
    ):
        yield "monthly.occupancy", values, expected, params
    for recent, expected, params in (
        ([13, 14, 15, 16], "problem", {}), ([13, 12, 14, 15], "no_action", {}),
        ([10, 10, 10, 90], "no_action", {}), ([None, 13, 14, 15], "missing", {}),
        (["small", 13, 14, 15], "withheld", {}), ([12.1, 13, 14, 15], "no_action", {"min_gap": 0.1}),
        ([12.11, 13, 14, 15], "problem", {"min_gap": 0.1}),
    ):
        yield "maintenance.first_visit", [10, 12, 11, 10] + recent, expected, params


def score():
    totals, disagreements = Counter(), []
    defaults = monitoring.load_rules()
    for name, values, expected, params in scenarios():
        rules = monitoring.effective(defaults, {name: {"params": params}})
        rule = next(r for r in rules["rules"] if r["id"] == name)
        points = []
        for i, v in enumerate(values):
            status = "withheld" if v == "small" else "unknown" if v is None else "known"
            points.append(dict(period=f"2026-01-{i+1:02}", label=str(i+1), known=6, eligible=6, status=status,
                               cause="small_group" if v == "small" else "coverage", value=v if status == "known" else None))
        result = monitoring.METHODS[rule["method"]](rule, points, None, None, None)
        actual = result["kind"]
        if actual != expected:
            disagreements.append((name, values, expected, actual))
        if actual in ("missing", "withheld"):
            totals[actual] += 1
        if expected == "problem":
            totals["detected" if actual == "problem" else "false_negative"] += 1
        elif actual == "problem":
            totals["false_positive"] += 1
        elif expected == actual == "no_action":
            totals["correct_quiet"] += 1
        totals["cases"] += 1
    return totals, disagreements


# ---- named business scenarios ---------------------------------------------------------
# Each case states two independent expectations, written by hand before running the engine:
#   by_rule  what the written rule says should happen (a disagreement is a defect);
#   reviewer what a careful analyst would want to see for the business question
#            (attention, quiet or held). When the two differ the rule works as written,
#            but the case shows a limitation of the rule itself. Limitations are reported
#            for founder review; they never change the rule automatically.
ATTENTION, QUIET, HELD = "attention", "quiet", "held"
REVIEW = {"problem": ATTENTION, "no_action": QUIET, "missing": HELD, "withheld": HELD}

CATALOG = [
    # name, category, rule, series (oldest first), params, by_rule, reviewer, note
    ("Steady occupancy", "Normal operating conditions", "monthly.occupancy",
     [95.0, 95.4, 94.8, 95.1], {}, "no_action", QUIET,
     "95.1% sits inside the 94.8-95.4% baseline and the months do not fall three times in a row."),
    ("Occupancy drops sharply", "Genuine operational deterioration", "monthly.occupancy",
     [95.0, 95.2, 94.9, 91.0], {}, "problem", ATTENTION,
     "91.0% is 3.9 points below the lowest baseline month (94.9%), more than the 1.5-point margin."),
    ("Occupancy slides three months running", "Gradual deterioration", "monthly.occupancy",
     [96.0, 95.4, 94.8, 94.2], {}, "problem", ATTENTION,
     "Each month is lower; the total fall of 1.8 points meets the 1.5-point margin."),
    ("Occupancy slides too slowly to notice", "Gradual deterioration", "monthly.occupancy",
     [96.4, 96.0, 95.6, 95.2, 94.8, 94.4], {}, "problem", ATTENTION,
     "The last three moves total only 1.2 points, but the longer trend sees five falling months totaling 2.0 "
     "points, at least the 1.5-point margin. (Missed before the founder's December 21 rule change.)"),
    ("A slide interrupted by one better month", "Gradual deterioration", "monthly.occupancy",
     [96.4, 96.0, 95.6, 95.8, 95.2, 94.8], {}, "problem", ATTENTION,
     "1.6 points lower over five months with one better month, which the longer trend now allows. "
     "(Missed before the founder's December 21 decision to allow one better month.)"),
    ("Bouncing month to month", "Temporary fluctuation", "monthly.occupancy",
     [96.4, 95.0, 96.2, 94.9, 96.1, 94.8], {}, "no_action", QUIET,
     "Ups and downs of about 1.3 points between 94.8% and 96.4%. The net fall is 1.6 points, but two months "
     "rose, more than the one allowed, and 94.8% is only 0.1 below the baseline: no slide, no alert."),
    ("A swing back is not a small bump", "Temporary fluctuation", "monthly.occupancy",
     [96.4, 96.1, 95.8, 94.0, 96.0, 94.8], {}, "no_action", QUIET,
     "Net 1.6 points lower with one better month, but that month rose 2.0 points, more than the 1.5 margin: "
     "a swing between about 94% and 96%, not a slow slide. 94.8% is inside the baseline."),
    ("One-month dip", "Temporary fluctuation", "monthly.occupancy",
     [95.0, 95.2, 95.1, 92.8], {}, "problem", ATTENTION,
     "At this cutoff nobody can know the dip is temporary; 2.2 points below the baseline deserves a look."),
    ("Dip recovers the next month", "Temporary fluctuation", "monthly.occupancy",
     [95.2, 95.1, 92.8, 95.0], {}, "no_action", QUIET,
     "95.0% is back inside the 92.8-95.2% baseline; the earlier alert stays for review, not deleted."),
    ("Occupancy improving", "Improving performance", "monthly.occupancy",
     [93.0, 93.8, 94.5, 95.6], {}, "no_action", QUIET,
     "Rising occupancy is the favorable direction; the rule raises nothing."),
    ("Make-ready time improving", "Improving performance", "monthly.make_ready",
     [9.0, 8.0, 7.0, 4.0], {}, "no_action", QUIET,
     "Shorter make-ready is favorable; a large favorable change is not an alert."),
    ("Every August dips", "Seasonal variation", "monthly.occupancy",
     [96.0, 96.2, 95.9, 93.6, 96.1, 96.0, 96.2, 96.1, 95.9, 96.0, 96.2, 96.1, 96.0, 96.2, 95.9, 93.5], {},
     "no_action", QUIET,
     "93.5% is 2.4 below the baseline, but last August was 93.6%, also beyond its own range, and this year is "
     "only 0.1 worse: recorded as seasonal, not alerted. (Flagged before the founder's rule change.)"),
    ("August dips further than last year", "Seasonal variation", "monthly.occupancy",
     [96.0, 96.2, 95.9, 93.6, 96.1, 96.0, 96.2, 96.1, 95.9, 96.0, 96.2, 96.1, 96.0, 96.2, 95.9, 91.0], {},
     "problem", ATTENTION,
     "Last August also dipped, but 91.0% is 2.6 points worse than last year's 93.6%, more than the 1.5 margin."),
    ("A dip with only one year of history", "Seasonal variation", "monthly.occupancy",
     [96.0, 96.2, 95.9, 93.5], {}, "problem", ATTENTION,
     "Without a year of history nobody can know the dip is seasonal; 2.4 points below the baseline deserves a look."),
    ("Survey with four replies", "Small sample sizes", "monthly.satisfaction",
     [4.1, 4.2, 4.0, "small"], {}, "withheld", HELD,
     "Fewer than five replies are withheld; no comparison and no hint of the value."),
    ("First visits in a tiny week", "Small sample sizes", "maintenance.first_visit",
     [20, 21, 19, 22, 30, "small", 31, 33], {}, "withheld", HELD,
     "One recent week is below the group minimum; the eight-week comparison is held."),
    ("July rent totals never arrived", "Missing and inconsistent records", "monthly.collection",
     [97.0, 96.8, None, 97.1], {}, "missing", HELD,
     "An unknown month holds the comparison; it is never read as 0% collected."),
    ("Latest month missing", "Missing and inconsistent records", "monthly.vacancy",
     [5.0, 5.2, 4.9, None], {}, "missing", HELD, "No latest value means nothing can be compared."),
    ("A 140-day lease-up", "Extreme values", "monthly.days_to_lease",
     [12, 14, 13, 140], {}, "problem", ATTENTION, "126 days beyond the baseline is flagged."),
    ("One extreme month hides a doubling", "Extreme values", "monthly.days_to_lease",
     [12, 140, 13, 30], {}, "problem", ATTENTION,
     "The baseline median is 13; 140 is 127 days beyond it, more than 3 margins (21), so it is set aside. "
     "30 days is then 17 above the highest kept month (13), beyond the 7-day margin. (Quiet before the rule change.)"),
    ("A high month that is not extreme", "Extreme values", "monthly.days_to_lease",
     [12, 30, 13, 34], {}, "no_action", QUIET,
     "30 is 17 days above the median 13, within 3 margins (21), so it stays in the baseline; 34 is 4 above it."),
    ("No rent due this month", "Zero denominators", "monthly.collection",
     [97.0, 96.8, 97.2, None], {}, "missing", HELD,
     "With zero rent due the SQL divides by NULLIF(0) and returns unknown, never 0% or 100% "
     "(checked against SQL in check_calculations)."),
    ("Fall exactly equal to the margin", "Threshold boundaries", "monthly.occupancy",
     [94.6, 94.4, 94.2, 94.0], {"margin": 0.6}, "problem", ATTENTION,
     "Three falls totaling exactly 0.6 points meet 'at least the margin'. Binary floating point "
     "once read this as 0.5999 and missed it."),
    ("Gap exactly equal to the margin", "Threshold boundaries", "monthly.occupancy",
     [95.0, 95.0, 95.0, 93.5], {}, "no_action", QUIET,
     "1.5 points below the baseline is not 'more than' 1.5, so the range test stays quiet. Note the trend "
     "test uses 'at least' the margin: the two edges differ, which the rule file should state plainly."),
    ("Recent weeks just above the earlier ones", "Threshold boundaries", "maintenance.first_visit",
     [10, 12, 11, 10, 12.01, 13, 14, 15], {}, "problem", ATTENTION,
     "Every recent week is above every earlier week by 0.01 h, more than the 0 h setting."),
    ("Occupancy up while collection falls", "Conflicting indicators", "monthly.collection",
     [97.0, 97.2, 96.9, 94.0], {}, "problem", ATTENTION,
     "Measures are checked one at a time; a strong occupancy month does not cancel a collection drop."),
    ("Occupancy up while collection falls (occupancy side)", "Conflicting indicators", "monthly.occupancy",
     [94.0, 94.5, 95.0, 96.0], {}, "no_action", QUIET, "The occupancy side of the same property is favorable."),
    ("Waits return after a quiet period", "Previously resolved problems recurring", "maintenance.first_visit",
     [18, 20, 19, 17, 31, 33, 30, 34], {}, "problem", ATTENTION,
     "The rule fires again; the alert lifecycle reopens a resolved alert only at a later cutoff "
     "(tests/test_monitoring.py LifecycleTests)."),
    ("Faster closures while open work grows", "Completed work faster while unfinished work grows",
     "maintenance.first_visit", [20, 21, 19, 22, 15, 14, 13, 12], {}, "no_action", QUIET,
     "The first-visit rule correctly sees faster visits for the requests that closed. The open work is the open-work "
     "rule's job (next case)."),
    ("Faster closures while open work grows (open work)", "Completed work faster while unfinished work grows",
     "maintenance.open_work", [5, 6, 5, 6, 9, 11, 12, 14], {}, "problem", ATTENTION,
     "Each recent week leaves 9 to 14 requests open against 5 to 6 before: the backlog grows while closures speed up. "
     "(No rule watched this before the founder's rule change.)"),
    ("Open work level with the earlier weeks", "Threshold boundaries", "maintenance.open_work",
     [5, 6, 5, 6, 6, 7, 8, 9], {}, "no_action", QUIET,
     "The lowest recent week (6) equals the highest earlier week (6); 'above every earlier week' is not met."),
]


def catalog():
    """Run every named scenario and classify it. Returns (rows, totals)."""
    defaults = monitoring.load_rules()
    rows, totals = [], Counter()
    for name, category, rule_id, values, params, by_rule, reviewer, note in CATALOG:
        rules = monitoring.effective(defaults, {rule_id: {"params": params}} if params else {})
        rule = next(r for r in rules["rules"] if r["id"] == rule_id)
        points = []
        for i, v in enumerate(values):
            status = "withheld" if v == "small" else "unknown" if v is None else "known"
            points.append(dict(period=f"2026-{i + 1:02}-01", label=f"P{i + 1}", known=6, eligible=6, status=status,
                               cause="small_group" if v == "small" else "coverage",
                               value=v if status == "known" else None))
        actual = monitoring.METHODS[rule["method"]](rule, points, None, None, None)["kind"]
        if actual != by_rule:
            verdict = "defect"
        elif REVIEW[by_rule] != reviewer:
            verdict = "rule limitation"
        else:
            verdict = "agrees"
        if REVIEW[actual] == HELD:
            totals["held"] += 1
        elif reviewer == ATTENTION:
            totals["detected" if actual == "problem" else "missed"] += 1
        elif reviewer == QUIET:
            totals["false_alarm" if actual == "problem" else "correct_quiet"] += 1
        totals[verdict] += 1
        rows.append(dict(name=name, category=category, rule=rule_id, expected=by_rule, actual=actual,
                         reviewer=reviewer, verdict=verdict, note=note))
    totals["cases"] = len(rows)
    return rows, totals


if __name__ == "__main__":
    print(f"Fictional independent calculations: {check_calculations()} matched.")
    print(f"Fictional services calculations (Phase 4.5): {check_services()} matched.")
    counts, errors = score()
    print(" · ".join(f"{key}: {counts[key]}" for key in (
        "cases", "detected", "correct_quiet", "false_positive", "false_negative", "missing", "withheld")))
    for error in errors:
        print("Rule, series, expected, actual:", error)
    rows, totals = catalog()
    for row in rows:
        if row["verdict"] != "agrees":
            print(f"  {row['verdict'].upper()}: {row['name']} ({row['category']}): {row['note']}")
    # Last line is the summary the auto-test shows.
    print(f"Named business scenarios: {totals['cases']} · rule agreed with the hand answer in "
          f"{totals['cases'] - totals['defect']} · detected {totals['detected']} · missed {totals['missed']} · "
          f"false alarms {totals['false_alarm']} · correctly quiet {totals['correct_quiet']} · held {totals['held']} · "
          f"{totals['rule limitation']} rule limitation{'' if totals['rule limitation'] == 1 else 's'} for founder review")
    raise SystemExit(bool(errors) or bool(totals["defect"]))
