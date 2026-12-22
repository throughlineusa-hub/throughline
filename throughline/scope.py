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

- **Packages.** A page can start from a package the client chose (packages.py). Every package line is then either included
  or listed as not included, and the client's sign-off says in their own words what is not included. The page keeps a
  copy of the packages, and the engagement stays on that copy, so a later version changes nothing already signed.
- **Coverage and hours.** A person picks the package line a request is about; the software then looks up which package
  covers it. Hours on an extra request are recorded so far, and the latest record counts. Not recorded is not zero.

Nothing here holds a price or an invoice, sends a message or changes a report. Hours belong to the request and are never
totaled for a person. Records live in scope.sqlite in the engagement's own folder and are
append-only. Every record is made by a person, so there is no automation to backtest.
"""

import json
import re
import sqlite3
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path

from . import assessments, engagement_report, packages, services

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
FIELDS = ("decision", "decision_owner", "package", "goals", "deliverables", "exclusions", "constraints", "acceptance", "follow_up", "choice", "starts", "due")
MOST = 12  # lines on each side of the page, so it stays on one sheet
UNLISTED = "not_listed"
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
CREATE TABLE IF NOT EXISTS exclusion_signoffs (version INTEGER PRIMARY KEY REFERENCES pages(version), words TEXT NOT NULL,
    actor TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS matches (id INTEGER PRIMARY KEY, request TEXT NOT NULL REFERENCES requests(id), line TEXT NOT NULL,
    text TEXT, covered_by TEXT NOT NULL, packages TEXT NOT NULL, actor TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS hours (id INTEGER PRIMARY KEY, request TEXT NOT NULL REFERENCES requests(id),
    minutes INTEGER NOT NULL CHECK (minutes BETWEEN 0 AND 12000), note TEXT, actor TEXT NOT NULL, at TEXT NOT NULL);
"""
TABLES = ("pages", "signoffs", "deliveries", "requests", "sorts", "answers", "exclusion_signoffs", "matches", "hours")
for _table in TABLES:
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


def _day(value, name):
    """An optional calendar date. A page signed before dates were asked simply has none."""
    if value in (None, ""):
        return None
    try:
        if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
            raise ValueError
    except ValueError:
        raise ScopeError(400, f"{name}: use a date like 2026-07-01") from None
    return value


# ---- the kickoff page ----------------------------------------------------------------------------------------
def _clean(fields, earlier):
    """Validate one page. A deliverable keeps its number while its wording is unchanged."""
    if not isinstance(fields, dict) or set(fields) - set(FIELDS):
        raise ScopeError(400, "send only the kickoff page's fields")
    page = {"decision": _text(fields.get("decision"), "decision", 5, 300),
            "decision_owner": _text(fields.get("decision_owner"), "decision owner at the client", 2, 120),
            "package": None if fields.get("choice") is not None else _text(fields.get("package"), "package", 3, 120),
            "constraints": _text(fields.get("constraints"), "constraints", 3, 300, optional=True),
            "acceptance": _text(fields.get("acceptance"), "when it is complete", 5, 300),
            "follow_up": _text(fields.get("follow_up"), "follow-up", 5, 300),
            "starts": _day(fields.get("starts"), "work starts"), "due": _day(fields.get("due"), "briefing due")}
    if page["starts"] and page["due"] and page["due"] < page["starts"]:
        raise ScopeError(400, "the briefing cannot be due before work starts")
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
    chosen, inside, outside = _choose(fields.get("choice"), earlier)
    low = 0 if chosen else 1  # a chosen package already fills both sides; the lists then hold what was added for this client
    own = [_text(t, "deliverable", 3, 200) for t in _list(fields.get("deliverables"), "deliverables", low, MOST)]
    texts = inside + own
    exclusions = outside + [_text(t, "exclusion", 3, 200) for t in _list(fields.get("exclusions"), "exclusions", low, MOST)]
    if len(set(texts)) != len(texts):
        raise ScopeError(400, "the same deliverable is listed twice")
    if len(set(exclusions)) != len(exclusions) or {t.lower() for t in texts} & {t.lower() for t in exclusions}:
        raise ScopeError(400, "each line is either included or not included, once")
    if not texts or not exclusions or len(texts) > MOST or len(exclusions) > MOST:
        raise ScopeError(400, f"list 1 to {MOST} deliverables and 1 to {MOST} exclusions, so the page stays on one sheet")
    if chosen:
        page["package"] = chosen["name"]
        page["choice"] = {**chosen, "added": own}
    top = max((int(i[1:]) for i in known.values()), default=0)
    page["deliverables"] = []
    for t in texts:
        if t not in known:
            top += 1
            known[t] = f"D{top}"
        page["deliverables"].append({"id": known[t], "text": t})
    page["exclusions"] = exclusions
    return page


