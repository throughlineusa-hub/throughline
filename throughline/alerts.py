"""Phase 2 alert store and the on-demand KPI monitoring workflow.

Each organization keeps its alerts in its own data folder (alerts.sqlite) and its
run receipts in monitoring.sqlite. A run reads only the verified history: it rebuilds
each accepted cutoff, checks the screened figures against the verified dated report,
evaluates the rules (monitoring.py) and records the findings in one transaction.

Standing rule (automation-rule.md): every run first passes three backtests in
disposable copies. If any backtest fails, the live run does not change any alert.
"""

import hashlib
import json
import shutil
import sqlite3
import threading
import time
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from . import automation, database, history, monitoring, pipeline, results


ALERTS = "alerts.sqlite"
RUNS = "monitoring.sqlite"
STATUSES = {"new": "New", "acknowledged": "Acknowledged", "under_review": "Under review",
            "resolved": "Resolved", "reopened": "Reopened"}
ACTIVE = ("new", "acknowledged", "under_review", "reopened")
TRANSITIONS = {
    "new": ("acknowledged", "under_review", "resolved"),
    "acknowledged": ("under_review", "resolved"),
    "under_review": ("acknowledged", "resolved"),
    "resolved": ("reopened",),
    "reopened": ("acknowledged", "under_review", "resolved"),
}
RESOLUTIONS = {
    "action_planned": "Action planned or taken",
    "explained": "Explained; no change needed",
    "data_gap": "Data gap explained or corrected at the source",
    "not_applicable": "Not applicable to this property",
}
STEPS = {
    "backtest": "Backtest 3 times",
    "inputs": "Check verified reports",
    "evaluate": "Evaluate rules",
    "record": "Update alerts",
    "verify": "Verify alert history",
}
RECOVERY = {
    "backtest": "Fix the cause shown for the failed backtest, then retry. No alert was changed.",
    "inputs": "Run the reporting workflow in the Automation Center so every cutoff has a verified report, then retry.",
    "evaluate": "Check the rule settings on the Rules view, then retry.",
    "record": "Check the alert history; nothing from this run was saved. Retry.",
    "verify": "Check the alert history; nothing from this run was saved. Retry.",
}
BACKTESTS = (
    ("scratch", "from an empty alert store"),
    ("saved", "from today's saved alerts"),
    ("repeat", "repeated on the same copy"),
)
# The founder's acceptance cases on the pinned fictional history (synthetic/expected-results.md).
KNOWN_CUTOFF = "2026-10-05"
KNOWN = {
    "maintenance.first_visit|R01|repair|problem": "R01 sustained first-visit increase",
    "maintenance.first_visit|R02|repair|missing": "R02 insufficient reporting coverage",
    "monthly.collection|R02||missing": "R02 July rent collection unknown",
    "maintenance.first_visit|A01|common repair|withheld": "A01 comparison held",
    "monthly.occupancy|R01||no_action": "R01 occupancy control: no alert",
}


class Busy(ValueError):
    """Another reporting or monitoring task holds the organization's workflow lock."""


class ChangedEvidence(ValueError):
    """A cutoff that was already evaluated would now produce different evidence."""

    def __init__(self, day):
        self.day = day
        super().__init__(f"{day}: evidence recorded earlier would change. Nothing was saved. If the monitoring code "
                         "was changed on purpose, raise monitoring.ENGINE so earlier evidence stays under its own version.")


class InputProblem(ValueError):
    def __init__(self, day, message):
        self.day = day
        super().__init__(message)


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _sql(name):
    return (database.SQL / name).read_text(encoding="utf-8")


