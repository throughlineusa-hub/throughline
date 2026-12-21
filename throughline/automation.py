"""Run the three pinned fictional deliveries, with an admin-visible local receipt."""

import json
import sqlite3
import threading
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from . import database, delivery, history, pipeline, report, results, sample


DB = "automation.sqlite"
STEPS = {
    "inputs": "Check exports",
    "load": "Update history",
    "build": "Build reports",
    "verify": "Verify reports",
    "save": "Refresh timeline",
}
RECOVERY = {
    "inputs": "Restore the original prepared fictional files in their accepted layout, then retry.",
    "load": "Check the saved history and original delivery receipts before retrying.",
    "build": "Check the history database and free disk space, then retry.",
    "verify": "Check source receipts and report calculations before retrying.",
    "save": "Check for changed reports or locked files in the history folder before retrying.",
}
# Hand-checked R01 routine first visits in synthetic/expected-results.md.
# A repeated build alone would miss a consistently wrong calculation.
R01_CHECKS = {
    "2026-09-21": ("2026-09-14", 8, 44.28),
    "2026-09-28": ("2026-09-21", 10, 41.54),
    "2026-10-05": ("2026-09-28", 11, 37.93),
}


class Busy(ValueError):
    """Another process holds the local workflow lock."""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _local(folder, name):
    path = folder / name
    if path.is_symlink():
        raise ValueError("expected a local workflow file")
    return path


def claim(folder):
    """Hold a separate SQLite write lock so readers can still see progress.

    The OS releases it on process exit, even after a crash. Only the worker
    closes the connection once it has been handed off by the request thread.
    """
    folder.mkdir(parents=True, exist_ok=True)
    lock = sqlite3.connect(_local(folder, "automation.lock"), timeout=0, check_same_thread=False)
    try:
        lock.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as exc:
        lock.close()
        if "locked" in str(exc):
            raise Busy("A reporting task is already in progress. Check run history before retrying.") from None
        raise
    return lock


def _interrupt_orphan(db):
    # Only call while holding the lock. The actual time of interruption is unknown.
    db.execute("""UPDATE automation_runs SET status='incomplete', message='Run interrupted.',
                  recovery='Check the prepared exports and retry. Accepted deliveries count only once.'
                  WHERE status='running'""")


