"""A local web server for the fictional analyst workspace.

Start it with `python3 -m throughline serve`. Dashboard queries are read-only.
The fictional firm's admin can separately start the fixed reporting workflow.
Everything it serves is fictional. Access follows organizations and roles
(see access.py) and is checked here on the server for every request.
"""

import json
import mimetypes
import socket
import sqlite3
import sys
import threading
import time
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timezone
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import access, accounts, alerts, automation, autotest, database, history, keepalive, monitoring, report, results


WEB = Path(__file__).with_name("web")
STATIC = {"app.js", "app.css"}
DB = "fictional.sqlite"
COOKIE = "tl_session"
URGENCIES = ("routine", "urgent")
SECURITY_HEADERS = {
    "Content-Security-Policy": ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
                                "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Cross-Origin-Resource-Policy": "same-origin",
}


class RequestError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def observation(medians):
    """The same eight-week reading as the static report, oldest week first."""
    if len(medians) != 8 or None in medians:
        known = len([m for m in medians if m is not None])
        return ("held", f"Only {known} of 8 weeks have a reportable median. "
                "Check visit records and group sizes before comparing periods.")
    if min(medians[4:]) > max(medians[:4]):
        return ("review", "Each of the last four medians exceeds all four earlier ones. Ask the coordinator whether "
                "access, scheduling or missing records could explain the gap. If scheduling is the issue, test "
                "earlier follow-up and track open and reopened repairs.")
    return ("no_action", "The latest four weeks do not all exceed the earlier four. "
            "This comparison alone gives no reason to change follow-up.")


def restrict(data, scopes):
    """Keep only the rows of the scopes a user may read."""
    keep = set(scopes)
    return dict(data, **{name: [r for r in data[name] if r["scope"] in keep]
                         for name in ("scopes", "periods", "weekly", "intervals", "monthly")})


