"""Reproduce the fictional work-order example, offline, using only the bundled files."""

import csv
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from math import ceil
from pathlib import Path
from statistics import median


DATA = Path(__file__).resolve().parents[1] / "synthetic"
START = datetime.fromisoformat("2026-12-07T00:00:00-05:00")
END = START + timedelta(days=7)
HEADER = ["portfolio", "scope", "request", "event_id", "event", "occurred_at"]
STEPS = {"created", "acknowledged", "assigned", "visited", "completed", "reopened", "canceled"}
INTERVALS = [
    ("Response", "created", "acknowledged"),
    ("Assignment", "created", "assigned"),
    ("First visit", "assigned", "visited"),
    ("After visit", "visited", "completed"),
    ("Completion", "created", "completed"),
]


def read_events(stream):
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != HEADER:
        raise ValueError("Expected only the six columns in the fictional event log")
    groups = defaultdict(lambda: defaultdict(dict))
    duplicates = Counter()
    for line, row in enumerate(rows, 2):
        if len(row) != len(HEADER):
            raise ValueError(f"Wrong column count at line {line}")
        portfolio, scope, request, seq, step, time = row
        group = (portfolio, scope)
        if (group not in {("rental", "P1"), ("condo", "A1")} or
                not re.fullmatch(r"W[1-9][0-9]*", request) or step not in STEPS):
            raise ValueError(f"Unknown fictional scope, request or step at line {line}")
        stamp = datetime.fromisoformat(time)
        if stamp.tzinfo is None or not START <= stamp < END:
            raise ValueError(f"Expected a time with an offset in the sample week at line {line}")
        events = groups[group][request]
        key = int(seq)
        if key in events:
            if events[key] != (step, stamp):
                raise ValueError(f"Conflicting duplicate at line {line}")
            duplicates[group] += 1
        events[key] = (step, stamp)
    return groups, duplicates


def timeline(events):
    """Keep first milestones and the final closure, in event sequence order."""
    times = {}
    previous = START
    for key in sorted(events):
        step, stamp = events[key]
        if stamp < previous:
            raise ValueError("Reversed event time")
        if (not times and step != "created") or (times and step == "created"):
            raise ValueError("Missing or repeated creation")
        if "canceled" in times or ("completed" in times and step != "reopened"):
            raise ValueError("Unexpected event after cancellation or completion")
        if step == "reopened":
            if "completed" not in times:
                raise ValueError("Reopened before completion")
            del times["completed"]
        times.setdefault(step, stamp)
        previous = stamp
    if "visited" in times and "assigned" in times and times["assigned"] > times["visited"]:
        raise ValueError("First visit precedes first assignment")
    return times


def summarize(group, events_by_request, duplicates):
    label = " ".join(group)
    requests = [timeline(events) for events in events_by_request.values()]
    unique_events = sum(len(events) for events in events_by_request.values())
    active = [r for r in requests if "canceled" not in r]
    closed = [r for r in active if "completed" in r]
    missing = sum("visited" not in r for r in closed)
    counts = [label, unique_events + duplicates, len(requests), len(closed), len(active) - len(closed),
              len(requests) - len(active), sum("reopened" in r for r in requests),
              duplicates, f"{missing}/{len(closed)}"]
    intervals = []
    for name, start, end in INTERVALS:
        eligible = active if end == "acknowledged" else closed
        hours = sorted((r[end] - r[start]).total_seconds() / 3600
                       for r in eligible if start in r and end in r)
        n = len(hours)
        middle = f"{median(hours):g}" if n else "unknown"
        p90 = f"{hours[ceil(0.9 * n) - 1]:g}" if n else "unknown"
        intervals.append([label, name, f"{n}/{len(eligible)}", len(eligible) - n, middle, p90])
    return counts, intervals


def main():
    with (DATA / "work-orders.csv").open(encoding="utf-8", newline="") as stream:
        groups, duplicates = read_events(stream)
    counts, intervals = [], []
    for group in sorted(groups, reverse=True):
        totals, durations = summarize(group, groups[group], duplicates[group])
        counts.append(totals)
        intervals.extend(durations)

    reference = (DATA / "expected-results.md").read_text(encoding="utf-8").splitlines()
    expected = [line for line in reference if line.startswith(("| rental ", "| condo "))]
    headings = [line for line in reference if line.startswith("| Scope ")]
    actual = ["| " + " | ".join(map(str, row)) + " |" for row in counts + intervals]
    if not actual or actual != expected or len(headings) != 2:
        raise ValueError("Totals or intervals differ from synthetic/expected-results.md; review the event log")
    print("Fictional maintenance example | December 7-13, 2026 | elapsed hours")
    print(headings[0], *actual[:len(counts)], sep="\n")
    print("", headings[1], *actual[len(counts):], sep="\n")
    print("OK: both portfolios match the hand calculations.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, csv.Error, ValueError) as error:
        raise SystemExit(f"Example failed: {error}")
