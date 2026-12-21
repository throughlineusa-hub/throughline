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
    from . import services_sample
    names.update(spec["name"] for spec in services_sample.CLIENTS.values())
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
