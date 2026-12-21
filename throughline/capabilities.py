"""Capability registry, its consistency checks and a local, read-only capability gateway.

agents/registry.json is the one authoritative list of ThroughLine capabilities. agents/agent-registry.md is
generated from it (python3 -m throughline capabilities render) and checked against it.

The registry is documentation. It never grants permission: the gateway below only forwards a request to
the same server routes the workspace uses, with the caller's own signed-in session, and the server decides.
No MCP server is started here; the gateway is the shape a future, separately approved adapter would call.
"""

import json
import re
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "agents" / "registry.json"
TABLE = ROOT / "agents" / "agent-registry.md"

SECTIONS = ("Identity", "Mission", "Responsibilities", "Out-of-Scope Responsibilities", "Activation Conditions",
            "Inputs", "Outputs", "Dependencies", "Authorized Tools", "Prohibited Tools and Actions", "Permissions",
            "Business Rules", "Execution Procedure", "Validation Requirements", "Backtest Requirements",
            "Failure Handling", "Recovery Procedure", "Evidence and Audit Trail", "Communication Protocol",
            "Human Oversight", "Security and Privacy", "Performance and Cost Limits", "Testing",
            "Evaluation Criteria", "MCP Readiness", "Versioning and Compatibility", "Continuous Improvement",
            "Retirement Procedure", "Known Limitations")
STATUSES = ("operational", "proposed", "retired")
# Results every capability reports in; existing statuses map onto these.
RESULTS = ("successful", "held", "incomplete", "failed", "unauthorized", "unsupported", "pending_review")
STATUS_MAP = {"success": "successful", "ready": "successful", "accepted": "successful", "held": "held",
              "quarantined": "held", "partial": "incomplete", "running": "incomplete", "failed": "failed",
              "fail": "failed", "error": "failed", "interrupted": "incomplete", "review": "pending_review"}
NOT_MODULES = {"__init__", "__main__"}


def load(path=REGISTRY):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def by_id(data):
    return {c["id"]: c for c in data["capabilities"]}


def _routes():
    from . import server
    return {f"{m} {p}" for m, p in server.App.ROUTES}


def _cli_commands():
    text = (ROOT / "throughline" / "__main__.py").read_text(encoding="utf-8")
    return set(re.findall(r'commands\.add_parser\("([a-z-]+)"', text))


def _cycle(caps):
    state = {}

    def visit(cid, trail):
        if state.get(cid) == "done":
            return None
        if state.get(cid) == "open":
            return trail[trail.index(cid):] + [cid]
        state[cid] = "open"
        for dep in caps.get(cid, {}).get("depends_on", []):
            found = visit(dep, trail + [cid])
            if found:
                return found
        state[cid] = "done"
        return None

    for cid in caps:
        found = visit(cid, [])
        if found:
            return found
    return None


