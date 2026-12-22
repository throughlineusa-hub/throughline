"""Phase 4.5: the report correction and versioning policy, with a disclosure-incident path for access errors.

Founder policy (Q36, December 21, 2026):

- 36A. Every correction to an approved report is a new version. The approved version is never edited, and a new
  version of a report that has an approved version can only be generated against an open correction record.
- 36B. A material correction requires the client admin to be informed through a human process. ThroughLine sends
  nothing: a person records that they informed the client, and until then the correction says so.
- 36C. An outdated version cannot be the basis of a decision. Once a later version is approved, the earlier one is
  marked superseded, and recommendation decisions and outcome checks refuse it.
- Categories: Presentation, Narrative, Calculation, Source information, Scope, Access. An Access correction is
  a disclosure incident: someone saw a report they should not have. The report's content is unchanged, so no new
  version is made; the correction completes when the incident closes. The server opens the incident in the
  accounts database with who viewed the report, from the audit log. The client is told the same
  day (founder decision, December 21, 2026); the incident shows "client not yet informed" until a person records
  it, and is marked late after that day.

    open (on an approved version) → new version generated → new version approved → [client informed] → complete
"""

import sqlite3
from contextlib import closing

from . import reports

CATEGORIES = {"presentation": "Presentation", "narrative": "Narrative", "calculation": "Calculation",
              "source": "Source information", "scope": "Scope", "access": "Access"}
# Material by its nature: a reader could have acted on a wrong number, the wrong scope or someone else's report.
ALWAYS_MATERIAL = ("calculation", "source", "scope", "access")


def _approved(db, rid):
    return [r[0] for r in db.execute(
        "SELECT DISTINCT version FROM transitions WHERE report_id=? AND to_state='approved' ORDER BY version", (rid,))]


def _events(db, cid):
    return [dict(r) for r in db.execute("SELECT event, version, note, actor, at FROM correction_events "
                                        "WHERE correction_id=? ORDER BY id", (cid,))]


def _status(row, events):
    done = {e["event"] for e in events}
    if "withdrawn" in done:
        return "withdrawn"
    if row["category"] == "access":  # nothing in the report changes; the disclosure incident is what gets worked
        return "complete" if "incident_closed" in done else "disclosure incident open"
    if "approved" not in done:
        return "new version awaiting approval" if "version_generated" in done else "open: generate a corrected version"
    if row["material"] and "client_informed" not in done:
        return "approved; client admin not yet informed"
    return "complete"


def check_new_version(db, rid, version, correction, actor, at):
    """Called inside the report transaction before a new version is stored (policy 36A)."""
    if not _approved(db, rid):
        return  # no approved version yet: drafts are revised freely
    if not correction:
        raise reports.ReportError(409, "This report has an approved version, so any change is a correction. Open a "
                                       "correction record (category, whether it is material and why), then generate "
                                       "the corrected version against it.")
    row = db.execute("SELECT * FROM corrections WHERE id=? AND report_id=?", (correction, rid)).fetchone()
    if row is None:
        raise reports.ReportError(404, "no such open correction for this report")
    status = _status(row, _events(db, correction))
    if status != "open: generate a corrected version":
        raise reports.ReportError(409, f"correction {correction} is {status}; open a new correction for a further change")
    db.execute("INSERT INTO correction_events (correction_id, event, version, note, actor, at) VALUES (?,?,?,?,?,?)",
               (correction, "version_generated", version, None, actor, at))


