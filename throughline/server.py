"""A local web server for the fictional analyst workspace.

Start it with `python3 -m throughline serve`. It reads the files that
`demo` and `ingest` already built and verified; it never changes them.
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

from . import access, autotest, database, history, report, results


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
    """Read the verified fictional files and cache each screened snapshot until a file changes."""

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


class App:
    """Route API requests. Data routes are read-only and filtered to the user's scopes."""

    def __init__(self, settings, workspace=None, directory=None):
        self.settings = settings
        self.workspace = workspace or Workspace(settings.data)
        self.directory = directory or access.Directory.load(settings.directory)
        self.sessions = access.Sessions(settings.session_minutes)
        self.started = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.job = {"running": False, "started_at": None, "finished_at": None, "status": None, "error": None}
        self._job_lock = threading.Lock()
        self.base_url = None

    # ---- who is asking -----------------------------------------------------
    def _org(self, user):
        return self.directory.orgs[user["org"]]

    def _signed_in(self, ctx):
        if not ctx.user:
            raise RequestError(HTTPStatus.UNAUTHORIZED, "sign in first")
        return ctx.user

    def _scopes(self, ctx, data):
        user = self._signed_in(ctx)
        return self.directory.allowed(user, data["batch"]["firm"], [s["scope"] for s in data["scopes"]])

    def _visible(self, ctx, as_of=None):
        data = self.workspace.snapshot(as_of)
        return restrict(data, self._scopes(ctx, data))

    def _operator(self, ctx):
        user = self._signed_in(ctx)
        if not (self._org(user)["operator"] and user["role"] == "admin"):
            raise RequestError(HTTPStatus.FORBIDDEN, "only ThroughLine operator admins can see or run the auto-tests")
        return user

    def _org_admin(self, ctx):
        user = self._signed_in(ctx)
        if user["role"] != "admin" or self._org(user)["operator"]:
            raise RequestError(HTTPStatus.FORBIDDEN, "only your organization's admin can manage members")
        return user

    def _me(self, user):
        org = self._org(user)
        scopes = []
        if self.workspace.ready()["data"]:
            data = self.workspace.snapshot()
            scopes = self.directory.allowed(user, data["batch"]["firm"], [s["scope"] for s in data["scopes"]])
        return {"id": user["id"], "name": user["name"], "role": user["role"],
                "organization": {"id": org["id"], "name": org["name"], "operator": org["operator"]},
                "scopes": scopes, "can_manage_members": user["role"] == "admin" and not org["operator"],
                "can_run_autotests": user["role"] == "admin" and org["operator"]}

    # ---- session routes ----------------------------------------------------
    def health(self, ctx):
        return {"status": "ok", "fictional": True, "started_at": self.started, **self.workspace.ready()}

    def directory_list(self, ctx):
        return {"note": "Fictional practice accounts. Not authentication.", "organizations": self.directory.public()}

    def sign_in(self, ctx):
        user = self.directory.user(str((ctx.body or {}).get("user", "")))
        if not user:
            raise RequestError(HTTPStatus.BAD_REQUEST, "choose a fictional user from the directory")
        if ctx.sid:
            self.sessions.end(ctx.sid)
        ctx.set_cookie = self.sessions.start(user["id"])
        return self._me(user)

    def sign_out(self, ctx):
        if ctx.sid:
            self.sessions.end(ctx.sid)
        ctx.set_cookie = ""
        return {"signed_out": True}

    def me(self, ctx):
        return self._me(self._signed_in(ctx))

    # ---- data routes -------------------------------------------------------
    def _as_of(self, ctx):
        return ctx.query.get("as_of", [""])[0] or None

    def cutoffs(self, ctx):
        """Dates only: import receipts count every scope, so they stay out of the browser."""
        self._signed_in(ctx)
        if not self.workspace.ready()["data"] or not self._visible(ctx)["scopes"]:
            return {"latest": None, "history": []}
        latest = self.workspace.snapshot()["batch"]["stop_exclusive"][:10]
        return {"latest": latest, "history": [r["stop_exclusive"][:10] for r in self.workspace.cutoffs()]}

    def snapshot(self, ctx):
        return self._visible(ctx, self._as_of(ctx))

    def scopes(self, ctx):
        data = self._visible(ctx, self._as_of(ctx))
        maintenance = {r["scope"] for r in data["weekly"]}
        return {"scopes": [dict(s, title=report.TITLES.get(s["scope"], s["scope"]), maintenance=s["scope"] in maintenance)
                           for s in data["scopes"]]}

    def _scope(self, ctx, data, kind):
        scope = ctx.query.get("scope", [""])[0]
        if not scope:
            raise RequestError(HTTPStatus.BAD_REQUEST, "scope is required")
        full = self.workspace.snapshot(self._as_of(ctx))
        if scope in {s["scope"] for s in full["scopes"]} and scope not in {s["scope"] for s in data["scopes"]}:
            raise RequestError(HTTPStatus.FORBIDDEN, f"{scope} is not assigned to you")
        allowed = sorted({r["scope"] for r in data[kind]})
        return _choice(ctx.query, "scope", allowed)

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
        result = dict(self.workspace.review(scope, as_of), scope=scope)
        level, text = observation([r["median_h"] for r in reversed(result["rows"])])
        result["observation"] = {"level": level, "text": text}
        return result

    # ---- organization admin routes ----------------------------------------
    def members(self, ctx):
        admin = self._org_admin(ctx)
        data = self.workspace.snapshot()
        scopes = self.directory.allowed(admin, data["batch"]["firm"], [s["scope"] for s in data["scopes"]])
        return {"organization": self._org(admin)["name"], "properties": scopes,
                "members": [{k: m[k] for k in ("id", "name", "role", "scopes")} for m in self.directory.members(admin)],
                "note": "Changes last until the server restarts."}

    def assign(self, ctx):
        admin = self._org_admin(ctx)
        data = self.workspace.snapshot()
        body = ctx.body or {}
        updated = self.directory.assign(admin, str(body.get("user", "")), body.get("scopes"),
                                        data["batch"]["firm"], [s["scope"] for s in data["scopes"]])
        return {k: updated[k] for k in ("id", "name", "role", "scopes")}

    # ---- operator admin routes ---------------------------------------------
    def config(self, ctx):
        self._operator(ctx)
        return self.settings.public()

    def reports(self, ctx):
        self._operator(ctx)
        return {"job": dict(self.job), "reports": autotest.list_reports(self.settings.report_dir)}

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
            status = autotest.run(self.settings, url=self.base_url)["status"]
        except Exception as exc:  # noqa: BLE001 - surface any runner crash to the admin panel
            status, error = "error", f"{type(exc).__name__}: {exc}"
        with self._job_lock:
            self.job.update(running=False, status=status, error=error,
                            finished_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))

    ROUTES = {
        ("GET", "/api/health"): "health",
        ("GET", "/api/directory"): "directory_list",
        ("POST", "/api/session"): "sign_in",
        ("DELETE", "/api/session"): "sign_out",
        ("GET", "/api/me"): "me",
        ("GET", "/api/cutoffs"): "cutoffs",
        ("GET", "/api/snapshot"): "snapshot",
        ("GET", "/api/scopes"): "scopes",
        ("GET", "/api/maintenance"): "maintenance",
        ("GET", "/api/monthly"): "monthly",
        ("GET", "/api/review"): "review",
        ("GET", "/api/org/members"): "members",
        ("PUT", "/api/org/members"): "assign",
        ("GET", "/api/admin/config"): "config",
        ("GET", "/api/admin/reports"): "reports",
        ("GET", "/api/admin/reports/latest"): "latest_report",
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
        except access.AccessError as exc:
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
        user = app.directory.user(user_id) if user_id else None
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
