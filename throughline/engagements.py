"""Phase 4.5: consulting engagements as isolated workspaces.

    consulting firm (organization) > consultant > end client > engagement > datasets and findings

An engagement's folder is found from the accounts registry (engagements.folder under the firm's own data folder)
and never from a request. Its engagement.json marker must name the same engagement and firm, so a misfiled or
copied folder is refused rather than shown. Each engagement keeps its own intake folder, ledger, reports and
targets, exactly as an organization keeps its own.

Who may do what (the server enforces every line; consultant rules from the founder, Q29):

- The firm's admin (managing partner) sees and prepares every engagement, grants and revokes consultant access
  and finishes engagements. Finishing ends every consultant's access; the firm keeps the approved results (Q9).
- A consultant sees and prepares only engagements with an open grant, and only while the engagement is active.
  Consultants cannot manage anyone, change a client's source systems or reach another engagement's folder.
- The firm's analyst (independent reviewer) reviews and approves every engagement's reports, read-only otherwise.
- Every view of an engagement or report is written to the audit log, so a disclosure incident can say who saw what.
"""

import json
from pathlib import Path

from . import intake, services

PREPARERS = ("admin", "consultant")


class EngagementError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def can_see(user, engagement):
    if not engagement or user["organization"]["operator"] or user["org"] != engagement["org_id"]:
        return False
    if user["role"] in ("admin", "analyst"):
        return True
    return (user["role"] == "consultant" and engagement["status"] == "active"
            and engagement["id"] in user.get("engagements", []))


def can_prepare(user, engagement):
    """Partners may still correct an approved report after an engagement finishes; a consultant's access has ended."""
    return can_see(user, engagement) and user["role"] in PREPARERS


def move_role(user):
    """Consultants and the partner prepare (the 'admin' moves); the analyst reviews and approves."""
    return {"admin": "admin", "consultant": "admin", "analyst": "analyst"}.get(user["role"])


def folder(data_root, org, engagement, create=False):
    """The engagement's own folder inside the firm's data folder. Never a path from the request."""
    if not org.get("data_folder"):
        raise EngagementError(409, "this firm has no data folder")
    root = Path(data_root).resolve()
    base = root / org["data_folder"]
    where = base / engagement["folder"]
    if where != where.resolve() or root not in where.parents or base not in where.parents:
        raise EngagementError(409, "expected the engagement's own local folder")
    if create and not where.exists():
        where.mkdir(parents=True)
        mapping = intake.load_mapping(engagement["mapping"])
        definition = mapping["client_definitions"]["gross_profit"]
        note = None
        if set(definition["subtracts"]) != {"direct_labor", "subcontract"}:
            note = (definition["text"] + " ThroughLine's gross margin subtracts subcontractors as well, so this report "
                    "shows both. The client's own figure can rise while the standard one falls.")
        marker = {"id": engagement["id"], "firm": org["firm"], "org": engagement["org_id"],
                  "client": engagement["client_id"], "client_name": engagement["client_name"],
                  "title": engagement["title"], "mapping": engagement["mapping"], "method": engagement["method"],
                  "client_definition": note}
        (where / services.MARKER).write_text(json.dumps(marker, indent=2) + "\n", encoding="utf-8")
    if not where.is_dir():
        raise EngagementError(409, "this engagement has no workspace yet; prepare it first")
    found = services.marker(where)
    if found.get("id") != engagement["id"] or found.get("firm") != org["firm"] or found.get("org") != engagement["org_id"]:
        raise EngagementError(409, "this folder is filed under another engagement; nothing is shown")
    return where


