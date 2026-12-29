"""On-demand verified backup of the fictional workspace.

Approved by the founder on December 21, 2026 (business/decision-log.md). A person runs it; there is no
schedule, no network and no cloud service. A backup counts only after it has been checked:

    python3 -m throughline backup create --to /Volumes/EncryptedDrive/ThroughLine
    python3 -m throughline backup verify /Volumes/EncryptedDrive/ThroughLine/ThroughLine-backup-...
    python3 -m throughline backup restore <backup> --into <new empty folder>

python3 -m throughline.backup runs the same steps on a disposable fictional firm, including a damaged
backup that must be refused.
"""

import hashlib
import json
import os
import platform
import shutil
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from . import automation, learning_engine, pipeline, recovery, results, scope, services

PROJECT = Path(__file__).resolve().parent.parent
MANIFEST = "backup-manifest.json"
REPORTS = ("index.html", "metrics.json", "weekly.csv", "monthly.csv", "periods.csv", "intervals.csv")
# Never copied: practice-logins.md (temporary passwords), issue reports, locks and temporary folders.


def _inside(path, root):
    try:
        path.resolve().relative_to(Path(root).resolve())
        return True
    except ValueError:
        return False


def _hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _inventory(root):
    files = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"backup contains a link, which is refused: {path.relative_to(root)}")
        if path.is_file() and path.name != MANIFEST:
            files[path.relative_to(root).as_posix()] = {"bytes": path.stat().st_size, "sha256": _hash(path)}
    return files


OPTIONAL = ("accounts.sqlite",)  # absent when THROUGHLINE_ACCOUNTS keeps practice accounts elsewhere
# Phase 3 records, kept when present: which deliveries were accepted or held and every run's stages.
# Found missing by the Phase 3.5 cross-phase test (a restored workspace had lost its intake evidence).
INTAKE = ("intake.sqlite", "orchestrator.sqlite")
# Phase 4 management reports: every version, review decision and effort record. Approved reports must survive a restore.
# Phase 4.5 adds the client's stated targets; Stage 6 adds the append-only Calibration Ledger.
MANAGEMENT = ("reports.sqlite", "targets.sqlite", learning_engine.DB)
# Phase 4.5 & Phase 5: engagement folders across engagements/, configured org folders, and orgs/* plus learning_center/.
ENGAGEMENTS = "engagements"
ENGAGEMENT_DATABASES = (services.LEDGER, "intake.sqlite", "orchestrator.sqlite", "reports.sqlite", "targets.sqlite",
                        scope.DB, learning_engine.DB)
LEARNING_CENTER = "learning_center"
LEARNING_CENTER_DBS = (learning_engine.DB, "institutional_knowledge.sqlite")


def _databases(folder):
    missing = [n for n in recovery.DATABASES if n not in OPTIONAL and not (folder / n).is_file()]
    if missing:
        raise ValueError("the workspace is incomplete; run the reporting workflow first (missing " + ", ".join(missing) + ")")
    return [n for n in recovery.DATABASES + INTAKE + MANAGEMENT if (folder / n).is_file()]


def _engagement_roots(folder):
    """Discover every directory that may contain isolated engagement workspaces (default engagements/ + configured org folders)."""
    from . import config_registry
    folder = Path(folder)
    names = {ENGAGEMENTS}
    try:
        for df in config_registry.data_folders().values():
            if df and df != ".":
                names.add(df)
    except Exception:  # noqa: BLE001 - fall back to filesystem scan if custom config absent
        pass
    roots = []
    for rel in sorted(names):
        base = folder / rel
        if base.is_dir():
            roots.append((rel, base))
    orgs_dir = folder / "orgs"
    if orgs_dir.is_dir():
        for child in sorted(orgs_dir.iterdir()):
            if child.is_dir():
                rel = child.relative_to(folder).as_posix()
                if rel not in names:
                    roots.append((rel, child))
    return roots


def _engagement_entries(folder):
    found = []
    for rel, base in _engagement_roots(folder):
        for p in sorted(base.iterdir()):
            if p.is_dir() and (p / services.MARKER).is_file():
                found.append((f"{rel}/{p.name}", p))
    return found


def _engagements(folder):
    """All isolated engagement workspace folders across engagements/, configured org folders, and orgs/*."""
    return [p for _, p in _engagement_entries(folder)]


def _content(path):
    with closing(results.reader(path)) as db:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError(f"damaged practice database: {path.parent.name}/{path.name}")
        return hashlib.sha256("\n".join(sorted(db.iterdump())).encode()).hexdigest()


