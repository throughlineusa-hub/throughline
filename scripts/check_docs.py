"""Check project documentation, system controls and shared business facts offline."""

import os
import posixpath
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
GUIDES = [
    ("summary", "business/executive-summary.md", "business/ThroughLine-Executive-Summary.pdf", "1"),
    ("product", "business/product-overview.md", "business/ThroughLine-Company-Overview.pdf", "2"),
    ("review", "business/blind-spot-review.md", "business/ThroughLine-Blind-Spot-Review.pdf", "1"),
    ("consulting", "business/consulting-firms.md", "business/ThroughLine-Consulting-Firms.pdf", "1"),
    ("analyst", "business/analyst-guide.md", "business/ThroughLine-Analyst-Guide.pdf", "2"),
    ("security", "business/it-security.md", "business/ThroughLine-IT-Security.pdf", "2"),
    ("intro", "business/at-a-glance.md", "business/ThroughLine-At-a-Glance.pdf", "1"),
]
VERIFY = "verify.md"


def project_files():
    """Keep original path casing even on case-insensitive machines."""
    for folder, directories, names in os.walk(ROOT):
        directories[:] = [d for d in directories if d not in {
            ".git", "client-data", "private", "raw", "__pycache__", "node_modules",
            ".venv", "venv", "dist", "build"
        }]
        for name in names:
            yield (Path(folder) / name).relative_to(ROOT).as_posix()


def markdown_lines(text):
    # The learning materials show example Markdown in code blocks and inline code.
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced:
            yield number, re.sub(r"`[^`]*`", "", line)


def check_links(docs, files, errors):
    anchors = defaultdict(set)
    targets = defaultdict(set)
    links = []
    for name, text in docs.items():
        for number, line in markdown_lines(text):
            heading = re.match(r"^#+ (.*)", line)
            if heading:
                slug = re.sub(r"[^\w -]", "", heading[1].lower()).replace(" ", "-")
                anchors[name].add(slug)
            for url in re.findall(r"\[[^]]*\]\(([^)\s]+)\)", line):
                parts = urlsplit(url)
                if parts.scheme or parts.netloc:
                    continue
                target = name
                if parts.path:
                    target = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(parts.path)))
                links.append((name, number, url, target, unquote(parts.fragment)))
                if target in docs:
                    targets[name].add(target)

    for name, line, url, target, fragment in links:
        if target not in files or (fragment and fragment not in anchors[target]):
            errors.append(f"{name}:{line}: broken link or heading: {url}")

    seen = set()
    pending = {"README.md"}
    while pending:
        page = pending.pop()
        seen.add(page)
        pending.update(targets[page] - seen)
    for name in sorted(docs.keys() - seen):
        errors.append(f"{name}: no path from README.md")
    return len(links)


