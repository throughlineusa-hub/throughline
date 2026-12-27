"""Phase 3 intake: map a small business's messy exports, validate them and quarantine or stage them.

Flow for each delivery folder dropped into <workspace>/intake/incoming/:
  1. find the three exports the client's mapping file describes (CSV or XLSX);
  2. translate columns, codes, dates and units into ThroughLine's standard records;
  3. check required fields, types, units, date ranges, duplicates, unknown codes, completeness,
     staleness and conflicts with earlier deliveries;
  4. accept the whole delivery into the pinned importer's inbox in the standard layout, or
     quarantine the whole delivery with plain-language reasons. Nothing is ever partly loaded.

Client mappings translate only. Business rules stay in the KPI register and monitoring rules.
Missing values stay missing: nothing here ever turns a blank into zero.
"""

import csv
import fnmatch
import hashlib
import io
import json
import re
import shutil
import sqlite3
import time
from collections import Counter
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from zoneinfo import ZoneInfo

from . import automation, database, delivery, history, policies, results, sample, xlsx

MAPPINGS = database.ROOT / "synthetic" / "mappings"
FOLDER = "intake"
DB = "intake.sqlite"
# Founder-approved Phase 3 intake limits (business/decision-log.md, "Phase 3 intake limits").
LIMITS = {"max_file_bytes": 50 * 1024 * 1024, "max_rows": 1_000_000, "stale_days": 7, "listed": 5}
KINDS = ("work_orders", "occupancy_leasing", "rent")
BUSINESS_KEYS = {"threshold", "margin", "target", "minimum_group", "rules", "baseline_months", "trend_moves", "min_gap"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS deliveries (
    id INTEGER PRIMARY KEY,
    received_at TEXT NOT NULL,
    name TEXT NOT NULL,
    fingerprint TEXT NOT NULL,
    cutoff TEXT,
    status TEXT NOT NULL CHECK (status IN ('accepted', 'duplicate', 'quarantined', 'repeat')),
    problems TEXT NOT NULL DEFAULT '[]',
    notes TEXT NOT NULL DEFAULT '[]',
    files TEXT NOT NULL DEFAULT '[]',
    mapping_version TEXT,
    run_id INTEGER,
    processing_ms INTEGER CHECK (processing_ms >= 0),
    repeat_of INTEGER REFERENCES deliveries (id)
);
CREATE UNIQUE INDEX IF NOT EXISTS one_decision_per_delivery ON deliveries (fingerprint) WHERE status <> 'repeat';
CREATE TRIGGER IF NOT EXISTS keep_deliveries BEFORE UPDATE ON deliveries
BEGIN SELECT RAISE(ABORT, 'delivery decisions cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_delivery_history BEFORE DELETE ON deliveries
BEGIN SELECT RAISE(ABORT, 'delivery decisions cannot be deleted'); END;
-- Human time, recorded separately from processing time. Process steps only, never a person's name.
CREATE TABLE IF NOT EXISTS review_time (
    id INTEGER PRIMARY KEY,
    delivery_id INTEGER NOT NULL REFERENCES deliveries (id),
    activity TEXT NOT NULL CHECK (activity IN ('review', 'correction')),
    minutes INTEGER NOT NULL CHECK (minutes BETWEEN 1 AND 480),
    recorded_at TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_review_time BEFORE UPDATE ON review_time
BEGIN SELECT RAISE(ABORT, 'recorded time cannot be edited'); END;
"""


class Problems:
    """Plain-language reasons a delivery was held, each with what to fix."""

    def __init__(self):
        self.items = []

    def add(self, code, message, fix):
        if not any(p["code"] == code and p["message"] == message for p in self.items):
            self.items.append({"code": code, "message": message, "fix": fix})

    def __bool__(self):
        return bool(self.items)

    def restricted(self):
        """These failures leave fields or source content that could not be cleared."""
        return any(p["code"].startswith("CP-") or p["code"] in {
            "unexpected_entry", "unexpected_file", "duplicate_file", "too_large", "too_many_rows",
            "encoding", "unreadable", "missing_column", "missing_sheet", "month_header", "unknown_code",
            "invalid_value",
        } for p in self.items)


def _listed(values):
    values = sorted({str(v) for v in values})
    shown = ", ".join(values[:LIMITS["listed"]])
    return shown + (f" and {len(values) - LIMITS['listed']} more" if len(values) > LIMITS["listed"] else "")


def _lines(numbers):
    numbers = sorted(numbers)
    shown = ", ".join(str(n) for n in numbers[:LIMITS["listed"]])
    return f"line{'s' if len(numbers) > 1 else ''} {shown}" + (f" and {len(numbers) - LIMITS['listed']} more"
                                                                if len(numbers) > LIMITS["listed"] else "")


# ---- mapping files ---------------------------------------------------------------------
def load_mapping(firm):
    if not re.fullmatch(r"[A-Z][A-Z0-9-]{0,30}", firm or ""):
        raise ValueError("no client mapping for this organization")
    path = MAPPINGS / f"{firm}.json"
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"no client mapping file for {firm}")
    mapping = json.loads(path.read_text(encoding="utf-8"))
    check_mapping(mapping)
    return mapping


def check_mapping(mapping):
    """A mapping translates. It may not carry business rules, and it must cover every required field."""
    def keys(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                yield k
                yield from keys(v)
        elif isinstance(obj, list):
            for v in obj:
                yield from keys(v)
    ZoneInfo(mapping["timezone"])
    if mapping.get("profile", "property") == "services":  # Phase 4.5 second configuration
        from . import services
        return services.check_mapping(mapping, BUSINESS_KEYS)
    if set(keys(mapping)) & BUSINESS_KEYS:
        raise ValueError("client mapping contains business-rule settings; keep those in the rule files")
    if set(mapping["sources"]) != set(KINDS):
        raise ValueError("client mapping must describe work orders, occupancy and leasing, and rent")
    scopes = {s[0] for s in sample.SCOPES}
    if not set(mapping["properties"].values()) <= scopes:
        raise ValueError("client mapping names a property code ThroughLine does not know")
    required = {"work_orders": {"request", "property", "category", "priority", "sequence", "activity", "occurred_at"},
                "rent": {"property", "month", "rent_due", "rent_collected"}}
    for kind, fields in required.items():
        if set(mapping["sources"][kind]["columns"]) != fields:
            raise ValueError(f"client mapping for {kind} must map exactly: {', '.join(sorted(fields))}")
    codes = mapping["sources"]["work_orders"]["codes"]
    steps = {"created", "acknowledged", "assigned", "visited", "completed", "reopened", "canceled"}
    if (set(codes["activity"].values()) - steps or set(codes["category"].values()) - {"repair", "common_repair"}
            or set(codes["priority"].values()) - {"routine", "urgent"}):
        raise ValueError("client mapping translates a code into a value ThroughLine does not use")
    return mapping


# ---- reading files ------------------------------------------------------------------------
def _fingerprint(files):
    digest = hashlib.sha256()
    for path in sorted(files, key=lambda p: p.name):
        checksum = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                checksum.update(block)
        digest.update(path.name.encode() + b"\0" + checksum.hexdigest().encode() + b"\0")
    return digest.hexdigest()


def _find(folder, mapping, problems):
    entries = [p for p in sorted(folder.iterdir()) if p.name != ".DS_Store"]
    found, inventory = {}, []
    for path in entries:
        if path.is_symlink() or not path.is_file():
            problems.add("unexpected_entry", "An entry is not a regular file.", "Remove links and sub-folders.")
            continue
        size = path.stat().st_size
        inventory.append({"name": path.name, "bytes": size,
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest() if size <= LIMITS["max_file_bytes"] else None})
        kinds = [k for k, s in mapping["sources"].items() if fnmatch.fnmatch(path.name.lower(), s["file"])]
        if not kinds:
            problems.add("unexpected_file", "A file does not match any approved export.",
                         "Remove it, or ask ThroughLine to add the export to the client mapping.")
            continue
        if kinds[0] in found:
            problems.add("duplicate_file", f"More than one {mapping['sources'][kinds[0]]['label']} file was supplied.",
                         "Keep one file of each kind per delivery.")
            continue
        if size == 0:
            problems.add("empty_file", "An export is empty.", "Export the file again; it has no content.")
            continue
        if size > LIMITS["max_file_bytes"]:
            problems.add("too_large", f"An export is {size / 1048576:.0f} MB, above the "
                                      f"{LIMITS['max_file_bytes'] // 1048576} MB limit for one export.",
                         "Check that the export covers only this client's properties and period.")
            continue
        found[kinds[0]] = path
    for kind in mapping["sources"]:
        if kind not in found and not any(p["code"] in ("empty_file", "too_large", "duplicate_file") and
                                         mapping["sources"][kind]["label"] in p["message"] for p in problems.items):
            if not any(fnmatch.fnmatch(e["name"].lower(), mapping["sources"][kind]["file"]) for e in inventory):
                problems.add("missing_file", f"The {mapping['sources'][kind]['label']} export is missing.",
                             f"Add the export named like '{mapping['sources'][kind]['file']}'.")
    return found, inventory


def _decode(path, source, problems):
    try:
        return path.read_bytes().decode(source.get("encoding", "utf-8-sig"))
    except UnicodeDecodeError:
        problems.add("encoding", "An export is not saved as UTF-8 text.",
                     "Export again as CSV UTF-8, or ask ThroughLine to record the client's encoding in the mapping.")
        return None


def _header(rows, columns):
    """Locate the header row and each mapped column, accepting the client's known header variants."""
    best, best_hits = None, -1
    for index, row in enumerate(rows[:25]):
        cells = [str(c).strip() if c is not None else "" for c in row]
        positions, hits = {}, 0
        for field, aliases in columns.items():
            where = next((cells.index(a) for a in aliases if a in cells), None)
            if where is not None:
                positions[field] = where
                hits += 1
        if hits > best_hits:
            best, best_hits = (index, positions), hits
        if hits == len(columns):
            return index, positions, []
    index, positions = best if best else (0, {})
    missing = [columns[f][0] for f in columns if f not in positions]
    return index, positions, missing


def _screen_table(rows, index, positions, source):
    """Check the actual columns before projection loses extra or duplicate fields."""
    if not rows:
        return
    aliases = {name for names in source["columns"].values() for name in names}
    header = rows[index]
    policies.require(policies.screen_cells(header))
    # A renamed required field is already held by the mapper (missing_column).
    if len(positions) < len(source["columns"]):
        for row in rows:
            policies.require(policies.screen_cells(row))
        return
    policies.require(policies.screen_intake(header, rows[index + 1:], allowed_fields=aliases))
    if len(set(positions.values())) != len(header):
        raise policies.Refusal(policies.UNMAPPED)
    for row in rows[:index]:
        policies.require(policies.screen_cells(row))
        if not any(row) or row == [source.get("title")]:
            continue
        exported = source.get("exported_line")
        if exported and len(row) == 1 and str(row[0]).startswith(exported["prefix"]):
            try:
                datetime.strptime(row[0][len(exported["prefix"]):].strip(), exported["format"])
                continue
            except ValueError:
                pass
        raise policies.Refusal(policies.UNMAPPED)


def _screen_workbook(sheets, source):
    """No extra tabs or arbitrary notes, including on the export's date sheet."""
    metadata = source["data_through"]
    allowed = {s["sheet"] for s in source.get("sheets", {}).values()} | {metadata["sheet"]}
    if "sheet" in source:
        allowed.add(source["sheet"])
    policies.require(policies.screen_cells(sheets))
    if set(sheets) - allowed:
        raise policies.Refusal(policies.UNMAPPED)
    for row in sheets.get(metadata["sheet"], []):
        policies.require(policies.screen_cells(row))
        if not row or row in source.get("metadata", []):
            continue
        if len(row) != 2 or row[0] != metadata["label"]:
            raise policies.Refusal(policies.UNMAPPED)
        if "format" in metadata:
            try:
                datetime.strptime(str(row[1]), metadata["format"])
            except ValueError:
                raise policies.Refusal(policies.UNMAPPED) from None
        elif type(row[1]) not in (int, float):
            raise policies.Refusal(policies.UNMAPPED)


def _csv(path, source, problems, label):
    text = _decode(path, source, problems)
    if text is None:
        return None
    try:
        rows = list(csv.reader(io.StringIO(text), delimiter=source["delimiter"], strict=True))
    except csv.Error:
        problems.add("unreadable", f"Could not read {label} CSV.", "Export the file again.")
        return None
    if len(rows) > LIMITS["max_rows"]:
        problems.add("too_many_rows", f"An export has more than {LIMITS['max_rows']:,} rows.",
                     "Check the export's date range and property filter.")
        return None
    index, positions, missing = _header(rows, source["columns"])
    _screen_table(rows, index, positions, source)
    if missing:
        problems.add("missing_column", f"{label}: required column{'s' if len(missing) > 1 else ''} missing: "
                                       f"{', '.join(missing)}.",
                     "Export again with the standard columns, or ask ThroughLine to add the new column name "
                     "to the client mapping.")
        return None
    meta = {"preamble": [r for r in rows[:index] if any(c.strip() for c in r)], "footer": None}
    body = []
    for number, row in enumerate(rows[index + 1:], index + 2):
        if not any(c.strip() for c in row):
            continue
        prefix = source.get("footer", {}).get("prefix")
        if prefix and row[0].startswith(prefix):
            if len(row) != 1 or not row[0][len(prefix):].strip().isdigit():
                raise policies.Refusal(policies.UNMAPPED)
            meta["footer"] = (number, row[0][len(prefix):].strip())
            continue
        if "job" in positions and positions["job"] < len(row):
            job = row[positions["job"]].strip()
            if job and not re.fullmatch(source["job_pattern"], job):
                raise policies.Refusal(policies.UNMAPPED)
        body.append((number, {f: (row[p].strip() if p < len(row) else "") for f, p in positions.items()}))
    return meta, body


def _sheet(sheets, spec, label, problems):
    rows = sheets.get(spec["sheet"])
    if rows is None:
        problems.add("missing_sheet", f"{label}: the '{spec['sheet']}' sheet is missing.",
                     "Export the full workbook, including every sheet.")
        return None
    index, positions, missing = _header(rows, spec["columns"])
    _screen_table(rows, index, positions, spec)
    if missing:
        problems.add("missing_column", f"{label}, '{spec['sheet']}' sheet: required column"
                                       f"{'s' if len(missing) > 1 else ''} missing: {', '.join(missing)}.",
                     "Export again with the standard columns, or ask ThroughLine to add the new column name "
                     "to the client mapping.")
        return None
    body = []
    for number, row in enumerate(rows[index + 1:], index + 2):
        if not any(c not in (None, "") for c in row):
            continue
        body.append((number, {f: (row[p] if p < len(row) else None) for f, p in positions.items()}))
    return body


# ---- translating values ----------------------------------------------------------------------
def _count(value):
    """A whole, nonnegative count. Blank stays None (unknown), never zero."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return None
    if isinstance(value, str):
        if not re.fullmatch(r"[0-9]{1,15}", value.strip()):
            raise ValueError
        return int(value)
    if value < 0 or value != int(value):
        raise ValueError
    return int(value)


def _excel_month(value):
    if isinstance(value, str) or value is None or value != int(value):
        raise ValueError
    day = date(1899, 12, 30) + timedelta(days=int(value))
    if day.day != 1:
        raise ValueError
    return day.isoformat()[:7]


def _money(text, rule):
    """Dollars and cents to whole cents with exact decimal arithmetic."""
    sign = f"(?:{re.escape(rule['symbol'])})?" if rule["symbol"] else ""
    grouped = rf"[0-9]{{1,3}}(?:{re.escape(rule['thousands'])}[0-9]{{3}})*|" if rule["thousands"] else ""
    match = re.fullmatch(rf"{sign}({grouped}[0-9]+)\.([0-9]{{{rule['decimals']}}})", text)
    if not match:
        raise ValueError
    try:
        cents = Decimal(match.group(1).replace(rule["thousands"], "") + "." + match.group(2)) * 100
    except InvalidOperation:
        raise ValueError from None
    return int(cents)


class Mapped:
    def __init__(self):
        self.cutoff = None
        self.tables = {name: [] for name in sample.FIELDS}
        self.notes = []
        self.counts = {}


def _work_orders(path, mapping, problems, out):
    source = mapping["sources"]["work_orders"]
    label = source["label"]
    read = _csv(path, source, problems, label)
    if read is None:
        return
    meta, body = read
    zone = ZoneInfo(mapping["timezone"])
    exported = None
    for row in meta["preamble"]:
        cell = row[0].strip()
        if cell.startswith(source["exported_line"]["prefix"]):
            try:
                stamp = datetime.strptime(cell[len(source["exported_line"]["prefix"]):].strip(),
                                          source["exported_line"]["format"])
                exported = stamp
            except ValueError:
                pass
    if exported is None:
        problems.add("no_export_date", f"{label}: the 'Exported:' line with the export date and time is missing.",
                     "Export again from FixDesk with its standard title block.")
    elif exported.time() != datetime.min.time():
        problems.add("cutoff_time", f"{label}: exported at {exported:%I:%M %p}, not at midnight.",
                     "Export at the agreed weekly cutoff (midnight at the start of Monday).")
    else:
        out.cutoff = exported.date().isoformat()
    if meta["footer"] is None:
        problems.add("no_footer", f"{label}: the closing 'Rows:' line is missing, so the file may be cut off.",
                     "Export the full file again; FixDesk always writes a closing row count.")
    elif not meta["footer"][1].isdigit() or int(meta["footer"][1]) != len(body):
        problems.add("truncated", f"{label}: the closing line says {meta['footer'][1]} rows but the file has "
                                  f"{len(body)}. The file is incomplete or was edited.",
                     "Export the full file again without editing it.")
    pattern = re.compile(source["request_id"]["pattern"])
    codes = source["codes"]
    unknown, invalid = {}, {}
    events, attributes, created = [], {}, {}
    for line, row in body:
        bad = None
        match = pattern.fullmatch(row["request"])
        scope = mapping["properties"].get(row["property"])
        if scope is None:
            unknown.setdefault("property", set()).add(row["property"] or "(blank)")
        values = {}
        for field in ("category", "priority", "activity"):
            values[field] = codes[field].get(row[field])
            if values[field] is None:
                unknown.setdefault(field, set()).add(row[field] or "(blank)")
        if not match:
            bad = "work order number"
        try:
            sequence = int(row["sequence"])
            if sequence < 1:
                raise ValueError
        except ValueError:
            bad = bad or "step number"
        try:
            moment = datetime.strptime(row["occurred_at"], source["datetime_format"]).replace(tzinfo=zone)
        except ValueError:
            bad = bad or "date and time"
        if bad:
            invalid.setdefault(bad, []).append(line)
            continue
        if scope is None or None in values.values():
            continue
        request = source["request_id"]["prefix"] + match.group(1).zfill(source["request_id"]["width"])
        key = (scope, request)
        attrs = (values["category"], values["priority"])
        if attributes.setdefault(key, attrs) != attrs:
            invalid.setdefault("conflicting category or priority for the same work order", []).append(line)
        stamp = moment.isoformat()
        events.append((scope, request, sequence, values["activity"], stamp, line))
        if values["activity"] == "created":
            created.setdefault(key, moment)
    for field, found in unknown.items():
        problems.add("unknown_code", f"{label}: {len(found)} unknown {field} code(s).",
                     f"Correct the {field} in the export, or ask ThroughLine to add the code to the client mapping.")
    for what, lines in invalid.items():
        problems.add("invalid_value", f"{label}: invalid {what} on {_lines(lines)}.",
                     "Correct those rows in the source system and export again.")
    seen, conflicts, exact = {}, [], 0
    for scope, request, sequence, step, stamp, line in events:
        key = (scope, request, sequence)
        if key in seen:
            if seen[key] != (step, stamp):
                conflicts.append(line)
            else:
                exact += 1
        seen[key] = (step, stamp)
    if conflicts:
        problems.add("conflicting_duplicate", f"{label}: the same work-order step appears with different details "
                                              f"on {_lines(conflicts)}.",
                     "Fix the duplicated steps in FixDesk so each step has one activity and time.")
    if exact:
        out.notes.append(f"{exact} exact duplicate work-order rows were found; each step counts once.")
    first = sample.midnight(sample.FIRST)
    if out.cutoff:
        stop = sample.midnight(date.fromisoformat(out.cutoff))
        outside = [line for *_, stamp, line in events
                   if not first <= datetime.fromisoformat(stamp) < stop]
        if outside:
            problems.add("date_range", f"{label}: {len(outside)} step{'s are' if len(outside) > 1 else ' is'} dated "
                                       f"before {sample.FIRST:%B %d, %Y} or on or after the cutoff ({_lines(outside)}).",
                         "Export only activity from the reporting start up to the cutoff.")
        if events:
            latest = max(datetime.fromisoformat(e[4]) for e in events)
            if stop - latest > timedelta(days=LIMITS["stale_days"]):
                problems.add("stale", f"{label}: the latest activity is {(stop - latest).days} days before the "
                                      f"cutoff, so the export looks stale or incomplete.",
                             "Export again so it includes the most recent week.")
    missing_created = [k for k in attributes if k not in created]
    if missing_created:
        problems.add("incomplete_work_order", f"{label}: {len(missing_created)} work order"
                                              f"{'s have' if len(missing_created) > 1 else ' has'} no 'Opened' step.",
                     "Export the full history of each work order, starting with the step that opened it.")
    for (scope, request), moment in created.items():
        day = moment.date()
        out.tables["requests"].append((scope, request, (day - timedelta(days=day.weekday())).isoformat(),
                                       *attributes[scope, request]))
    out.tables["events"] = [e[:5] for e in events]
    out.counts["work_order_rows"] = len(body)


def _leasing(path, mapping, problems, out):
    source = mapping["sources"]["occupancy_leasing"]
    label = source["label"]
    try:
        sheets = xlsx.read(path.read_bytes())
    except xlsx.WorkbookError as exc:
        problems.add("unreadable", f"{label}: {exc}.", "Save the workbook again as .xlsx (not .xlsm or .xls).")
        return None
    _screen_workbook(sheets, source)
    through = None
    for row in sheets.get(source["data_through"]["sheet"], []):
        if row and row[0] == source["data_through"]["label"] and len(row) > 1:
            try:
                through = date(1899, 12, 30) + timedelta(days=int(row[1]))
            except (TypeError, ValueError):
                pass
    if through is None:
        problems.add("no_export_date", f"{label}: the 'Data through' date on the About sheet is missing.",
                     "Export the workbook with its About sheet.")
    codes = source["codes"]
    names = mapping["properties"]
    unknown, invalid = {}, {}

    def scope_of(value):
        scope = names.get(value)
        if scope is None:
            unknown.setdefault("property", set()).add(value or "(blank)")
        return scope

    sheet = {k: _sheet(sheets, spec, label, problems) for k, spec in source["sheets"].items()}
    if any(v is None for v in sheet.values()):
        return through
    scopes = {}
    for line, row in sheet["properties"]:
        scope = scope_of(row["property"])
        portfolio, basis = codes["portfolio"].get(row["portfolio"]), codes["basis"].get(row["basis"])
        if portfolio is None:
            unknown.setdefault("property type", set()).add(row["portfolio"] or "(blank)")
        if basis is None:
            unknown.setdefault("measurement basis", set()).add(row["basis"] or "(blank)")
        try:
            stock = _count(row["stock"])
        except (ValueError, TypeError):
            invalid.setdefault("unit or square-foot count on the Properties sheet", []).append(line)
            continue
        if scope and portfolio and basis:
            if (basis == "common_area") != (stock is None):
                invalid.setdefault("unit or square-foot count for the measurement basis", []).append(line)
                continue
            if scope in scopes:
                invalid.setdefault("property listed twice on the Properties sheet", []).append(line)
            scopes[scope] = (scope, portfolio, basis, stock)
    monthly = {}
    for line, row in sheet["occupancy"]:
        scope = scope_of(row["property"])
        try:
            month = _excel_month(row["month"])
            counts = [_count(row[k]) for k in ("occupied", "vacant", "unknown")]
        except (ValueError, TypeError):
            invalid.setdefault("month or occupancy count on the Occupancy sheet", []).append(line)
            continue
        if None in counts:
            invalid.setdefault("blank occupancy count (a blank is unknown, not zero)", []).append(line)
            continue
        if scope:
            if (scope, month) in monthly:
                invalid.setdefault("property and month listed twice on the Occupancy sheet", []).append(line)
                continue
            monthly[scope, month] = dict(zip(("occupied", "vacant", "unknown"), counts))
    leasing_fields = ("expiring", "renewed", "move_outs", "signed", "unleased", "made_ready",
                      "invitations", "responses", "score_sum")
    seen = set()
    for line, row in sheet["leasing"]:
        scope = scope_of(row["property"])
        try:
            month = _excel_month(row["month"])
            values = {k: _count(row[k]) for k in leasing_fields}
        except (ValueError, TypeError):
            invalid.setdefault("month or count on the Leasing sheet", []).append(line)
            continue
        if not scope:
            continue
        if (scope, month) in seen:
            invalid.setdefault("property and month listed twice on the Leasing sheet", []).append(line)
            continue
        seen.add((scope, month))
        if (scope, month) not in monthly:
            invalid.setdefault("leasing row without an occupancy row for the same property and month", []).append(line)
            continue
        monthly[scope, month].update(values)
    cycles = Counter()
    for line, row in sheet["cycles"]:
        scope = scope_of(row["property"])
        measure = codes["measure"].get(row["measure"])
        if measure is None:
            unknown.setdefault("cycle type", set()).add(row["measure"] or "(blank)")
        try:
            month, days = _excel_month(row["month"]), _count(row["days"])
            if days is None:
                raise ValueError
        except (ValueError, TypeError):
            invalid.setdefault("month or day count on the Cycles sheet", []).append(line)
            continue
        if scope and measure:
            cycles[scope, month, measure, days] += 1
    for field, found in unknown.items():
        problems.add("unknown_code", f"{label}: {len(found)} unknown {field} code(s).",
                     f"Correct the {field} in the workbook, or ask ThroughLine to add it to the client mapping.")
    for what, lines in invalid.items():
        problems.add("invalid_value", f"{label}: invalid {what} on {_lines(lines)}.",
                     "Correct those rows in the workbook and export again.")
    out.tables["scopes"] = sorted(scopes.values())
    out.monthly = monthly
    out.tables["durations"] = sorted((*k, n) for k, n in cycles.items())
    return through


def _rent(path, mapping, problems, out):
    source = mapping["sources"]["rent"]
    label = source["label"]
    read = _csv(path, source, problems, label)
    if read is None:
        return {}
    _, body = read
    rows, unknown, invalid, units = {}, set(), {}, []
    for line, row in body:
        scope = mapping["properties"].get(row["property"])
        if scope is None:
            unknown.add(row["property"] or "(blank)")
        try:
            month = datetime.strptime(row["month"], source["month_format"]).date().isoformat()[:7]
        except ValueError:
            invalid.setdefault("period", []).append(line)
            continue
        amounts = []
        for field in ("rent_due", "rent_collected"):
            text = row[field]
            if text.lower() in source["missing"]:
                amounts.append(None)
                continue
            try:
                amounts.append(_money(text, source["money"]))
            except ValueError:
                (units if re.search(r"[€£¥]|USD|EUR|k$", text) else invalid.setdefault("amount", [])).append(line)
                amounts.append(False)
        if False in amounts or scope is None:
            continue
        if (amounts[0] is None) != (amounts[1] is None):
            invalid.setdefault("rent charged and received (one is blank; both are needed, or neither)", []).append(line)
            continue
        if (scope, month) in rows:
            invalid.setdefault("property and period listed twice", []).append(line)
            continue
        rows[scope, month] = amounts
    if unknown:
        problems.add("unknown_code", f"{label}: {len(unknown)} unknown property code(s).",
                     "Correct the property name, or ask ThroughLine to add it to the client mapping.")
    if units:
        problems.add("units", f"{label}: amounts on {_lines(units)} are not in US dollars and cents.",
                     "Export amounts in dollars with two decimals, such as $1,234.50.")
    for what, lines in invalid.items():
        problems.add("invalid_value", f"{label}: invalid {what} on {_lines(lines)}.",
                     "Correct those rows in the accounting export and send it again.")
    return rows


def map_delivery(folder, mapping):
    """Read and translate one delivery. Returns (mapped records, problems, file inventory)."""
    problems, out = Problems(), Mapped()
    files, inventory = _find(folder, mapping, problems)
    out.monthly = {}
    through, rent = None, {}
    if "work_orders" in files:
        _work_orders(files["work_orders"], mapping, problems, out)
    if "occupancy_leasing" in files:
        through = _leasing(files["occupancy_leasing"], mapping, problems, out)
    if "rent" in files:
        rent = _rent(files["rent"], mapping, problems, out)
    if through and out.cutoff and (through + timedelta(days=1)).isoformat() != out.cutoff:
        problems.add("dates_disagree", f"The work orders were exported for the {out.cutoff} cutoff but the leasing "
                                       f"workbook has data through {through.isoformat()}.",
                     "Export all three files for the same weekly cutoff.")
    elif through and not out.cutoff and "work_orders" not in files:
        out.cutoff = (through + timedelta(days=1)).isoformat()
    for key in sorted(set(rent) - set(out.monthly)):
        problems.add("rent_without_month", f"Rent collection: {key[0]} {key[1]} has rent but no occupancy row.",
                     "Check the property and period in the accounting export.")
    if out.cutoff:
        months = [m for m in sample.MONTHS if m < out.cutoff[:7]]
        expected = [s[0] for s in out.tables["scopes"] if s[2] != "common_area"]
        gaps = [f"{scope} {m}" for scope in expected for m in months if (scope, m) not in out.monthly]
        if gaps:
            problems.add("incomplete", f"Occupancy is missing for {_listed(gaps)}. A missing month is never "
                                       "treated as zero.",
                         "Export every month from the start of reporting for every property.")
        late = [f"{s} {m}" for s, m in out.monthly if m >= out.cutoff[:7] or m < sample.MONTHS[0]]
        if late:
            problems.add("date_range", f"Monthly rows outside the reporting months: {_listed(late)}.",
                         "Export complete months before the cutoff month only.")
    rows = []
    for (scope, month), item in sorted(out.monthly.items()):
        due, collected = rent.get((scope, month), (None, None))
        rows.append((scope, month, item["occupied"], item["vacant"], item["unknown"],
                     *(item.get(k) for k in ("expiring", "renewed", "move_outs", "signed", "unleased", "made_ready")),
                     due, collected, *(item.get(k) for k in ("invitations", "responses", "score_sum"))))
    out.tables["monthly"] = rows
    out.tables["requests"].sort()
    out.tables["events"].sort(key=lambda e: e[:3])
    known = {s[0] for s in out.tables["scopes"]}
    used = {r[0] for r in out.tables["requests"]} | {r[0] for r in rows}
    if out.tables["scopes"] and used - known:
        problems.add("unknown_property", f"Records use properties missing from the Properties sheet: {_listed(used - known)}.",
                     "Add every property to the Properties sheet.")
    return out, problems, inventory


# ---- comparing with earlier deliveries -----------------------------------------------------
def _cut(tables, day):
    spec = delivery.cutoffs()[day]
    keep = {"requests": lambda r: r[2] < day, "events": lambda r: r[4] < spec["stop_exclusive"],
            "monthly": lambda r: r[1] < day[:7], "durations": lambda r: r[1] < day[:7], "scopes": lambda r: True}
    return {name: [r for r in rows if keep[name](r)] for name, rows in tables.items()}


def _normalized(tables):
    return {name: sorted(set(rows)) if name == "events" else sorted(rows) for name, rows in tables.items()}


def _known(folder):
    """Cutoffs already accepted (history) or waiting in the inbox, with their records."""
    found = {}
    if (folder / history.DB).is_file():
        with history.archive(folder) as db:
            for day in delivery.cutoffs():
                spec = delivery.cutoffs()[day]
                if db.execute("SELECT 1 FROM batches WHERE stop_exclusive=?", (spec["stop_exclusive"],)).fetchone():
                    found[day] = ("history", _normalized(history._tables_at(db, spec)))
    inbox = folder / "inbox"
    for day, spec in delivery.cutoffs().items():
        if day not in found and (inbox / day).is_dir():
            try:
                _, tables, _ = delivery.read(inbox / day, spec)
            except ValueError:
                continue
            tables["scopes"] = [s for s in sample.SCOPES]
            found[day] = ("inbox", _normalized(tables))
    return found


def _differences(mine, theirs):
    changed = {}
    for name in sample.FIELDS:
        a, b = set(mine.get(name, [])), set(theirs.get(name, []))
        if a != b:
            changed[name] = len(a ^ b)
    return changed


TABLE_WORDS = {"scopes": "property", "requests": "work order", "events": "work-order step", "monthly": "monthly total",
               "durations": "leasing or make-ready cycle"}


def _describe(changed):
    return ", ".join(f"{n} {TABLE_WORDS[t]}{'s' if n > 1 else ''}" for t, n in changed.items())


def decide(folder, out, problems):
    """Compare a cleanly mapped delivery with what is already accepted. Returns 'accepted' or 'duplicate'."""
    specs = delivery.cutoffs()
    day = out.cutoff
    if day not in specs:
        problems.add("unknown_cutoff", f"The delivery is for the {day} cutoff. This fictional exercise has approved "
                                       f"controls only for {', '.join(specs)}.",
                     "Send a delivery for one of the approved weekly cutoffs.")
        return None
    known = _known(folder)
    mine = _normalized(out.tables)
    if day in known:
        changed = _differences(mine, known[day][1])
        if not changed:
            return "duplicate"
        problems.add("conflicting_resubmission", f"A delivery for the {day} cutoff was already accepted. This one "
                                                 f"differs in {_describe(changed)}.",
                     "If the earlier delivery was wrong, ThroughLine must review it before replacing anything; "
                     "accepted history is never silently changed.")
        return None
    order = list(specs)
    position = order.index(day)
    if position and order[position - 1] not in known:
        problems.add("out_of_order", f"The {order[position - 1]} cutoff has not been delivered yet. Deliveries load "
                                     "in date order.",
                     f"Send the {order[position - 1]} delivery first; this one can then be sent again.")
        return None
    if position:
        earlier = order[position - 1]
        changed = _differences(_normalized(_cut(out.tables, earlier)), known[earlier][1])
        if changed:
            problems.add("conflicts_earlier", f"This delivery changes records already accepted for the {earlier} "
                                              f"cutoff: {_describe(changed)}.",
                         "Exports are cumulative and earlier records must not change. Ask the client what changed "
                         "in the source system; ThroughLine reviews any correction before history changes.")
            return None
    return "accepted"


def _write_standard(out, target):
    """The mapped records in ThroughLine's standard delivery layout, for the existing importer."""
    target.mkdir(parents=True)
    spec = delivery.cutoffs()[out.cutoff]
    for name, fields in sample.FIELDS.items():
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(fields)
        rows = out.tables[name]
        if name == "scopes":
            order = [s[0] for s in sample.SCOPES]
            rows = sorted(rows, key=lambda s: order.index(s[0]))
        writer.writerows(rows)
        (target / f"{name}.csv").write_bytes(buffer.getvalue().encode("utf-8"))
    (target / "manifest.json").write_bytes(
        (json.dumps(delivery._manifest(spec, "standard"), indent=2) + "\n").encode("utf-8"))


# ---- the intake stage ----------------------------------------------------------------------------
def _paths(folder):
    root = folder / FOLDER
    if root.is_symlink():
        raise ValueError("expected a local intake folder")
    paths = {name: root / name for name in ("incoming", "received", "quarantine", "staging")}
    for path in paths.values():
        if path.is_symlink():
            raise ValueError("expected local intake folders")
        path.mkdir(parents=True, exist_ok=True)
    return paths


def _connect(folder):
    path = folder / DB
    if path.is_symlink():
        raise ValueError("expected a local intake database")
    db = sqlite3.connect(path, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _why(problems, name):
    lines = [f"# Why '{name}' was held", "",
             "Nothing from this delivery was loaded. Fix each item, then place the corrected files in the "
             "intake folder as a new delivery.", ""]
    if name == "Restricted delivery":
        lines += ["Remove the restricted source folder from incoming before retrying or backing up.", ""]
    for p in problems:
        lines += [f"- **{p['message']}**", f"  What to fix: {p['fix']}"]
    return "\n".join(lines) + "\n"


def _move(source, target_dir, number, name):
    destination = target_dir / f"{number:04d} {name}"
    source.replace(destination)
    return destination


def resume(folder):
    """Finish staging left half-done by an interrupted run; discard anything never accepted."""
    paths = _paths(folder)
    with closing(_connect(folder)) as db:
        for staged in sorted(paths["staging"].iterdir()):
            row = db.execute("SELECT cutoff FROM deliveries WHERE fingerprint=? AND status='accepted'",
                             (staged.name,)).fetchone()
            target = folder / "inbox" / (row["cutoff"] if row else "")
            if row and not target.exists():
                (folder / "inbox").mkdir(exist_ok=True)
                staged.replace(target)
            else:
                shutil.rmtree(staged)


class _Property:
    """The property firm's translation, comparison and staging (Phase 3)."""

    Mapped = Mapped

    @staticmethod
    def map_delivery(entry, mapping):
        return map_delivery(entry, mapping)

    @staticmethod
    def decide(folder, out, problems, mapping):
        return decide(folder, out, problems)

    @staticmethod
    def write_standard(out, target, mapping):
        _write_standard(out, target)

    @staticmethod
    def verify_staged(target, out, mapping):
        delivery.read(target, delivery.cutoffs()[out.cutoff])


def profile(mapping):
    """The configuration a mapping belongs to: the property firm (Phase 3) or a services client (Phase 4.5)."""
    if mapping.get("profile", "property") == "services":
        from . import services
        return services
    return _Property


def pending_labels(folder):
    """Source names are untrusted: show only the number of deliveries waiting."""
    incoming = folder / FOLDER / "incoming"
    if not incoming.is_dir() or incoming.is_symlink():
        return []
    count = sum(p.name != ".DS_Store" for p in incoming.iterdir())
    return [f"Delivery {i + 1}" for i in range(count)]


def _candidate(entry, mapping, kind):
    started = time.monotonic()
    if entry.is_symlink() or not entry.is_dir():
        problems = Problems()
        problems.add("unexpected_entry", "An entry is not a delivery folder.",
                     "Put each delivery's files in their own folder inside the intake folder.")
        return entry, hashlib.sha256(entry.name.encode()).hexdigest(), kind.Mapped(), problems, [], started
    files = [p for p in entry.iterdir() if p.name != ".DS_Store"]
    fingerprint = _fingerprint([p for p in files if p.is_file() and not p.is_symlink()])
    try:
        policies.require(policies.screen_cells([entry.name, *(p.name for p in files)]))
        out, problems, inventory = kind.map_delivery(entry, mapping)
    except policies.Refusal as exc:
        # Discard any partial mapping and diagnostics from other files.
        out, problems, inventory = kind.Mapped(), Problems(), []
        rule = exc.decision
        problems.add(rule.control, rule.message, rule.fix)
        problems.items[0].update(verdict=rule.verdict, stage=rule.stage, version=rule.version)
    return entry, fingerprint, out, problems, inventory, started


def process(folder, firm, run_id=None):
    """Decide every delivery waiting in the intake folder. Returns one outcome per delivery."""
    mapping = load_mapping(firm)
    kind = profile(mapping)
    paths = _paths(folder)
    resume(folder)
    waiting = [p for p in sorted(paths["incoming"].iterdir()) if p.name != ".DS_Store"]
    # Even a known fingerprint must pass today's policy before archiving the source.
    candidates = [_candidate(entry, mapping, kind) for entry in waiting]
    # Earlier cutoffs first, so a week's delivery can follow the one before it in the same run.
    candidates.sort(key=lambda c: (c[2].cutoff or "9999") if c[2] else "9999")
    outcomes = []
    with closing(_connect(folder)) as db:
        for entry, fingerprint, out, problems, inventory, started in candidates:
            # Do not copy rejected or unscreenable material into the workspace archive.
            # Leave the original in place for source-side removal, even on a retry.
            blocked = problems.restricted()
            name = entry.name
            if blocked:
                name = "Restricted delivery"
                fingerprint = hashlib.sha256(f"held:{policies.VERSION}:{fingerprint}".encode()).hexdigest()
                inventory, out = [], kind.Mapped()
            earlier = db.execute("SELECT id, status FROM deliveries WHERE fingerprint=? AND status<>'repeat'",
                                  (fingerprint,)).fetchone()
            if blocked and earlier:
                outcomes.append({"id": earlier["id"], "name": name, "cutoff": None, "status": "quarantined",
                                 "problems": problems.items, "notes": [], "processing_ms": 0, "repeat_of": earlier["id"]})
                continue
            if earlier:
                status, decision = "repeat", None
            elif problems:
                status, decision = "quarantined", None
            else:
                decision = kind.decide(folder, out, problems, mapping)
                status = "quarantined" if problems or decision is None else decision
            staged = None
            if status == "accepted":
                staged = paths["staging"] / fingerprint
                if staged.exists():
                    shutil.rmtree(staged)
                kind.write_standard(out, staged, mapping)
                try:
                    kind.verify_staged(staged, out, mapping)
                except (ValueError, KeyError) as exc:
                    shutil.rmtree(staged)
                    staged, status = None, "quarantined"
                    problems.add("controls", f"The translated records do not match the approved fictional records "
                                             f"for {out.cutoff} ({exc}). The mapping may be wrong.",
                                 "ThroughLine checks the client mapping file against the export before retrying.")
            elapsed = round((time.monotonic() - started) * 1000)
            number = db.execute(
                """INSERT INTO deliveries (received_at, name, fingerprint, cutoff, status, problems, notes, files,
                                           mapping_version, run_id, processing_ms, repeat_of)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (_now(), name, fingerprint, out.cutoff, status, json.dumps(problems.items),
                 json.dumps(out.notes), json.dumps(inventory), mapping["version"], run_id, elapsed,
                 earlier["id"] if earlier else None)).lastrowid
            if staged is not None:
                (folder / "inbox").mkdir(exist_ok=True)
                staged.replace(folder / "inbox" / out.cutoff)
            if status == "quarantined":
                if blocked:
                    destination = paths["quarantine"] / f"{number:04d} {name}"
                    destination.mkdir()
                else:
                    destination = _move(entry, paths["quarantine"], number, name)
                if destination.is_dir():
                    (destination / "WHY-HELD.md").write_text(_why(problems.items, name), encoding="utf-8")
            else:
                _move(entry, paths["received"], number, entry.name)
            outcomes.append({"id": number, "name": name, "cutoff": out.cutoff, "status": status,
                             "problems": problems.items, "notes": out.notes, "processing_ms": elapsed,
                             "repeat_of": earlier["id"] if earlier else None})
    return outcomes


def record_time(folder, delivery_id, activity, minutes):
    with closing(_connect(folder)) as db:
        if not db.execute("SELECT 1 FROM deliveries WHERE id=?", (delivery_id,)).fetchone():
            raise LookupError("unknown delivery")
        db.execute("INSERT INTO review_time (delivery_id, activity, minutes, recorded_at) VALUES (?, ?, ?, ?)",
                   (delivery_id, activity, minutes, _now()))


def deliveries(folder, limit=100):
    path = folder / DB
    if not path.is_file():
        return []
    with closing(results.reader(path)) as db:
        rows = [dict(r) for r in db.execute("SELECT * FROM deliveries ORDER BY id DESC LIMIT ?", (limit,))]
        minutes = {}
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='review_time'").fetchone():
            for r in db.execute("SELECT delivery_id, activity, sum(minutes) m FROM review_time GROUP BY 1, 2"):
                minutes.setdefault(r["delivery_id"], {})[r["activity"]] = r["m"]
    for row in rows:
        for key in ("problems", "notes", "files"):
            row[key] = json.loads(row[key])
        row["human_minutes"] = minutes.get(row["id"], {})
    return rows


def claim(folder):
    """Intake writes the inbox, so it shares the reporting workflow's lock while it does."""
    return automation.claim(folder)
