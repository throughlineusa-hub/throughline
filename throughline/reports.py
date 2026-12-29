"""Phase 4: deterministic management reports built only from verified results and recorded monitoring evidence.

Nothing here calculates a KPI or decides a threshold. A report gathers what Phase 1 verified (dated reports),
what Phase 2 recorded (checks and evidence) and how Phase 2.5 verifies it, and arranges it for management:
summary, performance overview, findings, data quality, investigation guidance and evidence references.

Generation is an automation, so it passes three backtests in disposable copies before it writes anything,
and the live result must equal the backtested one. Reports are versioned; an approved version never changes.

Phase 4.5: the same storage, backtests and review serve consulting engagements (engagement_report.py builds
their content), and every change to an approved report is a new version linked to a correction record
(corrections.py). Recommendation records with permanent IDs live beside the reports (recommendations.py).
"""

import hashlib
import json
import shutil
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from . import alerts, automation, engagement_report, history, monitoring, pipeline, services

DB = "reports.sqlite"
TEMPLATE = "2026-12-21.1"
# Mapping of existing monitoring outcomes; no new thresholds (founder decision, Phase 4).
CLASSIFY = {"problem": "attention_required", "missing": "insufficient_information",
            "withheld": "insufficient_information", "held": "insufficient_information",
            "no_action": "no_action_indicated"}
LABELS = {"attention_required": "Attention required", "insufficient_information": "Insufficient information",
          "no_action_indicated": "No action indicated"}
ORDER = ("attention_required", "insufficient_information", "no_action_indicated")
STATES = ("draft", "ready_for_review", "under_review", "corrections_required", "verified", "approved", "archived")
# (from, to): who may move a report. The server also checks the organization and that the person can see it.
MOVES = {("draft", "ready_for_review"): "admin", ("corrections_required", "ready_for_review"): "admin",
         ("ready_for_review", "under_review"): "analyst", ("under_review", "corrections_required"): "analyst",
         ("under_review", "verified"): "analyst", ("verified", "approved"): "analyst",
         ("approved", "archived"): "admin"}