def check_commercial(docs, errors):
    required = {"AGENTS.md", "business/pricing.md", "business/decision-log.md",
                "business/playbook.md", "business/engagement-kit.md", "business-development-rule.md"}
    required.update(name for _, name, _, _ in GUIDES)
    missing = required - docs.keys()
    if missing:
        errors.append("Missing project files: " + ", ".join(sorted(missing)))
        return
    rules = docs["AGENTS.md"]
    if "business/executive-summary-property-management.md" in docs:
        errors.append("Retired property proposal must not be published")
    if "discovery/interview-guide.md" in docs:
        errors.append("The interview guide was removed; the founder uses their own")
    sample = docs.get("business/kickoff-page-sample.md", "")
    if "Fictional sample" not in sample or "$" in sample:
        errors.append("business/kickoff-page-sample.md: label it fictional and keep prices out")
    health = docs.get("business/family-health-center-worcester.md", "")
    body = health.partition("\n## ")[2]
    if not body or re.search(r"\d|\$|Schedule", body) or "summary data you approve" not in body:
        errors.append("business/family-health-center-worcester.md: keep figures, prices and patient records out")
    # Only the hand-checked fictional case contains dollar amounts.
    monthly = ["$60,000", "$65,000", "$73,000", "$78,000", "$86,000", "$93,000"]
    amounts = {"intro": ["$100", "$45", "$33"], "review": ["$60,000", "$93,000"], "product": monthly,
               "analyst": ["$93,000", "$41,700", "$51,300", "$20,250", "$31,050"]}
    for key, name, _, _ in GUIDES:
        text = docs[name]
        if re.findall(r"\$\s*[\d,.]+(?<![.,])", text) != amounts.get(key, []):
            errors.append(f"{name}: check fictional amounts; no public fees")
        if text.count("Schedule a discovery call.") != 1 or "**Version:**" not in text:
            errors.append(f"{name}: check version and single discovery invitation")
        if key == "security" and "IT draft — hosting undecided" not in text:
            errors.append(f"{name}: mark unresolved hosting")
        if key == "intro" and not all(label in text for label in
                ("Fictional example", "55%", "| January | June |", "| $45 | $33 |", "rounded")):
            errors.append(f"{name}: verify the fictional comparison per hundred dollars")
        if key == "summary" and not all(value in text for value in ("Fictional", "| 55% | 2.24 points | 12.03 points |")):
            errors.append(f"{name}: check fictional figures against the services hand answers")
        if key == "consulting" and not all(value in text for value in
                ("Fictional example", "| What the client purchased | What the client now requests |",
                 "| Financial review | Next quarter’s forecast |", "in writing")):
            errors.append(f"{name}: distinguish the fictional purchase from later requests")
        if key == "product" and not ("Fictional" in text and "| 45.42% | 43.31% | 41.15% | 38.01% | 36.21% | 33.39% |" in text):
            errors.append(f"{name}: check the fictional chart against the services hand answers")
        if key == "review" and not all(value in text for value in
                ("Fictional", "52.92% | 55.16%", "45.42% | 33.39%", "12.03 percentage points")):
            errors.append(f"{name}: check fictional margins against the services hand answers")
    sections = re.split(r"^## ", rules, flags=re.MULTILINE)[1:]
    if not sections:
        errors.append("AGENTS.md: missing working rules")
    for section in sections:
        if not re.search(r"^\*\*Business basis:\*\* .*\]\(business/[^)]+\.md", section, re.MULTILINE):
            errors.append(f"AGENTS.md: missing business basis for {section.splitlines()[0]}")

    for rate in (30, 50, 60, 90):
        cost = 8 * rate + 60
        margins = [f"{(1 - cost / fee) * 100:.1f}%" for fee in (500, 750, 1000, 1500)]
        if f"| ${rate} | ${cost} | " + " | ".join(margins) + " |" not in docs["business/pricing.md"]:
            errors.append(f"Check internal cost and margin scenarios at ${rate}/hour")

    for name, text in docs.items():
        if not name.startswith("business/"):
            continue
        if "**Version:**" in text:
            contact = re.search(r"^\*\*Contact:\*\* (.+)$", text, re.MULTILINE)
            if not contact or contact[1] not in rules or contact[1] not in docs["business/decision-log.md"]:
                errors.append(f"{name}: contact differs from the working rules or founder decision")