def summary(folder):
    """Show recent receipts and the last successful cutoff, even after a restart."""
    path = _local(folder, DB)
    data = {"steps": [{"key": key, "label": label} for key, label in STEPS.items()],
            "runs": [], "last_success": None}
    if not path.is_file():
        return data
    with closing(results.reader(path)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='automation_runs'").fetchone():
            return data
        if db.execute("SELECT 1 FROM automation_runs WHERE status='running'").fetchone():
            try:
                with closing(claim(folder)), closing(sqlite3.connect(path)) as writer, writer:
                    _interrupt_orphan(writer)
            except Busy:
                pass  # A live worker still owns the run.
        db.execute("BEGIN")
        data["runs"] = [dict(row) for row in db.execute("SELECT * FROM automation_runs ORDER BY id DESC LIMIT 50")]
        last = db.execute("""SELECT id, finished_at, cutoff FROM automation_runs
                             WHERE status='success' ORDER BY id DESC LIMIT 1""").fetchone()
        data["last_success"] = dict(last) if last else None
    return data


def _matches_answer(stage, day):
    """Compare the actual screened export to the worked example at this cutoff."""
    data = json.loads((stage / day / "metrics.json").read_text(encoding="utf-8"))
    rows = [(r["week"], r["known"], r["median_hours"]) for r in data["intervals"]
            if r["scope"] == "R01" and r["urgency"] == "routine" and r["stage"] == "first_visit"]
    return max(rows, key=lambda row: row[0], default=None) == R01_CHECKS[day]


def _refresh(stage, destination, receipts):
    """Add whole verified cutoffs. Never overwrite a dated report or unrelated files.

    The timeline is the final rename: even a stopped refresh leaves all links
    in the previous timeline working. A retry can reuse any completed folders.
    """
    if not destination.exists():
        stage.replace(destination)
        return
    index = destination / "index.html"
    for path in destination.rglob("*"):
        expected = stage / path.relative_to(destination)
        if path.is_symlink() or not expected.exists() or path.is_dir() != expected.is_dir():
            raise ValueError("unexpected report entry")
        if path.is_file() and path != index and path.read_bytes() != expected.read_bytes():
            raise ValueError("dated report changed")
    if index.exists() and not any(index.read_bytes() == report.timeline(receipts[:n]).encode("utf-8")
                                  for n in range(1, len(receipts) + 1)):
        raise ValueError("timeline changed")
    for path in stage.iterdir():
        saved = destination / path.name
        if path.is_dir() and saved.exists() and {p.name for p in saved.iterdir()} != {p.name for p in path.iterdir()}:
            raise ValueError("incomplete saved report")
    for path in stage.iterdir():
        if path.is_dir() and not (destination / path.name).exists():
            path.replace(destination / path.name)
    if not index.exists() or index.read_bytes() != (stage / "index.html").read_bytes():
        (stage / "index.html").replace(index)


def _execute(folder, run_id, lock):
    start = time.monotonic()
    with closing(lock), closing(sqlite3.connect(folder / DB, isolation_level=None)) as db:
        db.row_factory = sqlite3.Row

        def progress(step, day=None):
            db.execute("UPDATE automation_runs SET step=?, cutoff=? WHERE id=?", (step, day, run_id))

        def finish(status, message, recovery=""):
            elapsed = round((time.monotonic() - start) * 1000)
            db.execute("""UPDATE automation_runs SET status=?, message=?, recovery=?, finished_at=?, duration_ms=?
                          WHERE id=?""", (status, message, recovery, _now(), elapsed, run_id))
            return dict(db.execute("SELECT * FROM automation_runs WHERE id=?", (run_id,)).fetchone())

        step, day = "inputs", None
        try:
            specs = delivery.cutoffs()
            inbox = _local(folder, "inbox")
            if inbox.is_dir() and any(p.name not in specs and p.name != ".DS_Store" for p in inbox.iterdir()):
                return finish("failed", "Unexpected entry in the fictional inbox.", RECOVERY[step])
            required = ["manifest.json", *(name + ".csv" for name in sample.FIELDS)]
            # Preflight the entire batch before admitting even the first cutoff.
            for day, spec in specs.items():
                progress(step, day)
                source = _local(inbox, day)
                missing = [name for name in required if not _local(source, name).is_file()]
                if missing:
                    return finish("incomplete", f"{day}: missing {', '.join(missing)}.",
                                  "Run python3 -m throughline prepare for a missing delivery folder. "
                                  "For a partial folder, restore the original files before retrying.")
                delivery.read(source, spec)

            step = "load"
            for day in specs:
                progress(step, day)
                if history.ingest(folder, day):
                    db.execute("UPDATE automation_runs SET added=added+1 WHERE id=?", (run_id,))

            step = "build"
            progress(step)
            with TemporaryDirectory(dir=folder) as temp:
                stage = Path(temp) / "reports"
                pipeline.historical_reports(folder, destination=stage)
                step = "verify"
                progress(step)
                receipts = pipeline.historical_reports(folder, verify=True, destination=stage)
                if [r["stop_exclusive"][:10] for r in receipts] != list(specs):
                    raise ValueError("incomplete set of reports")
                for day in specs:
                    progress(step, day)
                    if not _matches_answer(stage, day):
                        return finish("failed", f"{day}: R01 first visits did not match the worked answer.",
                                      "Compare known waits and the median with synthetic/expected-results.md.")
                step = "save"
                progress(step, receipts[-1]["stop_exclusive"][:10])
                _refresh(stage, _local(folder, "history"), receipts)
            return finish("success", f"{len(receipts)} dated reports verified. Ready for analyst review.")
        except history.ChangedReceipt as exc:
            # Checking one delivery also audits all previous receipts.
            progress(step, exc.day)
            return finish("failed", f"{exc.day}: the export layout or contents changed after acceptance.",
                          RECOVERY["inputs"])
        except Exception as exc:
            # Paths, raw exceptions and source values never enter the admin log.
            detail = f"{STEPS[step]} could not finish."
            if step == "inputs" and day:
                detail = f"{day}: export did not pass validation."
            elif step == "verify" and isinstance(exc, ValueError):
                detail = "The source receipts, saved history or rebuilt reports did not match."
            elif step == "save" and isinstance(exc, ValueError):
                detail = "The saved report folder differs from the verified reports. Refresh stopped."
            return finish("failed", detail, RECOVERY[step])


def run(folder, actor="Terminal", *, background=False):
    """Reserve and record the run before returning control to the browser."""
    lock = claim(folder)
    try:
        with closing(sqlite3.connect(_local(folder, DB))) as db, db:
            db.executescript((database.SQL / "automation.sql").read_text(encoding="utf-8"))
            _interrupt_orphan(db)
            run_id = db.execute("""INSERT INTO automation_runs (started_at, actor, status, step)
                                   VALUES (?, ?, 'running', 'inputs')""", (_now(), actor)).lastrowid
        if background:
            threading.Thread(target=_execute, args=(folder, run_id, lock),
                             name="throughline-reporting", daemon=False).start()
            return {"id": run_id}
    except BaseException:
        lock.close()
        raise
    return _execute(folder, run_id, lock)