ACTIVITIES = ("manual_preparation", "review", "correction")
CAUSAL = ("caused by", "because of", "due to", "led to", "resulted in", "the cause is", "was caused")
MEASURES = (  # field, label, unit, numerator, denominator; all calculated already by sql/metrics.sql
    ("occupancy_pct", "Occupancy", "%", "occupied", "known"),
    ("vacancy_pct", "Vacancy", "%", "vacant", "known"),
    ("renewal_pct", "Lease renewals", "%", "renewed", "expiring"),
    ("turnover_pct", "Resident turnover", "%", "move_outs", "stock"),
    ("collection_pct", "Rent collection", "%", "rent_collected_cents", "rent_due_cents"),
    ("days_to_lease", "Days to lease", "days", "signed", None),
    ("days_to_ready", "Make-ready time", "days", "made_ready", None),
    ("satisfaction", "Resident satisfaction", "points", "responses", None),
)
SCHEMA = """
CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, firm TEXT NOT NULL, cutoff TEXT NOT NULL,
    scopes TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS versions (report_id TEXT NOT NULL REFERENCES reports(id), version INTEGER NOT NULL,
    digest TEXT NOT NULL, inputs TEXT NOT NULL, body TEXT NOT NULL, template TEXT NOT NULL,
    generated_at TEXT NOT NULL, generation_ms INTEGER NOT NULL, PRIMARY KEY (report_id, version));
CREATE TABLE IF NOT EXISTS transitions (id INTEGER PRIMARY KEY, report_id TEXT NOT NULL, version INTEGER NOT NULL,
    from_state TEXT NOT NULL, to_state TEXT NOT NULL, role TEXT NOT NULL, actor TEXT NOT NULL, at TEXT NOT NULL,
    note TEXT, FOREIGN KEY (report_id, version) REFERENCES versions(report_id, version));
CREATE TABLE IF NOT EXISTS effort (id INTEGER PRIMARY KEY, report_id TEXT NOT NULL, version INTEGER NOT NULL,
    activity TEXT NOT NULL CHECK (activity IN ('manual_preparation','review','correction')),
    minutes INTEGER NOT NULL CHECK (minutes BETWEEN 1 AND 480), at TEXT NOT NULL,
    FOREIGN KEY (report_id, version) REFERENCES versions(report_id, version));
CREATE TABLE IF NOT EXISTS recommendations (id INTEGER PRIMARY KEY, report_id TEXT NOT NULL, version INTEGER NOT NULL,
    finding TEXT, text TEXT NOT NULL CHECK (length(text) BETWEEN 1 AND 1000), actor TEXT NOT NULL, at TEXT NOT NULL,
    FOREIGN KEY (report_id, version) REFERENCES versions(report_id, version));
CREATE TRIGGER IF NOT EXISTS recommendations_keep BEFORE UPDATE ON recommendations BEGIN SELECT RAISE(ABORT, 'recommendations are append-only'); END;
CREATE TRIGGER IF NOT EXISTS recommendations_stay BEFORE DELETE ON recommendations BEGIN SELECT RAISE(ABORT, 'recommendations are append-only'); END;
CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY, at TEXT NOT NULL, cutoff TEXT NOT NULL,
    status TEXT NOT NULL, stage TEXT, message TEXT, ms INTEGER NOT NULL);
CREATE TRIGGER IF NOT EXISTS versions_keep BEFORE UPDATE ON versions BEGIN SELECT RAISE(ABORT, 'report versions never change'); END;
CREATE TRIGGER IF NOT EXISTS versions_stay BEFORE DELETE ON versions BEGIN SELECT RAISE(ABORT, 'report versions are kept'); END;
CREATE TRIGGER IF NOT EXISTS transitions_keep BEFORE UPDATE ON transitions BEGIN SELECT RAISE(ABORT, 'review history is append-only'); END;
CREATE TRIGGER IF NOT EXISTS transitions_stay BEFORE DELETE ON transitions BEGIN SELECT RAISE(ABORT, 'review history is append-only'); END;
CREATE TRIGGER IF NOT EXISTS effort_keep BEFORE UPDATE ON effort BEGIN SELECT RAISE(ABORT, 'effort records are append-only'); END;
CREATE TRIGGER IF NOT EXISTS effort_stay BEFORE DELETE ON effort BEGIN SELECT RAISE(ABORT, 'effort records are append-only'); END;
-- Phase 4.5: corrections. Every change to an approved report is a new version linked to one correction record.
CREATE TABLE IF NOT EXISTS corrections (id TEXT PRIMARY KEY CHECK (id GLOB 'COR-[0-9]*'), report_id TEXT NOT NULL,
    from_version INTEGER NOT NULL, category TEXT NOT NULL
        CHECK (category IN ('presentation','narrative','calculation','source','scope','access')),
    material INTEGER NOT NULL CHECK (material IN (0, 1)), reason TEXT NOT NULL CHECK (length(reason) BETWEEN 5 AND 1000),
    opened_by TEXT NOT NULL, opened_at TEXT NOT NULL,
    FOREIGN KEY (report_id, from_version) REFERENCES versions(report_id, version));
CREATE TABLE IF NOT EXISTS correction_events (id INTEGER PRIMARY KEY, correction_id TEXT NOT NULL REFERENCES corrections(id),
    event TEXT NOT NULL CHECK (event IN ('version_generated','approved','client_informed','withdrawn','incident_closed')),
    version INTEGER, note TEXT, actor TEXT NOT NULL, at TEXT NOT NULL);
-- Phase 4.5: recommendation records with permanent ids, versions, an independent review and the client's response.
CREATE TABLE IF NOT EXISTS rec_records (id TEXT PRIMARY KEY CHECK (id GLOB 'REC-[0-9]*'), report_id TEXT NOT NULL REFERENCES reports(id),
    finding TEXT, kind TEXT NOT NULL CHECK (kind IN ('recommendation','information_request')), created_by TEXT NOT NULL,
    created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rec_versions (rec_id TEXT NOT NULL REFERENCES rec_records(id), version INTEGER NOT NULL,
    report_version INTEGER NOT NULL, action TEXT NOT NULL CHECK (length(action) BETWEEN 5 AND 1000),
    decision_owner TEXT NOT NULL CHECK (length(decision_owner) BETWEEN 2 AND 120),
    expected_benefit TEXT CHECK (expected_benefit IS NULL OR length(expected_benefit) BETWEEN 5 AND 1000),
    measure TEXT, comparison TEXT CHECK (comparison IS NULL OR comparison IN ('at_least','at_most')), expected_value REAL,
    by_period TEXT, limitations TEXT NOT NULL CHECK (length(limitations) BETWEEN 5 AND 1000), author TEXT NOT NULL,
    author_role TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (rec_id, version));
CREATE TABLE IF NOT EXISTS rec_reviews (id INTEGER PRIMARY KEY, rec_id TEXT NOT NULL, version INTEGER NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('reviewed','changes_requested')), reviewer TEXT NOT NULL, reviewer_role TEXT NOT NULL,
    note TEXT, at TEXT NOT NULL, FOREIGN KEY (rec_id, version) REFERENCES rec_versions(rec_id, version));
CREATE TABLE IF NOT EXISTS rec_decisions (id INTEGER PRIMARY KEY, rec_id TEXT NOT NULL, version INTEGER NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('accepted','declined','pending')), recorded_by TEXT NOT NULL,
    note TEXT NOT NULL CHECK (length(note) BETWEEN 3 AND 500), at TEXT NOT NULL,
    FOREIGN KEY (rec_id, version) REFERENCES rec_versions(rec_id, version));
-- Phase 5 (TCLE): decision implementation tracking (TL-CON-003), persistent outcome evaluations (TL-CON-004),
-- delivery economics (TL-CON-005), and CP-RET-001 closeout archive receipts.
CREATE TABLE IF NOT EXISTS rec_implementations (id INTEGER PRIMARY KEY, rec_id TEXT NOT NULL, version INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('not_started','in_progress','implemented','deferred','abandoned')),
    owner TEXT NOT NULL CHECK (length(owner) BETWEEN 2 AND 120), review_date TEXT, evidence_ref TEXT,
    note_code TEXT NOT NULL CHECK (note_code IN ('planned','work_started','completed_as_planned',
        'completed_with_adjustments','deferred_by_client','abandoned_by_client','blocked_resource','blocked_dependency')),
    recorded_by TEXT NOT NULL, at TEXT NOT NULL,
    FOREIGN KEY (rec_id, version) REFERENCES rec_versions(rec_id, version));
CREATE TABLE IF NOT EXISTS outcome_evaluations (id INTEGER PRIMARY KEY, rec_id TEXT NOT NULL, version INTEGER NOT NULL,
    decision_status TEXT NOT NULL, implementation_status TEXT NOT NULL,
    baseline_period TEXT, baseline_value REAL, expected_comparison TEXT, expected_value REAL, expected_period TEXT,
    actual_value REAL, actual_period TEXT, actual_cutoff TEXT,
    expected_result TEXT NOT NULL CHECK (expected_result IN ('Met','Not met','Unknown')),
    target_value REAL, target_status TEXT NOT NULL CHECK (target_status IN ('Met','Not met','Unknown','Not established')),
    remaining_gap REAL,
    observed_direction TEXT NOT NULL CHECK (observed_direction IN ('improved','worsened','unchanged','unknown')),
    causation_status TEXT NOT NULL CHECK (causation_status = 'unproven_before_after'),
    unintended_consequences_code TEXT NOT NULL CHECK (unintended_consequences_code IN ('none_observed','cost_increase',
        'capacity_strain','quality_dip','client_friction','unknown_unassessed')),
    alternative_explanations_code TEXT NOT NULL CHECK (alternative_explanations_code IN ('none_recorded',
        'market_demand_shift','pricing_change','seasonality','unrelated_initiative','staffing_change',
        'data_reclassification','multiple_confounders')),
    needs_investigation INTEGER NOT NULL CHECK (needs_investigation IN (0, 1)),
    investigation_reason TEXT, recorded_by TEXT NOT NULL, at TEXT NOT NULL,
    FOREIGN KEY (rec_id, version) REFERENCES rec_versions(rec_id, version));
CREATE TABLE IF NOT EXISTS engagement_economics (id INTEGER PRIMARY KEY, engagement_id TEXT NOT NULL,
    period TEXT NOT NULL, activity_type TEXT NOT NULL CHECK (activity_type IN ('setup','recurring')),
    workflow_mode TEXT NOT NULL CHECK (workflow_mode IN ('manual','ai_assisted')),
    analyst_minutes INTEGER NOT NULL CHECK (analyst_minutes BETWEEN 0 AND 10000),
    review_minutes INTEGER NOT NULL CHECK (review_minutes BETWEEN 0 AND 10000),
    compute_cost_cents INTEGER NOT NULL CHECK (compute_cost_cents >= 0),
    external_fee_cents INTEGER NOT NULL CHECK (external_fee_cents >= 0),
    is_estimate INTEGER NOT NULL CHECK (is_estimate IN (0, 1)),
    recorded_by TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS closeout_archives (id INTEGER PRIMARY KEY, engagement_id TEXT NOT NULL,
    archive_digest TEXT NOT NULL, archive_ref TEXT NOT NULL, handed_over_by TEXT NOT NULL, handed_over_at TEXT NOT NULL);
"""
for _table in ("corrections", "correction_events", "rec_records", "rec_versions", "rec_reviews", "rec_decisions",
               "rec_implementations", "outcome_evaluations", "engagement_economics", "closeout_archives"):
    SCHEMA += (f"CREATE TRIGGER IF NOT EXISTS {_table}_keep BEFORE UPDATE ON {_table} BEGIN SELECT RAISE(ABORT, "
               f"'{_table.replace('_', ' ')} are append-only'); END;\n"
               f"CREATE TRIGGER IF NOT EXISTS {_table}_stay BEFORE DELETE ON {_table} BEGIN SELECT RAISE(ABORT, "
               f"'{_table.replace('_', ' ')} are append-only'); END;\n")


