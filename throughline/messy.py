"""Simulate the Fictional Property Group's three export systems. Practice files only.

Each delivery folder holds three files in three different layouts, the way a small business
actually exports them: a FixDesk work-order CSV with a title block and a footer, a leasing-office
XLSX workbook with dates as spreadsheet serial numbers, and a semicolon accounting CSV with dollar
amounts. They encode the same fictional records as the pinned deliveries (sample.py), so after
mapping they must give exactly the hand-worked answers. They are kept apart from the pinned inbox.
"""

import csv
import io
import json
from collections import Counter
from datetime import date, datetime, timedelta

from . import database, delivery, sample, xlsx

MAPPING = database.ROOT / "synthetic" / "mappings" / "FICTIONAL.json"
EXCEL_EPOCH = date(1899, 12, 30)
CATEGORY = {"repair": "Repair", "common_repair": "Common Area"}
PRIORITY = {"routine": "Routine", "urgent": "Emergency"}
ACTIVITY = {"created": "Opened", "acknowledged": "Acknowledged", "assigned": "Dispatched", "visited": "On Site",
            "completed": "Closed", "reopened": "Reopened", "canceled": "Cancelled"}
PORTFOLIO = {"rental": "Apartments", "condo": "Condominium association", "commercial": "Office",
             "mixed_residential": "Mixed use - homes", "mixed_commercial": "Mixed use - retail"}
BASIS = {"homes": "Units", "sq_ft": "Square feet", "common_area": "Common area"}
MEASURE = {"to_lease": "Lease-up", "make_ready": "Make-ready"}


def names():
    mapping = json.loads(MAPPING.read_text(encoding="utf-8"))
    return {scope: name for name, scope in mapping["properties"].items()}


def serial(day):
    return (day - EXCEL_EPOCH).days


def _clock(stamp):
    moment = datetime.fromisoformat(stamp)
    return moment.strftime("%m/%d/%Y ") + moment.strftime("%I:%M %p").lstrip("0")


def _month(month):
    return date.fromisoformat(month + "-01")


def _dollars(cents):
    return f"${cents // 100:,}.{cents % 100:02d}"


def tables_at(day):
    """The pinned fictional records as of one cutoff, in the same cut as delivery.prepare."""
    spec = delivery.cutoffs()[day]
    out = {}
    for name, fields in sample.FIELDS.items():
        rows = []
        for row in sample.records()[name]:
            item = dict(zip(fields, row))
            if (item.get("week", "") >= day or item.get("occurred_at", "") >= spec["stop_exclusive"]
                    or item.get("month", "") >= day[:7]):
                continue
            rows.append(row)
        out[name] = rows
    return out


def work_orders(tables, day, drift=False):
    label = names()
    requests = {(r[0], r[1]): r for r in tables["requests"]}
    header = ["WO Number", "Property", "Category", "Priority", "Step #", "Activity", "When"]
    if drift:  # FixDesk renamed and reordered columns in its October update
        header = ["Work Order", "Step", "Activity", "Date/Time", "Property", "Category", "Priority"]
    out = io.StringIO()
    out.write("FixDesk Work Order Activity\n")
    out.write(f"Exported: {datetime.fromisoformat(day).strftime('%m/%d/%Y')} 12:00 AM\n\n")
    writer = csv.writer(out, lineterminator="\r\n")
    writer.writerow(header)
    for scope, request, sequence, step, occurred in tables["events"]:
        _, _, _, work_type, urgency = requests[scope, request]
        item = {"WO Number": "FD-" + request[1:], "Work Order": "FD-" + request[1:], "Property": label[scope],
                "Category": CATEGORY[work_type], "Priority": PRIORITY[urgency], "Step #": sequence,
                "Step": sequence, "Activity": ACTIVITY[step], "When": _clock(occurred), "Date/Time": _clock(occurred)}
        writer.writerow([item[h] for h in header])
    out.write(f"Rows: {len(tables['events'])}\r\n")
    return ("\ufeff" + out.getvalue()).encode("utf-8")


def workbook(tables, day):
    label = names()
    through = date.fromisoformat(day) - timedelta(days=1)
    properties = [["Property", "Type", "Measured by", "Units or sq ft"]]
    for scope, portfolio, basis, stock in tables["scopes"]:
        properties.append([label[scope], PORTFOLIO[portfolio], BASIS[basis], stock])
    occupancy = [["Month", "Property", "Occupied", "Vacant", "Status unknown"]]
    leasing = [["Month", "Property", "Leases expiring", "Renewed", "Move-outs", "New leases", "Unleased",
                "Units made ready", "Surveys sent", "Survey replies", "Score total"]]
    for row in tables["monthly"]:
        item = dict(zip(sample.FIELDS["monthly"], row))
        month = serial(_month(item["month"]))
        occupancy.append([month, label[item["scope"]], item["occupied"], item["vacant"], item["unknown"]])
        extra = [item[k] for k in ("expiring", "renewed", "move_outs", "signed", "unleased", "made_ready",
                                   "invitations", "responses", "score_sum")]
        if any(v is not None for v in extra):
            leasing.append([month, label[item["scope"]], *extra])
    cycles = [["Property", "Month", "Cycle", "Days"]]
    for scope, month, measure, days, frequency in tables["durations"]:
        for _ in range(frequency):  # the leasing system lists one row per lease-up or make-ready
            cycles.append([label[scope], serial(_month(month)), MEASURE[measure], days])
    about = [["Leasing office export"], ["Data through", serial(through)], ["Prepared by", "Fictional practice data"]]
    return xlsx.write({"About": about, "Properties": properties, "Occupancy": occupancy,
                       "Leasing": leasing, "Cycles": cycles})


def rent(tables):
    label = names()
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";", lineterminator="\r\n")
    writer.writerow(["Property", "Period", "Rent charged", "Rent received"])
    for row in tables["monthly"]:
        item = dict(zip(sample.FIELDS["monthly"], row))
        if item["rent_due_cents"] is None:
            continue  # accounting has no rent row: unknown, never zero
        writer.writerow([label[item["scope"]], _month(item["month"]).strftime("%b %Y"),
                         _dollars(item["rent_due_cents"]), _dollars(item["rent_collected_cents"])])
    return ("\ufeff" + out.getvalue()).encode("utf-8")


def files(day):
    """The three exports for one cutoff, named the way each system names them."""
    tables = tables_at(day)
    stamp = day.replace("-", "")
    drift = day >= "2026-10-05"
    return {
        f"fixdesk_workorders_{stamp}.csv": work_orders(tables, day, drift),
        f"leasing_occupancy_{stamp}.xlsx": workbook(tables, day),
        f"rent_collection_{stamp}.csv": rent(tables),
    }


def prepare(incoming, days=None, replace=False):
    """Write practice deliveries into an organization's intake folder (never the pinned inbox)."""
    if incoming.is_symlink():
        raise ValueError("expected a local intake folder")
    incoming.mkdir(parents=True, exist_ok=True)
    written = []
    for day in days or list(delivery.cutoffs()):
        folder = incoming / f"delivery {day}"
        if folder.exists() and not replace:
            continue
        folder.mkdir(exist_ok=True)
        for name, data in files(day).items():
            (folder / name).write_bytes(data)
        written.append(folder)
    return written


def summary(day):
    tables = tables_at(day)
    return {"events": len(tables["events"]), "duplicates": sum(n - 1 for n in Counter(tables["events"]).values() if n > 1),
            "monthly": len(tables["monthly"]), "cycles": sum(r[4] for r in tables["durations"])}
