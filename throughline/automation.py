"""Run the three pinned fictional deliveries, with an admin-visible local receipt.

Standing rule (automation-rule.md): every run first passes three backtests in
disposable copies. If any backtest fails, the live workflow does not run.
"""

import hashlib
import json
import shutil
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
    "backtest": "Backtest 3 times",
    "inputs": "Check exports",
    "load": "Update history",
    "build": "Build reports",
    "verify": "Verify reports",
    "save": "Refresh timeline",
}
RECOVERY = {
    "backtest": "Fix the cause shown for the failed backtest, then retry. The live workflow did not run.",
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


# Three replays in disposable copies, in this order. Each one runs the whole workflow.
BACKTESTS = (
    ("scratch", "from an empty archive"),
    ("saved", "from today's saved history"),
    ("repeat", "repeated on the same copy"),
)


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
            "backtests": [{"key": key, "label": label} for key, label in BACKTESTS],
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
        _attach_backtests(db, data["runs"])
        last = db.execute("""SELECT id, finished_at, cutoff FROM automation_runs
                             WHERE status='success' ORDER BY id DESC LIMIT 1""").fetchone()
        data["last_success"] = dict(last) if last else None
    return data


def _attach_backtests(db, runs):
    for run in runs:
        run["backtests"] = []
    if not runs or not db.execute("SELECT 1 FROM sqlite_master WHERE name='automation_backtests'").fetchone():
        return
    by_id = {run["id"]: run for run in runs}
    for row in db.execute("SELECT * FROM automation_backtests WHERE run_id >= ? ORDER BY run_id, attempt",
                          (min(by_id),)):
        if row["run_id"] in by_id:
            by_id[row["run_id"]]["backtests"].append(dict(row))


# ---- backtests -------------------------------------------------------------------
def _files(root):
    """Content fingerprints of every file under a folder, keyed by relative path."""
    if root.is_symlink():
        raise ValueError("expected local workflow folders")
    if not root.is_dir():
        return {}
    found = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError("expected local workflow files")
        if path.is_file():
            found[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return found


def _live_state(folder):
    """Everything a run reads or changes: the inbox, the archive and the published reports."""
    state = {"inbox/" + k: v for k, v in _files(folder / "inbox").items()}
    state.update({"history/" + k: v for k, v in _files(folder / "history").items()})
    archive = _local(folder, history.DB)
    if archive.is_file():
        state[history.DB] = hashlib.sha256(archive.read_bytes()).hexdigest()
    return state


def _copy_state(source, target, with_history):
    """A disposable copy. Symbolic links stay links so the same checks refuse them."""
    target.mkdir(parents=True)
    inbox = source / "inbox"
    if inbox.is_dir():
        shutil.copytree(inbox, target / "inbox", symlinks=True)
    if not with_history:
        return
    archive = source / history.DB
    if archive.is_file():
        with closing(results.reader(archive)) as src, closing(sqlite3.connect(target / history.DB)) as dst:
            src.backup(dst)
    reports = source / "history"
    if reports.is_dir():
        shutil.copytree(reports, target / "history", symlinks=True)


def _events(folder):
    if not (folder / history.DB).is_file():
        return 0
    with history.archive(folder) as db:
        return db.execute("SELECT count(*) FROM events").fetchone()[0]


def _replay(sandbox, actor, partial=False):
    """The workflow without the gate. Only ever called on a disposable copy."""
    lock = claim(sandbox)
    try:
        run_id = _open_run(sandbox, actor, "inputs")
    except BaseException:
        lock.close()
        raise
    return _execute(sandbox, run_id, lock, gate=False, partial=partial)


def available(folder):
    """Phase 3: the cutoffs present in the inbox, which must be the earliest ones, in order."""
    specs = delivery.cutoffs()
    inbox = folder / "inbox"
    present = [day for day in specs if (inbox / day).is_dir()]
    return {day: specs[day] for day in present} if present == list(specs)[:len(present)] else None


def _backtest(folder, record, partial=False):
    """Replay the workflow three times. Return the reports to expect, or the reason to stop.

    `record(attempt, key, label, result, problem, ms)` saves each outcome as it finishes.
    """
    saved_reports = _files(folder / "history")
    wanted = (available(folder) or {}) if partial else delivery.cutoffs()
    expected = None
    with TemporaryDirectory(prefix="throughline-backtest-") as temp:
        scratch, copy = Path(temp) / "scratch", Path(temp) / "saved"
        _copy_state(folder, scratch, with_history=False)
        _copy_state(folder, copy, with_history=True)
        for attempt, (key, label) in enumerate(BACKTESTS, 1):
            sandbox = scratch if key == "scratch" else copy
            before, events_before = _files(sandbox / "history"), _events(sandbox)
            start = time.monotonic()
            result = _replay(sandbox, f"Backtest {attempt}", partial)
            after = _files(sandbox / "history")
            problem = None
            if result["status"] != "success":
                cutoff = result["cutoff"] or ""
                where = STEPS[result["step"]] + (f" · {cutoff}" if cutoff and not result["message"].startswith(cutoff) else "")
                problem = f"stopped at {where}: {result['message']}"
            elif key == "scratch" and result["added"] != len(wanted):
                problem = f"loaded {result['added']} of {len(wanted)} deliveries into an empty archive."
            elif key == "saved" and any(after.get(name) != digest for name, digest in saved_reports.items()
                                        if name != "index.html"):
                problem = "an earlier verified report would change."
            elif key == "repeat" and (result["added"] or after != before or _events(sandbox) != events_before):
                problem = "repeating the run would add records or change reports."
            elif expected is not None and after != expected:
                problem = "produced different reports from backtest 1."
            record(attempt, key, label, result, problem, round((time.monotonic() - start) * 1000))
            if problem:
                return {"attempt": attempt, "label": label, "result": result, "problem": problem}
            expected = expected or after
    return {"expected": expected}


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


def _execute(folder, run_id, lock, gate=True, partial=False):
    start = time.monotonic()
    with closing(lock), closing(sqlite3.connect(folder / DB, isolation_level=None)) as db:
        db.row_factory = sqlite3.Row

        def progress(step, day=None):
            db.execute("UPDATE automation_runs SET step=?, cutoff=? WHERE id=?", (step, day, run_id))

        def finish(status, message, recovery=""):
            elapsed = round((time.monotonic() - start) * 1000)
            db.execute("""UPDATE automation_runs SET status=?, message=?, recovery=?, finished_at=?, duration_ms=?
                          WHERE id=?""", (status, message, recovery, _now(), elapsed, run_id))
            row = dict(db.execute("SELECT * FROM automation_runs WHERE id=?", (run_id,)).fetchone())
            _attach_backtests(db, [row])
            return row

        def record(attempt, key, label, result, problem, ms):
            db.execute("""INSERT INTO automation_backtests
                          (run_id, attempt, scenario, status, step, cutoff, added, duration_ms, message)
                          VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                       (run_id, attempt, key, "fail" if problem else "pass", result["step"], result["cutoff"],
                        result["added"], ms, problem or result["message"]))

        step, day, expected = "backtest", None, None
        try:
            if gate:
                # The standing rule: three passing backtests, or the live workflow does not run.
                progress(step)
                live = _live_state(folder)
                # Phase 1 calls keep their original form; only Phase 3 intake runs pass partial.
                outcome = _backtest(folder, record, partial) if partial else _backtest(folder, record)
                if "problem" in outcome:
                    stopped = outcome["result"]
                    progress(step, stopped["cutoff"])
                    status = "incomplete" if stopped["status"] == "incomplete" else "failed"
                    return finish(status, f"Backtest {outcome['attempt']} of {len(BACKTESTS)} ({outcome['label']}) "
                                          f"{outcome['problem']} The live workflow did not run.",
                                  stopped["recovery"] or RECOVERY[step])
                if _live_state(folder) != live:
                    return finish("failed", "The real files changed while the backtests ran. "
                                            "The live workflow did not run.", RECOVERY[step])
                expected = outcome["expected"]
            step, day = "inputs", None
            specs = delivery.cutoffs()
            if partial:
                # Phase 3 intake stages one delivery at a time: load the cutoffs that have arrived, in order.
                specs = available(folder)
                if not specs:
                    return finish("incomplete", "No complete run of deliveries is in the inbox yet.",
                                  "Deliveries load in date order. Send the earliest missing cutoff through intake.")
            inbox = _local(folder, "inbox")
            if inbox.is_dir() and any(p.name not in delivery.cutoffs() and p.name != ".DS_Store" for p in inbox.iterdir()):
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
                if expected is not None and _files(stage) != expected:
                    # Publish only exactly what the three backtests produced.
                    return finish("failed", "The live reports differ from the backtested reports. Nothing was published.",
                                  RECOVERY["verify"])
                step = "save"
                progress(step, receipts[-1]["stop_exclusive"][:10])
                _refresh(stage, _local(folder, "history"), receipts)
            passed = f"{len(BACKTESTS)} of {len(BACKTESTS)} backtests passed. " if gate else ""
            return finish("success", f"{passed}{len(receipts)} dated reports verified. Ready for analyst review.")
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


def _open_run(folder, actor, step):
    with closing(sqlite3.connect(_local(folder, DB))) as db, db:
        db.executescript((database.SQL / "automation.sql").read_text(encoding="utf-8"))
        _interrupt_orphan(db)
        return db.execute("""INSERT INTO automation_runs (started_at, actor, status, step)
                             VALUES (?, ?, 'running', ?)""", (_now(), actor, step)).lastrowid


def _execute_then_monitor(folder, run_id, lock, actor, partial=False):
    """Phase 2: a successful live run hands the verified history to KPI monitoring,
    which takes the workflow lock again and passes its own three backtests first."""
    result = _execute(folder, run_id, lock, partial=partial) if partial else _execute(folder, run_id, lock)
    if result["status"] == "success":
        from . import alerts  # imported here: alerts builds on this module
        try:
            result["monitoring"] = alerts.run(folder, f"{actor} · after reporting run #{run_id}")
        except alerts.Busy:
            result["monitoring"] = None
    return result


def run(folder, actor="Terminal", *, background=False, monitor=False, partial=False):
    """Reserve and record the run before returning control to the browser.

    Every run is gated by three backtests; there is deliberately no way to skip them.
    With monitor=True a successful run is followed by a KPI monitoring run (alerts.py).
    """
    lock = claim(folder)
    try:
        run_id = _open_run(folder, actor, "backtest")
        if background:
            target, args = ((_execute_then_monitor, (folder, run_id, lock, actor, partial)) if monitor
                            else (_execute, (folder, run_id, lock, True, partial) if partial else (folder, run_id, lock)))
            threading.Thread(target=target, args=args, name="throughline-reporting", daemon=False).start()
            return {"id": run_id}
    except BaseException:
        lock.close()
        raise
    if monitor:
        return _execute_then_monitor(folder, run_id, lock, actor, partial)
    return _execute(folder, run_id, lock, partial=partial) if partial else _execute(folder, run_id, lock)