class ReportError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _db(folder):
    db = sqlite3.connect(Path(folder) / DB, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA)
    # Added December 21, 2026: the client's words for "accepted with suggestions". Earlier rows stay as recorded.
    if "suggestions" not in [r["name"] for r in db.execute("PRAGMA table_info(rec_decisions)")]:
        try:
            db.execute("ALTER TABLE rec_decisions ADD COLUMN suggestions TEXT CHECK (suggestions IS NULL OR "
                       "(decision = 'accepted' AND length(suggestions) BETWEEN 5 AND 1000))")
        except sqlite3.OperationalError as exc:
            if "duplicate column" not in str(exc):  # another request added it first
                raise
    return db


def _round(value, places=2):
    return None if value is None else round(value + 0.0, places)


# ---- comparisons: the arithmetic of change, never a new KPI ------------------------------------------
def change(current, prior, unit):
    """Absolute and relative change. Percentage-point change for rates; relative change only when meaningful."""
    if current is None or prior is None:
        return {"absolute": None, "relative_pct": None, "kind": "unknown",
                "display": "Not comparable: " + ("the current value" if current is None else "the earlier value") + " is unknown."}
    absolute = _round(current - prior)
    relative = _round((current - prior) / prior * 100) if prior else None
    word = "points" if unit == "%" else unit
    sign = "+" if absolute > 0 else ""
    text = f"{sign}{absolute:g} {word}"
    if unit == "%":
        text = f"{sign}{absolute:g} percentage points"
    if relative is not None:
        text += f" ({'+' if relative > 0 else ''}{relative:g}% relative)"
    elif prior == 0:
        text += " (relative change not meaningful: the earlier value is zero)"
    return {"absolute": absolute, "relative_pct": relative, "kind": "points" if unit == "%" else unit, "display": text}


