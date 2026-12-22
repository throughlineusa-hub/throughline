"""Engagement scope: the kickoff page, the package tracker and the current-state-to-goal view for one engagement.

Founder decision, December 21, 2026 (fictional demonstration only):

- **Kickoff page.** Goals, deliverables, exclusions and how the work will be accepted, on one page. Each change adds
  a version. A version counts as agreed only when the partner has signed for the firm and a person has recorded the
  client's sign-off in the client's own words. The tracker follows the latest agreed version, never a draft.
- **Tracker.** What the client bought, what has been delivered and what is left. A person sorts every request as
  included, a correction of our own work, or extra. The software never sorts one itself. An extra request reads
  "not agreed yet" until a person records the answer and where the written answer is kept.
- **Goal view.** Where the client is, where they want to be and the gap. The client's words stay apart from what the
  verified records show. A gap needs a target the client stated; without one it is not established.

Nothing here holds a price or an invoice, sends a message or changes a report. Minutes on an extra request belong to
the request and are never totaled for a person. Records live in scope.sqlite in the engagement's own folder and are
append-only. Every record is made by a person, so there is no automation to backtest.
"""

import json
import re
import sqlite3
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path

from . import assessments, engagement_report, services

DB = "scope.sqlite"
PARTIES = {"firm": "Consulting firm", "client": "Client"}
DELIVERY = {"delivered": "Delivered", "accepted": "Accepted by the client", "returned": "Returned for correction"}
NOT_STARTED = "Not delivered yet"
KINDS = {"included": "Included in the package", "correction": "Correction of our own work", "extra": "Extra"}
UNSORTED = "Not sorted yet"
NOT_AGREED = "Extra: not agreed yet"
ANSWERS = {"agreed_separately": "Extra: agreed separately", "swapped": "Extra: swapped for a deliverable",
           "declined": "Extra: not going ahead", "absorbed": "Extra: done at no charge"}
CHANGES_PAGE = ("agreed_separately", "swapped")  # the kickoff page no longer matches what was agreed
MEASURES = {k: (label, unit) for k, label, unit in engagement_report.MEASURES}
FIELDS = ("decision", "decision_owner", "package", "goals", "deliverables", "exclusions", "constraints", "acceptance", "follow_up")
LIMITS = ("A person sorts every request and records every answer. This page sends nothing, sets no price and does not show "
          "that a client understood or agreed beyond the words recorded here.")
SCHEMA = """
CREATE TABLE IF NOT EXISTS pages (version INTEGER PRIMARY KEY, body TEXT NOT NULL, actor TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS signoffs (id INTEGER PRIMARY KEY, version INTEGER NOT NULL REFERENCES pages(version),
    party TEXT NOT NULL CHECK (party IN ('firm','client')), name TEXT NOT NULL, words TEXT, actor TEXT NOT NULL,
    at TEXT NOT NULL, UNIQUE (version, party));
CREATE TABLE IF NOT EXISTS deliveries (id INTEGER PRIMARY KEY, deliverable TEXT NOT NULL, version INTEGER NOT NULL REFERENCES pages(version),
    event TEXT NOT NULL CHECK (event IN ('delivered','accepted','returned')), note TEXT NOT NULL, actor TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS requests (id TEXT PRIMARY KEY, version INTEGER NOT NULL REFERENCES pages(version), text TEXT NOT NULL,
    asked_by TEXT NOT NULL, asked_on TEXT NOT NULL, actor TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sorts (id INTEGER PRIMARY KEY, request TEXT NOT NULL REFERENCES requests(id),
    kind TEXT NOT NULL CHECK (kind IN ('included','correction','extra')), reason TEXT NOT NULL, actor TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS answers (id INTEGER PRIMARY KEY, request TEXT NOT NULL UNIQUE REFERENCES requests(id),
    version INTEGER NOT NULL REFERENCES pages(version),
    answer TEXT NOT NULL CHECK (answer IN ('agreed_separately','swapped','declined','absorbed')), note TEXT NOT NULL,
    deliverable TEXT, minutes INTEGER CHECK (minutes IS NULL OR minutes BETWEEN 1 AND 4800), actor TEXT NOT NULL, at TEXT NOT NULL);
"""
for _table in ("pages", "signoffs", "deliveries", "requests", "sorts", "answers"):
    SCHEMA += (f"CREATE TRIGGER IF NOT EXISTS {_table}_keep BEFORE UPDATE ON {_table} BEGIN SELECT RAISE(ABORT, 'scope records are append-only'); END;\n"
               f"CREATE TRIGGER IF NOT EXISTS {_table}_stay BEFORE DELETE ON {_table} BEGIN SELECT RAISE(ABORT, 'scope records are append-only'); END;\n")


