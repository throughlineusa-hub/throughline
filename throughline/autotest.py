"""Run every project check and write an issue report for the admin team on this device.

    python3 -m throughline autotest            # start a private server for the live checks
    python3 -m throughline autotest --url http://127.0.0.1:8765   # check a running server

Reports go only to THROUGHLINE_REPORT_DIR (default build/throughline/issues):
a dated JSON and Markdown file per run, plus latest.json and latest.md.
Nothing is emailed or posted; the founder chose device-only reports.
"""

import json
import os
import platform
import subprocess
import sys
import time
import urllib.error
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
        tail = "\n".join(output.splitlines()[-25:])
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

    def sign_in(self, user):
        self.cookie = None
        status, body = self.json("/api/session", method="POST", body={"user": user})
        _expect(status == 200 and body["id"] == user, f"sign-in as fictional {user} returned {status}")
        return body


def _expect(condition, message):
    if not condition:
        raise AssertionError(message)


# Fictional practice accounts from synthetic/organizations.json.
OPERATOR, ORG_ADMIN, RENTAL, ASSOCIATION, OTHER_FIRM = "U-TL1", "U-101", "U-102", "U-103", "U-202"


def server_checks(client):
    """Each check returns a one-line summary or raises AssertionError with the problem."""

    def health():
        status, body = client.json("/api/health")
        _expect(status == 200 and body["status"] == "ok" and body["fictional"], f"health returned {status} {body}")
        _expect(body["data"], "no fictional batch; run python3 -m throughline demo")
        return "server healthy; fictional batch present"

    def page():
        status, body, head = client.call("/")
        _expect(status == 200 and b"ThroughLine" in body, f"home page returned {status}")
        _expect("default-src 'self'" in head.get("Content-Security-Policy", ""), "missing content security policy")
        status, _, head = client.call("/static/app.js")
        _expect(status == 200 and "javascript" in head.get("Content-Type", ""), f"app.js returned {status}")
        return "dashboard page and script served with security headers"

    def signed_out():
        client.cookie = None
        for path in ("/api/me", "/api/snapshot", "/api/review?scope=R01", "/api/admin/reports"):
            status, _, _ = client.call(path)
            _expect(status == 401, f"{path} without sign-in returned {status}, expected 401")
        status, _, _ = client.call("/api/session", method="POST", body={"user": ORG_ADMIN}, marker=False)
        _expect(status == 403, f"sign-in without the X-ThroughLine header returned {status}, expected 403")
        return "data and admin routes need sign-in; cross-site style requests refused"

    def org_admin():
        me = client.sign_in(ORG_ADMIN)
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
        client.sign_in(ORG_ADMIN)
        status, body = client.json("/api/snapshot")
        _expect(status == 200, f"snapshot returned {status}")
        bad = [r["week"] + " " + r["scope"] for r in body["weekly"]
               if r["closed"] + r["open"] + r["canceled"] != r["requests"]]
        _expect(not bad, f"weekly rows where new is not closed + open + canceled: {bad[:5]}")
        _expect(len(body["monthly"]) == 30, f"expected 30 property months, got {len(body['monthly'])}")
        return f"{len(body['weekly'])} weekly rows reconcile; 30 property months"

    def employee_scope():
        me = client.sign_in(ASSOCIATION)
        _expect(me["scopes"] == ["A01"], f"association employee scopes {me['scopes']}")
        status, _ = client.json("/api/review?scope=R01")
        _expect(status == 403, f"employee reading an unassigned property returned {status}, expected 403")
        status, body = client.json("/api/snapshot")
        leaked = sorted({r["scope"] for name in ("weekly", "intervals", "monthly", "periods", "scopes")
                         for r in body[name]} - {"A01"})
        _expect(status == 200 and not leaked, f"snapshot leaked other scopes to an employee: {leaked}")
        status, _ = client.json("/api/admin/reports")
        _expect(status == 403, f"employee reading issue reports returned {status}, expected 403")
        status, _ = client.json("/api/org/members")
        _expect(status == 403, f"employee managing members returned {status}, expected 403")
        return "employee sees only assigned A01; admin areas refused"

    def other_firm():
        me = client.sign_in(OTHER_FIRM)
        _expect(me["scopes"] == [], f"another firm's employee sees {me['scopes']}")
        status, body = client.json("/api/snapshot")
        _expect(status == 200 and not body["weekly"] and not body["monthly"], "another firm received this firm's rows")
        status, _ = client.json("/api/review?scope=R01")
        _expect(status == 403, f"another firm reading R01 returned {status}, expected 403")
        return "another organization's user with the same scope code sees nothing"

    def assignment():
        client.sign_in(ORG_ADMIN)
        status, body = client.json("/api/org/members")
        _expect(status == 200 and len(body["members"]) == 4, f"members returned {status}")
        before = next(m for m in body["members"] if m["id"] == RENTAL)["scopes"]
        try:
            status, body = client.json("/api/org/members", method="PUT", body={"user": RENTAL, "scopes": ["R01"]})
            _expect(status == 200 and body["scopes"] == ["R01"], f"assigning R01 returned {status} {body}")
            status, _ = client.json("/api/org/members", method="PUT", body={"user": OTHER_FIRM, "scopes": []})
            _expect(status == 404, f"assigning another firm's user returned {status}, expected 404")
            me = client.sign_in(RENTAL)
            _expect(me["scopes"] == ["R01"], f"new assignment not applied: {me['scopes']}")
            status, _ = client.json("/api/review?scope=R02")
            _expect(status == 403, f"removed property still readable: {status}")
        finally:
            client.sign_in(ORG_ADMIN)
            client.json("/api/org/members", method="PUT", body={"user": RENTAL, "scopes": before})
        return "org admin reassigns an employee's properties; other firms' members untouchable"

    def operator():
        me = client.sign_in(OPERATOR)
        _expect(me["can_run_autotests"] and me["scopes"] == [], f"operator profile {me}")
        status, body = client.json("/api/admin/reports")
        _expect(status == 200 and "reports" in body, f"operator reports returned {status}")
        status, body = client.json("/api/snapshot")
        _expect(not body["weekly"], "operator account received client property rows")
        client.sign_in(ORG_ADMIN)
        status, _ = client.json("/api/admin/reports")
        _expect(status == 403, f"client org admin reading platform reports returned {status}, expected 403")
        return "only operator admins see issue reports; operators see no client rows"

    def history():
        client.sign_in(ORG_ADMIN)
        status, body = client.json("/api/cutoffs")
        _expect(status == 200, f"cutoffs returned {status}")
        if not body["history"]:
            return "skipped: no history loaded (run prepare, then ingest)"
        day = body["history"][0]
        status, dated = client.json(f"/api/review?scope=R01&as_of={day}")
        _expect(status == 200 and dated["stop_exclusive"][:10] == day, f"dated review returned {status}")
        return f"{len(body['history'])} historical cutoffs; earliest review rebuilt"

    def rejects_bad_input():
        client.sign_in(ORG_ADMIN)
        for path, expected in (("/api/review?scope=ZZZ", 400), ("/api/review?scope=R01&as_of=1999-01-01", 400),
                               ("/api/review?scope=C01", 400), ("/static/../throughline/config.py", 404),
                               ("/api/nothing", 404), ("/static/server.py", 404)):
            status, _, _ = client.call(path)
            _expect(status == expected, f"{path} returned {status}, expected {expected}")
        status, _, _ = client.call("/api/health", headers={"Host": "attacker.example"})
        _expect(status == 421, f"foreign Host header returned {status}, expected 421")
        status, _ = client.json("/api/session", method="POST", body={"user": "nobody"})
        _expect(status == 400, f"unknown user sign-in returned {status}, expected 400")
        return "bad scope, cutoff, path, host and user are refused"

    def sign_out():
        client.sign_in(ASSOCIATION)
        client.json("/api/session", method="DELETE")
        status, _ = client.json("/api/me")
        _expect(status == 401, f"after sign-out /api/me returned {status}")
        return "sign-out ends the session"

    def speed():
        path, took = client.slowest
        _expect(took < SLOW_SECONDS, f"{path} took {took:.2f} s (limit {SLOW_SECONDS} s)")
        return f"slowest request {took:.2f} s"

    return [("Server: health", health), ("Server: dashboard page", page), ("Server: sign-in required", signed_out),
            ("Server: org admin and R01 known answer", org_admin), ("Server: weekly and monthly totals", reconciles),
            ("Server: employee sees assigned properties only", employee_scope),
            ("Server: organizations are isolated", other_firm), ("Server: admin assigns properties", assignment),
            ("Server: operator issue reports", operator), ("Server: historical cutoffs", history),
            ("Server: refuses bad requests", rejects_bad_input), ("Server: sign-out", sign_out),
            ("Server: response time", speed)]


