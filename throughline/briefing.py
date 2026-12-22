"""Phase 4.5: a one-page, decision-focused briefing with at most three charts.

A briefing is a view of one saved report version plus the recommendations that passed independent review. It
calculates nothing: every number in it must already be in the report, and the check below refuses one that is
not. It leads with the decision, then at most three findings, the recommendation and what is unknown.

A briefing from a report that is not approved is marked "Draft: not approved for the client", and one from an
outdated version is marked superseded, so neither can be mistaken for the current basis of a decision.
"""

import json
import re

from . import assessments, methods, recommendations, reports, services

MAX_FINDINGS = 3
MAX_CHARTS = methods.MAX_CHARTS
MAX_WORDS = 450
BRIEFING = "2026-12-21.b1"


def _property_charts(body):
    """Two simple charts from a property report: monthly change by property, and findings by classification."""
    rows = [r for r in body["performance"] if r["unit"] == "%" and not r["measure"].startswith("weekly.")
            and r["change"]["absolute"] is not None and r["measure"] in ("occupancy_pct", "collection_pct")]
    charts = []
    if rows:
        charts.append({"id": "rates_change", "title": "Change since the previous month, in percentage points", "kind": "change_bars",
                       "labels": [f"{r['label']} · {r['scope']}" for r in rows],
                       "series": [{"name": "Change", "unit": "points", "values": [r["change"]["absolute"] for r in rows]}],
                       "note": "Unknown values are left out and listed under what is not known."})
    counts = body["classification_counts"]
    charts.append({"id": "findings_by_class", "title": "Findings at this cutoff", "kind": "bars",
                   "labels": [reports.LABELS[k] for k in reports.ORDER],
                   "series": [{"name": "Findings", "unit": "findings", "values": [counts[k] for k in reports.ORDER]}],
                   "note": "Counts of recorded checks, not a score."})
    return charts


def build(folder, rid, version):
    """The briefing for one report version. Pure: the same report and reviewed recommendations give the same page."""
    found = reports.detail(folder, rid, version)
    body = found["body"]
    engagement = services.is_engagement(folder)
    profile = "services" if engagement else "property"
    method = methods.for_profile(profile)
    ident = body["identification"]
    attention = [f for f in body["findings"] if f["classification"] == "attention_required"]
    unknown = [f for f in body["findings"] if f["classification"] == "insufficient_information"]
    chosen = (attention + unknown)[:MAX_FINDINGS] or body["findings"][:1]
    findings = [{"id": f["id"], "scope": f["scope"], "title": f["title"], "classification": f["classification_label"],
                 "now": f["current"], "before": f["comparison"], "change": f["change"],
                 "proposed_setting": f.get("rule_status") == "proposed",
                 "approved_since": f.get("rule_status") == "proposed" and services.approved_since(f["rule"], f["evidence"]["rules_version"])}
                for f in chosen]
    units = {r["measure"]: "%" if r["unit"] == "%" else f" {r['unit']}" for r in body["performance"]}
    recs = []
    for r in recommendations.reviewed(folder, rid):
        c = r["current"]
        if c["report_version"] != version:
            continue
        recs.append({"id": r["id"], "version": c["version"], "kind": r["kind_label"], "action": c["action"],
                     "decision_owner": c["decision_owner"], "expected_benefit": c["expected_benefit"],
                     "benefit_label": recommendations.HYPOTHESIS if c["expected_benefit"] else None,
                     "check": (f"Check {c['measure'].replace('_', ' ').replace(' pct', '')} for {c['by_period']}: "
                               f"{assessments.COMPARISONS[c['comparison']]} {c['expected_value']:g}{units.get(c['measure'], '')}.")
                     if c["measure"] else None,
                     "limitations": c["limitations"],
                     "response": recommendations.DECISIONS.get(c["decision"]) if c["decision"] else None})
    assessed = body.get("assessments") or assessments.assess(
        [r for r in body["performance"] if not r["measure"].startswith("weekly.")], folder)
    signals = [{"scope": a["scope"], "label": a["label"], "direction": a["direction"]["status"], "target": a["target"]["status"],
                "text": " ".join(part["text"] for part, silent in (
                    (a["direction"], (assessments.NO_CHANGE, assessments.NOT_ASSESSED)),
                    (a["target"], (assessments.NOT_ESTABLISHED,))) if part["status"] not in silent)}
               for a in assessed
               if a["direction"]["status"] in (assessments.FAVORABLE, assessments.ADVERSE)
               or a["target"]["status"] not in (assessments.NOT_ESTABLISHED,)][:3]
    approved = found["state"] in ("approved", "archived")
    page = {
        "briefing": BRIEFING, "report": {"id": rid, "version": version, "digest": found["digest"], "state": found["state"]},
        "status": ("Superseded: do not use for a decision" if found["superseded_by"]
                   else "Approved" if approved else "Draft: not approved for the client"),
        "superseded_by": found["superseded_by"],
        "title": ident.get("engagement_title") or method["title"],
        "for": ident.get("client") or f"{len(ident['scopes'])} properties ({', '.join(ident['scopes'])})",
        "as_of": ident["cutoff"], "method": ident.get("method") or methods.ref(method), "fictional": True,
        "decision": body.get("decision") or method["decision"],
        "headline": body["summary"][1],
        "findings": findings, "more_findings": max(0, len(attention) + len(unknown) - len(findings)),
        "signals": signals,
        "charts": (body["charts"] if engagement else _property_charts(body))[:MAX_CHARTS],
        "recommendations": recs[:MAX_FINDINGS], "more_recommendations": max(0, len(recs) - MAX_FINDINGS),
        "unknown": [q["text"] for q in body["data_quality"] if q["kind"] not in ("complete", "definition")][:3],
        "definition_note": next((q["text"] for q in body["data_quality"] if q["kind"] == "definition"), None),
        "limits": body["limitations"][:3],
    }
    problems = check(page, body)
    if problems:
        raise reports.ReportError(409, "The briefing was held: " + "; ".join(problems))
    return page