class ScopeError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _db(folder):
    path = Path(folder) / DB
    if path.is_symlink():
        raise ScopeError(409, "expected a local scope file")
    db = sqlite3.connect(path, timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA)
    return db


class _write:
    """One write at a time, so two people cannot take the same number or answer the same request."""

    def __init__(self, folder):
        self.db = _db(folder)

    def __enter__(self):
        self.db.execute("BEGIN IMMEDIATE")
        return self.db

    def __exit__(self, kind, *_):
        self.db.execute("ROLLBACK" if kind else "COMMIT")
        self.db.close()


def _text(value, name, low, high, optional=False):
    if value is not None and not isinstance(value, str):
        raise ScopeError(400, f"{name}: write text")
    value = " ".join((value or "").split())
    if optional and not value:
        return None
    if not low <= len(value) <= high:
        raise ScopeError(400, f"{name}: {low} to {high:,} characters")
    return value


def _choice(value, allowed, name):
    if not isinstance(value, str) or value not in allowed:
        raise ScopeError(400, f"{name}: choose one of {', '.join(allowed)}")
    return value


def _list(value, name, low, high):
    if not isinstance(value, list) or not low <= len(value) <= high:
        raise ScopeError(400, f"{name}: list {low} to {high}, so the page stays on one sheet")
    return value


# ---- the kickoff page ----------------------------------------------------------------------------------------
def _clean(fields, earlier):
    """Validate one page. A deliverable keeps its number while its wording is unchanged."""
    if not isinstance(fields, dict) or set(fields) - set(FIELDS):
        raise ScopeError(400, "send only the kickoff page's fields")
    page = {"decision": _text(fields.get("decision"), "decision", 5, 300),
            "decision_owner": _text(fields.get("decision_owner"), "decision owner at the client", 2, 120),
            "package": _text(fields.get("package"), "package", 3, 120),
            "constraints": _text(fields.get("constraints"), "constraints", 3, 300, optional=True),
            "acceptance": _text(fields.get("acceptance"), "when it is complete", 5, 300),
            "follow_up": _text(fields.get("follow_up"), "follow-up", 5, 300)}
    goals = []
    for g in _list(fields.get("goals"), "goals", 1, 4):
        if not isinstance(g, dict) or set(g) - {"area", "now", "goal", "measure"}:
            raise ScopeError(400, "each goal has an area, where the client is now, where they want to be and an optional measure")
        measure = g.get("measure") or None
        if measure is not None and (not isinstance(measure, str) or measure not in MEASURES):
            raise ScopeError(400, "choose a measure from this engagement's reports, or none")
        goals.append({"area": _text(g.get("area"), "goal area", 2, 80), "now": _text(g.get("now"), "where the client is now", 3, 300),
                      "goal": _text(g.get("goal"), "where the client wants to be", 3, 300), "measure": measure})
    page["goals"] = goals
    known = {d["text"]: d["id"] for p in earlier for d in p["deliverables"]}
    texts = [_text(t, "deliverable", 3, 200) for t in _list(fields.get("deliverables"), "deliverables", 1, 8)]
    if len(set(texts)) != len(texts):
        raise ScopeError(400, "the same deliverable is listed twice")
    top = max((int(i[1:]) for i in known.values()), default=0)
    page["deliverables"] = []
    for t in texts:
        if t not in known:
            top += 1
            known[t] = f"D{top}"
        page["deliverables"].append({"id": known[t], "text": t})
    page["exclusions"] = [_text(t, "exclusion", 3, 200) for t in _list(fields.get("exclusions"), "exclusions", 1, 8)]
    return page


