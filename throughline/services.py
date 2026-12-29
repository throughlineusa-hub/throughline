"""Phase 4.5 engagement ledger: the services configuration from an accepted delivery to recorded findings.

    intake (mapping) → standard records in inbox/<cutoff> → three backtests → ledger → figures → checks

The same intake stage that handles the property firm's exports calls this module for a mapping whose
profile is "services". It translates an accounting P&L laid out with months across the top and a billing
system's job list, reconciles them, and stages the whole delivery or holds it with plain-language
reasons. Blank amounts are never treated as zero.

The ledger (ledger.sqlite in the engagement's own folder) is append-only: an earlier month never changes.
Figures come from reviewed SQL (sql/services_monthly.sql, sql/services_lines.sql). Checks reuse the
property monitoring engine's monthly range-and-trend method on gross margin, with the setting in
synthetic/services/rules.json, and are recorded once per cutoff with a fingerprint.

Loading and checking is an automation, so it passes three backtests in disposable copies first and the
live result must equal them (automation-rule.md).
"""

import csv
import hashlib
import io
import json
import re
import shutil
import sqlite3
import time
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import TemporaryDirectory

from . import automation, config_registry, database, methods, monitoring, policies, services_sample, xlsx

PROFILE = "services"
LEDGER = "ledger.sqlite"
MARKER = "engagement.json"
RULES = database.ROOT / "synthetic" / "services" / "rules.json"
ENGINE = "2026-12-21.s1"  # services checks; the method itself is monitoring.ENGINE's monthly_range
CATEGORIES = ("revenue", "direct_labor", "subcontract", "overhead", "client_total", "ignore")
SOURCES = ("ledger", "jobs")
SCHEMA = """
CREATE TABLE IF NOT EXISTS batches (id INTEGER PRIMARY KEY, client TEXT NOT NULL, cutoff TEXT NOT NULL UNIQUE,
    through TEXT NOT NULL, digest TEXT NOT NULL, mapping_version TEXT NOT NULL, loaded_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS lines (code TEXT PRIMARY KEY, label TEXT NOT NULL, batch INTEGER NOT NULL REFERENCES batches(id));
CREATE TABLE IF NOT EXISTS pl (month TEXT NOT NULL, category TEXT NOT NULL, line TEXT NOT NULL,
    cents INTEGER NOT NULL CHECK (cents >= 0), batch INTEGER NOT NULL REFERENCES batches(id),
    PRIMARY KEY (month, category, line));
CREATE TABLE IF NOT EXISTS client_totals (month TEXT NOT NULL, measure TEXT NOT NULL, cents INTEGER NOT NULL,
    batch INTEGER NOT NULL REFERENCES batches(id), PRIMARY KEY (month, measure));
CREATE TABLE IF NOT EXISTS jobs (job TEXT PRIMARY KEY, line TEXT NOT NULL, month TEXT NOT NULL,
    invoiced_cents INTEGER NOT NULL CHECK (invoiced_cents >= 0), staff_cents INTEGER NOT NULL CHECK (staff_cents >= 0),
    subcontract_cents INTEGER NOT NULL CHECK (subcontract_cents >= 0), batch INTEGER NOT NULL REFERENCES batches(id));
CREATE TABLE IF NOT EXISTS checks (cutoff TEXT NOT NULL, key TEXT NOT NULL, rule TEXT NOT NULL, kind TEXT NOT NULL,
    title TEXT NOT NULL, body TEXT NOT NULL, digest TEXT NOT NULL, engine TEXT NOT NULL, rules_version TEXT NOT NULL,
    recorded_at TEXT NOT NULL, PRIMARY KEY (cutoff, key));
CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, started_at TEXT NOT NULL, actor TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('running', 'success', 'failed')), message TEXT NOT NULL DEFAULT '',
    recovery TEXT NOT NULL DEFAULT '', finished_at TEXT, duration_ms INTEGER, added INTEGER NOT NULL DEFAULT 0,
    new_checks INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS run_backtests (run_id INTEGER NOT NULL REFERENCES runs(id), attempt INTEGER NOT NULL,
    scenario TEXT NOT NULL, status TEXT NOT NULL CHECK (status IN ('pass', 'fail')), message TEXT NOT NULL,
    duration_ms INTEGER NOT NULL, PRIMARY KEY (run_id, attempt));
"""
KEEP = ("batches", "lines", "pl", "client_totals", "jobs", "checks", "run_backtests")
TRIGGERS = "".join(
    f"CREATE TRIGGER IF NOT EXISTS {t}_keep BEFORE UPDATE ON {t} BEGIN SELECT RAISE(ABORT, 'the engagement ledger is append-only'); END;"
    f"CREATE TRIGGER IF NOT EXISTS {t}_stay BEFORE DELETE ON {t} BEGIN SELECT RAISE(ABORT, 'the engagement ledger is append-only'); END;"
    for t in KEEP) + """
CREATE TRIGGER IF NOT EXISTS runs_keep BEFORE UPDATE ON runs WHEN OLD.status <> 'running'
BEGIN SELECT RAISE(ABORT, 'completed runs cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS runs_stay BEFORE DELETE ON runs BEGIN SELECT RAISE(ABORT, 'run history cannot be deleted'); END;
"""
LOGICAL = ("batches", "lines", "pl", "client_totals", "jobs", "checks")
# Independent hand answers (synthetic/services/expected-results.md), typed, not computed by this module.
HAND = {
    ("SVC-NORTH", "2026-07-01"): {"months": 6, "gross_margin_pct": {"2026-01": 45.42, "2026-03": 41.15, "2026-06": 33.39},
                                  "revenue": {"2026-06": 93000.0}, "client_gross_margin_pct": {"2026-06": 55.16},
                                  "PRJ": {"2026-01": (30.0, 25.0), "2026-06": (15.0, 48.39)},
                                  "kind": "problem"},
    ("SVC-NORTH", "2026-04-01"): {"months": 3, "gross_margin_pct": {"2026-03": 41.15}, "kind": "missing"},
    ("SVC-NORTH", "2026-08-01"): {"months": 7, "gross_margin_pct": {"2026-07": 36.93}, "kind": "no_action"},
    ("SVC-NORTH", "2026-10-01"): {"months": 9, "gross_margin_pct": {"2026-09": 39.66}, "kind": "no_action"},
    ("SVC-SOUTH", "2026-07-01"): {"months": 6, "gross_margin_pct": {"2026-01": 52.86, "2026-06": 52.78}, "kind": "no_action"},
}