def open_correction(folder, rid, category, material, reason, actor):
    """Open a correction on the latest approved version of a report."""
    if category not in CATEGORIES:
        raise reports.ReportError(400, f"category must be one of {', '.join(CATEGORIES)}")
    if not isinstance(material, bool):
        raise reports.ReportError(400, "say whether the correction is material (true or false)")
    if category in ALWAYS_MATERIAL and not material:
        raise reports.ReportError(400, f"a {CATEGORIES[category].lower()} correction is always material")
    reason = str(reason or "").strip()
    if not 5 <= len(reason) <= 1000:
        raise reports.ReportError(400, "explain the correction in 5 to 1,000 characters")
    with closing(reports._db(folder)) as db, db:
        approved = _approved(db, rid)
        if not approved:
            raise reports.ReportError(409, "only an approved report needs a correction; a draft is revised by generating again")
        for (cid,) in db.execute("SELECT id FROM corrections WHERE report_id=?", (rid,)).fetchall():
            row = db.execute("SELECT * FROM corrections WHERE id=?", (cid,)).fetchone()
            if _status(row, _events(db, cid)).startswith(("open", "new version")) and category != "access":
                raise reports.ReportError(409, f"correction {cid} is still in progress for this report")
        n = db.execute("SELECT count(*) FROM corrections").fetchone()[0] + 1
        cid = f"COR-{n:04d}"
        db.execute("INSERT INTO corrections VALUES (?,?,?,?,?,?,?,?)",
                   (cid, rid, max(approved), category, int(material), reason, actor, reports._now()))
    return get(folder, cid)


def on_approved(db, rid, version, actor, at):
    """Called by reports.move inside its transaction when a version is approved."""
    for (cid,) in db.execute("SELECT DISTINCT correction_id FROM correction_events WHERE event='version_generated' "
                             "AND version=? AND correction_id IN (SELECT id FROM corrections WHERE report_id=?)",
                             (version, rid)).fetchall():
        db.execute("INSERT INTO correction_events (correction_id, event, version, note, actor, at) VALUES (?,?,?,?,?,?)",
                   (cid, "approved", version, None, actor, at))


def record_event(folder, cid, event, note, actor):
    """A person records that the client admin was informed (36B), or withdraws a correction never generated."""
    if event not in ("client_informed", "withdrawn"):
        raise reports.ReportError(400, "record client_informed or withdrawn")
    note = str(note or "").strip()
    if not 3 <= len(note) <= 500:
        raise reports.ReportError(400, "add a note of 3 to 500 characters: who was informed, how and when")
    with closing(reports._db(folder)) as db, db:
        row = db.execute("SELECT * FROM corrections WHERE id=?", (cid,)).fetchone()
        if row is None:
            raise reports.ReportError(404, "no such correction")
        status = _status(row, _events(db, cid))
        if event == "client_informed":
            if row["category"] == "access":
                raise reports.ReportError(409, "record that the client was informed on the disclosure incident itself")
            if not row["material"] or status == "withdrawn":
                raise reports.ReportError(409, "only a material correction in progress or approved needs the client informed")
            if any(e["event"] == "client_informed" for e in _events(db, cid)):
                raise reports.ReportError(409, "the client was already recorded as informed")
        if event == "withdrawn" and status != "open: generate a corrected version":
            raise reports.ReportError(409, "only a correction with no corrected version yet can be withdrawn")
        db.execute("INSERT INTO correction_events (correction_id, event, version, note, actor, at) VALUES (?,?,?,?,?,?)",
                   (cid, event, None, note, actor, reports._now()))
    return get(folder, cid)


def incident_closed(folder, cid, incident, actor):
    """The server calls this when the linked disclosure incident closes."""
    with closing(reports._db(folder)) as db, db:
        db.execute("INSERT INTO correction_events (correction_id, event, version, note, actor, at) VALUES (?,?,?,?,?,?)",
                   (cid, "incident_closed", None, incident, actor, reports._now()))
    return get(folder, cid)


def get(folder, cid):
    with closing(reports._db(folder)) as db:
        row = db.execute("SELECT * FROM corrections WHERE id=?", (cid,)).fetchone()
        if row is None:
            raise reports.ReportError(404, "no such correction")
        events = _events(db, cid)
    return {**dict(row), "material": bool(row["material"]), "category_label": CATEGORIES[row["category"]],
            "events": events, "status": _status(row, events),
            "new_version": next((e["version"] for e in events if e["event"] == "version_generated"), None)}


def for_report(folder, rid):
    try:
        with closing(reports._db(folder)) as db:
            ids = [r[0] for r in db.execute("SELECT id FROM corrections WHERE report_id=? ORDER BY id", (rid,))]
    except sqlite3.Error:
        return []
    return [get(folder, c) for c in ids]


def superseded(db, rid, version):
    """The later approved version that replaces this one, if any (36C)."""
    later = [v for v in _approved(db, rid) if v > version]
    return max(later) if later else None
