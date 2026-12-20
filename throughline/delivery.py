"""Two fictional CSV layouts. Convert both to the same business fields before loading."""

import csv
import hashlib
import io
import json
import re
from datetime import date, datetime

from . import database, sample


CONTROLS = database.ROOT / "synthetic" / "history-controls.json"
LAYOUTS = ("standard", "office")
OFFICE_NAMES = {
    "scope": "Site", "request": "Ticket", "sequence": "StepNo", "step": "Action",
    "occurred_at": "LocalTime", "month": "Period", "week": "Monday",
    "rent_due_cents": "DueUSD", "rent_collected_cents": "CollectedUSD",
}
OFFICE_STEPS = {
    "created": "NEW", "acknowledged": "ACK", "assigned": "ROUTE", "visited": "VISIT",
    "completed": "DONE", "reopened": "REOPEN", "canceled": "VOID",
}
DATE_FORMATS = {"week": "%m/%d/%Y", "month": "%m/%Y", "occurred_at": "%m/%d/%Y %H:%M:%S %z"}


def cutoffs():
    data = json.loads(CONTROLS.read_text(encoding="utf-8"))
    return {
        day: dict(spec, fictional_batch=data["fictional_batch"],
                  stop_exclusive=sample.midnight(date.fromisoformat(day)).isoformat())
        for day, spec in sorted(data["cutoffs"].items())
    }


def _header(field, layout):
    return OFFICE_NAMES.get(field, field.upper()) if layout == "office" else field


def _office_value(field, value):
    if value is None:
        return ""
    if field == "step":
        return OFFICE_STEPS[value]
    if field.endswith("_cents"):
        return f"{value // 100}.{value % 100:02d}"
    if field in DATE_FORMATS:
        stamp = datetime.fromisoformat(value + "-01" if field == "month" else value)
        return stamp.strftime(DATE_FORMATS[field])
    return value


def _normalize(field, value):
    if field == "step":
        return {code: step for step, code in OFFICE_STEPS.items()}[value]
    if field.endswith("_cents") and value:
        if not re.fullmatch(r"[0-9]+\.[0-9]{2}", value):
            raise ValueError("invalid dollars")
        return value.replace(".", "")  # Convert to cents without using floating point.
    if field in DATE_FORMATS:
        stamp = datetime.strptime(value, DATE_FORMATS[field])
        if field == "occurred_at":
            return stamp.isoformat()
        return stamp.date().isoformat()[:7 if field == "month" else 10]
    return value


def _parse(data, table, layout):
    office = layout == "office"
    rows = csv.reader(io.StringIO(data.decode("utf-8-sig")), delimiter=";" if office else ",", strict=True)
    header = next(rows, [])
    names = [_header(field, layout) for field in sample.FIELDS[table]]
    if sorted(header) != sorted(names):
        raise ValueError(f"{table}: unexpected, missing or duplicate columns")
    positions = [header.index(name) for name in names]
    for line, row in enumerate(rows, 2):
        if len(row) != len(names):
            raise ValueError(f"{table} line {line}: wrong column count")
        values = []
        for field, pos in zip(sample.FIELDS[table], positions):
            try:
                values.append(_normalize(field, row[pos]) if office else row[pos])
            except (ValueError, KeyError, OverflowError):
                raise ValueError(f"{table} line {line}: invalid {field}") from None
        yield values


def _manifest(spec, layout):
    return {"firm": "FICTIONAL", "layout": layout, "stop_exclusive": spec["stop_exclusive"],
            "source_rows": spec["source_rows"], "requests_and_unique_events": spec["requests_and_unique_events"]}


def validate_tables(tables, spec):
    """The approved content is independent of file layout, column order and row order."""
    for name, rows in tables.items():
        normalized = json.dumps(sorted(rows), separators=(",", ":")).encode()
        if hashlib.sha256(normalized).hexdigest() != spec["normalized"][name]:
            raise ValueError(f"{name}: records differ from the approved fictional cutoff")


def read(folder, spec):
    """Read only the agreed files. No generator, credentials or external connections."""
    expected = {"manifest.json", *(f"{table}.csv" for table in sample.FIELDS)}
    if (folder.is_symlink() or not folder.is_dir() or
            {f.name for f in folder.iterdir() if f.name != ".DS_Store"} != expected or
            any((folder / name).is_symlink() or not (folder / name).is_file() for name in expected)):
        raise ValueError("expected the five fictional CSV files and manifest.json; check the delivery")
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    layout = manifest.get("layout") if isinstance(manifest, dict) else None
    if layout not in LAYOUTS or manifest != _manifest(spec, layout):
        raise ValueError("manifest: check fictional firm, layout, cutoff and source totals")
    tables, sources = {}, {}
    for table in sample.FIELDS:
        data = (folder / f"{table}.csv").read_bytes()
        rows = database.parse_rows(table, _parse(data, table, layout))
        if len(rows) != spec["source_rows"][table]:
            raise ValueError(f"{table}: row count differs from the delivery total")
        sources[table] = (len(rows), hashlib.sha256(data).hexdigest())
        tables[table] = database._unique_events(rows) if table == "events" else rows
    validate_tables(tables, spec)
    # The preview uses this presentation order even if a source sorted its rows differently.
    tables["scopes"] = list(sample.SCOPES)
    return layout, tables, sources


def prepare(inbox, layout=None, replace=False):
    """Simulate the source system separately from the importer."""
    tables = sample.records()
    if inbox.is_symlink():
        raise ValueError("expected a local fictional delivery directory")
    inbox.mkdir(parents=True, exist_ok=True)
    for i, (day, spec) in enumerate(cutoffs().items()):
        folder = inbox / day
        if folder.is_symlink():
            raise ValueError("expected a local fictional delivery directory")
        if folder.exists() and not replace:
            continue
        if folder.exists() and not folder.is_dir():
            raise ValueError("expected a local fictional delivery directory")
        folder.mkdir(parents=True, exist_ok=True)
        profile = layout or LAYOUTS[i % len(LAYOUTS)]
        office = profile == "office"
        for name, fields in sample.FIELDS.items():
            output = io.StringIO()
            writer = csv.writer(output, delimiter=";" if office else ",", lineterminator="\n")
            order = list(reversed(fields)) if office else fields
            writer.writerow([_header(field, profile) for field in order])
            count = 0
            for row in tables[name]:
                item = dict(zip(fields, row))
                if (item.get("week", "") >= day or item.get("occurred_at", "") >= spec["stop_exclusive"]
                        or item.get("month", "") >= day[:7]):
                    continue
                writer.writerow([_office_value(field, item[field]) for field in order] if office else row)
                count += 1
            if count != spec["source_rows"][name]:
                raise ValueError(f"{name}: generator disagrees with fictional controls")
            path = folder / f"{name}.csv"
            if path.is_symlink():
                raise ValueError("expected a regular fictional export")
            path.write_bytes(output.getvalue().encode("utf-8"))
        path = folder / "manifest.json"
        if path.is_symlink():
            raise ValueError("expected a regular fictional manifest")
        path.write_bytes((json.dumps(_manifest(spec, profile), indent=2) + "\n").encode("utf-8"))