# ---- the alert store ----------------------------------------------------------------
def connect(folder):
    """Open (and if needed create) the organization's alert file for writing."""
    path = automation._local(Path(folder), ALERTS)
    db = sqlite3.connect(path, timeout=10, isolation_level=None, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(_sql("alerts.sql"))
    return db


def reader(folder):
    """Read-only, or None before the first run."""
    path = Path(folder) / ALERTS
    if path.is_symlink() or not path.is_file():
        return None
    return results.reader(path)


def settings(db):
    if db is None:
        return {}
    return {row["rule"]: json.loads(row["setting"]) for row in db.execute("SELECT * FROM rule_settings ORDER BY rule")}


def rules_for(folder):
    """The fictional rule file with this organization's saved adjustments."""
    db = reader(folder)
    with closing(db) if db else _nothing():
        return monitoring.effective(monitoring.load_rules(), settings(db))


class _nothing:
    def __enter__(self):
        return None

    def __exit__(self, *exc):
        return False


def save_setting(folder, rule_id, setting, actor):
    defaults = monitoring.load_rules()
    if rule_id not in {r["id"] for r in defaults["rules"]}:
        raise ValueError("no such rule")
    if not isinstance(setting, dict):
        raise ValueError("setting must be an object")
    with closing(connect(folder)) as db:
        db.execute("BEGIN IMMEDIATE")
        current = settings(db)
        before = current.get(rule_id, {})
        clean = {k: setting[k] for k in monitoring.EDITABLE if k in setting}
        if set(setting) - set(monitoring.EDITABLE):
            raise ValueError(f"only {', '.join(monitoring.EDITABLE)} can be changed")
        current[rule_id] = clean
        monitoring.effective(defaults, current)  # refuses anything outside the rule file's limits
        db.execute("INSERT OR REPLACE INTO rule_settings VALUES (?, ?, ?, ?)",
                   (rule_id, json.dumps(clean, sort_keys=True), _now(), actor))
        db.execute("INSERT INTO rule_changes (rule, at, actor, before, after) VALUES (?, ?, ?, ?, ?)",
                   (rule_id, _now(), actor, json.dumps(before, sort_keys=True), json.dumps(clean, sort_keys=True)))
        db.execute("COMMIT")
    return clean


def _event(db, alert_id, actor, action, *, before=None, after=None, cutoff=None, note="", run_id=None, at=None):
    db.execute("""INSERT INTO alert_events (alert_id, at, actor, action, from_status, to_status, cutoff, note, run_id)
                  VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
               (alert_id, at or _now(), actor, action, before, after, cutoff, note, run_id))


def findings_digest(findings):
    joined = "\n".join(f["key"] + " " + monitoring.digest(f) for f in findings)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def record(db, day, fp, findings, run_id, now):
    """Apply one cutoff's findings inside the caller's transaction. Idempotent for a repeated cutoff."""
    if not findings or any(f["cutoff"] != day or f["evidence"]["source"] != monitoring.SOURCE.format(day=day)
                           for f in findings):
        raise ValueError("finding does not belong to this reporting cutoff")
    counts = Counter()
    seal = findings_digest(findings)
    seen = db.execute("SELECT digest FROM evaluations WHERE cutoff=? AND settings=?", (day, fp)).fetchone()
    if seen and seen["digest"] != seal:
        raise ChangedEvidence(day)
    if not seen:
        kinds = Counter(f["kind"] for f in findings)
        db.execute("""INSERT INTO evaluations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                   (day, fp, len(findings), kinds["problem"], kinds["missing"], kinds["withheld"], kinds["no_action"],
                    kinds["held"], seal, now, run_id))
        db.executemany("INSERT INTO checks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       [(day, fp, f["key"], f["rule"], f["kpi"], f["scope"], f["subject"] or "", f["kind"], f["title"])
                         for f in findings])
        db.executemany("INSERT INTO check_evidence VALUES (?, ?, ?, ?, ?)",
                       [(day, fp, f["key"], monitoring.digest(f), json.dumps(f["evidence"], sort_keys=True, allow_nan=False))
                        for f in findings if f["kind"] not in monitoring.ALERT_KINDS])
        counts["evaluations"] += 1
    db.execute("""INSERT INTO selected_evaluation VALUES (?, ?)
                  ON CONFLICT(cutoff) DO UPDATE SET settings=excluded.settings
                  WHERE settings<>excluded.settings""", (day, fp))
    # Applying a cutoff again changes nothing unless the settings changed what it found.
    for f in findings:
        if f["kind"] == "held":
            continue  # Not evaluated: leave existing alerts for this check untouched.
        subject = f["subject"] or ""
        # The same check now ends differently: earlier conditions are no longer detected.
        for other in db.execute("SELECT * FROM alerts WHERE rule=? AND scope=? AND subject=? AND key<>?",
                                (f["rule"], f["scope"], subject, f["key"])).fetchall():
            if day < other["checked_cutoff"]:
                continue
            if other["present"]:
                db.execute("UPDATE alerts SET present=0, checked_cutoff=? WHERE id=?", (day, other["id"]))
                _event(db, other["id"], "monitoring", "not_detected", cutoff=day, run_id=run_id, at=now,
                       note=f"Not detected at the {monitoring.day_label(day, year=True)} cutoff: "
                            f"{monitoring.KINDS[f['kind']].lower()}. This does not show that the outcome improved.")
                counts["cleared"] += 1
            elif day > other["checked_cutoff"]:
                db.execute("UPDATE alerts SET checked_cutoff=? WHERE id=?", (day, other["id"]))
        if f["kind"] not in monitoring.ALERT_KINDS:
            continue
        body = json.dumps(f["evidence"], sort_keys=True, separators=(",", ":"), allow_nan=False)
        seal_one = monitoring.digest(f)
        alert = db.execute("SELECT * FROM alerts WHERE key=?", (f["key"],)).fetchone()
        if alert is None:
            alert_id = db.execute("""
                INSERT INTO alerts (key, rule, kpi, label, family, scope, subject, kind, reason, title, priority, status,
                                    first_cutoff, first_detected_at, last_cutoff, last_detected_at, present, checked_cutoff)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'new', ?, ?, ?, ?, 1, ?)""",
                (f["key"], f["rule"], f["kpi"], f["label"], f["family"], f["scope"], subject, f["kind"], f["reason"],
                 f["title"], f["priority"], day, now, day, now, day)).lastrowid
            _event(db, alert_id, "monitoring", "detected", after="new", cutoff=day, run_id=run_id, at=now,
                   note=f["title"])
            db.execute("INSERT INTO evidence VALUES (?, ?, ?, ?, ?, ?, ?)", (alert_id, day, fp, seal_one, body, now, run_id))
            counts["new_alerts"] += 1
            counts["evidence"] += 1
            continue
        held = db.execute("SELECT digest FROM evidence WHERE alert_id=? AND cutoff=? AND settings=?",
                          (alert["id"], day, fp)).fetchone()
        if held:
            if held["digest"] != seal_one:
                raise ChangedEvidence(day)
        else:
            db.execute("INSERT INTO evidence VALUES (?, ?, ?, ?, ?, ?, ?)", (alert["id"], day, fp, seal_one, body, now, run_id))
            counts["evidence"] += 1
        updates = {}
        if day > alert["last_cutoff"]:
            updates.update(last_cutoff=day, last_detected_at=now, title=f["title"], reason=f["reason"])
        elif day == alert["last_cutoff"] and (alert["title"], alert["reason"]) != (f["title"], f["reason"]):
            updates.update(title=f["title"], reason=f["reason"])
        if day >= alert["checked_cutoff"]:
            if not alert["present"]:
                updates["present"] = 1
            if day > alert["checked_cutoff"]:
                updates["checked_cutoff"] = day
        if updates:
            db.execute(f"UPDATE alerts SET {', '.join(k + '=?' for k in updates)} WHERE id=?", (*updates.values(), alert["id"]))
            _event(db, alert["id"], "monitoring", "returned" if "present" in updates else "detected_again",
                   cutoff=day, run_id=run_id, at=now, note=f["title"])
        if alert["status"] == "resolved" and day > (alert["resolved_cutoff"] or ""):
            db.execute("""UPDATE alerts SET status='reopened', reopened=reopened+1, resolved_at=NULL,
                          resolved_cutoff=NULL, resolution=NULL, resolution_note=NULL WHERE id=?""", (alert["id"],))
            _event(db, alert["id"], "monitoring", "reopened", before="resolved", after="reopened", cutoff=day,
                   run_id=run_id, at=now, note="Detected again at a cutoff after it was resolved.")
            counts["reopened"] += 1
    return counts