def summary(where):
    """Datasets and recorded checks for the engagement screen. Figures stay in the report."""
    cuts = services.cutoffs(where)
    checks = []
    for c in cuts:
        checks += [{"cutoff": c, "rule": k["rule"], "kind": k["kind"], "title": k["title"]} for k in services.checks(where, c)]
    held = sorted(p.name for p in (where / intake.FOLDER / "quarantine").iterdir()) if (where / intake.FOLDER / "quarantine").is_dir() else []
    waiting = sorted(p.name for p in (where / intake.FOLDER / "incoming").iterdir()
                     if p.name != ".DS_Store") if (where / intake.FOLDER / "incoming").is_dir() else []
    return {"datasets": services.datasets(where), "cutoffs": cuts, "checks": checks, "held": held, "waiting": waiting,
            "runs": [{k: r[k] for k in ("id", "started_at", "status", "message", "duration_ms")} | {
                "backtests": [b["status"] for b in r["backtests"]]} for r in services.history(where, 5)]}


# ---- fictional demo -----------------------------------------------------------------------------------------
DEMO = "(demo setup)"


def prepare(store, data_root, org_id="ORG-3", log=print):
    """Create each engagement's folder and place its fictional client exports in its intake folder, once."""
    from . import services_sample
    org = _organization(store, org_id)
    done = []
    for eng in store.engagements(org_id):
        where = folder(data_root, org, eng, create=True)
        incoming = where / intake.FOLDER / "incoming"
        if services.cutoffs(where) or (incoming.is_dir() and any(p.name != ".DS_Store" for p in incoming.iterdir())):
            log(f"{eng['id']}: exports already placed or accepted; nothing changed.")
        else:
            services_sample.prepare(incoming, eng["mapping"])
            log(f"{eng['id']}: fictional exports for {eng['client_name']} are in its intake folder.")
        done.append((eng, where))
    return done


def _organization(store, org_id):
    member = next(iter(store.members(org_id)), None)
    if member is None:
        raise EngagementError(409, "the fictional consulting firm is not in the accounts database; run "
                                   "python3 -m throughline accounts add-missing")
    return member["organization"]


def demo(store, data_root, org_id="ORG-3", report_dir=None, log=print):
    """Walk one fictional engagement from exports to an outcome check, so the pilot demo has a finished example.

    Every step uses the same functions as the workspace, with the same checks and backtests. People are
    fictional, so each recorded name carries '(demo setup)'. Running it again changes nothing."""
    from . import assessments, orchestrator, recommendations, reports
    org = _organization(store, org_id)
    people = {m["username"]: m for m in store.members(org_id)}
    author, reviewer = f"advisory.consultant1 {DEMO}", f"advisory.reviewer {DEMO}"
    for eng, where in prepare(store, data_root, org_id, log):
        demo_scope(where, eng["id"], log)
        if eng["status"] == "active":
            run = orchestrator.run(where, eng["mapping"], f"advisory.partner {DEMO}", report_dir=report_dir)
            log(f"{eng['id']}: {run['status']}. {run['message']}")
            if run["status"] not in ("success", "held"):
                raise EngagementError(409, f"{eng['id']} did not finish: {run['message']}")
    eng = store.engagement(org_id, "ENG-101")
    where = folder(data_root, org, eng)
    if eng["status"] == "finished" or reports.listing(where)["reports"]:
        log("ENG-101: the finished example already exists; nothing changed.")
        return where
    assessments.record_target(where, "ENG-101", "gross_margin_pct", "at_least", 40, "%",
                              "Client's operations director, kickoff meeting (fictional)", author)

    def approve(cutoff):
        made = reports.generate(where, org["firm"], cutoff, ["ENG-101"], actor=author)
        for to, role, who in (("ready_for_review", "admin", author), ("under_review", "analyst", reviewer),
                              ("verified", "analyst", reviewer), ("approved", "analyst", reviewer)):
            reports.move(where, made["report_id"], made["version"], to, role, who, org["firm"], ["ENG-101"])
        log(f"ENG-101: report for the {cutoff} cutoff approved ({made['report_id']} version {made['version']}).")
        return made

    first = approve("2026-07-01")
    finding = next(f["id"] for f in reports.detail(where, first["report_id"], first["version"])["body"]["findings"]
                   if f["classification"] == "attention_required")
    rec = recommendations.create(where, first["report_id"], first["version"], "services", "consultant", author, finding,
                                 "recommendation", {
        "action": "Get two subcontractor quotes for every project job and price new project work from its delivery cost.",
        "decision_owner": "Operations director at the client (fictional)",
        "expected_benefit": "Project-work margin may recover part of its fall if subcontractor cost per job drops.",
        "measure": "gross_margin_pct", "comparison": "at_least", "expected_value": 38, "by_period": "2026-09",
        "limitations": "Assumes subcontractor prices can be negotiated and that the job mix stays similar; neither was tested."})
    recommendations.review(where, rec["id"], 1, "services", "analyst", reviewer, "reviewed", "Matches the evidence in the July report.")
    recommendations.decide(where, rec["id"], 1, "accepted", "Operations director accepted at the July review meeting (fictional).", author)
    log(f"ENG-101: {rec['id']} reviewed and accepted by the client's operations director (fictional).")
    approve("2026-10-01")
    store.finish(people["advisory.partner"]["id"], org_id, "ENG-101", f"Fictional engagement complete {DEMO}")
    log("ENG-101: finished. Consultant access has ended; the firm keeps the approved results.")
    return where


