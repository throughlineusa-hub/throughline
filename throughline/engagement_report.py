"""Phase 4.5: the management report for one consulting engagement, built only from the verified engagement ledger.

The content follows the engagement's methodology template: its question, decision, KPI definitions, analysis
steps, possible explanations and charts. Every number comes from the reviewed SQL in services.figures and every
finding from a recorded, fingerprinted check. A report never states a cause: possible explanations stay labeled
as hypotheses, and the decision belongs to the client.

reports.py stores, versions, backtests and reviews these reports exactly as it does the property reports.
"""

import hashlib

from . import assessments, methods, services

TEMPLATE = "2026-12-21.s1"
CLASSIFY = {"problem": "attention_required", "missing": "insufficient_information",
            "withheld": "insufficient_information", "held": "insufficient_information",
            "no_action": "no_action_indicated"}
LABELS = {"attention_required": "Attention required", "insufficient_information": "Insufficient information",
          "no_action_indicated": "No action indicated"}
ORDER = ("attention_required", "insufficient_information", "no_action_indicated")
MEASURES = (  # key in services.figures, label, unit
    ("revenue", "Revenue", "USD"),
    ("direct_cost", "Direct cost (staff time and subcontractors)", "USD"),
    ("gross_margin_pct", "Gross margin", "%"),
    ("client_gross_margin_pct", "Gross margin, client's own definition", "%"),
    ("jobs", "Jobs invoiced", "jobs"),
)


def _change(current, prior, unit):
    from .reports import change
    return change(current, prior, "%" if unit == "%" else unit)


def _money(value):
    return "unknown" if value is None else f"${value:,.0f}"


def _performance(data, engagement):
    months = data["months"]
    cur, pre = months[-1], months[-2] if len(months) > 1 else None
    rows = []
    for key, label, unit in MEASURES:
        rows.append({"scope": engagement, "measure": key, "label": label, "unit": unit,
                     "period": cur["month"], "prior_period": pre["month"] if pre else None,
                     "current": cur[key], "prior": pre[key] if pre else None,
                     "change": _change(cur[key], pre[key] if pre else None, unit),
                     "source": "throughline/sql/services_monthly.sql"})
    for code in sorted(data["lines"]):
        label = data["lines"][code]
        for key, what in (("margin_pct", "gross margin"), ("share_pct", "share of revenue")):
            c = cur["lines"].get(code, {}).get(key)
            p = pre["lines"].get(code, {}).get(key) if pre else None
            rows.append({"scope": engagement, "measure": f"line.{code}.{key}", "label": f"{label}: {what}", "unit": "%",
                         "period": cur["month"], "prior_period": pre["month"] if pre else None,
                         "current": c, "prior": p, "change": _change(c, p, "%"),
                         "source": "throughline/sql/services_lines.sql"})
    return rows


def _charts(data, template, findings):
    months = data["months"]
    # The title claims a fall only when the verified check found one; a wobble of a tenth of a point is not a fall.
    fell = any(f["kpi"].startswith("gross_margin") and f["classification"] == "attention_required" for f in findings)
    same = all(m["client_gross_margin_pct"] == m["gross_margin_pct"] for m in months)
    labels = [m["label"] for m in months]
    made = {
        "revenue_and_margin": {
            "id": "revenue_and_margin", "title": "Revenue rose while gross margin fell" if fell and months[-1]["revenue"] > months[0]["revenue"]
            else "Revenue and gross margin by month",
            "kind": "panels", "labels": labels,  # one panel per unit: never two scales on one plot
            "series": [{"name": "Revenue", "unit": "USD", "values": [m["revenue"] for m in months]},
                       {"name": "Gross margin", "unit": "%", "values": [m["gross_margin_pct"] for m in months]},
                       *([] if same else [{"name": "Client's own gross margin", "unit": "%", "style": "dashed",
                                           "values": [m["client_gross_margin_pct"] for m in months]}])],
            "note": "Gross margin subtracts staff time and subcontractors. " + (
                "The client's own definition gives the same figure." if same else "The dashed line uses the client's own definition.")},
        "margin_by_line": {
            "id": "margin_by_line", "title": "Gross margin by service line", "kind": "lines", "labels": labels,
            "series": [{"name": data["lines"][c], "unit": "%", "values": [m["lines"].get(c, {}).get("margin_pct") for m in months]}
                       for c in sorted(data["lines"])],
            "note": "From the job list; overhead is not allocated to lines."},
        "share_by_line": {
            "id": "share_by_line", "title": "Share of revenue by service line", "kind": "stacked", "labels": labels,
            "series": [{"name": data["lines"][c], "unit": "%", "values": [m["lines"].get(c, {}).get("share_pct") for m in months]}
                       for c in sorted(data["lines"])],
            "note": "Each month adds to 100% of revenue, within rounding."},
    }
    return [made[c] for c in template["charts"] if c in made][: methods.MAX_CHARTS]