def _choose(choice, earlier):
    """The client's package and any change to it. Every package line lands on one side of the page."""
    if choice is None:
        return None, [], []
    if not isinstance(choice, dict) or set(choice) != {"package", "lines"}:
        raise ScopeError(400, "a choice names the package and the lines it includes for this client")
    data = _offered(earlier)
    package = next((p for p in data["packages"] if p["id"] == choice["package"]), None)
    if package is None:
        raise ScopeError(400, "choose one of the packages")
    lines, offered = choice["lines"], [r["id"] for r in data["lines"]]
    if not isinstance(lines, list) or [i for i in lines if i not in offered] or len(set(lines)) != len(lines):
        raise ScopeError(400, "a client's lines come from the package list, once each")
    text = {r["id"]: r["text"] for r in data["lines"]}
    chosen = {"package": package["id"], "name": package["name"], "lines": [i for i in offered if i in lines],
              "brought_in": [text[i] for i in offered if i in lines and i not in package["includes"]],
              "taken_out": [text[i] for i in offered if i not in lines and i in package["includes"]],
              "packages": data}
    return chosen, [text[i] for i in chosen["lines"]], [text[i] for i in offered if i not in lines] + [r["text"] for r in data["never"]]


def _offered(bodies):
    """The packages this engagement works with: the copy its client first chose from, or today's file before a choice."""
    kept = next((b["choice"]["packages"] for b in bodies if b.get("choice")), None)
    if kept:
        return kept
    try:
        return packages.load()
    except packages.PackageError as exc:
        raise ScopeError(409, str(exc)) from None


def _pages(db):
    rows = [dict(r) for r in db.execute("SELECT * FROM pages ORDER BY version")]
    for r in rows:
        r["body"] = json.loads(r["body"])
        r["signoffs"] = {s["party"]: dict(s) for s in db.execute("SELECT party, name, words, actor, at FROM signoffs WHERE version=?", (r["version"],))}
        words = db.execute("SELECT words FROM exclusion_signoffs WHERE version=?", (r["version"],)).fetchone()
        r["excluded_words"] = words["words"] if words else None  # None on a page signed before this was asked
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


def sign(folder, version, party, name, words, actor, role, excluded=None):
    """The partner signs for the firm. A person records the client's sign-off: what they expect to receive and what is
    not included, both in the client's own words."""
    _choice(party, PARTIES, "party")
    name = _text(name, "who signed", 2, 120)
    if party == "firm" and role != "admin":
        raise ScopeError(403, "the partner signs for the firm")
    words = _text(words, "what the client expects to receive, in their own words", 15, 600) if party == "client" else _text(
        words, "note", 3, 600, optional=True)
    if party == "client":
        excluded = _text(excluded, "what is not included, in the client's own words", 10, 600)
    elif excluded:
        raise ScopeError(400, "only the client signs off on what is not included")
    with _write(folder) as db:
        pages = _pages(db)
        if not pages or not isinstance(version, int) or isinstance(version, bool) or version != pages[-1]["version"]:
            raise ScopeError(409, "sign the latest version of the kickoff page")
        if party in pages[-1]["signoffs"]:
            raise ScopeError(409, "that sign-off is already recorded for this version")
        db.execute("INSERT INTO signoffs (version, party, name, words, actor, at) VALUES (?,?,?,?,?,?)",
                   (version, party, name, words, actor, _now()))
        if party == "client":
            db.execute("INSERT INTO exclusion_signoffs VALUES (?,?,?,?)", (version, excluded, actor, _now()))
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


