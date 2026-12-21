"""Shared reporting steps for the manual commands and the local automation."""

from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from . import database, history, report, results, sample


OUTPUT = database.ROOT / "build" / "throughline"
DB = "fictional.sqlite"


def write_report(data, folder, historical=False):
    folder.mkdir(parents=True, exist_ok=True)
    results.export(data, folder)
    (folder / "index.html").write_bytes(report.render(data, historical).encode("utf-8"))


def build(folder):
    sample.generate(folder / "source")
    database.build_database(folder / "source", folder / DB)
    data = results.snapshot(folder / DB)
    write_report(data, folder)
    return data


def publish(folder, target):
    """Promote only finished files, with the landing page last."""
    for source in sorted(folder.rglob("*"), key=lambda p: p == folder / "index.html"):
        if source.is_file():
            dest = target / source.relative_to(folder)
            dest.parent.mkdir(parents=True, exist_ok=True)
            source.replace(dest)


def demo(target=OUTPUT):
    """Stage the entire batch before replacing generated files. Publish HTML last."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as temp:
        folder = Path(temp)
        data = build(folder)
        publish(folder, target)
    return data


def compare_files(fresh, target, command):
    for path in fresh.rglob("*"):
        if path.is_file() and path.name != DB:
            saved = target / path.relative_to(fresh)
            if saved.is_symlink() or not saved.is_file() or path.read_bytes() != saved.read_bytes():
                raise ValueError(f"missing or changed {path.relative_to(fresh)}; run {command} again")


def published(folder, db):
    """Only the timeline commits a delivery. An interrupted refresh can leave a longer archive."""
    receipts = [dict(r) for r in db.execute("SELECT * FROM import_history ORDER BY stop_exclusive")]
    root = folder / "history"
    index = root / "index.html"
    if root.is_symlink() or index.is_symlink():
        raise ValueError("expected a local timeline")
    if not index.exists():
        return []
    contents = index.read_bytes()
    for n in range(len(receipts), 0, -1):
        if contents == report.timeline(receipts[:n]).encode("utf-8"):
            return receipts[:n]
    raise ValueError("timeline differs from accepted deliveries")


def verified_report(folder, db, day):
    """Rebuild from audited history and check every artifact, including HTML and CSV."""
    target = folder / "history" / day
    if target.is_symlink() or not target.is_dir():
        raise ValueError("missing dated report")
    with history.as_of(db, day) as dated:
        snap = results.snapshot(dated)
    with TemporaryDirectory() as temp:
        stage = Path(temp)
        write_report(snap, stage, historical=True)
        compare_files(stage, target, "history")
    return snap


def check(target=OUTPUT):
    """Compare saved fictional sources, DB contents and reports with a clean run."""
    with TemporaryDirectory() as temp:
        fresh = Path(temp)
        build(fresh)
        compare_files(fresh, target, "demo")
        with closing(results.reader(target / DB)) as saved, closing(results.reader(fresh / DB)) as reference:
            if saved.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("database integrity check failed")
            # Compare logical records and SQL rather than version-specific file bytes.
            if sorted(saved.iterdump()) != sorted(reference.iterdump()):
                raise ValueError("database differs from the fictional batch; run demo again")


def historical_reports(target, verify=False, *, destination=None):
    """Render from history alone; verification also checks the original file receipts."""
    destination = destination or target / "history"
    with history.archive(target) as db, TemporaryDirectory(dir=target) as temp:
        stage = Path(temp)
        receipts = [dict(r) for r in db.execute("SELECT * FROM import_history ORDER BY stop_exclusive")]
        if verify:
            history.check_sources(db, target)
        for receipt in receipts:
            day = receipt["stop_exclusive"][:10]
            with history.as_of(db, day) as dated:
                data = results.snapshot(dated)
                write_report(data, stage / day, historical=True)
        (stage / "index.html").write_bytes(report.timeline(receipts).encode("utf-8"))
        if verify:
            if data != results.snapshot(db):
                raise ValueError("latest database measures differ from restored snapshot")
            compare_files(stage, destination, "history")
            expected = {p.relative_to(stage) for p in stage.rglob("*") if p.is_file()}
            saved = {p.relative_to(destination) for p in destination.rglob("*") if p.is_file()}
            if expected != saved:
                raise ValueError("saved history report files differ; run python3 -m throughline history")
        else:
            publish(stage, destination)
        return receipts