def demo_scope(where, engagement, log=print):
    """Fictional kickoff page, deliveries and requests, added once. An existing page is never changed."""
    from . import scope
    if (Path(where) / scope.DB).is_file():
        return _demo_package(where, engagement, log)
    author, partner = f"advisory.consultant1 {DEMO}", f"advisory.partner {DEMO}"
    if engagement == "ENG-101":
        scope.save_page(where, {
            "decision": "Decide whether to investigate the cost of outside help on project work.",
            "decision_owner": "Operations director at the client (fictional)", "package": "Margin review",
            "constraints": "Keep the current project team and do not raise prices for existing clients this year.",
            "goals": [{"area": "Project margin", "now": "Revenue is growing, but the partners are not sure which work pays for itself.",
                       "goal": "Keep at least 40% gross margin while project work grows.", "measure": "gross_margin_pct"},
                      {"area": "Counting delivery cost", "now": "Subcontractors are treated as overhead, so margin looks higher.",
                       "goal": "One margin definition that everyone uses.", "measure": None}],
            "deliverables": ["One-page briefing for the partner", "Supporting calculations with and without subcontractors",
                             "One walkthrough with an analyst", "One round of clarifying questions"],
            "exclusions": ["Setting prices", "A forecast for next quarter", "Finding unpaid revisions from the margin figures"],
            "acceptance": "The partner can trace both margins and name what is still unknown.",
            "follow_up": "Compare margin on the same basis at the September review."}, author)
        scope.sign(where, 1, "firm", "Managing partner (fictional)", None, partner, "admin")
        scope.sign(where, 1, "client", "Operations director at the client (fictional)",
                   "We get one page that shows both margins and someone to walk us through it. We still set our own prices.", author, "consultant",
                   "No forecast, no new prices and no search for unpaid revisions.")
        for d, note in (("D1", "Briefing handed to the operations director, July 8 (fictional)."),
                        ("D2", "Calculations sent with the briefing, July 8 (fictional)."),
                        ("D3", "Walkthrough held with the operations director, July 10 (fictional)."),
                        ("D4", "Clarifying questions answered, July 14 (fictional).")):
            scope.deliver(where, d, "delivered", note, author)
            scope.deliver(where, d, "accepted", "Operations director confirmed at the July 15 meeting (fictional).", author)
        asks = (("Explain why the two margin figures differ.", "2026-07-10", "included",
                 "Covered by D4, the round of clarifying questions.", None),
                ("The June label on the second chart is wrong.", "2026-07-10", "correction", "Our own labeling mistake on D1 (fictional).", None),
                ("What should we charge next quarter?", "2026-07-14", "extra", "The page excludes setting prices and a forecast.",
                 ("declined", "Operations director chose to keep the review as agreed; email of July 15 in the client folder (fictional).")))
    elif engagement == "ENG-201":
        scope.save_page(where, {
            "decision": "Decide which service line to offer new clients first.",
            "decision_owner": "Studio owner at the client (fictional)", "package": "Margin review", "constraints": None,
            "goals": [{"area": "Service mix", "now": "The studio sells every service to every client.",
                       "goal": "Know which work leaves the most after delivery costs.", "measure": "gross_margin_pct"}],
            "deliverables": ["One-page briefing for the owner", "Margin by service line, with the calculation", "One walkthrough with an analyst"],
            "exclusions": ["A new price list", "Website or marketing work"],
            "acceptance": "The owner can explain which service leaves the most and what the records cannot show.",
            "follow_up": "Agree on a review date at the walkthrough."}, author)
        scope.sign(where, 1, "firm", "Managing partner (fictional)", None, partner, "admin")
        scope.sign(where, 1, "client", "Studio owner at the client (fictional)",
                   "One page on which service earns the most, and a call to go through it.", author, "consultant",
                   "A new price list and anything to do with our website.")
        scope.deliver(where, "D2", "delivered", "Margin table shared with the studio owner, July 9 (fictional).", author)
        asks = (("Add last year's figures for comparison.", "2026-07-09", "extra", "The page covers this year's records only.",
                 ("absorbed", "The partner agreed to do it once at no charge; note of July 9 in the client folder (fictional).")),
                ("Can you also refresh our website pages?", "2026-07-13", "extra", "The page excludes website and marketing work.", None))
    else:
        return
    for text, day, kind, reason, reply in asks:
        who = "Operations director at the client (fictional)" if engagement == "ENG-101" else "Studio owner at the client (fictional)"
        rid = scope.request(where, text, who, day, author)["tracker"]["requests"][-1]["id"]
        scope.sort(where, rid, kind, reason, author)
        if reply:
            scope.answer(where, rid, reply[0], reply[1], author)
    log(f"{engagement}: fictional kickoff page, tracker and goal view added.")
    _demo_package(where, engagement, log)


