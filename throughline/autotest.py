"""Run every project check and write an issue report for the admin team on this device.

    python3 -m throughline autotest            # start a private server for the live checks
    python3 -m throughline autotest --url http://127.0.0.1:8765   # check a running server

Reports go only to THROUGHLINE_REPORT_DIR (default build/throughline/issues):
a dated JSON and Markdown file per run, plus latest.json and latest.md.
Nothing is emailed or posted; the founder chose device-only reports.
"""

import json
import os
import re
import platform
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from .database import ROOT


KEEP = 50
SLOW_SECONDS = 3.0
# Known answers from the README and synthetic/expected-results.md (fictional).
R01_LAST_WEEK = {"week": "2026-09-28", "closed": 11, "open": 6, "canceled": 1, "visit_times": 11, "median_h": 37.93}


def _clean_env():
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def command_check(name, args, timeout=600, skip=None):
    """A project command; failure keeps the last lines of its output as evidence."""
    def run():
        if skip:
            reason = skip()
            if reason:
                return "skip", reason, ""
        done = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True,
                              timeout=timeout, env=_clean_env())
        output = (done.stdout + done.stderr).strip()
        # The test runner may print account data or request bodies in a failed assertion.
        # Only publish test identifiers, never the raw output, to the operator panel.
        tail = "\n".join(line for line in output.splitlines()
                         if re.fullmatch(r"(?:FAIL|ERROR): test_[\w_]+ \([\w.]+\)", line))[:1000]
        if done.returncode:
            return "fail", f"exit code {done.returncode}", tail
        return "pass", (output.splitlines() or ["OK"])[-1][:200], ""
    return name, " ".join(["python3", *args]), run


class Client:
    """A tiny HTTP client that never uses a proxy, so local requests stay on this computer."""

    def __init__(self, base):
        self.base = base.rstrip("/")
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self.cookie = None
        self.slowest = (None, 0.0)

    def call(self, path, method="GET", headers=None, body=None, marker=True):
        headers = dict(headers or {})
        if self.cookie:
            headers.setdefault("Cookie", self.cookie)
        data = None
        if method != "GET":
            if marker:
                headers["X-ThroughLine"] = "1"
            if body is not None:
                data = json.dumps(body).encode("utf-8")
                headers["Content-Type"] = "application/json"
        request = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        start = time.perf_counter()
        try:
            with self.opener.open(request, timeout=30) as response:
                status, raw, head = response.status, response.read(), response.headers
        except urllib.error.HTTPError as exc:
            status, raw, head = exc.code, exc.read(), exc.headers
        took = time.perf_counter() - start
        if took > self.slowest[1]:
            self.slowest = (path, took)
        cookie = head.get("Set-Cookie")
        if cookie:
            value = cookie.split(";", 1)[0]
            self.cookie = None if value.endswith("=") else value
        return status, raw, head

    def json(self, path, **kwargs):
        status, raw, _ = self.call(path, **kwargs)
        return status, json.loads(raw.decode("utf-8")) if raw else None

    def sign_in(self, username, password, expect=200):
        self.cookie = None
        status, body = self.json("/api/session", method="POST", body={"username": username, "password": password})
        _expect(status == expect, f"sign-in as fictional {username} returned {status}, expected {expect}")
        return body


def _expect(condition, message):
    if not condition:
        raise AssertionError(message)


# Fictional practice accounts from synthetic/organizations.json.
OPERATOR, ORG_ADMIN, RENTAL, ASSOCIATION = "operator", "org1.admin", "org1.rentals", "org1.association"
OTHER_ADMIN, OTHER_FIRM = "org2.admin", "org2.leasing"
ANALYST = "org1.analyst"


def table_layout_problems(css, script=""):
    """Rules that break table rows: a cell given its own display, or a column with no header."""
    problems = []
    for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", css, flags=re.S)):
        if not re.search(r"(^|;)\s*display\s*:", body):
            continue
        for selector in selectors.split(","):
            # The last part of the selector is the element the rule changes.
            target = re.split(r"[\s>+~]+", selector.strip())[-1]
            if re.match(r"(table|thead|tbody|tr|td|th)([.#:\[]|$)", target):
                problems.append(f"CSS changes how a table part is laid out: {selector.strip()} {{{body.strip()}}}")
    # Header lists: table([...], rows) or [...].map(t => h("th", ...)).
    headers = re.findall(r'table\(\s*(\[[^\[\]]*\])|(\[[^\[\]]*\])\.map\(\w+\s*=>\s*h\("th"', script)
    if any('""' in a + b for a, b in headers):
        problems.append("a table has a column with an empty header")
    return problems


def public_checks(client):
    """Checks that need no account; safe against any running server."""

    def health():
        status, body = client.json("/api/health")
        _expect(status == 200 and body["status"] == "ok" and body["fictional"], f"health returned {status}")
        return "server healthy"

    def page():
        status, body, head = client.call("/")
        _expect(status == 200 and b"ThroughLine" in body, f"home page returned {status}")
        _expect("default-src 'self'" in head.get("Content-Security-Policy", ""), "missing content security policy")
        status, script, head = client.call("/static/app.js")
        _expect(status == 200 and "javascript" in head.get("Content-Type", ""), f"app.js returned {status}")
        status, css, _ = client.call("/static/app.css")
        _expect(status == 200, f"app.css returned {status}")
        status, second, _ = client.call("/static/engage.js")
        _expect(status == 200, f"engage.js returned {status}")
        problems = table_layout_problems(css.decode(), (script + second).decode())
        _expect(not problems, "; ".join(problems))
        return "dashboard page, script and styles served with security headers; tables keep aligned rows and named columns"

    def signed_out():
        client.cookie = None
        for path in ("/api/me", "/api/snapshot", "/api/review?scope=R01", "/api/admin/reports", "/api/org/members",
                     "/api/org/automation", "/api/alerts", "/api/alerts/detail?id=1", "/api/alerts/runs",
                     "/api/alerts/rules", "/api/admin/monitoring", "/api/verify?scope=R01&view=review",
                     "/api/engagements", "/api/engagements/detail?engagement=ENG-101", "/api/incidents", "/api/methods",
                     "/api/packages", "/api/learning-center/overview", "/api/admin/system-management",
                     "/api/policies/charter", "/api/knowledge"):
            status, _, _ = client.call(path)
            _expect(status == 401, f"{path} without sign-in returned {status}, expected 401")
        status, _, _ = client.call("/api/session", method="POST", body={"username": "x", "password": "y"}, marker=False)
        _expect(status == 403, f"sign-in without the X-ThroughLine header returned {status}, expected 403")
        status, _, _ = client.call("/api/session", method="POST", body={"username": "x", "password": "y"},
                                   headers={"Origin": "https://attacker.example"})
        _expect(status == 403, f"cross-origin POST returned {status}, expected 403")
        status, _, _ = client.call("/api/health", headers={"Host": "attacker.example"})
        _expect(status == 421, f"foreign Host header returned {status}, expected 421")
        for path in ("/static/../throughline/config.py", "/static/server.py", "/api/nothing"):
            status, _, _ = client.call(path)
            _expect(status == 404, f"{path} returned {status}, expected 404")
        return "data, Phase 5 and admin routes need sign-in; cross-origin, cross-site, other hosts and stray paths refused"

    return [("Server: health", health), ("Server: dashboard page", page), ("Server: signed-out requests", signed_out)]