def _pages(db):
    rows = [dict(r) for r in db.execute("SELECT * FROM pages ORDER BY version")]
    for r in rows:
        r["body"] = json.loads(r["body"])
        r["signoffs"] = {s["party"]: dict(s) for s in db.execute("SELECT party, name, words, actor, at FROM signoffs WHERE version=?", (r["version"],))}
        r["agreed"] = set(r["signoffs"]) == set(PARTIES)
    return rows


def _agreed(pages):
    page = next((p for p in reversed(pages) if p["agreed"]), None)
    if page is None:
        raise ScopeError(409, "the kickoff page needs both sign-offs before work is tracked against it")
    return page


def _status(db, deliverable):
    row = db.execute("SELECT event FROM deliveries WHERE deliverable=? ORDER BY id DESC LIMIT 1", (deliverable,)).fetchone()
    return row["event"] if row else None


def save_page(folder, fields, actor):
    """Add a version of the kickoff page. Earlier versions and their sign-offs stay as they were."""
    with _write(folder) as db:
        pages = _pages(db)
        page = _clean(fields, [p["body"] for p in pages])
        if pages and pages[-1]["body"] == page:
            raise ScopeError(409, "nothing changed, so no new version was added")
        kept = {d["id"] for d in page["deliverables"]}
        dropped = {d["id"]: d["text"] for p in pages for d in p["body"]["deliverables"] if d["id"] not in kept}
        for i, text in dropped.items():
            if _status(db, i):
                raise ScopeError(409, f"{i} has already been delivered, so it stays on the page: {text}")
        db.execute("INSERT INTO pages VALUES (?,?,?,?)", (len(pages) + 1, json.dumps(page, sort_keys=True), actor, _now()))
    return view(folder)


def sign(folder, version, party, name, words, actor, role):
    """The partner signs for the firm. The client's sign-off is recorded by a person, in the client's own words."""
    _choice(party, PARTIES, "party")
    name = _text(name, "who signed", 2, 120)
    if party == "firm" and role != "admin":
        raise ScopeError(403, "the partner signs for the firm")
    words = _text(words, "what the client expects to receive, in their own words", 15, 600) if party == "client" else _text(
        words, "note", 3, 600, optional=True)
    with _write(folder) as db:
        pages = _pages(db)
        if not pages or not isinstance(version, int) or isinstance(version, bool) or version != pages[-1]["version"]:
            raise ScopeError(409, "sign the latest version of the kickoff page")
        if party in pages[-1]["signoffs"]:
            raise ScopeError(409, "that sign-off is already recorded for this version")
        db.execute("INSERT INTO signoffs (version, party, name, words, actor, at) VALUES (?,?,?,?,?,?)",
                   (version, party, name, words, actor, _now()))
    return view(folder)


# ---- the tracker ---------------------------------------------------------------------------------------------
def deliver(folder, deliverable, event, note, actor):
    _choice(event, DELIVERY, "event")
    note = _text(note, "say what was handed over, to whom and when" if event == "delivered" else "say who at the client answered and when", 5, 500)
    with _write(folder) as db:
        page = _agreed(_pages(db))
        if deliverable not in [d["id"] for d in page["body"]["deliverables"]]:  # a list: a request can send any type
            raise ScopeError(404, "that deliverable is not on the agreed kickoff page")
        now = _status(db, deliverable)
        if event == "delivered" and now in ("delivered", "accepted"):
            raise ScopeError(409, "this is already delivered; record it as returned first if it needs a correction")
        if event == "accepted" and now != "delivered":
            raise ScopeError(409, "the client accepts something after it is delivered")
        if event == "returned" and now not in ("delivered", "accepted"):
            raise ScopeError(409, "only something delivered can be returned for correction")
        db.execute("INSERT INTO deliveries (deliverable, version, event, note, actor, at) VALUES (?,?,?,?,?,?)",
                   (deliverable, page["version"], event, note, actor, _now()))
    return view(folder)