def check(data=None, root=ROOT):
    """Return a list of plain-language problems; empty means the registry matches the code and documents."""
    data = data or load()
    problems = []
    ids = [c["id"] for c in data["capabilities"]]
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        problems.append(f"duplicate identifier {dup}")
    caps = {c["id"]: c for c in data["capabilities"]}
    roles, kinds = set(data["roles"]), set(data["kinds"])
    entries = {}
    for c in data["capabilities"]:
        cid = c["id"]
        if not re.fullmatch(r"TL-(DATA|ANL|CON|OPS|ORC|GOV)-\d{3}", cid):
            problems.append(f"{cid}: identifier must look like TL-DATA-001")
        if c["status"] not in STATUSES:
            problems.append(f"{cid}: unknown status {c['status']}")
        if c.get("interface_version") not in data["interface_versions"]:
            problems.append(f"{cid}: unsupported interface version {c.get('interface_version')}")
        spec = root / c["spec"]
        if not spec.is_file():
            problems.append(f"{cid}: missing instruction file {c['spec']}")
        else:
            text = spec.read_text(encoding="utf-8")
            missing = [s for s in SECTIONS if f"\n## {s}\n" not in text]
            if missing:
                problems.append(f"{cid}: {c['spec']} lacks sections: {', '.join(missing)}")
            if f"Agent ID: {cid}" not in text:
                problems.append(f"{cid}: {c['spec']} does not state Agent ID: {cid}")
            if (c["status"] == "proposed") != ("Status: Proposed" in text):
                problems.append(f"{cid}: status in {c['spec']} does not match the registry ({c['status']})")
        for ref in c["implementation"]:
            if not (root / ref).exists():
                problems.append(f"{cid}: broken implementation reference {ref}")
        for ref in c["tests"]:
            if not (root / ref).is_file():
                problems.append(f"{cid}: missing test file {ref}")
        if c["status"] == "operational":
            if not c["implementation"]:
                problems.append(f"{cid}: operational but names no implementation")
            if not c["tests"]:
                problems.append(f"{cid}: operational but names no tests")
        if c["status"] == "proposed":
            if c["implementation"] or c["mcp"]["status"] != "not exposed":
                problems.append(f"{cid}: proposed functionality is marked as built or exposed")
            if any(o["kind"] != "human_approval" for o in c["operations"]):
                problems.append(f"{cid}: proposed operations must stay human_approval until built")
        for dep in c["depends_on"]:
            if dep not in caps:
                problems.append(f"{cid}: missing dependency {dep}")
            elif c["status"] == "operational" and caps[dep]["status"] != "operational":
                problems.append(f"{cid}: operational capability depends on {caps[dep]['status']} {dep}")
        for o in c["operations"]:
            if o["kind"] not in kinds:
                problems.append(f"{cid}: {o['name']} has unknown kind {o['kind']}")
            if set(o["roles"]) - roles:
                problems.append(f"{cid}: {o['name']} names unknown roles {sorted(set(o['roles']) - roles)}")
            entry = o["entry"]
            if entry.split(" ")[0] in ("GET", "POST", "PUT", "DELETE"):
                entries.setdefault(entry, []).append(cid)
                path = entry.split(" ")[1]
                if path.startswith("/api/admin/") and set(o["roles"]) != {"operator_admin"}:
                    problems.append(f"{cid}: {entry} is operator-only but lists {o['roles']}")
                if path.startswith(("/api/org/", "/api/runs")) and set(o["roles"]) - {"org_admin"}:
                    problems.append(f"{cid}: {entry} is organization-admin only but lists {o['roles']}")
                if entry.startswith("GET ") and o["kind"] != "read_only":
                    problems.append(f"{cid}: {entry} is a read but is classified {o['kind']}")
    cycle = _cycle(caps)
    if cycle:
        problems.append("circular dependency: " + " → ".join(cycle))
    routes = _routes()
    for route in sorted(routes - set(entries)):
        problems.append(f"unregistered feature: route {route} belongs to no capability")
    for entry in sorted(set(entries) - routes):
        problems.append(f"{entries[entry][0]}: {entry} is not a server route")
    for entry, owners in sorted(entries.items()):
        if len(owners) > 1:
            problems.append(f"{entry} is registered by more than one capability: {', '.join(owners)}")
    covered = {Path(ref).stem for c in data["capabilities"] for ref in c["implementation"] if ref.startswith("throughline/")}
    for module in sorted(p.stem for p in (root / "throughline").glob("*.py")):
        if module not in NOT_MODULES and module not in covered:
            problems.append(f"unregistered feature: throughline/{module}.py belongs to no capability")
    cli = " ".join(o["entry"] for c in data["capabilities"] for o in c["operations"] if o["entry"].startswith("CLI "))
    for command in sorted(_cli_commands()):
        if not re.search(rf"\bCLI {re.escape(command)}\b", cli):
            problems.append(f"unregistered feature: command '{command}' belongs to no capability")
    for name, tool in TOOLS.items():
        owner = caps.get(tool["capability"])
        if owner is None or owner["status"] != "operational":
            problems.append(f"gateway tool {name} points at a capability that is not operational")
        elif tool["route"] and tool["route"] not in {o["entry"] for o in owner["operations"]}:
            problems.append(f"gateway tool {name} uses {tool['route']}, which {owner['id']} does not register")
        elif tool["route"] and not tool["route"].startswith("GET "):
            problems.append(f"gateway tool {name} must be read-only")
    table = root / "agents" / "agent-registry.md"
    if not table.is_file() or table.read_text(encoding="utf-8") != render(data):
        problems.append("agents/agent-registry.md is out of date: run python3 -m throughline capabilities render")
    return problems


