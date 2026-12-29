"""Phase 3 run orchestrator: one controlled, recoverable pipeline per organization.

    intake → validate → three backtests → reporting → monitoring → issue report

One command (python3 -m throughline run) and one button (Runs tab) start it. Each run writes a
record of its inputs, versions, stage status, timings and outcome. Every stage is safe to repeat:
accepted deliveries are decided once, the importer adds a cutoff once, and monitoring adds an
alert once. A run stopped part-way is marked interrupted by the next run, which carries on from
what was saved. Only one run per organization at a time. A failure leaves the last verified
reports and alerts as they were, because each stage publishes only after its own checks pass.
"""

import json
import sqlite3
import threading
import time
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import alerts, automation, delivery, history, intake, learning_engine, monitoring, policies, results, services

DB = "orchestrator.sqlite"
LOCK = "orchestrator.lock"
STAGES = (
    ("intake", "Find deliveries"),
    ("validate", "Map and validate"),
    ("backtests", "Backtest 3 times"),
    ("reporting", "Build and verify reports"),
    ("monitoring", "Monitor KPIs"),
    ("issues", "Issue report"),
)
SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    started_at TEXT NOT NULL,
    actor TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('running', 'success', 'held', 'failed', 'interrupted')),
    stage TEXT NOT NULL,
    finished_at TEXT,
    duration_ms INTEGER CHECK (duration_ms >= 0),
    inputs TEXT NOT NULL DEFAULT '[]',
    versions TEXT NOT NULL DEFAULT '{}',
    cutoffs TEXT NOT NULL DEFAULT '[]',
    reporting_run INTEGER,
    monitoring_run INTEGER,
    new_alerts INTEGER NOT NULL DEFAULT 0,
    message TEXT NOT NULL DEFAULT '',
    recovery TEXT NOT NULL DEFAULT '',
    resumed_from INTEGER REFERENCES runs (id)
);
CREATE UNIQUE INDEX IF NOT EXISTS one_active_orchestrated_run ON runs (status) WHERE status = 'running';
CREATE TRIGGER IF NOT EXISTS keep_finished_orchestrated_runs BEFORE UPDATE ON runs
WHEN OLD.status <> 'running'
BEGIN SELECT RAISE(ABORT, 'completed runs cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_orchestrated_history BEFORE DELETE ON runs
BEGIN SELECT RAISE(ABORT, 'run history cannot be deleted'); END;
CREATE TABLE IF NOT EXISTS stages (
    run_id INTEGER NOT NULL REFERENCES runs (id),
    position INTEGER NOT NULL,
    stage TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pass', 'fail', 'skipped', 'held')),
    duration_ms INTEGER NOT NULL CHECK (duration_ms >= 0),
    detail TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (run_id, position)
);
CREATE TRIGGER IF NOT EXISTS keep_stages BEFORE UPDATE ON stages
BEGIN SELECT RAISE(ABORT, 'stage results cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_stage_history BEFORE DELETE ON stages
BEGIN SELECT RAISE(ABORT, 'stage results cannot be deleted'); END;
"""


class Busy(ValueError):
    """Another run for this organization holds its run lock."""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def claim(folder):
    """One orchestrated run per organization folder; the OS frees the lock if the process dies."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / LOCK
    if path.is_symlink():
        raise ValueError("expected a local run lock")
    lock = sqlite3.connect(path, timeout=0, check_same_thread=False)
    try:
        lock.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as exc:
        lock.close()
        if "locked" in str(exc):
            raise Busy("A run for this organization is already in progress. Wait for it to finish.") from None
        raise
    return lock


def _connect(folder):
    path = folder / DB
    if path.is_symlink():
        raise ValueError("expected a local run history")
    db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def versions(firm):
    from . import keepalive
    mapping = intake.load_mapping(firm)
    return {"code": keepalive.code_version(), "mapping": mapping["version"], "policy": policies.VERSION,
            "rules": monitoring.load_rules()["version"], "engine": monitoring.ENGINE,
            "fictional_batch": next(iter(delivery.cutoffs().values()))["fictional_batch"]}


def _verified(folder):
    if services.is_engagement(folder):
        return services.cutoffs(folder)
    if not (folder / history.DB).is_file():
        return []
    with history.archive(folder) as db:
        return [r["stop_exclusive"][:10] for r in db.execute("SELECT stop_exclusive FROM batches ORDER BY 1")]


def _issue_report(report_dir, firm, run, stages, outcomes):
    """Device-only. Stage results and reason codes; no business values, file contents or paths."""
    report_dir.mkdir(parents=True, exist_ok=True)
    body = {"organization": firm, "run": run["id"], "status": run["status"], "finished_at": _now(),
            "stages": [{"stage": s["stage"], "status": s["status"], "ms": s["duration_ms"]} for s in stages],
            "deliveries": [{"id": o["id"], "status": o["status"], "reasons": sorted({p["code"] for p in o["problems"]})}
                           for o in outcomes]}
    stem = report_dir / "runs" / f"run-{firm}-{run['id']:05d}"
    stem.parent.mkdir(exist_ok=True)
    stem.with_suffix(".json").write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")
    lines = [f"# Run {run['id']} for {firm}: {run['status']}", ""]
    lines += [f"- {s['stage']}: {s['status']} ({s['duration_ms']} ms)" for s in stages]
    for o in body["deliveries"]:
        if o["reasons"]:
            lines.append(f"- Delivery {o['id']} {o['status']}: {', '.join(o['reasons'])}")
    lines.append("\nOpen the organization's Runs tab for plain-language reasons. Nothing here left this device.")
    stem.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return stem.with_suffix(".md").name


def _execute(folder, firm, run_id, lock, report_dir, resumed):
    start = time.monotonic()
    stages, outcomes = [], []
    with closing(lock), closing(_connect(folder)) as db:

        def stage(position, key, status, ms, detail=""):
            db.execute("UPDATE runs SET stage=? WHERE id=?", (key, run_id))
            db.execute("INSERT INTO stages (run_id, position, stage, status, duration_ms, detail) VALUES (?,?,?,?,?,?)",
                       (run_id, position, key, status, max(0, round(ms)), detail))
            stages.append({"stage": key, "status": status, "duration_ms": max(0, round(ms)), "detail": detail})

        def finish(status, message, recovery="", **extra):
            for position, (key, _) in enumerate(STAGES, 1):
                if position > len(stages) and key != "issues":
                    stage(position, key, "skipped", 0, "Not reached.")
            row = dict(db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone(), status=status)
            if report_dir is not None and (status != "success" or any(o["status"] == "quarantined" for o in outcomes)):
                t = time.monotonic()
                name = _issue_report(Path(report_dir), firm, row, stages, outcomes)
                stage(len(STAGES), "issues", "pass", (time.monotonic() - t) * 1000, f"Device-only issue report {name}.")
            else:
                stage(len(STAGES), "issues", "skipped", 0, "Nothing to report." if report_dir else "No report folder set.")
            fields = dict(status=status, message=message, recovery=recovery, finished_at=_now(),
                          duration_ms=round((time.monotonic() - start) * 1000),
                          inputs=json.dumps([{k: o[k] for k in ("id", "name", "cutoff", "status")} for o in outcomes]),
                          cutoffs=json.dumps(_verified(folder)), **extra)
            db.execute(f"UPDATE runs SET {', '.join(f'{k}=?' for k in fields)} WHERE id=?", (*fields.values(), run_id))
            return summary_row(db, run_id)

        try:
            # 1. Find deliveries, finishing any staging an interrupted run left behind.
            t = time.monotonic()
            with closing(intake.claim(folder)):
                intake.resume(folder)
                waiting = [p.name for p in sorted((folder / intake.FOLDER / "incoming").iterdir())
                           if p.name != ".DS_Store"]
            note = (f"Resumed after run {resumed} was interrupted. " if resumed else "")
            stage(1, "intake", "pass", (time.monotonic() - t) * 1000,
                  note + (f"{len(waiting)} deliver{'ies' if len(waiting) != 1 else 'y'} waiting." if waiting
                          else "No new deliveries."))
            # 2. Translate and validate; whole deliveries are staged or quarantined.
            t = time.monotonic()
            with closing(intake.claim(folder)):
                outcomes = intake.process(folder, firm, run_id)
            tally = {s: sum(o["status"] == s for o in outcomes) for s in ("accepted", "duplicate", "quarantined", "repeat")}
            words = [f"{n} {s}" for s, n in tally.items() if n]
            stage(2, "validate", "held" if tally["quarantined"] else "pass", (time.monotonic() - t) * 1000,
                  ", ".join(words) + "." if words else "Nothing to validate.")
            if any(p["code"].startswith("CP-") for o in outcomes for p in o["problems"]):
                return finish("held", "Intake policy stopped the run before reporting.",
                              "Remove the restricted delivery from incoming and correct it at the source.")
            if services.is_engagement(folder):  # Phase 4.5 services configuration
                return _engagement_stages(folder, run_id, stage, finish, tally)
            # 3-4. Three backtests, then reporting, for every cutoff that has arrived in order.
            if not automation.available(folder):
                stage(3, "backtests", "skipped", 0, "No accepted deliveries yet.")
                stage(4, "reporting", "skipped", 0, "No accepted deliveries yet.")
                return finish("held" if tally["quarantined"] else "success",
                              "No deliveries have been accepted yet." + (" See the held deliveries." if tally["quarantined"] else ""),
                              "Fix the held deliveries and place them in the intake folder again." if tally["quarantined"] else "")
            try:
                report = automation.run(folder, f"Run {run_id}", partial=True)
            except automation.Busy:
                stage(3, "backtests", "fail", 0, "Another reporting or monitoring task is running.")
                return finish("failed", "Another reporting or monitoring task was running, so this run stopped before "
                                        "reporting. Nothing was changed.", "Wait for it to finish, then run again.")
            tests = report.get("backtests", [])
            spent = sum(b["duration_ms"] or 0 for b in tests)
            passed = len(tests) == len(automation.BACKTESTS) and all(b["status"] == "pass" for b in tests)
            stage(3, "backtests", "pass" if passed else "fail", spent,
                  f"{sum(b['status'] == 'pass' for b in tests)} of {len(automation.BACKTESTS)} passed.")
            if not passed:
                return finish("failed", report["message"], report["recovery"], reporting_run=report["id"])
            stage(4, "reporting", "pass" if report["status"] == "success" else "fail",
                  (report["duration_ms"] or 0) - spent, report["message"])
            if report["status"] != "success":
                return finish("failed", report["message"], report["recovery"], reporting_run=report["id"])
            # 5. Monitoring, once the hand-worked acceptance cutoff is verified (Phase 2 requirement).
            if alerts.KNOWN_CUTOFF not in _verified(folder):
                stage(5, "monitoring", "skipped", 0, f"Monitoring starts once the {alerts.KNOWN_CUTOFF} cutoff, "
                                                     "which has hand-worked answers, is verified.")
                watch = None
            else:
                try:
                    watch = alerts.run(folder, f"Run {run_id}")
                except alerts.Busy:
                    stage(5, "monitoring", "fail", 0, "Another reporting or monitoring task is running.")
                    return finish("failed", "Reports were verified, but monitoring could not start because another task "
                                            "was running. Earlier alerts are unchanged.", "Run again.",
                                  reporting_run=report["id"])
                stage(5, "monitoring", "pass" if watch["status"] == "success" else "fail", watch["duration_ms"] or 0,
                      watch["message"])
                if watch["status"] != "success":
                    return finish("failed", "Reports were verified, but monitoring stopped: " + watch["message"],
                                  watch["recovery"], reporting_run=report["id"], monitoring_run=watch["id"])
            _background_learning(folder, run_id)
            held = tally["quarantined"]
            extra = dict(reporting_run=report["id"], monitoring_run=watch["id"] if watch else None,
                         new_alerts=watch["new_alerts"] if watch else 0)
            message = (f"{tally['accepted']} new deliver{'ies' if tally['accepted'] != 1 else 'y'} accepted; "
                       f"{len(_verified(folder))} verified cutoffs. Ready for analyst review.")
            if held:
                return finish("held", message + f" {held} deliver{'ies were' if held > 1 else 'y was'} held.",
                              "Read why each delivery was held, fix it and place it in the intake folder again.", **extra)
            return finish("success", message, **extra)
        except Exception as exc:  # noqa: BLE001 - recorded plainly; paths and values never shown
            position = len(stages) + 1
            key = STAGES[min(position, len(STAGES)) - 1][0]
            stage(position, key, "fail", 0, f"{type(exc).__name__}: the stage could not finish.")
            return finish("failed", f"{dict(STAGES)[key]} could not finish. Earlier verified results are unchanged.",
                          "Check the run history and the issue report, then run again.")


def _next_month(ym: str) -> str:
    year, month = (int(part) for part in ym.split("-"))
    return f"{year + 1}-01" if month == 12 else f"{year:04d}-{month + 1:02d}"


def _next_week(ymd: str) -> str:
    return (date.fromisoformat(ymd) + timedelta(days=7)).isoformat()


def _background_learning(folder: Path, run_id: int) -> None:
    """Always-on Stage 3/6 background Continuous Learning hook (TL-ANL-008).

    Runs automatically after verified Stage 2/3 outputs land, guarded by three disposable backtests
    inside learning_engine.run_learning_cycle(). Never invents targets, never alters historical
    reports, and never rolls back verified reports/alerts if a learning check is skipped.
    """
    try:
        actor = f"Background learning (Run {run_id})"
        if services.is_engagement(folder):
            cutoffs = services.cutoffs(folder)
            if not cutoffs:
                return
            latest = services.figures(folder, cutoffs[-1])
            scope_id = latest["client"]
            months = latest["months"]
            if not months:
                return
            margin_series = [(m["month"], m["gross_margin_pct"]) for m in months]
            rev_series = [(m["month"], m["revenue"]) for m in months]
            verified_actuals = [
                {
                    "metric": "gross_margin_pct",
                    "target_period": m["month"],
                    "actual_value": m["gross_margin_pct"],
                    "verified_source_ref": f"{scope_id}-{cutoffs[-1]}",
                }
                for m in months
                if m["gross_margin_pct"] is not None
            ]
            cfg = learning_engine.GuardrailConfig(
                config_version="background-services-v1",
                adverse_direction="down",
                min_history_for_forecast=4,
                provisional_below=6,
                lookback_window=6,
            )
            learning_engine.run_learning_cycle(
                folder,
                scope=scope_id,
                config=cfg,
                forecasts=[{
                    "metric": "gross_margin_pct",
                    "series": margin_series,
                    "next_period": _next_month(months[-1]["month"]),
                }],
                divergences=[{
                    "metric_a": "monthly_revenue",
                    "series_a": rev_series,
                    "metric_b": "gross_margin_pct",
                    "series_b": margin_series,
                    "adverse_b": "down",
                }],
                verified_actuals=verified_actuals,
                actor=actor,
            )
            return

        cutoffs = _verified(folder)
        if not cutoffs:
            return
        metrics_path = folder / "history" / cutoffs[-1] / "metrics.json"
        if not metrics_path.is_file():
            return
        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        by_scope: dict[str, list[tuple[str, object]]] = {}
        for row in metrics.get("intervals", []):
            if row.get("urgency") == "routine" and row.get("stage") == "first_visit":
                by_scope.setdefault(row["scope"], []).append((row["week"], row.get("median_hours")))
        for scope_id, rows in sorted(by_scope.items()):
            ordered = sorted(rows, key=lambda pair: pair[0])
            if not ordered:
                continue
            verified_actuals = [
                {
                    "metric": "routine_first_visit_median_hours",
                    "target_period": wk,
                    "actual_value": val,
                    "verified_source_ref": f"{scope_id}-{cutoffs[-1]}",
                }
                for wk, val in ordered
                if val is not None
            ]
            cfg = learning_engine.GuardrailConfig(
                config_version="background-property-v1",
                adverse_direction="up",
                min_history_for_forecast=4,
                provisional_below=6,
                lookback_window=8,
            )
            learning_engine.run_learning_cycle(
                folder,
                scope=scope_id,
                config=cfg,
                forecasts=[{
                    "metric": "routine_first_visit_median_hours",
                    "series": ordered,
                    "next_period": _next_week(ordered[-1][0]),
                }],
                verified_actuals=verified_actuals,
                actor=actor,
            )
    except Exception:  # noqa: BLE001 - background learning never disrupts verified reports or alerts
        return


def _engagement_stages(folder, run_id, stage, finish, tally):
    """Stages 3-5 for an engagement: three backtests, the ledger load, then the recorded checks."""
    client = services.marker(folder)["mapping"]
    if not services.available(folder, client):
        stage(3, "backtests", "skipped", 0, "No accepted deliveries yet.")
        stage(4, "reporting", "skipped", 0, "No accepted deliveries yet.")
        return finish("held" if tally["quarantined"] else "success",
                      "No deliveries have been accepted yet." + (" See the held deliveries." if tally["quarantined"] else ""),
                      "Fix the held deliveries and place them in the intake folder again." if tally["quarantined"] else "")
    try:
        result = services.run(folder, f"Run {run_id}")
    except automation.Busy:
        stage(3, "backtests", "fail", 0, "Another engagement task is running.")
        return finish("failed", "Another engagement task was running, so this run stopped. Nothing was changed.",
                      "Wait for it to finish, then run again.")
    tests = result["backtests"]
    spent = sum(b["duration_ms"] or 0 for b in tests)
    passed = len(tests) == len(automation.BACKTESTS) and all(b["status"] == "pass" for b in tests)
    stage(3, "backtests", "pass" if passed else "fail", spent,
          f"{sum(b['status'] == 'pass' for b in tests)} of {len(automation.BACKTESTS)} passed.")
    if not passed or result["status"] != "success":
        return finish("failed", result["message"], result["recovery"])
    stage(4, "reporting", "pass", max(0, (result["duration_ms"] or 0) - spent),
          f"{result['added']} new deliver{'ies' if result['added'] != 1 else 'y'} in the engagement ledger.")
    stage(5, "monitoring", "pass", 0, f"{result['new_checks']} new gross-margin check{'s' if result['new_checks'] != 1 else ''} recorded.")
    _background_learning(folder, run_id)
    message = (f"{tally['accepted']} new deliver{'ies' if tally['accepted'] != 1 else 'y'} accepted; "
               f"{len(services.cutoffs(folder))} verified cutoffs. Ready for analyst review.")
    if tally["quarantined"]:
        return finish("held", message + f" {tally['quarantined']} deliver{'ies were' if tally['quarantined'] > 1 else 'y was'} held.",
                      "Read why each delivery was held, fix it and place it in the intake folder again.")
    return finish("success", message)


def summary_row(db, run_id):
    row = dict(db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone())
    for key in ("inputs", "versions", "cutoffs"):
        row[key] = json.loads(row[key])
    row["stages"] = [dict(s) for s in db.execute("SELECT * FROM stages WHERE run_id=? ORDER BY position", (run_id,))]
    return row


def _open(folder, firm, actor):
    with closing(_connect(folder)) as db:
        db.execute("BEGIN IMMEDIATE")
        orphan = db.execute("SELECT id FROM runs WHERE status='running' ORDER BY id DESC LIMIT 1").fetchone()
        if orphan:
            db.execute("""UPDATE runs SET status='interrupted', finished_at=?, message='Run stopped part-way.',
                          recovery='The next run resumed it. Accepted deliveries were kept and nothing loaded twice.'
                          WHERE status='running'""", (_now(),))
        run_id = db.execute("INSERT INTO runs (started_at, actor, status, stage, versions, resumed_from) "
                            "VALUES (?, ?, 'running', 'intake', ?, ?)",
                            (_now(), actor, json.dumps(versions(firm)), orphan["id"] if orphan else None)).lastrowid
        db.execute("COMMIT")
    return run_id, (orphan["id"] if orphan else None)


def run(folder, firm, actor="Terminal", *, report_dir=None, background=False):
    folder = Path(folder)
    lock = claim(folder)
    try:
        run_id, resumed = _open(folder, firm, actor)
        if background:
            threading.Thread(target=_execute, args=(folder, firm, run_id, lock, report_dir, resumed),
                             name="throughline-run", daemon=False).start()
            return {"id": run_id}
    except BaseException:
        lock.close()
        raise
    return _execute(folder, firm, run_id, lock, report_dir, resumed)


def _mark_orphans(folder):
    """A 'running' row nobody holds the lock for was stopped part-way (for example, the computer restarted)."""
    try:
        lock = claim(folder)
    except Busy:
        return
    with closing(lock), closing(_connect(folder)) as db:
        db.execute("""UPDATE runs SET status='interrupted', finished_at=?, message='Run stopped part-way.',
                      recovery='Start a new run; it resumes safely.' WHERE status='running'""", (_now(),))


def summary(folder, limit=30):
    """The organization admin's Runs tab: runs, stages, deliveries with reasons, and what each run produced."""
    folder = Path(folder)
    data = {"stages": [{"key": k, "label": v} for k, v in STAGES], "runs": [], "deliveries": [],
            "time": {"processing_ms": 0, "review_minutes": 0, "correction_minutes": 0}}
    if (folder / DB).is_file():
        _mark_orphans(folder)
        with closing(results.reader(folder / DB)) as db:
            ids = [r["id"] for r in db.execute("SELECT id FROM runs ORDER BY id DESC LIMIT ?", (limit,))]
            data["runs"] = [summary_row(db, i) for i in ids]
    data["deliveries"] = intake.deliveries(folder)
    for d in data["deliveries"]:
        data["time"]["processing_ms"] += d["processing_ms"] or 0
        data["time"]["review_minutes"] += d["human_minutes"].get("review", 0)
        data["time"]["correction_minutes"] += d["human_minutes"].get("correction", 0)
    by_run = {}
    for d in data["deliveries"]:
        by_run.setdefault(d["run_id"], []).append(d)
    for run_row in data["runs"]:
        produced = [d["cutoff"] for d in by_run.get(run_row["id"], []) if d["status"] == "accepted"]
        run_row["links"] = {"reports": sorted(c for c in produced if c in run_row["cutoffs"]),
                            "alerts": run_row["monitoring_run"] is not None}
    data["incoming"] = intake.pending_labels(folder)
    if (folder / learning_engine.DB).is_file():
        data["learning"] = learning_engine.CalibrationLedger(folder / learning_engine.DB).summary()
    return data


def health(folder, limit=20):
    """For operators: run health only. No delivery names, reasons, cutoffs or business figures."""
    folder = Path(folder)
    if not (folder / DB).is_file():
        return {"runs": [], "deliveries": {}, "learning_runs": 0}
    _mark_orphans(folder)
    with closing(results.reader(folder / DB)) as db:
        runs = []
        for r in db.execute("SELECT id, started_at, status, duration_ms FROM runs ORDER BY id DESC LIMIT ?", (limit,)):
            stages = [{"stage": s["stage"], "status": s["status"], "duration_ms": s["duration_ms"]}
                      for s in db.execute("SELECT stage, status, duration_ms FROM stages WHERE run_id=? ORDER BY position",
                                          (r["id"],))]
            runs.append(dict(r, stages=stages))
    counts = {}
    for d in intake.deliveries(folder, limit=1000):
        counts[d["status"]] = counts.get(d["status"], 0) + 1
    learning_runs = 0
    if (folder / learning_engine.DB).is_file():
        with closing(results.reader(folder / learning_engine.DB)) as ldb:
            learning_runs = ldb.execute("SELECT count(*) FROM learning_runs").fetchone()[0]
    return {"runs": runs, "deliveries": counts, "learning_runs": learning_runs}