def _state(folder):
    """recovery's content comparison, for the root databases, every org's engagements, and learning_center/."""
    folder = Path(folder)
    state = recovery._state(folder, _databases(folder))
    for key, where in _engagement_entries(folder):
        state[key] = {
            services.MARKER: _hash(where / services.MARKER),
            **{n: _content(where / n) for n in ENGAGEMENT_DATABASES if (where / n).is_file()},
            **{n: automation._files(where / n) for n in ("intake", "inbox") if (where / n).is_dir()}}
    lc = folder / LEARNING_CENTER
    if lc.is_dir():
        lc_state = {n: _content(lc / n) for n in LEARNING_CENTER_DBS if (lc / n).is_file()}
        if lc_state:
            state[LEARNING_CENTER] = lc_state
    return state


def _copy_database(source, target):
    # SQLite's online backup copies a consistent database even while it is open.
    with closing(results.reader(source)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)


def _copy(folder, target):
    folder, target = Path(folder), Path(target)
    for name in recovery.FOLDERS:
        shutil.copytree(folder / name, target / name, ignore=shutil.ignore_patterns("*.sqlite*", "*.lock", "tmp*"))
    if (folder / "intake").is_dir():
        shutil.copytree(folder / "intake", target / "intake",
                        ignore=shutil.ignore_patterns("incoming", "*.sqlite*", "*.lock", "tmp*"))
    for name in REPORTS:
        shutil.copy2(folder / name, target / name)
    for name in _databases(folder):
        _copy_database(folder / name, target / name)
    for key, where in _engagement_entries(folder):
        place = target / key
        place.mkdir(parents=True, exist_ok=True)
        shutil.copy2(where / services.MARKER, place / services.MARKER)
        for name in ("intake", "inbox"):
            if (where / name).is_dir():
                shutil.copytree(where / name, place / name,
                                ignore=shutil.ignore_patterns("incoming", "*.sqlite*", "*.lock", "tmp*"))
        for name in ENGAGEMENT_DATABASES:
            if (where / name).is_file():
                _copy_database(where / name, place / name)
    lc = folder / LEARNING_CENTER
    if lc.is_dir():
        lc_dbs = [n for n in LEARNING_CENTER_DBS if (lc / n).is_file()]
        if lc_dbs:
            lc_target = target / LEARNING_CENTER
            lc_target.mkdir(parents=True, exist_ok=True)
            for name in lc_dbs:
                _copy_database(lc / name, lc_target / name)


def _private(root):
    os.chmod(root, 0o700)
    for path in root.rglob("*"):
        os.chmod(path, 0o700 if path.is_dir() else 0o600)


def _rebuilds(root):
    """Check the copy as the recovery exercise does: every database, every dated report and the fixed batch."""
    state = _state(root)
    with TemporaryDirectory(prefix="ThroughLine backup check ") as temp:
        trial = Path(temp) / "trial"
        shutil.copytree(root, trial, ignore=shutil.ignore_patterns(MANIFEST))
        pipeline.check(trial)
        receipts = pipeline.historical_reports(trial, verify=True)
        if automation._files(trial / "history") != state["history"]:
            raise ValueError("a dated report in the backup differs from the history it was built from")
        for where in _engagements(trial):  # every recorded engagement check must rebuild from its own ledger
            for cutoff in services.cutoffs(where):
                for check in services.checks(where, cutoff):
                    services.proof(where, cutoff, check["key"])
    return state, receipts