def render(data=None):
    data = data or load()
    caps = by_id(data)
    lines = ["# ThroughLine | Capability registry", "",
             f"**Registry version:** {data['registry_version']} · **Generated from** [registry.json](registry.json) "
             "by `python3 -m throughline capabilities render`; do not edit by hand. · **Status:** Fictional prototype",
             "", data["note"], "",
             "| Agent ID | Capability | Category | Phase | Status | Depends on | Operations | Spec |",
             "|---|---|---|---|---|---|---|---|"]
    for c in data["capabilities"]:
        kinds = sorted({o["kind"] for o in c["operations"]})
        deps = ", ".join(c["depends_on"]) or "none (entry point)"
        spec = c["spec"].split("agents/", 1)[1]
        lines.append(f"| {c['id']} | {c['name']} | {c['category']} | {c['phase']} | {c['status']} | {deps} | "
                     f"{len(c['operations'])} ({', '.join(kinds)}) | [{Path(spec).name}]({spec}) |")
    lines += ["", "## Used by", "", "Downstream capabilities, so a change can be checked against everything that relies on it.", ""]
    for c in data["capabilities"]:
        users = [d["id"] for d in data["capabilities"] if c["id"] in d["depends_on"]]
        lines.append(f"- **{c['id']} {c['name']}:** {', '.join(users) or 'no registered consumer (end of a workflow)'}")
    lines += ["", "## Gateway tools (documented, not exposed)", "",
              "| Tool | Capability | Route | Parameters |", "|---|---|---|---|"]
    for name, tool in TOOLS.items():
        lines.append(f"| `{name}` | {tool['capability']} {caps[tool['capability']]['name']} | "
                     f"{tool['route'] or 'registry'} | {', '.join(sorted(tool['params'])) or 'none'} |")
    return "\n".join(lines) + "\n"


# ---- communication contract and the local gateway ---------------------------------------------
REPORT = {"id", "version"}
TOOLS = {
    "list_capabilities": {"capability": "TL-GOV-002", "route": None, "params": set()},
    "get_run_status": {"capability": "TL-ORC-001", "route": "GET /api/runs", "params": set(), "keep": ("runs",)},
    "get_verified_kpi": {"capability": "TL-ANL-006", "route": "GET /api/monthly", "params": {"as_of", "scope"}},
    "get_reporting_history": {"capability": "TL-DATA-005", "route": "GET /api/cutoffs", "params": set()},
    "list_alerts": {"capability": "TL-ANL-003", "route": "GET /api/alerts",
                    "params": {"status", "priority", "kind", "scope", "kpi", "from", "to", "q", "sort"}},
    "verify_finding": {"capability": "TL-ANL-004", "route": "GET /api/verify",
                       "params": {"view", "as_of", "scope", "settings", "key", "week", "period", "stage", "urgency"}},
    "get_data_quality_summary": {"capability": "TL-ORC-001", "route": "GET /api/runs", "params": set(),
                                 "keep": ("deliveries", "incoming")},
    "get_processing_metrics": {"capability": "TL-ORC-001", "route": "GET /api/runs", "params": set(), "keep": ("time", "stages")},
    # Phase 4 management reports. Read-only, as the signed-in admin or analyst; "body.x" picks one report section.
    "list_management_reports": {"capability": "TL-CON-001", "route": "GET /api/reports", "params": set(),
                                "keep": ("reports", "cutoffs")},
    "get_management_summary": {"capability": "TL-CON-001", "route": "GET /api/reports/detail", "params": REPORT,
                               "keep": ("id", "version", "state", "cutoff", "body.identification", "body.summary",
                                        "body.classification_counts")},
    "get_report_findings": {"capability": "TL-CON-001", "route": "GET /api/reports/detail", "params": REPORT,
                            "keep": ("id", "version", "state", "body.findings")},
    "get_report_evidence": {"capability": "TL-CON-001", "route": "GET /api/reports/detail", "params": REPORT,
                            "keep": ("id", "version", "digest", "template", "body.identification", "body.findings")},
    "get_historical_comparison": {"capability": "TL-CON-001", "route": "GET /api/reports/detail", "params": REPORT,
                                  "keep": ("id", "version", "body.performance")},
    "get_report_quality": {"capability": "TL-CON-001", "route": "GET /api/reports/detail", "params": REPORT,
                           "keep": ("id", "version", "body.data_quality", "body.limitations")},
    "get_investigation_questions": {"capability": "TL-CON-001", "route": "GET /api/reports/detail", "params": REPORT,
                                    "keep": ("id", "version", "body.findings"), "only": "investigation"},
    "get_report_versions": {"capability": "TL-CON-001", "route": "GET /api/reports", "params": set(),
                            "keep": ("reports", "attempts")},
}
ENVELOPE = {"request_id", "correlation_id", "tool", "interface_version", "params", "chain"}
IDENTITY = {"user", "username", "user_id", "role", "organization", "org", "firm", "operator", "scopes", "admin"}
MAX_DEPTH = 3
MAX_PARAM = 200