def _performance(data, scopes):
    rows, quality = [], []
    by_scope = {}
    for r in data["monthly"]:
        if r["scope"] in scopes:
            by_scope.setdefault(r["scope"], []).append(r)
    for scope in sorted(by_scope):
        months = sorted(by_scope[scope], key=lambda r: r["month"])
        if len(months) < 2:
            continue
        cur, pre = months[-1], months[-2]
        for field, label, unit, top, bottom in MEASURES:
            if cur.get(field) is None and pre.get(field) is None:
                continue  # this measure does not apply to the property
            entry = {"scope": scope, "measure": field, "label": label, "unit": unit,
                     "period": cur["month"], "prior_period": pre["month"],
                     "current": cur.get(field), "prior": pre.get(field),
                     "counts": {"current": [cur.get(top), cur.get(bottom)] if bottom else [cur.get(top)],
                                "prior": [pre.get(top), pre.get(bottom)] if bottom else [pre.get(top)],
                                "fields": [top, bottom] if bottom else [top]},
                     "basis": cur.get("basis"), "change": change(cur.get(field), pre.get(field), unit),
                     "source": "sql/metrics.sql: monthly_metrics"}
            rows.append(entry)
            if entry["current"] is None or entry["prior"] is None:
                quality.append({"scope": scope, "item": label, "kind": "unknown",
                                "text": f"{label} for {scope} is unknown for "
                                        f"{cur['month'] if entry['current'] is None else pre['month']}; shown as unknown, not zero."})
    weekly = {}
    for r in data["weekly"]:
        if r["scope"] in scopes:
            weekly.setdefault(r["scope"], {}).setdefault(r["week"], []).append(r)
    for scope in sorted(weekly):
        weeks = sorted(weekly[scope])
        if len(weeks) < 2:
            continue
        cur_w, pre_w = weeks[-1], weeks[-2]
        total = lambda w, k: sum(r[k] for r in weekly[scope][w])  # noqa: E731 - counts add across work types
        for key, label in (("requests", "Maintenance requests"), ("open", "Open requests at the weekly cutoff"),
                           ("closed", "Closed requests")):
            c, p = total(cur_w, key), total(pre_w, key)
            rows.append({"scope": scope, "measure": f"weekly.{key}", "label": label, "unit": "requests",
                         "period": cur_w, "prior_period": pre_w, "current": c, "prior": p,
                         "counts": {"current": [c], "prior": [p], "fields": [key]}, "basis": "requests",
                         "change": change(c, p, "requests"), "source": "sql/metrics.sql: weekly_counts"})
    return rows, quality


# ---- findings, from recorded monitoring checks --------------------------------------------------------
def _rule_steps():
    return {r["id"]: r["text"].get("steps", []) for r in monitoring.load_rules()["rules"]}


def _findings(folder, cutoff, scopes):
    found = alerts.overview(folder, scopes)
    day = next((h for h in found["history"] if h["cutoff"] == cutoff), None)
    if day is None:
        raise ReportError(409, f"monitoring has not recorded the {cutoff} cutoff yet; run monitoring first")
    steps = _rule_steps()
    findings = []
    for c in sorted(day["findings"], key=lambda r: (r["scope"], r["key"])):
        if c["scope"] not in scopes:
            continue
        record = alerts.proof(folder, c["scope"], cutoff, c["settings"], c["key"])
        body = record["body"]
        cls = CLASSIFY.get(c["kind"], "insufficient_information")
        finding = {
            "id": "F-" + hashlib.sha256(f"{cutoff}|{c['key']}".encode()).hexdigest()[:10],
            "title": c["title"], "kpi": c["kpi"], "rule": c["rule"], "scope": c["scope"], "classification": cls,
            "classification_label": LABELS[cls], "monitoring_kind": c["kind"],
            "question": f"Has {c['kpi'].replace('_', ' ')} at {c['scope']} changed enough to need management's attention?",
            "current": (body.get("current") or {}).get("display"),
            "comparison": (body.get("baseline") or {}).get("display"),
            "change": (body.get("change") or {}).get("display"),
            "counts": body.get("counts"), "completeness": body.get("completeness"),
            "calculation": body.get("calculation"), "limitations": body.get("limitations") or [],
            "evidence": {"cutoff": cutoff, "settings": c["settings"], "key": c["key"], "scope": c["scope"],
                         "digest": record["digest"], "engine": record.get("engine"),
                         "rules_version": (body.get("rule") or {}).get("version")},
        }
        if cls == "attention_required":
            finding["investigation"] = {
                "what_happened": body.get("what") or c["title"],
                "when": f"Cutoff {cutoff}" + (f"; latest period {body['current']['label']}" if body.get("current") else ""),
                "where": c["scope"],
                "how_large": finding["change"],
                "evidence": finding["calculation"],
                "unknown": [finding["completeness"]] + finding["limitations"],
                "possible_explanations": body.get("hypotheses") or [],
                "investigate_next": steps.get(c["rule"], []),
                "information_for_a_decision": body.get("review_next"),
                "would_contradict": ("If a possible explanation is right, the related measure named above should move "
                                     "the same way; if it does not, that explanation is weaker."),
                "status": "Possible explanations, not verified causes. Management decides; the outcome is unknown.",
            }
        findings.append(finding)
    findings.sort(key=lambda f: (ORDER.index(f["classification"]), f["scope"], f["id"]))
    return findings


