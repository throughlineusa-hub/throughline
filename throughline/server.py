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
import stat
import sys
import threading
import time
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timezone
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qs, urlsplit

from . import access, accounts, alerts, automation, autotest, history, keepalive, monitoring, pipeline
from . import assessments, briefing, corrections, engagements, methods, outcomes, packages, recommendations, scope, services
from . import config_registry, intake, learning_engine, mcp_local, orchestrator, policies, report, reports, results, sample, verification


WEB = Path(__file__).with_name("web")
STATIC = {"app.js", "engage.js", "app.css"}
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
        try:
            info = path.lstat()
        except FileNotFoundError:
            return None
        if stat.S_ISLNK(info.st_mode):
            raise ValueError("expected local files")
        return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns

    def ready(self):
        return {"data": self._stamp(DB) is not None, "history": self._stamp(history.DB) is not None}

    def _cached(self, key, names, compute):
        stamp = tuple(self._stamp(name) for name in names)
        with self._lock:
            hit = self._cache.get(key)
            if hit and hit[0] == stamp:
                return hit[1]
        value = compute()
        if stamp != tuple(self._stamp(name) for name in names):
            raise ValueError("records changed during verification")
        with self._lock:
            self._cache[key] = (stamp, value)
        return value

    def cutoffs(self):
        if not self.ready()["history"]:
            return []

        def compute():
            with history.archive(self.folder) as db:
                return pipeline.published(self.folder, db)
        return self._cached(("cutoffs",), [history.DB, history.DB + "-wal", "history", "history/index.html"], compute)

    def verified(self, as_of=None):
        """Cache the check time with its inputs. Never substitute today's batch for a dated report."""
        root = ""
        database_file = DB
        layout = "standard"
        if as_of:
            days = {r["stop_exclusive"][:10]: r for r in self.cutoffs()}
            if as_of not in days:
                raise RequestError(HTTPStatus.BAD_REQUEST,
                                   "unknown or unloaded cutoff; choose one of: " + (", ".join(days) or "none loaded"))
            root = f"history/{as_of}/"
            database_file = history.DB
            layout = days[as_of]["layout"]
        files = [database_file, database_file + "-wal", database_file + "-journal"]
        files += ["history", "history/index.html", root] if as_of else ["source", *(
            "source/" + name + ".csv" for name in sample.FIELDS)]
        files += [root + name for name in ("metrics.json", "index.html", "weekly.csv", "intervals.csv",
                                          "periods.csv", "monthly.csv")]

        def compute():
            if as_of:
                with history.archive(self.folder) as db:
                    if as_of not in [r["stop_exclusive"][:10] for r in pipeline.published(self.folder, db)]:
                        raise ValueError("unpublished cutoff")
                    data = pipeline.verified_report(self.folder, db, as_of)
            else:
                pipeline.check(self.folder)
                data = results.snapshot(self.folder / DB)
            return data, {"verified_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "layout": layout}

        return self._cached(("snapshot", as_of), files, compute)

    def snapshot(self, as_of=None):
        return self.verified(as_of)[0]

    def review(self, scope, as_of=None):
        return verification.review(self.snapshot(as_of), scope)


def _choice(query, name, allowed, default=None):
    value = query.get(name, [""])[0] or default
    if value is None:
        raise RequestError(HTTPStatus.BAD_REQUEST, f"{name} is required")
    if value not in allowed:
        raise RequestError(HTTPStatus.BAD_REQUEST, f"unknown {name}; choose one of: {', '.join(allowed)}")
    return value


class Space:
    """Where one report request reads and writes: a folder found by the server, and what this person may do there."""

    def __init__(self, user, folder, allowed, profile, engagement, role):
        self.user, self.folder, self.allowed, self.profile = user, folder, allowed, profile
        self.engagement, self.role = engagement, role


def engagement_measures():
    from . import engagement_report
    return engagement_report.MEASURES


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
        self.conv_memory = learning_engine.ConversationalMemory(ttl_seconds=max(60, int(settings.session_minutes) * 60))
        self.base_url = None

    # ---- which database file belongs to this organization ------------------
    def workspace(self, org):
        """Resolve the organization's own folder inside the data root; never a path from the request."""
        if org["operator"] or not org.get("data_folder"):
            return None
        root = self.settings.data.resolve()
        folder = root / org["data_folder"]
        if folder != folder.resolve() or (folder != root and root not in folder.parents):
            raise RequestError(HTTPStatus.CONFLICT, "expected the organization's own local data folder")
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
        if employees_only and target["role"] not in ("employee", "analyst", "consultant"):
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
                "can_view_runs": user["role"] == "admin" and not org["operator"] and not self._engagement_list(user),
                "can_view_reports": bool(scopes) and user["role"] in ("admin", "analyst") and not org["operator"],
                "can_view_engagements": (bool(self._engagement_list(user)) or user["role"] == "consultant") and not user["must_change"],
                "can_view_incidents": user["role"] in ("admin", "analyst") and not org["operator"],
                "can_view_learning_center": user["role"] in ("admin", "analyst"),
                "can_run_autotests": user["role"] == "admin" and org["operator"]}

    # ---- sign-in and the user's own account --------------------------------
    def health(self, ctx):
        return {"status": "ok", "fictional": True, "started_at": self.started, "code": self.code,
                "accounts_ready": not self.store.empty()}

    def _begin_session(self, ctx, user_id, revision):
        user = self.store.user(user_id)
        if not user or user["disabled"] or user["revision"] != revision:
            raise RequestError(HTTPStatus.UNAUTHORIZED, "sign-in changed; start again")
        profile = self._me(user)
        if ctx.sid:
            self.sessions.end(ctx.sid)
            self.conv_memory.clear_session(ctx.sid)
        ctx.set_cookie = self.sessions.start(user_id, revision=revision)
        self.store.record_sign_in(user_id)
        return profile

    def _rotate(self, ctx, user_id):
        self.sessions.end_user(user_id)
        self.challenges.end_user(user_id)
        if ctx.sid:
            self.conv_memory.clear_session(ctx.sid)
        user = self.store.user(user_id)
        if user["disabled"]:
            raise RequestError(HTTPStatus.UNAUTHORIZED, "sign in again")
        ctx.set_cookie = self.sessions.start(user_id, revision=user["revision"])
        return self._me(user)

    def sign_in(self, ctx):
        body = ctx.body or {}
        user_id, two_step, revision = self.store.authenticate(body.get("username"), body.get("password"), with_revision=True)
        if two_step:
            return {"two_step": True, "challenge": self.challenges.start(user_id, revision=revision)}
        return self._begin_session(ctx, user_id, revision)

    def sign_in_code(self, ctx):
        body = ctx.body or {}
        token = str(body.get("challenge", ""))
        user_id = self.challenges.attempt(token)
        if not user_id:
            raise RequestError(HTTPStatus.UNAUTHORIZED, "sign-in expired or too many tries; start again")
        revision = self.challenges.revision(token)
        self.store.verify_code(user_id, body.get("code"))
        self.challenges.end(token)
        return self._begin_session(ctx, user_id, revision)

    def sign_out(self, ctx):
        if ctx.sid:
            self.sessions.end(ctx.sid)
            self.conv_memory.clear_session(ctx.sid)
        ctx.set_cookie = ""
        return {"signed_out": True}

    def me(self, ctx):
        return self._me(self._signed_in(ctx))

    def change_password(self, ctx):
        user = self._signed_in(ctx)
        body = ctx.body or {}
        self.store.change_password(user["id"], body.get("current"), body.get("new"))
        return self._rotate(ctx, user["id"])

    def two_step_start(self, ctx):
        return self.store.start_two_step(self._ready(ctx)["id"])

    def two_step_confirm(self, ctx):
        user = self._ready(ctx)
        self.store.confirm_two_step(user["id"], (ctx.body or {}).get("code"))
        return self._rotate(ctx, user["id"])

    def two_step_stop(self, ctx):
        user = self._ready(ctx)
        self.store.stop_two_step(user["id"], (ctx.body or {}).get("password"))
        return self._rotate(ctx, user["id"])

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

    def verify(self, ctx):
        user, ws, scopes = self._alert_reader(ctx)
        scope = ctx.query.get("scope", [""])[0]
        if ws is None or scope not in scopes:
            raise RequestError(HTTPStatus.FORBIDDEN, "choose an assigned property")
        day = self._as_of(ctx)
        view = _choice(ctx.query, "view", ["weekly", "monthly", "review", "check"])
        data, stamp = ws.verified(day)
        if data["batch"]["firm"] != user["organization"]["firm"]:
            raise RequestError(HTTPStatus.FORBIDDEN, "choose an assigned property")
        data = restrict(data, [scope])
        record = None
        if view == "check":
            try:
                record = alerts.proof(ws.folder, scope, day, ctx.query.get("settings", [""])[0],
                                      ctx.query.get("key", [""])[0])
            except LookupError:
                raise RequestError(HTTPStatus.NOT_FOUND, "no such check for this property and cutoff") from None
        try:
            return verification.explain(data, stamp, view, {k: v[0] for k, v in ctx.query.items()}, record)
        except LookupError:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose a reportable period for this property") from None

    # ---- organization admin routes ----------------------------------------
    @staticmethod
    def _automation_admin(user):
        org = user["organization"]
        return user["role"] == "admin" and not org["operator"] and config_registry.supports_reporting_automation(org["firm"])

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
        found = alerts.overview(ws.folder, scopes) if ws and scopes else {"alerts": [], "checks": [], "cutoffs": [],
                                                                "latest_cutoff": None, "history": []}
        for day in found["cutoffs"]:
            ws.verified(day)
        if user["role"] != "admin":
            for alert in found["alerts"]:
                alert.pop("resolution_note", None)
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
        if start and stop and start > stop:
            raise RequestError(HTTPStatus.BAD_REQUEST, "start date must be on or before end date")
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
            for record in found["evidence"]:
                ws.verified(record["cutoff"])
            if user["role"] != "admin":
                found["alert"].pop("resolution_note", None)
                for event in found["events"]:
                    if event["actor"] != "monitoring":
                        event.update(actor="Organization admin", note="")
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

    # ---- Phase 3 runs: intake, validation and orchestration ---------------------------------
    def _runs_admin(self, ctx):
        user = self._ready(ctx)
        if user["role"] != "admin" or user["organization"]["operator"]:
            raise RequestError(HTTPStatus.FORBIDDEN, "only your organization's admin can see runs")
        return user, self.workspace(user["organization"])

    # ---- Phase 4 management reports ---------------------------------------
    def _reports_user(self, ctx):
        """Organization admins prepare reports; analysts review and approve. Employees and operators see none."""
        user = self._ready(ctx)
        if user["organization"]["operator"] or user["role"] not in ("admin", "analyst"):
            raise RequestError(HTTPStatus.FORBIDDEN, "management reports are for your organization's admin and analysts")
        data, ws = self._org_data(user)
        if ws is None or data["batch"] is None:
            raise RequestError(HTTPStatus.CONFLICT, "no verified reports are loaded for this organization yet")
        allowed = access.allowed(user, data["batch"]["firm"], [s["scope"] for s in data["scopes"]])
        return user, ws, allowed

    @staticmethod
    def _report_call(fn, *args):
        try:
            return fn(*args)
        except reports.ReportError as exc:
            raise RequestError(exc.status, str(exc)) from None
        except automation.Busy as exc:
            raise RequestError(HTTPStatus.CONFLICT, str(exc)) from None

    def _report_ref(self, ctx, source):
        rid = str(source.get("id", [""])[0] if isinstance(source.get("id"), list) else source.get("id") or "")
        raw = source.get("version", [""])[0] if isinstance(source.get("version"), list) else source.get("version")
        try:
            version = int(raw)
        except (TypeError, ValueError):
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose a report id and version number") from None
        if not rid.startswith("RPT-") or len(rid) > 20 or version < 1:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose a report id and version number")
        return rid, version

    def _space(self, ctx, source):
        """The report store a request is about: the organization's own reports, or one engagement's.
        The folder always comes from the accounts registry after an access check, never from the request."""
        raw = source.pop("engagement", None)
        eid = raw[0] if isinstance(raw, list) else raw
        if eid is None:
            user, ws, allowed = self._reports_user(ctx)
            return Space(user, ws.folder, allowed, "property", None, user["role"])
        user, eng, folder = self._engagement(ctx, eid)
        return Space(user, folder, [eng["id"]], "services", eng, engagements.move_role(user))

    def _found(self, space, rid, version):
        found = self._report_call(reports.detail, space.folder, rid, version)
        if found["firm"] != space.user["organization"]["firm"] or set(found["scopes"]) - set(space.allowed):
            raise RequestError(HTTPStatus.NOT_FOUND, "no such report version")
        return found

    def _full(self, space, found):
        """A report version with everything recorded beside it. None of it changes the saved report."""
        rid, version = found["id"], found["version"]
        found["moves"] = sorted(to for (frm, to), role in reports.MOVES.items()
                                if frm == found["state"] and role == space.role)
        found["records"] = recommendations.for_report(space.folder, rid)
        found["corrections"] = corrections.for_report(space.folder, rid)
        found["assessments"] = found["body"].get("assessments") or assessments.assess(
            [r for r in found["body"]["performance"] if not r["measure"].startswith("weekly.")], space.folder)
        found["profile"], found["engagement"] = space.profile, space.engagement["id"] if space.engagement else None
        role = space.user["role"]
        found["can"] = {"author": role in recommendations.AUTHORS[space.profile],
                        "review": role in recommendations.REVIEWERS[space.profile],
                        "correct": space.role == "admin", "target": space.role == "admin", "username": space.user["username"]}
        return found

    def _viewed(self, space, rid, version, how):
        self.store.record_view(space.user["id"], space.user["org"], "report_viewed", rid,
                               {"version": version, "how": how, "engagement": space.engagement["id"] if space.engagement else None})

    def reports_list(self, ctx):
        space = self._space(ctx, ctx.query)
        if ctx.query:
            raise RequestError(HTTPStatus.BAD_REQUEST, "this view takes no parameters except an engagement")
        found = reports.listing(space.folder)
        found["reports"] = [r for r in found["reports"] if not set(r["scopes"]) - set(space.allowed)]
        for r in found["reports"]:
            r["corrections"] = [{k: c[k] for k in ("id", "category_label", "material", "status", "new_version")}
                                for c in corrections.for_report(space.folder, r["id"])]
        cuts = services.cutoffs(space.folder) if space.engagement else [
            r["stop_exclusive"][:10] for r in self.workspace(space.user["organization"]).cutoffs()]
        found.update(cutoffs=cuts, scopes=space.allowed, can_generate=space.role == "admin",
                     can_review=space.role == "analyst", efficiency=reports.efficiency(space.folder),
                     firm=space.user["organization"]["firm"])
        return found

    def generate_report(self, ctx):
        body = dict(ctx.body or {})
        space = self._space(ctx, body)
        if space.role != "admin":
            raise RequestError(HTTPStatus.FORBIDDEN, "only your organization's admin prepares report drafts" if not space.engagement
                               else "only the partner or an assigned consultant prepares report drafts")
        if set(body) - {"cutoff", "correction"} or not isinstance(body.get("cutoff"), str) \
                or not isinstance(body.get("correction", ""), str):
            raise RequestError(HTTPStatus.BAD_REQUEST, "send the reporting cutoff, and a correction id when correcting an approved report")
        return self._report_call(lambda: reports.generate(space.folder, space.user["organization"]["firm"], body["cutoff"],
                                                          space.allowed, correction=body.get("correction") or None,
                                                          actor=space.user["username"]))

    def report_detail(self, ctx):
        space = self._space(ctx, ctx.query)
        rid, version = self._report_ref(ctx, ctx.query)
        found = self._found(space, rid, version)
        self._viewed(space, rid, version, "report")
        return self._full(space, found)

    def report_briefing(self, ctx):
        space = self._space(ctx, ctx.query)
        rid, version = self._report_ref(ctx, ctx.query)
        self._found(space, rid, version)
        self._viewed(space, rid, version, "briefing")
        return self._report_call(briefing.build, space.folder, rid, version)

    def report_status(self, ctx):
        body = dict(ctx.body or {})
        space = self._space(ctx, body)
        if set(body) - {"id", "version", "to", "note"} or body.get("to") not in reports.STATES:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send id, version, to and an optional note")
        rid, version = self._report_ref(ctx, body)
        return self._full(space, self._report_call(
            reports.move, space.folder, rid, version, body["to"], space.role, space.user["username"],
            space.user["organization"]["firm"], space.allowed, body.get("note")))

    def report_recommend(self, ctx):
        """Phase 4 free-text note, kept for earlier reports. New recommendations use records (Phase 4.5)."""
        user, ws, allowed = self._reports_user(ctx)
        body = ctx.body or {}
        if set(body) - {"id", "version", "finding", "text"} or "text" not in body:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send id, version, text and an optional finding")
        rid, version = self._report_ref(ctx, body)
        space = Space(user, ws.folder, allowed, "property", None, user["role"])
        self._found(space, rid, version)
        return self._full(space, self._report_call(reports.recommend, ws.folder, rid, version, user["role"],
                                                   user["username"], body.get("finding"), body["text"]))

    def report_effort(self, ctx):
        body = dict(ctx.body or {})
        space = self._space(ctx, body)
        if set(body) != {"id", "version", "activity", "minutes"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send id, version, activity and minutes")
        rid, version = self._report_ref(ctx, body)
        self._found(space, rid, version)
        return self._full(space, self._report_call(reports.record_effort, space.folder, rid, version,
                                                   body["activity"], body["minutes"]))

    # ---- Phase 4.5 recommendation records -------------------------------------
    def _record(self, ctx, keys, fn):
        """Shared checks for recommendation actions: the report must be visible, then the module decides."""
        body = dict(ctx.body or {})
        space = self._space(ctx, body)
        if set(body) != keys:
            raise RequestError(HTTPStatus.BAD_REQUEST, f"send {', '.join(sorted(keys))}")
        rid, version = self._report_ref(ctx, body)
        self._found(space, rid, version)
        if "recommendation" in keys:
            record = self._report_call(recommendations.get, space.folder, str(body["recommendation"] or "")[:20])
            if record["report_id"] != rid:
                raise RequestError(HTTPStatus.NOT_FOUND, "no such recommendation on this report")
        for key in ("fields",):
            if key in keys and not isinstance(body[key], dict):
                raise RequestError(HTTPStatus.BAD_REQUEST, "fields must be an object")
        for key in ("record_version",):
            if key in keys and type(body[key]) is not int:
                raise RequestError(HTTPStatus.BAD_REQUEST, "record_version must be a whole number")
        self._report_call(fn, space, body, rid, version)
        return self._full(space, self._found(space, rid, version))

    def recommendation_create(self, ctx):
        return self._record(ctx, {"id", "version", "finding", "kind", "fields"}, lambda s, b, rid, v: recommendations.create(
            s.folder, rid, v, s.profile, s.user["role"], s.user["username"], b["finding"] or None, b["kind"], b["fields"]))

    def recommendation_revise(self, ctx):
        return self._record(ctx, {"id", "version", "recommendation", "fields"}, lambda s, b, rid, v: recommendations.revise(
            s.folder, b["recommendation"], s.profile, s.user["role"], s.user["username"], b["fields"], v))

    def recommendation_review(self, ctx):
        return self._record(ctx, {"id", "version", "recommendation", "record_version", "outcome", "note"},
                            lambda s, b, rid, v: recommendations.review(
                                s.folder, b["recommendation"], b["record_version"], s.profile, s.user["role"],
                                s.user["username"], b["outcome"], b["note"]))

    def recommendation_decision(self, ctx):
        def decide(s, b, rid, v):
            if s.role != "admin":
                raise reports.ReportError(403, "the admin or an assigned consultant records the client's response")
            return recommendations.decide(s.folder, b["recommendation"], b["record_version"], b["decision"], b["note"],
                                          s.user["username"], b["suggestions"])
        return self._record(ctx, {"id", "version", "recommendation", "record_version", "decision", "note", "suggestions"}, decide)

    # ---- Phase 4.5 corrections, targets and disclosure incidents -----------------
    def _exposure(self, space, rid, version=None):
        """Who opened this report, from the audit log, and whether each person is allowed to see it now."""
        found = self.store.views(space.user["org"], rid, version)
        for v in found:
            viewer = self.store.user(v["user"]) if v["user"] else None
            if viewer is None:
                v["authorized_now"] = False
            elif space.engagement:
                v["authorized_now"] = engagements.can_see(viewer, self.store.engagement(space.user["org"], space.engagement["id"]))
            else:
                v["authorized_now"] = viewer["org"] == space.user["org"] and viewer["role"] in ("admin", "analyst")
        return found

    def open_correction(self, ctx):
        body = dict(ctx.body or {})
        space = self._space(ctx, body)
        if space.role != "admin":
            raise RequestError(HTTPStatus.FORBIDDEN, "the admin or an assigned consultant opens corrections")
        if set(body) != {"id", "category", "material", "reason"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send id, category, material and reason")
        rid = str(body["id"] or "")
        listed = {r["id"]: r for r in reports.listing(space.folder)["reports"]}
        if rid not in listed or set(listed[rid]["scopes"]) - set(space.allowed):
            raise RequestError(HTTPStatus.NOT_FOUND, "no such report")
        made = self._report_call(corrections.open_correction, space.folder, rid, body["category"], body["material"],
                                 body["reason"], space.user["username"])
        incident = None
        if made["category"] == "access":
            incident = self.store.open_incident(space.user["id"], space.user["org"], made["reason"],
                                                self._exposure(space, rid), space.engagement["id"] if space.engagement else None,
                                                rid, made["from_version"], made["id"])
        return {"correction": made, "incident": incident}

    def correction_event(self, ctx):
        body = dict(ctx.body or {})
        space = self._space(ctx, body)
        if space.role != "admin":
            raise RequestError(HTTPStatus.FORBIDDEN, "the admin or an assigned consultant records correction events")
        if set(body) != {"correction", "event", "note"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send correction, event and note")
        return self._report_call(corrections.record_event, space.folder, str(body["correction"] or "")[:20], body["event"],
                                 body["note"], space.user["username"])

    def record_target(self, ctx):
        """A target the client stated. It applies to reports generated after it, never to an earlier version."""
        body = dict(ctx.body or {})
        space = self._space(ctx, body)
        if space.role != "admin":
            raise RequestError(HTTPStatus.FORBIDDEN, "the admin or an assigned consultant records client-stated targets")
        if set(body) != {"scope", "measure", "comparison", "value", "source"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send scope, measure, comparison, value and source")
        if body["scope"] not in space.allowed:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose one of your authorized properties or this engagement")
        kinds = {"services": {k: u for k, _, u in engagement_measures()}, "property": {k: u for k, _, u, *_ in reports.MEASURES}}
        unit = kinds[space.profile].get(body["measure"])
        if unit is None:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose a measure from the report")
        try:
            found = assessments.record_target(space.folder, body["scope"], body["measure"], body["comparison"], body["value"],
                                              unit, body["source"], space.user["username"])
        except assessments.TargetError as exc:
            raise RequestError(HTTPStatus.BAD_REQUEST, str(exc)) from None
        self.store.record_view(space.user["id"], space.user["org"], "target_recorded", body["scope"], {"measure": body["measure"]})
        return {"targets": [{"scope": s, "measure": m, **t} for (s, m), t in sorted(found.items())]}

    def incidents(self, ctx):
        user = self._ready(ctx)
        if user["organization"]["operator"] or user["role"] not in ("admin", "analyst"):
            raise RequestError(HTTPStatus.FORBIDDEN, "disclosure incidents are for your organization's admin and analysts")
        if ctx.query:
            raise RequestError(HTTPStatus.BAD_REQUEST, "this view takes no parameters")
        return {"incidents": self.store.incidents(user["org"]), "can_record": user["role"] == "admin",
                "policy": "An access error: contain it, tell the client's admin the same day and record both. Nothing is sent "
                          "automatically: a person tells the client."}

    def incident_event(self, ctx):
        admin = self._org_admin(ctx)
        body = ctx.body or {}
        if set(body) != {"incident", "event", "note"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send incident, event and note")
        found = self.store.incident_event(admin["id"], admin["org"], str(body["incident"] or "")[:20], body["event"], body["note"])
        if body["event"] == "closed" and found["correction_id"]:
            folder = self._engagement(ctx, found["engagement_id"])[2] if found["engagement_id"] else self.workspace(admin["organization"]).folder
            self._report_call(corrections.incident_closed, folder, found["correction_id"], found["id"], admin["username"])
        return found

    # ---- Phase 4.5 consulting engagements -----------------------------------------
    def _engagement_list(self, user):
        if user["organization"]["operator"] or user["role"] == "employee":
            return []
        return [e for e in self.store.engagements(user["org"]) if engagements.can_see(user, e)]

    def _engagement(self, ctx, eid):
        """The engagement a signed-in person may open, with its own folder. A refusal reads the same as a
        missing engagement, so it does not reveal what else the firm is working on; it is audited."""
        user = self._ready(ctx)
        eng = self.store.engagement(user["org"], str(eid or "")[:20]) if not user["organization"]["operator"] else None
        if not engagements.can_see(user, eng):
            if eng:
                self.store.record_view(user["id"], user["org"], "engagement_refused", eng["id"])
            raise RequestError(HTTPStatus.NOT_FOUND, "no such engagement, or you do not have access to it")
        try:
            return user, eng, engagements.folder(self.settings.data, user["organization"], eng)
        except engagements.EngagementError as exc:
            raise RequestError(exc.status, str(exc)) from None

    def engagement_list(self, ctx):
        user = self._ready(ctx)
        if ctx.query:
            raise RequestError(HTTPStatus.BAD_REQUEST, "this view takes no parameters")
        found = self._engagement_list(user)
        if not found and user["role"] != "consultant":
            raise RequestError(HTTPStatus.FORBIDDEN, "engagements are for a consulting firm's partner, consultants and reviewer")
        keep = ("id", "client_id", "client_name", "title", "status", "created_at", "finished_at")
        rows = []
        for e in found:
            row = {k: e[k] for k in keep}
            if user["role"] == "admin":
                row["consultants"] = [c["username"] for c in e["consultants"] if c["access"]]
            rows.append(row)
        return {"firm": user["organization"]["name"], "engagements": rows, "role": user["role"]}

    def engagement_detail(self, ctx):
        user, eng, folder = self._engagement(ctx, (ctx.query.get("engagement") or [""])[0])
        if set(ctx.query) != {"engagement"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose one engagement")
        self.store.record_view(user["id"], user["org"], "engagement_viewed", eng["id"])
        info = services.marker(folder)
        out = {k: eng[k] for k in ("id", "client_id", "client_name", "title", "status", "created_at", "finished_at", "method")}
        out.update(engagements.summary(folder))
        out["method_title"] = methods.load(eng["method"])["title"]
        out["client_definition"] = info.get("client_definition")
        out["measures"] = [{"key": k, "label": label, "unit": u} for k, label, u in engagement_measures()]
        out["targets"] = [{"scope": s, "measure": m, **t} for (s, m), t in sorted(assessments.targets(folder).items())]
        out["can"] = {"prepare": engagements.can_prepare(user, eng), "run": engagements.can_prepare(user, eng) and eng["status"] == "active",
                      "manage": user["role"] == "admin" and eng["status"] == "active"}
        if user["role"] == "admin":
            out["consultants"], out["access_history"] = eng["consultants"], eng["access_history"]
        return out

    def engagement_verify(self, ctx):
        """Rebuild one recorded engagement check from the verified ledger; hold it if anything differs."""
        user, eng, folder = self._engagement(ctx, (ctx.query.get("engagement") or [""])[0])
        if set(ctx.query) != {"engagement", "cutoff", "key"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose an engagement, cutoff and finding")
        try:
            found = services.proof(folder, ctx.query["cutoff"][0], ctx.query["key"][0])
            months = services.figures(folder, ctx.query["cutoff"][0])["months"]
        except LookupError:
            raise RequestError(HTTPStatus.NOT_FOUND, "no such finding in this engagement") from None
        except services.LedgerError as exc:
            raise RequestError(HTTPStatus.CONFLICT, f"Verification held: {exc}") from None
        keep = ("label", "revenue", "direct_labor", "subcontract", "gross_profit", "gross_margin_pct", "client_gross_margin_pct")
        return {"matches": True, "digest": found["digest"], "engine": found["engine"],
                "title": found["body"]["title"], "calculation": found["body"]["calculation"],
                "months": [{k: m[k] for k in keep} for m in months]}

    def engagement_run(self, ctx):
        """Intake, reconciliation, three backtests and recorded checks for one engagement, on demand."""
        user, eng, folder = self._engagement(ctx, (ctx.body or {}).get("engagement"))
        if set(ctx.body or {}) != {"engagement"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send the engagement only")
        if not engagements.can_prepare(user, eng) or eng["status"] != "active":
            raise RequestError(HTTPStatus.FORBIDDEN, "only the partner or an assigned consultant runs an active engagement")
        try:
            return orchestrator.run(folder, eng["mapping"], user["username"], report_dir=self.settings.report_dir)
        except orchestrator.Busy as exc:
            raise RequestError(HTTPStatus.CONFLICT, str(exc)) from None

    def engagement_access(self, ctx):
        """The partner grants or revokes a consultant's access. Revoking also ends that consultant's sessions."""
        admin = self._org_admin(ctx)
        body = ctx.body or {}
        if set(body) != {"engagement", "user", "action", "reason"} or body.get("action") not in ("grant", "revoke"):
            raise RequestError(HTTPStatus.BAD_REQUEST, "send engagement, user, action (grant or revoke) and reason")
        eng = self.store.engagement(admin["org"], str(body["engagement"] or "")[:20])
        target = self.store.user(str(body["user"] or ""))
        if not eng or not target or target["org"] != admin["org"]:
            raise RequestError(HTTPStatus.NOT_FOUND, "no such engagement or consultant in your firm")
        change = self.store.grant if body["action"] == "grant" else self.store.revoke
        found = change(admin["id"], admin["org"], eng["id"], target["id"], body["reason"])
        if body["action"] == "revoke":
            self.sessions.end_user(target["id"])
        return {k: found[k] for k in ("id", "status", "consultants", "access_history")}

    def engagement_finish(self, ctx):
        admin = self._org_admin(ctx)
        body = ctx.body or {}
        if set(body) != {"engagement", "reason"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send engagement and reason")
        eng = self.store.engagement(admin["org"], str(body["engagement"] or "")[:20])
        if not eng:
            raise RequestError(HTTPStatus.NOT_FOUND, "no such engagement in your firm")
        for c in eng["consultants"]:
            if c["access"]:
                self.sessions.end_user(c["id"])
        found = self.store.finish(admin["id"], admin["org"], eng["id"], body["reason"])
        gate = None
        try:
            folder = engagements.folder(self.settings.data, admin["organization"], eng)
            gate = outcomes.verify_deletion_allowed(folder, eng["id"])
        except engagements.EngagementError:
            gate = {"allowed": False, "control_id": "CP-RET-001", "reason": "No engagement workspace folder found."}
        return {**{k: found[k] for k in ("id", "status", "finished_at", "access_history")}, "deletion_gate": gate}

    def engagement_create(self, ctx):
        """Create a client (if new) and isolated engagement workspace from validated config/mapping/method (TL-GOV-004)."""
        admin = self._org_admin(ctx)
        body = ctx.body or {}
        req = {"id", "client_id", "client_name", "title", "mapping", "method"}
        opt = {"folder"}
        if set(body) - (req | opt) or not req <= set(body):
            raise RequestError(HTTPStatus.BAD_REQUEST, "send id, client_id, client_name, title, mapping, method")
        try:
            intake.load_mapping(str(body["mapping"]))
            methods.load(str(body["method"]))
        except (ValueError, methods.MethodError) as exc:
            raise RequestError(HTTPStatus.BAD_REQUEST, str(exc)) from None
        eng = self.store.create_engagement(
            admin["id"], admin["org"], body["id"], body["client_id"], body["client_name"],
            body["title"], body["mapping"], body["method"], body.get("folder"),
        )
        try:
            engagements.folder(self.settings.data, admin["organization"], eng, create=True)
        except engagements.EngagementError as exc:
            raise RequestError(exc.status, str(exc)) from None
        return eng

    def engagement_closeout_archive_status(self, ctx):
        user, eng, folder = self._engagement(ctx, (ctx.query.get("engagement") or [""])[0])
        if user["role"] not in ("admin", "analyst"):
            raise RequestError(HTTPStatus.FORBIDDEN, "closeout archive verification is restricted to org admins and analysts")
        if set(ctx.query) != {"engagement"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose one engagement")
        return self._report_call(outcomes.verify_deletion_allowed, folder, eng["id"])

    def engagement_record_closeout_archive(self, ctx):
        admin = self._org_admin(ctx)
        body = ctx.body or {}
        if set(body) != {"engagement", "archive_digest", "archive_ref"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send engagement, archive_digest, and archive_ref")
        _, eng, folder = self._engagement(ctx, body.get("engagement"))
        receipt = self._report_call(
            outcomes.record_closeout_archive, folder, eng["id"], body["archive_digest"], body["archive_ref"], admin["username"]
        )
        self.store.record_view(admin["id"], admin["org"], "closeout_archive_recorded", eng["id"])
        return {"receipt": receipt, "deletion_gate": outcomes.verify_deletion_allowed(folder, eng["id"])}

    def engagement_outcomes(self, ctx):
        user, eng, folder = self._engagement(ctx, (ctx.query.get("engagement") or [""])[0])
        if set(ctx.query) != {"engagement"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose one engagement")
        self.store.record_view(user["id"], user["org"], "outcomes_viewed", eng["id"])
        try:
            return self._report_call(outcomes.check, folder)
        except services.LedgerError as exc:
            raise RequestError(HTTPStatus.CONFLICT, str(exc)) from None

    # ---- engagement scope: kickoff page, package tracker and goal view ------------
    def _scope_view(self, user, eng, found):
        can = engagements.can_prepare(user, eng) and eng["status"] == "active"
        return {**found, "engagement": eng["id"], "client_name": eng["client_name"], "title": eng["title"], "status": eng["status"],
                "can": {"edit": can, "sign_firm": can and user["role"] == "admin"},
                "measures": [{"key": k, "label": label} for k, label, _ in engagement_measures()]}

    def engagement_scope(self, ctx):
        user, eng, folder = self._engagement(ctx, (ctx.query.get("engagement") or [""])[0])
        if set(ctx.query) != {"engagement"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose one engagement")
        self.store.record_view(user["id"], user["org"], "scope_viewed", eng["id"])
        return self._scope_call(user, eng, scope.view, folder)

    def _scope_call(self, user, eng, call, *args):
        try:
            return self._scope_view(user, eng, call(*args))
        except scope.ScopeError as exc:
            raise RequestError(exc.status, str(exc)) from None
        except services.LedgerError as exc:
            raise RequestError(HTTPStatus.CONFLICT, str(exc)) from None

    def _scope_write(self, ctx, keys, call):
        body = ctx.body or {}
        user, eng, folder = self._engagement(ctx, body.get("engagement"))
        if set(body) != {"engagement", *keys}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send engagement, " + ", ".join(keys))
        if not engagements.can_prepare(user, eng) or eng["status"] != "active":
            raise RequestError(HTTPStatus.FORBIDDEN, "only the partner or an assigned consultant records scope, while the engagement is active")
        found = self._scope_call(user, eng, call, folder, body, user)
        self.store.record_view(user["id"], user["org"], "scope_recorded", eng["id"])
        return found

    def scope_page(self, ctx):
        return self._scope_write(ctx, ("fields",), lambda f, b, u: scope.save_page(f, b["fields"], u["username"]))

    def scope_sign(self, ctx):
        return self._scope_write(ctx, ("version", "party", "name", "words", "excluded"), lambda f, b, u: scope.sign(
            f, b["version"], b["party"], b["name"], b["words"], u["username"], u["role"], b["excluded"]))

    def scope_deliver(self, ctx):
        return self._scope_write(ctx, ("deliverable", "event", "note"), lambda f, b, u: scope.deliver(
            f, b["deliverable"], b["event"], b["note"], u["username"]))

    def scope_request(self, ctx):
        return self._scope_write(ctx, ("text", "asked_by", "asked_on"), lambda f, b, u: scope.request(
            f, b["text"], b["asked_by"], b["asked_on"], u["username"]))

    def scope_sort(self, ctx):
        return self._scope_write(ctx, ("request", "kind", "reason", "line"), lambda f, b, u: scope.sort(
            f, b["request"], b["kind"], b["reason"], u["username"], b["line"]))

    def scope_answer(self, ctx):
        return self._scope_write(ctx, ("request", "answer", "note", "deliverable"), lambda f, b, u: scope.answer(
            f, b["request"], b["answer"], b["note"], u["username"], b["deliverable"] or None))

    def scope_match(self, ctx):
        return self._scope_write(ctx, ("request", "line"), lambda f, b, u: scope.match(f, b["request"], b["line"], u["username"]))

    def scope_hours(self, ctx):
        return self._scope_write(ctx, ("request", "hours", "note"), lambda f, b, u: scope.record_hours(
            f, b["request"], b["hours"], b["note"], u["username"]))

    def package_overview(self, ctx):
        """The packages side by side, and extra requests for each engagement this person can open."""
        user = self._ready(ctx)
        visible = self._engagement_list(user)
        if not visible and user["role"] != "consultant":
            raise RequestError(HTTPStatus.FORBIDDEN, "packages are for a consulting firm's partner, consultants and analysts")
        if ctx.query:
            raise RequestError(HTTPStatus.BAD_REQUEST, "this view takes no parameters")
        rows = []
        try:
            offered = packages.compare(packages.load())
            for eng in visible:
                found = scope.summary(engagements.folder(self.settings.data, user["organization"], eng))
                rows.append({"id": eng["id"], "client_name": eng["client_name"], "status": eng["status"], "scope": found})
        except (packages.PackageError, engagements.EngagementError) as exc:
            raise RequestError(HTTPStatus.CONFLICT, str(exc)) from None
        self.store.record_view(user["id"], user["org"], "packages_viewed", user["org"])
        return {"packages": offered, "engagements": rows}

    def method_library(self, ctx):
        """Methodology templates hold no client data, so every signed-in reporting role may read them."""
        user = self._ready(ctx)
        if user["organization"]["operator"] or user["role"] == "employee":
            raise RequestError(HTTPStatus.FORBIDDEN, "methodology templates are for admins, consultants and analysts")
        if ctx.query:
            raise RequestError(HTTPStatus.BAD_REQUEST, "this view takes no parameters")
        return {"methods": methods.library()}

    # ---- Phase 5 (TCLE): Decision, Outcome, Economics, Feedback, Knowledge & Learning Review Center ----
    def _system_learning_paths(self):
        base = self.settings.data / "learning_center"
        base.mkdir(parents=True, exist_ok=True)
        return base / learning_engine.DB, base / "institutional_knowledge.sqlite"

    def engagement_implementations(self, ctx):
        user, eng, folder = self._engagement(ctx, (ctx.query.get("engagement") or [""])[0])
        if set(ctx.query) != {"engagement"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose one engagement")
        self.store.record_view(user["id"], user["org"], "implementations_viewed", eng["id"])
        return self._report_call(outcomes.implementation_history, folder)

    def record_implementation(self, ctx):
        body = ctx.body or {}
        user, eng, folder = self._engagement(ctx, body.get("engagement"))
        if user["role"] not in ("admin", "consultant"):
            raise RequestError(HTTPStatus.FORBIDDEN, "only the org admin or assigned consultant records implementation status")
        allowed_keys = {"engagement", "recommendation", "version", "status", "owner", "note_code", "review_date", "evidence_ref"}
        if set(body) - allowed_keys or not {"engagement", "recommendation", "version", "status", "owner", "note_code"} <= set(body):
            raise RequestError(HTTPStatus.BAD_REQUEST, "send engagement, recommendation, version, status, owner, note_code")
        out = self._report_call(
            outcomes.record_implementation, folder, body["recommendation"], body["version"],
            body["status"], body["owner"], user["username"], body["note_code"],
            body.get("review_date"), body.get("evidence_ref"),
        )
        self.store.record_view(user["id"], user["org"], "implementation_recorded", eng["id"])
        return out

    def engagement_outcome_evaluations(self, ctx):
        user, eng, folder = self._engagement(ctx, (ctx.query.get("engagement") or [""])[0])
        if set(ctx.query) != {"engagement"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose one engagement")
        self.store.record_view(user["id"], user["org"], "outcome_evaluations_viewed", eng["id"])
        return self._report_call(outcomes.list_outcome_evaluations, folder)

    def evaluate_engagement_outcome(self, ctx):
        body = ctx.body or {}
        user, eng, folder = self._engagement(ctx, body.get("engagement"))
        if user["role"] not in ("admin", "analyst"):
            raise RequestError(HTTPStatus.FORBIDDEN, "only org admins and analysts evaluate persisted outcomes")
        allowed_keys = {"engagement", "recommendation", "version", "unintended_consequences_code", "alternative_explanations_code"}
        if set(body) - allowed_keys or not {"engagement", "recommendation"} <= set(body):
            raise RequestError(HTTPStatus.BAD_REQUEST, "send engagement and recommendation")
        out = self._report_call(
            outcomes.evaluate_outcome, folder, body["recommendation"], user["username"],
            body.get("version"),
            body.get("unintended_consequences_code", "unknown_unassessed"),
            body.get("alternative_explanations_code", "none_recorded"),
        )
        self.store.record_view(user["id"], user["org"], "outcome_evaluated", eng["id"])
        return out

    def engagement_economics(self, ctx):
        user, eng, folder = self._engagement(ctx, (ctx.query.get("engagement") or [""])[0])
        if user["role"] not in ("admin", "analyst"):
            raise RequestError(HTTPStatus.FORBIDDEN, "delivery economics are restricted to org admins and analysts")
        if set(ctx.query) != {"engagement"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose one engagement")
        self.store.record_view(user["id"], user["org"], "economics_viewed", eng["id"])
        return self._report_call(outcomes.summarize_economics, folder, eng["id"])

    def record_engagement_economics(self, ctx):
        body = ctx.body or {}
        user, eng, folder = self._engagement(ctx, body.get("engagement"))
        if user["role"] not in ("admin", "analyst"):
            raise RequestError(HTTPStatus.FORBIDDEN, "only org admins and analysts record delivery economics")
        req_keys = {"engagement", "period", "activity_type", "workflow_mode", "analyst_minutes", "review_minutes"}
        opt_keys = {"compute_cost_cents", "external_fee_cents", "is_estimate"}
        if set(body) - (req_keys | opt_keys) or not req_keys <= set(body):
            raise RequestError(HTTPStatus.BAD_REQUEST, "send engagement, period, activity_type, workflow_mode, analyst_minutes, review_minutes")
        out = self._report_call(
            outcomes.record_economics, folder, eng["id"], body["period"], body["activity_type"], body["workflow_mode"],
            body["analyst_minutes"], body["review_minutes"], user["username"],
            body.get("compute_cost_cents", 0), body.get("external_fee_cents", 0), bool(body.get("is_estimate", True)),
        )
        self.store.record_view(user["id"], user["org"], "economics_recorded", eng["id"])
        return out

    def record_engagement_feedback(self, ctx):
        body = ctx.body or {}
        user, eng, folder = self._engagement(ctx, body.get("engagement"))
        allowed = {"engagement", "target_type", "target_id", "understandable", "relevant", "actionable",
                   "evidence_sufficient", "unanswered_question_cat", "mistake_flagged", "clarification_needed"}
        extra = {k: v for k, v in body.items() if k not in allowed}
        ledger = learning_engine.CalibrationLedger(folder / learning_engine.DB)
        try:
            out = ledger.record_structured_feedback(
                scope=eng["id"],
                target_type=str(body.get("target_type") or ""),
                target_id=str(body.get("target_id") or ""),
                submitted_role=user["role"],
                understandable=body.get("understandable"),
                relevant=body.get("relevant"),
                actionable=body.get("actionable"),
                evidence_sufficient=body.get("evidence_sufficient"),
                unanswered_question_cat=str(body.get("unanswered_question_cat") or "none"),
                mistake_flagged=bool(body.get("mistake_flagged", False)),
                clarification_needed=bool(body.get("clarification_needed", False)),
                extra_fields=extra or None,
            )
        except ValueError as exc:
            raise RequestError(HTTPStatus.BAD_REQUEST, str(exc)) from None
        self.store.record_view(user["id"], user["org"], "feedback_recorded", eng["id"])
        return out

    def record_engagement_self_eval(self, ctx):
        body = ctx.body or {}
        user, eng, folder = self._engagement(ctx, body.get("engagement"))
        if user["role"] not in ("admin", "analyst"):
            raise RequestError(HTTPStatus.FORBIDDEN, "only org admins and analysts record self-evaluations")
        ledger = learning_engine.CalibrationLedger(folder / learning_engine.DB)
        try:
            out = ledger.record_self_evaluation(
                scope=eng["id"],
                cutoff=str(body.get("cutoff") or ""),
                eval_class=str(body.get("eval_class") or ""),
                target_ref=str(body.get("target_ref") or ""),
                severity=str(body.get("severity") or ""),
                detected_by=user["username"],
                ground_truth_ref=body.get("ground_truth_ref"),
            )
        except ValueError as exc:
            raise RequestError(HTTPStatus.BAD_REQUEST, str(exc)) from None
        self.store.record_view(user["id"], user["org"], "self_eval_recorded", eng["id"])
        return out

    def record_engagement_investigation(self, ctx):
        body = ctx.body or {}
        user, eng, folder = self._engagement(ctx, body.get("engagement"))
        if user["role"] not in ("admin", "analyst"):
            raise RequestError(HTTPStatus.FORBIDDEN, "only org admins and analysts manage investigations")
        ledger = learning_engine.CalibrationLedger(folder / learning_engine.DB)
        try:
            if body.get("investigation_id"):
                out = ledger.update_investigation(
                    investigation_id=str(body["investigation_id"]),
                    status=str(body.get("status") or ""),
                    actor=user["username"],
                    reason_code=str(body.get("reason_code") or "status_update"),
                )
            else:
                out = ledger.open_investigation(
                    scope=eng["id"],
                    problem_code=str(body.get("problem_code") or ""),
                    source_ref=str(body.get("source_ref") or ""),
                    actor=user["username"],
                    reason_code=str(body.get("reason_code") or "initial_detection"),
                )
        except ValueError as exc:
            raise RequestError(HTTPStatus.BAD_REQUEST, str(exc)) from None
        self.store.record_view(user["id"], user["org"], "investigation_recorded", eng["id"])
        return out

    def knowledge_library(self, ctx):
        """Searchable Institutional Memory (Memory Layer C / Module 6); strictly client-data-free."""
        user = self._ready(ctx)
        if user["role"] == "employee":
            raise RequestError(HTTPStatus.FORBIDDEN, "institutional knowledge library is for admins, consultants, analysts and operators")
        _, kb_db = self._system_learning_paths()
        kb = methods.InstitutionalLibrary(kb_db)
        q = lambda k: (ctx.query.get(k) or [None])[0] or None
        items = kb.search(
            query=q("q"), business_problem=q("business_problem"), process_area=q("process_area"),
            industry_profile=q("industry_profile"), risk_category=q("risk_category"),
            analytical_method=q("analytical_method"), content_type=q("content_type"),
            include_retired=(q("include_retired") == "true"),
        )
        return {"templates": methods.library(), "knowledge_items": items, "client_data_free": True}

    def learning_center_overview(self, ctx):
        """TL-GOV-007: Internal Learning Review Center with strict client-data-free system boundary."""
        user = self._ready(ctx)
        if user["role"] not in ("admin", "analyst"):
            raise RequestError(HTTPStatus.FORBIDDEN, "Learning Review Center is restricted to authorized internal reviewers, admins and analysts")
        eid = (ctx.query.get("engagement") or [""])[0]
        if set(ctx.query) - {"engagement"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "only optional engagement parameter is supported")
        if eid and user["organization"]["operator"]:
            raise RequestError(HTTPStatus.FORBIDDEN, "operators see client-data-free system learning only, never engagement evidence")

        sys_db, kb_db = self._system_learning_paths()
        sys_ledger = learning_engine.CalibrationLedger(sys_db)
        kb = methods.InstitutionalLibrary(kb_db)
        payload = {
            "scope_mode": "engagement" if eid else "system_data_free",
            "client_data_free_system_view": not bool(eid),
            "methodology_templates": methods.library(),
            "institutional_knowledge": kb.search(include_retired=True),
            "improvement_proposals": sys_ledger.list_improvement_proposals(),
            "scorecard_catalog": learning_engine.scorecard_catalog(),
            "available_engagements": [] if user["organization"]["operator"] else [
                {"id": e["id"], "client_name": e["client_name"], "title": e["title"], "status": e["status"]}
                for e in self._engagement_list(user)
            ],
            "local_ollama": {
                "enabled": bool(self.settings.local_ollama_model),
                "model": self.settings.local_ollama_model or None,
                "loopback_only": True,
                "focus_modes": sorted(mcp_local.FOCUS_MODES),
            },
            "engagement_learning": None,
        }
        if eid:
            _, eng, folder = self._engagement(ctx, eid)
            eng_ledger = learning_engine.CalibrationLedger(folder / learning_engine.DB)
            payload["engagement_learning"] = {
                "engagement": {"id": eng["id"], "client_name": eng["client_name"], "title": eng["title"], "status": eng["status"]},
                "calibration_summary": eng_ledger.summary(scope=eng["id"]),
                "structured_feedback": eng_ledger.list_structured_feedback(scope=eng["id"]),
                "self_evaluations": eng_ledger.list_self_evaluations(scope=eng["id"]),
                "investigations": eng_ledger.list_investigations(scope=eng["id"]),
                "implementations": outcomes.implementation_history(folder),
                "outcome_evaluations": outcomes.list_outcome_evaluations(folder),
                "economics": outcomes.summarize_economics(folder, eng["id"]),
                "deletion_gate": outcomes.verify_deletion_allowed(folder, eng["id"]),
            }
            self.store.record_view(user["id"], user["org"], "learning_center_engagement_viewed", eng["id"])
        else:
            self.store.record_view(user["id"], user["org"], "learning_center_system_viewed", user["org"])
        return payload

    def engagement_draft_ai(self, ctx):
        """Stage B local-only Ollama briefing draft over verified Tier 1 MCP summaries (fictional data only)."""
        body = ctx.body or {}
        if set(body) - {"engagement", "cutoff", "focus"} or "engagement" not in body:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send engagement and optional cutoff/focus")
        user, eng, folder = self._engagement(ctx, body.get("engagement"))
        if user["role"] not in ("admin", "analyst", "consultant"):
            raise RequestError(HTTPStatus.FORBIDDEN, "only org admins, analysts, or granted consultants may draft engagement briefings")
        audit_db = self.settings.report_dir / "stage_b_mcp_audit.sqlite"
        audit_db.parent.mkdir(parents=True, exist_ok=True)
        try:
            result = mcp_local.draft_engagement_briefing(
                folder, eng["id"], user["org"], user["role"],
                model=self.settings.local_ollama_model,
                ollama_url=self.settings.local_ollama_url,
                cutoff=body.get("cutoff") or None,
                focus=str(body.get("focus") or "executive_briefing"),
                audit_log_path=audit_db,
            )
        except (ValueError, services.LedgerError) as exc:
            raise RequestError(HTTPStatus.BAD_REQUEST, str(exc)) from None
        self.store.record_view(user["id"], user["org"], "local_ai_draft_requested", eng["id"])
        return result

    def learning_center_create_proposal(self, ctx):
        user = self._ready(ctx)
        if user["organization"]["operator"] or user["role"] not in ("admin", "analyst"):
            raise RequestError(HTTPStatus.FORBIDDEN, "only org admins and analysts submit methodology improvement proposals")
        body = ctx.body or {}
        sys_db, _ = self._system_learning_paths()
        sys_ledger = learning_engine.CalibrationLedger(sys_db)
        try:
            out = sys_ledger.create_improvement_proposal(
                target_area=str(body.get("target_area") or ""),
                problem_identified=str(body.get("problem_identified") or ""),
                supporting_evidence=body.get("supporting_evidence") or [],
                proposed_improvement=str(body.get("proposed_improvement") or ""),
                expected_benefit=str(body.get("expected_benefit") or ""),
                unintended_consequences=str(body.get("unintended_consequences") or ""),
                affected_capabilities=body.get("affected_capabilities") or [],
                required_tests=body.get("required_tests") or [],
                author=user["username"],
                rollback_procedure=str(body.get("rollback_procedure") or ""),
                initial_state=str(body.get("initial_state") or "proposed"),
            )
        except ValueError as exc:
            raise RequestError(HTTPStatus.BAD_REQUEST, str(exc)) from None
        self.store.record_view(user["id"], user["org"], "improvement_proposal_created", out["proposal_id"])
        return out

    def learning_center_transition_proposal(self, ctx):
        user = self._ready(ctx)
        if user["organization"]["operator"] or user["role"] not in ("admin", "analyst"):
            raise RequestError(HTTPStatus.FORBIDDEN, "only authorized human reviewers may transition improvement proposals")
        body = ctx.body or {}
        sys_db, _ = self._system_learning_paths()
        sys_ledger = learning_engine.CalibrationLedger(sys_db)
        try:
            out = sys_ledger.transition_improvement_proposal(
                proposal_id=str(body.get("proposal_id") or ""),
                to_state=str(body.get("to_state") or ""),
                actor=user["username"],
                rationale=str(body.get("rationale") or ""),
                actor_type="human",
                version=body.get("version"),
                test_receipt=body.get("test_receipt"),
            )
        except PermissionError as exc:
            raise RequestError(HTTPStatus.FORBIDDEN, str(exc)) from None
        except ValueError as exc:
            raise RequestError(HTTPStatus.BAD_REQUEST, str(exc)) from None
        self.store.record_view(user["id"], user["org"], "improvement_proposal_transitioned", out["proposal_id"])
        return out

    def policies_charter(self, ctx):
        """TL-GOV-006: Read-only Control-Point Charter and all 11 explicit refusal boundaries."""
        user = self._ready(ctx)
        if user["role"] == "employee":
            raise RequestError(HTTPStatus.FORBIDDEN, "policy charter is for admins, consultants, analysts and operators")
        if ctx.query:
            raise RequestError(HTTPStatus.BAD_REQUEST, "this view takes no parameters")
        org_cfg = config_registry.organization_for(user["org"]) or {}
        profile = org_cfg.get("profile", "consulting")
        return {
            "charter": policies.export_control_charter(user["organization"]["name"], industry_profile=profile),
            "control_points": policies.list_control_points(),
        }

    def engagement_risk(self, ctx):
        """TL-GOV-006: Read-only deterministic prior-window sigma margin risk score for an authorized engagement."""
        user, eng, folder = self._engagement(ctx, (ctx.query.get("engagement") or [""])[0])
        if set(ctx.query) != {"engagement"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose one engagement")
        cutoffs = services.cutoffs(folder)
        if not cutoffs:
            return {"engagement": eng["id"], "cutoff": None, "status": "no_verified_cutoffs", "risk": None}
        latest_cutoff = cutoffs[-1]
        risk = services.margin_risk(folder, latest_cutoff)
        self.store.record_view(user["id"], user["org"], "risk_viewed", eng["id"])
        return {"engagement": eng["id"], "cutoff": latest_cutoff, "status": "ok", "risk": risk}

    def knowledge_promote(self, ctx):
        """TL-CON-007: Promote an independently reviewed, client-data-free item into Institutional Memory."""
        user = self._ready(ctx)
        if user["organization"]["operator"] or user["role"] not in ("admin", "analyst"):
            raise RequestError(HTTPStatus.FORBIDDEN, "only org admins and analysts promote institutional knowledge")
        body = ctx.body or {}
        gate = policies.evaluate_policy_gate({
            "stage": "stage_6",
            "organization": user["org"],
            "action": "promote_methodology",
            "actor_type": "human",
            "human_approved": True,
            "destination": "local_ai",
        })
        if gate["verdict"] != "allow":
            raise RequestError(HTTPStatus.FORBIDDEN, gate["reason"])
        _, kb_db = self._system_learning_paths()
        kb = methods.InstitutionalLibrary(kb_db)
        try:
            out = kb.promote_item(
                knowledge_id=str(body.get("knowledge_id") or ""),
                version=str(body.get("version") or ""),
                content_type=str(body.get("content_type") or ""),
                title=str(body.get("title") or ""),
                business_problem=str(body.get("business_problem") or ""),
                process_area=str(body.get("process_area") or ""),
                industry_profile=str(body.get("industry_profile") or "agnostic"),
                risk_category=str(body.get("risk_category") or ""),
                analytical_method=str(body.get("analytical_method") or ""),
                evidence_requirements=body.get("evidence_requirements") or [],
                body=body.get("body") if isinstance(body.get("body"), dict) else {"summary": str(body.get("body") or "")},
                author=str(body.get("author") or ""),
                approved_by=user["username"],
                actor_type="human",
                supersedes_version=body.get("supersedes_version"),
            )
        except PermissionError as exc:
            raise RequestError(HTTPStatus.FORBIDDEN, str(exc)) from None
        except (ValueError, methods.MethodError) as exc:
            raise RequestError(HTTPStatus.BAD_REQUEST, str(exc)) from None
        self.store.record_view(user["id"], user["org"], "knowledge_promoted", f"{out['knowledge_id']}@{out['version']}")
        return out

    def knowledge_rollback(self, ctx):
        """TL-CON-007: Controlled human rollback of an Institutional Memory version without erasing history."""
        user = self._ready(ctx)
        if user["organization"]["operator"] or user["role"] not in ("admin", "analyst"):
            raise RequestError(HTTPStatus.FORBIDDEN, "only org admins and analysts execute controlled rollback")
        body = ctx.body or {}
        _, kb_db = self._system_learning_paths()
        kb = methods.InstitutionalLibrary(kb_db)
        try:
            versions = kb.rollback_version(
                knowledge_id=str(body.get("knowledge_id") or ""),
                bad_version=str(body.get("bad_version") or ""),
                restore_version=str(body.get("restore_version") or ""),
                actor=user["username"],
                rationale=str(body.get("rationale") or ""),
                actor_type="human",
            )
        except PermissionError as exc:
            raise RequestError(HTTPStatus.FORBIDDEN, str(exc)) from None
        except ValueError as exc:
            raise RequestError(HTTPStatus.BAD_REQUEST, str(exc)) from None
        self.store.record_view(user["id"], user["org"], "knowledge_rolled_back", str(body.get("knowledge_id") or ""))
        return {"knowledge_id": str(body.get("knowledge_id") or ""), "versions": versions}

    @staticmethod
    def _has_mapping(org):
        try:
            intake.load_mapping(org["firm"])
            return True
        except (ValueError, OSError):
            return False

    def runs(self, ctx):
        user, ws = self._runs_admin(ctx)
        if ctx.query:
            raise RequestError(HTTPStatus.BAD_REQUEST, "this view takes no parameters")
        data = orchestrator.summary(ws.folder) if ws is not None and ws.folder.is_dir() else {
            "stages": [{"key": k, "label": v} for k, v in orchestrator.STAGES], "runs": [], "deliveries": [],
            "incoming": [], "time": {"processing_ms": 0, "review_minutes": 0, "correction_minutes": 0}}
        data["can_run"] = ws is not None and self._has_mapping(user["organization"])
        data["intake_folder"] = str(PurePosixPath(user["organization"]["data_folder"]) / intake.FOLDER / "incoming") if ws else None
        return data

    def start_run(self, ctx):
        user, ws = self._runs_admin(ctx)
        if ctx.body:
            raise RequestError(HTTPStatus.BAD_REQUEST, "a run takes no parameters")
        if ws is None or not self._has_mapping(user["organization"]):
            raise RequestError(HTTPStatus.CONFLICT, "this organization has no approved client mapping yet")
        try:
            return orchestrator.run(ws.folder, user["organization"]["firm"], user["username"],
                                    report_dir=self.settings.report_dir, background=True)
        except orchestrator.Busy as exc:
            raise RequestError(HTTPStatus.CONFLICT, str(exc)) from None

    def review_time(self, ctx):
        """Human review and correction minutes, per delivery and step. Never per person."""
        _, ws = self._runs_admin(ctx)
        body = ctx.body or {}
        if ws is None or set(body) != {"delivery", "activity", "minutes"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send delivery, activity and minutes")
        activity, minutes, number = body["activity"], body["minutes"], body["delivery"]
        if activity not in ("review", "correction") or type(minutes) is not int or not 1 <= minutes <= 480 \
                or type(number) is not int:
            raise RequestError(HTTPStatus.BAD_REQUEST, "minutes must be 1 to 480 for review or correction")
        try:
            intake.record_time(ws.folder, number, activity, minutes)
        except LookupError:
            raise RequestError(HTTPStatus.NOT_FOUND, "no such delivery in your organization") from None
        return {"recorded": True}

    def runs_health(self, ctx):
        """Operators see whether runs succeed and how long stages take, never what was delivered."""
        self._operator(ctx)
        found = []
        for org in self.store.organizations():
            if org["operator"]:
                continue
            full = next((u["organization"] for u in self.store.members(org["id"])), None)
            ws = self.workspace(full) if full else None
            health = orchestrator.health(ws.folder) if ws is not None and ws.folder.is_dir() else {"runs": [], "deliveries": {}}
            found.append({"organization": org["id"], "name": org["name"], **health})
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
        if target["role"] == "analyst":
            raise RequestError(HTTPStatus.BAD_REQUEST, "analysts review the whole organization; there is nothing to assign")
        if target["role"] == "consultant":
            raise RequestError(HTTPStatus.BAD_REQUEST, "grant a consultant access to engagements on the Engagements tab")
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
        made = self.store.create_employee(admin["id"], admin["org"], body.get("username"), body.get("name"),
                                          body.get("role") or "employee")
        return {"user": self._public_member(made["user"]), "temporary_password": made["temporary_password"]}

    def reset_member(self, ctx):
        admin = self._org_admin(ctx)
        target = self._member(admin, (ctx.body or {}).get("user"))
        made = self.store.reset_sign_in(admin["id"], target["id"])
        self.sessions.end_user(target["id"])
        self.challenges.end_user(target["id"])
        return {"user": self._public_member(made["user"]), "temporary_password": made["temporary_password"]}

    def disable_member(self, ctx):
        admin = self._org_admin(ctx)
        body = ctx.body or {}
        target = self._member(admin, body.get("user"))
        if not isinstance(body.get("disabled"), bool):
            raise RequestError(HTTPStatus.BAD_REQUEST, "disabled must be true or false")
        updated = self.store.set_disabled(admin["id"], target["id"], body["disabled"])
        if updated["disabled"]:
            self.sessions.end_user(target["id"])
            self.challenges.end_user(target["id"])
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
        made = self.store.create_organization(
            operator["id"], b.get("id"), b.get("name"), b.get("firm"),
            b.get("admin_username"), b.get("admin_name"), b.get("data_folder"),
        )
        return {"organization": made["organization"], "data_folder": made["data_folder"],
                "admin": self._public_member(made["admin"]), "temporary_password": made["temporary_password"]}

    def reset_org_admin(self, ctx):
        operator = self._operator(ctx)
        target = self.store.user(str((ctx.body or {}).get("user", "")))
        if not target or target["role"] != "admin" or target["organization"]["operator"]:
            raise RequestError(HTTPStatus.NOT_FOUND, "no such client-organization admin")
        made = self.store.reset_sign_in(operator["id"], target["id"])
        self.sessions.end_user(target["id"])
        self.challenges.end_user(target["id"])
        return {"user": self._public_member(made["user"]), "temporary_password": made["temporary_password"]}

    def audit(self, ctx):
        self._operator(ctx)
        return {"audit": [dict(e, detail=None) for e in self.store.audit_tail(None, 100)]}

    def config(self, ctx):
        self._operator(ctx)
        return self.settings.public()

    def system_management(self, ctx):
        """Internal System Management Center (operator_admin only, strictly zero client rows)."""
        self._operator(ctx)
        if ctx.query:
            raise RequestError(HTTPStatus.BAD_REQUEST, "this view takes no parameters")
        cfg_summary = config_registry.summary()
        lc_dir = self.settings.data / "learning_center"
        latest = autotest.latest(self.settings.report_dir)
        return {
            "client_data_free": True,
            "config_registry": cfg_summary,
            "manual_mode": {
                "ai_enabled": cfg_summary["platform"]["ai_enabled"],
                "mcp_enabled": cfg_summary["platform"]["mcp_enabled"],
                "manual_fallback_required": cfg_summary["platform"]["manual_fallback_required"],
                "status": "Verified manual-capable (AI & MCP disabled by default)",
            },
            "governance_controls": {
                "control_point_count": policies.list_control_points()["count"],
                "cp_ret_001_enforced": True,
                "cp_ai_002_enforced": True,
                "scorecard_activated_kpis": learning_engine.scorecard_catalog()["activated_kpis"],
            },
            "backup_readiness": {
                "learning_center_present": lc_dir.is_dir(),
                "learning_center_dbs": sorted(p.name for p in lc_dir.glob("*.sqlite")) if lc_dir.is_dir() else [],
                "configured_org_folders": sorted(set(config_registry.data_folders().values())),
            },
            "latest_autotest": {
                "status": latest.get("status") if latest else "not_run",
                "started_at": latest.get("started_at") if latest else None,
            },
            "server": {"started_at": self.started, "code": self.code, "settings": self.settings.public()},
        }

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
            status, error = "error", f"{type(exc).__name__}: run the checks in Terminal to investigate"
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
        ("GET", "/api/verify"): "verify",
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
        ("GET", "/api/runs"): "runs",
        ("POST", "/api/runs"): "start_run",
        ("POST", "/api/runs/review-time"): "review_time",
        ("GET", "/api/admin/runs"): "runs_health",
        ("GET", "/api/reports"): "reports_list",
        ("POST", "/api/reports"): "generate_report",
        ("GET", "/api/reports/detail"): "report_detail",
        ("POST", "/api/reports/status"): "report_status",
        ("POST", "/api/reports/effort"): "report_effort",
        ("POST", "/api/reports/recommend"): "report_recommend",
        ("GET", "/api/reports/briefing"): "report_briefing",
        ("POST", "/api/recommendations"): "recommendation_create",
        ("POST", "/api/recommendations/revise"): "recommendation_revise",
        ("POST", "/api/recommendations/review"): "recommendation_review",
        ("POST", "/api/recommendations/decision"): "recommendation_decision",
        ("POST", "/api/corrections"): "open_correction",
        ("POST", "/api/corrections/event"): "correction_event",
        ("POST", "/api/targets"): "record_target",
        ("GET", "/api/incidents"): "incidents",
        ("POST", "/api/incidents/event"): "incident_event",
        ("GET", "/api/engagements"): "engagement_list",
        ("GET", "/api/engagements/detail"): "engagement_detail",
        ("POST", "/api/engagements/run"): "engagement_run",
        ("POST", "/api/engagements/access"): "engagement_access",
        ("POST", "/api/engagements/finish"): "engagement_finish",
        ("POST", "/api/engagements/create"): "engagement_create",
        ("GET", "/api/engagements/closeout-archive"): "engagement_closeout_archive_status",
        ("POST", "/api/engagements/closeout-archive"): "engagement_record_closeout_archive",
        ("GET", "/api/engagements/outcomes"): "engagement_outcomes",
        ("GET", "/api/engagements/verify"): "engagement_verify",
        ("GET", "/api/engagements/scope"): "engagement_scope",
        ("POST", "/api/engagements/scope/page"): "scope_page",
        ("POST", "/api/engagements/scope/sign"): "scope_sign",
        ("POST", "/api/engagements/scope/deliver"): "scope_deliver",
        ("POST", "/api/engagements/scope/request"): "scope_request",
        ("POST", "/api/engagements/scope/sort"): "scope_sort",
        ("POST", "/api/engagements/scope/answer"): "scope_answer",
        ("POST", "/api/engagements/scope/match"): "scope_match",
        ("POST", "/api/engagements/scope/hours"): "scope_hours",
        ("GET", "/api/packages"): "package_overview",
        ("GET", "/api/methods"): "method_library",
        ("GET", "/api/engagements/implementations"): "engagement_implementations",
        ("POST", "/api/engagements/implementations"): "record_implementation",
        ("GET", "/api/engagements/outcome-evaluations"): "engagement_outcome_evaluations",
        ("POST", "/api/engagements/outcome-evaluations"): "evaluate_engagement_outcome",
        ("GET", "/api/engagements/economics"): "engagement_economics",
        ("POST", "/api/engagements/economics"): "record_engagement_economics",
        ("POST", "/api/engagements/feedback"): "record_engagement_feedback",
        ("POST", "/api/engagements/self-evaluations"): "record_engagement_self_eval",
        ("POST", "/api/engagements/investigations"): "record_engagement_investigation",
        ("GET", "/api/engagements/risk"): "engagement_risk",
        ("POST", "/api/engagements/draft-ai"): "engagement_draft_ai",
        ("GET", "/api/policies/charter"): "policies_charter",
        ("GET", "/api/knowledge"): "knowledge_library",
        ("POST", "/api/knowledge/promote"): "knowledge_promote",
        ("POST", "/api/knowledge/rollback"): "knowledge_rollback",
        ("GET", "/api/learning-center/overview"): "learning_center_overview",
        ("POST", "/api/learning-center/proposals"): "learning_center_create_proposal",
        ("POST", "/api/learning-center/proposals/transition"): "learning_center_transition_proposal",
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
        ("GET", "/api/admin/system-management"): "system_management",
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
    timeout = 30

    def log_request(self, code="-", size="-"):
        # Never log query text, form values or cookies.
        self.log_message("local request · %s", code)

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
        if path in ("/ask-throughline", "/ask-throughline.html"):
            proto = Path(__file__).resolve().parent.parent / "docs" / "prototypes" / "ask-throughline.html"
            if proto.is_symlink() or not proto.is_file():
                raise RequestError(HTTPStatus.NOT_FOUND, "not found")
            csp = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                   "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self._send(
                HTTPStatus.OK, proto.read_bytes(), "text/html; charset=utf-8",
                {"Cache-Control": "no-cache", "Content-Security-Policy": csp},
            )
            return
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
        lengths = self.headers.get_all("Content-Length") or ["0"]
        if (len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit()
                or len(lengths[0]) > 10 or self.headers.get("Transfer-Encoding")):
            self.close_connection = True
            raise RequestError(HTTPStatus.BAD_REQUEST, "invalid request length")
        length = int(lengths[0])
        if length > 4096:
            self.close_connection = True
            raise RequestError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "request body too large")
        raw = self.rfile.read(length) if length else b""
        body = None
        if self.command not in ("GET", "HEAD"):
            # Defense-in-depth CSRF guards: require custom header AND reject any cross-origin browser header.
            if self.headers.get("X-ThroughLine") != "1":
                raise RequestError(HTTPStatus.FORBIDDEN, "missing X-ThroughLine request header")
            port = self.server.server_address[1]
            origin = (self.headers.get("Origin") or "").strip().lower()
            allowed_origins = {f"http://{name}:{port}" for name in ("127.0.0.1", "localhost", "[::1]")}
            if origin and origin not in allowed_origins:
                raise RequestError(HTTPStatus.FORBIDDEN, "cross-origin mutating request refused")
            fetch_site = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
            if fetch_site and fetch_site not in ("same-origin", "none"):
                raise RequestError(HTTPStatus.FORBIDDEN, "cross-site mutating request refused")
            if raw:
                try:
                    body = json.loads(raw.decode("utf-8"))
                except (ValueError, RecursionError):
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
        if user and (user["disabled"] or user["revision"] != app.sessions.revision(sid)):
            app.sessions.end(sid)
            user = None
        try:
            query = parse_qs(parts.query, keep_blank_values=True, max_num_fields=24)
        except ValueError:
            raise RequestError(HTTPStatus.BAD_REQUEST, "too many parameters") from None
        if any(len(values) != 1 for values in query.values()):
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose one value per parameter")
        return Context(query, body, user, sid if user else None)

    def _handle(self):
        start = time.perf_counter()
        route = "invalid"
        try:
            parts = urlsplit(self.path)
            route = parts.path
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
        except (ValueError, sqlite3.Error, OSError):
            self._json(HTTPStatus.CONFLICT, {"error": "Verification held. Ask the organization admin to check the "
                                          "saved reports and source history before retrying.", "status": 409})
        except Exception as exc:  # noqa: BLE001
            self.log_message("unexpected error: %s", type(exc).__name__)
            self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "unexpected server error", "status": 500})
        finally:
            self.server.timings.append((route, time.perf_counter() - start))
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