def account_checks(client, logins, restart=None):
    """Role, password, two-step and isolation checks. Needs the private server's practice passwords."""
    from . import accounts as acct  # local import keeps this module light for the CLI

    def sign(name, expect=200):
        return client.sign_in(name, logins[name], expect)

    def org_admin():
        me = sign(ORG_ADMIN)
        _expect(me["scopes"] == ["R01", "R02", "A01", "C01", "M01-U", "M01-A"], f"org admin scopes {me['scopes']}")
        status, body = client.json("/api/review?scope=R01")
        _expect(status == 200 and body["rows"], f"review returned {status}")
        first = body["rows"][0]
        wrong = {k: (first.get(k), v) for k, v in R01_LAST_WEEK.items() if first.get(k) != v}
        _expect(not wrong, f"R01 final routine week differs from the hand check (got, expected): {wrong}")
        status, body = client.json("/api/maintenance?scope=R01&urgency=routine&stage=first_visit")
        last = body["weeks"][-1]["interval"] if status == 200 and body["weeks"] else None
        _expect(last and last["median_hours"] == 37.93 and last["known"] == 11,
                f"maintenance chart data for R01 differs: {last}")
        return "org admin sees all 6 scopes; R01 final week 11 closed, 6 open, 1 canceled, median 37.93 h"

    def reconciles():
        sign(ORG_ADMIN)
        status, body = client.json("/api/snapshot")
        _expect(status == 200, f"snapshot returned {status}")
        bad = [r["week"] + " " + r["scope"] for r in body["weekly"]
               if r["closed"] + r["open"] + r["canceled"] != r["requests"]]
        _expect(not bad, f"weekly rows where new is not closed + open + canceled: {bad[:5]}")
        _expect(len(body["monthly"]) == 30, f"expected 30 property months, got {len(body['monthly'])}")
        return f"{len(body['weekly'])} weekly rows reconcile; 30 property months"

    def automation_access():
        # These live probes share the real report folder. Never start a job here.
        path = "/api/org/automation"
        me = sign(ORG_ADMIN)
        status, data = client.json(path)
        _expect(me.get("can_run_automation") and status == 200 and
                [s["key"] for s in data["steps"]] == ["backtest", "inputs", "load", "build", "verify", "save"],
                "fictional firm's admin cannot inspect the reporting workflow")
        _expect(all(r["status"] in ("running", "success", "failed", "incomplete") for r in data["runs"]),
                "unexpected reporting run status")
        for name in (RENTAL, OTHER_ADMIN, OTHER_FIRM, OPERATOR):
            me = sign(name)
            status, data = client.json(path)
            _expect(not me.get("can_run_automation") and status == 403 and "runs" not in data,
                    f"{name} should not have reporting workflow access")
        return "reporting progress and history are restricted to the fictional firm's admin"

    def alert_access():
        # Phase 2, read-only: the live alert history is never changed and no monitoring run is started here.
        me = sign(ORG_ADMIN)
        status, data = client.json("/api/alerts?status=all")
        _expect(me.get("can_view_alerts") and me.get("can_manage_alerts") and status == 200,
                f"org admin cannot read alerts ({status})")
        everyone = {a["id"]: a["scope"] for a in data["alerts"]}
        for name, allowed in ((RENTAL, {"R01", "R02"}), (ASSOCIATION, {"A01"})):
            me = sign(name)
            status, mine = client.json("/api/alerts?status=all")
            _expect(status == 200 and not me.get("can_manage_alerts"), f"{name} alert list returned {status}")
            seen = {a["scope"] for a in mine["alerts"]}
            _expect(seen <= allowed, f"{name} saw alerts for {sorted(seen - allowed)}")
            hidden = next((i for i, scope in everyone.items() if scope not in allowed), None)
            if hidden:
                status, _ = client.json(f"/api/alerts/detail?id={hidden}")
                _expect(status == 403, f"{name} opened an alert for another property ({status}, expected 403)")
            status, _ = client.json("/api/alerts/rules")
            _expect(status == 403, f"{name} read monitoring rules ({status}, expected 403)")
        for name in (OTHER_ADMIN, OTHER_FIRM):
            sign(name)
            status, theirs = client.json("/api/alerts?status=all")
            _expect(status == 200 and theirs["total"] == 0, f"{name} saw another organization's alerts")
            if everyone:
                status, _ = client.json(f"/api/alerts/detail?id={next(iter(everyone))}")
                _expect(status in (403, 404), f"{name} opened another organization's alert ({status})")
        sign(OPERATOR)
        status, _ = client.json("/api/alerts")
        _expect(status == 403, f"operator read business alerts ({status}, expected 403)")
        status, health = client.json("/api/admin/monitoring")
        text = json.dumps(health)
        _expect(status == 200 and not any(word in text for word in ("R01", "first-visit", "Sustained", "title")),
                "operator monitoring health is missing or shows business content")
        return (f"{len(everyone)} alerts: admin sees all, employees only their properties, the other firm none; "
                "operators see run health only")

    def verify_findings():
        sign(RENTAL)
        path = "/api/verify?scope=R01&view=weekly&period=2026-09-28"
        status, data = client.json(path)
        _expect(status == 200 and data.get("result") == "37.93 h median" and data.get("verified_at"),
                "missing or incorrect first-visit proof")
        for month, label, expected in (("07", "Collection", "Unknown"), ("08", "Survey response", "Withheld")):
            status, data = client.json(f"/api/verify?scope=R02&view=monthly&period=2026-{month}")
            _expect(status == 200 and any(r[0] == label and r[2] == expected for r in data["rows"]),
                    "missing or withheld input not explained")
        for name in (ASSOCIATION, OTHER_FIRM, OPERATOR):
            sign(name)
            _expect(client.json(path)[0] == 403, "verification did not enforce assigned scopes")
        return "weekly calculation, missing collection, withheld survey and three role refusals verified"

    def passwords():
        client.cookie = None
        status, body = client.json("/api/session", method="POST", body={"username": ASSOCIATION, "password": "wrong-password-1"})
        _expect(status == 401 and body["error"] == "incorrect username or password", f"wrong password returned {status}")
        status, unknown = client.json("/api/session", method="POST", body={"username": "nobody.here", "password": "x" * 12})
        _expect(status == 401 and unknown["error"] == body["error"], "unknown user and wrong password answer differently")
        for _ in range(acct.MAX_FAILURES):
            client.json("/api/session", method="POST", body={"username": OTHER_ADMIN, "password": "not-the-password"})
        status, _ = client.json("/api/session", method="POST", body={"username": OTHER_ADMIN, "password": logins[OTHER_ADMIN]})
        _expect(status == 429, f"after {acct.MAX_FAILURES} failures the right password returned {status}, expected 429 (locked)")
        return f"wrong passwords refused alike; account locks after {acct.MAX_FAILURES} failures"

    def new_employee():
        sign(ORG_ADMIN)
        status, made = client.json("/api/org/members", method="POST", body={"username": "org1.autotest", "name": "Auto-test hire"})
        _expect(status == 200 and made["temporary_password"], f"adding an employee returned {status}")
        status, _ = client.json("/api/org/members", method="POST", body={"username": "org1.autotest", "name": "Again"})
        _expect(status == 409, f"duplicate username returned {status}, expected 409")
        status, _ = client.json("/api/org/members", method="PUT", body={"user": made["user"]["id"], "scopes": ["A01"]})
        _expect(status == 200, f"assigning A01 returned {status}")
        me = client.sign_in("org1.autotest", made["temporary_password"])
        _expect(me["must_change"], "new employee was not asked to change the temporary password")
        status, _ = client.json("/api/snapshot")
        _expect(status == 403, f"before changing the temporary password, data returned {status}, expected 403")
        status, body = client.json("/api/account/password", method="POST",
                                   body={"current": made["temporary_password"], "new": "short"})
        _expect(status == 400, f"a weak new password returned {status}, expected 400")
        new = "Auto-test hire " + made["temporary_password"][:6]
        status, me = client.json("/api/account/password", method="POST",
                                 body={"current": made["temporary_password"], "new": new})
        _expect(status == 200 and not me["must_change"] and me["scopes"] == ["A01"], f"password change returned {status}; must_change={me.get('must_change')}, scopes={me.get('scopes')}")
        logins["org1.autotest"] = new
        sign(ORG_ADMIN)
        status, _ = client.json("/api/org/members/disable", method="POST", body={"user": made["user"]["id"], "disabled": True})
        _expect(status == 200, f"disabling returned {status}")
        status, _ = client.json("/api/session", method="POST", body={"username": "org1.autotest", "password": new})
        _expect(status == 403, f"a disabled employee signed in with status {status}")
        return "admin adds an employee; temporary password must change first; weak password refused; disable blocks sign-in"

    def two_step():
        me = sign(RENTAL)
        status, setup = client.json("/api/account/two-step/start", method="POST")
        _expect(status == 200 and setup["secret"], f"two-step setup returned {status}")
        step = acct.current_step()
        status, _ = client.json("/api/account/two-step/confirm", method="POST", body={"code": "000000" if acct.totp(setup["secret"], step) != "000000" else "111111"})
        _expect(status == 401, f"a wrong confirmation code returned {status}")
        first = acct.totp(setup["secret"], step)
        status, me = client.json("/api/account/two-step/confirm", method="POST", body={"code": first})
        _expect(status == 200 and me["two_step"], f"confirming two-step returned {status}")
        client.json("/api/session", method="DELETE")
        status, pending = client.json("/api/session", method="POST", body={"username": RENTAL, "password": logins[RENTAL]})
        _expect(status == 200 and pending.get("two_step") and "id" not in pending, "a password alone signed in without the second step")
        status, _ = client.json("/api/me")
        _expect(status == 401, "a session exists before the code was entered")
        status, _ = client.json("/api/session/code", method="POST", body={"challenge": pending["challenge"], "code": first})
        _expect(status == 401, f"reusing a code returned {status}, expected 401")
        status, me = client.json("/api/session/code", method="POST",
                                 body={"challenge": pending["challenge"], "code": acct.totp(setup["secret"], step + 1)})
        _expect(status == 200 and me["username"] == RENTAL, f"a fresh code returned {status}")
        status, me = client.json("/api/account/two-step/stop", method="POST", body={"password": logins[RENTAL]})
        _expect(status == 200 and not me["two_step"], f"turning two-step off returned {status}")
        return "two-step: wrong and reused codes refused; password alone does not sign in"

    def employee_scope():
        me = sign(ASSOCIATION)
        _expect(me["scopes"] == ["A01"], f"association employee scopes {me['scopes']}")
        status, _ = client.json("/api/review?scope=R01")
        _expect(status == 403, f"employee reading an unassigned property returned {status}, expected 403")
        status, body = client.json("/api/snapshot")
        leaked = sorted({r["scope"] for name in ("weekly", "intervals", "monthly", "periods", "scopes")
                         for r in body[name]} - {"A01"})
        _expect(status == 200 and not leaked, f"snapshot leaked other scopes to an employee: {leaked}")
        for path in ("/api/admin/reports", "/api/org/members", "/api/admin/organizations"):
            status, _ = client.json(path)
            _expect(status == 403, f"employee opening {path} returned {status}, expected 403")
        return "employee sees only assigned A01; admin areas refused"

    def other_firm():
        me = sign(OTHER_FIRM)
        _expect(me["scopes"] == [], f"another firm's employee sees {me['scopes']}")
        status, body = client.json("/api/snapshot")
        _expect(status == 200 and not body["weekly"] and not body["monthly"], "another firm received this firm's rows")
        status, _ = client.json("/api/review?scope=R01")
        _expect(status == 404, f"another firm reading R01 returned {status}, expected 404 (not in their organization)")
        sign(ORG_ADMIN)
        status, body = client.json("/api/org/members")
        ids = {m["username"] for m in body["members"]}
        _expect(OTHER_FIRM not in ids and OTHER_ADMIN not in ids, "member list shows another organization's users")
        return "another organization, its own database file and the same scope code: nothing shared"

    def persistence():
        sign(ORG_ADMIN)
        status, body = client.json("/api/org/members")
        rental = next(m for m in body["members"] if m["username"] == RENTAL)
        status, _ = client.json("/api/org/members", method="PUT", body={"user": rental["id"], "scopes": ["R01"]})
        _expect(status == 200, f"assignment returned {status}")
        if restart:
            restart()
        me = sign(RENTAL)
        _expect(me["scopes"] == ["R01"], f"assignment lost after restart: {me['scopes']}")
        status, _ = client.json("/api/review?scope=R02")
        _expect(status == 403, f"removed property still readable: {status}")
        sign(ORG_ADMIN)
        client.json("/api/org/members", method="PUT", body={"user": rental["id"], "scopes": rental["scopes"]})
        return "assignments are saved and still enforced after a server restart" if restart else "assignments saved"

    def operator():
        me = sign(OPERATOR)
        _expect(me["can_run_autotests"] and me["scopes"] == [], f"operator profile: can_run_autotests={me.get('can_run_autotests')}, scopes={me.get('scopes')}")
        status, body = client.json("/api/admin/reports")
        _expect(status == 200 and "reports" in body, f"operator reports returned {status}")
        status, body = client.json("/api/snapshot")
        _expect(not body["weekly"], "operator account received client property rows")
        status, made = client.json("/api/admin/organizations", method="POST", body={
            "id": "ORG-AUTO", "name": "Auto-test Firm", "firm": "AUTO-FIRM", "admin_username": "auto.admin",
            "admin_name": "Auto admin"})
        _expect(status == 200 and made["temporary_password"], f"creating an organization returned {status}")
        status, log = client.json("/api/admin/audit")
        _expect(status == 200, f"audit trail returned {status}")
        named = [e for e in log["audit"] if e["action"] == "signed_in"]
        _expect(named and all(e["actor_name"] for e in named), "audit trail shows ids instead of usernames")
        status, up = client.json("/api/admin/uptime")
        _expect(status == 200 and "events" in up and up["this_server"]["code"], f"uptime panel returned {status}")
        sign(ORG_ADMIN)
        for path in ("/api/admin/reports", "/api/admin/uptime"):
            status, _ = client.json(path)
            _expect(status == 403, f"client org admin reading {path} returned {status}, expected 403")
        return "operator creates organizations and reads reports, uptime and the audit trail; sees no client rows"

    def history():
        sign(ORG_ADMIN)
        status, body = client.json("/api/cutoffs")
        _expect(status == 200, f"cutoffs returned {status}")
        if not body["history"]:
            return "skipped: no history loaded (run prepare, then ingest)"
        day = body["history"][0]
        status, dated = client.json(f"/api/review?scope=R01&as_of={day}")
        _expect(status == 200 and dated["stop_exclusive"][:10] == day, f"dated review returned {status}")
        return f"{len(body['history'])} historical cutoffs; earliest review rebuilt"

    def rejects_bad_input():
        sign(ORG_ADMIN)
        for path, expected in (("/api/review?scope=ZZZ", 404), ("/api/review?scope=R01&as_of=1999-01-01", 400),
                               ("/api/review?scope=C01", 400), ("/api/monthly?scope=A01", 400)):
            status, _, _ = client.call(path)
            _expect(status == expected, f"{path} returned {status}, expected {expected}")
        return "unknown property, cutoff and wrong kind of property are refused"

    def offered_properties_open():
        # Every property the page offers on a tab must open on that tab, for every role.
        # Regression: A01 was offered on Property measures but has no monthly totals.
        opened = 0
        for name in (ORG_ADMIN, RENTAL, ASSOCIATION, "org1.commercial"):
            sign(name)
            status, body = client.json("/api/scopes")
            _expect(status == 200, f"scopes for {name} returned {status}")
            for s in body["scopes"]:
                for flag, path in (("maintenance", "/api/maintenance?scope="), ("monthly", "/api/monthly?scope=")):
                    status, answer = client.json(path + s["scope"])
                    expected = 200 if s[flag] else 400
                    _expect(status == expected, f"{name}: {path}{s['scope']} returned {status}, expected {expected} "
                                                f"({flag} offered: {s[flag]}): {answer}")
                    opened += status == 200
        return f"{opened} offered property views open; properties without data are not offered"

    def gateway():
        # Phase 3.5: the read-only capability gateway acts only as the signed-in person; a request cannot
        # claim another identity (deliberately broken case), and an employee cannot read Runs through it.
        from . import capabilities as cap
        sign(ORG_ADMIN)
        g = cap.Gateway(client.json)
        found = g.call(cap.request("get_reporting_history"))
        _expect(found["status"] == "successful", f"gateway history returned {found['status']}: {found['errors']}")
        forged = g.call(dict(cap.request("list_alerts"), role="operator_admin"))
        _expect(forged["status"] == "unauthorized", f"a request claiming a role returned {forged['status']}")
        sign(RENTAL)
        runs = cap.Gateway(client.json).call(cap.request("get_run_status"))
        _expect(runs["status"] == "unauthorized", f"an employee reading Runs through the gateway got {runs['status']}")
        return "gateway reads as the signed-in person; a claimed role and an employee's Runs request are refused"

    def report_access():
        # Phase 4: management reports belong to the organization's admin and analysts. Read-only here, so the
        # check never writes a report into the workspace people use. Broken cases: an analyst generating,
        # an employee, an operator and another organization are all refused.
        me = sign(ANALYST)
        _expect(me["role"] == "analyst" and me["can_view_reports"] and not me["can_view_runs"],
                f"analyst flags {me}")
        status, body = client.json("/api/reports")
        _expect(status == 200 and body["can_review"] and not body["can_generate"], f"analyst report list {status}")
        status, _ = client.json("/api/reports", method="POST", body={"cutoff": "2026-10-05"})
        _expect(status == 403, f"an analyst generating a draft returned {status}")
        for name in (RENTAL, OPERATOR, OTHER_FIRM):
            sign(name)
            status, _ = client.json("/api/reports")
            _expect(status in (403, 409), f"{name} reading management reports returned {status}")
        sign(ORG_ADMIN)
        status, body = client.json("/api/reports")
        _expect(status == 200 and body["can_generate"] and not body["can_review"], f"admin report list {status}")
        return f"admin prepares, analyst reviews; employee, operator and other firm refused; {len(body['reports'])} saved"

    def system_management_and_tcle():
        sign(OPERATOR)
        status, sys_mgmt = client.json("/api/admin/system-management")
        _expect(status == 200 and sys_mgmt.get("client_data_free") and sys_mgmt["config_registry"]["valid"],
                f"system management returned {status}")
        _expect(not sys_mgmt["manual_mode"]["ai_enabled"] and not sys_mgmt["manual_mode"]["mcp_enabled"],
                "AI/MCP must stay disabled by default")
        status, lc = client.json("/api/learning-center/overview")
        _expect(status == 200 and lc.get("client_data_free_system_view") and lc["scorecard_catalog"]["activated_kpis"] == 0,
                f"operator learning center returned {status}")
        status, _ = client.json("/api/learning-center/overview?engagement=ENG-101")
        _expect(status == 403, f"operator engagement drill-down returned {status}, expected 403")
        return "System Management Center & Learning Center verified client-data-free; AI/MCP manual fallback active"

    def sign_out():
        sign(ASSOCIATION)
        client.json("/api/session", method="DELETE")
        status, _ = client.json("/api/me")
        _expect(status == 401, f"after sign-out /api/me returned {status}")
        return "sign-out ends the session"

    return [("Server: org admin and R01 known answer", org_admin), ("Server: weekly and monthly totals", reconciles),
            ("Server: automation access", automation_access), ("Server: alert access", alert_access),
            ("Server: Verify this finding and privacy", verify_findings),
            ("Server: passwords and lockout", passwords), ("Server: new employee and password change", new_employee),
            ("Server: two-step sign-in", two_step), ("Server: employee sees assigned properties only", employee_scope),
            ("Server: organizations are isolated", other_firm), ("Server: saved assignments survive restart", persistence),
            ("Server: operator tools", operator), ("Server: historical cutoffs", history),
            ("Server: refuses bad requests", rejects_bad_input),
            ("Server: every offered property opens", offered_properties_open),
            ("Server: capability gateway acts as the signed-in person", gateway),
            ("Server: management reports by role", report_access),
            ("Server: System Management Center & Phase 5 TCLE", system_management_and_tcle),
            ("Server: sign-out", sign_out)]