def request(folder, text, asked_by, asked_on, actor):
    text, asked_by = _text(text, "request", 5, 500), _text(asked_by, "who asked", 2, 120)
    try:
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", str(asked_on)):
            raise ValueError
        date.fromisoformat(asked_on)
    except ValueError:
        raise ScopeError(400, "the date the client asked looks like 2026-07-14") from None
    with _write(folder) as db:
        page = _agreed(_pages(db))
        n = db.execute("SELECT count(*) FROM requests").fetchone()[0] + 1
        db.execute("INSERT INTO requests VALUES (?,?,?,?,?,?,?)", (f"REQ-{n:04d}", page["version"], text, asked_by, asked_on, actor, _now()))
    return view(folder)


def _request(db, rid):
    row = db.execute("SELECT * FROM requests WHERE id=?", (str(rid or "")[:20],)).fetchone()
    if row is None:
        raise ScopeError(404, "no such request in this engagement")
    return row


def sort(folder, rid, kind, reason, actor):
    """A person compares the request with the agreed page and says what it is, with the reason."""
    _choice(kind, KINDS, "kind")
    reason = _text(reason, "say which deliverable or exclusion on the page decides it", 5, 500)
    with _write(folder) as db:
        row = _request(db, rid)
        if db.execute("SELECT 1 FROM answers WHERE request=?", (row["id"],)).fetchone():
            raise ScopeError(409, "this request already has an answer; record a new request instead")
        db.execute("INSERT INTO sorts (request, kind, reason, actor, at) VALUES (?,?,?,?,?)", (row["id"], kind, reason, actor, _now()))
    return view(folder)


def answer(folder, rid, outcome, note, actor, deliverable=None, minutes=None):
    """What was agreed about an extra request, and where the written answer is kept."""
    _choice(outcome, ANSWERS, "answer")
    note = _text(note, "say who agreed, when and where the written answer is kept", 10, 500)
    if minutes is not None and (not isinstance(minutes, int) or isinstance(minutes, bool) or not 1 <= minutes <= 4800):
        raise ScopeError(400, "minutes: a whole number from 1 to 4,800, or leave it blank if unknown")
    if (outcome == "swapped") != bool(deliverable):
        raise ScopeError(400, "a swap names the deliverable it replaces" if outcome == "swapped" else "only a swap names a deliverable")
    with _write(folder) as db:
        row = _request(db, rid)
        last = db.execute("SELECT kind FROM sorts WHERE request=? ORDER BY id DESC LIMIT 1", (row["id"],)).fetchone()
        if last is None or last["kind"] != "extra":
            raise ScopeError(409, "only a request sorted as extra needs an answer")
        if db.execute("SELECT 1 FROM answers WHERE request=?", (row["id"],)).fetchone():
            raise ScopeError(409, "the answer to this request is already recorded")
        page = _agreed(_pages(db))
        if deliverable:
            if deliverable not in [d["id"] for d in page["body"]["deliverables"]]:  # a list: a request can send any type
                raise ScopeError(404, "that deliverable is not on the agreed kickoff page")
            if _status(db, deliverable):
                raise ScopeError(409, "that deliverable has already been delivered, so it cannot be swapped out")
        db.execute("INSERT INTO answers (request, version, answer, note, deliverable, minutes, actor, at) VALUES (?,?,?,?,?,?,?,?)",
                   (row["id"], page["version"], outcome, note, deliverable, minutes, actor, _now()))
    return view(folder)