class LedgerError(ValueError):
    """A ledger or check that cannot be trusted; nothing was changed."""


class ChangedEvidence(LedgerError):
    """A recorded check would come out differently from the same records."""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def load_rules(version=None):
    """The current rules, or the exact version an earlier check was recorded under."""
    current = json.loads(RULES.read_text(encoding="utf-8"))
    if version in (None, current["version"]):
        return current
    for path in sorted((RULES.parent / "rules-history").glob("*.json")):
        earlier = json.loads(path.read_text(encoding="utf-8"))
        if earlier["version"] == version:
            return earlier
    raise ChangedEvidence(f"rule version {version}, used by a recorded check, is no longer available")


def approved_since(rule_id, version):
    """True when a check used a setting that was proposed then and the same setting is approved now."""
    then = next((r for r in load_rules(version)["rules"] if r["id"] == rule_id), None)
    now = next((r for r in load_rules()["rules"] if r["id"] == rule_id), None)
    return bool(then and now and then.get("status") == "proposed" and now.get("status") == "approved" and then["params"] == now["params"])


def is_engagement(folder):
    return (Path(folder) / MARKER).is_file()


def marker(folder):
    """The engagement this folder belongs to, written when the folder was created from the registry."""
    path = Path(folder) / MARKER
    if path.is_symlink() or not path.is_file():
        raise LedgerError("this folder is not an engagement workspace")
    return json.loads(path.read_text(encoding="utf-8"))


# ---- mapping check ---------------------------------------------------------------------------
def _configured_clients():
    """Services mapping codes approved via centralized config/organizations/*.json."""
    try:
        orgs = config_registry.load_all().get("organizations", {}).values()
    except config_registry.ConfigRegistryError:
        return set()
    return {o["mapping"] for o in orgs if o.get("profile") == PROFILE and o.get("mapping")}