def server_checks(client, logins=None, restart=None):
    checks = public_checks(client)
    if logins:
        checks += account_checks(client, logins, restart)

    def speed():
        path, took = client.slowest
        _expect(took < SLOW_SECONDS, f"{path} took {took:.2f} s (limit {SLOW_SECONDS} s)")
        return f"slowest request {took:.2f} s"
    return checks + [("Server: response time", speed)]


class PrivateServer:
    """A throw-away server on a free port with its own practice accounts, so a run
    never changes the accounts of the server people are using."""

    def __init__(self, settings):
        from dataclasses import replace
        from tempfile import TemporaryDirectory
        from . import accounts, config, server
        self._temp = TemporaryDirectory(prefix="ThroughLine auto-test ")
        self.settings = replace(settings, port=0, accounts=Path(self._temp.name) / "accounts.sqlite")
        directory = json.loads(settings.directory.read_text(encoding="utf-8"))
        store = accounts.Store(self.settings.accounts)
        seeded = store.seed(directory, config.DATA_FOLDERS, must_change=False)
        self.logins = {username: password for _, username, _, password in seeded}
        self._server = None
        self.start()

    def start(self):
        from . import server
        self._server, _ = server.background(self.settings)
        if hasattr(self, "url"):
            return
        self.url = self._server.url

    def restart(self):
        """Stop and start on the same port and accounts file; memory (sessions) is lost, saved data is not."""
        from dataclasses import replace
        port = self._server.server_address[1]
        self.stop()
        self.settings = replace(self.settings, port=port)
        self.start()

    def stop(self):
        if self._server:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

    def close(self):
        self.stop()
        self._temp.cleanup()


