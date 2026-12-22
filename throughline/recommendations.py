"""Phase 4.5: recommendation records with permanent ids, versions, an independent review and the client's response.

Founder policy (Q35, December 21, 2026):

- Each recommendation keeps one permanent id (REC-0001). Changing its wording, owner or expected result adds a
  version; an earlier version is never edited or deleted.
- The expected benefit is always a hypothesis, and is stored and shown with that label.
- The decision owner is someone at the client. ThroughLine and the consulting firm recommend; the client decides.
- A recommendation, including one added after the report was approved, needs its own independent review: the
  reviewer is a different person from the author. Only a reviewed version reaches the briefing or the client.
- When the evidence is insufficient, only an information request is allowed: it asks for data, not for action.
- A client response (Accepted / Accepted with suggestions / Declined / Pending) can only be recorded against a
  reviewed version, and never against an outdated report version (correction policy 36C). "Accepted with
  suggestions" keeps the client's suggestions in writing (founder decision, December 21, 2026). Decision tracking
  itself stays in Phase 5.

Records live in reports.sqlite beside the report. They never change a report's content or its fingerprint.
"""

import re
from contextlib import closing

from . import corrections, reports

KINDS = {"recommendation": "Recommendation", "information_request": "Information request"}
DECISIONS = {"accepted": "Accepted", "accepted_with_suggestions": "Accepted with suggestions", "declined": "Declined", "pending": "Pending"}
TAKEN_UP = ("accepted", "accepted_with_suggestions")  # both count as accepted in the outcome check
HYPOTHESIS = "Expected benefit (hypothesis, not a promised or measured result)"
# Who writes and who reviews, by configuration. The reviewer must also be a different person from the author.
AUTHORS = {"property": ("analyst",), "services": ("admin", "consultant")}
REVIEWERS = {"property": ("admin",), "services": ("analyst", "admin")}
FIELDS = ("action", "decision_owner", "expected_benefit", "measure", "comparison", "expected_value", "by_period", "limitations")


def _error(status, message):
    raise reports.ReportError(status, message)


def _text(value, name, low, high, optional=False):
    value = str(value or "").strip()
    if optional and not value:
        return None
    if not low <= len(value) <= high:
        _error(400, f"{name}: {low} to {high:,} characters")
    lowered = value.lower()
    for phrase in reports.CAUSAL:
        if phrase in lowered:
            _error(400, f"{name}: '{phrase}' states a cause. Describe what changed and what to do next instead.")
    return value


def _clean(fields, kind, body):
    """Validate one version's fields against the report it belongs to."""
    unknown = set(fields) - set(FIELDS)
    if unknown:
        _error(400, f"unknown fields: {', '.join(sorted(unknown))}")
    out = {"action": _text(fields.get("action"), "action", 5, 1000),
           "decision_owner": _text(fields.get("decision_owner"), "decision owner at the client", 2, 120),
           "limitations": _text(fields.get("limitations"), "limitations", 5, 1000),
           "expected_benefit": None, "measure": None, "comparison": None, "expected_value": None, "by_period": None}
    if kind == "information_request":
        if any(fields.get(k) not in (None, "") for k in ("expected_benefit", "measure", "comparison", "expected_value", "by_period")):
            _error(400, "an information request asks for information; it has no expected benefit or expected result")
        return out
    out["expected_benefit"] = _text(fields.get("expected_benefit"), "expected benefit", 5, 1000)
    result = [fields.get(k) for k in ("measure", "comparison", "expected_value", "by_period")]
    if all(v in (None, "") for v in result):
        return out
    if any(v in (None, "") for v in result):
        _error(400, "an expected result needs a measure, at least or at most, a value and the month to check it")
    known = {r["measure"] for r in body["performance"]}
    if fields["measure"] not in known:
        _error(400, "choose a measure from this report")
    if fields["comparison"] not in ("at_least", "at_most"):
        _error(400, "the expected result compares with at_least or at_most")
    value = fields["expected_value"]
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        _error(400, "the expected value is a number")
    if not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", str(fields["by_period"])):
        _error(400, "the month to check the result looks like 2026-09")
    if str(fields["by_period"]) <= max(str(r["period"])[:7] for r in body["performance"] if r["measure"] == fields["measure"]):
        _error(400, "the month to check the result must come after the report's latest month")
    out.update(measure=fields["measure"], comparison=fields["comparison"], expected_value=float(value),
               by_period=str(fields["by_period"]))
    return out