def create(folder, destination, now=None):
    """Copy, compare with the workspace, rebuild every report and write a manifest. Return the backup folder."""
    folder, destination = Path(folder), Path(destination).expanduser()
    if destination.is_symlink() or not destination.is_dir():
        raise ValueError("choose an existing folder for backups, ideally on an encrypted drive")
    if _inside(destination, PROJECT) or _inside(destination, folder):
        raise ValueError("choose a backup folder outside the project and the workspace, so a backup is never "
                         "committed or overwritten with the workspace")
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    target = destination / f"ThroughLine-backup-{stamp}"
    target.mkdir(mode=0o700)
    try:
        # Holding the workflow lock keeps reporting and monitoring from writing during the copy.
        with closing(automation.claim(folder)):
            for where in (folder, *_engagements(folder)):
                incoming = where / "intake" / "incoming"
                if incoming.is_dir() and any(p.name != ".DS_Store" for p in incoming.iterdir()):
                    raise ValueError("Process pending intake and remove restricted source deliveries before backup.")
            before = _state(folder)
            _copy(folder, target)
            after = _state(folder)
        if before != after:
            raise ValueError("the workspace changed during the copy, probably from someone using it. Try again, "
                             "or stop the server first")
        if _state(target) != before:
            raise ValueError("the copy differs from the workspace")
        _, receipts = _rebuilds(target)
        _private(target)
        manifest = {
            "created_at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
            "fictional": True, "databases": _databases(target), "cutoffs": len(receipts),
            "engagements": [p.name for p in _engagements(target)],
            "events": receipts[-1]["events"] if receipts else 0,
            "python": platform.python_version(), "files": _inventory(target),
            "not_included": ["practice-logins.md", "issues/", "temporary folders and locks"],
        }
        (target / MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.chmod(target / MANIFEST, 0o600)
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return target


def verify(backup):
    """A backup is good only if every file matches its manifest and every report rebuilds."""
    backup = Path(backup).expanduser()
    path = backup / MANIFEST
    if backup.is_symlink() or not path.is_file():
        raise ValueError("not a ThroughLine backup: no manifest")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    files = _inventory(backup)
    if files != manifest["files"]:
        changed = sorted(set(files) ^ set(manifest["files"]) |
                         {k for k in files.keys() & manifest["files"].keys() if files[k] != manifest["files"][k]})
        raise ValueError("backup damaged or changed: " + ", ".join(changed[:5]) + (" …" if len(changed) > 5 else ""))
    try:
        _rebuilds(backup)
    except (OSError, ValueError, sqlite3.Error) as exc:
        raise ValueError(f"backup failed its checks: {exc}") from None
    return manifest


def restore(backup, into):
    """Restore into a new empty folder; never over the live workspace."""
    backup, into = Path(backup).expanduser(), Path(into).expanduser()
    manifest = verify(backup)
    if into.exists() and (into.is_symlink() or not into.is_dir() or any(into.iterdir())):
        raise ValueError("restore only into a new or empty folder; the current workspace is never overwritten")
    if _inside(into, backup):
        raise ValueError("restore outside the backup folder")
    into.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        for name in [n for n in os.listdir(backup) if n != MANIFEST]:
            source = backup / name
            (shutil.copytree if source.is_dir() else shutil.copy2)(source, into / name)
        if _state(into) != _state(backup):
            raise ValueError("the restored folder differs from the backup")
    except BaseException:
        shutil.rmtree(into, ignore_errors=True)
        raise
    return manifest


def exercise():
    """Back up a disposable firm, refuse a damaged backup and restore a good one."""
    import time
    from . import accounts, config, delivery
    with TemporaryDirectory(prefix="ThroughLine backup exercise ") as temp:
        root = Path(temp)
        firm, drive = root / "practice", root / "drive"
        drive.mkdir()
        pipeline.demo(firm)
        delivery.prepare(firm / "inbox")
        recovery._check_runs(automation.run(firm, "Backup exercise", monitor=True))
        store = accounts.Store(firm / "accounts.sqlite")
        store.seed(json.loads(config.DEFAULT_DIRECTORY.read_text(encoding="utf-8")), config.DATA_FOLDERS, must_change=False)
        (firm / "practice-logins.md").write_text("fictional temporary passwords\n", encoding="utf-8")
        started = time.perf_counter()
        made = create(firm, drive)
        created = time.perf_counter() - started
        recovery._require(not (made / "practice-logins.md").exists(), "a login file was copied")
        started = time.perf_counter()
        verify(made)
        checked = time.perf_counter() - started
        damaged = root / "damaged"
        shutil.copytree(made, damaged)
        (damaged / "history/2026-09-28/weekly.csv").write_bytes(b"changed")
        try:
            verify(damaged)
        except ValueError:
            pass
        else:
            raise ValueError("a damaged backup was accepted")
        try:
            create(firm, firm / "history")
        except ValueError:
            pass
        else:
            raise ValueError("a backup inside the workspace was accepted")
        started = time.perf_counter()
        restore(made, root / "restored")
        restored = time.perf_counter() - started
        recovery._require(_state(root / "restored") == _state(firm), "restore differs from the firm")
        size = sum(f["bytes"] for f in json.loads((made / MANIFEST).read_text())["files"].values())
        return {"backup_seconds": round(created, 3), "verify_seconds": round(checked, 3),
                "restore_seconds": round(restored, 3), "backup_bytes": size}


if __name__ == "__main__":
    result = exercise()
    print("Fictional backup: verified copy made, login file left out, damaged backup refused, restore matched.")
    print(json.dumps(result, sort_keys=True))
    sys.exit(0)
