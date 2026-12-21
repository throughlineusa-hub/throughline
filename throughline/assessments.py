"""Phase 4.5: favorable-change detection and target status, kept as two separate answers.

Direction answers "did this measure move far enough, the good way or the bad way, since the previous month?"
using only margins the founder approved (synthetic/favorable-margins.json). Target status answers "is the
measure at the level the client said it wants?" using only a target the client stated and someone recorded.
Neither answer implies the other, and neither says why a measure moved.

    Direction: Favorable change (one month) / Adverse movement (one month) / No qualifying change / Unknown,
               or Not assessed when no approved margin exists for the measure.
    Target:    Met / Not met / Not established / Unknown.

Unknown is never zero: a missing current or prior value, or a prior month that is not the consecutive
previous month, gives Unknown with the reason.
"""

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from . import database

MARGINS = database.ROOT / "synthetic" / "favorable-margins.json"
TARGETS = "targets.sqlite"
FAVORABLE, ADVERSE, NO_CHANGE, UNKNOWN, NOT_ASSESSED = (
    "Favorable change (one month)", "Adverse movement (one month)", "No qualifying change", "Unknown", "Not assessed")
MET, NOT_MET, NOT_ESTABLISHED = "Met", "Not met", "Not established"
DIRECTIONS = (FAVORABLE, ADVERSE, NO_CHANGE, UNKNOWN, NOT_ASSESSED)
TARGET_STATES = (MET, NOT_MET, NOT_ESTABLISHED, UNKNOWN)
COMPARISONS = {"at_least": "at least", "at_most": "at most"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS targets (id INTEGER PRIMARY KEY, scope TEXT NOT NULL, measure TEXT NOT NULL,
    comparison TEXT NOT NULL CHECK (comparison IN ('at_least', 'at_most')), value REAL NOT NULL, unit TEXT NOT NULL,
    source TEXT NOT NULL CHECK (length(source) BETWEEN 5 AND 300), actor TEXT NOT NULL, at TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS targets_keep BEFORE UPDATE ON targets BEGIN SELECT RAISE(ABORT, 'targets are append-only; record a new one'); END;
CREATE TRIGGER IF NOT EXISTS targets_stay BEFORE DELETE ON targets BEGIN SELECT RAISE(ABORT, 'targets are append-only'); END;
"""


class TargetError(ValueError):
    pass


def margins(path=MARGINS):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _next_month(month):
    y, m = int(month[:4]), int(month[5:7])
    return f"{y + (m == 12)}-{1 if m == 12 else m + 1:02d}"


def direction(measure, current, prior, period, prior_period, settings=None):
    """One month's movement against an approved margin. Returns {status, text, margin, source}."""
    settings = settings or margins()
    spec = settings["measures"].get(measure)
    if not spec or spec.get("status") != "approved":
        why = ("no approved favorable-change margin for this measure" if not spec
               else f"the favorable-change margin for {spec['label'].lower()} is {spec['status']}, not approved")
        return {"status": NOT_ASSESSED, "text": f"Not assessed: {why}.", "margin": None,
                "source": spec.get("source") if spec else None}
    base = {"margin": spec["margin"], "source": spec["source"], "version": settings["version"]}
    if current is None or prior is None:
        return {**base, "status": UNKNOWN, "text": "Unknown: the " + ("current" if current is None else "previous")
                + " month's value is unknown, and nothing reaches further back."}
    if not period or not prior_period or _next_month(str(prior_period)[:7]) != str(period)[:7]:
        return {**base, "status": UNKNOWN,
                "text": f"Unknown: the comparison month ({prior_period}) is not the month before {period}."}
    moved = round(current - prior, 2)
    toward = moved if spec["favorable"] == "up" else -moved
    unit = "points" if spec["unit"] == "%" else spec["unit"]
    if toward >= spec["margin"]:
        status = FAVORABLE
    elif toward <= -spec["margin"]:
        status = ADVERSE
    else:
        status = NO_CHANGE
    return {**base, "status": status, "change": moved,
            "text": f"{status}: {'+' if moved > 0 else ''}{moved:g} {unit} against the previous month; "
                    f"the approved margin is {spec['margin']:g} {unit[:-1] if spec['margin'] == 1 and unit == 'points' else unit}."}


def target_status(current, target):
    """Met / Not met against a client-stated target; Not established without one; Unknown without a value."""
    if not target:
        return {"status": NOT_ESTABLISHED, "text": "Not established: the client has not stated a target for this measure."}
    words = f"{COMPARISONS[target['comparison']]} {target['value']:g}{'%' if target['unit'] == '%' else ' ' + target['unit']}"
    if current is None:
        return {"status": UNKNOWN, "text": f"Unknown: the value is unknown, so it cannot be compared with the target ({words}).",
                "target": target}
    ok = current >= target["value"] if target["comparison"] == "at_least" else current <= target["value"]
    return {"status": MET if ok else NOT_MET, "target": target,
            "text": f"{MET if ok else NOT_MET}: {current:g}{'%' if target['unit'] == '%' else ' ' + target['unit']} against a client-stated target of {words} ({target['source']})."}


# ---- client-stated targets, recorded by a person ---------------------------------------------------------
def _db(folder):
    path = Path(folder) / TARGETS
    if path.is_symlink():
        raise TargetError("expected a local targets file")
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def record_target(folder, scope, measure, comparison, value, unit, source, actor):
    """Append a target the client stated. The newest one for a scope and measure applies to reports made after it."""
    if comparison not in COMPARISONS:
        raise TargetError("comparison must be at_least or at_most")
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not -1e9 < value < 1e9:
        raise TargetError("a target is a number")
    source = str(source or "").strip()
    if not 5 <= len(source) <= 300:
        raise TargetError("say where the target came from (who stated it and when), 5 to 300 characters")
    if measure not in margins()["measures"] and not str(measure).replace("_", "").isalnum():
        raise TargetError("choose a measure")
    with closing(_db(folder)) as db, db:
        db.execute("INSERT INTO targets (scope, measure, comparison, value, unit, source, actor, at) VALUES (?,?,?,?,?,?,?,?)",
                   (scope, measure, comparison, float(value), unit, source, actor,
                    datetime.now(timezone.utc).isoformat(timespec="seconds")))
    return targets(folder)


def targets(folder):
    """The current target for each (scope, measure), with how many earlier ones it replaced."""
    if not (Path(folder) / TARGETS).is_file():
        return {}
    with closing(_db(folder)) as db:
        rows = [dict(r) for r in db.execute("SELECT * FROM targets ORDER BY id")]
    out = {}
    for r in rows:
        key = (r["scope"], r["measure"])
        out[key] = {k: r[k] for k in ("comparison", "value", "unit", "source", "at")} | {"replaces": len(
            [x for x in rows if (x["scope"], x["measure"]) == key]) - 1}
    return out


def assess(rows, folder, settings=None):
    """Add direction and target status to performance rows {scope, measure, current, prior, period, prior_period}."""
    settings = settings or margins()
    stated = targets(folder)
    out = []
    for r in rows:
        target = stated.get((r["scope"], r["measure"]))
        if target:
            target = {k: v for k, v in target.items() if k != "replaces"}
        out.append({"scope": r["scope"], "measure": r["measure"], "label": r["label"],
                    "direction": direction(r["measure"], r.get("current"), r.get("prior"), r.get("period"),
                                           r.get("prior_period"), settings),
                    "target": target_status(r.get("current"), target)})
    return out