def check_formula_examples(docs, errors):
    """Recalculate fictional property KPI and ROI examples against their table."""
    name = "synthetic/expected-results.md"
    if name not in docs:
        errors.append(f"Missing project file: {name}")
        return
    table = docs[name]
    def pct(numerator, denominator):
        return f"{100 * numerator / denominator:.1f}%"

    cases = {
        "Occupancy and vacancy": (
            "48 rental homes: 44 occupied, 2 vacant, 2 with unknown status.",
            [pct(44, 46), pct(2, 46), "46 of 48"],
        ),
        "Turnover rate": ("6 move-outs in one quarter; 48 rental homes", [pct(6, 48)]),
        "Maintenance cost per rental home": ("$9,600 for 48 homes", ["$200.00"]),
        "First-time fix rate": ("9 fixed on the first visit", [pct(9, 12)]),
        "Preventive vs. reactive": ("60 preventive tasks; 40 reactive repairs; 8 unclassified.", ["1.5", "60%"]),
        "Common-area compliance": ("15 completed by their due date.", [pct(15, 18)]),
        "Days to lease": ("12, 20 and 33 days", ["Median 20 days"]),
        "Net operating income": ("Revenue $120,000; operating expenses $78,000", ["$42,000"]),
        "Win rate": ("15 decided proposals, 6 won", [pct(6, 15)]),
        "Projects on budget": ("Budgeted cost $50,000; actual cost $53,000.", ["0.94", "6.0%"]),
        "Commercial occupancy": ("7,200 sq ft leased; 800 sq ft vacant; 500 sq ft has unknown status.", ["90%", "8,000 of 8,500"]),
        "Commercial lease nonrenewal": ("5 leases due to expire; 1 ends without renewal.", ["20%"]),
        "Rent collection": ("$45,600 collected and $48,000 due", [f"{100 * 45_600 / 48_000:.0f}%"]),
        "Resident satisfaction": ("40 valid responses; scores sum to 168", ["4.2/5", f"{100 * 40 / 50:.0f}%"]),
    }
    for measure, (inputs, outputs) in cases.items():
        row = next((line for line in table.splitlines() if line.startswith(f"| {measure} |")), "")
        if not row or inputs not in row or not all(value in row for value in outputs):
            errors.append(f"{name}: recalculate or update the fictional {measure} formula example")

    roi = (3_600 - 1_200) / 1_200 * 100
    if ("If the firm separately verifies $3,600 in benefit and $1,200 in incremental change cost" not in table or
            f"{roi:.0f}%" not in table):
        errors.append(f"{name}: check the fictional ROI arithmetic")