def _findings(folder, cutoff, engagement, template):
    out = []
    steps = {s.get("rule"): s["text"] for s in template["steps"] if s.get("rule")}
    for c in services.checks(folder, cutoff):
        body = c["body"]
        cls = CLASSIFY.get(c["kind"], "insufficient_information")
        finding = {
            "id": "F-" + hashlib.sha256(f"{engagement}|{cutoff}|{c['key']}".encode()).hexdigest()[:10],
            "title": c["title"], "kpi": c["rule"].split(".", 1)[1], "rule": c["rule"], "scope": engagement,
            "classification": cls, "classification_label": LABELS[cls], "monitoring_kind": c["kind"],
            "question": template["question"],
            "current": (body.get("current") or {}).get("display"),
            "comparison": (body.get("baseline") or {}).get("display"),
            "change": (body.get("change") or {}).get("display"),
            "counts": body.get("counts"), "completeness": body.get("completeness"),
            "calculation": body.get("calculation"), "limitations": body.get("limitations") or [],
            "rule_status": (body.get("rule") or {}).get("status"),
            "related": body.get("related") or [],
            "evidence": {"cutoff": cutoff, "key": c["key"], "scope": engagement, "digest": c["digest"],
                         "engine": c["engine"], "rules_version": c["rules_version"]},
        }
        if cls == "attention_required":
            moved = [r for r in finding["related"] if r["first"]["margin_pct"] is not None and r["latest"]["margin_pct"] is not None
                     and r["first"]["margin_pct"] != r["latest"]["margin_pct"]]
            finding["investigation"] = {
                "what_happened": body.get("what") or c["title"],
                "when": f"Cutoff {cutoff}; latest month {(body.get('current') or {}).get('label')}",
                "where": "; ".join(f"{r['label']}: margin {r['first']['margin_pct']:g}% in {r['first']['month']} and "
                                   f"{r['latest']['margin_pct']:g}% in {r['latest']['month']}, share of revenue "
                                   f"{r['first']['share_pct']:g}% then {r['latest']['share_pct']:g}%" for r in moved)
                         or "No single service line's margin moved; see the mix of revenue.",
                "how_large": finding["change"],
                "evidence": finding["calculation"] + " " + steps.get(c["rule"], ""),
                "unknown": [finding["completeness"]] + finding["limitations"],
                "possible_explanations": body.get("hypotheses") or [],
                "investigate_next": body.get("steps") or [],
                "information_for_a_decision": body.get("review_next"),
                "would_contradict": ("If growth in a lower-margin line explains the fall, each line's own margin should hold "
                                     "while the mix changes; a line whose own margin fell points elsewhere."),
                "status": "Possible explanations, not verified causes. The client decides; the outcome is unknown.",
            }
        out.append(finding)
    out.sort(key=lambda f: (ORDER.index(f["classification"]), f["id"]))
    return out