def decision_state(db):
    """Everything a run decides, without clock times or row numbers, for comparing runs."""
    if db is None or not db.execute("SELECT 1 FROM sqlite_master WHERE name='alerts'").fetchone():
        return {"alerts": [], "evidence": [], "events": [], "evaluations": []}
    upgraded = db.execute("SELECT 1 FROM sqlite_master WHERE name='rule_versions'").fetchone()
    return {
        "versions": [tuple(r) for r in db.execute("SELECT * FROM rule_versions ORDER BY settings")] if upgraded else [],
        "selected": [tuple(r) for r in db.execute("SELECT * FROM selected_evaluation ORDER BY cutoff")] if upgraded else [],
        "quiet": [tuple(r) for r in db.execute(
            "SELECT cutoff, settings, key, digest FROM check_evidence ORDER BY 1,2,3")] if upgraded else [],
        "alerts": [tuple(r) for r in db.execute("""
            SELECT key, kind, title, priority, status, first_cutoff, last_cutoff, present, checked_cutoff,
                   resolved_cutoff, resolution, reopened FROM alerts ORDER BY key""")],
        "evidence": [tuple(r) for r in db.execute("""
            SELECT a.key, e.cutoff, e.settings, e.digest FROM evidence e JOIN alerts a ON a.id = e.alert_id
            ORDER BY a.key, e.cutoff, e.settings""")],
        "events": sorted(tuple(r) for r in db.execute("""
            SELECT a.key, v.actor = 'monitoring', v.action, coalesce(v.from_status, ''), coalesce(v.to_status, ''),
                   coalesce(v.cutoff, '') FROM alert_events v JOIN alerts a ON a.id = v.alert_id""")),
        "evaluations": [tuple(r) for r in db.execute("SELECT cutoff, settings, digest FROM evaluations ORDER BY 1, 2")],
    }


# ---- people acting on alerts -------------------------------------------------------
def _alert(db, alert_id):
    try:
        number = int(alert_id)
    except (TypeError, ValueError):
        raise LookupError("no such alert") from None
    row = db.execute("SELECT * FROM alerts WHERE id=?", (number,)).fetchone()
    if row is None:
        raise LookupError("no such alert")
    return row


def _note(note, required=False):
    text = " ".join(str(note or "").split())
    if len(text) > 1000:
        raise ValueError("notes are limited to 1,000 characters")
    if required and len(text) < 5:
        raise ValueError("add a short note (5 characters or more) explaining the decision")
    return text