def build(folder, cutoff, scopes, firm):
    """The substantive content of a report. Same verified inputs and versions → the same content."""
    folder = Path(folder)
    if services.is_engagement(folder):
        engagement = services.marker(folder)["id"]
        if engagement not in scopes:
            raise ReportError(403, "this engagement is not among your assigned engagements")
        try:
            return engagement_report.build(folder, cutoff, firm)
        except (LookupError, services.LedgerError) as exc:
            raise ReportError(400, str(exc)) from None
    with history.archive(folder) as db:
        if cutoff not in [r["stop_exclusive"][:10] for r in pipeline.published(folder, db)]:
            raise ReportError(400, "choose a verified reporting cutoff")
        data = pipeline.verified_report(folder, db, cutoff)
    if data["batch"]["firm"] != firm:
        raise ReportError(403, "this workspace belongs to another organization")
    scopes = sorted(set(scopes) & {s["scope"] for s in data["scopes"]})
    if not scopes:
        raise ReportError(403, "no authorized properties for this report")
    performance, quality = _performance(data, scopes)
    findings = _findings(folder, cutoff, scopes)
    counts = {k: sum(f["classification"] == k for f in findings) for k in ORDER}
    for f in findings:
        if f["classification"] == "insufficient_information":
            quality.append({"scope": f["scope"], "item": f["title"], "kind": f["monitoring_kind"],
                            "text": f"{f['title']}. {f['completeness'] or ''}".strip()})
    attention = [f for f in findings if f["classification"] == "attention_required"]
    summary = [
        f"Fictional records for {len(scopes)} {'property' if len(scopes) == 1 else 'properties'} "
        f"({', '.join(scopes)}) as of the {cutoff} cutoff.",
        f"{counts['attention_required']} {'finding needs' if counts['attention_required'] == 1 else 'findings need'} management attention, "
        f"{counts['insufficient_information']} could not be compared reliably and {counts['no_action_indicated']} "
        "indicate no action.",
        *[f"Attention: {f['title']} at {f['scope']} ({(f['change'] or 'see evidence').rstrip('.')})." for f in attention],
        "This report shows what changed and what to investigate, not why it changed. Business decisions remain "
        "with management.",
    ]
    versions = sorted({(f["evidence"]["engine"] or "", f["evidence"]["rules_version"] or "") for f in findings})
    return {
        "identification": {"organization": firm, "scopes": scopes, "cutoff": cutoff,
                           "reporting_rule": data["batch"]["rule_version"], "template": TEMPLATE,
                           "monitoring_versions": [{"engine": e, "rules": r} for e, r in versions],
                           "data_quality": "complete" if not quality else f"{len(quality)} limitations"},
        "summary": summary, "classification_counts": counts,
        "performance": performance, "findings": findings, "data_quality": quality,
        "management_considerations": [
            f"Is {f['title'].lower()} at {f['scope']} already known, and who would investigate it?" for f in attention
        ] + ["Which missing or held information should be requested from the source before the next report?"
             if quality else "No information gaps were found for this cutoff."],
        "limitations": ["Fictional records only; not client results.",
                        "Monitoring settings are exercise settings, not targets.",
                        "A before-and-after comparison cannot establish cause."],
    }


# ---- quality checks: what software can establish before a person reviews ------------------------------
def quality(folder, body, firm, allowed):
    """Return problems. An empty list means numbers, evidence and scope match the verified sources now."""
    problems = []
    ident = body.get("identification", {})
    if services.is_engagement(folder):
        if set(ident.get("scopes", [])) - set(allowed):
            problems.append("report belongs to an engagement outside your assigned engagements")
        return problems + engagement_report.quality(folder, body, firm)
    if ident.get("organization") != firm:
        problems.append("organization does not match the signed-in organization")
    if set(ident.get("scopes", [])) - set(allowed):
        problems.append("report includes a property outside the authorized scope")
    if ident.get("template") != TEMPLATE:
        problems.append(f"unsupported template version {ident.get('template')}")
    try:
        fresh = build(folder, ident.get("cutoff"), ident.get("scopes", []), firm)
    except (ReportError, LookupError, alerts.ChangedEvidence, ValueError, sqlite3.Error, OSError) as exc:
        return problems + [f"sources could not be rebuilt: {exc}"]
    fresh_perf = {(r["scope"], r["measure"]): r for r in fresh["performance"]}
    for r in body.get("performance", []):
        ref = fresh_perf.get((r.get("scope"), r.get("measure")))
        if ref is None:
            problems.append(f"{r.get('label')} at {r.get('scope')}: no matching verified measure")
            continue
        for key in ("current", "prior", "counts", "change", "period", "prior_period", "unit"):
            if r.get(key) != ref[key]:
                problems.append(f"{r['label']} at {r['scope']}: {key} differs from the verified report")
        if r.get("current") is None and r.get("change", {}).get("absolute") not in (None,):
            problems.append(f"{r['label']} at {r['scope']}: an unknown value is shown as a number")
    fresh_find = {f["id"]: f for f in fresh["findings"]}
    ids = [f.get("id") for f in body.get("findings", [])]
    if len(ids) != len(set(ids)):
        problems.append("a finding appears twice")
    for f in body.get("findings", []):
        ref = fresh_find.get(f.get("id"))
        if ref is None:
            problems.append(f"finding {f.get('id')} has no recorded monitoring evidence")
        elif f.get("evidence") != ref["evidence"]:
            problems.append(f"finding {f['id']}: evidence reference is missing, changed or stale")
        elif f.get("classification") != ref["classification"]:
            problems.append(f"finding {f['id']}: classification differs from the monitoring result")
    if set(fresh_find) - set(ids):
        problems.append("a recorded finding is missing from the report")
    text = json.dumps([body.get("summary"), body.get("management_considerations")], ensure_ascii=False).lower()
    for phrase in CAUSAL:
        if phrase in text:
            problems.append(f"unsupported causal claim: '{phrase}'")
    return problems