def _tracker(db, pages):
    page = next((p for p in reversed(pages) if p["agreed"]), None)
    if page is None:
        return None
    items = []
    for d in page["body"]["deliverables"]:
        events = [dict(r) for r in db.execute("SELECT event, note, actor, at FROM deliveries WHERE deliverable=? ORDER BY id", (d["id"],))]
        last = events[-1]["event"] if events else None
        items.append({**d, "event": last, "status": DELIVERY.get(last, NOT_STARTED), "left": last in (None, "returned"), "history": events})
    found = []
    for r in db.execute("SELECT * FROM requests ORDER BY id"):
        sorts = [dict(s) for s in db.execute("SELECT kind, reason, actor, at FROM sorts WHERE request=? ORDER BY id", (r["id"],))]
        reply = db.execute("SELECT version, answer, note, deliverable, minutes, actor, at FROM answers WHERE request=?", (r["id"],)).fetchone()
        kind = sorts[-1]["kind"] if sorts else None
        found.append({**dict(r), "kind": kind, "sorts": sorts, "answer": dict(reply) if reply else None,
                      "status": UNSORTED if kind is None else KINDS[kind] if kind != "extra" else ANSWERS[reply["answer"]] if reply else NOT_AGREED,
                      "page_outdated": bool(reply and reply["answer"] in CHANGES_PAGE and reply["version"] == page["version"])})
    extra = [r for r in found if r["kind"] == "extra"]
    absorbed = [r["answer"]["minutes"] for r in extra if r["answer"] and r["answer"]["answer"] == "absorbed"]
    return {"version": page["version"], "package": page["body"]["package"], "deliverables": items, "requests": found,
            "counts": {"bought": len(items), "delivered": sum(not i["left"] for i in items), "left": sum(i["left"] for i in items),
                       "accepted": sum(i["event"] == "accepted" for i in items), "requests": len(found),
                       "unsorted": sum(r["kind"] is None for r in found), "extra": len(extra),
                       "not_agreed": sum(r["answer"] is None for r in extra),
                       "absorbed": len(absorbed), "absorbed_minutes": sum(m for m in absorbed if m is not None),
                       "absorbed_unknown": sum(m is None for m in absorbed)}}


# ---- current state to goal -----------------------------------------------------------------------------------
def _goals(folder, page):
    """Each goal in the client's words, with the verified figures beside it when a measure was chosen."""
    engagement, stated = services.marker(folder)["id"], assessments.targets(folder)
    first = last = None
    cutoffs = services.cutoffs(folder)
    if cutoffs:
        data = services.figures(folder, cutoffs[-1])
        last = {r["measure"]: r for r in engagement_report._performance(data, engagement)}
        first = {r["measure"]: r for r in engagement_report._performance({**data, "months": data["months"][:1]}, engagement)}
    out = []
    for g in page["body"]["goals"]:
        row = {**g, "records": None}
        if g["measure"]:
            label, unit = MEASURES[g["measure"]]
            now, start = (last or {}).get(g["measure"]), (first or {}).get(g["measure"])
            target = stated.get((engagement, g["measure"]))
            value = now["current"] if now else None
            status = assessments.target_status(value, target and {k: v for k, v in target.items() if k != "replaces"})
            gap = None
            if target and value is not None:
                gap = round(max(0, target["value"] - value if target["comparison"] == "at_least" else value - target["value"]), 2)
            row["records"] = {"label": label, "unit": unit, "cutoff": cutoffs[-1] if cutoffs else None,
                              "start": {"period": start["period"], "value": start["current"]} if start else None,
                              "now": {"period": now["period"], "value": value} if now else None,
                              "target": target, "status": status["status"], "gap": gap}
        out.append(row)
    return out


def view(folder):
    """Everything the Scope and goals screen shows. Reading creates nothing."""
    if not (Path(folder) / DB).is_file():
        return {"pages": [], "tracker": None, "goals": [], "waiting": None, "limits": LIMITS}
    with closing(_db(folder)) as db:
        pages = _pages(db)
        tracker = _tracker(db, pages)
    latest = pages[-1] if pages else None
    waiting = None
    if latest and not latest["agreed"]:
        missing = [PARTIES[p].lower() for p in PARTIES if p not in latest["signoffs"]]
        waiting = f"Version {latest['version']} still needs sign-off from the {' and the '.join(missing)}." + (
            f" The tracker follows version {tracker['version']} until then." if tracker else "")
    return {"pages": pages, "tracker": tracker, "goals": _goals(folder, latest) if latest else [], "waiting": waiting, "limits": LIMITS}