def _match(db, row, line, kind, actor):
    """Record which package line a request is about, and refuse a line that contradicts the signed page."""
    pages = _pages(db)
    body = next(p["body"] for p in pages if p["version"] == row["version"])  # the page in force when the client asked
    data, found = _offered([p["body"] for p in pages]), {"text": None, "covered_by": []}
    if not isinstance(line, str):
        raise ScopeError(400, "pick the package line the request is about, or 'not on the list'")
    if line != UNLISTED:
        found = packages.coverage(data, line)
        if found is None:
            raise ScopeError(400, "that line is not on the package list")
        inside = found["text"] in [d["text"] for d in body["deliverables"]]
        if kind == "extra" and inside:
            raise ScopeError(409, f"the signed page includes this: {found['text']}")
        if kind == "included" and not inside and found["text"] in body["exclusions"]:
            raise ScopeError(409, f"the signed page leaves this out: {found['text']}")
    db.execute("INSERT INTO matches (request, line, text, covered_by, packages, actor, at) VALUES (?,?,?,?,?,?,?)",
               (row["id"], line, found["text"], json.dumps(found["covered_by"]), data["version"], actor, _now()))


def match(folder, rid, line, actor):
    """Add or change the package line of a request that is already sorted, answered or not."""
    with _write(folder) as db:
        row = _request(db, rid)
        last = db.execute("SELECT kind FROM sorts WHERE request=? ORDER BY id DESC LIMIT 1", (row["id"],)).fetchone()
        if last is None:
            raise ScopeError(409, "sort the request first")
        _match(db, row, line, last["kind"], actor)
    return view(folder)


def record_hours(folder, rid, value, note, actor):
    """Hours spent on an extra request so far. The latest record counts; earlier ones stay."""
    if type(value) not in (int, float) or not 0 <= value <= 200 or value * 4 != int(value * 4):
        raise ScopeError(400, "hours: 0 to 200 in quarter hours, such as 1.25")
    note = _text(note, "note", 3, 300, optional=True)
    with _write(folder) as db:
        row = _request(db, rid)
        last = db.execute("SELECT kind FROM sorts WHERE request=? ORDER BY id DESC LIMIT 1", (row["id"],)).fetchone()
        if last is None or last["kind"] != "extra":
            raise ScopeError(409, "hours are recorded on a request sorted as extra")
        db.execute("INSERT INTO hours (request, minutes, note, actor, at) VALUES (?,?,?,?,?)", (row["id"], round(value * 60), note, actor, _now()))
    return view(folder)


def sort(folder, rid, kind, reason, actor, line=None):
    """A person compares the request with the agreed page and says what it is, with the reason and the package line."""
    _choice(kind, KINDS, "kind")
    reason = _text(reason, "say which deliverable or exclusion on the page decides it", 5, 500)
    with _write(folder) as db:
        row = _request(db, rid)
        if db.execute("SELECT 1 FROM answers WHERE request=?", (row["id"],)).fetchone():
            raise ScopeError(409, "this request already has an answer; record a new request instead")
        db.execute("INSERT INTO sorts (request, kind, reason, actor, at) VALUES (?,?,?,?,?)", (row["id"], kind, reason, actor, _now()))
        if line is not None:
            _match(db, row, line, kind, actor)
    return view(folder)


