"""Keep the local workspace up, on this computer only.

The keep-alive checks the server's health every few seconds. It starts the server
when nothing is listening, restarts a server it started after a crash or after
three failed checks in a row, and writes every outage and restart to the report
folder on this device. Nothing is sent anywhere else.

    python3 -m throughline keepalive install    # macOS: start now and at every login
    python3 -m throughline keepalive status
    python3 -m throughline keepalive uninstall
    python3 -m throughline keepalive run        # the same loop in this terminal

It never changes data, history or reports, so the automation backtest rule
(automation-rule.md) does not apply to it.
"""

import hashlib
import json
import os
import plistlib
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .database import ROOT

try:
    import fcntl
except ImportError:  # Windows has no fcntl; the lock below uses msvcrt there
    fcntl = None


LABEL = "com.throughline.workspace"
CHECK_SECONDS = 10
FAILURES = 3              # failed checks in a row before a running server counts as down
START_SECONDS = 120       # the server repeats the data check before it serves
BACKOFF = (0, 10, 30, 60, 120, 300)
STABLE_SECONDS = 600      # healthy this long and the restart backoff starts again from zero
KEEP_EVENTS = 500
LOG_BYTES = 5_000_000
PACKAGE = Path(__file__).resolve().parent


def code_version(package=PACKAGE):
    """A short fingerprint of the server code on disk, to spot a server running older code."""
    digest = hashlib.sha256()
    for path in sorted(package.rglob("*")):
        if path.is_file() and path.suffix in {".py", ".sql", ".css", ".js", ".html"}:
            digest.update(path.relative_to(package).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()[:12]


def run_folder(releases=None):
    """Phase 3E: the server runs from the release that passed the pre-release check, if there is one."""
    from . import release
    return release.current(releases or release.RELEASES) or ROOT


def _now():
    return datetime.now(timezone.utc)


def _iso(moment):
    return moment.isoformat(timespec="seconds")


def folder_for(settings):
    return settings.report_dir / "uptime"


def plist_path():
    return Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"


class AlreadyRunning(RuntimeError):
    pass


class Keeper:
    """One health check at a time; `check()` is the whole decision and is easy to test."""

    def __init__(self, settings, interval=CHECK_SECONDS, failures=FAILURES, backoff=BACKOFF,
                 start_seconds=START_SECONDS, stable_seconds=STABLE_SECONDS, command=None, probe_seconds=5,
                 releases=None):
        self.settings = settings
        self.releases = releases  # None: the project's build/release folder
        self.probe_seconds = probe_seconds
        self.interval, self.failures, self.backoff = interval, failures, backoff
        self.start_seconds, self.stable_seconds = start_seconds, stable_seconds
        host = settings.host.strip("[]")
        self.host = host
        shown = f"[{host}]" if ":" in host else host
        self.url = f"http://{shown}:{settings.port}"
        self.command = command or [sys.executable, "-m", "throughline", "serve"]
        self.folder = folder_for(settings)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.child = None
        self.echo = False             # print events too (the login agent's log); off in tests and auto-tests
        self.misses = 0
        self.restarts = []            # times this keeper started a server after the first time
        self.attempts = []            # recent start attempts, for the backoff
        self.started_servers = 0
        self.next_start = 0.0
        self.healthy_since = None
        self.down_since = None
        self.notes = set()            # conditions already logged, so a long outage is one event
        self.served_code = None
        self.ever_up = False
        self.state = "starting"
        self.started_at = _now()
        self._lock = None
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    # ---- records on this device -------------------------------------------------
    def log(self, event, detail=""):
        entry = {"at": _iso(_now()), "event": event, "detail": detail}
        path = self.folder / "events.jsonl"
        with path.open("a", encoding="utf-8") as out:
            out.write(json.dumps(entry) + "\n")
        lines = path.read_text(encoding="utf-8").splitlines()
        if len(lines) > KEEP_EVENTS * 2:
            path.write_text("\n".join(lines[-KEEP_EVENTS:]) + "\n", encoding="utf-8")
        if self.echo:
            print(f"{entry['at']} {event}{': ' + detail if detail else ''}", flush=True)
        return entry

    def write_status(self):
        disk = code_version()
        day_ago = time.time() - 86400
        self.restarts = [t for t in self.restarts if t > day_ago]
        status = {
            "keeper_pid": os.getpid(), "keeper_started_at": _iso(self.started_at), "checked_at": _iso(_now()),
            "url": self.url, "state": self.state,
            "since": _iso(self.down_since or self.healthy_since or self.started_at),
            "owner": "keep-alive" if self._child_alive() else ("another process" if self.state == "up" else None),
            "server_pid": self.child.pid if self._child_alive() else None,
            "served_code": self.served_code, "disk_code": disk,
            "out_of_date": bool(self.served_code and self.served_code != disk),
            "restarts_24h": sum(1 for t in self.restarts if t > day_ago),
            "check_seconds": self.interval, "failures_before_restart": self.failures,
        }
        temp = self.folder / "status.json.tmp"
        temp.write_text(json.dumps(status, indent=1), encoding="utf-8")
        temp.replace(self.folder / "status.json")
        return status

    def _note_once(self, key, event, detail=""):
        if key not in self.notes:
            self.notes.add(key)
            self.log(event, detail)

    # ---- probes ----------------------------------------------------------------------
    def probe(self):
        """Return (healthy, code, listening)."""
        try:
            with self._opener.open(self.url + "/api/health", timeout=self.probe_seconds) as response:
                body = json.loads(response.read().decode("utf-8"))
                ok = response.status == 200 and body.get("status") == "ok" and body.get("fictional") is True
                return ok, body.get("code"), True
        except (urllib.error.URLError, OSError, ValueError) as exc:
            reason = getattr(exc, "reason", exc)
            refused = isinstance(reason, ConnectionRefusedError) or isinstance(exc, ConnectionRefusedError)
            return False, None, not refused and self._listening()

    def _listening(self):
        family = socket.AF_INET6 if ":" in self.host else socket.AF_INET
        with socket.socket(family, socket.SOCK_STREAM) as sock:
            sock.settimeout(1)
            return sock.connect_ex((self.host, self.settings.port)) == 0

    def _child_alive(self):
        return self.child is not None and self.child.poll() is None

    # ---- the server this keeper starts -----------------------------------------------
    def _start_server(self):
        log = self.folder / "server.log"
        if log.is_file() and log.stat().st_size > LOG_BYTES:
            log.replace(self.folder / "server.log.1")
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONDONTWRITEBYTECODE="1")
        env.update(settings_env(self.settings))  # the server it starts uses exactly the settings it watches
        with log.open("ab") as out:
            self.cwd = run_folder(self.releases)
            self.child = subprocess.Popen(self.command, cwd=self.cwd, env=env, stdout=out, stderr=subprocess.STDOUT,
                                          stdin=subprocess.DEVNULL)
        if self.started_servers:
            self.restarts.append(time.time())
        self.attempts.append(time.time())
        self.started_servers += 1
        self.log("server_started", f"process {self.child.pid} from "
                                   f"{'release ' + self.cwd.name if self.cwd != ROOT else 'the project folder'}; "
                                   "waiting for it to answer")
        deadline = time.monotonic() + self.start_seconds
        while time.monotonic() < deadline:
            if self.child.poll() is not None:
                break
            healthy, code, _ = self.probe()
            if healthy:
                return self._up(code)
            time.sleep(0.25)
        tail = self._log_tail()
        self._stop_child()
        self.state = "down"
        self.down_since = self.down_since or _now()
        self.log("start_failed", f"the server did not start answering within {self.start_seconds} s. "
                                 f"Last output: {tail}")
        return False

    def _log_tail(self):
        log = self.folder / "server.log"
        if not log.is_file():
            return "none"
        lines = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()
        return " | ".join(lines[-3:])[-400:] or "none"

    def _stop_child(self):
        if not self.child:
            return
        if self.child.poll() is None:
            self.child.terminate()
            try:
                self.child.wait(10)
            except subprocess.TimeoutExpired:
                self.child.kill()
                self.child.wait(5)
        self.child = None

    def _up(self, code):
        if self.state != "up":
            if not self.ever_up:
                if self._child_alive():
                    self.log("up", "the keep-alive started the server and it is answering")
                else:
                    self.log("adopted", "a server started elsewhere is already answering; watching it")
            else:
                seconds = round((_now() - (self.down_since or _now())).total_seconds())
                self.log("recovered", f"answering again after {seconds} s")
        self.ever_up = True
        self.state, self.misses, self.down_since = "up", 0, None
        self.healthy_since = self.healthy_since or _now()
        self.notes.discard("port_busy")
        self.notes.discard("outage")
        self.served_code = code
        if code and code != code_version(run_folder(self.releases) / "throughline"):
            self._note_once("out_of_date", "out_of_date", "the server is running older code than the files on "
                                                          "disk; restart it to use the latest version")
        else:
            self.notes.discard("out_of_date")
        return True

    def _schedule_start(self):
        """Start now, or after a growing pause if starts keep failing (so a broken setting cannot spin)."""
        now = time.monotonic()
        if self.next_start:
            if now < self.next_start:
                return False
        else:
            recent = [t for t in self.attempts if t > time.time() - self.stable_seconds]
            wait = self.backoff[min(len(recent), len(self.backoff) - 1)]
            if wait:
                self.next_start = now + wait
                self.log("waiting", f"{len(recent)} start(s) in the last {self.stable_seconds // 60} minutes; "
                                    f"next try in {wait} s")
                return False
        self.next_start = 0.0
        return self._start_server()

    def _release_request(self):
        """A release that passed the pre-release check asks for a restart. Only this keeper's own server restarts."""
        from . import release
        root = self.releases or release.RELEASES
        request = root / release.REQUEST
        if request.is_symlink() or not request.is_file():
            return False
        try:
            name = json.loads(request.read_text(encoding="utf-8")).get("release", "")
        except (OSError, ValueError):
            name = ""
        request.unlink()
        if not self._child_alive():
            self.log("release_waiting", f"release {name} is installed; the server here was not started by this "
                                        "keep-alive, so restart it yourself to use the new release")
            return False
        self.log("release", f"release {name} passed the pre-release check; restarting the server this keep-alive started")
        self._stop_child()
        self.attempts = []
        return True

    # ---- one health check --------------------------------------------------------------
    def check(self):
        if self._release_request():
            self.state = "down"
            self.down_since = _now()
            started = self._start_server()
            self.write_status()
            return started
        if self.child is not None and self.child.poll() is not None:
            code = self.child.returncode
            self.child = None
            self.healthy_since = None
            if self.state == "up":
                self.down_since = _now()
            self.state = "down"
            self.log("server_exited", f"the server stopped (exit code {code}); restarting")
            started = self._schedule_start()
            self.write_status()
            return started
        healthy, code, listening = self.probe()
        if healthy:
            self._up(code)
            if self.healthy_since and (_now() - self.healthy_since).total_seconds() > self.stable_seconds:
                self.attempts = []  # stable again: the next restart is immediate
            self.write_status()
            return True
        self.misses += 1
        self.healthy_since = None
        if not listening and not self._child_alive():
            # Nothing is answering on the port: the server is not running. Start it now.
            if self.state == "up":
                self.down_since = _now()
                self.log("outage", "nothing is listening on the port; the server stopped")
            self.state = "down"
            self.down_since = self.down_since or _now()
            self._schedule_start()
            self.write_status()
            return self.state == "up"
        if self.misses < self.failures:
            self.write_status()
            return False
        if self.state == "up":
            self.down_since = _now() - timedelta(seconds=self.interval * (self.failures - 1))
        self.state = "down"
        self._note_once("outage", "outage", f"{self.misses} failed health checks in a row")
        if self._child_alive():
            self.log("restarting", "the server this keep-alive started is not answering; stopping it")
            self._stop_child()
            self._schedule_start()
        else:
            # A process this keep-alive did not start holds the port. Never stop someone else's program.
            self._note_once("port_busy", "port_busy", f"another program holds port {self.settings.port} but does "
                                                      "not answer; stop it so the keep-alive can start the server")
        self.write_status()
        return self.state == "up"

    # ---- the loop -----------------------------------------------------------------------
    def claim(self):
        handle = (self.folder / "keeper.lock").open("w")
        try:
            if fcntl:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            else:
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            handle.close()
            raise AlreadyRunning("another keep-alive is already watching this workspace") from None
        handle.write(str(os.getpid()))
        handle.flush()
        self._lock = handle

    def release(self):
        self._stop_child()
        if self._lock:
            self._lock.close()
            self._lock = None

    def run(self, stop=None):
        stop = stop or threading.Event()
        self.echo = True
        self.claim()
        for sig in (signal.SIGTERM, signal.SIGINT, getattr(signal, "SIGHUP", signal.SIGINT)):
            if threading.current_thread() is threading.main_thread():
                signal.signal(sig, lambda *_: stop.set())
        self.log("keeper_started", f"checking {self.url} every {self.interval} s")
        try:
            while not stop.is_set():
                try:
                    self.check()
                except Exception as exc:  # noqa: BLE001 - the keep-alive itself must not stop
                    self.log("keeper_error", f"{type(exc).__name__}: {exc}")
                stop.wait(self.interval)
        finally:
            owned = self._child_alive()
            self.release()
            self.state = "stopped"
            self.write_status()
            self.log("keeper_stopped", "stopped the server it started" if owned else "the server was not its own")


