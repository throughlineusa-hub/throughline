"""Build fictional source exports. No client files, model or external service."""

import csv
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from random import Random


# These complete Boston weeks fall entirely within daylight time.
OFFSET = timezone(timedelta(hours=-4))
FIRST = date(2026, 4, 6)
WEEKS = tuple(FIRST + timedelta(weeks=i) for i in range(26))
STOP = FIRST + timedelta(weeks=len(WEEKS))
MONTHS = tuple(f"2026-{m:02}" for m in range(4, 10))
SCOPES = (
    ("R01", "rental", "homes", 264),
    ("R02", "rental", "homes", 168),
    ("A01", "condo", "common_area", None),
    # Separate denominator exercises, outside the rental/condo proposal.
    ("C01", "commercial", "sq_ft", 8500),
    ("M01-U", "mixed_residential", "homes", 48),
    ("M01-A", "mixed_commercial", "sq_ft", 12400),
)
FIELDS = {
    "scopes": ("scope", "portfolio", "basis", "stock"),
    "requests": ("scope", "request", "week", "work_type", "urgency"),
    "events": ("scope", "request", "sequence", "step", "occurred_at"),
    "monthly": (
        "scope", "month", "occupied", "vacant", "unknown", "expiring", "renewed",
        "move_outs", "signed", "unleased", "made_ready", "rent_due_cents",
        "rent_collected_cents", "invitations", "responses", "score_sum",
    ),
    "durations": ("scope", "month", "measure", "days", "frequency"),
}


def midnight(day):
    return datetime.combine(day, time(), OFFSET)


def _repair(rng, created, urgent, delay, missing):
    """Generate a lifecycle before cutting the export off at the snapshot time."""
    yield "created", created
    if rng.randrange(30) == 0:
        yield "canceled", created + timedelta(minutes=rng.randint(10, 90))
        return
    ack = created + timedelta(minutes=rng.choice([0, 5, 10, 15, 20, 30] if urgent else [0, 15, 30, 60, 90]))
    if rng.random() > 0.035:
        yield "acknowledged", ack
    assigned = ack + timedelta(minutes=rng.randint(5, 30 if urgent else 180))
    yield "assigned", assigned
    if rng.random() < 0.12:
        yield "assigned", assigned + timedelta(minutes=15)
    wait = rng.randint(20, 150) if urgent else rng.randint(90, 1320) + delay
    visit = assigned + timedelta(minutes=wait)
    if not urgent:
        if visit.hour >= 18:
            visit += timedelta(days=1)
            visit = visit.replace(hour=9)
        if visit.hour < 8:
            visit = visit.replace(hour=8)
        if visit.weekday() >= 5:
            visit += timedelta(days=7 - visit.weekday())
    if rng.random() >= missing:
        yield "visited", visit
    done = visit + timedelta(minutes=rng.randint(30, 240))
    if rng.random() < 0.14:
        done += timedelta(days=rng.randint(1, 5))
    yield "completed", done
    if rng.random() < 0.09:
        reopened = done + timedelta(hours=rng.randint(3, 36))
        yield "reopened", reopened
        yield "completed", reopened + timedelta(hours=rng.randint(3, 72))


def _maintenance(tables):
    rng = Random(1219)
    for scope, volume in (("R01", 19), ("R02", 13), ("A01", 10)):
        number = 0
        for i, week in enumerate(WEEKS):
            # Deliberately plant a scheduling change and a separate reporting gap.
            delay = 1440 if scope == "R01" and i >= 22 else 0
            missing = 0.32 if scope == "A01" and i >= 22 else 0.05
            for _ in range(volume + rng.randint(-2, 3)):
                number += 1
                request = f"W{number:04}"
                urgent = rng.random() < 0.10
                day = rng.choice([0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6])
                created = midnight(week) + timedelta(days=day, minutes=rng.randint(420, 1120))
                kind = "common_repair" if scope == "A01" else "repair"
                tables["requests"].append((scope, request, week.isoformat(), kind, "urgent" if urgent else "routine"))
                for seq, (step, stamp) in enumerate(_repair(rng, created, urgent, delay, missing), 1):
                    if stamp >= midnight(STOP):
                        break
                    event = (scope, request, seq, step, stamp.isoformat())
                    tables["events"].append(event)
                    if step == "visited" and number % 47 == 0:
                        tables["events"].append(event)  # an export retried an event


def _monthly(tables):
    rng = Random(1220)
    for scope, portfolio, _, stock in SCOPES:
        if portfolio == "condo":
            continue
        empty = 12 if scope == "R01" else 8
        for i, month in enumerate(MONTHS):
            if portfolio != "rental":
                vacant = {
                    "C01": [800, 800, 800, 450, 450, 450],
                    "M01-U": [2, 3, 4, 4, 2, 1],
                    "M01-A": [1800, 1800, 1200, 1200, 1200, 900],
                }[scope][i]
                unknown = {"C01": 500, "M01-U": 2, "M01-A": 0}[scope] if i == 0 else 0
                tables["monthly"].append((scope, month, stock - vacant - unknown, vacant, unknown) + (None,) * 11)
                continue

            # Summer moves and September leasing; exports contain only counts.
            expiring = stock // 14 + [0, 1, 4, 6, 10, 12][i]
            renewed = expiring - rng.randint(5, 9) - i // 2
            moves = expiring - renewed + rng.randrange(3)
            signed = moves + [-1, 1, -2, -1, 2, 3][i]
            ready = moves + rng.choice([-1, 0, 1])
            empty += moves - signed
            unknown = 2 if i == 2 else 0
            occupied = stock - empty
            due = occupied * (225000 if scope == "R01" else 197500)
            collected = due * rng.randint(9510, 9980) // 10000
            if scope == "R02" and i == 3:
                due = collected = None  # no approved totals in this export
            invites = 50
            responses = 3 if scope == "R02" and i == 4 else rng.randint(25, 41)
            score = responses * 4 + rng.randint(-responses // 2, responses // 2)
            if scope == "R01" and i == 0:
                responses, score = 40, 168
            tables["monthly"].append((
                scope, month, occupied, empty - unknown, unknown, expiring, renewed,
                moves, signed, empty - unknown, ready, due, collected, invites, responses, score,
            ))
            for metric, count, high in (("to_lease", signed, 35), ("make_ready", ready, 12)):
                # A duration histogram preserves a median without any lease or unit ID.
                frequencies = Counter(rng.randint(2, high) for _ in range(count))
                for days, frequency in sorted(frequencies.items()):
                    tables["durations"].append((scope, month, metric, days, frequency))


def records():
    tables = {name: [] for name in FIELDS}
    tables["scopes"] = SCOPES
    _maintenance(tables)
    _monthly(tables)
    return tables


def generate(folder):
    """Write a deterministic batch, including blanks for unknown values."""
    tables = records()
    folder.mkdir(parents=True, exist_ok=True)
    for name, columns in FIELDS.items():
        with (folder / f"{name}.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(columns)
            writer.writerows(tables[name])
