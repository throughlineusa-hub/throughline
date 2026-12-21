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
from . import intake, orchestrator, report, reports, results, sample, verification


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
        if employees_only and target["role"] not in ("employee", "analyst"):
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
                "can_view_runs": user["role"] == "admin" and not org["operator"],
                "can_view_reports": bool(scopes) and user["role"] in ("admin", "analyst") and not org["operator"],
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
        ctx.set_cookie = self.sessions.start(user_id, revision=revision)
        self.store.record_sign_in(user_id)
        return profile

    def _rotate(self, ctx, user_id):
        self.sessions.end_user(user_id)
        self.challenges.end_user(user_id)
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

    def reports_list(self, ctx):
        user, ws, allowed = self._reports_user(ctx)
        if ctx.query:
            raise RequestError(HTTPStatus.BAD_REQUEST, "this view takes no parameters")
        found = reports.listing(ws.folder)
        firm = user["organization"]["firm"]
        found["reports"] = [r for r in found["reports"] if not set(r["scopes"]) - set(allowed)]
        found.update(cutoffs=[r["stop_exclusive"][:10] for r in ws.cutoffs()], scopes=allowed,
                     can_generate=user["role"] == "admin", can_review=user["role"] == "analyst",
                     efficiency=reports.efficiency(ws.folder), firm=firm)
        return found

    def generate_report(self, ctx):
        user, ws, allowed = self._reports_user(ctx)
        if user["role"] != "admin":
            raise RequestError(HTTPStatus.FORBIDDEN, "only your organization's admin prepares report drafts")
        body = ctx.body or {}
        if set(body) != {"cutoff"} or not isinstance(body["cutoff"], str):
            raise RequestError(HTTPStatus.BAD_REQUEST, "send the reporting cutoff only")
        return self._report_call(reports.generate, ws.folder, user["organization"]["firm"], body["cutoff"], allowed)

    def report_detail(self, ctx):
        user, ws, allowed = self._reports_user(ctx)
        rid, version = self._report_ref(ctx, ctx.query)
        found = self._report_call(reports.detail, ws.folder, rid, version)
        if found["firm"] != user["organization"]["firm"] or set(found["scopes"]) - set(allowed):
            raise RequestError(HTTPStatus.NOT_FOUND, "no such report version")
        return self._with_moves(user, found)

    @staticmethod
    def _with_moves(user, found):
        """The review buttons this person may press now; the server still checks each one."""
        found["moves"] = sorted(to for (frm, to), role in reports.MOVES.items()
                                if frm == found["state"] and role == user["role"])
        return found

    def report_status(self, ctx):
        user, ws, allowed = self._reports_user(ctx)
        body = ctx.body or {}
        if set(body) - {"id", "version", "to", "note"} or body.get("to") not in reports.STATES:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send id, version, to and an optional note")
        rid, version = self._report_ref(ctx, body)
        return self._with_moves(user, self._report_call(
            reports.move, ws.folder, rid, version, body["to"], user["role"], user["username"],
            user["organization"]["firm"], allowed, body.get("note")))

    def report_recommend(self, ctx):
        user, ws, allowed = self._reports_user(ctx)
        body = ctx.body or {}
        if set(body) - {"id", "version", "finding", "text"} or "text" not in body:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send id, version, text and an optional finding")
        rid, version = self._report_ref(ctx, body)
        found = self._report_call(reports.detail, ws.folder, rid, version)
        if found["firm"] != user["organization"]["firm"] or set(found["scopes"]) - set(allowed):
            raise RequestError(HTTPStatus.NOT_FOUND, "no such report version")
        return self._with_moves(user, self._report_call(reports.recommend, ws.folder, rid, version, user["role"],
                                                        user["username"], body.get("finding"), body["text"]))

    def report_effort(self, ctx):
        user, ws, allowed = self._reports_user(ctx)
        body = ctx.body or {}
        if set(body) != {"id", "version", "activity", "minutes"}:
            raise RequestError(HTTPStatus.BAD_REQUEST, "send id, version, activity and minutes")
        rid, version = self._report_ref(ctx, body)
        found = self._report_call(reports.detail, ws.folder, rid, version)
        if set(found["scopes"]) - set(allowed):
            raise RequestError(HTTPStatus.NOT_FOUND, "no such report version")
        return self._with_moves(user, self._report_call(reports.record_effort, ws.folder, rid, version,
                                                        body["activity"], body["minutes"]))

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
        self.challenges.end_user(target["id"])
        return {"user": self._public_member(made["user"]), "temporary_password": made["temporary_password"]}

    def audit(self, ctx):
        self._operator(ctx)
        return {"audit": [dict(e, detail=None) for e in self.store.audit_tail(None, 100)]}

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
            # A custom header forces a browser preflight, so another site cannot send this request.
            if self.headers.get("X-ThroughLine") != "1":
                raise RequestError(HTTPStatus.FORBIDDEN, "missing X-ThroughLine request header")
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
