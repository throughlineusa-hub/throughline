"""One reporting boundary for the offline report, JSON and spreadsheet extracts."""

import csv
import json
import sqlite3
from contextlib import closing, nullcontext


def _no_other_files(action, *args):
    # A data connection reads its own file only: attaching another database is refused.
    return sqlite3.SQLITE_DENY if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH) else sqlite3.SQLITE_OK


def reader(path):
    """Open an existing database for reading; never silently create a new file or attach another."""
    if path.is_symlink():
        raise ValueError("expected a local database file")
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    db.set_authorizer(_no_other_files)
    db.row_factory = sqlite3.Row
    return db


def _hide(row, *names):
    for name in names:
        row[name] = None


def snapshot(source):
    """Screen either a saved file or the caller's read-only, dated connection."""
    with (nullcontext(source) if isinstance(source, sqlite3.Connection) else closing(reader(source))) as db:
        batch = dict(db.execute("SELECT * FROM batch").fetchone())
        minimum = batch["minimum_group"]
        weekly = []
        intervals = []
        monthly = []
        for row in db.execute("""
            SELECT * FROM weekly_maintenance WHERE requests >= ?
            ORDER BY scope, week, work_type, urgency
        """, (minimum,)):
            item = dict(row)
            # Otherwise closed minus missing could reveal a withheld visit count.
            recorded = row["closed"] - row["missing_visit"]
            if row["closed"] < minimum or 0 < recorded < minimum:
                _hide(item, "missing_visit", "missing_visit_pct")
            weekly.append(item)
        # Reuse the screened cohort keys. Joining the weekly view again re-ranks every event.
        keys = {(w["scope"], w["week"], w["work_type"], w["urgency"]) for w in weekly}
        for row in db.execute("SELECT * FROM weekly_intervals ORDER BY scope, week, work_type, urgency, stage"):
            if (row["scope"], row["week"], row["work_type"], row["urgency"]) not in keys:
                continue
            item = dict(row)
            item["status"] = "known" if row["known"] else "unknown"
            if row["eligible"] < minimum or 0 < row["known"] < minimum:
                item["status"] = "withheld"
                _hide(item, "known", "missing", "median_hours", "p90_hours")
            intervals.append(item)
        for row in db.execute("SELECT * FROM monthly_metrics ORDER BY scope, month"):
            item = dict(row)
            item["survey_status"] = "unknown" if row["satisfaction"] is None else "known"
            if row["responses"] is not None and 0 < row["responses"] < minimum:
                item["survey_status"] = "withheld"
                _hide(item, "invitations", "responses", "score_sum", "satisfaction", "response_pct")
            for count, measure in (("signed", "days_to_lease"), ("made_ready", "days_to_ready")):
                if row[count] is not None and 0 < row[count] < minimum:
                    _hide(item, count, measure)
            if row["expiring"] is not None and 0 < row["expiring"] < minimum:
                _hide(item, "expiring", "renewed", "renewal_pct")
            monthly.append(item)
        return {
            "batch": batch,
            "scopes": [dict(r) for r in db.execute("SELECT * FROM scopes ORDER BY rowid")],
            "periods": [dict(r) for r in db.execute("SELECT * FROM review_periods ORDER BY scope, start_week")],
            "weekly": weekly, "intervals": intervals, "monthly": monthly,
        }


def export(data, folder):
    with (folder / "metrics.json").open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
    for name in ("weekly", "intervals", "periods", "monthly"):
        rows = data[name]
        with (folder / f"{name}.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["firm", "rule_version", *rows[0]], lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow(dict(row, firm=data["batch"]["firm"], rule_version=data["batch"]["rule_version"]))
