"""Run from the project root: python3 -m throughline demo"""

import argparse
import csv
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from . import database, report, results, sample


OUTPUT = database.ROOT / "build" / "throughline"
DB = "fictional.sqlite"


def build(folder):
    sample.generate(folder / "source")
    database.build_database(folder / "source", folder / DB)
    data = results.snapshot(folder / DB)
    results.export(data, folder)
    (folder / "index.html").write_bytes(report.render(data).encode("utf-8"))
    return data


def demo(target=OUTPUT):
    """Stage the entire batch before replacing generated files. Publish HTML last."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as temp:
        folder = Path(temp)
        data = build(folder)
        for source in sorted(folder.rglob("*"), key=lambda p: p.name == "index.html"):
            if source.is_file():
                dest = target / source.relative_to(folder)
                dest.parent.mkdir(parents=True, exist_ok=True)
                source.replace(dest)
    return data


def check(target=OUTPUT):
    """Compare saved fictional sources, DB contents and reports with a clean run."""
    with TemporaryDirectory() as temp:
        fresh = Path(temp)
        build(fresh)
        for path in fresh.rglob("*"):
            if path.is_file() and path.name != DB:
                saved = target / path.relative_to(fresh)
                if not saved.is_file() or path.read_bytes() != saved.read_bytes():
                    raise ValueError(f"missing or changed {path.relative_to(fresh)}; run demo again")
        with closing(results.reader(target / DB)) as saved, closing(results.reader(fresh / DB)) as reference:
            if saved.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("database integrity check failed")
            # Compare logical records and SQL rather than version-specific file bytes.
            if sorted(saved.iterdump()) != sorted(reference.iterdump()):
                raise ValueError("database differs from the fictional batch; run demo again")


def main():
    parser = argparse.ArgumentParser(description="ThroughLine · offline fictional property exercise")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="generate the sample files, database and report")
    commands.add_parser("check", help="compare the saved batch with a fresh run")
    review = commands.add_parser("review", help="read eight routine intake weeks using sql/review.sql")
    review.add_argument("scope", choices=["R01", "R02", "A01"])
    args = parser.parse_args()
    if sqlite3.sqlite_version_info < (3, 28, 0):
        parser.error("use Python with SQLite 3.28 or newer for SQL window functions")
    try:
        if args.command == "demo":
            data = demo()
            with closing(results.reader(OUTPUT / DB)) as db:
                for row in db.execute("SELECT * FROM sources ORDER BY filename"):
                    print(f"Fictional {row['filename']}: {row['source_rows']:,} rows → {row['loaded_rows']:,} loaded")
            print(f"OK: {len(data['monthly'])} property months. Open {(OUTPUT / 'index.html').as_uri()}")
        elif not (OUTPUT / DB).is_file():
            parser.error("first run python3 -m throughline demo")
        elif args.command == "check":
            check()
            print("OK: fictional exports, SQLite records and reports match a fresh run.")
        else:
            check()
            query = (database.SQL / "review.sql").read_text(encoding="utf-8")
            with closing(results.reader(OUTPUT / DB)) as db:
                rows = db.execute(query, {"scope": args.scope})
                print(f"Fictional {args.scope} · routine requests · assignment to visit (hours), closed only")
                print(" | ".join(field[0] for field in rows.description))
                for row in rows:
                    print(" | ".join(str(v) if v is not None else "—" for v in row))
                print("— = unknown or withheld. Open is weekly intake only. Reopened overlaps other statuses.")
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        parser.exit(1, f"ThroughLine: {exc}\n")


if __name__ == "__main__":
    main()
