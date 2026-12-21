"""Run from the project root: python3 -m throughline demo"""

import argparse
import csv
import sqlite3
import sys
import threading
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from . import database, delivery, history, report, results, sample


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
            if not saved.is_file() or path.read_bytes() != saved.read_bytes():
                raise ValueError(f"missing or changed {path.relative_to(fresh)}; run {command} again")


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


def historical_reports(target, verify=False):
    """Render from history alone; verification also checks the original file receipts."""
    destination = target / "history"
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


def review(db, scope):
    query = (database.SQL / "review.sql").read_text(encoding="utf-8")
    rows = db.execute(query, {"scope": scope})
    day = db.execute("SELECT stop_exclusive FROM batch").fetchone()[0][:10]
    print(f"Fictional {scope} · before {day} · routine requests · assignment to visit (hours), closed only")
    print(" | ".join(field[0] for field in rows.description))
    for row in rows:
        print(" | ".join(str(v) if v is not None else "—" for v in row))
    print("— = unknown or withheld. Open is weekly intake only. Reopened overlaps other statuses.")


def seed_accounts(settings, quiet=False):
    """Load the fictional organizations once and save their temporary passwords on this computer only."""
    import json
    from . import accounts
    store = accounts.Store(settings.accounts)
    if not store.empty():
        if not quiet:
            print("Accounts already exist; nothing seeded. Use: python3 -m throughline accounts reset USERNAME")
        return None
    logins = store.seed(json.loads(settings.directory.read_text(encoding="utf-8")), {"FICTIONAL": "."})
    note = settings.accounts.with_name("practice-logins.md")
    lines = ["# Fictional practice logins (this computer only; never commit or share)", "",
             "Each password is temporary: you must choose a new one at first sign-in.", "",
             "| Organization | Username | Role | Temporary password |", "|---|---|---|---|"]
    lines += [f"| {org} | {user} | {role} | `{password}` |" for org, user, role, password in logins]
    note.write_text("\n".join(lines) + "\n", encoding="utf-8")
    note.chmod(0o600)
    print(f"Seeded {len(logins)} fictional practice accounts. Temporary passwords: {note}")
    return note


def manage_accounts(settings, args):
    from . import accounts
    if args.action == "seed":
        seed_accounts(settings)
        return
    if not settings.accounts.is_file():
        raise ValueError("no accounts yet; run python3 -m throughline accounts seed")
    store = accounts.Store(settings.accounts)
    if args.action == "list":
        for org in store.organizations():
            print(f"{org['id']} | {org['name']} | {'operator' if org['operator'] else 'client'} | "
                  f"{org['admins'] or 0} admin(s), {org['employees'] or 0} employee(s)")
            for user in store.members(org["id"]):
                flags = [f for f, on in (("two-step", user["two_step"]), ("must change password", user["must_change"]),
                                         ("disabled", user["disabled"])) if on]
                print(f"    {user['username']} · {user['role']} · {', '.join(user['scopes']) or '-'}"
                      f"{' · ' + ', '.join(flags) if flags else ''}")
        return
    match = next((u for o in store.organizations() for u in store.members(o["id"])
                  if u["username"] == (args.username or "").lower()), None)
    if not match:
        raise ValueError("no such username; see python3 -m throughline accounts list")
    made = store.reset_sign_in("command line", match["id"])
    print(f"Temporary password for {match['username']} (shown once; two-step turned off): {made['temporary_password']}")