def _git():
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                             text=True, timeout=10).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True,
                                    text=True, timeout=10).stdout.strip())
        return {"commit": sha or None, "uncommitted_changes": dirty}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "uncommitted_changes": None}


def backtest_gate_check():
    """The standing automation rule, live: three backtests pass, and a broken delivery blocks the run.

    Uses a disposable folder, never the real data, and runs the real workflow code.
    """
    from tempfile import TemporaryDirectory
    from . import automation, delivery, history

    def run():
        with TemporaryDirectory(prefix="throughline-autotest-") as temp:
            folder = Path(temp)
            delivery.prepare(folder / "inbox")
            done = automation.run(folder, "Auto-test")
            passed = [b["scenario"] for b in done["backtests"] if b["status"] == "pass"]
            if done["status"] != "success" or passed != ["scratch", "saved", "repeat"]:
                return "fail", "a clean run did not pass all three backtests", json.dumps(done, indent=1)[:3000]
            reports = {p: p.read_bytes() for p in (folder / "history").rglob("*") if p.is_file()}
            archive = (folder / history.DB).read_bytes()
            # Deliberately broken: an accepted delivery is edited after it was loaded.
            changed = folder / "inbox" / "2026-09-28" / "requests.csv"
            changed.write_bytes(changed.read_bytes().replace(b"W0001", b"W9999", 1))
            blocked = automation.run(folder, "Auto-test")
            after = {p: p.read_bytes() for p in (folder / "history").rglob("*") if p.is_file()}
            if (blocked["status"] == "success" or blocked["step"] != "backtest" or blocked["added"]
                    or "did not run" not in blocked["message"]):
                return "fail", "an edited delivery was not stopped by the backtests", json.dumps(blocked, indent=1)[:3000]
            if after != reports or (folder / history.DB).read_bytes() != archive:
                return "fail", "a blocked run changed the history or reports", ""
            return "pass", (f"3 of 3 backtests passed before the live run "
                            f"({sum(b['duration_ms'] for b in done['backtests']) / 1000:.1f} s); an edited delivery "
                            f"was stopped by backtest {blocked['backtests'][-1]['attempt']} with the real files untouched"), ""
    return ("Automation: three backtests before every run",
            "python3 -m unittest discover -s tests -p 'test_automation.py'", run)