def _demo_package(where, engagement, log):
    """ENG-201 moves to a chosen package once. ENG-101 stays as an example of a page written by hand before packages.
    Skipped when anyone other than the demo setup has recorded something, so no person's work is changed."""
    from . import scope
    if engagement != "ENG-201":
        return
    found = scope.view(where)
    requests = found["tracker"]["requests"] if found["tracker"] else []
    actors = {p["actor"] for p in found["pages"]} | {r["actor"] for r in requests} | {s["actor"] for r in requests for s in r["sorts"]}
    if any(p["body"].get("choice") for p in found["pages"]) or not all(a.endswith(DEMO) for a in actors) or len(requests) != 2:
        return
    author, partner, client = f"advisory.consultant2 {DEMO}", f"advisory.partner {DEMO}", "Studio owner at the client (fictional)"
    old = found["pages"][-1]["body"]
    scope.save_page(where, {**{k: old[k] for k in scope.FIELDS if k in old and k != "package"}, "deliverables": [], "exclusions": [],
                            "starts": "2026-07-01", "due": "2026-07-17",
                            "choice": {"package": "review", "lines": ["briefing", "margin_by_line", "walkthrough", "questions"]}}, author)
    scope.sign(where, 2, "firm", "Managing partner (fictional)", None, partner, "admin")
    scope.sign(where, 2, "client", client, "One page on which service earns the most, a call to go through it and one round of questions.", author,
               "consultant", "No forecast, no comparison with last year, no prices and no website work.")
    scope.match(where, "REQ-0001", "last_year", author)
    scope.record_hours(where, "REQ-0001", 1.5, "Last year's months added to the table (fictional).", author)
    scope.match(where, "REQ-0002", "marketing", author)
    scope.record_hours(where, "REQ-0002", 0, "No work started (fictional).", author)
    rid = scope.request(where, "Could you also show us next quarter?", client, "2026-07-15", author)["tracker"]["requests"][-1]["id"]
    scope.sort(where, rid, "extra", "The page leaves out a forecast.", author, "forecast")
    scope.record_hours(where, rid, 2.5, "A first draft was started before anyone agreed to it (fictional).", author)
    log(f"{engagement}: fictional package choice, coverage and hours added.")
