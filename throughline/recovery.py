"""A closed recovery exercise. No caller-supplied paths and no persistent backup job.

python3 -m throughline.recovery builds, damages and restores a disposable fictional firm.
"""

import hashlib
import json
import shutil
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from . import accounts, alerts, automation, config, delivery, history, pipeline, results


DATABASES = (pipeline.DB, history.DB, automation.DB, alerts.ALERTS, alerts.RUNS, "accounts.sqlite")
FOLDERS = ("source", "inbox", "history")


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _state(folder, databases=DATABASES):
    """Compare logical content: a SQLite copy can have different physical page headers."""
    state = {}
    for name in databases:
        with closing(results.reader(folder / name)) as db:
            _require(db.execute("PRAGMA integrity_check").fetchone()[0] == "ok" and
                     not db.execute("PRAGMA foreign_key_check").fetchone(), "damaged practice database")
            state[name] = hashlib.sha256("\n".join(sorted(db.iterdump())).encode()).hexdigest()
    for name in FOLDERS:
        state[name] = automation._files(folder / name)
    for name in ("index.html", "metrics.json", "weekly.csv", "monthly.csv", "periods.csv", "intervals.csv"):
        state[name] = hashlib.sha256((folder / name).read_bytes()).hexdigest()
    return state


def _check_runs(run):
    watch = run.get("monitoring", {})
    for attempt in (run, watch):
        _require(attempt.get("status") == "success" and
                 [b["status"] for b in attempt["backtests"]] == ["pass"] * 3, "expected three successful backtests")
    return watch


def drill():
    """All writers are stopped during the copy. No workspaces, login files or issues are imported."""
    with TemporaryDirectory(prefix="ThroughLine recovery exercise ") as temp:
        root = Path(temp)
        firm, saved, candidate = root / "practice", root / "saved", root / "candidate"
        pipeline.demo(firm)
        delivery.prepare(firm / "inbox")
        _check_runs(automation.run(firm, "Recovery exercise", monitor=True))
        directory = json.loads(config.DEFAULT_DIRECTORY.read_text(encoding="utf-8"))
        store = accounts.Store(firm / "accounts.sqlite")
        logins = {u: p for _, u, _, p in store.seed(directory, config.DATA_FOLDERS, must_change=False)}
        worker = store.authenticate("org1.rentals", logins["org1.rentals"])[0]
        store.set_assignments("exercise", worker, ["R02"])
        item = next(a for a in alerts.overview(firm, ["R01"])["alerts"] if a["rule"] == "maintenance.first_visit")
        alerts.transition(firm, item["id"], "acknowledged", "exercise")
        alerts.save_setting(firm, "monthly.renewal", {"params": {"margin": 10}}, "exercise")
        before = _state(firm)
        started = time.perf_counter()
        shutil.copytree(firm, saved, ignore=shutil.ignore_patterns("*.sqlite*", "*.lock"))
        for name in DATABASES:
            with closing(results.reader(firm / name)) as src, closing(sqlite3.connect(saved / name)) as dst:
                src.backup(dst)
        _require(_state(saved) == before, "copy disagrees with the original")
        copy_time = time.perf_counter() - started
        size = sum(p.stat().st_size for p in saved.rglob("*") if p.is_file())

        # Lose a report and an entire store. Reject a damaged restore before accepting any candidate.
        (firm / "history/2026-09-28/metrics.json").unlink()
        (firm / alerts.ALERTS).unlink()
        shutil.copytree(saved, candidate)
        (candidate / history.DB).write_bytes(b"incomplete exercise copy")
        try:
            _state(candidate)
        except (ValueError, sqlite3.Error):
            shutil.rmtree(candidate)
        else:
            raise ValueError("incomplete restore was accepted")
        started = time.perf_counter()
        shutil.copytree(saved, candidate)
        _require(_state(candidate) == before, "restore disagrees with the original")
        pipeline.check(candidate)
        receipts = pipeline.historical_reports(candidate, verify=True)
        _require(len(receipts) == 3 and receipts[-1]["events"] == 5796, "lost a cutoff or an event")
        recovered = accounts.Store(candidate / "accounts.sqlite")
        _require(recovered.authenticate("org1.rentals", logins["org1.rentals"])[0] == worker and
                 recovered.user(worker)["scopes"] == ["R02"], "assignment or sign-in changed")
        restored = alerts.detail(candidate, item["id"], ["R01"])
        _require(restored["alert"]["status"] == "acknowledged" and restored["events"][-1]["action"] == "status",
                 "lost a human review")
        restore_time = time.perf_counter() - started
        started = time.perf_counter()
        rerun = automation.run(candidate, "Recovery retry", monitor=True)
        watch = _check_runs(rerun)
        _require((rerun["added"], watch["new_alerts"], watch["evidence"]) == (0, 0, 0), "retry duplicated work")
        _require(alerts.detail(candidate, item["id"], ["R01"]) == restored and
                 automation._files(candidate / "history") == before["history"], "retry changed reports or decisions")
        return {"copy_seconds": round(copy_time, 3), "verified_restore_seconds": round(restore_time, 3),
                "gated_retry_seconds": round(time.perf_counter() - started, 3), "copy_bytes": size,
                "reports": len(before["history"]), "databases": len(DATABASES), "events": receipts[-1]["events"]}


if __name__ == "__main__":
    result = drill()
    print("Fictional recovery: damaged restore refused; assignments, status, rules, evidence and reports preserved.")
    print(json.dumps(result, sort_keys=True))
