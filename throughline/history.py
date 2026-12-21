"""A local, append-only history for the approved fictional deliveries."""

import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone

from . import database, delivery, results, sample


DB = "history.sqlite"


class ChangedReceipt(ValueError):
    """An accepted cutoff was supplied again with different file evidence."""

    def __init__(self, day):
        self.day = day
        super().__init__(f"{day}: original file receipt differs; restore the accepted layout and files")


def _tables_at(db, spec):
    # Filter *events* by their own timestamps. A later visit can belong to
    # a request already present in an earlier delivery.
    cutoff = spec["stop_exclusive"]
    filters = {
        "scopes": "1", "requests": "week < :day", "events": "occurred_at < :cutoff",
        "monthly": "month < :month", "durations": "month < :month",
    }
    params = {"day": cutoff[:10], "cutoff": cutoff, "month": cutoff[:7]}
    tables = {}
    for table, condition in filters.items():
        rows = db.execute(f"SELECT * FROM {table} WHERE {condition} ORDER BY rowid", params)
        tables[table] = [tuple(row) for row in rows]
    delivery.validate_tables(tables, spec)
    return tables


def _audit(db, specs):
    """Validate every accepted prefix, including evidence used to calculate increments."""
    if db.execute("PRAGMA user_version").fetchone()[0] != 1:
        raise ValueError("unexpected history database version")
    if (db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or
            db.execute("PRAGMA foreign_key_check").fetchone()):
        raise ValueError("history: database integrity check failed")
    batches = list(db.execute("SELECT * FROM batches ORDER BY stop_exclusive"))
    days = [row[3][:10] for row in batches]
    if days != list(specs)[:len(days)]:
        raise ValueError("history: missing or unexpected cutoff")
    counts = {table: 0 for table in sample.FIELDS}
    for day, batch in zip(days, batches):
        spec = specs[day]
        cutoff = spec["stop_exclusive"]
        if (tuple(batch[:5]) != ("FICTIONAL", spec["fictional_batch"], sample.FIRST.isoformat(),
                                cutoff, database.MINIMUM) or batch[5] not in delivery.LAYOUTS or not batch[6]):
            raise ValueError("history: unexpected batch settings")
        tables = _tables_at(db, spec)
        files = db.execute("""
            SELECT filename, source_rows, loaded_rows, inserted_rows, sha256
            FROM sources WHERE stop_exclusive = ?
        """, (cutoff,))
        receipts = {row[0]: tuple(row[1:]) for row in files}
        if len(receipts) != len(tables):
            raise ValueError("history: missing file receipt")
        for table, rows in tables.items():
            receipt = receipts.get(f"{table}.csv")
            expected = (spec["source_rows"][table], len(rows), len(rows) - counts[table])
            if not receipt or receipt[:3] != expected or len(receipt[3]) != 64:
                raise ValueError(f"history: {table} totals disagree with receipt")
            counts[table] = len(rows)
    for table, count in counts.items():
        if db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] != count:
            raise ValueError(f"history: unexpected {table} outside accepted cutoffs")
    weeks = [(w.isoformat(), sample.midnight(w + timedelta(weeks=1)).isoformat())
             for w in sample.WEEKS if days and w.isoformat() < days[-1]]
    if [tuple(row) for row in db.execute("SELECT * FROM weeks ORDER BY week")] != weeks:
        raise ValueError("history: inconsistent reporting calendar")
    return days


def ingest(folder, day):
    """One delivery per transaction. A validated retry adds nothing."""
    specs = delivery.cutoffs()
    if day not in specs:
        raise ValueError("unknown fictional cutoff")
    layout, tables, sources = delivery.read(folder / "inbox" / day, specs[day])
    path = folder / DB
    if path.is_symlink():
        raise ValueError("expected a local history database")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchone():
            database.initialize(db)
            db.executescript((database.SQL / "history.sql").read_text(encoding="utf-8"))
        # Lock before inspecting the tip so two processes cannot both append it.
        db.execute("BEGIN IMMEDIATE")
        days = _audit(db, specs)
        check_sources(db, folder)
        if day in days:
            return False
        if day != list(specs)[len(days)]:
            raise ValueError(f"history: load {list(specs)[len(days)]} first; cannot skip a cutoff")
        database.load(db, specs[day], tables, sources, layout, datetime.now(timezone.utc).isoformat())
        _audit(db, specs)
        return True


@contextmanager
def archive(folder):
    """Hold a single read transaction while checking and reading the archive."""
    if not (folder / DB).is_file():
        raise ValueError("run python3 -m throughline prepare, then python3 -m throughline ingest")
    with closing(results.reader(folder / DB)) as db:
        db.execute("BEGIN")
        if not _audit(db, delivery.cutoffs()):
            raise ValueError("no accepted deliveries; run python3 -m throughline ingest")
        yield db


def check_sources(db, folder):
    for cutoff, recorded_layout in db.execute(
        "SELECT stop_exclusive, layout FROM batches ORDER BY stop_exclusive"
    ):
        day = cutoff[:10]
        layout, _, sources = delivery.read(folder / "inbox" / day, delivery.cutoffs()[day])
        receipts = db.execute("SELECT filename, source_rows, sha256 FROM sources WHERE stop_exclusive = ?", (cutoff,))
        if layout != recorded_layout or sources != {f[:-4]: (n, h) for f, n, h in receipts}:
            raise ChangedReceipt(day)


@contextmanager
def as_of(archive_db, day):
    """Rebuild a dated analytical database in memory without changing the archive."""
    spec = delivery.cutoffs().get(day)
    if not spec:
        raise ValueError("unknown fictional cutoff")
    batch = archive_db.execute("SELECT * FROM batches WHERE stop_exclusive = ?", (spec["stop_exclusive"],)).fetchone()
    if not batch:
        raise ValueError(f"{day}: delivery has not been imported")
    files = archive_db.execute("""
        SELECT filename, source_rows, sha256 FROM sources WHERE stop_exclusive = ?
    """, (spec["stop_exclusive"],))
    sources = {name[:-4]: (count, digest) for name, count, digest in files}
    with closing(sqlite3.connect(":memory:")) as db:
        database.initialize(db)
        with db:
            database.load(db, spec, _tables_at(archive_db, spec), sources, batch["layout"], batch["loaded_at_utc"])
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA query_only = ON")
        yield db