def check_mapping(mapping, business_keys):
    def keys(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                yield k
                yield from keys(v)
        elif isinstance(obj, list):
            for v in obj:
                yield from keys(v)
    if set(keys(mapping)) & business_keys:
        raise ValueError("client mapping contains business-rule settings; keep those in the rule files")
    if mapping.get("profile") != PROFILE or set(mapping["sources"]) != set(SOURCES):
        raise ValueError("a services mapping must describe the P&L workbook and the job list")
    if mapping["client"] not in services_sample.CLIENTS and mapping["client"] not in _configured_clients():
        raise ValueError("client mapping names a client ThroughLine has no approved fictional deliveries for")
    lines = set(mapping["lines"].values())
    for label, spec in mapping["sources"]["ledger"]["accounts"].items():
        if spec.get("category") not in CATEGORIES:
            raise ValueError(f"account '{label}' maps to a category ThroughLine does not use")
        if spec["category"] == "revenue" and spec.get("line") not in lines:
            raise ValueError(f"account '{label}' maps revenue to an unknown service line")
        if spec["category"] == "client_total" and spec.get("measure") not in ("total_revenue", "gross_profit"):
            raise ValueError(f"account '{label}' maps to an unknown client total")
    if set(mapping["sources"]["jobs"]["columns"]) != {"job", "line", "completed", "invoiced", "staff", "subcontract"}:
        raise ValueError("client mapping for jobs must map exactly: completed, invoiced, job, line, staff, subcontract")
    subtracts = set(mapping.get("client_definitions", {}).get("gross_profit", {}).get("subtracts", []))
    if not subtracts or subtracts - {"direct_labor", "subcontract"}:
        raise ValueError("client mapping must describe which costs the client's own gross profit subtracts")
    return mapping


# ---- translating one delivery ------------------------------------------------------------------
class Mapped:
    def __init__(self):
        self.cutoff = None
        self.through = None
        self.tables = {name: [] for name in services_sample.FIELDS}
        self.notes = []
        self.counts = {}


def _cents(value):
    """A spreadsheet number of dollars to whole cents, exactly. Blank stays None."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, str):
        raise ValueError
    try:
        cents = Decimal(repr(float(value))) * 100
    except (InvalidOperation, ValueError):
        raise ValueError from None
    if cents != cents.to_integral_value() or cents < 0:
        raise ValueError
    return int(cents)


def _ledger(path, mapping, problems, out):
    from . import intake
    spec = mapping["sources"]["ledger"]
    label = spec["label"]
    try:
        sheets = xlsx.read(path.read_bytes())
    except xlsx.WorkbookError as exc:
        problems.add("unreadable", f"{label}: {exc}.", "Export the workbook again as .xlsx.")
        return None
    intake._screen_workbook(sheets, spec)
    rows = sheets.get(spec["sheet"])
    if rows is None:
        problems.add("missing_sheet", f"{label}: the '{spec['sheet']}' sheet is missing.",
                     "Export the full workbook, including every sheet.")
        return None
    for row in rows:
        policies.require(policies.screen_cells(row))
    header = next((i for i, r in enumerate(rows[:25]) if r and str(r[0] or "").strip() == spec["account_header"]), None)
    if header is None:
        problems.add("missing_column", f"{label}: no '{spec['account_header']}' column was found.",
                     "Export the P&L with accounts down the side and months across the top.")
        return None
    if any(row and row != [spec.get("title")] for row in rows[:header]):
        raise policies.Refusal(policies.UNMAPPED)
    for row in rows[header + 1:]:
        if row and (row[0] not in spec["accounts"] or len(row) > len(rows[header])):
            raise policies.Refusal(policies.UNMAPPED)
    months, bad = [], []
    for cell in rows[header][1:]:
        if cell in (None, ""):
            raise policies.Refusal(policies.UNMAPPED)
        try:
            months.append(datetime.strptime(str(cell).strip(), spec["month_header"]).date().isoformat()[:7])
        except ValueError:
            bad.append(str(cell))
    if bad or not months:
        problems.add("month_header", f"{label}: month headings missing or not recognized.",
                     "Export one column per month, or ask ThroughLine to record the new heading format in the mapping.")
        return None
    expected = []
    month = months[0]
    while len(expected) < len(months):
        expected.append(month)
        y, m = int(month[:4]), int(month[5:])
        month = f"{y + (m == 12)}-{1 if m == 12 else m + 1:02d}"
    if months != expected:
        problems.add("months_out_of_order", f"{label}: months are not consecutive: {', '.join(months)}.",
                     "Export every month in order with no gaps.")
        return None
    accounts = spec["accounts"]
    blanks, invalid = [], []
    totals = {}
    pl = {}
    for row in rows[header + 1:]:
        name = str(row[0]).strip() if row and row[0] not in (None, "") else ""
        if not name:
            continue
        target = accounts[name]
        if target["category"] == "ignore":
            if any(isinstance(value, str) for value in row[1:]):
                raise policies.Refusal(policies.UNMAPPED)
            continue
        for i, month in enumerate(months):
            value = row[i + 1] if i + 1 < len(row) else None
            try:
                cents = _cents(value)
            except ValueError:
                invalid.append(f"{name} {services_sample.month_label(month)}")
                continue
            if cents is None:
                blanks.append(f"{name} {services_sample.month_label(month)}")
                continue
            if target["category"] == "client_total":
                totals[month, target["measure"]] = totals.get((month, target["measure"]), 0) + cents
            else:
                key = (month, target["category"], target.get("line", ""))
                pl[key] = pl.get(key, 0) + cents
    if blanks:
        problems.add("blank_amount", f"{label}: blank amounts for {intake._listed(blanks)}. A blank is never treated as zero.",
                     "Enter the amount, or 0.00 if the account truly had nothing that month, and export again.")
    if invalid:
        problems.add("invalid_value", f"{label}: amounts that are not dollars and cents for {intake._listed(invalid)}.",
                     "Export plain numbers with at most two decimals and no negative amounts.")
    through = None
    notes = sheets.get(spec["data_through"]["sheet"]) or []
    found = next((r[1] for r in notes if r and str(r[0] or "").strip() == spec["data_through"]["label"] and len(r) > 1), None)
    try:
        through = datetime.strptime(str(found).strip(), spec["data_through"]["format"]).date()
    except (TypeError, ValueError):
        problems.add("missing_date", f"{label}: no '{spec['data_through']['label']}' date was found.",
                     "Include the date the P&L was prepared through.")
    lines = set(mapping["lines"].values())
    for month in months:
        missing = [line for line in sorted(lines) if (month, "revenue", line) not in pl]
        for cat in ("direct_labor", "subcontract"):
            if (month, cat, "") not in pl:
                missing.append(cat.replace("_", " "))
        if missing and not blanks:
            problems.add("incomplete", f"{label}: {services_sample.month_label(month)} has no row for {', '.join(missing)}.",
                         "Export every revenue, staff-time and subcontractor account for every month.")
    return {"months": months, "pl": pl, "totals": totals, "through": through}


def _jobs(path, mapping, problems):
    from . import intake
    spec = mapping["sources"]["jobs"]
    label = spec["label"]
    read = intake._csv(path, spec, problems, label)
    if read is None:
        return None
    meta, body = read
    names = mapping["lines"]
    unknown, invalid, blanks, units, seen, rows = set(), {}, [], [], set(), []
    for line_no, row in body:
        code = names.get(row["line"])
        if code is None:
            unknown.add(row["line"] or "(blank)")
            continue
        job = row["job"]
        if not job:
            invalid.setdefault("job number", []).append(line_no)
            continue
        if job in seen:
            invalid.setdefault("job listed twice", []).append(line_no)
            continue
        seen.add(job)
        try:
            month = datetime.strptime(row["completed"], spec["date_format"]).date().isoformat()[:7]
        except ValueError:
            invalid.setdefault("completion date", []).append(line_no)
            continue
        amounts = []
        for field in ("invoiced", "staff", "subcontract"):
            text = row[field]
            if not text:
                blanks.append(line_no)
                amounts.append(None)
                continue
            try:
                amounts.append(intake._money(text, spec["money"]))
            except ValueError:
                (units if re.search(r"[€£¥]|USD|EUR|k$", text) else invalid.setdefault("amount", [])).append(line_no)
                amounts.append(False)
        if any(a is None or a is False for a in amounts):
            continue
        rows.append((job, code, month, *amounts))
    footer = spec.get("footer")
    if footer and meta["footer"] is None:
        problems.add("missing_footer", f"{label}: the '{footer['prefix']}' line is missing, so the export may be cut short.",
                     "Export the whole job list again; the billing system adds the count at the end.")
    elif footer and meta["footer"][1] != str(len(body)):
        problems.add("row_count", f"{label}: the export says {meta['footer'][1]} jobs but has {len(body)}.",
                     "Export the whole job list again.")
    if unknown:
        problems.add("unknown_code", f"{label}: {len(unknown)} unknown service code(s).",
                     "Correct the service name, or ask ThroughLine to add it to the client mapping.")
    if blanks:
        problems.add("blank_amount", f"{label}: blank amounts on {intake._lines(blanks)}. A blank is never treated as zero.",
                     "Enter every amount, including 0.00 where a job had no subcontractor, and export again.")
    if units:
        problems.add("units", f"{label}: amounts on {intake._lines(units)} are not in US dollars and cents.",
                     "Export amounts in dollars with two decimals.")
    for what, numbers in invalid.items():
        problems.add("invalid_value", f"{label}: invalid {what} on {intake._lines(numbers)}.",
                     "Correct those rows in the billing system and export again.")
    return sorted(rows)


def map_delivery(folder, mapping):
    """Read, translate and reconcile one delivery. Returns (mapped records, problems, file inventory)."""
    from . import intake
    problems, out = intake.Problems(), Mapped()
    files, inventory = intake._find(folder, mapping, problems)
    ledger = _ledger(files["ledger"], mapping, problems, out) if "ledger" in files else None
    jobs = _jobs(files["jobs"], mapping, problems) if "jobs" in files else None
    if ledger is None or jobs is None or problems:
        return out, problems, inventory
    months, pl, totals = ledger["months"], ledger["pl"], ledger["totals"]
    last = date.fromisoformat(months[-1] + "-01")
    month_end = (last.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    if ledger["through"] and ledger["through"] != month_end:
        problems.add("dates_disagree", f"The P&L says it was prepared through {ledger['through'].isoformat()} but its "
                                       f"last month ends {month_end.isoformat()}.",
                     "Export complete months only, through the end of the last month.")
    out.through = month_end.isoformat()
    out.cutoff = (month_end + timedelta(days=1)).isoformat()
    outside = sorted({j[2] for j in jobs} - set(months))
    if outside:
        problems.add("date_range", f"Jobs completed in months the P&L does not cover: {', '.join(outside)}.",
                     "Export the job list for the same months as the P&L.")
    by = {}
    for job, line, month, invoiced, staff, sub in jobs:
        item = by.setdefault((month, line), [0, 0, 0])
        item[0], item[1], item[2] = item[0] + invoiced, item[1] + staff, item[2] + sub
    lines = sorted(set(mapping["lines"].values()))
    for month in months:
        name = services_sample.month_label(month)
        for line in lines:
            billed = by.get((month, line), [0, 0, 0])[0]
            booked = pl.get((month, "revenue", line))
            if booked is not None and billed != booked:
                problems.add("reconciliation", f"{name}: the P&L shows ${booked / 100:,.2f} of {line} revenue but the "
                                               f"job list invoices ${billed / 100:,.2f}.",
                             "Ask the client which is right; ThroughLine never adjusts either figure to make them agree.")
        for cat, index, what in (("direct_labor", 1, "staff time"), ("subcontract", 2, "subcontractor cost")):
            booked = pl.get((month, cat, ""))
            listed = sum(v[index] for (m, _), v in by.items() if m == month)
            if booked is not None and booked != listed:
                problems.add("reconciliation", f"{name}: the P&L shows ${booked / 100:,.2f} of {what} but the job list "
                                               f"adds to ${listed / 100:,.2f}.",
                             "Ask the client which is right; ThroughLine never adjusts either figure to make them agree.")
        revenue = sum(pl.get((month, "revenue", line), 0) for line in lines)
        stated = totals.get((month, "total_revenue"))
        if stated is not None and stated != revenue:
            problems.add("totals_disagree", f"{name}: Total revenue is ${stated / 100:,.2f} but the revenue accounts add "
                                            f"to ${revenue / 100:,.2f}.", "Export the P&L again from the accounting system.")
        subtracts = mapping["client_definitions"]["gross_profit"]["subtracts"]
        expect = revenue - sum(pl.get((month, cat, ""), 0) for cat in subtracts)
        gp = totals.get((month, "gross_profit"))
        if gp is not None and gp != expect:
            problems.add("client_definition", f"{name}: the client's gross profit (${gp / 100:,.2f}) does not match its own "
                                              f"definition as recorded in the mapping (${expect / 100:,.2f}).",
                         "Ask the client how gross profit is calculated, then ThroughLine updates the mapping's description.")
    out.tables["lines"] = sorted((code, label) for label, code in mapping["lines"].items())
    out.tables["pl"] = sorted((m, c, line, v) for (m, c, line), v in pl.items())
    out.tables["client_totals"] = sorted((m, k, v) for (m, k), v in totals.items())
    out.tables["jobs"] = jobs
    out.counts = {"months": len(months), "jobs": len(jobs)}
    definition = mapping["client_definitions"]["gross_profit"]
    if set(definition["subtracts"]) != {"direct_labor", "subcontract"}:
        out.notes.append("Definitions differ: " + definition["text"] + " ThroughLine's gross margin also subtracts "
                         "subcontractors, so the report shows both.")
    return out, problems, inventory


# ---- comparing with earlier deliveries ----------------------------------------------------------
def _standard(folder):
    """Read standard records written by write_standard. Returns (tables, manifest)."""
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    tables = {}
    for name, fields in services_sample.FIELDS.items():
        rows = list(csv.reader(io.StringIO((folder / f"{name}.csv").read_text(encoding="utf-8"))))
        if not rows or tuple(rows[0]) != fields:
            raise LedgerError(f"{name}.csv does not have the standard columns")
        tables[name] = [tuple(int(v) if f.endswith("cents") else v for f, v in zip(fields, r)) for r in rows[1:]]
    return tables, manifest


def _cut(tables, cutoff):
    stop = cutoff[:7]
    return {"lines": tables["lines"], "pl": [r for r in tables["pl"] if r[0] < stop],
            "client_totals": [r for r in tables["client_totals"] if r[0] < stop],
            "jobs": [r for r in tables["jobs"] if r[2] < stop]}


def _ledger_tables(db):
    return {"lines": [tuple(r) for r in db.execute("SELECT code, label FROM lines ORDER BY code")],
            "pl": [tuple(r) for r in db.execute("SELECT month, category, line, cents FROM pl ORDER BY 1, 2, 3")],
            "client_totals": [tuple(r) for r in db.execute("SELECT month, measure, cents FROM client_totals ORDER BY 1, 2")],
            "jobs": [tuple(r) for r in db.execute("SELECT job, line, month, invoiced_cents, staff_cents, subcontract_cents "
                                                  "FROM jobs ORDER BY job")]}


def _known(folder, client):
    """Cutoffs already in the ledger or waiting in the inbox, with their records."""
    found = {}
    if (Path(folder) / LEDGER).is_file():
        with closing(_reader(folder)) as db:
            everything = _ledger_tables(db)
            for (cutoff,) in db.execute("SELECT cutoff FROM batches ORDER BY cutoff"):
                found[cutoff] = _cut(everything, cutoff)
    inbox = Path(folder) / "inbox"
    candidates = list(services_sample.controls().get(client, {}))
    if not candidates and inbox.is_dir():
        candidates = sorted(p.name for p in inbox.iterdir() if p.is_dir() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.name))
    for cutoff in candidates:
        where = inbox / cutoff
        if cutoff not in found and where.is_dir():
            try:
                found[cutoff] = _standard(where)[0]
            except (LedgerError, OSError, ValueError, KeyError):
                continue
    return found


def decide(folder, out, problems, mapping):
    """Compare a cleanly mapped delivery with what is already accepted. Returns 'accepted' or 'duplicate'."""
    client = mapping["client"]
    pinned = services_sample.controls().get(client, {})
    if pinned and out.cutoff not in pinned:
        problems.add("unknown_cutoff", f"The delivery runs through {out.through}. This fictional exercise has approved "
                                       f"deliveries for {client} only through {', '.join(p['through'] for p in pinned.values())}.",
                     "Send a delivery that ends on one of the approved dates.")
        return None
    if not pinned and client not in _configured_clients():
        problems.add("unknown_cutoff", f"ThroughLine has no approved fictional delivery configuration for {client}.",
                     "Register the fictional organization and mapping in config/ first.")
        return None
    known = _known(folder, client)
    if out.cutoff in known:
        if services_sample.digest(known[out.cutoff]) == services_sample.digest(out.tables):
            return "duplicate"
        problems.add("conflicting_resubmission", f"A delivery through {out.through} was already accepted and this one "
                                                 "differs from it.",
                     "If the earlier delivery was wrong, ThroughLine must review it before replacing anything; "
                     "accepted history is never silently changed.")
        return None
    if pinned:
        order = list(pinned)
        position = order.index(out.cutoff)
        if position and order[position - 1] not in known:
            problems.add("out_of_order", f"The delivery through {pinned[order[position - 1]]['through']} has not been "
                                         "accepted yet. Deliveries load in date order.",
                         "Send the earlier delivery first; this one can then be sent again.")
            return None
        if position:
            earlier = order[position - 1]
            if services_sample.digest(_cut(out.tables, earlier)) != services_sample.digest(known[earlier]):
                problems.add("conflicts_earlier", f"This delivery changes months already accepted through "
                                                  f"{pinned[earlier]['through']}.",
                             "Exports are cumulative and earlier months must not change. Ask the client what changed; "
                             "ThroughLine reviews any correction before history changes.")
                return None
    else:
        prior_cutoffs = sorted(known)
        if prior_cutoffs:
            latest = prior_cutoffs[-1]
            if out.cutoff < latest:
                problems.add("out_of_order", f"A later delivery ({latest}) has already been accepted. Deliveries load in date order.",
                             "Send cumulative deliveries in chronological order.")
                return None
            if services_sample.digest(_cut(out.tables, latest)) != services_sample.digest(known[latest]):
                problems.add("conflicts_earlier", f"This delivery changes months already accepted prior to {latest}.",
                             "Exports are cumulative and earlier months must not change. Ask the client what changed; "
                             "ThroughLine reviews any correction before history changes.")
                return None
    return "accepted"


def write_standard(out, target, mapping):
    target.mkdir(parents=True)
    for name, fields in services_sample.FIELDS.items():
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(out.tables[name])
        (target / f"{name}.csv").write_bytes(buffer.getvalue().encode("utf-8"))
    manifest = {"profile": PROFILE, "client": mapping["client"], "cutoff": out.cutoff, "through": out.through,
                "mapping_version": mapping["version"], "digest": services_sample.digest(out.tables)}
    (target / "manifest.json").write_bytes((json.dumps(manifest, indent=2) + "\n").encode("utf-8"))


def verify_staged(target, out, mapping):
    """The staged records must read back the same and match the approved fictional delivery."""
    tables, manifest = _standard(target)
    if services_sample.digest(tables) != manifest["digest"]:
        raise ValueError("the staged records changed while being written")
    pinned = services_sample.controls().get(mapping["client"], {}).get(out.cutoff)
    if pinned is not None and manifest["digest"] != pinned["digest"]:
        raise ValueError("they differ from the approved fictional records")


# ---- the ledger ---------------------------------------------------------------------------------
def _connect(folder):
    path = Path(folder) / LEDGER
    if path.is_symlink():
        raise LedgerError("expected a local engagement ledger")
    db = sqlite3.connect(path, isolation_level=None, timeout=10)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA + TRIGGERS)
    return db


def _reader(folder):
    path = Path(folder) / LEDGER
    if path.is_symlink() or not path.is_file():
        raise LedgerError("no verified engagement records yet")
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    return db


def available(folder, client):
    """Cutoffs waiting in the inbox, in chronological order (matching pinned sequence when pinned)."""
    pinned = list(services_sample.controls().get(client, {}))
    inbox = Path(folder) / "inbox"
    if pinned:
        present = [c for c in pinned if (inbox / c).is_dir()]
        return present if present and present == pinned[:len(present)] else []
    if client not in _configured_clients() or not inbox.is_dir():
        return []
    return sorted(p.name for p in inbox.iterdir() if p.is_dir() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.name))


def cutoffs(folder):
    if not (Path(folder) / LEDGER).is_file():
        return []
    with closing(_reader(folder)) as db:
        return [r["cutoff"] for r in db.execute("SELECT cutoff FROM batches ORDER BY cutoff")]


def _load(folder, client):
    """Add each waiting delivery to the ledger once, in order. Returns the number added."""
    added = 0
    with closing(_connect(folder)) as db:
        for cutoff in available(folder, client):
            if db.execute("SELECT 1 FROM batches WHERE cutoff=?", (cutoff,)).fetchone():
                continue
            tables, manifest = _standard(Path(folder) / "inbox" / cutoff)
            pinned = services_sample.controls().get(client, {}).get(cutoff)
            if manifest.get("client") != client or manifest.get("cutoff") != cutoff:
                raise LedgerError(f"the delivery for {cutoff} belongs to another client or date")
            actual_digest = services_sample.digest(tables)
            if actual_digest != manifest.get("digest"):
                raise LedgerError(f"the delivery for {cutoff} does not match its staged manifest digest")
            if pinned is not None and actual_digest != pinned["digest"]:
                raise LedgerError(f"the delivery for {cutoff} differs from the approved fictional records")
            stored = _ledger_tables(db)
            if services_sample.digest(_cut(tables, cutoff)) != actual_digest:
                raise LedgerError(f"the delivery for {cutoff} has months after its cutoff")
            for name in ("pl", "client_totals", "jobs"):
                keys = {r[:-1] if name != "jobs" else r[0]: r for r in stored[name]}
                for row in tables[name]:
                    key = row[:-1] if name != "jobs" else row[0]
                    if key in keys and keys[key] != row:
                        raise LedgerError(f"the delivery for {cutoff} changes a month already in the ledger")
                missing = set(stored[name]) - set(tables[name])
                if missing:
                    raise LedgerError(f"the delivery for {cutoff} leaves out records already in the ledger")
            db.execute("BEGIN IMMEDIATE")
            try:
                batch = db.execute("INSERT INTO batches (client, cutoff, through, digest, mapping_version, loaded_at) "
                                   "VALUES (?,?,?,?,?,?)", (client, cutoff, manifest["through"], actual_digest,
                                                            manifest["mapping_version"], _now())).lastrowid
                have = {n: set(stored[n]) for n in stored}
                db.executemany("INSERT INTO lines VALUES (?,?,?)",
                               [(*r, batch) for r in tables["lines"] if r not in have["lines"]])
                db.executemany("INSERT INTO pl VALUES (?,?,?,?,?)", [(*r, batch) for r in tables["pl"] if r not in have["pl"]])
                db.executemany("INSERT INTO client_totals VALUES (?,?,?,?)",
                               [(*r, batch) for r in tables["client_totals"] if r not in have["client_totals"]])
                db.executemany("INSERT INTO jobs VALUES (?,?,?,?,?,?,?)",
                               [(*r, batch) for r in tables["jobs"] if r not in have["jobs"]])
                if any(not m["reconciled"] for m in _months(db, cutoff)):
                    raise LedgerError(f"the delivery for {cutoff} does not reconcile with the job list")
                db.execute("COMMIT")
            except BaseException:
                db.execute("ROLLBACK")
                raise
            added += 1
    return added


def _months(db, cutoff):
    query = (database.SQL / "services_monthly.sql").read_text(encoding="utf-8")
    return [dict(r) for r in db.execute(query, {"stop_month": cutoff[:7]})]


def _dollars(cents):
    return None if cents is None else round(cents / 100, 2)


def figures(folder, cutoff):
    """Verified figures as of one cutoff: every month before the cutoff month, from the reviewed SQL."""
    with closing(_reader(folder)) as db:
        batch = db.execute("SELECT * FROM batches WHERE cutoff=?", (cutoff,)).fetchone()
        if batch is None:
            raise LedgerError("choose a verified engagement cutoff")
        months = _months(db, cutoff)
        lines = {r["code"]: r["label"] for r in db.execute("SELECT code, label FROM lines")}
        by_line = {}
        for r in db.execute((database.SQL / "services_lines.sql").read_text(encoding="utf-8"), {"stop_month": cutoff[:7]}):
            by_line.setdefault(r["month"], {})[r["line"]] = {
                "jobs": r["jobs"], "revenue": _dollars(r["revenue"]), "staff": _dollars(r["staff"]),
                "subcontract": _dollars(r["subcontract"]), "margin_pct": r["margin_pct"], "share_pct": r["share_pct"]}
    out = []
    for m in months:
        if not m["reconciled"]:
            raise LedgerError(f"{m['month']} does not reconcile with the job list; findings are held")
        out.append({"month": m["month"], "label": services_sample.month_label(m["month"]),
                    "revenue": _dollars(m["revenue"]), "direct_labor": _dollars(m["direct_labor"]),
                    "subcontract": _dollars(m["subcontract"]), "direct_cost": _dollars(m["direct_cost"]),
                    "gross_profit": _dollars(m["gross_profit"]), "gross_margin_pct": m["gross_margin_pct"],
                    "client_gross_profit": _dollars(m["client_gross_profit"]),
                    "client_gross_margin_pct": m["client_gross_margin_pct"], "overhead": _dollars(m["overhead"]),
                    "jobs": m["jobs"], "lines": by_line.get(m["month"], {})})
    return {"client": batch["client"], "cutoff": cutoff, "through": batch["through"], "digest": batch["digest"],
            "mapping_version": batch["mapping_version"], "lines": lines, "months": out}


# ---- checks ---------------------------------------------------------------------------------------
def _evaluate(folder, cutoff, engagement, template, rules):
    data = figures(folder, cutoff)
    found = []
    wanted = {s["rule"] for s in template["steps"] if s.get("rule")}
    for rule in rules["rules"]:
        if rule["id"] not in wanted:
            continue
        points = [{"period": m["month"], "label": m["label"], "value": m[rule["kpi"]],
                   "status": "known" if m[rule["kpi"]] is not None else "unknown",
                   "cause": None if m[rule["kpi"]] is not None else "coverage",
                   **({} if m[rule["kpi"]] is not None else {"reason": "no value for the month"})} for m in data["months"]]
        result = monitoring.METHODS[rule["method"]](rule, points, None, engagement, None)
        first, last = data["months"][0], data["months"][-1]
        related = [{"line": code, "label": data["lines"][code],
                    "first": {"month": first["label"], **{k: first["lines"].get(code, {}).get(k) for k in ("margin_pct", "share_pct")}},
                    "latest": {"month": last["label"], **{k: last["lines"].get(code, {}).get(k) for k in ("margin_pct", "share_pct")}}}
                   for code in sorted(data["lines"])]
        body = {**result, "rule": {"id": rule["id"], "version": rules["version"], "params": rule["params"],
                                   "status": rule.get("status", "approved")},
                "calculation": rule["text"]["calculation"], "why": rule["text"]["why"].format(**rule["params"]),
                "hypotheses": template["hypotheses"], "steps": template["investigate_next"],
                "review_next": rule["text"]["review_next"],
                "limitations": template["limitations"] + ([f"The {rule['label'].lower()} setting is proposed, awaiting "
                                                            "founder approval."] if rule.get("status") == "proposed" else []),
                "counts": {"months": len(data["months"]), "jobs_latest": last["jobs"], "revenue_latest": last["revenue"]},
                "related": related, "source": f"ledger.sqlite batch {cutoff}, fingerprint {data['digest'][:12]}"}
        key = f"{rule['id']}|{engagement}|{result['kind']}"
        found.append((key, rule["id"], result["kind"], result["title"], body))
    return found


def _recorded_versions(folder):
    """Which rule version each recorded check was made under: {(cutoff, rule): version}."""
    if not (Path(folder) / LEDGER).is_file():
        return {}
    with closing(_reader(folder)) as db:
        return {(r["cutoff"], r["rule"]): r["rules_version"] for r in db.execute("SELECT cutoff, rule, rules_version FROM checks")}


def _record_checks(folder, engagement, template, recorded):
    """Record a check for every cutoff. One already recorded is rebuilt with the rule version it was made under, so
    a later founder decision applies to new checks and never rewrites an earlier one."""
    current, new = load_rules(), 0
    with closing(_connect(folder)) as db:
        for (cutoff,) in db.execute("SELECT cutoff FROM batches ORDER BY cutoff").fetchall():
            found = []
            for r in current["rules"]:
                rules = load_rules(recorded.get((cutoff, r["id"])))
                only = {**rules, "rules": [x for x in rules["rules"] if x["id"] == r["id"]]}
                found += [(rules, *check) for check in _evaluate(folder, cutoff, engagement, template, only)]
            for rules, key, rule, kind, title, body in found:
                digest = _digest(body)
                row = db.execute("SELECT digest FROM checks WHERE cutoff=? AND key=?", (cutoff, key)).fetchone()
                if row:
                    if row["digest"] != digest:
                        raise ChangedEvidence(f"the recorded {rule} check for {cutoff} would now come out differently")
                    continue
                if db.execute("SELECT 1 FROM checks WHERE cutoff=? AND rule=?", (cutoff, rule)).fetchone():
                    raise ChangedEvidence(f"the recorded {rule} check for {cutoff} would now reach a different result")
                db.execute("INSERT INTO checks VALUES (?,?,?,?,?,?,?,?,?,?)",
                           (cutoff, key, rule, kind, title, json.dumps(body, sort_keys=True), digest,
                            f"{ENGINE}+{monitoring.ENGINE}", rules["version"], _now()))
                new += 1
    return new


def checks(folder, cutoff):
    """Recorded checks at one cutoff, each verified against its fingerprint."""
    with closing(_reader(folder)) as db:
        rows = [dict(r) for r in db.execute("SELECT * FROM checks WHERE cutoff=? ORDER BY key", (cutoff,))]
    for r in rows:
        r["body"] = json.loads(r["body"])
        if _digest(r["body"]) != r["digest"]:
            raise ChangedEvidence(f"the recorded {r['rule']} check for {cutoff} does not match its fingerprint")
    return rows


def proof(folder, cutoff, key):
    """Rebuild one recorded check from the ledger and compare it with what was recorded."""
    found = next((c for c in checks(folder, cutoff) if c["key"] == key), None)
    if found is None:
        raise LookupError("no such recorded check")
    info = marker(folder)
    rebuilt = {k: b for k, _, _, _, b in _evaluate(folder, cutoff, info["id"], methods.load(info["method"]),
                                                        load_rules(found["rules_version"]))}
    if key not in rebuilt or _digest(rebuilt[key]) != found["digest"]:
        raise ChangedEvidence("the recorded check does not match a rebuild from the verified records")
    return {"matches": True, "digest": found["digest"], "body": found["body"], "engine": found["engine"]}


def margin_risk(folder, cutoff, *, bands=None):
    """Read-only sigma comparison over the verified check's own baseline window."""
    check = next((c for c in checks(folder, cutoff) if c["rule"] == "services.gross_margin"), None)
    if check is None:
        raise LookupError("No recorded gross margin check at this cutoff.")
    evidence = proof(folder, cutoff, check["key"])
    rule = next(r for r in load_rules(check["rules_version"])["rules"] if r["id"] == check["rule"])
    size = rule["params"]["baseline_months"] + 1
    window = evidence["body"].get("series", [])[-size:]
    values = [p["value"] if p["status"] == "known" else None for p in window]
    if len(values) != size:
        raise LedgerError("Not enough verified periods for this baseline window.")
    score = policies.score_risk(values, adverse=rule["adverse"], bands=bands)
    return {**score, "cutoff": cutoff, "periods": [p["period"] for p in window],
            "kpi": rule["kpi"], "unit": rule["unit"], "rules_version": check["rules_version"],
            "evidence_digest": evidence["digest"]}


# ---- the whole step, with three backtests -----------------------------------------------------------
def _content(folder):
    """Logical ledger content: every record and check, without load times."""
    if not (Path(folder) / LEDGER).is_file():
        return {"digest": _digest({}), "rows": {}}
    with closing(_reader(folder)) as db:
        rows = {"batches": [tuple(r) for r in db.execute("SELECT client, cutoff, through, digest, mapping_version FROM batches ORDER BY id")],
                **{k: v for k, v in _ledger_tables(db).items()},
                "checks": [tuple(r) for r in db.execute("SELECT cutoff, key, rule, kind, digest, engine, rules_version "
                                                        "FROM checks ORDER BY cutoff, key")]}
        raw = {t: [tuple(r) for r in db.execute(f"SELECT * FROM {t} ORDER BY rowid")] for t in LOGICAL}
    return {"digest": _digest(rows), "rows": rows, "raw": raw}


def _copy(folder, target, with_ledger):
    target.mkdir(parents=True)
    shutil.copy2(Path(folder) / MARKER, target / MARKER)
    if (Path(folder) / "inbox").is_dir():
        shutil.copytree(Path(folder) / "inbox", target / "inbox", symlinks=True)
    if with_ledger and (Path(folder) / LEDGER).is_file():
        with closing(_reader(folder)) as src, closing(sqlite3.connect(target / LEDGER)) as dst:
            src.backup(dst)


def _apply(folder, client, engagement, template, recorded):
    added = _load(folder, client)
    new = _record_checks(folder, engagement, template, recorded)
    return added, new


def hand_check(folder, client):
    """Compare figures and check outcomes with the typed hand answers. Returns problems."""
    problems = []
    for cutoff in cutoffs(folder):
        answer = HAND.get((client, cutoff))
        if not answer:
            continue
        data = figures(folder, cutoff)
        months = {m["month"]: m for m in data["months"]}
        if len(months) != answer["months"]:
            problems.append(f"{cutoff}: {len(months)} months instead of {answer['months']}")
        for field in ("gross_margin_pct", "revenue", "client_gross_margin_pct"):
            for month, value in answer.get(field, {}).items():
                if months.get(month, {}).get(field) != value:
                    problems.append(f"{cutoff}: {field} for {month} is {months.get(month, {}).get(field)}, not {value}")
        for month, (margin, share) in answer.get("PRJ", {}).items():
            got = months[month]["lines"].get("PRJ", {})
            if (got.get("margin_pct"), got.get("share_pct")) != (margin, share):
                problems.append(f"{cutoff}: project work {month} is {got.get('margin_pct')}% margin and "
                                f"{got.get('share_pct')}% share, not {margin}% and {share}%")
        kinds = {c["rule"]: c["kind"] for c in checks(folder, cutoff)}
        if kinds.get("services.gross_margin") != answer["kind"]:
            problems.append(f"{cutoff}: the gross-margin check is {kinds.get('services.gross_margin')}, not {answer['kind']}")
    return problems


def _open_run(folder, actor):
    with closing(_connect(folder)) as db:
        db.execute("UPDATE runs SET status='failed', message='Stopped part-way.', finished_at=? WHERE status='running'", (_now(),))
        return db.execute("INSERT INTO runs (started_at, actor, status) VALUES (?, ?, 'running')", (_now(), actor)).lastrowid


def run(folder, actor="Terminal"):
    """Load waiting deliveries and record checks: three backtests in disposable copies, then the live step."""
    folder = Path(folder)
    info = marker(folder)
    client, engagement = info["mapping"], info["id"]
    template = methods.load(info["method"])
    lock = automation.claim(folder)
    started = time.monotonic()
    tests = []
    try:
        run_id = _open_run(folder, actor)

        def finish(status, message, recovery="", added=0, new=0):
            with closing(_connect(folder)) as db:
                for attempt, (key, status_, text, ms) in enumerate(tests, 1):
                    db.execute("INSERT INTO run_backtests VALUES (?,?,?,?,?,?)", (run_id, attempt, key, status_, text, ms))
                db.execute("UPDATE runs SET status=?, message=?, recovery=?, finished_at=?, duration_ms=?, added=?, new_checks=? "
                           "WHERE id=?", (status, message, recovery, _now(), round((time.monotonic() - started) * 1000),
                                          added, new, run_id))
            return summary_run(folder, run_id)

        before = _content(folder)
        recorded = _recorded_versions(folder)  # an empty scratch ledger must reach the same checks, versions included
        expected = None
        with TemporaryDirectory(prefix="ThroughLine engagement backtest ") as temp:
            scratch, saved = Path(temp) / "scratch", Path(temp) / "saved"
            _copy(folder, scratch, with_ledger=False)
            _copy(folder, saved, with_ledger=True)
            for attempt, (key, label) in enumerate(automation.BACKTESTS, 1):
                sandbox = scratch if key == "scratch" else saved
                t = time.monotonic()
                problem = None
                prior = _content(sandbox)
                try:
                    added, _ = _apply(sandbox, client, engagement, template, recorded)
                    after = _content(sandbox)
                    if key == "scratch":
                        problem = "; ".join(hand_check(sandbox, client)) or None
                        if not problem and len(after["rows"]["batches"]) != len(available(folder, client)):
                            problem = "did not load every waiting delivery into an empty ledger"
                        expected = after["digest"]
                    elif key == "saved":
                        if any(after["raw"][t_][:len(rows)] != rows for t_, rows in prior.get("raw", {}).items()):
                            problem = "an earlier record or check would change"
                        elif after["digest"] != expected:
                            problem = "produced different records or checks from backtest 1"
                    elif added or after != prior:
                        problem = "repeating the step would add records or checks"
                except (LedgerError, ValueError, KeyError, sqlite3.Error, OSError) as exc:
                    problem = str(exc)
                tests.append((key, "fail" if problem else "pass",
                              f"Backtest {attempt} ({label}): " + (problem or "passed."), round((time.monotonic() - t) * 1000)))
                if problem:
                    return finish("failed", f"Backtest {attempt} of 3 ({label}) failed: {problem}. The live ledger was not "
                                            "changed.", "Fix the cause shown, then run again.")
        now = _content(folder)
        if now["digest"] != before["digest"] or now.get("raw") != before.get("raw"):
            return finish("failed", "The ledger changed while the backtests ran; nothing was written.", "Run again.")
        try:
            added, new = _apply(folder, client, engagement, template, recorded)
        except (LedgerError, ValueError, KeyError, sqlite3.Error, OSError) as exc:
            return finish("failed", f"The live step stopped: {exc}. Earlier records are unchanged.", "Run again.")
        if _content(folder)["digest"] != expected:
            return finish("failed", "The live ledger differs from the backtested one.", "Check the run history, then run again.")
        return finish("success", f"{added} new deliver{'ies' if added != 1 else 'y'} in the ledger; {len(cutoffs(folder))} "
                                 f"verified cutoffs; {new} new check{'s' if new != 1 else ''} recorded.", added=added, new=new)
    finally:
        lock.close()


def summary_run(folder, run_id):
    with closing(_reader(folder)) as db:
        row = dict(db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone())
        row["backtests"] = [dict(b) for b in db.execute("SELECT * FROM run_backtests WHERE run_id=? ORDER BY attempt", (run_id,))]
    return row


def history(folder, limit=20):
    if not (Path(folder) / LEDGER).is_file():
        return []
    with closing(_reader(folder)) as db:
        ids = [r[0] for r in db.execute("SELECT id FROM runs ORDER BY id DESC LIMIT ?", (limit,))]
    return [summary_run(folder, i) for i in ids]


def datasets(folder):
    """The engagement's accepted datasets: one per delivery, with its fingerprint and size."""
    if not (Path(folder) / LEDGER).is_file():
        return []
    with closing(_reader(folder)) as db:
        return [dict(r, months=db.execute("SELECT count(DISTINCT month) FROM pl WHERE month < ?", (r["cutoff"][:7],)).fetchone()[0],
                     jobs=db.execute("SELECT count(*) FROM jobs WHERE month < ?", (r["cutoff"][:7],)).fetchone()[0])
                for r in db.execute("SELECT id, cutoff, through, digest, mapping_version, loaded_at FROM batches ORDER BY cutoff")]