def _pick(body, tool):
    """Keep only the named fields; "body.x" lifts one report section. "only" keeps findings that carry that field."""
    keep = tool.get("keep")
    if not keep:
        return body
    out = {}
    for k in keep:
        top, _, inner = k.partition(".")
        out[inner or top] = body[top][inner] if inner else body[top]
    if tool.get("only"):
        out["findings"] = [{"id": f["id"], "title": f["title"], "scope": f["scope"], tool["only"]: f[tool["only"]]}
                           for f in out["findings"] if f.get(tool["only"])]
    return out


def classify(http_status):
    if http_status == 200:
        return "successful"
    if http_status in (401, 403):
        return "unauthorized"
    if http_status in (404, 405):
        return "unsupported"
    if http_status == 409:
        return "held"
    return "failed"


class Gateway:
    """Forward structured, validated requests to the workspace as the caller's own signed-in session.

    send(method, path) -> (http_status, body) is the caller's transport, for example autotest.Client.json.
    Identity is never read from a request: it is whatever session the transport carries.
    """

    def __init__(self, send, data=None):
        self.send, self.data = send, data or load()
        self.caps = by_id(self.data)
        self.seen, self.log = {}, []

    def _result(self, req, status, output=None, errors=(), warnings=()):
        tool = TOOLS.get(req.get("tool") if isinstance(req, dict) else None)
        return {"request_id": req.get("request_id") if isinstance(req, dict) else None,
                "correlation_id": req.get("correlation_id") if isinstance(req, dict) else None,
                "tool": req.get("tool") if isinstance(req, dict) else None,
                "capability": tool["capability"] if tool else None,
                "interface_version": "1", "status": status, "output": output,
                "warnings": list(warnings), "errors": list(errors), "duplicate": False}

    def _invalid(self, req):
        if not isinstance(req, dict):
            return "unsupported", "a request must be a JSON object"
        if set(req) - ENVELOPE:
            extra = set(req) - ENVELOPE
            if extra & IDENTITY:
                return "unauthorized", "identity comes from the signed-in session, never from a request"
            return "unsupported", f"unknown fields: {', '.join(sorted(extra))}"
        rid = req.get("request_id")
        if not isinstance(rid, str) or not 8 <= len(rid) <= 64:
            return "failed", "request_id must be text of 8 to 64 characters"
        if req.get("interface_version") not in self.data["interface_versions"]:
            return "unsupported", f"unsupported interface version; supported: {', '.join(self.data['interface_versions'])}"
        if req.get("tool") not in TOOLS:
            return "unsupported", "unknown capability tool"
        chain = req.get("chain", [])
        if not isinstance(chain, list) or len(chain) >= MAX_DEPTH:
            return "unsupported", f"a request may be passed along at most {MAX_DEPTH - 1} times"
        if TOOLS[req["tool"]]["capability"] in chain:
            return "unsupported", "a capability may not call itself through a chain"
        params = req.get("params", {})
        if not isinstance(params, dict):
            return "failed", "params must be an object"
        if set(params) & IDENTITY:
            return "unauthorized", "identity comes from the signed-in session, never from a request"
        unknown = set(params) - TOOLS[req["tool"]]["params"]
        if unknown:
            return "failed", f"unknown parameters for {req['tool']}: {', '.join(sorted(unknown))}"
        if any(not isinstance(v, str) or len(v) > MAX_PARAM for v in params.values()):
            return "failed", f"parameters must be text of at most {MAX_PARAM} characters"
        cap = self.caps.get(TOOLS[req["tool"]]["capability"])
        if cap is None or cap["status"] != "operational":
            return "unsupported", "that capability is not operational"
        return None

    def call(self, req):
        problem = self._invalid(req)
        if problem:
            result = self._result(req, problem[0], errors=[problem[1]])
            self._audit(result)
            return result
        key = json.dumps(req, sort_keys=True)
        if req["request_id"] in self.seen:
            earlier, answer = self.seen[req["request_id"]]
            if earlier != key:
                result = self._result(req, "failed", errors=["request_id was already used for a different request"])
                self._audit(result)
                return result
            return dict(answer, duplicate=True)
        tool = TOOLS[req["tool"]]
        if tool["route"] is None:
            result = self._result(req, "successful", output=self.discover())
        else:
            from urllib.parse import urlencode
            method, path = tool["route"].split(" ")
            params = req.get("params", {})
            try:
                status, body = self.send(path + ("?" + urlencode(sorted(params.items())) if params else ""))
            except OSError:
                result = self._result(req, "failed", errors=["the workspace did not answer; nothing was changed"])
            else:
                if status == 200:
                    result = self._result(req, "successful", output=_pick(body, tool))
                else:
                    result = self._result(req, classify(status), errors=[str((body or {}).get("error", status))])
        self.seen[req["request_id"]] = (key, result)
        self._audit(result)
        return result

    def discover(self):
        """What a future adapter could list: read-only tools and operational capabilities only."""
        return {"registry_version": self.data["registry_version"], "note": self.data["note"],
                "tools": [{"name": n, "capability": t["capability"], "params": sorted(t["params"])} for n, t in TOOLS.items()],
                "capabilities": [{"id": c["id"], "name": c["name"], "status": c["status"], "phase": c["phase"]}
                                 for c in self.data["capabilities"]]}

    def _audit(self, result):
        # Enough to reconstruct what was asked and how it ended, without parameter values or output.
        self.log.append({k: result[k] for k in ("request_id", "correlation_id", "tool", "status")})


def request(tool, params=None, correlation_id=None, chain=None):
    """Build a well-formed request envelope."""
    req = {"request_id": uuid.uuid4().hex, "correlation_id": correlation_id or uuid.uuid4().hex, "tool": tool,
           "interface_version": "1", "params": dict(params or {})}
    if chain:
        req["chain"] = list(chain)
    return req


def main(action):
    if action == "render":
        TABLE.write_text(render(), encoding="utf-8")
        print(f"Wrote {TABLE.relative_to(ROOT)} from {REGISTRY.relative_to(ROOT)}.")
        return 0
    problems = check()
    data = load()
    built = sum(c["status"] == "operational" for c in data["capabilities"])
    if problems:
        print("Capability registry: FAIL")
        for p in problems:
            print("  - " + p)
        return 1
    print(f"Capability registry: OK · {len(data['capabilities'])} capabilities ({built} operational, "
          f"{len(data['capabilities']) - built} proposed) · {len(_routes())} routes and every module registered")
    return 0
