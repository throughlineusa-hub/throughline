"""Shared parsing, table constraints and reconciliation for fictional snapshots."""

import csv
import hashlib
import io
import json
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from . import sample


ROOT = Path(__file__).resolve().parents[1]
SQL = Path(__file__).with_name("sql")
CONTROLS = ROOT / "synthetic" / "property-controls.json"
MINIMUM = 5  # Fictional reporting exercise only, not an approved client threshold.
TEXT = {"scope", "portfolio", "basis", "request", "week", "work_type", "urgency",
        "step", "occurred_at", "month", "measure"}


def parse_rows(table, rows):
    columns = sample.FIELDS[table]
    result = []
    for line, row in enumerate(rows, 2):
        if len(row) != len(columns):
            raise ValueError(f"{table} line {line}: wrong column count")
        values = []
        for column, value in zip(columns, row):
            if column in TEXT:
                if not value or (column == "request" and not re.fullmatch(r"W[0-9]{4}", value)):
                    raise ValueError(f"{table} line {line}: invalid {column}")
                values.append(value)
            elif not value:
                values.append(None)
            elif re.fullmatch(r"[0-9]{1,15}", value):
                values.append(int(value))
            else:
                raise ValueError(f"{table} line {line}: expected a nonnegative integer in {column}")
        result.append(tuple(values))
    return result


def _unique_events(rows):
    unique = {}
    for row in rows:
        key = row[:3]
        if unique.setdefault(key, row) != row:
            raise ValueError("events: conflicting copies of the same event")
    return list(unique.values())


def _check_history(db, stop):
    # Check the complete source timeline, even steps after an intake cutoff.
    rows = db.execute("""
        SELECT scope, request, week, sequence, step, occurred_at
        FROM events JOIN requests USING (scope, request)
        ORDER BY scope, request, sequence
    """)
    previous_key = None
    for scope, request, week, seq, step, timestamp in rows:
        try:
            stamp = datetime.fromisoformat(timestamp)
        except ValueError:
            raise ValueError("events: invalid timestamp") from None
        if (stamp.tzinfo != sample.OFFSET or stamp.isoformat() != timestamp or
                not sample.midnight(sample.FIRST) <= stamp < stop):
            raise ValueError("events: check timestamp offset and snapshot cutoff")
        if previous_key != (scope, request):
            previous_key = (scope, request)
            previous_seq, previous_stamp, status = 0, stamp, "new"
            milestones = set()
            if (stamp.date() - timedelta(days=stamp.weekday())).isoformat() != week:
                raise ValueError("events: creation outside declared intake week")
        if seq != previous_seq + 1 or stamp < previous_stamp:
            raise ValueError("events: missing sequence or reversed timestamp")
        if ((step == "created") != (status == "new") or status == "canceled" or
                (step == "reopened") != (status == "completed")):
            raise ValueError("events: invalid creation, cancellation, closure or reopening")
        if step == "assigned" and "visited" in milestones and "assigned" not in milestones:
            raise ValueError("events: first assignment after first visit")
        milestones.add(step)
        previous_seq, previous_stamp, status = seq, stamp, step


def _reconcile(db, controls, stop):
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("unmatched records")
    if db.execute("""
        SELECT 1 FROM requests r JOIN scopes s USING (scope)
        WHERE (s.portfolio = 'rental' AND r.work_type <> 'repair')
           OR (s.portfolio = 'condo' AND r.work_type <> 'common_repair')
           OR s.portfolio NOT IN ('condo','rental')
           OR NOT EXISTS (SELECT 1 FROM events e WHERE e.scope = r.scope AND e.request = r.request)
    """).fetchone():
        raise ValueError("requests: wrong scope or missing event history")
    totals = db.execute("""
        SELECT scope, count(DISTINCT request), count(*) FROM events GROUP BY scope
    """)
    if {s: [r, e] for s, r, e in totals} != controls["requests_and_unique_events"]:
        raise ValueError("events: request or unique event totals differ from controls")

    expected = {(s, m) for s, _, _, stock in sample.SCOPES if stock
                for m in sample.MONTHS if m < stop.isoformat()[:7]}
    if set(db.execute("SELECT scope, month FROM monthly")) != expected:
        raise ValueError("monthly: missing or unexpected property period")
    if db.execute("""
        SELECT 1 FROM monthly m JOIN scopes s USING (scope)
        WHERE occupied + vacant + unknown <> stock
           OR (portfolio <> 'rental' AND (rent_due_cents IS NOT NULL OR responses IS NOT NULL
               OR expiring IS NOT NULL OR move_outs IS NOT NULL OR unleased IS NOT NULL
               OR made_ready IS NOT NULL OR signed IS NOT NULL))
           OR (portfolio = 'rental' AND (
               signed IS NULL OR made_ready IS NULL OR move_outs > stock OR expiring > stock
               OR unleased > stock OR move_outs < expiring - renewed))
    """).fetchone():
        raise ValueError("monthly: stock, portfolio or movement totals do not reconcile")
    if db.execute("""
        SELECT 1 FROM monthly m LEFT JOIN durations d USING (scope, month)
        GROUP BY m.scope, m.month
        HAVING sum(CASE WHEN measure='to_lease' THEN frequency ELSE 0 END) <> coalesce(m.signed, 0)
            OR sum(CASE WHEN measure='make_ready' THEN frequency ELSE 0 END) <> coalesce(m.made_ready, 0)
    """).fetchone():
        raise ValueError("durations: frequencies disagree with completed cycle counts")