def check_system_integrity(docs, files, errors):
    """Verify key cross-file policy, pilot measures and the ISM control path."""
    required = {
        "AGENTS.md", VERIFY, "business/brief.md",
        "business/decision-log.md", "business/kpi-register.md",
        "business/mvp-skeleton.md", "business/pricing.md",
        "business/sources.md", "business/product-overview.md", "learning/glossary.md",
    }
    missing = required - docs.keys()
    if missing:
        errors.append("System integrity check missing files: " + ", ".join(sorted(missing)))
        return

    system_components = {
        "offline calculation example": "scripts/pilot_example.py",
        "fictional backend guide": "docs/property-backend.md",
        "fictional source controls": "synthetic/property-controls.json",
        "offline reporting command": "throughline/__main__.py",
        "fictional data generator": "throughline/sample.py",
        "source validation": "throughline/database.py",
        "fictional delivery mapper": "throughline/delivery.py",
        "historical archive operations": "throughline/history.py",
        "shared report builder": "throughline/pipeline.py",
        "fictional reporting automation": "throughline/automation.py",
        "run history": "throughline/sql/automation.sql",
        "reporting automation tests": "tests/test_automation.py",
        "automation backtest rule": "automation-rule.md",
        "workspace keep-alive": "throughline/keepalive.py",
        "keep-alive tests": "tests/test_keepalive.py",
        "exercise schema": "throughline/sql/schema.sql",
        "property measures": "throughline/sql/metrics.sql",
        "history receipt view": "throughline/sql/history.sql",
        "read-only review": "throughline/sql/review.sql",
        "fictional history controls": "synthetic/history-controls.json",
        "report screening": "throughline/results.py",
        "analyst preview": "throughline/report.py",
        "preview styles": "throughline/report.css",
        "backend tests": "tests/test_backend.py",
        "history tests": "tests/test_history.py",
        "documentation checker": "scripts/check_docs.py",
        "PDF build command": "scripts/pdf.sh",
        "PDF verification logic": "scripts/pdf/Checks.swift",
        "PDF template registry": "scripts/pdf/main.swift",
        "OpenCode project settings": "opencode.jsonc",
        "platform development rule": "platform-rule.md",
        "workspace guide": "docs/local-workspace.md",
        "local server settings": "throughline/config.py",
        "organization access": "throughline/access.py",
        "accounts database": "throughline/accounts.py",
        "local web server": "throughline/server.py",
        "auto-test runner": "throughline/autotest.py",
        "workspace page": "throughline/web/index.html",
        "workspace script": "throughline/web/app.js",
        "workspace styles": "throughline/web/app.css",
        "fictional organizations": "synthetic/organizations.json",
        "example session settings": ".env.example",
        "workspace tests": "tests/test_server.py",
        "KPI monitoring engine": "throughline/monitoring.py",
        "alert history and monitoring workflow": "throughline/alerts.py",
        "alert history schema": "throughline/sql/alerts.sql",
        "monitoring run history": "throughline/sql/monitoring.sql",
        "fictional monitoring rules": "synthetic/monitoring-rules.json",
        "monitoring and alert tests": "tests/test_monitoring.py",
        "Phase 2 testing checklist": "docs/phase-2/README.md",
        "finding verification": "throughline/verification.py",
        "independent validation": "throughline/validation.py",
        "recovery exercise": "throughline/recovery.py",
        "performance measurements": "throughline/benchmark.py",
        "trust and traceability tests": "tests/test_trust.py",
        "Phase 2.5 testing checklist": "docs/phase-2.5/README.md",
        "system integrity assessment": "docs/phase-2.5/integrity-assessment.md",
        "calculation verification walkthrough": "docs/phase-2.5/calculation-walkthrough.md",
        "recovery exercise guide": "docs/phase-2.5/recovery-exercise.md",
        "buyer demonstration": "docs/phase-2.5/buyer-demo.md",
        "remaining-risk register": "docs/phase-2.5/risk-register.md",
        "pre-production checklist": "docs/phase-2.5/pre-production-checklist.md",
        "release procedure": "docs/phase-2.5/release-procedure.md",
        "on-demand verified backup": "throughline/backup.py",
        "backup tests": "tests/test_backup.py",
        "intake and validation": "throughline/intake.py",
        "fictional client mapping": "synthetic/mappings/FICTIONAL.json",
        "fictional messy exports": "throughline/messy.py",
        "workbook reader": "throughline/xlsx.py",
        "run orchestrator": "throughline/orchestrator.py",
        "pre-release check": "throughline/release.py",
        "intake tests": "tests/test_intake.py",
        "run orchestration tests": "tests/test_orchestrator.py",
        "release tests": "tests/test_release.py",
        "Phase 3 testing checklist": "docs/phase-3/README.md",
        "agent and continuous engineering rule": "agent-rule.md",
        "capability registry (authoritative)": "agents/registry.json",
        "capability registry table": "agents/agent-registry.md",
        "agent standard": "agents/agent-standard.md",
        "agent communication contract": "agents/agent-communication.md",
        "capability lifecycle": "agents/agent-lifecycle.md",
        "MCP readiness": "agents/mcp-readiness.md",
        "capability registry and gateway": "throughline/capabilities.py",
        "capability tests": "tests/test_capabilities.py",
        "cross-phase integration tests": "tests/test_cross_phase.py",
        "Phase 1 backlog": "docs/phase-1/backlog.md",
        "Phase 2 backlog": "docs/phase-2/backlog.md",
        "Phase 3.5 checklist": "docs/phase-3.5/README.md",
        "management reports": "throughline/reports.py",
        "management report tests": "tests/test_reports.py",
        "report review specification": "agents/consulting/report-review-agent.md",
        "Phase 4 guide and Phase 5 plan": "docs/phase-4/README.md",
        "Phase 4 discovery questions and feedback template": "docs/phase-4/discovery-and-feedback.md",
        "MCP extensions scope requirements": "agents/mcp-scope-requirements.md",
        "Continuous Learning Engine and Calibration Ledger": "throughline/learning_engine.py",
        "Stage A offline Sandbox MCP Adapter": "throughline/mcp_sandbox.py",
        "Stage B local-AI loopback and stdio MCP server": "throughline/mcp_local.py",
        "Continuous Learning Engine tests": "tests/test_learning_engine.py",
        "Sandbox MCP Adapter tests": "tests/test_mcp_sandbox.py",
        "Stage B local MCP server tests": "tests/test_mcp_local.py",
    }
    for label, path in system_components.items():
        if path not in files:
            errors.append(f"System inventory: missing {label} at {path}")

    # The sample kickoff page sits after the consulting page in the PDF registry.
    publications = GUIDES[:4] + [("kickoff", "business/kickoff-page-sample.md", "business/ThroughLine-Kickoff-Page-Sample.pdf", "1")] + GUIDES[4:] + [
        ("health", "business/family-health-center-worcester.md",
         "business/ThroughLine-Family-Health-Center-of-Worcester.pdf", "1"),
        ("technical", "business/technical-background.md", "business/ThroughLine-Technical-Background.pdf", "12"),
    ]
    pdf_main_path = ROOT / system_components["PDF template registry"]
    if pdf_main_path.is_file():
        pdf_main = pdf_main_path.read_text(encoding="utf-8")
        templates = re.findall(r'^\s*\("([^"]+)",\s*"([^"]+)",\s*"([^"]+)",\s*(\d+),', pdf_main, re.MULTILINE)
        if templates != publications:
            errors.append("scripts/pdf/main.swift: check publication names, sources, outputs and page counts")

    # The one-sheeter has its own layout script instead of a Swift template.
    one_sheeter = ("business/one-sheeter.md", "scripts/pdf/one_sheeter.py", "business/ThroughLine-One-Sheeter.pdf")
    for path in one_sheeter:
        if path not in files:
            errors.append(f"One-sheeter: missing {path}")
    expected_pdf_paths = {pdf for _, _, pdf, _ in publications} | {one_sheeter[2]}
    actual_pdf_paths = {path for path in files if path.endswith(".pdf")}
    if actual_pdf_paths != expected_pdf_paths:
        errors.append("Publication inventory: expected seven audience guides, one one-sheeter, one sample, one health center page and one IT document")

    rules = docs[VERIFY].lower()
    if "information systems manager" not in rules or "source-of-truth register" not in rules:
        errors.append("verify.md: establish the ISM role and source-of-truth controls")
    config_path = ROOT / "opencode.jsonc"
    if not config_path.is_file() or '"verify.md"' not in config_path.read_text(encoding="utf-8"):
        errors.append("opencode.jsonc: load verify.md as a persistent project instruction")

    decision = docs["business/decision-log.md"].lower()
    brief = docs["business/brief.md"].lower()
    kpis = docs["business/kpi-register.md"].lower()
    feature = docs["business/mvp-skeleton.md"].lower()
    sources = docs["business/sources.md"].lower()
    verify = docs[VERIFY].lower()
    product = docs["business/product-overview.md"].lower()
    if not config_path.is_file() or '"business-development-rule.md"' not in config_path.read_text():
        errors.append("opencode.jsonc: load the commercial rule")
    for token in ("blind spot review", "better decisions. fewer blind spots."):
        if any(token not in text for text in (decision, brief, product)):
            errors.append(f"Commercial focus: check {token!r} in decision, brief and overview")

    for token in ("residential", "commercial", "mixed-use", "association"):
        if any(token not in text for text in (brief, kpis)):
            errors.append(f"Property scope: {token!r} missing from brief or KPI register")

    for token in ("maintenance", "occupancy", "leasing", "turnover", "rent collection", "resident satisfaction"):
        if token not in brief or token not in kpis:
            errors.append(f"Property exercise: {token!r} missing from brief or KPI register")

    roi = re.search(r"^\*\*return on investment \(roi\)\*\* = (.+)\.$", kpis, re.MULTILINE)
    if not roi or "incremental cost" not in roi[1]:
        errors.append("business/kpi-register.md: define ROI using incremental cost")
    else:
        for name in ("business/engagement-kit.md", "learning/glossary.md"):
            text = docs[name].lower()
            if roi[1] not in text or "report roi as unknown" not in text:
                errors.append(f"{name}: match the KPI register's ROI formula and unknown-result rule")
    if any("rent-due and rent-collected totals" not in text for text in (decision, feature, brief)):
        errors.append("Rent-collection exception: document aggregate-only limits in the decision, feature guide and brief")
    if "tenant balances" not in feature or "unit-level delinquency" not in feature:
        errors.append("Feature guide: exclude tenant balances and unit-level delinquency")
    if "only for kpi ideas" not in sources:
        errors.append("business/sources.md: state vendor sources are for measure ideas only")
    if "hosted coding assistant" not in decision or "project code" not in decision or "fictional data" not in decision:
        errors.append("Decision log: record the approved hosted development-assistant boundary")
    history_decision = "fictional ingestion and reporting history"
    if history_decision not in decision or "three cumulative cutoffs" not in decision:
        errors.append("Decision log: record the fictional ingestion and cutoff authority")
    for token in ("python3 -m throughline prepare", "python3 -m throughline ingest",
                  "python3 -m throughline history", "python3 -m throughline check-history"):
        if token not in feature or token not in verify:
            errors.append(f"History controls: missing operator or verification command {token!r}")
    if "local interactive workspace, organization roles and auto-tests" not in decision or "only to the device" not in decision:
        errors.append("Decision log: record the local workspace, organization roles and device-only issue reports")
    if "phase 1 fictional reporting automation" not in decision:
        errors.append("Decision log: record the on-demand fictional workflow and its limits")
    for name in (VERIFY, "business/mvp-skeleton.md", "docs/local-workspace.md", "README.md"):
        for token in ("automation center", "python3 -m throughline automate --status"):
            if token not in docs.get(name, "").lower():
                errors.append(f"{name}: missing reporting workflow control {token!r}")
    for token in ("python3 -m throughline serve", "python3 -m throughline autotest"):
        if token not in feature or token not in verify:
            errors.append(f"Workspace controls: missing operator or verification command {token!r}")
    if "three backtests before automation and a workspace that stays up" not in decision:
        errors.append("Decision log: record the three-backtest automation rule and keep-alive decision")
    rule = docs.get("automation-rule.md", "").lower()
    if "three backtests" not in rule or "does not run" not in rule or "no switch" not in rule:
        errors.append("automation-rule.md: require three backtests, stop the live run on failure and allow no bypass")
    for name in (VERIFY, "business/mvp-skeleton.md", "docs/local-workspace.md", "AGENTS.md"):
        for token in ("automation-rule.md", "python3 -m throughline keepalive"):
            if token == "python3 -m throughline keepalive" and name == "AGENTS.md":
                continue
            if token not in docs.get(name, "").lower():
                errors.append(f"{name}: missing backtest or keep-alive control {token!r}")
    if config_path.is_file() and '"automation-rule.md"' not in config_path.read_text(encoding="utf-8"):
        errors.append("opencode.jsonc: load automation-rule.md as a standing project instruction")
    if "password sign-in, saved accounts and per-organization databases" not in decision:
        errors.append("Decision log: record the password sign-in, saved accounts and per-organization database decision")
    if "practice accounts" not in feature or "practice accounts" not in docs.get("platform-rule.md", "").lower():
        errors.append("Workspace: state that the accounts are practice accounts, not client accounts")
    if config_path.is_file() and '"platform-rule.md"' not in config_path.read_text(encoding="utf-8"):
        errors.append("opencode.jsonc: load platform-rule.md as a standing project instruction")
    if "no client file" not in feature or "not a tamper-proof archive" not in feature:
        errors.append("Feature guide: distinguish the fictional file exercise from client access and a tamper-proof archive")

    if "phase 2 fictional kpi monitoring and alert management" not in decision or \
            "does not show that the business outcome improved" not in decision:
        errors.append("Decision log: record the Phase 2 monitoring decision and that resolving is not proof of improvement")
    for name in (VERIFY, "business/mvp-skeleton.md", "docs/local-workspace.md", "README.md", "docs/phase-2/README.md"):
        for token in ("alert center", "python3 -m throughline monitor"):
            if token not in docs.get(name, "").lower():
                errors.append(f"{name}: missing KPI monitoring control {token!r}")
    if "on-demand verified backup" not in decision or "four fictional monitoring rule changes" not in decision:
        errors.append("Decision log: record the backup and rule-change decisions")
    if "python3 -m throughline backup create" not in docs.get("docs/local-workspace.md", ""):
        errors.append("docs/local-workspace.md: explain the on-demand backup command")
    if "phase 3 fictional data intake, validation and run orchestration" not in decision:
        errors.append("Decision log: record the Phase 3 intake and run orchestration decision")
    for name in (VERIFY, "docs/local-workspace.md", "README.md", "docs/phase-3/README.md"):
        for token in ("python3 -m throughline run", "python3 -m throughline release", "intake prepare"):
            if token not in docs.get(name, "").lower():
                errors.append(f"{name}: missing Phase 3 control {token!r}")
    if "phase 3.5 continuous engineering and agent-ready architecture" not in decision:
        errors.append("Decision log: record the Phase 3.5 continuous engineering decision")
    if config_path.is_file() and '"agent-rule.md"' not in config_path.read_text(encoding="utf-8"):
        errors.append("opencode.jsonc: load agent-rule.md as a standing project instruction")
    if config_path.is_file() and '"agents/' in config_path.read_text(encoding="utf-8"):
        errors.append("opencode.jsonc: load capability specifications only when relevant, never all of them")
    for name in (VERIFY, "AGENTS.md", "README.md", "docs/local-workspace.md", "docs/phase-3.5/README.md"):
        for token in ("agent-rule.md", "python3 -m throughline capabilities check"):
            if token not in docs.get(name, "").lower():
                errors.append(f"{name}: missing Phase 3.5 control {token!r}")
    if "phase 4 management reporting and analyst review" not in decision:
        errors.append("Decision log: record the Phase 4 management reporting decision")
    for name in (VERIFY, "AGENTS.md", "README.md", "docs/local-workspace.md", "docs/phase-4/README.md"):
        for token in ("management report", "analyst"):
            if token not in docs.get(name, "").lower():
                errors.append(f"{name}: missing Phase 4 control {token!r}")
    if "not started" not in docs.get("docs/phase-4/README.md", "").lower():
        errors.append("Phase 4 guide: state that Phase 5 is not started")
    import sys
    sys.path.insert(0, str(ROOT))
    from throughline import capabilities
    errors.extend("Capability registry: " + p for p in capabilities.check())
    if "phase 2.5 buyer trust and data integrity" not in decision:
        errors.append("Decision log: record the Phase 2.5 buyer trust and data integrity decision")
    for name in (VERIFY, "docs/local-workspace.md", "README.md", "docs/phase-2.5/README.md"):
        for token in ("verify this finding", "python3 -m throughline.validation", "python3 -m throughline.recovery"):
            if token not in docs.get(name, "").lower():
                errors.append(f"{name}: missing Phase 2.5 control {token!r}")
    readiness = docs.get("docs/phase-2.5/integrity-assessment.md", "").lower()
    if "not production-certified" not in readiness or "| pilot | **not ready**" not in readiness:
        errors.append("Integrity assessment: state that the prototype is not production-certified and the pilot is not ready")
    if "monitoring-rules.json" not in kpis or "never a target" not in kpis:
        errors.append("business/kpi-register.md: point to the fictional monitoring rules and state they are not targets")

    for status in ("prototype", "proposed pilot", "conditional pilot", "later", "excluded"):
        if status not in kpis:
            errors.append(f"business/kpi-register.md: missing status label {status!r}")


def main():
    files = set(project_files())
    docs = {name: (ROOT / name).read_text(encoding="utf-8") for name in sorted(files) if name.endswith(".md")}
    errors = []
    count = check_links(docs, files, errors)
    check_commercial(docs, errors)
    check_system_integrity(docs, files, errors)
    check_formula_examples(docs, errors)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"OK: {len(docs)} Markdown files, {count} local links, ISM controls, commercial scope, KPIs/ROI and costs.")


if __name__ == "__main__":
    main()