def build(folder, cutoff, firm):
    """The substantive content of one engagement report. Same verified inputs → the same content."""
    info = services.marker(folder)
    if info.get("firm") != firm:
        raise LookupError("this engagement belongs to another organization")
    if cutoff not in services.cutoffs(folder):
        raise LookupError("choose a verified engagement cutoff")
    template = methods.load(info["method"])
    data = services.figures(folder, cutoff)
    if len(data["months"]) < 2:
        raise LookupError("an engagement report needs at least two verified months")
    engagement = info["id"]
    performance = _performance(data, engagement)
    assessed = assessments.assess([r for r in performance if not r["measure"].startswith("line.")], folder)
    findings = _findings(folder, cutoff, engagement, template)
    counts = {k: sum(f["classification"] == k for f in findings) for k in ORDER}
    first, last = data["months"][0], data["months"][-1]
    definition = info.get("client_definition")
    quality = [{"scope": engagement, "item": "Reconciliation", "kind": "complete",
                "text": f"P&L revenue, staff time and subcontractors agree with the job list for all {len(data['months'])} "
                        f"months ({first['label']} to {last['label']})."}]
    if definition:
        quality.append({"scope": engagement, "item": "Definitions differ", "kind": "definition", "text": definition})
    for f in findings:
        if f["classification"] == "insufficient_information":
            quality.append({"scope": engagement, "item": f["title"], "kind": f["monitoring_kind"],
                            "text": f"{f['title']}. {f['completeness'] or ''}".strip()})
    attention = [f for f in findings if f["classification"] == "attention_required"]
    summary = [
        f"Fictional records for {info['client_name']} ({engagement}, {info['title']}) as of the {cutoff} cutoff: "
        f"{len(data['months'])} months, {first['label']} to {last['label']}.",
        f"Revenue went from {_money(first['revenue'])} to {_money(last['revenue'])}; gross margin went from "
        f"{first['gross_margin_pct']:g}% to {last['gross_margin_pct']:g}%.",
        f"{counts['attention_required']} {'finding needs' if counts['attention_required'] == 1 else 'findings need'} attention, "
        f"{counts['insufficient_information']} could not be compared reliably and {counts['no_action_indicated']} "
        f"{'indicates' if counts['no_action_indicated'] == 1 else 'indicate'} no action.",
        *[f"Attention: {f['title']} ({(f['change'] or 'see evidence').rstrip('.')})." for f in attention],
        "This report shows what changed and where to look, not why it changed. Decisions remain with the client.",
    ]
    return {
        "identification": {"organization": firm, "scopes": [engagement], "engagement": engagement,
                           "client": info["client_name"], "engagement_title": info["title"], "cutoff": cutoff,
                           "template": TEMPLATE, "method": methods.ref(template), "mapping_version": data["mapping_version"],
                           "ledger_digest": data["digest"],
                           "monitoring_versions": sorted({(f["evidence"]["engine"], f["evidence"]["rules_version"]) for f in findings}),
                           "data_quality": "complete" if len(quality) == 1 else f"{len(quality) - 1} limitations"},
        "question": template["question"], "decision": template["decision"],
        "definitions": [{k: kpi[k] for k in ("id", "label", "unit", "definition")} for kpi in template["kpis"]],
        "steps": [{"id": s["id"], "text": s["text"]} for s in template["steps"]],
        "summary": summary, "classification_counts": counts,
        "performance": performance, "assessments": assessed, "findings": findings, "charts": _charts(data, template, findings),
        "data_quality": quality,
        "management_considerations": [f"Which service line should be investigated first, and who at the client will decide "
                                      f"on {f['title'].lower()}?" for f in attention]
        or ["No developing problem was found at this cutoff; confirm which measures the client wants watched next."],
        "limitations": template["limitations"],
    }


def quality(folder, body, firm):
    """Problems found by rebuilding the report from the verified ledger now; empty means it still matches."""
    from .reports import CAUSAL, _digest
    problems = []
    ident = body.get("identification", {})
    if ident.get("organization") != firm:
        problems.append("organization does not match the signed-in organization")
    if ident.get("template") != TEMPLATE:
        problems.append(f"unsupported template version {ident.get('template')}")
    try:
        fresh = build(folder, ident.get("cutoff"), firm)
    except (LookupError, services.LedgerError, methods.MethodError, ValueError, OSError) as exc:
        return problems + [f"sources could not be rebuilt: {exc}"]
    for key in ("performance", "findings", "charts", "assessments", "identification", "data_quality"):
        if _digest(fresh[key]) != _digest(body.get(key)):
            problems.append(f"{key.replace('_', ' ')} differ from a rebuild from the verified ledger")
    text = str([body.get("summary"), body.get("management_considerations")]).lower()
    for phrase in CAUSAL:
        if phrase in text:
            problems.append(f"unsupported causal claim: '{phrase}'")
    return problems


def expected(body):
    """Independent answers for the demo engagement's worked cutoff (synthetic/services/expected-results.md)."""
    ident = body["identification"]
    if (ident["engagement"], ident["cutoff"]) != ("ENG-101", "2026-07-01"):
        return None
    rows = {r["measure"]: r for r in body["performance"]}
    if rows["gross_margin_pct"]["current"] != 33.39 or rows["revenue"]["current"] != 93000.0:
        return "June gross margin or revenue differs from the hand answer (33.39% of $93,000)"
    if rows["client_gross_margin_pct"]["current"] != 55.16:
        return "the client's own June gross margin differs from the hand answer (55.16%)"
    if [f["classification"] for f in body["findings"]] != ["attention_required"]:
        return "the gross-margin fall is not reported as needing attention"
    return None