def answer(folder, rid, outcome, note, actor, deliverable=None):
    """What was agreed about an extra request, and where the written answer is kept."""
    _choice(outcome, ANSWERS, "answer")
    note = _text(note, "say who agreed, when and where the written answer is kept", 10, 500)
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
        db.execute("INSERT INTO answers (request, version, answer, note, deliverable, actor, at) VALUES (?,?,?,?,?,?,?)",
                   (row["id"], page["version"], outcome, note, deliverable, actor, _now()))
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
        spent = [dict(x) for x in db.execute("SELECT minutes, note, actor, at FROM hours WHERE request=? ORDER BY id", (r["id"],))]
        minutes = spent[-1]["minutes"] if spent else reply["minutes"] if reply else None  # older answers kept minutes themselves
        about = db.execute("SELECT line, text, covered_by, packages FROM matches WHERE request=? ORDER BY id DESC LIMIT 1", (r["id"],)).fetchone()
        found.append({**dict(r), "kind": kind, "sorts": sorts, "answer": dict(reply) if reply else None,
                      "hours": None if minutes is None else minutes / 60, "hours_history": spent,
                      "match": None if about is None else {**dict(about), "covered_by": json.loads(about["covered_by"])},
                      "status": UNSORTED if kind is None else KINDS[kind] if kind != "extra" else ANSWERS[reply["answer"]] if reply else NOT_AGREED,
                      "page_outdated": bool(reply and reply["answer"] in CHANGES_PAGE and reply["version"] == page["version"])})
    extra = [r for r in found if r["kind"] == "extra"]
    unpaid = [r for r in extra if not r["answer"] or r["answer"]["answer"] in ("absorbed", "declined")]

    def total(rows):
        """None when requests exist but nobody recorded hours for any of them: not recorded is not zero."""
        known = [r["hours"] for r in rows if r["hours"] is not None]
        return sum(known) if known or not rows else None
    return {"version": page["version"], "package": page["body"]["package"], "deliverables": items, "requests": found,
            "counts": {"bought": len(items), "delivered": sum(not i["left"] for i in items), "left": sum(i["left"] for i in items),
                       "accepted": sum(i["event"] == "accepted" for i in items), "requests": len(found),
                       "unsorted": sum(r["kind"] is None for r in found), "extra": len(extra),
                       "not_agreed": sum(r["answer"] is None for r in extra),
                       "hours": total(extra), "hours_without_agreement": total(unpaid),
                       "hours_unknown": sum(r["hours"] is None for r in extra),
                       "in_larger_package": sum(bool(r["match"] and r["match"]["covered_by"]) for r in extra),
                       "in_no_package": sum(bool(r["match"] and r["match"]["line"] != UNLISTED and not r["match"]["covered_by"]) for r in extra),
                       "not_listed": sum(bool(r["match"] and r["match"]["line"] == UNLISTED) for r in extra),
                       "not_matched": sum(r["match"] is None for r in extra)}}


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


def summary(folder):
    """One engagement's line in the firm's view of extra requests. Hours by request, never by person."""
    if not (Path(folder) / DB).is_file():
        return None
    with closing(_db(folder)) as db:
        found = _tracker(db, _pages(db))
    return found and {"package": found["package"], "counts": found["counts"]}


def view(folder):
    """Everything the Scope and goals screen shows. Reading creates nothing."""
    if not (Path(folder) / DB).is_file():
        return {"pages": [], "tracker": None, "goals": [], "waiting": None, "limits": LIMITS, "packages": packages.compare(_offered([]))}
    with closing(_db(folder)) as db:
        pages = _pages(db)
        tracker = _tracker(db, pages)
    latest = pages[-1] if pages else None
    waiting = None
    if latest and not latest["agreed"]:
        missing = [PARTIES[p].lower() for p in PARTIES if p not in latest["signoffs"]]
        waiting = f"Version {latest['version']} still needs sign-off from the {' and the '.join(missing)}." + (
            f" The tracker follows version {tracker['version']} until then." if tracker else "")
    return {"pages": pages, "tracker": tracker, "goals": _goals(folder, latest) if latest else [], "waiting": waiting, "limits": LIMITS,
            "packages": packages.compare(_offered([p["body"] for p in pages]))}