def settings_env(settings):
    return {
        "THROUGHLINE_HOST": settings.host, "THROUGHLINE_PORT": str(settings.port),
        "THROUGHLINE_DATA": str(settings.data), "THROUGHLINE_DIRECTORY": str(settings.directory),
        "THROUGHLINE_ACCOUNTS": str(settings.accounts), "THROUGHLINE_REPORT_DIR": str(settings.report_dir),
        "THROUGHLINE_SESSION_MINUTES": str(settings.session_minutes),
        "THROUGHLINE_AUTOTEST_MINUTES": str(settings.autotest_minutes),
        "THROUGHLINE_VERIFY_ON_START": "1" if settings.verify_on_start else "0",
    }


def read(settings, limit=50):
    """Status and recent events for the operator's Issues panel and the status command."""
    folder = folder_for(settings)
    status, events = None, []
    try:
        status = json.loads((folder / "status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    try:
        lines = (folder / "events.jsonl").read_text(encoding="utf-8").splitlines()[-limit:]
        events = [json.loads(line) for line in reversed(lines) if line.strip()]
    except (OSError, ValueError):
        pass
    if status:
        checked = datetime.fromisoformat(status["checked_at"])
        age = (_now() - checked).total_seconds()
        status["keeper_running"] = status["state"] != "stopped" and age < 3 * status["check_seconds"] + 30
        status["checked_seconds_ago"] = round(age)
    return {"status": status, "events": events, "installed": plist_path().is_file() if sys.platform == "darwin" else None,
            "disk_code": code_version()}


# ---- macOS login agent -------------------------------------------------------------
def agent(settings):
    """The LaunchAgent definition: start at login, and start again if the keep-alive itself stops."""
    folder = folder_for(settings)
    env = {"PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1",
           "PATH": os.pathsep.join([str(Path(sys.executable).parent), "/usr/bin", "/bin", "/usr/sbin", "/sbin"])}
    # Session variables at install time keep the same settings; .env is still read by the server.
    env.update({k: v for k, v in os.environ.items() if k.startswith("THROUGHLINE_")})
    return {
        "Label": LABEL,
        "ProgramArguments": [sys.executable, "-m", "throughline", "keepalive", "run"],
        "WorkingDirectory": str(ROOT),
        "EnvironmentVariables": env,
        "RunAtLoad": True,
        "KeepAlive": True,
        "ThrottleInterval": 10,
        "StandardOutPath": str(folder / "keeper.log"),
        "StandardErrorPath": str(folder / "keeper.log"),
    }


def _launchctl(*args):
    return subprocess.run(["launchctl", *args], capture_output=True, text=True, timeout=30)


def install(settings):
    if sys.platform != "darwin":
        raise ValueError("install is for macOS. Elsewhere, run python3 -m throughline keepalive run in a terminal "
                         "that stays open (see docs/running-on-different-machines.md).")
    folder_for(settings).mkdir(parents=True, exist_ok=True)
    path = plist_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    domain = f"gui/{os.getuid()}"
    _launchctl("bootout", f"{domain}/{LABEL}")  # replace an older copy; an error here only means none was loaded
    with path.open("wb") as out:
        plistlib.dump(agent(settings), out)
    done = _launchctl("bootstrap", domain, str(path))
    if done.returncode:
        raise ValueError(f"launchctl could not start the keep-alive: {(done.stderr or done.stdout).strip()}")
    return path


def uninstall(settings):
    if sys.platform != "darwin":
        raise ValueError("uninstall is for macOS; stop python3 -m throughline keepalive run with Ctrl+C")
    _launchctl("bootout", f"gui/{os.getuid()}/{LABEL}")
    path = plist_path()
    existed = path.is_file()
    if existed:
        path.unlink()
    return existed


def loaded():
    if sys.platform != "darwin":
        return None
    return _launchctl("print", f"gui/{os.getuid()}/{LABEL}").returncode == 0
