"""Phase 4.5 methodology templates: saved KPI definitions and analysis steps, reusable across engagements.

A template is a reviewed JSON file in methods/. It names the question, the decision it informs, the KPI
definitions, the ordered analysis steps (some of which point at a rule setting), possible explanations,
what to investigate next, up to three briefing charts and the limitations. It must never hold client
data: no client, firm, property or person names, no amounts, no dates, no identifiers. The check below
refuses a template that does, so a method can be reused for any engagement without carrying another
client's information with it.

Templates are versioned. A report records the template id and version it used, so a later improvement
to the method never changes what an earlier report said.
"""

import json
import re
from pathlib import Path

from . import database

FOLDER = database.ROOT / "methods"
KEYS = {"id", "version", "title", "profile", "question", "decision", "kpis", "steps", "hypotheses",
        "investigate_next", "charts", "limitations"}
REQUIRED = KEYS
PROFILES = ("property", "services")
CHARTS = {"services": {"revenue_and_margin", "margin_by_line", "share_by_line"},
          "property": {"rates_change", "findings_by_class"}}
FIELDS = {"services": {"revenue", "direct_labor", "subcontract", "overhead", "client_gross_profit", "jobs"},
          "property": {"events", "requests", "monthly", "scopes", "durations"}}
MAX_CHARTS = 3
# Shapes that would mean client data had slipped into a method.
PATTERNS = (
    (r"\$\s?\d", "an amount of money"),
    (r"\b(19|20)\d\d[-/](0[1-9]|1[0-2])\b", "a date or month"),
    (r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", "a date"),
    (r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* (19|20)\d\d\b", "a month"),
    (r"[\w.+-]+@[\w-]+\.[\w.]+", "an email address"),
    (r"\b(ENG|CL|RPT|REC|COR|INC|U|ORG)-[0-9A-Z]+\b", "an identifier"),
    (r"\b(R0[0-9]|A0[0-9]|C0[0-9]|M0[0-9]-[UA])\b", "a property code"),
    (r"\b\d{4,}\b", "a specific figure"),
)


class MethodError(ValueError):
    """A template that cannot be used, with every reason."""


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


def _known_names():
    """Names that belong to a client, firm or property in the fictional data, which no method may contain."""
    names = set()
    directory = json.loads((database.ROOT / "synthetic" / "organizations.json").read_text(encoding="utf-8"))
    for org in directory["organizations"]:
        names.add(org["name"])
        names.update(c["name"] for c in org.get("clients", []))
    for path in (database.ROOT / "synthetic" / "mappings").glob("*.json"):
        mapping = json.loads(path.read_text(encoding="utf-8"))
        names.update(mapping.get("properties", {}))
    from . import config_registry, services_sample
    names.update(spec["name"] for spec in services_sample.CLIENTS.values())
    try:
        names.update(o["name"] for o in config_registry.load_all().get("organizations", {}).values() if o.get("name"))
    except config_registry.ConfigRegistryError:
        pass
    return {n for n in names if len(n) >= 6}


def rule_ids(profile):
    if profile == "services":
        from . import services
        return {r["id"] for r in services.load_rules()["rules"]}
    from . import monitoring
    return {r["id"] for r in monitoring.load_rules()["rules"]}


def check(template):
    """Every reason a template cannot be used; an empty list means it is a clean, reusable method."""
    problems = []
    if not isinstance(template, dict):
        return ["a template is a JSON object"]
    extra, missing = set(template) - KEYS, REQUIRED - set(template)
    if extra:
        problems.append(f"unknown keys: {', '.join(sorted(extra))}")
    if missing:
        problems.append(f"missing keys: {', '.join(sorted(missing))}")
        return problems
    if not re.fullmatch(r"TPL-[A-Z][A-Z-]{2,40}", str(template["id"])):
        problems.append("id must look like TPL-MARGIN-DIAGNOSTIC")
    if not re.fullmatch(r"20\d\d-\d\d-\d\d\.\d+", str(template["version"])):
        problems.append("version must look like 2026-12-21.1")
    profile = template["profile"]
    if profile not in PROFILES:
        return problems + [f"profile must be one of {', '.join(PROFILES)}"]
    ids = [k.get("id") for k in template["kpis"]]
    if len(ids) != len(set(ids)) or not ids:
        problems.append("KPI identifiers must be present and unique")
    for kpi in template["kpis"]:
        if set(kpi) - {"id", "label", "unit", "fields", "definition"}:
            problems.append(f"KPI {kpi.get('id')}: unknown keys")
        if not kpi.get("definition"):
            problems.append(f"KPI {kpi.get('id')}: a definition is required")
        unknown = set(kpi.get("fields", [])) - FIELDS[profile]
        if unknown:
            problems.append(f"KPI {kpi.get('id')}: names fields the {profile} records do not have: {', '.join(sorted(unknown))}")
    known_rules = rule_ids(profile)
    for step in template["steps"]:
        if not step.get("id") or not step.get("text"):
            problems.append("each step needs an id and text")
        if step.get("rule") and step["rule"] not in known_rules:
            problems.append(f"step {step.get('id')}: rule {step['rule']} does not exist")
    charts = template["charts"]
    if len(charts) > MAX_CHARTS:
        problems.append(f"a briefing shows at most {MAX_CHARTS} charts; this method lists {len(charts)}")
    if set(charts) - CHARTS[profile]:
        problems.append(f"unknown charts: {', '.join(sorted(set(charts) - CHARTS[profile]))}")
    names = _known_names()
    for text in _strings({k: v for k, v in template.items() if k not in ("id", "version")}):
        for pattern, what in PATTERNS:
            if re.search(pattern, text):
                problems.append(f"contains {what} ('{text[:40]}'); methods hold no client data")
                break
        for name in names:
            if name.lower() in text.lower():
                problems.append(f"contains the name '{name}'; methods hold no client data")
    return problems


def path(template_id):
    for file in sorted(FOLDER.glob("*.json")):
        data = json.loads(file.read_text(encoding="utf-8"))
        if data.get("id") == template_id:
            return file
    raise MethodError(f"no methodology template {template_id}")


def load(template_id):
    template = json.loads(path(template_id).read_text(encoding="utf-8"))
    problems = check(template)
    if problems:
        raise MethodError(f"template {template_id} cannot be used: " + "; ".join(problems))
    return template


def for_profile(profile):
    """The default method for a configuration (one per profile in this exercise)."""
    found = [t for t in library() if t["profile"] == profile and t["usable"]]
    if not found:
        raise MethodError(f"no usable methodology template for {profile}")
    return load(found[0]["id"])


def ref(template):
    return f"{template['id']}@{template['version']}"


def library():
    """Every template with its check result. Contains no client data by construction."""
    out = []
    for file in sorted(FOLDER.glob("*.json")):
        data = json.loads(file.read_text(encoding="utf-8"))
        problems = check(data)
        out.append({"id": data.get("id"), "version": data.get("version"), "title": data.get("title"),
                    "profile": data.get("profile"), "question": data.get("question"), "decision": data.get("decision"),
                    "kpis": [{k: kpi.get(k) for k in ("id", "label", "unit", "definition")} for kpi in data.get("kpis", [])],
                    "steps": data.get("steps", []), "charts": data.get("charts", []),
                    "file": Path(file).relative_to(database.ROOT).as_posix(), "usable": not problems, "problems": problems})
    return out


# ---------------------------------------------------------------------------
# Phase 5 (TCLE Module 6 & Memory Layer C): Searchable Institutional Memory
# ---------------------------------------------------------------------------

import hashlib
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

KNOWLEDGE_CONTENT_TYPES = frozenset({
    "methodology", "diagnostic_framework", "risk_technique", "verification_procedure",
    "investigation_checklist", "calculation_definition", "common_mistake",
    "explanation_pattern", "regression_benchmark", "generalized_lesson",
})

INSTITUTIONAL_SCHEMA = """
CREATE TABLE IF NOT EXISTS knowledge_items (
    id INTEGER PRIMARY KEY,
    knowledge_id TEXT NOT NULL,
    version TEXT NOT NULL,
    content_type TEXT NOT NULL,
    title TEXT NOT NULL,
    business_problem TEXT NOT NULL,
    process_area TEXT NOT NULL,
    industry_profile TEXT NOT NULL,
    risk_category TEXT NOT NULL,
    analytical_method TEXT NOT NULL,
    evidence_requirements_json TEXT NOT NULL,
    body_json TEXT NOT NULL,
    author TEXT NOT NULL,
    approved_by TEXT NOT NULL,
    supersedes_version TEXT,
    created_at TEXT NOT NULL,
    digest TEXT NOT NULL,
    UNIQUE (knowledge_id, version)
);
CREATE TRIGGER IF NOT EXISTS keep_knowledge_items_no_update BEFORE UPDATE ON knowledge_items
BEGIN SELECT RAISE(ABORT, 'institutional memory versions are immutable'); END;
CREATE TRIGGER IF NOT EXISTS keep_knowledge_items_no_delete BEFORE DELETE ON knowledge_items
BEGIN SELECT RAISE(ABORT, 'institutional memory versions cannot be deleted'); END;

CREATE TABLE IF NOT EXISTS knowledge_status_events (
    id INTEGER PRIMARY KEY,
    knowledge_id TEXT NOT NULL,
    version TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('active', 'retired', 'rolled_back')),
    actor TEXT NOT NULL,
    rationale TEXT NOT NULL,
    at TEXT NOT NULL,
    FOREIGN KEY (knowledge_id, version) REFERENCES knowledge_items (knowledge_id, version)
);
CREATE TRIGGER IF NOT EXISTS keep_knowledge_status_no_update BEFORE UPDATE ON knowledge_status_events
BEGIN SELECT RAISE(ABORT, 'knowledge status events are append-only'); END;
CREATE TRIGGER IF NOT EXISTS keep_knowledge_status_no_delete BEFORE DELETE ON knowledge_status_events
BEGIN SELECT RAISE(ABORT, 'knowledge status events are append-only'); END;
"""


def check_data_free_payload(payload):
    """Screen any Institutional Memory payload against client names, amounts, dates, emails, and IDs (CP-AI-002)."""
    problems = []
    names = _known_names()
    for text in _strings(payload):
        for pattern, what in PATTERNS:
            if re.search(pattern, text):
                problems.append(f"contains {what} ('{text[:40]}'); institutional memory holds no client data")
                break
        for name in names:
            if name.lower() in text.lower():
                problems.append(f"contains known client/firm name '{name}'; institutional memory holds no client data")
    from . import learning_engine
    try:
        learning_engine.assert_methodology_data_free(payload)
    except ValueError as exc:
        problems.append(str(exc))
    return problems


class InstitutionalLibrary:
    """Version-controlled, searchable Institutional Memory (Memory Layer C / Module 6, zero client data)."""

    def __init__(self, db_path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as conn:
            conn.executescript(INSTITUTIONAL_SCHEMA)
            conn.commit()

    def _connect(self):
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def promote_item(
        self,
        *,
        knowledge_id,
        version,
        content_type,
        title,
        business_problem,
        process_area,
        industry_profile="agnostic",
        risk_category,
        analytical_method,
        evidence_requirements,
        body,
        author,
        approved_by,
        actor_type="human",
        supersedes_version=None,
    ):
        """Promote an independently human-reviewed, data-free lesson or methodology into Institutional Memory."""
        if actor_type != "human":
            raise PermissionError("CP-PUB-001 refusal: only a human reviewer may promote items into Institutional Memory.")
        if not author or not approved_by or str(author).strip() == str(approved_by).strip():
            raise PermissionError("Independent human review requires approved_by to differ from author.")
        if content_type not in KNOWLEDGE_CONTENT_TYPES:
            raise ValueError(f"content_type must be one of {sorted(KNOWLEDGE_CONTENT_TYPES)}")
        if not re.fullmatch(r"KM-[A-Z0-9-]{3,40}", str(knowledge_id)):
            raise ValueError("knowledge_id must match KM-...")
        if not re.fullmatch(r"20\d\d-\d\d-\d\d\.\d+", str(version)):
            raise ValueError("version must match YYYY-MM-DD.N")
        if not evidence_requirements:
            raise ValueError("evidence_requirements must be non-empty")

        screen_payload = {
            "title": title, "business_problem": business_problem, "process_area": process_area,
            "industry_profile": industry_profile, "risk_category": risk_category,
            "analytical_method": analytical_method, "evidence_requirements": list(evidence_requirements),
            "body": body,
        }
        problems = check_data_free_payload(screen_payload)
        if problems:
            raise MethodError("CP-AI-002 refusal: " + "; ".join(problems))

        created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        digest = hashlib.sha256(
            json.dumps({"id": knowledge_id, "version": version, **screen_payload}, sort_keys=True).encode("utf-8")
        ).hexdigest()
        with closing(self._connect()) as conn:
            conn.execute(
                """INSERT INTO knowledge_items (
                    knowledge_id, version, content_type, title, business_problem, process_area,
                    industry_profile, risk_category, analytical_method, evidence_requirements_json,
                    body_json, author, approved_by, supersedes_version, created_at, digest
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    knowledge_id, version, content_type, title.strip(), business_problem.strip(),
                    process_area.strip(), industry_profile.strip(), risk_category.strip(),
                    analytical_method.strip(), json.dumps(list(evidence_requirements)),
                    json.dumps(body, sort_keys=True), author.strip(), approved_by.strip(),
                    supersedes_version, created_at, digest,
                ),
            )
            conn.execute(
                "INSERT INTO knowledge_status_events (knowledge_id, version, status, actor, rationale, at) "
                "VALUES (?, ?, 'active', ?, 'independently reviewed and promoted', ?)",
                (knowledge_id, version, approved_by.strip(), created_at),
            )
            if supersedes_version:
                exists = conn.execute(
                    "SELECT 1 FROM knowledge_items WHERE knowledge_id = ? AND version = ?",
                    (knowledge_id, supersedes_version),
                ).fetchone()
                if exists:
                    conn.execute(
                        "INSERT INTO knowledge_status_events (knowledge_id, version, status, actor, rationale, at) "
                        "VALUES (?, ?, 'retired', ?, ?, ?)",
                        (knowledge_id, supersedes_version, approved_by.strip(), f"superseded by {version}", created_at),
                    )
            conn.commit()
        return self.versions(knowledge_id)[-1]

    def rollback_version(self, *, knowledge_id, bad_version, restore_version, actor, rationale, actor_type="human"):
        """Controlled rollback: mark bad_version rolled_back and reactivate restore_version without erasing history."""
        if actor_type != "human":
            raise PermissionError("CP-PUB-001 refusal: rollback requires explicit human authorization.")
        at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with closing(self._connect()) as conn:
            for ver in (bad_version, restore_version):
                if not conn.execute(
                    "SELECT 1 FROM knowledge_items WHERE knowledge_id = ? AND version = ?", (knowledge_id, ver)
                ).fetchone():
                    raise ValueError(f"unknown version {knowledge_id}@{ver}")
            conn.execute(
                "INSERT INTO knowledge_status_events (knowledge_id, version, status, actor, rationale, at) "
                "VALUES (?, ?, 'rolled_back', ?, ?, ?)",
                (knowledge_id, bad_version, actor.strip(), rationale.strip(), at),
            )
            conn.execute(
                "INSERT INTO knowledge_status_events (knowledge_id, version, status, actor, rationale, at) "
                "VALUES (?, ?, 'active', ?, ?, ?)",
                (knowledge_id, restore_version, actor.strip(), f"restored from rollback of {bad_version}: {rationale.strip()}", at),
            )
            conn.commit()
        return self.versions(knowledge_id)

    def versions(self, knowledge_id):
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM knowledge_items WHERE knowledge_id = ? ORDER BY id", (knowledge_id,)
            ).fetchall()
            out = []
            for r in rows:
                ev = [
                    dict(e) for e in conn.execute(
                        "SELECT status, actor, rationale, at FROM knowledge_status_events "
                        "WHERE knowledge_id = ? AND version = ? ORDER BY id",
                        (r["knowledge_id"], r["version"]),
                    ).fetchall()
                ]
                out.append({
                    "knowledge_id": r["knowledge_id"],
                    "version": r["version"],
                    "content_type": r["content_type"],
                    "title": r["title"],
                    "business_problem": r["business_problem"],
                    "process_area": r["process_area"],
                    "industry_profile": r["industry_profile"],
                    "risk_category": r["risk_category"],
                    "analytical_method": r["analytical_method"],
                    "evidence_requirements": json.loads(r["evidence_requirements_json"]),
                    "body": json.loads(r["body_json"]),
                    "author": r["author"],
                    "approved_by": r["approved_by"],
                    "supersedes_version": r["supersedes_version"],
                    "created_at": r["created_at"],
                    "status": ev[-1]["status"] if ev else "active",
                    "status_history": ev,
                    "digest": r["digest"],
                })
        return out

    def search(
        self,
        *,
        query=None,
        business_problem=None,
        process_area=None,
        industry_profile=None,
        risk_category=None,
        analytical_method=None,
        content_type=None,
        include_retired=False,
    ):
        """Search approved Institutional Memory across all 6 organizational dimensions."""
        with closing(self._connect()) as conn:
            ids = [r[0] for r in conn.execute("SELECT DISTINCT knowledge_id FROM knowledge_items ORDER BY knowledge_id").fetchall()]
        results = []
        q = (query or "").strip().lower()
        for kid in ids:
            for item in self.versions(kid):
                if not include_retired and item["status"] != "active":
                    continue
                if business_problem and business_problem.lower() not in item["business_problem"].lower():
                    continue
                if process_area and process_area.lower() not in item["process_area"].lower():
                    continue
                if industry_profile and item["industry_profile"].lower() != industry_profile.lower():
                    continue
                if risk_category and risk_category.lower() not in item["risk_category"].lower():
                    continue
                if analytical_method and analytical_method.lower() not in item["analytical_method"].lower():
                    continue
                if content_type and item["content_type"] != content_type:
                    continue
                if q:
                    blob = json.dumps(item, ensure_ascii=False).lower()
                    if q not in blob:
                        continue
                results.append(item)
        return results