def monitoring_check(settings):
    """Phase 2, live: reporting hands over to KPI monitoring, the worked answers appear once, an
    acknowledgment survives a server restart, access is enforced and a broken report stops the run.

    Uses a disposable folder and a private server; the workspace people use is never touched.
    """
    from dataclasses import replace
    from tempfile import TemporaryDirectory
    from . import alerts, automation, delivery, pipeline

    def run():
        with TemporaryDirectory(prefix="throughline-autotest-monitoring-") as temp:
            folder = Path(temp) / "org"
            pipeline.demo(folder)
            delivery.prepare(folder / "inbox")
            done = automation.run(folder, "Auto-test", monitor=True)
            watch = done.get("monitoring") or {}
            if done["status"] != "success" or watch.get("status") != "success" or len(watch.get("backtests", [])) != 3:
                return "fail", "a successful reporting run did not hand over to monitoring with 3 passed backtests", \
                    json.dumps({"reporting": done.get("message"), "monitoring": watch.get("message")})
            found = {a["key"]: a for a in alerts.overview(folder, ["R01", "R02", "A01", "C01", "M01-U", "M01-A"])["alerts"]}
            missing = [label for key, label in alerts.KNOWN.items() if key not in found and "no_action" not in key]
            if missing:
                return "fail", "worked answers missing from the alert list", "; ".join(missing)
            again = alerts.run(folder, "Auto-test")
            if again["status"] != "success" or again["new_alerts"] or again["evidence"]:
                return "fail", "repeating monitoring added alerts or evidence", again["message"]
            server = PrivateServer(replace(settings, data=folder, report_dir=Path(temp) / "issues",
                                           verify_on_start=False, autotest_minutes=0))
            try:
                admin, worker = Client(server.url), Client(server.url)
                admin.sign_in(ORG_ADMIN, server.logins[ORG_ADMIN])
                r01 = found["maintenance.first_visit|R01|repair|problem"]["id"]
                a01 = found["maintenance.first_visit|A01|common repair|withheld"]["id"]
                status, _ = admin.json("/api/alerts/status", method="POST",
                                       body={"id": r01, "status": "acknowledged", "note": "Auto-test"})
                if status != 200:
                    return "fail", f"the admin could not acknowledge an alert ({status})", ""
                worker.sign_in(RENTAL, server.logins[RENTAL])
                blocked = [worker.json(f"/api/alerts/detail?id={a01}")[0],
                           worker.json("/api/alerts/status", method="POST", body={"id": r01, "status": "resolved"})[0]]
                if blocked != [403, 403]:
                    return "fail", f"an employee reached a restricted alert or action ({blocked})", ""
                server.restart()
                admin.sign_in(ORG_ADMIN, server.logins[ORG_ADMIN])
                kept = admin.json(f"/api/alerts/detail?id={r01}")[1]["alert"]["status"]
                if kept != "acknowledged":
                    return "fail", f"an acknowledged alert came back as {kept} after a restart", ""
                checks = admin.json("/api/alerts")[1]["checks"]
                for check in checks:
                    query = urllib.parse.urlencode({"view": "check", "scope": check["scope"], "as_of": check["cutoff"],
                                                    "settings": check["settings"], "key": check["key"]})
                    status, proof = admin.json("/api/verify?" + query)
                    if status != 200 or not proof.get("replayed") or proof["status"] != check["kind"]:
                        return "fail", "a saved check did not replay with its recorded settings", ""
                if len(checks) != 36:
                    return "fail", "expected 36 latest checks in the practice exercise", ""
                path = "/api/verify?scope=R01&view=review&as_of=2026-09-28"
                report = folder / "history" / "2026-09-28" / "metrics.json"
                if admin.json(path)[0] != 200:
                    return "fail", "the earlier comparison could not be verified", ""
                before = (folder / alerts.ALERTS).read_bytes()
                data = json.loads(report.read_text(encoding="utf-8"))
                data["weekly"][0]["requests"] += 1
                report.write_text(json.dumps(data), encoding="utf-8")
                if admin.json(path)[0] != 409:
                    return "fail", "an edited report was still served from the cache", ""
            finally:
                server.close()
            broken = alerts.run(folder, "Auto-test")
            if broken["status"] == "success" or broken["step"] != "backtest" or (folder / alerts.ALERTS).read_bytes() != before:
                return "fail", "a broken verified report was not stopped by the monitoring backtests", broken["message"]
            return "pass", (f"{watch['new_alerts']} alerts with the worked answers after 3 of 3 backtests "
                            f"({watch['backtest_ms'] / 1000:.1f} s); a repeat added none; an acknowledgment survived a "
                             "restart; 36 checks replayed; an employee was refused another property; a broken report stopped the run with "
                            "the alert history untouched"), ""
    return ("Monitoring: worked answers, access, restart and a broken report",
            "python3 -m unittest discover -s tests -p 'test_monitoring.py'", run)