def _git():
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                             text=True, timeout=10).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True,
                                    text=True, timeout=10).stdout.strip())
        return {"commit": sha or None, "uncommitted_changes": dirty}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "uncommitted_changes": None}


def project_checks(settings):
    no_history = lambda: None if (settings.data / "history.sqlite").is_file() else (  # noqa: E731
        "no history loaded; run python3 -m throughline prepare, then ingest")
    return [
        command_check("Unit and acceptance tests", ["-m", "unittest", "discover", "-s", "tests"]),
        command_check("Fictional batch matches a fresh run", ["-m", "throughline", "check"]),
        command_check("History and dated reports", ["-m", "throughline", "check-history"], skip=no_history),
        command_check("December hand-calculated example", ["scripts/pilot_example.py"]),
        command_check("Documentation links and shared facts", ["scripts/check_docs.py"]),
    ]


def run(settings, url=None, checks=None, live=True, out=None):
    """Run the checks, write the report and return it. Never raises for a failed check."""
    from . import server  # local import: server imports this module

    started = datetime.now(timezone.utc)
    results = []
    for name, how, check in (project_checks(settings) if checks is None else checks):
        t = time.perf_counter()
        try:
            status, summary, detail = check()
        except subprocess.TimeoutExpired as exc:
            status, summary, detail = "fail", f"timed out after {exc.timeout} s", ""
        except Exception as exc:  # noqa: BLE001 - a crashed check is itself an issue to report
            status, summary, detail = "fail", f"{type(exc).__name__}: {exc}", ""
        results.append({"name": name, "status": status, "seconds": round(time.perf_counter() - t, 2),
                        "summary": summary, "detail": detail, "reproduce": how})

    if live:
        own = None
        try:
            if not url:
                own, _ = server.background(server.ephemeral(settings))
                url = own.url
            client = Client(url)
            for name, check in server_checks(client):
                t = time.perf_counter()
                try:
                    summary = check()
                    status = "skip" if summary.startswith("skipped") else "pass"
                    detail = ""
                except AssertionError as exc:
                    status, summary, detail = "fail", str(exc), ""
                except Exception as exc:  # noqa: BLE001
                    status, summary, detail = "fail", f"{type(exc).__name__}: {exc}", ""
                results.append({"name": name, "status": status, "seconds": round(time.perf_counter() - t, 2),
                                "summary": summary, "detail": detail, "reproduce": f"python3 -m throughline autotest --url {url}"})
        except OSError as exc:
            results.append({"name": "Server: start", "status": "fail", "seconds": 0, "summary": str(exc),
                            "detail": "", "reproduce": "python3 -m throughline serve"})
        finally:
            if own:
                own.shutdown()
                own.server_close()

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
            data = json.loads(path.read_text(encoding="utf-8"))
            found.append({"file": path.name, "started_at": data["started_at"], "status": data["status"],
                          "counts": data["counts"], "issues": [i["check"] for i in data["issues"]]})
        except (OSError, ValueError, KeyError):
            found.append({"file": path.name, "status": "unreadable"})
    return found


def latest(folder):
    path = Path(folder) / "latest.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