def initialize(db):
    # executescript commits pending changes, so run DDL only before loading rows.
    db.execute("PRAGMA foreign_keys = ON")
    for name in ("schema", "metrics"):
        db.executescript((SQL / f"{name}.sql").read_text(encoding="utf-8"))


def load(db, controls, tables, sources, layout, loaded_at=None):
    """Append only the new part of a cumulative export, inside the caller's transaction."""
    stop = datetime.fromisoformat(controls["stop_exclusive"])
    previous = db.execute("SELECT stop_exclusive FROM batch").fetchone()
    db.execute("INSERT INTO batches VALUES ('FICTIONAL', ?, ?, ?, ?, ?, ?)", (
        controls["fictional_batch"], sample.FIRST.isoformat(), stop.isoformat(), MINIMUM, layout, loaded_at,
    ))
    for week in sample.WEEKS:
        cutoff = sample.midnight(week + timedelta(days=7))
        if cutoff <= stop and (not previous or previous[0] < cutoff.isoformat()):
            db.execute("INSERT INTO weeks VALUES (?, ?)", (week.isoformat(), cutoff.isoformat()))
    for table, columns in sample.FIELDS.items():
        rows = tables[table]
        fields = ",".join(columns)
        if previous:
            saved = set(db.execute(f"SELECT {fields} FROM {table}"))
            if not saved.issubset(rows):
                raise ValueError(f"{table}: earlier records changed or disappeared")
            rows = [row for row in rows if row not in saved]
        placeholders = ",".join("?" for _ in columns)
        db.executemany(f"INSERT INTO {table} ({fields}) VALUES ({placeholders})", rows)
        count, digest = sources[table]
        db.execute("INSERT INTO sources VALUES (?, ?, ?, ?, ?, ?)",
                   (stop.isoformat(), f"{table}.csv", count, len(tables[table]), len(rows), digest))
    _check_history(db, stop)
    _reconcile(db, controls, stop)
    for view, table in (("request_facts", "requests"), ("monthly_metrics", "monthly")):
        if db.execute(f"SELECT (SELECT count(*) FROM {view}) <> (SELECT count(*) FROM {table})").fetchone()[0]:
            raise ValueError(f"{view}: missing or multiplied records")


def build_database(folder, path):
    """Build in a staging directory. The CLI promotes only a fully checked run."""
    controls = json.loads(CONTROLS.read_text(encoding="utf-8"))
    if (controls["first_week"] != sample.FIRST.isoformat() or
            controls["stop_exclusive"] != sample.midnight(sample.STOP).isoformat()):
        raise ValueError("batch: reporting period differs from controls")
    tables, sources = {}, {}
    for table, columns in sample.FIELDS.items():
        data = (folder / f"{table}.csv").read_bytes()
        csv_rows = csv.reader(io.StringIO(data.decode("utf-8")), strict=True)
        if tuple(next(csv_rows, ())) != columns:
            raise ValueError(f"{table}: unexpected columns or order")
        rows = parse_rows(table, csv_rows)
        sources[table] = (len(rows), hashlib.sha256(data).hexdigest())
        tables[table] = _unique_events(rows) if table == "events" else rows
    db = sqlite3.connect(path)
    try:
        initialize(db)
        with db:
            load(db, controls, tables, sources, "standard")
            for table, receipt in sources.items():
                if list(receipt) != controls["files"][table]:
                    raise ValueError(f"{table}.csv: not the pinned fictional export; rebuild the demo")
    finally:
        db.close()