def intake_run_check(settings):
    """Phase 3, live: messy exports through the whole pipeline give the worked answers, a repeat adds
    nothing, a missing column is held with nothing loaded, a second run is refused and the Runs tab
    is limited to the organization's admin. Disposable folder and private server only."""
    from contextlib import closing
    from dataclasses import replace
    from tempfile import TemporaryDirectory
    from . import alerts, history, messy, orchestrator, pipeline, policies

    def snapshot(folder):
        return {"reports": {p.relative_to(folder): p.read_bytes() for p in (folder / "history").rglob("*") if p.is_file()},
                "archive": (folder / history.DB).read_bytes(), "alerts": (folder / alerts.ALERTS).read_bytes()}

    def run():
        with TemporaryDirectory(prefix="throughline-autotest-runs-") as temp:
            folder, issues = Path(temp) / "org", Path(temp) / "issues"
            pipeline.demo(folder)
            messy.prepare(folder / "intake" / "incoming")
            first = orchestrator.run(folder, "FICTIONAL", "Auto-test", report_dir=issues)
            if first["status"] != "success" or first["new_alerts"] != 6:
                return "fail", "three messy deliveries did not give the worked answers", first["message"]
            before = snapshot(folder)
            messy.prepare(folder / "intake" / "incoming", replace=True)
            again = orchestrator.run(folder, "FICTIONAL", "Auto-test", report_dir=issues)
            if again["status"] != "success" or again["new_alerts"] or snapshot(folder) != before:
                return "fail", "re-running the same deliveries changed reports or alerts", again["message"]
            # Deliberately broken: a required column renamed in a new export.
            broken = folder / "intake" / "incoming" / "renamed column"
            broken.mkdir()
            for name, data in messy.files("2026-09-21").items():
                if name.startswith("fixdesk"):
                    data = data.replace(b",Priority,", b",Urgency,")
                (broken / name).write_bytes(data)
            restricted = broken.parent / "restricted"
            restricted.mkdir()
            for name, data in messy.files("2026-09-21").items():
                (restricted / name).write_bytes(data.replace(b"Rent received", b"Rent received;Credit Card Number"))
            held = orchestrator.run(folder, "FICTIONAL", "Auto-test", report_dir=issues)
            reasons = [p["code"] for d in orchestrator.summary(folder)["deliveries"] for p in d["problems"]]
            if held["status"] != "held" or "missing_column" not in reasons or snapshot(folder) != before:
                return "fail", "a missing required column was not held with nothing loaded", held["message"]
            with closing(orchestrator.claim(folder)):
                try:
                    orchestrator.run(folder, "FICTIONAL", "Auto-test")
                    return "fail", "a second run for the same organization was not refused", ""
                except orchestrator.Busy:
                    pass
            server = PrivateServer(replace(settings, data=folder, report_dir=issues, verify_on_start=False, autotest_minutes=0))
            try:
                admin, worker, operator = Client(server.url), Client(server.url), Client(server.url)
                admin.sign_in(ORG_ADMIN, server.logins[ORG_ADMIN])
                status, runs = admin.json("/api/runs")
                if status != 200 or len(runs["runs"]) != 3 or not runs["runs"][2]["links"]["reports"]:
                    return "fail", f"the admin's Runs tab did not list the runs and their reports ({status})", ""
                text = json.dumps(runs)
                if "CP-PRIV-001" not in text or "Credit Card Number" in text:
                    return "fail", "TL-GOV-006 did not return a sanitized refusal", ""
                score = policies.score_risk([9, 10, 11, 8], adverse="down", bands=policies.FICTIONAL_BANDS)
                if (score["sigma"], score["z"], score["band"]) != (1, -2, "Red"):
                    return "fail", "TL-GOV-006 did not reproduce the prior-window score", ""
                worker.sign_in(RENTAL, server.logins[RENTAL])
                if [worker.json("/api/runs")[0], worker.json("/api/runs", method="POST")[0]] != [403, 403]:
                    return "fail", "an employee reached the Runs tab", ""
                worker.sign_in("org2.admin", server.logins["org2.admin"])
                status, other = worker.json("/api/runs")
                if status != 200 or other["runs"] or other["can_run"]:
                    return "fail", "another organization's admin saw this organization's runs", ""
                operator.sign_in(OPERATOR, server.logins[OPERATOR])
                status, health = operator.json("/api/admin/runs")
                text = json.dumps(health)
                if status != 200 or "renamed column" in text or "Priority" in text or "2026-09-21" in text \
                        or operator.json("/api/runs")[0] != 403:
                    return "fail", "the operator's run health showed delivery details", ""
            finally:
                server.close()
            return "pass", (f"3 messy deliveries gave the worked answers ({first['new_alerts']} alerts, "
                            f"{first['duration_ms'] / 1000:.1f} s); a repeat added nothing; a renamed column was held with "
                            "nothing loaded; TL-GOV-006 blocked a payment column and matched −2σ; "
                            "a second run was refused; only the firm's admin saw its runs"), ""
    return ("Intake and runs: messy exports, held delivery, repeat, one run at a time",
            "python3 -m unittest tests.test_intake tests.test_orchestrator", run)


def engagement_check(settings):
    """Phase 4.5, live: two fictional services clients from exports to an outcome check, one consultant kept out of
    the other's engagement, access that ends when revoked, and a mismatched export held whole. Disposable only."""
    from dataclasses import replace
    from tempfile import TemporaryDirectory
    from . import accounts, config, engagements, orchestrator, services, services_sample

    def run():
        with TemporaryDirectory(prefix="throughline-autotest-engagements-") as temp:
            root, issues = Path(temp) / "data", Path(temp) / "issues"
            root.mkdir()
            store = accounts.Store(root / "accounts.sqlite")
            store.seed(json.loads(settings.directory.read_text(encoding="utf-8")), config.DATA_FOLDERS, must_change=False)
            north = engagements.demo(store, root, report_dir=issues, log=lambda _: None)
            south = north.parent / "ENG-201"
            wrong = services.hand_check(north, "SVC-NORTH") + services.hand_check(south, "SVC-SOUTH")
            if wrong:
                return "fail", "a services client differs from the hand-worked answers", "; ".join(wrong)
            server = PrivateServer(replace(settings, data=root, report_dir=issues, verify_on_start=False, autotest_minutes=0))
            try:
                people = {n: Client(server.url) for n in ("advisory.partner", "advisory.consultant1", "advisory.consultant2", "org1.admin")}
                for name, client in people.items():
                    client.sign_in(name, server.logins[name])
                one, two = people["advisory.consultant1"], people["advisory.consultant2"]
                report = one.json("/api/reports?engagement=ENG-101")[1]["reports"][-1]
                page = "/api/reports/briefing?" + urllib.parse.urlencode({"engagement": "ENG-101", "id": report["id"], "version": 1})
                status, brief = one.json(page)
                if status != 200 or len(brief["charts"]) > 3 or not brief["decision"]:
                    return "fail", f"the one-page briefing did not open ({status})", ""
                checked = one.json("/api/engagements/outcomes?engagement=ENG-101")[1]["checks"][0]
                if (checked["actual"]["value"], checked["result"], checked["target"]["status"]) != (39.66, "Met", "Not met"):
                    return "fail", "the outcome check differs from the worked answer", json.dumps(checked["actual"])
                margin = next(a for a in one.json("/api/reports/detail?" + urllib.parse.urlencode(
                    {"engagement": "ENG-101", "id": report["id"], "version": 1}))[1]["assessments"] if a["measure"] == "gross_margin_pct")
                if (margin["direction"]["status"], margin["direction"]["margin"]) != ("No qualifying change", 5):
                    return "fail", "a 2.82-point fall in gross margin was not judged against the approved 5 points", json.dumps(margin)
                answer = {"engagement": "ENG-101", "id": report["id"], "version": 1, "recommendation": checked["recommendation"],
                          "record_version": 1, "decision": "accepted_with_suggestions", "note": "Auto-test (fictional)"}
                said = [people["advisory.partner"].json("/api/recommendations/decision", method="POST", body={**answer, "suggestions": s})[0]
                        for s in ("", "Start with one job (fictional).")]
                kept = one.json("/api/engagements/outcomes?engagement=ENG-101")[1]["checks"][0]["suggestions"]
                if said != [400, 200] or kept != "Start with one job (fictional).":
                    return "fail", f"'accepted with suggestions' did not keep the client's words ({said})", str(kept)
                scoped, asked = "/api/engagements/scope", {"engagement": "ENG-201", "text": "Auto-test: one more chart (fictional).",
                                                          "asked_by": "Studio owner (fictional)", "asked_on": "2026-07-14"}
                status, found = two.json(scoped + "/request", method="POST", body=asked)
                new = found["tracker"]["requests"][-1] if status == 200 else {"status": status}
                if new["status"] != "Not sorted yet":
                    return "fail", "a new client request was not left for a person to sort", json.dumps(new)
                status, found = two.json(scoped + "/sort", method="POST", body={
                    "engagement": "ENG-201", "request": new["id"], "kind": "extra", "reason": "Not on the kickoff page.", "line": "forecast"})
                if status != 200 or found["tracker"]["requests"][-1]["status"] != "Extra: not agreed yet":
                    return "fail", f"an extra request did not stay 'not agreed yet' ({status})", ""
                if found["tracker"]["requests"][-1]["match"]["covered_by"] != ["Margin review with outlook"]:
                    return "fail", "an extra request did not show the package that covers it", json.dumps(found["tracker"]["requests"][-1]["match"])
                two.json(scoped + "/hours", method="POST", body={"engagement": "ENG-201", "request": new["id"], "hours": 1.25, "note": None})
                firm = two.json("/api/packages")[1]["engagements"]
                if [(e["id"], e["scope"]["counts"]["hours"]) for e in firm] != [("ENG-201", 5.25)]:
                    return "fail", "hours on extra requests differ from the worked answer, or another engagement was shown", json.dumps(firm)[:300]
                goal = one.json(scoped + "?engagement=ENG-101")[1]["goals"][0]["records"]
                if (goal["now"]["value"], goal["target"]["value"], goal["gap"], goal["status"]) != (39.66, 40, 0.34, "Not met"):
                    return "fail", "the goal view differs from the worked answer", json.dumps(goal)
                blocked = [c.json(p)[0] for c in (two, people["org1.admin"]) for p in
                           ("/api/engagements/detail?engagement=ENG-101", page, "/api/engagements/outcomes?engagement=ENG-101",
                            scoped + "?engagement=ENG-101")]
                if set(blocked) - {403, 404}:
                    return "fail", f"someone without access reached an engagement ({blocked})", ""
                status, _ = people["advisory.partner"].json("/api/engagements/access", method="POST", body={
                    "engagement": "ENG-101", "user": "U-302", "action": "revoke", "reason": "Auto-test"})
                after = one.json(page)[0]
                if status != 200 or after != 401:
                    return "fail", f"revoking access did not end the consultant's session ({status}, {after})", ""
            finally:
                server.close()
            # Deliberately broken: one invoice no longer agrees with the P&L.
            org = store.user("U-301")["organization"]
            (Path(temp) / "broken").mkdir()
            broken = engagements.folder(Path(temp) / "broken", org, store.engagement("ORG-3", "ENG-201"), create=True)
            services_sample.prepare(broken / "intake" / "incoming", "SVC-SOUTH")
            jobs = next((broken / "intake" / "incoming").glob("*/projects-*.csv"))
            jobs.write_text(jobs.read_text(encoding="utf-8").replace("4571.42", "4571.43", 1), encoding="utf-8")
            held = orchestrator.run(broken, "SVC-SOUTH", "Auto-test", report_dir=issues)
            if held["status"] != "held" or services.cutoffs(broken):
                return "fail", "an export that disagrees with the P&L was not held whole", held["message"]
            return "pass", ("two services clients matched the hand-worked answers; briefing and outcome check opened; the "
                            "approved margin applied and the client's suggestions were kept; an extra request stayed "
                            "not agreed with the package that covers it and 5.25 hours; the goal view showed the 0.34-point gap; another "
                            "consultant and another organization were refused; revoking ended the session; a mismatched "
                            "invoice was held with nothing loaded"), ""
    return ("Engagements: worked answers, isolation, revocation and a mismatched export",
            "python3 -m unittest discover -s tests -p 'test_engagements.py'", run)