# ---- generation with three backtests --------------------------------------------------------------
def _copy(folder, target, with_reports):
    ignore = shutil.ignore_patterns("intake", "inbox", "engagements", "*.lock", "*-journal", "*-wal", "*-shm",
                                    *(() if with_reports else (DB,)))
    shutil.copytree(folder, target, ignore=ignore)


def _rows(folder):
    path = Path(folder) / DB
    if not path.is_file():
        return {}
    with closing(_db(folder)) as db:
        return {t: [tuple(r) for r in db.execute(f"SELECT * FROM {t} ORDER BY rowid")]
                for t in ("reports", "versions", "transitions", "effort", "corrections", "correction_events",
                          "rec_records", "rec_versions", "rec_reviews", "rec_decisions")}


def report_id(firm, cutoff, scopes):
    return "RPT-" + hashlib.sha256(f"{firm}|{cutoff}|{','.join(sorted(scopes))}".encode()).hexdigest()[:10]


def _store(folder, firm, cutoff, scopes, body, ms, correction=None, actor="generation"):
    rid = report_id(firm, cutoff, scopes)
    digest = _digest(body)
    with closing(_db(folder)) as db, db:
        if not db.execute("SELECT 1 FROM reports WHERE id=?", (rid,)).fetchone():
            db.execute("INSERT INTO reports VALUES (?,?,?,?,?)", (rid, firm, cutoff, json.dumps(scopes), _now()))
        last = db.execute("SELECT version, digest FROM versions WHERE report_id=? ORDER BY version DESC LIMIT 1",
                          (rid,)).fetchone()
        if last and last["digest"] == digest:
            return rid, last["version"], False  # same verified inputs: no duplicate version
        version = (last["version"] if last else 0) + 1
        from . import corrections
        corrections.check_new_version(db, rid, version, correction, actor, _now())  # policy 36A
        ident = body["identification"]
        inputs = {"evidence": sorted(f["evidence"]["digest"] for f in body["findings"]),
                  "reporting_rule": ident.get("reporting_rule"), "ledger": ident.get("ledger_digest"),
                  "method": ident.get("method")}
        db.execute("INSERT INTO versions VALUES (?,?,?,?,?,?,?,?)",
                   (rid, version, digest, json.dumps(inputs, sort_keys=True), json.dumps(body, sort_keys=True),
                    ident.get("template", TEMPLATE), _now(), ms))
        return rid, version, True


def _expected(body):
    """Independent answers for the worked cutoff, typed from the Phase 2 acceptance cases."""
    if body["identification"].get("template") == engagement_report.TEMPLATE:
        return engagement_report.expected(body)
    if body["identification"]["cutoff"] != alerts.KNOWN_CUTOFF:
        return None
    keys = {f["evidence"]["key"]: f for f in body["findings"]}
    r01 = keys.get("maintenance.first_visit|R01|repair|problem")
    if "R01" in body["identification"]["scopes"]:
        if not r01 or r01["classification"] != "attention_required":
            return "the R01 sustained first-visit increase is not reported as needing attention"
        if r01["counts"]["recent"]["open"] != 32 or r01["counts"]["recent"]["requests"] != 75 \
                or r01["counts"]["earlier"]["open"] != 22 or r01["counts"]["earlier"]["requests"] != 67:
            return "R01 open counts differ from 32 of 75 and 22 of 67"
    for f in body["findings"]:
        if f["evidence"]["key"] == "monthly.collection|R02||missing" and f["classification"] != "insufficient_information":
            return "R02 July rent collection is not reported as insufficient information"
    for r in body["performance"]:
        if r["current"] is None and r["change"]["absolute"] is not None:
            return "an unknown value was given a change"
    return None


def _trial(folder, firm, cutoff, scopes):
    body = build(folder, cutoff, scopes, firm)
    problems = quality(folder, body, firm, scopes)
    return body, problems