def _next_id(db):
    return f"REC-{db.execute('SELECT count(*) FROM rec_records').fetchone()[0] + 1:04d}"


def create(folder, rid, version, profile, role, actor, finding, kind, fields):
    if role not in AUTHORS[profile]:
        _error(403, f"recommendations here are written by the {' or '.join(AUTHORS[profile])}")
    if kind not in KINDS:
        _error(400, "kind must be recommendation or information_request")
    report = reports.detail(folder, rid, version)
    if report["superseded_by"]:
        _error(409, f"version {version} is outdated; write the recommendation on version {report['superseded_by']}")
    if report["state"] == "archived":
        _error(409, "an archived report takes no new recommendations")
    by_id = {f["id"]: f for f in report["body"]["findings"]}
    if finding is not None and finding not in by_id:
        _error(400, "choose a finding from this report")
    if finding is not None and by_id[finding]["classification"] == "insufficient_information" and kind == "recommendation":
        _error(400, "the evidence for this finding is insufficient; send an information request instead")
    clean = _clean(fields, kind, report["body"])
    with closing(reports._db(folder)) as db, db:
        rec = _next_id(db)
        db.execute("INSERT INTO rec_records VALUES (?,?,?,?,?,?)", (rec, rid, finding, kind, actor, reports._now()))
        _insert_version(db, rec, 1, version, clean, actor, role)
    return get(folder, rec)


def _insert_version(db, rec, n, report_version, clean, actor, role):
    db.execute("INSERT INTO rec_versions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (rec, n, report_version, clean["action"], clean["decision_owner"], clean["expected_benefit"],
                clean["measure"], clean["comparison"], clean["expected_value"], clean["by_period"],
                clean["limitations"], actor, role, reports._now()))


def revise(folder, rec, profile, role, actor, fields, report_version=None):
    """Add a version. The new version needs its own independent review; the client's earlier answer stays with
    the version it was given for."""
    if role not in AUTHORS[profile]:
        _error(403, f"recommendations here are written by the {' or '.join(AUTHORS[profile])}")
    found = get(folder, rec)
    last = found["versions"][-1]
    target = report_version or last["report_version"]
    report = reports.detail(folder, found["report_id"], target)
    if report["superseded_by"]:
        _error(409, f"report version {target} is outdated; revise against version {report['superseded_by']}")
    merged = {k: last[k] for k in FIELDS}
    merged.update(fields or {})
    if found["kind"] == "information_request":
        merged = {k: v for k, v in merged.items() if k in ("action", "decision_owner", "limitations")}
    clean = _clean(merged, found["kind"], report["body"])
    if all(clean[k] == last[k] for k in FIELDS) and target == last["report_version"]:
        _error(409, "nothing changed, so no new version was added")
    with closing(reports._db(folder)) as db, db:
        n = db.execute("SELECT max(version) FROM rec_versions WHERE rec_id=?", (rec,)).fetchone()[0] + 1
        _insert_version(db, rec, n, target, clean, actor, role)
    return get(folder, rec)


def review(folder, rec, version, profile, role, actor, outcome, note):
    """An independent review by someone other than the author."""
    if role not in REVIEWERS[profile]:
        _error(403, f"recommendations here are reviewed by the {' or '.join(REVIEWERS[profile])}")
    if outcome not in ("reviewed", "changes_requested"):
        _error(400, "outcome must be reviewed or changes_requested")
    note = str(note or "").strip()
    if len(note) > 500 or (outcome == "changes_requested" and len(note) < 3):
        _error(400, "say what needs changing (3 to 500 characters)" if outcome == "changes_requested" else "a note is at most 500 characters")
    found = get(folder, rec)
    item = next((v for v in found["versions"] if v["version"] == version), None)
    if item is None:
        _error(404, "no such recommendation version")
    if version != found["versions"][-1]["version"]:
        _error(409, "review the latest version of the recommendation")
    if item["review"] and item["review"]["outcome"] == "reviewed":
        _error(409, "this version is already reviewed")
    if item["author"] == actor:
        _error(403, "an independent review comes from someone other than the author")
    with closing(reports._db(folder)) as db, db:
        db.execute("INSERT INTO rec_reviews (rec_id, version, outcome, reviewer, reviewer_role, note, at) VALUES (?,?,?,?,?,?,?)",
                   (rec, version, outcome, actor, role, note or None, reports._now()))
    return get(folder, rec)