class Workspace:
    """One organization's own data folder: read its verified fictional files read-only and
    cache each screened snapshot until a file changes."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self._cache = {}
        self._lock = threading.Lock()

    def _stamp(self, name):
        path = self.folder / name
        return path.stat().st_mtime_ns if path.is_file() else None

    def ready(self):
        return {"data": self._stamp(DB) is not None, "history": self._stamp(history.DB) is not None}

    def _cached(self, key, stamp, compute):
        with self._lock:
            hit = self._cache.get(key)
            if hit and hit[0] == stamp:
                return hit[1]
        value = compute()
        with self._lock:
            self._cache[key] = (stamp, value)
        return value

    def cutoffs(self):
        if not self.ready()["history"]:
            return []

        def compute():
            with history.archive(self.folder) as db:
                return [dict(r) for r in db.execute("SELECT * FROM import_history ORDER BY stop_exclusive")]
        return self._cached(("cutoffs",), self._stamp(history.DB), compute)

    def _read(self, as_of, use):
        if as_of:
            days = [r["stop_exclusive"][:10] for r in self.cutoffs()]
            if as_of not in days:
                raise RequestError(HTTPStatus.BAD_REQUEST,
                                   "unknown or unloaded cutoff; choose one of: " + (", ".join(days) or "none loaded"))
            with history.archive(self.folder) as db, history.as_of(db, as_of) as dated:
                return use(dated)
        if not self.ready()["data"]:
            raise RequestError(HTTPStatus.CONFLICT, "no fictional batch yet; run python3 -m throughline demo")
        with closing(results.reader(self.folder / DB)) as db:
            return use(db)

    def snapshot(self, as_of=None):
        stamp = self._stamp(history.DB if as_of else DB)
        return self._cached(("snapshot", as_of), stamp, lambda: self._read(as_of, results.snapshot))

    def review(self, scope, as_of=None):
        def use(db):
            query = (database.SQL / "review.sql").read_text(encoding="utf-8")
            cursor = db.execute(query, {"scope": scope})
            columns = [c[0] for c in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor]
            day = db.execute("SELECT stop_exclusive FROM batch").fetchone()[0]
            return {"columns": columns, "rows": rows, "stop_exclusive": day}
        stamp = self._stamp(history.DB if as_of else DB)
        return self._cached(("review", scope, as_of), stamp, lambda: self._read(as_of, use))


def _choice(query, name, allowed, default=None):
    value = query.get(name, [""])[0] or default
    if value is None:
        raise RequestError(HTTPStatus.BAD_REQUEST, f"{name} is required")
    if value not in allowed:
        raise RequestError(HTTPStatus.BAD_REQUEST, f"unknown {name}; choose one of: {', '.join(allowed)}")
    return value


class Context:
    """One request: who is asking, what they sent and any cookie to set."""

    def __init__(self, query, body, user, sid):
        self.query, self.body, self.user, self.sid = query, body, user, sid
        self.set_cookie = None


EMPTY = {"batch": None, "scopes": [], "periods": [], "weekly": [], "intervals": [], "monthly": []}


class App:
    """Route API requests. Data routes are read-only, use the user's own organization's
    database file and are filtered to the user's scopes."""

    def __init__(self, settings, store=None):
        self.settings = settings
        self.store = store or accounts.Store(settings.accounts)
        self.sessions = access.Sessions(settings.session_minutes)
        self.challenges = access.Challenges()
        self.started = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.code = keepalive.code_version()  # lets the keep-alive spot a server running older code
        self.job = {"running": False, "started_at": None, "finished_at": None, "status": None, "error": None}
        self._job_lock = threading.Lock()
        self._workspaces = {}
        self._ws_lock = threading.Lock()
        self.base_url = None

    # ---- which database file belongs to this organization ------------------
    def workspace(self, org):
        """Resolve the organization's own folder inside the data root; never a path from the request."""
        if org["operator"] or not org.get("data_folder"):
            return None
        root = self.settings.data.resolve()
        folder = (root / org["data_folder"]).resolve()
        if folder != root and root not in folder.parents:
            raise RequestError(HTTPStatus.CONFLICT, "organization data folder is outside the data root")
        with self._ws_lock:
            return self._workspaces.setdefault(folder, Workspace(folder))

    def _org_data(self, user, as_of=None):
        """Everything in the user's own organization file, if it belongs to their firm."""
        ws = self.workspace(user["organization"])
        if ws is None or not ws.ready()["data"]:
            if as_of:
                raise RequestError(HTTPStatus.BAD_REQUEST, "unknown or unloaded cutoff; choose one of: none loaded")
            return dict(EMPTY), None
        data = ws.snapshot(as_of)
        if data["batch"]["firm"] != user["organization"]["firm"]:
            return dict(EMPTY), None  # a misfiled folder is treated as empty, never shown
        return data, ws

    def _visible(self, ctx, as_of=None):
        data, _ = self._org_data(self._ready(ctx), as_of)
        if data["batch"] is None:
            return data
        return restrict(data, access.allowed(ctx.user, data["batch"]["firm"], [s["scope"] for s in data["scopes"]]))

    # ---- who is asking ----------------------------------------------------
    def _signed_in(self, ctx):
        if not ctx.user:
            raise RequestError(HTTPStatus.UNAUTHORIZED, "sign in first")
        return ctx.user

    def _ready(self, ctx):
        user = self._signed_in(ctx)
        if user["must_change"]:
            raise RequestError(HTTPStatus.FORBIDDEN, "change your temporary password first")
        return user

    def _operator(self, ctx):
        user = self._ready(ctx)
        if not (user["organization"]["operator"] and user["role"] == "admin"):
            raise RequestError(HTTPStatus.FORBIDDEN, "only ThroughLine operator admins can do this")
        return user

    def _org_admin(self, ctx):
        user = self._ready(ctx)
        if user["role"] != "admin" or user["organization"]["operator"]:
            raise RequestError(HTTPStatus.FORBIDDEN, "only your organization's admin can manage members")
        return user

    def _member(self, admin, user_id, employees_only=True):
        target = self.store.user(str(user_id or ""))
        if not target or target["org"] != admin["org"]:
            raise RequestError(HTTPStatus.NOT_FOUND, "no such member in your organization")
        if employees_only and target["role"] != "employee":
            raise RequestError(HTTPStatus.BAD_REQUEST, "admins are managed by ThroughLine operators")
        return target

    def _me(self, user):
        org = user["organization"]
        scopes = []
        if not user["must_change"]:
            data, _ = self._org_data(user)
            if data["batch"]:
                scopes = access.allowed(user, data["batch"]["firm"], [s["scope"] for s in data["scopes"]])
        return {"id": user["id"], "username": user["username"], "name": user["name"], "role": user["role"],
                "organization": {"id": org["id"], "name": org["name"], "operator": org["operator"]},
                "scopes": scopes, "must_change": user["must_change"], "two_step": user["two_step"],
                "can_manage_members": user["role"] == "admin" and not org["operator"],
                "can_run_automation": bool(scopes) and self._automation_admin(user),
                "can_view_alerts": bool(scopes) and not org["operator"],
                "can_manage_alerts": bool(scopes) and user["role"] == "admin" and not org["operator"],
                "can_run_monitoring": bool(scopes) and self._automation_admin(user),
                "can_run_autotests": user["role"] == "admin" and org["operator"]}

    # ---- sign-in and the user's own account --------------------------------
    def health(self, ctx):
        return {"status": "ok", "fictional": True, "started_at": self.started, "code": self.code,
                "accounts_ready": not self.store.empty()}

    def _begin_session(self, ctx, user_id):
        if ctx.sid:
            self.sessions.end(ctx.sid)
        ctx.set_cookie = self.sessions.start(user_id)
        self.store.record_sign_in(user_id)
        return self._me(self.store.user(user_id))

    def sign_in(self, ctx):
        body = ctx.body or {}
        user_id, two_step = self.store.authenticate(body.get("username"), body.get("password"))
        if two_step:
            return {"two_step": True, "challenge": self.challenges.start(user_id)}
        return self._begin_session(ctx, user_id)

    def sign_in_code(self, ctx):
        body = ctx.body or {}
        token = str(body.get("challenge", ""))
        user_id = self.challenges.attempt(token)
        if not user_id:
            raise RequestError(HTTPStatus.UNAUTHORIZED, "sign-in expired or too many tries; start again")
        self.store.verify_code(user_id, body.get("code"))
        self.challenges.end(token)
        return self._begin_session(ctx, user_id)

    def sign_out(self, ctx):
        if ctx.sid:
            self.sessions.end(ctx.sid)
        ctx.set_cookie = ""
        return {"signed_out": True}

    def me(self, ctx):
        return self._me(self._signed_in(ctx))

    def change_password(self, ctx):
        user = self._signed_in(ctx)
        body = ctx.body or {}
        self.store.change_password(user["id"], body.get("current"), body.get("new"))
        self.sessions.end_user(user["id"], keep=ctx.sid)
        return self._me(self.store.user(user["id"]))

    def two_step_start(self, ctx):
        return self.store.start_two_step(self._ready(ctx)["id"])

    def two_step_confirm(self, ctx):
        user = self._ready(ctx)
        self.store.confirm_two_step(user["id"], (ctx.body or {}).get("code"))
        return self._me(self.store.user(user["id"]))

    def two_step_stop(self, ctx):
        user = self._ready(ctx)
        self.store.stop_two_step(user["id"], (ctx.body or {}).get("password"))
        return self._me(self.store.user(user["id"]))

    # ---- data routes -------------------------------------------------------
    def _as_of(self, ctx):
        return ctx.query.get("as_of", [""])[0] or None

    def cutoffs(self, ctx):
        """Dates only: import receipts count every scope, so they stay out of the browser."""
        user = self._ready(ctx)
        data, ws = self._org_data(user)
        if ws is None or not self._visible(ctx)["scopes"]:
            return {"latest": None, "history": []}
        return {"latest": data["batch"]["stop_exclusive"][:10],
                "history": [r["stop_exclusive"][:10] for r in ws.cutoffs()]}

    def snapshot(self, ctx):
        return self._visible(ctx, self._as_of(ctx))

    def scopes(self, ctx):
        data = self._visible(ctx, self._as_of(ctx))
        maintenance = {r["scope"] for r in data["weekly"]}
        monthly = {r["scope"] for r in data["monthly"]}
        # The page offers a property on a tab only when that tab has data for it.
        return {"scopes": [dict(s, title=report.TITLES.get(s["scope"], s["scope"]),
                                maintenance=s["scope"] in maintenance, monthly=s["scope"] in monthly)
                           for s in data["scopes"]]}

    def _scope(self, ctx, data, kind):
        scope = ctx.query.get("scope", [""])[0]
        if not scope:
            raise RequestError(HTTPStatus.BAD_REQUEST, "scope is required")
        everything, _ = self._org_data(ctx.user, self._as_of(ctx))
        if scope not in {s["scope"] for s in everything["scopes"]}:
            raise RequestError(HTTPStatus.NOT_FOUND, f"no property {scope} in your organization")
        if scope not in {s["scope"] for s in data["scopes"]}:
            raise RequestError(HTTPStatus.FORBIDDEN, f"{scope} is not assigned to you")
        offered = sorted({r["scope"] for r in data[kind]})
        if scope not in offered:
            what = "weekly maintenance" if kind == "weekly" else "monthly property totals"
            raise RequestError(HTTPStatus.BAD_REQUEST,
                               f"{scope} has no {what}; choose one of: {', '.join(offered) or 'none'}")
        return scope

    def maintenance(self, ctx):
        data = self._visible(ctx, self._as_of(ctx))
        scope = self._scope(ctx, data, "weekly")
        urgency = _choice(ctx.query, "urgency", URGENCIES, "routine")
        stage = _choice(ctx.query, "stage", list(report.STAGES), "first_visit")
        times = {(r["week"], r["stage"]): r for r in data["intervals"]
                 if r["scope"] == scope and r["urgency"] == urgency}
        weeks = [dict(r, interval=times.get((r["week"], stage))) for r in data["weekly"]
                 if r["scope"] == scope and r["urgency"] == urgency]
        latest = None
        if weeks:
            week = weeks[-1]["week"]
            latest = [dict(times.get((week, key)) or {"stage": key, "status": "unknown"}, label=label)
                      for key, label in report.STAGES.items()]
        periods = [r for r in data["periods"] if r["scope"] == scope and r["urgency"] == urgency]
        return {"scope": scope, "urgency": urgency, "stage": stage, "stage_label": report.STAGES[stage],
                "batch": data["batch"], "weeks": weeks, "latest_stages": latest, "periods": periods}

    def monthly(self, ctx):
        data = self._visible(ctx, self._as_of(ctx))
        scope = self._scope(ctx, data, "monthly")
        return {"scope": scope, "batch": data["batch"], "rows": [r for r in data["monthly"] if r["scope"] == scope]}

    def review(self, ctx):
        as_of = self._as_of(ctx)
        data = self._visible(ctx, as_of)
        scope = self._scope(ctx, data, "weekly")
        _, ws = self._org_data(ctx.user, as_of)
        result = dict(ws.review(scope, as_of), scope=scope)
        level, text = observation([r["median_h"] for r in reversed(result["rows"])])
        result["observation"] = {"level": level, "text": text}
        return result

    # ---- organization admin routes ----------------------------------------
    @staticmethod
    def _automation_admin(user):
        # Only this firm's three pinned deliveries have controls and known answers.
        org = user["organization"]
        return user["role"] == "admin" and not org["operator"] and org["firm"] == "FICTIONAL"

    def _automation_folder(self, ctx):
        admin = self._ready(ctx)
        if not self._automation_admin(admin):
            raise RequestError(HTTPStatus.FORBIDDEN, "only the fictional property firm's admin can access this workflow")
        if ctx.query or ctx.body:
            raise RequestError(HTTPStatus.BAD_REQUEST, "this workflow takes no parameters")
        _, workspace = self._org_data(admin)
        if workspace is None:
            raise RequestError(HTTPStatus.CONFLICT, "no fictional workspace loaded")
        return workspace.folder

    def automation_status(self, ctx):
        return automation.summary(self._automation_folder(ctx))

    def run_automation(self, ctx):
        folder = self._automation_folder(ctx)
        try:
            # Phase 2: a successful reporting run is followed by KPI monitoring (its own three backtests).
            return automation.run(folder, ctx.user["username"], background=True, monitor=True)
        except automation.Busy as exc:
            raise RequestError(HTTPStatus.CONFLICT, str(exc)) from None

    # ---- alerts (Phase 2) ----------------------------------------------------
    def _alert_reader(self, ctx):
        """The signed-in user, their organization's folder and the scopes they may read alerts for."""
        user = self._ready(ctx)
        if user["organization"]["operator"]:
            raise RequestError(HTTPStatus.FORBIDDEN,
                               "operator accounts monitor software health in Issues, not business alerts")
        data, ws = self._org_data(user)
        if ws is None or data["batch"] is None:
            return user, None, []
        return user, ws, access.allowed(user, data["batch"]["firm"], [s["scope"] for s in data["scopes"]])

    def _alert_admin(self, ctx):
        user, ws, scopes = self._alert_reader(ctx)
        if user["role"] != "admin":
            raise RequestError(HTTPStatus.FORBIDDEN, "only your organization's admin can manage alerts")
        if ws is None:
            raise RequestError(HTTPStatus.CONFLICT, "no fictional workspace loaded")
        return user, ws, scopes

    ALERT_SORTS = {
        "priority": lambda a: ({"high": 0, "medium": 1, "low": 2}[a["priority"]], -int(a["last_cutoff"].replace("-", "")),
                               a["id"]),
        "last": lambda a: (a["last_cutoff"], a["last_detected_at"], a["id"]),
        "first": lambda a: (a["first_cutoff"], a["first_detected_at"], a["id"]),
        "property": lambda a: (a["scope"], a["kpi"], a["id"]),
        "kpi": lambda a: (a["label"], a["scope"], a["id"]),
        "status": lambda a: (list(alerts.STATUSES).index(a["status"]), a["id"]),
        "title": lambda a: (a["title"], a["id"]),
    }

    def alert_list(self, ctx):
        user, ws, scopes = self._alert_reader(ctx)
        found = alerts.overview(ws.folder, scopes) if ws else {"alerts": [], "checks": [], "cutoffs": [],
                                                                "latest_cutoff": None, "history": []}
        query = ctx.query
        status = _choice(query, "status", ["active", "all", *alerts.STATUSES], "active")
        priority = _choice(query, "priority", ["", *monitoring.PRIORITIES], "") if query.get("priority", [""])[0] else ""
        kind = _choice(query, "kind", ["", *monitoring.ALERT_KINDS], "") if query.get("kind", [""])[0] else ""
        scope = query.get("scope", [""])[0]
        if scope and scope not in scopes:
            raise RequestError(HTTPStatus.FORBIDDEN, f"{scope} is not assigned to you")
        kpis = {a["kpi"]: a["label"] for a in found["alerts"]}
        kpi = query.get("kpi", [""])[0]
        if kpi and kpi not in kpis:
            raise RequestError(HTTPStatus.BAD_REQUEST, f"unknown kpi; choose one of: {', '.join(sorted(kpis)) or 'none'}")
        start, stop = query.get("from", [""])[0], query.get("to", [""])[0]
        for value in (start, stop):
            if value and value not in found["cutoffs"]:
                raise RequestError(HTTPStatus.BAD_REQUEST, "from and to must be evaluated cutoffs: "
                                                           + (", ".join(found["cutoffs"]) or "none yet"))
        text = query.get("q", [""])[0].strip().lower()[:80]
        order = _choice(query, "sort", list(self.ALERT_SORTS), "priority")
        direction = _choice(query, "dir", ["asc", "desc"], "asc")

        def keep(a):
            return ((status == "all" or (status == "active" and a["status"] in alerts.ACTIVE) or a["status"] == status)
                    and (not priority or a["priority"] == priority) and (not kind or a["kind"] == kind)
                    and (not scope or a["scope"] == scope) and (not kpi or a["kpi"] == kpi)
                    and (not start or a["last_cutoff"] >= start) and (not stop or a["first_cutoff"] <= stop)
                    and (not text or text in f"{a['title']} {a['label']} {a['scope']} {a['subject']}".lower()))
        rows = sorted((a for a in found["alerts"] if keep(a)), key=self.ALERT_SORTS[order], reverse=direction == "desc")
        everything = found["alerts"]
        latest = found["checks"]
        return {
            "alerts": rows, "total": len(everything),
            "summary": {
                "active": sum(a["status"] in alerts.ACTIVE for a in everything),
                "by_status": {k: sum(a["status"] == k for a in everything) for k in alerts.STATUSES},
                "by_priority": {k: sum(a["priority"] == k and a["status"] in alerts.ACTIVE for a in everything)
                                for k in monitoring.PRIORITIES},
                "by_kind": {k: sum(a["kind"] == k and a["status"] in alerts.ACTIVE for a in everything)
                            for k in monitoring.ALERT_KINDS},
                "latest_checks": {k: sum(c["kind"] == k for c in latest) for k in monitoring.KINDS},
            },
            "checks": latest, "history": found["history"], "cutoffs": found["cutoffs"],
            "latest_cutoff": found["latest_cutoff"],
            "options": {"scopes": [{"scope": s, "title": report.TITLES.get(s, s)} for s in scopes],
                        "kpis": [{"kpi": k, "label": v} for k, v in sorted(kpis.items(), key=lambda kv: kv[1])],
                        "statuses": alerts.STATUSES, "kinds": {k: monitoring.KINDS[k] for k in monitoring.ALERT_KINDS},
                        "priorities": list(monitoring.PRIORITIES), "sorts": list(self.ALERT_SORTS)},
            "can_manage": user["role"] == "admin",
        }

    def alert_detail(self, ctx):
        user, ws, scopes = self._alert_reader(ctx)
        if ws is None:
            raise RequestError(HTTPStatus.NOT_FOUND, "no such alert")
        try:
            found = alerts.detail(ws.folder, ctx.query.get("id", [""])[0], scopes)
            return found | {"can_manage": user["role"] == "admin", "statuses": alerts.STATUSES}
        except LookupError:
            raise RequestError(HTTPStatus.NOT_FOUND, "no such alert in your organization") from None
        except PermissionError as exc:
            raise RequestError(HTTPStatus.FORBIDDEN, str(exc)) from None

    def _alert_change(self, ctx, change):
        user, ws, scopes = self._alert_admin(ctx)
        body = ctx.body or {}
        try:
            current = alerts.detail(ws.folder, body.get("id"), scopes)["alert"]
            change(ws.folder, current["id"], body, user["username"])
            return alerts.detail(ws.folder, current["id"], scopes)
        except LookupError:
            raise RequestError(HTTPStatus.NOT_FOUND, "no such alert in your organization") from None
        except PermissionError as exc:
            raise RequestError(HTTPStatus.FORBIDDEN, str(exc)) from None
        except ValueError as exc:
            raise RequestError(HTTPStatus.BAD_REQUEST, str(exc)) from None
        except sqlite3.OperationalError:
            raise RequestError(HTTPStatus.CONFLICT, "the alert history is busy; try again in a moment") from None

    def alert_status(self, ctx):
        return self._alert_change(ctx, lambda folder, alert_id, b, actor: alerts.transition(
            folder, alert_id, str(b.get("status", "")), actor, b.get("note", ""), b.get("resolution")))

    def alert_priority(self, ctx):
        return self._alert_change(ctx, lambda folder, alert_id, b, actor: alerts.set_priority(
            folder, alert_id, str(b.get("priority", "")), actor, b.get("note", "")))

    def alert_note(self, ctx):
        return self._alert_change(ctx, lambda folder, alert_id, b, actor: alerts.add_note(
            folder, alert_id, b.get("note", ""), actor))

    def alert_rules(self, ctx):
        _, ws, _ = self._alert_admin(ctx)
        defaults = monitoring.load_rules()
        current = alerts.rules_for(ws.folder)
        db = alerts.reader(ws.folder)
        saved, changes = {}, []
        if db is not None:
            with closing(db):
                if db.execute("SELECT 1 FROM sqlite_master WHERE name='rule_settings'").fetchone():
                    saved = {r["rule"]: dict(r) for r in db.execute("SELECT rule, updated_at, updated_by FROM rule_settings")}
                    changes = [dict(r) for r in db.execute("SELECT * FROM rule_changes ORDER BY id DESC LIMIT 30")]
        rules = []
        for base, rule in zip(defaults["rules"], current["rules"]):
            rules.append({k: rule[k] for k in ("id", "kpi", "label", "family", "method", "applies_to", "adverse", "unit",
                                               "enabled", "priority", "params", "limits")}
                         | {"defaults": {k: base[k] for k in ("enabled", "priority", "params")},
                            "why": base["text"]["why"], "saved": saved.get(rule["id"])})
        return {"version": defaults["version"], "rules": rules, "changes": changes,
                "data_checks": [{"id": k, "label": v[0]} for k, v in monitoring.DATA_CHECKS.items()],
                "priorities": list(monitoring.PRIORITIES), "kinds": {k: monitoring.KINDS[k] for k in monitoring.ALERT_KINDS}}

    def save_alert_rule(self, ctx):
        user, ws, _ = self._alert_admin(ctx)
        body = ctx.body or {}
        try:
            alerts.save_setting(ws.folder, str(body.get("rule", "")), body.get("setting"), user["username"])
        except ValueError as exc:
            raise RequestError(HTTPStatus.BAD_REQUEST, str(exc)) from None
        except sqlite3.OperationalError:
            raise RequestError(HTTPStatus.CONFLICT, "the alert history is busy; try again in a moment") from None
        return self.alert_rules(Context({}, None, ctx.user, ctx.sid))

    def _monitoring_folder(self, ctx):
        user, ws, _ = self._alert_admin(ctx)
        return user, ws.folder

    def monitoring_runs(self, ctx):
        _, folder = self._monitoring_folder(ctx)
        data = alerts.summary(folder)
        data["measures"] = alerts.work_measures(folder)
        data["can_run"] = self._automation_admin(ctx.user)
        return data

    def run_monitoring(self, ctx):
        user, folder = self._monitoring_folder(ctx)
        if not self._automation_admin(user):
            raise RequestError(HTTPStatus.FORBIDDEN, "only the fictional property firm's admin can run monitoring")
        if ctx.body:
            raise RequestError(HTTPStatus.BAD_REQUEST, "this workflow takes no parameters")
        try:
            return alerts.run(folder, user["username"], background=True)
        except alerts.Busy as exc:
            raise RequestError(HTTPStatus.CONFLICT, str(exc)) from None

    def monitoring_health(self, ctx):
        """Operators see whether monitoring runs succeed, never what they found."""
        self._operator(ctx)
        found = []
        for org in self.store.organizations():
            if org["operator"]:
                continue
            # Every client organization is created with its first admin, whose record carries the folder.
            full = next((u["organization"] for u in self.store.members(org["id"])), None)
            ws = self.workspace(full) if full else None
            runs = alerts.health(ws.folder) if ws is not None and ws.ready()["history"] else []
            found.append({"organization": org["id"], "name": org["name"],
                          "has_data": bool(ws is not None and ws.ready()["history"]), "runs": runs})
        return {"organizations": found}

    def _org_scopes(self, admin):
        data, _ = self._org_data(admin)
        return [s["scope"] for s in data["scopes"]]

    def _public_member(self, user):
        return {k: user[k] for k in ("id", "username", "name", "role", "scopes", "two_step", "disabled", "must_change")}

    def members(self, ctx):
        admin = self._org_admin(ctx)
        return {"organization": admin["organization"]["name"], "properties": self._org_scopes(admin),
                "members": [self._public_member(m) for m in self.store.members(admin["org"])],
                "audit": self.store.audit_tail(admin["org"], 30)}

    def assign(self, ctx):
        admin = self._org_admin(ctx)
        body = ctx.body or {}
        target = self._member(admin, body.get("user"))
        scopes = body.get("scopes")
        properties = self._org_scopes(admin)
        if not isinstance(scopes, list) or not all(isinstance(s, str) for s in scopes):
            raise RequestError(HTTPStatus.BAD_REQUEST, "scopes must be a list of property codes")
        unknown = sorted(set(scopes) - set(properties))
        if unknown:
            raise RequestError(HTTPStatus.BAD_REQUEST, f"not a property of this organization: {', '.join(unknown)}")
        updated = self.store.set_assignments(admin["id"], target["id"], [s for s in properties if s in scopes])
        return self._public_member(updated)

    def add_member(self, ctx):
        admin = self._org_admin(ctx)
        body = ctx.body or {}
        made = self.store.create_employee(admin["id"], admin["org"], body.get("username"), body.get("name"))
        return {"user": self._public_member(made["user"]), "temporary_password": made["temporary_password"]}

    def reset_member(self, ctx):
        admin = self._org_admin(ctx)
        target = self._member(admin, (ctx.body or {}).get("user"))
        made = self.store.reset_sign_in(admin["id"], target["id"])
        self.sessions.end_user(target["id"])
        return {"user": self._public_member(made["user"]), "temporary_password": made["temporary_password"]}

    def disable_member(self, ctx):
        admin = self._org_admin(ctx)
        body = ctx.body or {}
        target = self._member(admin, body.get("user"))
        updated = self.store.set_disabled(admin["id"], target["id"], bool(body.get("disabled")))
        if updated["disabled"]:
            self.sessions.end_user(target["id"])
        return self._public_member(updated)

    # ---- operator admin routes ---------------------------------------------
    def organizations(self, ctx):
        self._operator(ctx)
        admins = [self._public_member(u) | {"org": u["org"]} for org in self.store.organizations()
                  if not org["operator"] for u in self.store.members(org["id"]) if u["role"] == "admin"]
        return {"organizations": self.store.organizations(), "admins": admins}

    def add_organization(self, ctx):
        operator = self._operator(ctx)
        b = ctx.body or {}
        made = self.store.create_organization(operator["id"], b.get("id"), b.get("name"), b.get("firm"),
                                              b.get("admin_username"), b.get("admin_name"))
        return {"organization": made["organization"], "admin": self._public_member(made["admin"]),
                "temporary_password": made["temporary_password"]}

    def reset_org_admin(self, ctx):
        operator = self._operator(ctx)
        target = self.store.user(str((ctx.body or {}).get("user", "")))
        if not target or target["role"] != "admin" or target["organization"]["operator"]:
            raise RequestError(HTTPStatus.NOT_FOUND, "no such client-organization admin")
        made = self.store.reset_sign_in(operator["id"], target["id"])
        self.sessions.end_user(target["id"])
        return {"user": self._public_member(made["user"]), "temporary_password": made["temporary_password"]}

    def audit(self, ctx):
        self._operator(ctx)
        return {"audit": self.store.audit_tail(None, 100)}

    def config(self, ctx):
        self._operator(ctx)
        return self.settings.public()

    def reports(self, ctx):
        self._operator(ctx)
        return {"job": dict(self.job), "reports": autotest.list_reports(self.settings.report_dir)}

    def uptime(self, ctx):
        self._operator(ctx)
        found = keepalive.read(self.settings)
        found["this_server"] = {"started_at": self.started, "code": self.code,
                                "out_of_date": self.code != found["disk_code"]}
        return found

    def latest_report(self, ctx):
        self._operator(ctx)
        found = autotest.latest(self.settings.report_dir)
        if not found:
            raise RequestError(HTTPStatus.NOT_FOUND, "no auto-test report yet")
        return found

    def run_autotest(self, ctx):
        self._operator(ctx)
        return self.start_autotest()

    def start_autotest(self):
        with self._job_lock:
            if self.job["running"]:
                raise RequestError(HTTPStatus.CONFLICT, "an auto-test run is already in progress")
            self.job.update(running=True, started_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            finished_at=None, status=None, error=None)
        threading.Thread(target=self._run_autotest, name="throughline-autotest", daemon=True).start()
        return {"started": True, "job": dict(self.job)}

    def _run_autotest(self):
        status, error = None, None
        try:
            # A private server with its own practice accounts; this server's accounts are untouched.
            status = autotest.run(self.settings)["status"]
        except Exception as exc:  # noqa: BLE001 - surface any runner crash to the admin panel
            status, error = "error", f"{type(exc).__name__}: {exc}"
        with self._job_lock:
            self.job.update(running=False, status=status, error=error,
                            finished_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))

    ROUTES = {
        ("GET", "/api/health"): "health",
        ("POST", "/api/session"): "sign_in",
        ("POST", "/api/session/code"): "sign_in_code",
        ("DELETE", "/api/session"): "sign_out",
        ("GET", "/api/me"): "me",
        ("POST", "/api/account/password"): "change_password",
        ("POST", "/api/account/two-step/start"): "two_step_start",
        ("POST", "/api/account/two-step/confirm"): "two_step_confirm",
        ("POST", "/api/account/two-step/stop"): "two_step_stop",
        ("GET", "/api/cutoffs"): "cutoffs",
        ("GET", "/api/snapshot"): "snapshot",
        ("GET", "/api/scopes"): "scopes",
        ("GET", "/api/maintenance"): "maintenance",
        ("GET", "/api/monthly"): "monthly",
        ("GET", "/api/review"): "review",
        ("GET", "/api/org/automation"): "automation_status",
        ("POST", "/api/org/automation"): "run_automation",
        ("GET", "/api/alerts"): "alert_list",
        ("GET", "/api/alerts/detail"): "alert_detail",
        ("POST", "/api/alerts/status"): "alert_status",
        ("POST", "/api/alerts/priority"): "alert_priority",
        ("POST", "/api/alerts/note"): "alert_note",
        ("GET", "/api/alerts/rules"): "alert_rules",
        ("PUT", "/api/alerts/rules"): "save_alert_rule",
        ("GET", "/api/alerts/runs"): "monitoring_runs",
        ("POST", "/api/alerts/runs"): "run_monitoring",
        ("GET", "/api/admin/monitoring"): "monitoring_health",
        ("GET", "/api/org/members"): "members",
        ("PUT", "/api/org/members"): "assign",
        ("POST", "/api/org/members"): "add_member",
        ("POST", "/api/org/members/reset"): "reset_member",
        ("POST", "/api/org/members/disable"): "disable_member",
        ("GET", "/api/admin/organizations"): "organizations",
        ("POST", "/api/admin/organizations"): "add_organization",
        ("POST", "/api/admin/organizations/reset-admin"): "reset_org_admin",
        ("GET", "/api/admin/audit"): "audit",
        ("GET", "/api/admin/config"): "config",
        ("GET", "/api/admin/reports"): "reports",
        ("GET", "/api/admin/reports/latest"): "latest_report",
        ("GET", "/api/admin/uptime"): "uptime",
        ("POST", "/api/admin/autotest"): "run_autotest",
    }

    def dispatch(self, method, path, ctx):
        name = self.ROUTES.get((method, path))
        if not name:
            if any(p == path for _, p in self.ROUTES):
                raise RequestError(HTTPStatus.METHOD_NOT_ALLOWED, "method not allowed")
            raise RequestError(HTTPStatus.NOT_FOUND, "no such API route")
        try:
            return getattr(self, name)(ctx)
        except accounts.AccountError as exc:
            raise RequestError(exc.status, str(exc)) from None


