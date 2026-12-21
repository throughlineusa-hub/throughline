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
    for row, expected in cases:
        for k, v in expected.items():
            if row[k] != v:
                raise ValueError(f"Independent example: expected {k} {v}; got {row[k]}")
    return sum(len(expected) for _, expected in cases)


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


if __name__ == "__main__":
    print(f"Fictional independent calculations: {check_calculations()} matched.")
    counts, errors = score()
    print(" · ".join(f"{key}: {counts[key]}" for key in (
        "cases", "detected", "correct_quiet", "false_positive", "false_negative", "missing", "withheld")))
    for error in errors:
        print("Rule, series, expected, actual:", error)
    raise SystemExit(bool(errors))