def release_check(settings):
    """Phase 3E, live: a deliberately failing pre-release check leaves the running server alone; a passing
    one restarts only the server the keep-alive started, now from the new release. Disposable folders only."""
    from dataclasses import replace
    from tempfile import TemporaryDirectory
    from . import keepalive, release

    def run():
        with TemporaryDirectory(prefix="throughline-autotest-release-") as temp:
            root = Path(temp)
            (root / "data").mkdir()
            local = replace(settings, host="127.0.0.1", port=free_port(), data=root / "data",
                            accounts=root / "accounts.sqlite", report_dir=root / "issues",
                            verify_on_start=False, autotest_minutes=0)
            ok = lambda: {"check": "stand-in", "status": "pass", "seconds": 0, "detail": ""}  # noqa: E731
            bad = lambda: {"check": "deliberately broken", "status": "fail", "seconds": 0, "detail": "1 failed"}  # noqa: E731
            release.run(local, checks=[ok], root=root / "releases")
            keeper = keepalive.Keeper(local, interval=0.2, backoff=(0, 0.2), start_seconds=60, probe_seconds=2,
                                      releases=root / "releases")
            try:
                if not keeper.check():
                    return "fail", "the keep-alive could not start the released server", keeper._log_tail()
                first = keeper.child.pid
                blocked = release.run(local, checks=[bad], root=root / "releases")
                keeper.check()
                if blocked["status"] != "fail" or keeper.child.pid != first or keeper.state != "up" \
                        or not Path(blocked["report"]).is_file():
                    return "fail", "a failed release check changed the running workspace or wrote no report", ""
                newer = release.run(local, checks=[ok], root=root / "releases")["release"]
                if not keeper.check() or keeper.child.pid == first or keeper.cwd.name != newer:
                    return "fail", "a passing release did not restart the keep-alive's own server", keeper._log_tail()
            finally:
                keeper.release()
            return "pass", ("a failed release check left the running server untouched and wrote a device-only report; "
                            "a passing one restarted the keep-alive's own server from the new release"), ""
    return ("Release: failed checks block the release; the old workspace keeps running",
            "python3 -m unittest tests.test_release", run)


def free_port():
    import socket
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def keepalive_check(settings):
    """The keep-alive, live: it starts a stopped server and reports a port that stops answering.

    Uses free ports and a disposable folder; the workspace people use is never touched.
    """
    import socket
    from dataclasses import replace
    from tempfile import TemporaryDirectory
    from . import keepalive

    def run():
        with TemporaryDirectory(prefix="throughline-keepalive-") as temp:
            root = Path(temp)
            (root / "data").mkdir()
            local = replace(settings, host="127.0.0.1", port=free_port(), data=root / "data",
                            accounts=root / "accounts.sqlite", report_dir=root / "issues",
                            verify_on_start=False, autotest_minutes=0)
            keeper = keepalive.Keeper(local, interval=0.2, backoff=(0, 0.2), start_seconds=60, probe_seconds=2,
                                      releases=root / "releases")
            hung = None
            try:
                if not keeper.check() or not keeper.child:
                    return "fail", "the keep-alive did not start a stopped server", keeper._log_tail()
                first = keeper.child.pid
                keeper.child.kill()
                keeper.child.wait(10)
                deadline = time.monotonic() + 20
                restarted = lambda: keeper.state == "up" and keeper._child_alive() and keeper.child.pid != first  # noqa: E731
                while time.monotonic() < deadline and not restarted():
                    keeper.check()
                    time.sleep(0.25)
                if not restarted():
                    return "fail", "the keep-alive did not restart a crashed server", keeper._log_tail()
                # Deliberately broken: a program holds a port and never answers.
                hung = socket.socket()
                hung.bind(("127.0.0.1", 0))
                hung.listen(8)
                watcher = keepalive.Keeper(replace(local, port=hung.getsockname()[1]), interval=0.2, releases=root / "releases",
                                           probe_seconds=0.3)
                states = []
                for _ in range(watcher.failures):
                    watcher.check()
                    states.append(watcher.state)
                events = [e["event"] for e in keepalive.read(local)["events"]]
                if states[-1] != "down" or "down" in states[:-1] or "port_busy" not in events or watcher.child:
                    return "fail", "a port that stopped answering was not reported after 3 checks", json.dumps(events)
                return "pass", ("started a stopped server, restarted it after a crash, and reported a port that "
                                f"stopped answering after {watcher.failures} failed checks without stopping its program"), ""
            finally:
                keeper.release()
                if hung:
                    hung.close()
    return ("Keep-alive: restarts the server and reports outages",
            "python3 -m unittest discover -s tests -p 'test_keepalive.py'", run)