class Handler(BaseHTTPRequestHandler):
    server_version = "ThroughLineLocal/1"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if not getattr(self.server, "quiet", False):
            sys.stderr.write("%s %s\n" % (self.log_date_time_string(), fmt % args))

    def _allowed_host(self):
        # Reject other host names so a web page elsewhere cannot rebind its domain to this server.
        port = self.server.server_address[1]
        host = (self.headers.get("Host") or "").lower()
        return host in {f"{name}:{port}" for name in ("127.0.0.1", "localhost", "[::1]")}

    def _send(self, status, body, content_type, extra=None, cookie=None):
        self.send_response(status)
        headers = dict(SECURITY_HEADERS, **(extra or {}))
        headers.update({"Content-Type": content_type, "Content-Length": str(len(body))})
        for key, value in headers.items():
            self.send_header(key, value)
        if cookie is not None:
            age = self.server.app.settings.session_minutes * 60 if cookie else 0
            self.send_header("Set-Cookie", f"{COOKIE}={cookie}; Path=/; HttpOnly; SameSite=Strict; Max-Age={age}")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status, payload, cookie=None):
        body = json.dumps(payload, allow_nan=False, separators=(",", ":")).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8", {"Cache-Control": "no-store"}, cookie)

    def _static(self, path):
        name = "index.html" if path in ("/", "/index.html") else (
            path[len("/static/"):] if path.startswith("/static/") else None)
        if name != "index.html" and name not in STATIC:
            raise RequestError(HTTPStatus.NOT_FOUND, "not found")
        body = (WEB / name).read_bytes()
        kind = mimetypes.guess_type(name)[0] or "application/octet-stream"
        if kind.startswith("text/") or kind.endswith("javascript"):
            kind += "; charset=utf-8"
        self._send(HTTPStatus.OK, body, kind, {"Cache-Control": "no-cache"})

    def _context(self, parts):
        length = int(self.headers.get("Content-Length") or 0)
        if length > 4096:
            raise RequestError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "request body too large")
        raw = self.rfile.read(length) if length else b""
        body = None
        if self.command not in ("GET", "HEAD"):
            # A custom header forces a browser preflight, so another site cannot send this request.
            if self.headers.get("X-ThroughLine") != "1":
                raise RequestError(HTTPStatus.FORBIDDEN, "missing X-ThroughLine request header")
            if raw:
                try:
                    body = json.loads(raw.decode("utf-8"))
                except ValueError:
                    raise RequestError(HTTPStatus.BAD_REQUEST, "body must be JSON") from None
                if not isinstance(body, dict):
                    raise RequestError(HTTPStatus.BAD_REQUEST, "body must be a JSON object")
        cookies = SimpleCookie()
        try:
            cookies.load(self.headers.get("Cookie") or "")
        except Exception:  # noqa: BLE001 - a malformed cookie means not signed in
            pass
        sid = cookies[COOKIE].value if COOKIE in cookies else None
        app = self.server.app
        user_id = app.sessions.user_id(sid)
        user = app.store.user(user_id) if user_id else None
        if user and user["disabled"]:
            app.sessions.end(sid)
            user = None
        query = parse_qs(parts.query, keep_blank_values=True)
        return Context(query, body, user, sid if user else None)

    def _handle(self):
        start = time.perf_counter()
        parts = urlsplit(self.path)
        try:
            if not self._allowed_host():
                raise RequestError(HTTPStatus.MISDIRECTED_REQUEST, "use http://127.0.0.1 or http://localhost")
            if parts.path.startswith("/api/"):
                ctx = self._context(parts)
                payload = self.server.app.dispatch(self.command, parts.path, ctx)
                self._json(HTTPStatus.OK, payload, ctx.set_cookie)
            elif self.command in ("GET", "HEAD"):
                self._static(parts.path)
            else:
                raise RequestError(HTTPStatus.METHOD_NOT_ALLOWED, "method not allowed")
        except RequestError as exc:
            self._json(exc.status, {"error": str(exc), "status": int(exc.status)})
        except (ValueError, sqlite3.Error, OSError) as exc:
            # A data check failed: report the reason without a stack trace.
            self._json(HTTPStatus.CONFLICT, {"error": f"fictional data check failed: {exc}", "status": 409})
        except Exception as exc:  # noqa: BLE001
            self.log_message("unexpected error on %s: %r", parts.path, exc)
            self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "unexpected server error", "status": 500})
        finally:
            self.server.timings.append((parts.path, time.perf_counter() - start))
            del self.server.timings[:-200]

    do_GET = do_HEAD = do_POST = do_PUT = do_DELETE = _handle


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, settings, app=None, quiet=False):
        host = settings.host.strip("[]")
        if ":" in host:
            self.address_family = socket.AF_INET6
        super().__init__((host, settings.port), Handler)
        self.app = app or App(settings)
        self.quiet = quiet
        self.timings = []
        shown = "localhost" if host == "localhost" else (f"[{host}]" if ":" in host else host)
        self.url = f"http://{shown}:{self.server_address[1]}"
        self.app.base_url = self.url


def schedule(app, minutes, stop):
    """Run the auto-tests every few minutes until stopped."""
    while not stop.wait(minutes * 60):
        try:
            app.start_autotest()
        except RequestError:
            pass  # A run is already in progress; try again next interval.


def background(settings, quiet=True):
    """Start a server on a thread. Call server.shutdown() and server.server_close() when done."""
    server = Server(settings, quiet=quiet)
    thread = threading.Thread(target=server.serve_forever, name="throughline-server", daemon=True)
    thread.start()
    return server, thread


def ephemeral(settings):
    """The same settings on a free port, for tests and the private auto-test server."""
    return replace(settings, port=0)
