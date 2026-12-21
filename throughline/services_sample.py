"""Phase 4.5 second configuration: two invented services businesses and the exports they send.

Neither business exists. They are clients of an invented consulting firm and stand in for "an
unfamiliar client's exports": an accounting P&L workbook laid out with months across the top, and a
billing system's job list. Their layouts, names and definitions differ from the property firm's and
from each other's, so the same intake and methodology must work through a client mapping only.

- SVC-NORTH, "Fictional Services Co.": revenue rises every month to June while gross margin falls,
  mostly because low-margin project work grows. A change in July is followed by a partial recovery.
  Its own P&L shows a "Gross profit" that leaves subcontractors out; ThroughLine's definition counts
  them as a direct cost, so the two disagree and the report explains why.
- SVC-SOUTH, "Fictional Studio LLC": steady margins, a different layout and no problem to find.

Amounts are whole cents. Nothing here is random at run time: the same code gives the same files.
"""

import csv
import hashlib
import io
import json
import random
from datetime import date, timedelta

from . import database, xlsx

ROOT = database.ROOT / "synthetic" / "services"
CONTROLS = ROOT / "controls.json"
MONTH_NAMES = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
FIELDS = {
    "lines": ("code", "label"),
    "pl": ("month", "category", "line", "cents"),
    "client_totals": ("month", "measure", "cents"),
    "jobs": ("job", "line", "month", "invoiced_cents", "staff_cents", "subcontract_cents"),
}
CATEGORIES = ("revenue", "direct_labor", "subcontract", "overhead")

# Dollars per month by service line, and cost rates in whole percent of the line's revenue.
CLIENTS = {
    "SVC-NORTH": {
        "name": "Fictional Services Co.",
        "months": [f"2026-{m:02d}" for m in range(1, 10)],
        "lines": {"RET": "Retainer support", "PRJ": "Project work", "TRN": "Training"},
        "revenue": {"RET": [40000, 40000, 41000, 41000, 42000, 42000, 42000, 43000, 43000],
                    "PRJ": [15000, 20000, 26000, 32000, 38000, 45000, 44000, 45000, 46000],
                    "TRN": [5000, 5000, 6000, 5000, 6000, 6000, 6000, 6000, 6000]},
        "staff_pct": {"RET": [50] * 9, "PRJ": [40] * 9, "TRN": [45] * 9},
        "sub_pct": {"RET": [0] * 9, "PRJ": [30, 33, 36, 40, 42, 45, 38, 34, 32], "TRN": [0] * 9},
        "job_size": {"RET": 10000, "PRJ": 5000, "TRN": 2500},
        "overhead": {"Software and tools": 3000, "Office rent": 4000},
        "client_gross_profit_excludes": ("subcontract",),  # the client's own definition
        "cutoffs": ["2026-04-01", "2026-07-01", "2026-08-01", "2026-10-01"],
        "seed": 4501,
    },
    "SVC-SOUTH": {
        "name": "Fictional Studio LLC",
        "job_separator": "/",  # the project tracker numbers jobs DES/2601-01
        "months": [f"2026-{m:02d}" for m in range(1, 7)],
        "lines": {"DES": "Design projects", "CAR": "Care plans"},
        "revenue": {"DES": [20000, 21000, 21000, 22000, 22000, 23000],
                    "CAR": [8000, 8000, 8500, 8500, 9000, 9000]},
        "staff_pct": {"DES": [42] * 6, "CAR": [35] * 6},
        "sub_pct": {"DES": [10] * 6, "CAR": [0] * 6},
        "job_size": {"DES": 4000, "CAR": 3000},
        "overhead": {"Studio lease": 3500, "Software": 1200},
        "client_gross_profit_excludes": (),
        "cutoffs": ["2026-07-01"],
        "seed": 4502,
    },
}


def through(cutoff):
    """The last day of data in a delivery: the day before its cutoff."""
    return (date.fromisoformat(cutoff) - timedelta(days=1)).isoformat()


def months_before(client, cutoff):
    return [m for m in CLIENTS[client]["months"] if m < cutoff[:7]]


def month_label(month):
    return f"{MONTH_NAMES[int(month[5:]) - 1]} {month[:4]}"