def project_checks(settings):
    no_history = lambda: None if (settings.data / "history.sqlite").is_file() else (  # noqa: E731
        "no history loaded; run python3 -m throughline prepare, then ingest")
    return [
        command_check("Unit and acceptance tests", ["-m", "unittest", "discover", "-s", "tests"], timeout=1800),  # as in release.py: a laptop in Low Power Mode needs over 10 minutes
        command_check("Fictional batch matches a fresh run", ["-m", "throughline", "check"]),
        command_check("History and dated reports", ["-m", "throughline", "check-history"], skip=no_history),
        command_check("December hand-calculated example", ["scripts/pilot_example.py"]),
        command_check("Independent KPI and monitoring answers", ["-m", "throughline.validation"]),
        command_check("Recovery: reject damage, verify restore and retry", ["-m", "throughline.recovery"]),
        command_check("Backup: verified copy, damaged backup refused, restore", ["-m", "throughline.backup"]),
        command_check("Documentation links and shared facts", ["scripts/check_docs.py"]),
        command_check("Capability registry matches the code", ["-m", "throughline", "capabilities", "check"]),
        backtest_gate_check(),
        monitoring_check(settings),
        intake_run_check(settings),
        engagement_check(settings),
        release_check(settings),
        keepalive_check(settings),
    ]


def run(settings, url=None, checks=None, live=True, out=None):
    """Run the checks, write the report and return it. Never raises for a failed check."""
    started = datetime.now(timezone.utc)
    results = []
    for name, how, check in (project_checks(settings) if checks is None else checks):
        t = time.perf_counter()
        try:
            status, summary, detail = check()
        except subprocess.TimeoutExpired as exc:
            status, summary, detail = "fail", f"timed out after {exc.timeout} s", ""
        except Exception as exc:  # noqa: BLE001 - a crashed check is itself an issue to report
            status, summary, detail = "fail", f"{type(exc).__name__}: check stopped; reproduce locally", ""
        results.append({"name": name, "status": status, "seconds": round(time.perf_counter() - t, 2),
                        "summary": summary, "detail": detail, "reproduce": how})

    if live:
        private = None
        try:
            if url:
                client, logins, restart = Client(url), None, None
            else:
                private = PrivateServer(settings)
                client, logins, restart = Client(private.url), private.logins, private.restart
                url = private.url
            for name, check in server_checks(client, logins, restart):
                t = time.perf_counter()
                try:
                    summary = check()
                    status = "skip" if summary.startswith("skipped") else "pass"
                    detail = ""
                except AssertionError as exc:
                    status, summary, detail = "fail", str(exc), ""  # our own wording: never response bodies or passwords
                except Exception as exc:  # noqa: BLE001
                    status, summary, detail = "fail", f"{type(exc).__name__}: server check stopped", ""
                results.append({"name": name, "status": status, "seconds": round(time.perf_counter() - t, 2),
                                "summary": summary, "detail": detail,
                                "reproduce": "python3 -m throughline autotest" + (" --url " + url if not private else "")})
        except (OSError, ValueError) as exc:
            results.append({"name": "Server: start", "status": "fail", "seconds": 0, "summary": type(exc).__name__,
                            "detail": "", "reproduce": "python3 -m throughline serve"})
        finally:
            if private:
                private.close()

    finished = datetime.now(timezone.utc)
    issues = [r for r in results if r["status"] == "fail"]
    data = {
        "kind": "ThroughLine auto-test report", "fictional_data_only": True,
        "status": "fail" if issues else "pass",
        "started_at": started.isoformat(timespec="seconds"), "finished_at": finished.isoformat(timespec="seconds"),
        "duration_seconds": round((finished - started).total_seconds(), 1),
        "environment": {"python": platform.python_version(), "system": f"{platform.system()} {platform.release()}",
                        **_git()},
        "counts": {s: sum(r["status"] == s for r in results) for s in ("pass", "fail", "skip")},
        "checks": results,
        "issues": [{"check": r["name"], "summary": r["summary"], "detail": r["detail"], "reproduce": r["reproduce"]}
                   for r in issues],
    }
    write(data, out or settings.report_dir)
    return data


def markdown(data):
    mark = {"pass": "Pass", "fail": "**FAIL**", "skip": "Skipped"}
    lines = [
        "# ThroughLine auto-test report", "",
        f"**Result:** {'All checks passed' if data['status'] == 'pass' else str(len(data['issues'])) + ' issue(s) need attention'}"
        f" · {data['counts']['pass']} passed, {data['counts']['fail']} failed, {data['counts']['skip']} skipped", "",
        f"**Run:** {data['started_at']} to {data['finished_at']} UTC ({data['duration_seconds']} s) · "
        f"commit {data['environment']['commit'] or 'unknown'}"
        f"{' with uncommitted changes' if data['environment']['uncommitted_changes'] else ''} · "
        f"Python {data['environment']['python']} on {data['environment']['system']}", "",
        "Fictional data only. This report stays on this device.", "",
        "| Check | Result | Seconds | Summary |", "|---|---|---|---|",
    ]
    for r in data["checks"]:
        summary = r["summary"].replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {r['name']} | {mark[r['status']]} | {r['seconds']} | {summary} |")
    if data["issues"]:
        lines += ["", "## Issues for the admin team", ""]
        for i, issue in enumerate(data["issues"], 1):
            lines += [f"### {i}. {issue['check']}", "", issue["summary"], "", f"Reproduce: `{issue['reproduce']}`", ""]
            if issue["detail"]:
                lines += ["```text", issue["detail"], "```", ""]
    return "\n".join(lines).rstrip() + "\n"


def write(data, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    stem = data["started_at"].replace(":", "").replace("+0000", "Z")
    text = json.dumps(data, indent=2, allow_nan=False) + "\n"
    note = markdown(data)
    for name, content in ((f"{stem}.json", text), (f"{stem}.md", note), ("latest.json", text), ("latest.md", note)):
        temp = folder / (name + ".tmp")
        if temp.is_symlink():
            raise ValueError("expected a local issue file")
        temp.write_text(content, encoding="utf-8")
        temp.replace(folder / name)
    dated = sorted(p for p in folder.glob("*.json") if p.name != "latest.json")
    for old in dated[:-KEEP]:
        old.unlink(missing_ok=True)
        old.with_suffix(".md").unlink(missing_ok=True)


def list_reports(folder):
    folder = Path(folder)
    found = []
    for path in sorted((p for p in folder.glob("*.json") if p.name != "latest.json"), reverse=True)[:KEEP]:
        try:
            if path.is_symlink():
                raise ValueError("expected a local issue file")
            data = json.loads(path.read_text(encoding="utf-8"))
            found.append({"file": path.name, "started_at": data["started_at"], "status": data["status"],
                          "counts": data["counts"], "issues": [i["check"] for i in data["issues"]]})
        except (OSError, ValueError, KeyError):
            found.append({"file": path.name, "status": "unreadable"})
    return found


def latest(folder):
    path = Path(folder) / "latest.json"
    if path.is_symlink() or not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