def generate(folder, firm, cutoff, scopes, now=time.perf_counter, correction=None, actor="generation"):
    """Three backtests in disposable copies, then the live generation, which must match them."""
    folder = Path(folder)
    started = now()
    lock = automation.claim(folder)  # one reporting task per organization, shared with the Phase 3 runs
    stage, digests = "backtest 1", []
    try:
        before = _rows(folder)
        with TemporaryDirectory(prefix="ThroughLine report backtest ") as temp:
            one, two = Path(temp) / "one", Path(temp) / "two"
            _copy(folder, one, with_reports=False)
            body, problems = _trial(one, firm, cutoff, scopes)
            wrong = problems or ([_expected(body)] if _expected(body) else [])
            if wrong:
                raise ReportError(409, "Backtest 1 of 3 (empty reporting history) failed: " + "; ".join(wrong))
            _store(one, firm, cutoff, sorted(body["identification"]["scopes"]), body, 0, correction, actor)
            digests.append(_digest(body))
            stage = "backtest 2"
            _copy(folder, two, with_reports=True)
            body2, problems = _trial(two, firm, cutoff, scopes)
            if problems:
                raise ReportError(409, "Backtest 2 of 3 (today's reports) failed: " + "; ".join(problems))
            _store(two, firm, cutoff, sorted(body2["identification"]["scopes"]), body2, 0, correction, actor)
            after = _rows(two)
            for table, rows in before.items():
                if after[table][:len(rows)] != rows:
                    raise ReportError(409, "Backtest 2 of 3 failed: an earlier report, version or review decision would change")
            digests.append(_digest(body2))
            stage = "backtest 3"
            body3, _ = _trial(two, firm, cutoff, scopes)
            _, _, added = _store(two, firm, cutoff, sorted(body3["identification"]["scopes"]), body3, 0, correction, actor)
            if added or _rows(two) != after:
                raise ReportError(409, "Backtest 3 of 3 (repeat) failed: a repeat would add a duplicate version")
            digests.append(_digest(body3))
        if len(set(digests)) != 1:
            raise ReportError(409, "Backtests disagree: the same verified inputs gave different report content")
        stage = "live"
        if _rows(folder) != before:
            raise ReportError(409, "The reports changed while the backtests ran; nothing was written. Try again.")
        live = build(folder, cutoff, scopes, firm)
        if _digest(live) != digests[0]:
            raise ReportError(409, "The live report differs from the backtested one; nothing was written")
        ms = int((now() - started) * 1000)
        rid, version, added = _store(folder, firm, cutoff, sorted(live["identification"]["scopes"]), live, ms,
                                     correction, actor)
        _attempt(folder, cutoff, "success", None, f"{rid} v{version}" + ("" if added else " (unchanged)"), ms)
        return {"status": "success", "report_id": rid, "version": version, "new_version": added,
                "backtests": 3, "generation_ms": ms}
    except (ReportError, LookupError, alerts.ChangedEvidence, ValueError, sqlite3.Error, OSError) as exc:
        ms = int((now() - started) * 1000)
        _attempt(folder, cutoff, "failed", stage, str(exc), ms)
        status = exc.status if isinstance(exc, ReportError) else 409
        raise ReportError(status, f"{exc} Earlier reports and approvals are unchanged. Fix the cause, then generate again.") from None
    finally:
        lock.close()


def _attempt(folder, cutoff, status, stage, message, ms):
    try:
        with closing(_db(folder)) as db, db:
            db.execute("INSERT INTO attempts (at, cutoff, status, stage, message, ms) VALUES (?,?,?,?,?,?)",
                       (_now(), cutoff, status, stage, message[:300], ms))
    except sqlite3.Error:
        pass


# ---- reading, review and effort -------------------------------------------------------------------
def _state(db, rid, version):
    row = db.execute("SELECT to_state FROM transitions WHERE report_id=? AND version=? ORDER BY id DESC LIMIT 1",
                     (rid, version)).fetchone()
    return row[0] if row else "draft"


def listing(folder):
    if not (Path(folder) / DB).is_file():
        return {"reports": [], "attempts": []}
    with closing(_db(folder)) as db:
        out = []
        for r in db.execute("SELECT * FROM reports ORDER BY cutoff DESC, id"):
            versions = [{"version": v["version"], "generated_at": v["generated_at"], "generation_ms": v["generation_ms"],
                         "state": _state(db, r["id"], v["version"]),
                         "counts": json.loads(v["body"])["classification_counts"]}
                        for v in db.execute("SELECT version, generated_at, generation_ms, body FROM versions "
                                            "WHERE report_id=? ORDER BY version DESC", (r["id"],))]
            approved = [v["version"] for v in versions if v["state"] in ("approved", "archived")]
            for v in versions:
                v["superseded"] = bool(approved) and v["version"] < max(approved) and v["state"] == "approved"
            out.append({"id": r["id"], "cutoff": r["cutoff"], "scopes": json.loads(r["scopes"]), "versions": versions})
        attempts = [dict(a) for a in db.execute("SELECT * FROM attempts ORDER BY id DESC LIMIT 20")]
        return {"reports": out, "attempts": attempts}


def detail(folder, rid, version):
    if not (Path(folder) / DB).is_file():
        raise ReportError(404, "no such report")
    with closing(_db(folder)) as db:
        row = db.execute("SELECT v.*, r.firm, r.cutoff, r.scopes FROM versions v JOIN reports r ON r.id=v.report_id "
                         "WHERE v.report_id=? AND v.version=?", (rid, version)).fetchone()
        if not row:
            raise ReportError(404, "no such report version")
        trail = [dict(t) for t in db.execute("SELECT from_state, to_state, role, actor, at, note FROM transitions "
                                            "WHERE report_id=? AND version=? ORDER BY id", (rid, version))]
        effort = {r["activity"]: r["m"] for r in db.execute(
            "SELECT activity, sum(minutes) m FROM effort WHERE report_id=? AND version=? GROUP BY 1", (rid, version))}
        notes = [dict(r) for r in db.execute("SELECT finding, text, actor, at FROM recommendations "
                                             "WHERE report_id=? AND version=? ORDER BY id", (rid, version))]
        body = json.loads(row["body"])
        if _digest(body) != row["digest"]:
            raise ReportError(409, "this saved report does not match its fingerprint; restore from a verified backup")
        from . import corrections
        later = corrections.superseded(db, rid, version)
        linked = [r[0] for r in db.execute("SELECT DISTINCT correction_id FROM correction_events WHERE version=? AND "
                                           "correction_id IN (SELECT id FROM corrections WHERE report_id=?)", (version, rid))]
        return {"id": rid, "version": version, "firm": row["firm"], "cutoff": row["cutoff"],
                "superseded_by": later, "current_basis": later is None, "corrects": linked,
                "scopes": json.loads(row["scopes"]), "digest": row["digest"], "template": row["template"],
                "generated_at": row["generated_at"], "generation_ms": row["generation_ms"],
                "state": _state(db, rid, version), "transitions": trail, "effort_minutes": effort,
                "recommendations": notes, "body": body}


