"""Repeatable fictional measurements, isolated from local accounts, reports and alert history."""

import json
import platform
import sqlite3
import statistics
import time
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from . import automation, autotest, config, delivery, history, pipeline, results


def _timed(operation):
    start = time.perf_counter()
    result = operation()
    return result, round((time.perf_counter() - start) * 1000, 2)


def _queries(path):
    readings = []
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        base = db.execute("SELECT count(*) FROM events").fetchone()[0]
        for scale in (1, 10):
            if scale == 10:
                # New request keys, same distribution of events. Never submit this copy to the importer.
                for i in range(1, 10):
                    for table, cols in (("requests", "week,work_type,urgency"), ("events", "sequence,step,occurred_at")):
                        db.execute(f"INSERT INTO {table} SELECT scope,?||request,{cols} FROM {table} WHERE request LIKE 'W%'",
                                   (f"{i}-",))
                db.commit()
            events = db.execute("SELECT count(*) FROM events").fetchone()[0]
            if events != base * scale:
                raise ValueError("unexpected event scale")
            times = []
            for _ in range(3):
                data, ms = _timed(lambda: results.snapshot(db))
                times.append(ms)
            keys = {(r["scope"], r["week"], r["work_type"], r["urgency"]) for r in data["weekly"]}
            old = """SELECT i.* FROM weekly_intervals i JOIN weekly_maintenance w
                     USING (scope,week,work_type,urgency) WHERE w.requests>=5 ORDER BY scope,week,work_type,urgency,stage"""
            new = "SELECT * FROM weekly_intervals ORDER BY scope,week,work_type,urgency,stage"
            old_times, new_times = [], []
            for _ in range(3):
                original, ms = _timed(lambda: list(db.execute(old)))
                old_times.append(ms)
                selected, ms = _timed(lambda: [r for r in db.execute(new) if tuple(r[:4]) in keys])
                new_times.append(ms)
                if original != selected or len(selected) != len(data["intervals"]):
                    raise ValueError("cohort selection changed")
            readings.append(dict(events=events, db_bytes=path.stat().st_size, snapshot_ms=times,
                                 interval_join_ms=statistics.median(old_times), reuse_keys_ms=statistics.median(new_times)))
    return readings


def measure():
    with TemporaryDirectory(prefix="ThroughLine measurements ") as temp:
        folder = Path(temp)
        _, demo_ms = _timed(lambda: pipeline.demo(folder))
        delivery.prepare(folder / "inbox")
        run = automation.run(folder, "Performance exercise", monitor=True)
        if run["status"] != "success" or run["monitoring"]["status"] != "success":
            raise ValueError("measurement requires verified workflows")
        out = dict(demo_ms=demo_ms, reporting_ms=run["duration_ms"], monitoring_ms=run["monitoring"]["duration_ms"],
                   storage_bytes={name: (folder / name).stat().st_size for name in
                                  (history.DB, "alerts.sqlite", "automation.sqlite", "monitoring.sqlite")})
        out["storage_bytes"]["reports"] = sum(p.stat().st_size for p in (folder / "history").rglob("*") if p.is_file())
        private = autotest.PrivateServer(replace(config.Settings(), data=folder, report_dir=folder / "issues"))
        try:
            client = autotest.Client(private.url)
            client.sign_in(autotest.ORG_ADMIN, private.logins[autotest.ORG_ADMIN])
            for name in ("maintenance", "review", "alerts", "verify"):
                url = f"/api/{name}"
                if name != "alerts":
                    url += "?scope=R01&as_of=2026-09-28" + ("&view=review" if name == "verify" else "")
                times = []
                for _ in range(11):
                    (status, _), ms = _timed(lambda: client.json(url))
                    if status != 200:
                        raise ValueError(f"could not measure {name}")
                    times.append(ms)
                out[name] = {"first_ms": times[0], "warm_median_ms": round(statistics.median(times[1:]), 2)}
        finally:
            private.close()
        out["workloads"] = _queries(folder / pipeline.DB)
        if platform.system() in ("Darwin", "Linux"):
            import resource
            out["peak_process_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
                1 if platform.system() == "Darwin" else 1024)
        return out


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