def transition(folder, alert_id, status, actor, note="", resolution=None):
    """Move an alert through its lifecycle. Resolving needs a reason and a note."""
    if status not in STATUSES:
        raise ValueError(f"status must be one of: {', '.join(STATUSES)}")
    with closing(connect(folder)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            alert = _alert(db, alert_id)
            if status not in TRANSITIONS[alert["status"]]:
                raise ValueError(f"an alert that is {STATUSES[alert['status']].lower()} cannot move to "
                                 f"{STATUSES[status].lower()}")
            text = _note(note, required=status in ("resolved", "reopened"))
            if status == "resolved":
                if resolution not in RESOLUTIONS:
                    raise ValueError(f"choose a resolution: {', '.join(RESOLUTIONS)}")
                reviewed = db.execute("SELECT max(cutoff) FROM evaluations").fetchone()[0] or alert["last_cutoff"]
                db.execute("""UPDATE alerts SET status='resolved', resolved_at=?, resolved_cutoff=?, resolution=?,
                              resolution_note=? WHERE id=?""", (_now(), reviewed, resolution, text, alert["id"]))
                text = f"{RESOLUTIONS[resolution]}. {text}"
            elif status == "reopened":
                db.execute("""UPDATE alerts SET status='reopened', reopened=reopened+1, resolved_at=NULL,
                              resolved_cutoff=NULL, resolution=NULL, resolution_note=NULL WHERE id=?""", (alert["id"],))
            else:
                db.execute("UPDATE alerts SET status=? WHERE id=?", (status, alert["id"]))
            _event(db, alert["id"], actor, "status", before=alert["status"], after=status, note=text)
            db.execute("COMMIT")
        except BaseException:
            db.execute("ROLLBACK")
            raise
    return alert["id"]


def set_priority(folder, alert_id, priority, actor, note=""):
    if priority not in monitoring.PRIORITIES:
        raise ValueError("priority must be high, medium or low")
    with closing(connect(folder)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            alert = _alert(db, alert_id)
            if alert["priority"] != priority:
                db.execute("UPDATE alerts SET priority=? WHERE id=?", (priority, alert["id"]))
                _event(db, alert["id"], actor, "priority", before=alert["priority"], after=priority, note=_note(note))
            db.execute("COMMIT")
        except BaseException:
            db.execute("ROLLBACK")
            raise


def add_note(folder, alert_id, note, actor):
    with closing(connect(folder)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            alert = _alert(db, alert_id)
            _event(db, alert["id"], actor, "note", note=_note(note, required=True))
            db.execute("COMMIT")
        except BaseException:
            db.execute("ROLLBACK")
            raise


# ---- reading alerts for the workspace --------------------------------------------------
def selected(db, day):
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='selected_evaluation'").fetchone():
        row = db.execute("SELECT settings FROM selected_evaluation WHERE cutoff=?", (day,)).fetchone()
        if row:
            return row[0]
    return db.execute("SELECT settings FROM evaluations WHERE cutoff=? ORDER BY recorded_at DESC LIMIT 1",
                      (day,)).fetchone()[0]


def validate_body(scope, rule, day, record):
    body = record["body"]
    if (monitoring.digest({"evidence": body}) != record["digest"] or body["rule"]["id"] != rule
            or scope not in body["where"].split(" · ") or body["source"] != monitoring.SOURCE.format(day=day)):
        raise ChangedEvidence(day)


def proof(folder, scope, day, fp, key):
    """Fetch the specified scoped check, never the current editable rule in its place."""
    db = reader(folder)
    if db is None:
        raise LookupError
    with closing(db):
        db.execute("BEGIN")
        args = (day, fp, key, scope)
        row = db.execute("""SELECT c.rule, c.kind, c.title, e.recorded_at, e.run_id
                            FROM checks c JOIN evaluations e USING (cutoff,settings)
                            WHERE c.cutoff=? AND c.settings=? AND c.key=? AND c.scope=?""", args).fetchone()
        if not row:
            raise LookupError
        version = None
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='rule_versions'").fetchone():
            version = db.execute("SELECT engine, rules FROM rule_versions WHERE settings=?", (fp,)).fetchone()
        if row["kind"] in monitoring.ALERT_KINDS:
            found = db.execute("""SELECT e.body, e.digest FROM evidence e JOIN alerts a ON a.id=e.alert_id
                                  WHERE e.cutoff=? AND e.settings=? AND a.key=? AND a.scope=?""", args).fetchone()
        elif version:
            found = db.execute("SELECT body, digest FROM check_evidence WHERE cutoff=? AND settings=? AND key=?",
                               args[:3]).fetchone()
        else:
            found = None  # Phase 2 stored titles only for quiet checks.
        if not found:
            raise ChangedEvidence(day)
        record = dict(row, body=json.loads(found["body"]), digest=found["digest"], engine=None, rules=None)
        validate_body(scope, row["rule"], day, record)
        if version:
            record.update(engine=version["engine"], rules=json.loads(version["rules"]))
            if monitoring.fingerprint(record["rules"], record["engine"]) != fp:
                raise ChangedEvidence(day)
        return record


def overview(folder, scopes):
    """Alerts, latest checks and history for the given scopes only."""
    keep = set(scopes)
    db = reader(folder)
    empty = {"alerts": [], "checks": [], "cutoffs": [], "latest_cutoff": None, "history": []}
    if db is None:
        return empty
    with closing(db):
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='alerts'").fetchone():
            return empty
        db.execute("BEGIN")
        alerts = [dict(r) for r in db.execute("SELECT * FROM alerts ORDER BY id") if r["scope"] in keep]
        latest = db.execute("SELECT max(cutoff) FROM evaluations").fetchone()[0]
        fp = selected(db, latest) if latest else None
        current = []
        cutoffs = [r[0] for r in db.execute("SELECT DISTINCT cutoff FROM evaluations ORDER BY cutoff")]
        history_rows = []
        for day in cutoffs:
            setting = selected(db, day)
            rows = [dict(r) for r in db.execute("SELECT * FROM checks WHERE cutoff=? AND settings=? ORDER BY key",
                                                (day, setting)) if r["scope"] in keep]
            tally = Counter(r["kind"] for r in rows)
            history_rows.append({"cutoff": day, **{k: tally[k] for k in monitoring.KINDS}, "checks": len(rows),
                                 "findings": rows})
            if day == latest:
                current = rows
        for a in alerts:
            a["status_label"] = STATUSES[a["status"]]
            a["kind_label"] = monitoring.KINDS[a["kind"]]
        return {"alerts": alerts, "checks": current, "cutoffs": cutoffs, "latest_cutoff": latest, "history": history_rows,
                "settings": fp}


def detail(folder, alert_id, scopes):
    db = reader(folder)
    if db is None:
        raise LookupError("no such alert")
    with closing(db):
        db.execute("BEGIN")
        alert = dict(_alert(db, alert_id))
        if alert["scope"] not in set(scopes):
            raise PermissionError("this alert is outside your assigned properties")
        evidence = [dict(r, body=json.loads(r["body"])) for r in db.execute(
            "SELECT cutoff, settings, digest, body, recorded_at, run_id FROM evidence WHERE alert_id=? ORDER BY cutoff, recorded_at",
            (alert["id"],))]
        for record in evidence:
            validate_body(alert["scope"], alert["rule"], record["cutoff"], record)
        if not evidence:
            raise ChangedEvidence(alert["last_cutoff"])
        events = [dict(r) for r in db.execute("SELECT * FROM alert_events WHERE alert_id=? ORDER BY id", (alert["id"],))]
        later = None
        if alert["resolved_cutoff"]:
            for row in db.execute("""SELECT DISTINCT cutoff FROM evaluations WHERE cutoff > ? ORDER BY cutoff DESC""",
                                  (alert["resolved_cutoff"],)):
                later = db.execute("""SELECT cutoff, kind FROM checks
                                      WHERE rule=? AND scope=? AND subject=? AND cutoff=? AND settings=?""",
                                   (alert["rule"], alert["scope"], alert["subject"], row[0], selected(db, row[0]))).fetchone()
                if later:
                    break
    alert["status_label"] = STATUSES[alert["status"]]
    alert["kind_label"] = monitoring.KINDS[alert["kind"]]
    alert["resolution_label"] = RESOLUTIONS.get(alert["resolution"])
    if alert["status"] != "resolved":
        outcome = None
    elif later is None:
        outcome = ("Not yet re-evaluated: no reporting cutoff after the resolution. Resolving records that the review "
                   "is finished; it does not show that the outcome improved.")
    else:
        outcome = (f"At the {monitoring.day_label(later['cutoff'], year=True)} cutoff the check ended as "
                   f"{monitoring.KINDS[later['kind']].lower()}. This is an observation, not proof that the outcome "
                   "improved or that an action caused the change.")
    alert["outcome"] = outcome
    alert["transitions"] = list(TRANSITIONS[alert["status"]])
    return {"alert": alert, "evidence": evidence, "events": events, "resolutions": RESOLUTIONS}


# ---- measuring the work -------------------------------------------------------------
def _median(values):
    values = sorted(values)
    if not values:
        return None
    middle = len(values) // 2
    return values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / 2


def _seconds(start, end):
    return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()


def work_measures(folder):
    """Processing, review and correction times for the process as a whole, never per person."""
    runs = summary(folder)["runs"]
    done = [r for r in runs if r["status"] == "success" and r["duration_ms"] is not None]
    stopped = sorted((r for r in runs if r["status"] in ("failed", "incomplete") and r["finished_at"]), key=lambda r: r["id"])
    successes = sorted((r for r in runs if r["status"] == "success" and r["finished_at"]), key=lambda r: r["id"])
    recovery_times = []
    for r in stopped:
        fixed = next((x for x in successes if x["id"] > r["id"]), None)
        if fixed:
            recovery_times.append(_seconds(r["finished_at"], fixed["finished_at"]))
    first_response, to_resolve, reviewed = [], [], 0
    db = reader(folder)
    if db is not None:
        with closing(db):
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='alerts'").fetchone():
                for alert in db.execute("SELECT id, first_detected_at FROM alerts"):
                    people = [dict(e) for e in db.execute("""SELECT at, to_status FROM alert_events
                                                               WHERE alert_id=? AND action='status' ORDER BY id""", (alert["id"],))]
                    if people:
                        reviewed += 1
                        first_response.append(_seconds(alert["first_detected_at"], people[0]["at"]))
                        resolved = next((e for e in people if e["to_status"] == "resolved"), None)
                        if resolved:
                            to_resolve.append(_seconds(alert["first_detected_at"], resolved["at"]))
    return {
        "runs": len(runs), "successful_runs": len(done), "stopped_runs": len(stopped),
        "median_run_seconds": None if not done else round(_median([r["duration_ms"] for r in done]) / 1000, 2),
        "median_backtest_seconds": None if not done else round(_median([r["backtest_ms"] or 0 for r in done]) / 1000, 2),
        "last_run_seconds": None if not done else round(done[0]["duration_ms"] / 1000, 2),
        "alerts_reviewed": reviewed,
        "median_first_response_seconds": _median(first_response),
        "median_resolution_seconds": _median(to_resolve),
        "resolved": len(to_resolve),
        "median_recovery_seconds": _median(recovery_times),
        "recoveries": len(recovery_times),
    }


# ---- the monitoring workflow -----------------------------------------------------------
def _inputs(folder):
    """Rebuild each accepted cutoff from history and require it to match the verified dated report."""
    snapshots = []
    with history.archive(folder) as db:
        days = [r["stop_exclusive"][:10] for r in pipeline.published(folder, db)]
        if len(days) != db.execute("SELECT count(*) FROM batches").fetchone()[0]:
            raise InputProblem(None, "Unpublished cutoff. Finish the reporting workflow first.")
        for day in days:
            try:
                snap = pipeline.verified_report(folder, db, day)
            except (OSError, ValueError):
                raise InputProblem(day, f"{day}: the verified report differs from the history it was built from.") from None
            snapshots.append((day, snap))
    return snapshots


def known_answers(snapshots):
    """Return None when the founder's acceptance cases hold with the default rules, else what differs."""
    defaults = monitoring.effective(monitoring.load_rules(), {})
    worked = dict(snapshots).get(KNOWN_CUTOFF)
    if worked is None:
        return f"the worked cutoff {KNOWN_CUTOFF} is not among the verified reports"
    found = {f["key"]: f for f in monitoring.evaluate(worked, defaults)}
    missing = [label for key, label in KNOWN.items() if key not in found]
    if missing:
        return "worked answer not found: " + ", ".join(missing)
    r01 = found["maintenance.first_visit|R01|repair|problem"]["evidence"]
    counts = r01["counts"]
    if ((counts["recent"]["open"], counts["recent"]["requests"], counts["earlier"]["open"], counts["earlier"]["requests"])
            != (32, 75, 22, 67) or r01["current"]["value"] != 37.93):
        return "R01 open counts or latest median differ from 32 of 75, 22 of 67 and 37.93 hours"
    r02 = found["maintenance.first_visit|R02|repair|missing"]["title"]
    a01 = found["maintenance.first_visit|A01|common repair|withheld"]["title"]
    if "7 of 8" not in r02 or "4 of 8" not in a01:
        return "R02 or A01 reportable-week counts differ from 7 of 8 and 4 of 8"
    july = [p for p in found["monthly.collection|R02||missing"]["evidence"]["series"] if p["period"] == "2026-07"]
    if not july or july[0]["value"] is not None or july[0]["status"] != "unknown":
        return "R02 July rent collection is not reported as unknown"
    extra = sorted(k for k, f in found.items() if f["kind"] == "problem" and k not in KNOWN)
    if extra:
        return "an unexpected operational alert appeared at the worked cutoff"
    return None


def _process(folder, rules, run_id=None, progress=lambda step, day=None: None, expect=None, now=_now):
    """Read, evaluate and record. Everything is written in one transaction or not at all."""
    progress("inputs")
    snapshots = _inputs(folder)
    if not snapshots:
        raise InputProblem(None, "no accepted deliveries yet. Run the reporting workflow first.")
    progress("evaluate")
    fp = monitoring.fingerprint(rules)
    evaluated = []
    for day, snap in snapshots:
        progress("evaluate", day)
        evaluated.append((day, monitoring.evaluate(snap, rules)))
    progress("record")
    totals = Counter()
    with closing(connect(folder)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            version = json.dumps(rules, sort_keys=True, allow_nan=False)
            db.execute("INSERT OR IGNORE INTO rule_versions VALUES (?, ?, ?)", (fp, monitoring.ENGINE, version))
            stored = db.execute("SELECT engine, rules FROM rule_versions WHERE settings=?", (fp,)).fetchone()
            if tuple(stored) != (monitoring.ENGINE, version):
                raise ChangedEvidence(evaluated[0][0])
            for day, findings in evaluated:
                progress("record", day)
                totals.update(record(db, day, fp, findings, run_id, now()))
            progress("verify")
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("alert database integrity check failed")
            for row in db.execute("""
                    SELECT a.scope, a.rule, e.cutoff, e.digest, e.body FROM evidence e JOIN alerts a ON a.id=e.alert_id
                    UNION ALL
                    SELECT c.scope, c.rule, q.cutoff, q.digest, q.body FROM check_evidence q
                    JOIN checks c USING (cutoff,settings,key)"""):
                validate_body(row["scope"], row["rule"], row["cutoff"], dict(row, body=json.loads(row["body"])))
            for day, findings in evaluated:
                for f in findings:
                    if not db.execute("""
                            SELECT 1 FROM checks c LEFT JOIN alerts a ON a.key=c.key
                            LEFT JOIN evidence e ON e.alert_id=a.id AND e.cutoff=c.cutoff AND e.settings=c.settings
                            LEFT JOIN check_evidence q ON q.key=c.key AND q.cutoff=c.cutoff AND q.settings=c.settings
                            WHERE c.key=? AND c.cutoff=? AND c.settings=? AND coalesce(e.digest,q.digest)=?
                              AND c.scope=? AND c.kind=? AND c.title=?""",
                            (f["key"], day, fp, monitoring.digest(f), f["scope"], f["kind"], f["title"])).fetchone():
                        raise ValueError("a finding has no matching evidence")
            state = decision_state(db)
            digests = {day: findings_digest(findings) for day, findings in evaluated}
            if expect is not None and (digests != expect["digests"] or state != expect["state"]):
                raise ValueError("live alerts would differ from the backtested alerts")
            db.execute("COMMIT")
        except BaseException:
            db.execute("ROLLBACK")
            raise
    return {"digests": digests, "state": state, "counts": totals, "snapshots": snapshots,
            "checks": sum(len(f) for _, f in evaluated), "cutoffs": len(evaluated)}


def _files(folder):
    found = {}
    for name in (history.DB, ALERTS):
        path = automation._local(folder, name)
        if path.is_file():
            found[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    found.update({"history/" + key: value for key, value in automation._files(folder / "history").items()})
    found["rules"] = hashlib.sha256(monitoring.RULES.read_bytes()).hexdigest()
    return found


def _copy_state(source, target, with_alerts):
    target.mkdir(parents=True)
    archive = source / history.DB
    if archive.is_file():
        with closing(results.reader(archive)) as src, closing(sqlite3.connect(target / history.DB)) as dst:
            src.backup(dst)
    reports = source / "history"
    if reports.is_dir():
        shutil.copytree(reports, target / "history", symlinks=True)
    store = source / ALERTS
    if with_alerts and store.is_file():
        with closing(results.reader(store)) as src, closing(sqlite3.connect(target / ALERTS)) as dst:
            src.backup(dst)


def _describe(step, exc):
    if isinstance(exc, (InputProblem, ChangedEvidence)):
        return str(exc)
    return f"{STEPS[step]} could not finish."


def _backtest(folder, rules, save):
    """Three replays in disposable copies. Return what the live run must reproduce, or why to stop."""
    expected = None
    with TemporaryDirectory(prefix="throughline-monitor-backtest-") as temp:
        scratch, copy = Path(temp) / "scratch", Path(temp) / "saved"
        _copy_state(folder, scratch, with_alerts=False)
        _copy_state(folder, copy, with_alerts=True)
        for attempt, (key, label) in enumerate(BACKTESTS, 1):
            sandbox = scratch if key == "scratch" else copy
            with _opened(sandbox) as db:
                before = decision_state(db)
                before_rows = {row[:3]: row[3] for row in before["evidence"]}
                statuses = {row[0]: row[4] for row in before["alerts"]}
            where = {"step": "inputs"}
            start = time.monotonic()
            problem, outcome = None, None
            try:
                outcome = _process(sandbox, rules, progress=lambda step, day=None: where.update(step=step))
            except Exception as exc:  # noqa: BLE001 - each failure is reported as this backtest's result
                problem = f"stopped at {STEPS[where['step']]}: {_describe(where['step'], exc)}"
            if not problem:
                after = outcome["state"]
                if key == "scratch":
                    wrong = known_answers(outcome["snapshots"])
                    if wrong:
                        problem = f"did not match the worked answers: {wrong}."
                elif key == "saved":
                    kept = {row[:3]: row[3] for row in after["evidence"]}
                    if any(kept.get(name) != digest for name, digest in before_rows.items()):
                        problem = "evidence recorded earlier would change."
                    now_status = {row[0]: row[4] for row in after["alerts"]}
                    if any(now_status.get(k) != s and not (s == "resolved" and now_status.get(k) == "reopened")
                           for k, s in statuses.items()):
                        problem = "a status set by a person would change."
                elif key == "repeat" and after != before:
                    problem = "repeating the run would add or change alerts."
                if not problem and expected is not None and outcome["digests"] != expected:
                    problem = "produced different findings from backtest 1."
            save(attempt, key, label, problem, where["step"], round((time.monotonic() - start) * 1000))
            if problem:
                return {"attempt": attempt, "label": label, "problem": problem}
            expected = expected or outcome["digests"]
            if key == "repeat":
                return {"expected": {"digests": expected, "state": outcome["state"]}}
    return {"attempt": 3, "label": BACKTESTS[2][1], "problem": "did not finish."}


class _opened:
    def __init__(self, folder):
        self.db = reader(folder)

    def __enter__(self):
        return self.db

    def __exit__(self, *exc):
        if self.db:
            self.db.close()
        return False


def _open_run(folder, actor):
    path = automation._local(folder, RUNS)
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(_sql("monitoring.sql"))
        _interrupt_orphan(db)
        return db.execute("""INSERT INTO monitoring_runs (started_at, actor, status, step) VALUES (?, ?, 'running', 'backtest')""",
                          (_now(), actor)).lastrowid


def _interrupt_orphan(db):
    db.execute("""UPDATE monitoring_runs SET status='incomplete', message='Run interrupted. No alert was changed.',
                  recovery='Retry. Each cutoff is recorded once, so a retry cannot duplicate alerts.'
                  WHERE status='running'""")


def _execute(folder, run_id, lock):
    start = time.monotonic()
    with closing(lock), closing(sqlite3.connect(folder / RUNS, isolation_level=None)) as db:
        db.row_factory = sqlite3.Row
        state = {"step": "backtest", "backtest_ms": 0}

        def progress(step, day=None):
            state["step"] = step
            db.execute("UPDATE monitoring_runs SET step=?, cutoff=? WHERE id=?", (step, day, run_id))

        def finish(status, message, recovery="", counts=None):
            counts = counts or {}
            db.execute("""UPDATE monitoring_runs SET status=?, message=?, recovery=?, finished_at=?, duration_ms=?,
                          backtest_ms=?, cutoffs=?, checks=?, new_alerts=?, reopened=?, evidence=? WHERE id=?""",
                       (status, message, recovery, _now(), round((time.monotonic() - start) * 1000), state["backtest_ms"],
                        counts.get("cutoffs", 0), counts.get("checks", 0), counts.get("new_alerts", 0),
                        counts.get("reopened", 0), counts.get("evidence", 0), run_id))
            row = dict(db.execute("SELECT * FROM monitoring_runs WHERE id=?", (run_id,)).fetchone())
            _attach_backtests(db, [row])
            return row

        def save(attempt, key, label, problem, step, ms):
            state["backtest_ms"] += ms
            db.execute("""INSERT INTO monitoring_backtests (run_id, attempt, scenario, status, step, duration_ms, message)
                          VALUES (?, ?, ?, ?, ?, ?, ?)""",
                       (run_id, attempt, key, "fail" if problem else "pass", step, ms,
                        problem or f"Passed {label}."))

        try:
            progress("backtest")
            live = _files(folder)
            rules = rules_for(folder)
            outcome = _backtest(folder, rules, save)
            if "problem" in outcome:
                return finish("failed", f"Backtest {outcome['attempt']} of {len(BACKTESTS)} ({outcome['label']}) "
                                        f"{outcome['problem']} The live run did not run; no alert was changed.",
                              RECOVERY["backtest"])
            if _files(folder) != live:
                return finish("failed", "The alert or history files changed while the backtests ran (for example, "
                                        "someone updated an alert). The live run did not run.", RECOVERY["backtest"])
            done = _process(folder, rules, run_id, progress, expect=outcome["expected"])
            counts = dict(done["counts"], cutoffs=done["cutoffs"], checks=done["checks"])
            return finish("success", f"{len(BACKTESTS)} of {len(BACKTESTS)} backtests passed. {done['cutoffs']} verified "
                                     f"cutoffs, {done['checks']} checks: {counts.get('new_alerts', 0)} new alerts, "
                                     f"{counts.get('reopened', 0)} reopened, {counts.get('evidence', 0)} evidence records "
                                     "added. Ready for analyst review.", counts=counts)
        except Exception as exc:  # noqa: BLE001 - recorded for the admin; nothing was committed
            step = state["step"] if state["step"] in STEPS else "record"
            return finish("incomplete" if isinstance(exc, InputProblem) else "failed",
                          _describe(step, exc), RECOVERY[step])


def _attach_backtests(db, runs):
    for run in runs:
        run["backtests"] = []
    if not runs or not db.execute("SELECT 1 FROM sqlite_master WHERE name='monitoring_backtests'").fetchone():
        return
    by_id = {run["id"]: run for run in runs}
    for row in db.execute("SELECT * FROM monitoring_backtests WHERE run_id >= ? ORDER BY run_id, attempt", (min(by_id),)):
        if row["run_id"] in by_id:
            by_id[row["run_id"]]["backtests"].append(dict(row))


def summary(folder, limit=50):
    folder = Path(folder)
    path = automation._local(folder, RUNS)
    data = {"steps": [{"key": k, "label": v} for k, v in STEPS.items()],
            "backtests": [{"key": k, "label": v} for k, v in BACKTESTS], "runs": [], "last_success": None}
    if not path.is_file():
        return data
    with closing(results.reader(path)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='monitoring_runs'").fetchone():
            return data
        if db.execute("SELECT 1 FROM monitoring_runs WHERE status='running'").fetchone():
            try:
                with closing(automation.claim(folder)), closing(sqlite3.connect(path)) as writer, writer:
                    _interrupt_orphan(writer)
            except automation.Busy:
                pass  # A live worker still owns the run.
        db.execute("BEGIN")
        data["runs"] = [dict(r) for r in db.execute("SELECT * FROM monitoring_runs ORDER BY id DESC LIMIT ?", (limit,))]
        _attach_backtests(db, data["runs"])
        last = db.execute("SELECT id, finished_at FROM monitoring_runs WHERE status='success' ORDER BY id DESC LIMIT 1").fetchone()
        data["last_success"] = dict(last) if last else None
    return data


def health(folder, limit=10):
    """For ThroughLine operators: run outcomes and timings only, no business content."""
    keep = ("id", "started_at", "finished_at", "status", "step", "duration_ms", "backtest_ms")
    runs = summary(folder, limit)["runs"]
    return [dict({k: r[k] for k in keep}, step_label=STEPS.get(r["step"], r["step"]),
                 backtests_passed=sum(b["status"] == "pass" for b in r["backtests"]),
                 recovery=r["recovery"]) for r in runs]


def run(folder, actor="Terminal", *, background=False):
    """Reserve and record a monitoring run. Every run is gated by three backtests; there is no way to skip them."""
    folder = Path(folder)
    try:
        lock = automation.claim(folder)
    except automation.Busy:
        raise Busy("A reporting or monitoring task is already in progress. Check run history before retrying.") from None
    try:
        run_id = _open_run(folder, actor)
        if background:
            threading.Thread(target=_execute, args=(folder, run_id, lock), name="throughline-monitoring",
                             daemon=False).start()
            return {"id": run_id}
    except BaseException:
        lock.close()
        raise
    return _execute(folder, run_id, lock)