def words(page):
    keep = {k: page[k] for k in ("title", "for", "decision", "headline", "findings", "signals", "recommendations", "unknown", "limits")}
    text = " ".join(_strings(keep))
    return len(text.split())


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for k, v in value.items():
            if k not in ("id", "scope"):
                yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


NUMBER = re.compile(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?")


def _numbers(text):
    return {n.replace(",", "").lstrip("-").rstrip(".") for n in NUMBER.findall(text)}


def check(page, body):
    """One page: at most 3 findings, 3 charts and 450 words, no invented number and no causal claim."""
    problems = []
    if len(page["charts"]) > MAX_CHARTS:
        problems.append(f"{len(page['charts'])} charts; a briefing has at most {MAX_CHARTS}")
    if len(page["findings"]) > MAX_FINDINGS:
        problems.append(f"{len(page['findings'])} findings; a briefing has at most {MAX_FINDINGS}")
    if not page["decision"]:
        problems.append("no decision is named")
    count = words(page)
    if count > MAX_WORDS:
        problems.append(f"{count} words; a one-page briefing has at most {MAX_WORDS}")
    source = _numbers(json.dumps(body, ensure_ascii=False))
    shown = _numbers(" ".join([page["headline"], *_strings(page["findings"]), *_strings(page["signals"]), *page["unknown"]]))
    invented = sorted(shown - source)
    if invented:
        problems.append(f"numbers that are not in the report: {', '.join(invented[:5])}")
    for chart in page["charts"]:
        for s in chart["series"]:
            if len(s["values"]) != len(chart["labels"]):
                problems.append(f"chart '{chart['title']}' has a value without a label")
    text = " ".join(_strings({k: page[k] for k in ("headline", "findings", "recommendations")})).lower()
    for phrase in reports.CAUSAL:
        if phrase in text:
            problems.append(f"unsupported causal claim: '{phrase}'")
    return problems