def move(folder, rid, version, to, role, actor, firm, allowed, note=None):
    """Change a report's review state. Approval rechecks the evidence so stale reports cannot be approved."""
    if note is not None and (not isinstance(note, str) or len(note) > 500):
        raise ReportError(400, "a note must be text of at most 500 characters")
    found = detail(folder, rid, version)
    if found["firm"] != firm or set(found["scopes"]) - set(allowed):
        raise ReportError(403, "this report is outside your organization's authorized properties")
    need = MOVES.get((found["state"], to))
    if need is None:
        raise ReportError(409, f"a report that is {found['state'].replace('_', ' ')} cannot move to {to.replace('_', ' ')}")
    if need != role:
        raise ReportError(403, f"only the organization's {need} can do this")
    if to == "corrections_required" and not note:
        raise ReportError(400, "say what needs correcting")
    if to in ("ready_for_review", "verified", "approved"):
        problems = quality(folder, found["body"], firm, allowed)
        if problems:
            raise ReportError(409, "Held: " + "; ".join(problems[:5]) + ". Generate a new version from current evidence.")
    with closing(_db(folder)) as db, db:
        if _state(db, rid, version) != found["state"]:
            raise ReportError(409, "someone else changed this report; reload it")
        db.execute("INSERT INTO transitions (report_id, version, from_state, to_state, role, actor, at, note) "
                   "VALUES (?,?,?,?,?,?,?,?)", (rid, version, found["state"], to, role, actor, _now(), note))
        if to == "approved":
            from . import corrections
            corrections.on_approved(db, rid, version, actor, _now())
    return detail(folder, rid, version)


def recommend(folder, rid, version, role, actor, finding, text):
    """An analyst's free-text recommendation (founder decision). Stored beside the report, never inside it,
    so the approved content and its fingerprint never change. Visible to the organization's admin and analysts only."""
    if role != "analyst":
        raise ReportError(403, "only the organization's analyst adds recommendations")
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 1000:
        raise ReportError(400, "a recommendation is text of 1 to 1,000 characters")
    found = detail(folder, rid, version)
    if found["state"] == "archived":
        raise ReportError(409, "an archived report takes no new recommendations")
    if finding is not None and finding not in {f["id"] for f in found["body"]["findings"]}:
        raise ReportError(400, "choose a finding from this report")
    with closing(_db(folder)) as db, db:
        db.execute("INSERT INTO recommendations (report_id, version, finding, text, actor, at) VALUES (?,?,?,?,?,?)",
                   (rid, version, finding, text.strip(), actor, _now()))
    return detail(folder, rid, version)


def record_effort(folder, rid, version, activity, minutes):
    """Human minutes per report version and activity. Never per person."""
    if activity not in ACTIVITIES:
        raise ReportError(400, f"activity must be one of {', '.join(ACTIVITIES)}")
    if not isinstance(minutes, int) or isinstance(minutes, bool) or not 1 <= minutes <= 480:
        raise ReportError(400, "minutes must be a whole number from 1 to 480")
    detail(folder, rid, version)
    with closing(_db(folder)) as db, db:
        db.execute("INSERT INTO effort (report_id, version, activity, minutes, at) VALUES (?,?,?,?,?)",
                   (rid, version, activity, minutes, _now()))
    return detail(folder, rid, version)


def efficiency(folder):
    """Phase 4 measurements: machine time apart from human time; unknown stays unknown."""
    if not (Path(folder) / DB).is_file():
        return {"reports": 0}
    with closing(_db(folder)) as db:
        versions = db.execute("SELECT count(*), avg(generation_ms) FROM versions WHERE generation_ms > 0").fetchone()
        tries = dict(db.execute("SELECT status, count(*) FROM attempts GROUP BY 1").fetchall())
        minutes = dict(db.execute("SELECT activity, sum(minutes) FROM effort GROUP BY 1").fetchall())
        revisions = db.execute("SELECT count(*) FROM transitions WHERE to_state='corrections_required'").fetchone()[0]
        approved = db.execute("SELECT count(*) FROM transitions WHERE to_state='approved'").fetchone()[0]
    return {"versions": versions[0], "average_generation_ms": round(versions[1]) if versions[1] else None,
            "attempts": tries, "human_minutes": {a: minutes.get(a) for a in ACTIVITIES}, "corrections_requested": revisions,
            "approved": approved, "storage_bytes": (Path(folder) / DB).stat().st_size}