def serve(settings):
    from . import server
    seed_accounts(settings, quiet=True)
    if settings.verify_on_start:
        if not (settings.data / DB).is_file():
            raise ValueError("first run python3 -m throughline demo (or set THROUGHLINE_VERIFY_ON_START=0)")
        check(settings.data)
        print("OK: fictional batch matches a fresh run.")
    httpd = server.Server(settings)
    stop = threading.Event()
    if settings.autotest_minutes:
        threading.Thread(target=server.schedule, args=(httpd.app, settings.autotest_minutes, stop),
                         name="throughline-schedule", daemon=True).start()
        print(f"Auto-tests every {settings.autotest_minutes} minutes → {settings.report_dir}")
    print(f"ThroughLine fictional workspace on {httpd.url} (this computer only). Press Ctrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        stop.set()
        httpd.server_close()


def main():
    parser = argparse.ArgumentParser(description="ThroughLine · offline fictional property exercise")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="generate the sample files, database and report")
    commands.add_parser("check", help="compare the saved batch with a fresh run")
    prepare = commands.add_parser("prepare", help="create missing fictional deliveries in the local inbox")
    prepare.add_argument("--layout", choices=delivery.LAYOUTS, help="default: alternate layouts")
    prepare.add_argument("--replace", action="store_true", help="restore the generated inbox files")
    ingest = commands.add_parser("ingest", help="append a fictional delivery or all three in order")
    ingest.add_argument("cutoff", nargs="?", choices=delivery.cutoffs())
    commands.add_parser("history", help="list accepted deliveries and rebuild their dated reports")
    commands.add_parser("check-history", help="audit history, incoming files and saved reports")
    commands.add_parser("serve", help="start the local interactive workspace (settings from THROUGHLINE_* variables)")
    acc = commands.add_parser("accounts", help="seed, list or reset the local practice accounts")
    acc.add_argument("action", choices=["seed", "list", "reset"])
    acc.add_argument("username", nargs="?", help="for reset: the account to give a new temporary password")
    auto = commands.add_parser("autotest", help="run every check and write an issue report on this device")
    auto.add_argument("--url", help="check a server that is already running, such as http://127.0.0.1:8765")
    auto.add_argument("--no-server", action="store_true", help="skip the live server checks")
    read = commands.add_parser("review", help="read eight routine intake weeks using sql/review.sql")
    read.add_argument("scope", choices=["R01", "R02", "A01"])
    read.add_argument("--as-of", choices=delivery.cutoffs(), help="use an accepted historical cutoff")
    args = parser.parse_args()
    if sqlite3.sqlite_version_info < (3, 28, 0):
        parser.error("use Python with SQLite 3.28 or newer for SQL window functions")
    try:
        if args.command in ("serve", "autotest", "accounts"):
            from . import autotest, config
            settings = config.load()
            if args.command == "accounts":
                manage_accounts(settings, args)
                return
            if args.command == "serve":
                serve(settings)
                return
            if args.url:
                from urllib.parse import urlsplit
                if not config.is_loopback(urlsplit(args.url).hostname or ""):
                    parser.error("--url must point to this computer (127.0.0.1 or localhost)")
            report = autotest.run(settings, url=args.url, live=not args.no_server)
            if args.url:
                print("Note: --url runs only the checks that need no account; role checks use a private copy.")
            for item in report["checks"]:
                print(f"{item['status'].upper():4} {item['name']}: {item['summary']}")
            print(f"{report['status'].upper()}: {report['counts']['pass']} passed, {report['counts']['fail']} failed, "
                  f"{report['counts']['skip']} skipped. Report: {settings.report_dir / 'latest.md'}")
            sys.exit(0 if report["status"] == "pass" else 1)
        if args.command == "demo":
            data = demo()
            with closing(results.reader(OUTPUT / DB)) as db:
                for row in db.execute("SELECT * FROM sources ORDER BY filename"):
                    print(f"Fictional {row['filename']}: {row['source_rows']:,} rows → {row['loaded_rows']:,} loaded")
            print(f"OK: {len(data['monthly'])} property months. Open {(OUTPUT / 'index.html').as_uri()}")
        elif args.command == "prepare":
            delivery.prepare(OUTPUT / "inbox", args.layout, args.replace)
            print("Fictional inbox:", OUTPUT / "inbox")
        elif args.command == "ingest":
            for day in [args.cutoff] if args.cutoff else delivery.cutoffs():
                added = history.ingest(OUTPUT, day)
                print(f"Fictional {day}: {'accepted' if added else 'already loaded; no rows added'}")
        elif args.command in ("history", "check-history"):
            verify = args.command == "check-history"
            receipts = historical_reports(OUTPUT, verify)
            print("Fictional cutoff | layout | requests (+new) | events (+new) | property months")
            for r in receipts:
                print(f"{r['stop_exclusive'][:10]} | {r['layout']} | {r['requests']} (+{r['new_requests']}) "
                      f"| {r['events']} (+{r['new_events']}) | {r['property_months']}")
            if verify:
                print(f"OK: {len(receipts)} accepted deliveries match the source receipts and dated reports.")
            else:
                print("Open", (OUTPUT / "history" / "index.html").as_uri())
        elif args.command == "review" and args.as_of:
            with history.archive(OUTPUT) as db, history.as_of(db, args.as_of) as dated:
                review(dated, args.scope)
        elif not (OUTPUT / DB).is_file():
            parser.error("first run python3 -m throughline demo")
        elif args.command == "check":
            check()
            print("OK: fictional exports, SQLite records and reports match a fresh run.")
        else:
            check()
            with closing(results.reader(OUTPUT / DB)) as db:
                review(db, args.scope)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        parser.exit(1, f"ThroughLine: {exc}\n")


if __name__ == "__main__":
    main()