def _split(total, parts, rng):
    """Split whole cents into `parts` positive amounts that add up exactly."""
    weights = [rng.randint(8, 12) for _ in range(parts)]
    amounts = [total * w // sum(weights) for w in weights]
    amounts[-1] += total - sum(amounts)
    return amounts


def _share(amounts, total):
    """Allocate a cost total across jobs in proportion to their invoices, exactly."""
    whole = sum(amounts)
    shares = [total * a // whole for a in amounts]
    shares[-1] += total - sum(shares)
    return shares


def records(client):
    """Every standard record the client's systems hold, all months."""
    spec = CLIENTS[client]
    rng = random.Random(spec["seed"])
    out = {name: [] for name in FIELDS}
    out["lines"] = sorted(spec["lines"].items())
    for i, month in enumerate(spec["months"]):
        labor = sub = 0
        for line in spec["lines"]:
            revenue = spec["revenue"][line][i] * 100
            staff = revenue * spec["staff_pct"][line][i] // 100
            subcontract = revenue * spec["sub_pct"][line][i] // 100
            labor, sub = labor + staff, sub + subcontract
            out["pl"].append((month, "revenue", line, revenue))
            count = max(2, revenue // (spec["job_size"][line] * 100))
            invoices = _split(revenue, count, rng)
            for n, (amount, s, c) in enumerate(zip(invoices, _share(invoices, staff), _share(invoices, subcontract)), 1):
                out["jobs"].append((f"{line}{spec.get('job_separator', '-')}{month[2:4]}{month[5:]}-{n:02d}", line, month, amount, s, c))
        out["pl"] += [(month, "direct_labor", "", labor), (month, "subcontract", "", sub),
                      (month, "overhead", "", sum(spec["overhead"].values()) * 100)]
        revenue = sum(spec["revenue"][line][i] for line in spec["lines"]) * 100
        client_gp = revenue - labor - (0 if "subcontract" in spec["client_gross_profit_excludes"] else sub)
        out["client_totals"] += [(month, "total_revenue", revenue), (month, "gross_profit", client_gp)]
    out["pl"].sort()
    out["client_totals"].sort()
    out["jobs"].sort()
    return out


def tables_at(client, cutoff):
    """The records a delivery for this cutoff holds: every month before the cutoff month (cumulative)."""
    stop = cutoff[:7]
    tables = records(client)
    return {"lines": tables["lines"],
            "pl": [r for r in tables["pl"] if r[0] < stop],
            "client_totals": [r for r in tables["client_totals"] if r[0] < stop],
            "jobs": [r for r in tables["jobs"] if r[2] < stop]}


def digest(tables):
    """Fingerprint of standard records, independent of row order."""
    text = json.dumps({name: sorted([list(r) for r in tables.get(name, [])]) for name in FIELDS}, sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def controls():
    """The pinned fictional deliveries: client → cutoff → through date and record fingerprint."""
    return json.loads(CONTROLS.read_text(encoding="utf-8"))["clients"]


def expected_controls():
    """What controls.json must contain; tests compare the two so the generator cannot drift silently."""
    return {client: {cutoff: {"through": through(cutoff), "digest": digest(tables_at(client, cutoff)),
                              "months": len(months_before(client, cutoff))}
                     for cutoff in spec["cutoffs"]} for client, spec in CLIENTS.items()}


# ---- the messy exports each client actually sends ----------------------------------------------
def _dollars(cents, symbol="$", thousands=","):
    whole = f"{cents // 100:,}".replace(",", thousands)
    return f"{symbol}{whole}.{cents % 100:02d}"


def _completed(rng, month):
    return date.fromisoformat(month + "-01") + timedelta(days=rng.randint(0, 27))


def north_files(cutoff):
    """SVC-NORTH: a wide P&L workbook (months across) and a billing-system jobs CSV with a footer."""
    spec, tables = CLIENTS["SVC-NORTH"], tables_at("SVC-NORTH", cutoff)
    months = months_before("SVC-NORTH", cutoff)
    pl = {(m, c, l): v for m, c, l, v in tables["pl"]}
    totals = {(m, k): v for m, k, v in tables["client_totals"]}
    dollars = lambda cents: cents / 100  # noqa: E731 - the workbook stores numbers, as accounting exports do
    rows = [["Fictional Services Co. — Profit and loss (fictional)"], [],
            ["Account"] + [month_label(m) for m in months]]
    for line, label in spec["lines"].items():
        rows.append([f"Revenue - {label}"] + [dollars(pl[m, "revenue", line]) for m in months])
    rows.append(["Total revenue"] + [dollars(totals[m, "total_revenue"]) for m in months])
    rows.append(["Cost of services - Staff time"] + [dollars(pl[m, "direct_labor", ""]) for m in months])
    rows.append(["Gross profit"] + [dollars(totals[m, "gross_profit"]) for m in months])
    rows.append(["Subcontractors"] + [dollars(pl[m, "subcontract", ""]) for m in months])
    for account, amount in spec["overhead"].items():
        rows.append([account] + [amount for _ in months])
    rows.append(["Net operating income"] + [dollars(totals[m, "gross_profit"] - pl[m, "subcontract", ""]
                                                    - pl[m, "overhead", ""]) for m in months])
    last = through(cutoff)
    notes = [["Prepared through", f"{last[5:7]}/{last[8:10]}/{last[:4]}"], ["Basis", "Accrual"],
             ["Note", "Subcontractors are booked below gross profit in this company's chart of accounts."]]
    workbook = xlsx.write({"P&L": rows, "Notes": notes})
    rng = random.Random(CLIENTS["SVC-NORTH"]["seed"] + 1)
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(["Billing system job export (fictional)"])
    writer.writerow(["Job", "Service", "Completed", "Invoiced", "Staff cost", "Subcontractor cost"])
    for job, line, month, invoiced, staff, sub in tables["jobs"]:
        day = _completed(rng, month)
        writer.writerow([job, spec["lines"][line], day.strftime("%m/%d/%Y"), _dollars(invoiced), _dollars(staff),
                         _dollars(sub)])
    writer.writerow([f"Total jobs: {len(tables['jobs'])}"])
    stamp = last.replace("-", "")
    return {f"pnl_{stamp}.xlsx": workbook, f"jobs_{stamp}.csv": buffer.getvalue().encode("utf-8-sig")}


def south_files(cutoff):
    """SVC-SOUTH: another layout: an 'Income Statement' sheet with ISO months, a semicolon projects CSV."""
    spec, tables = CLIENTS["SVC-SOUTH"], tables_at("SVC-SOUTH", cutoff)
    months = months_before("SVC-SOUTH", cutoff)
    pl = {(m, c, l): v for m, c, l, v in tables["pl"]}
    totals = {(m, k): v for m, k, v in tables["client_totals"]}
    rows = [["Line item"] + months]
    rows.append(["Design projects income"] + [pl[m, "revenue", "DES"] / 100 for m in months])
    rows.append(["Care plan income"] + [pl[m, "revenue", "CAR"] / 100 for m in months])
    rows.append(["Total income"] + [totals[m, "total_revenue"] / 100 for m in months])
    rows.append(["Direct labor"] + [pl[m, "direct_labor", ""] / 100 for m in months])
    rows.append(["Freelancers"] + [pl[m, "subcontract", ""] / 100 for m in months])
    rows.append(["Gross margin dollars"] + [totals[m, "gross_profit"] / 100 for m in months])
    for account, amount in spec["overhead"].items():
        rows.append([account] + [amount for _ in months])
    last = through(cutoff)
    workbook = xlsx.write({"Income Statement": rows, "Info": [["Period end", last]]})
    rng = random.Random(CLIENTS["SVC-SOUTH"]["seed"] + 1)
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\n")
    writer.writerow(["Project ID", "Line", "Closed on", "Billed", "Labor", "Outside services"])
    for job, line, month, invoiced, staff, sub in tables["jobs"]:
        writer.writerow([job, spec["lines"][line], _completed(rng, month).isoformat(),
                         _dollars(invoiced, "", ""), _dollars(staff, "", ""), _dollars(sub, "", "")])
    stamp = last.replace("-", "")
    return {f"income-statement-{stamp}.xlsx": workbook, f"projects-{stamp}.csv": buffer.getvalue().encode("utf-8")}


FILES = {"SVC-NORTH": north_files, "SVC-SOUTH": south_files}


def files(client, cutoff):
    if cutoff not in CLIENTS[client]["cutoffs"]:
        raise ValueError(f"no pinned fictional delivery for {client} at {cutoff}")
    return FILES[client](cutoff)


def prepare(incoming, client, cutoffs=None, replace=False):
    """Write practice deliveries into an engagement's intake folder, one folder per delivery."""
    if incoming.is_symlink():
        raise ValueError("expected a local intake folder")
    incoming.mkdir(parents=True, exist_ok=True)
    written = []
    for cutoff in cutoffs or CLIENTS[client]["cutoffs"]:
        folder = incoming / f"{client} through {through(cutoff)}"
        if folder.exists() and not replace:
            continue
        folder.mkdir(exist_ok=True)
        for name, data in files(client, cutoff).items():
            (folder / name).write_bytes(data)
        written.append(folder)
    return written


if __name__ == "__main__":  # python3 -m throughline.services_sample  (prints the pinned controls to compare)
    print(json.dumps({"note": "Pinned fictional services deliveries. Regenerate only with a reviewed change to "
                              "throughline/services_sample.py; tests compare this file with the generator.",
                      "clients": expected_controls()}, indent=2))
