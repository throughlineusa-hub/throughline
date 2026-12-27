"""Phase 3E: a local pre-release check before new code replaces the running workspace.

    python3 -m throughline release

1. Runs the full unit and acceptance suite, the documentation checks, and three backtests:
   the reporting and monitoring workflows on a disposable copy of the live organization's
   workspace, plus the whole intake pipeline on a fresh fictional firm. Each workflow already
   runs three backtests in disposable copies before its live step; a failed one fails the release.
2. Only if everything passes: copies the code to build/release/<name>/, points
   build/release/CURRENT at it and asks the keep-alive to restart the server it started.
   The keep-alive runs the server from the current release, so edits in the project folder never
   reach the running workspace until they pass this check.
3. If anything fails: the running workspace is left alone and a device-only issue report is
   written to <report folder>/releases/. Nothing is sent anywhere.

There is no option to skip a check.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from .database import ROOT

RELEASES = ROOT / "build" / "release"
CURRENT = "CURRENT"
REQUEST = "restart-request.json"
KEEP = 3
IGNORE = shutil.ignore_patterns(".git", "build", "__pycache__", "client-data", "private", ".env", ".env.*",
                                "*.pem", "*.key", ".DS_Store", "*.pyc")
SKIP_TOP = {"discovery"}  # raw interview folders never travel with code; discovery Markdown is checked in place


def _now():
    return datetime.now(timezone.utc)


def current(root=RELEASES):
    """The release folder the keep-alive should run, or None to run the project folder."""
    marker = root / CURRENT
    if marker.is_symlink() or not marker.is_file():
        return None
    name = marker.read_text(encoding="utf-8").strip()
    folder = root / name
    if not name or "/" in name or name.startswith(".") or folder.is_symlink() or not (folder / "throughline").is_dir():
        return None
    return folder


def _command(name, args, timeout):
    started = time.monotonic()
    try:
        done = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, timeout=timeout,
                              env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        ok, tail = done.returncode == 0, (done.stdout + done.stderr).strip()[-1500:]
    except subprocess.TimeoutExpired:
        ok, tail = False, f"did not finish within {timeout} s"
    return {"check": name, "status": "pass" if ok else "fail", "seconds": round(time.monotonic() - started, 1),
            "detail": "" if ok else tail}


def _backtests(settings):
    """Three backtests of the new code: on a copy of the live workspace, then the whole new pipeline."""
    from . import automation, messy, orchestrator, pipeline
    started = time.monotonic()
    found = []
    with tempfile.TemporaryDirectory(prefix="throughline-release-") as temp:
        live = settings.data
        if (live / "history.sqlite").is_file():
            copy = Path(temp) / "live-copy"
            shutil.copytree(live, copy, ignore=shutil.ignore_patterns("*.lock", "accounts.sqlite", "practice-logins.md",
                                                                       "incoming", "uptime", "issues", "*-journal", "*-wal", "*-shm"))
            done = automation.run(copy, "Release check", monitor=True)
            watch = done.get("monitoring") or {}
            passed = [b for b in done.get("backtests", []) if b["status"] == "pass"]
            if done["status"] != "success" or (watch and watch.get("status") != "success"):
                found.append(f"live-workspace copy: {done['message']} {watch.get('message', '')}".strip())
            elif len(passed) != len(automation.BACKTESTS):
                found.append("live-workspace copy: fewer than three backtests passed")
        fresh = Path(temp) / "fresh"
        pipeline.demo(fresh)
        messy.prepare(fresh / "intake" / "incoming")
        run = orchestrator.run(fresh, "FICTIONAL", "Release check")
        if run["status"] != "success" or run["new_alerts"] != 6:
            found.append(f"intake pipeline on a fresh fictional firm: {run['message']}")
    return {"check": "Three backtests (live-workspace copy and fresh intake pipeline)",
            "status": "fail" if found else "pass", "seconds": round(time.monotonic() - started, 1),
            "detail": " | ".join(found)}


def _record(settings, result):
    folder = settings.report_dir / "releases"
    folder.mkdir(parents=True, exist_ok=True)
    stem = folder / f"release-{result['started_at'].replace(':', '').replace('-', '')[:15]}-{result['status']}"
    stem.with_suffix(".json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    lines = [f"# Release check: {result['status']}", "", f"Code version {result['code']} · {result['started_at']}", ""]
    lines += [f"- {c['check']}: {c['status']} ({c['seconds']} s)" for c in result["checks"]]
    for c in result["checks"]:
        if c["status"] != "pass":
            lines += ["", f"## {c['check']}", "", "```", c["detail"] or "(no output)", "```"]
    lines += ["", result["outcome"], "", "This report stays on this computer."]
    stem.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return stem.with_suffix(".md")


def _install(code, root=RELEASES):
    root.mkdir(parents=True, exist_ok=True)
    name, n = f"{_now():%Y%m%dT%H%M%SZ}-{code}", 1
    while (root / name).exists():
        n += 1
        name = f"{_now():%Y%m%dT%H%M%SZ}-{code}-{n}"
    staging = root / f".{name}"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir()
    for entry in ROOT.iterdir():
        if entry.name in SKIP_TOP or IGNORE(str(ROOT), [entry.name]):
            continue
        target = staging / entry.name
        if entry.is_dir() and not entry.is_symlink():
            shutil.copytree(entry, target, ignore=IGNORE)
        elif entry.is_file() and not entry.is_symlink():
            shutil.copy2(entry, target)
    staging.replace(root / name)
    marker = root / f".{CURRENT}"
    marker.write_text(name + "\n", encoding="utf-8")
    marker.replace(root / CURRENT)
    request = root / f".{REQUEST}"
    request.write_text(json.dumps({"release": name, "requested_at": _now().isoformat(timespec="seconds")}) + "\n",
                       encoding="utf-8")
    request.replace(root / REQUEST)
    olds = sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".") and p.name != name)
    for old in olds[:-(KEEP - 1)] if KEEP > 1 else olds:
        shutil.rmtree(old)
    return name


def run(settings, checks=None, root=RELEASES):
    """Run every pre-release check; install the release only if all pass."""
    from .keepalive import code_version
    started = _now()
    code = code_version()
    checks = checks if checks is not None else [
        lambda: _command("Unit and acceptance tests", ["-m", "unittest", "discover", "-s", "tests"], 1800),
        lambda: _command("Documentation links and shared facts", ["scripts/check_docs.py"], 300),
        lambda: _command("Capability registry matches the code", ["-m", "throughline", "capabilities", "check"], 120),
        lambda: _backtests(settings),
    ]
    results = []
    for check in checks:
        results.append(check())
        if results[-1]["status"] != "pass":
            break  # later checks would add time, not safety: the release is already blocked
    passed = len(results) == len(checks) and all(c["status"] == "pass" for c in results)
    if code_version() != code:
        passed = False
        results.append({"check": "Code unchanged during the checks", "status": "fail", "seconds": 0,
                        "detail": "files changed while the checks ran; run the release check again"})
    result = {"started_at": started.isoformat(timespec="seconds"), "code": code, "checks": results,
              "status": "pass" if passed else "fail"}
    if passed:
        result["release"] = _install(code, root)
        result["outcome"] = (f"Installed release {result['release']}. The keep-alive restarts the server it started "
                             "within one check. If no keep-alive is running, restart the server yourself.")
    else:
        result["outcome"] = "Release blocked. The running workspace was not changed."
    result["report"] = str(_record(settings, result))
    return result


def main(argv=None):
    from . import config
    args = argv if argv is not None else sys.argv[1:]
    if args:
        print("usage: python3 -m throughline release   (no options: every check always runs)")
        return 2
    settings = config.load()
    print("Release check: unit tests, documentation, three backtests. This takes a few minutes.")
    result = run(settings)
    for check in result["checks"]:
        print(f"  {check['status'].upper():4} {check['check']} ({check['seconds']} s)")
    print(result["outcome"])
    print(f"Report on this computer: {result['report']}")
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