def decide(folder, rec, version, decision, note, actor, suggestions=None):
    """Record the client's response. A person records it; ThroughLine never decides and never contacts anyone."""
    if decision not in DECISIONS:
        _error(400, "the client's response is accepted, accepted with suggestions, declined or pending")
    note = str(note or "").strip()
    if not 3 <= len(note) <= 500:
        _error(400, "say who at the client answered, how and when (3 to 500 characters)")
    if suggestions is not None and not isinstance(suggestions, str):
        _error(400, "write the client's suggestions as text")
    suggestions = (suggestions or "").strip()
    if decision == "accepted_with_suggestions" and not 5 <= len(suggestions) <= 1000:
        _error(400, "write down what the client suggested (5 to 1,000 characters)")
    if decision != "accepted_with_suggestions" and suggestions:
        _error(400, "suggestions belong to the response 'accepted with suggestions'")
    found = get(folder, rec)
    item = next((v for v in found["versions"] if v["version"] == version), None)
    if item is None:
        _error(404, "no such recommendation version")
    if not item["review"] or item["review"]["outcome"] != "reviewed":
        _error(409, "record the client's response only after the recommendation has had its independent review")
    if version != found["versions"][-1]["version"]:
        _error(409, "a later version of this recommendation exists; record the response on that one")
    report = reports.detail(folder, found["report_id"], item["report_version"])
    if report["superseded_by"]:
        _error(409, f"report version {item['report_version']} is outdated and cannot be the basis of a decision; "
                    f"revise the recommendation against version {report['superseded_by']}")
    if report["state"] not in ("approved", "archived"):
        _error(409, "the client decides on an approved report; this version is not approved yet")
    with closing(reports._db(folder)) as db, db:
        db.execute("INSERT INTO rec_decisions (rec_id, version, decision, recorded_by, note, at, suggestions) VALUES (?,?,?,?,?,?,?)",
                   (rec, version, "accepted" if suggestions else decision, actor, note, reports._now(), suggestions or None))
    return get(folder, rec)


def get(folder, rec):
    with closing(reports._db(folder)) as db:
        row = db.execute("SELECT * FROM rec_records WHERE id=?", (rec,)).fetchone()
        if row is None:
            _error(404, "no such recommendation")
        versions = [dict(r) for r in db.execute("SELECT * FROM rec_versions WHERE rec_id=? ORDER BY version", (rec,))]
        for v in versions:
            reviews = [dict(r) for r in db.execute("SELECT outcome, reviewer, reviewer_role, note, at FROM rec_reviews "
                                                  "WHERE rec_id=? AND version=? ORDER BY id", (rec, v["version"]))]
            v["reviews"], v["review"] = reviews, reviews[-1] if reviews else None
            v["decisions"] = [dict(r) for r in db.execute("SELECT decision, recorded_by, note, at, suggestions FROM rec_decisions "
                                                          "WHERE rec_id=? AND version=? ORDER BY id", (rec, v["version"]))]
            for d in v["decisions"]:
                d["decision"] = "accepted_with_suggestions" if d["suggestions"] else d["decision"]
            v["decision"] = v["decisions"][-1]["decision"] if v["decisions"] else None
            v["suggestions"] = v["decisions"][-1]["suggestions"] if v["decisions"] else None
            v["report_outdated"] = corrections.superseded(db, row["report_id"], v["report_version"]) is not None
    last = versions[-1]
    if last["review"] is None:
        status = "awaiting independent review"
    elif last["review"]["outcome"] == "changes_requested":
        status = "changes requested"
    elif last["report_outdated"]:
        status = "reviewed; its report version is outdated"
    else:
        status = DECISIONS[last["decision"]].lower() if last["decision"] else "reviewed; no client response recorded"
    return {**dict(row), "kind_label": KINDS[row["kind"]], "benefit_label": HYPOTHESIS, "versions": versions,
            "current": last, "status": status}


def for_report(folder, rid):
    with closing(reports._db(folder)) as db:
        ids = [r[0] for r in db.execute("SELECT id FROM rec_records WHERE report_id=? ORDER BY id", (rid,))]
    return [get(folder, i) for i in ids]


def reviewed(folder, rid):
    """Only independently reviewed latest versions, for the briefing."""
    return [r for r in for_report(folder, rid) if r["current"]["review"] and r["current"]["review"]["outcome"] == "reviewed"]
