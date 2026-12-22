"""The consulting firm's packages, side by side: what each one includes and what it leaves out.

Packages are data, not code. They live in packages/consulting.json so that what interviews teach us can change them
without a new screen. Every line and package names its evidence, and each piece of evidence is one of three kinds:

- assumption: our own example, not confirmed by anyone;
- customer_reported: a coded theme and how many interviews support it, never notes, names or quotes;
- founder_decision: a link target in the decision log.

The file holds no price, client name or client figure; the check below refuses one that does. A signed kickoff page
keeps a copy of the packages the client chose from, and that engagement stays on them, so a later version never changes
what a client signed.
"""

import json
import re

from . import database, methods

FILE = database.ROOT / "packages" / "consulting.json"
KINDS = {"assumption": "Our assumption", "customer_reported": "Customer-reported", "founder_decision": "Founder decision"}
KEYS = {"id", "version", "note", "evidence", "lines", "never", "packages"}
MOST_PACKAGES, MOST_LINES = 3, 12  # three fit side by side; twelve lines fit the one-page kickoff sheet


class PackageError(ValueError):
    """A package file that cannot be used, with every reason."""


def _entries(data, key, keys, problems):
    rows = data[key]
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        problems.append(f"{key} is a list of entries")
        return []
    for r in rows:
        if set(r) - keys or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{1,30}", str(r.get("id"))):
            problems.append(f"{key}: {r.get('id')} has a bad id or unknown keys")
    if len({str(r.get("id")) for r in rows}) != len(rows):
        problems.append(f"{key}: the same id is used twice")
    return rows


def check(data):
    """Every reason the packages cannot be used; an empty list means they are clean."""
    if not isinstance(data, dict) or set(data) != KEYS:
        return [f"a package file has exactly these keys: {', '.join(sorted(KEYS))}"]
    problems = []
    if not re.fullmatch(r"20\d\d-\d\d-\d\d\.\d+", str(data["version"])):
        problems.append("version must look like 2026-12-22.1")
    evidence = _entries(data, "evidence", {"id", "kind", "says", "interviews", "decision"}, problems)
    lines = _entries(data, "lines", {"id", "text", "evidence"}, problems)
    never = _entries(data, "never", {"id", "text", "evidence"}, problems)
    offered = _entries(data, "packages", {"id", "name", "for", "includes", "evidence"}, problems)
    for e in evidence:
        count = e.get("interviews")
        if e.get("kind") not in KINDS or not e.get("says"):
            problems.append(f"evidence {e.get('id')}: say what it is and whether it is {', '.join(KINDS)}")
        if e.get("kind") == "customer_reported" and (type(count) is not int or count < 1):
            problems.append(f"evidence {e.get('id')}: a customer-reported finding says how many interviews support it")
        if e.get("kind") != "customer_reported" and "interviews" in e:
            problems.append(f"evidence {e.get('id')}: only a customer-reported finding counts interviews")
        if (e.get("kind") == "founder_decision") != bool(e.get("decision")):
            problems.append(f"evidence {e.get('id')}: a founder decision, and nothing else, names its decision-log entry")
    known = {e.get("id") for e in evidence}
    for r in lines + never + offered:
        if not isinstance(r.get("evidence"), list) or not r["evidence"] or [i for i in r["evidence"] if i not in known]:
            problems.append(f"{r.get('id')}: name the evidence it rests on")
    texts = [r.get("text") for r in lines + never]
    if not all(isinstance(t, str) and 3 <= len(t) <= 200 for t in texts) or len({str(t).lower() for t in texts}) != len(texts):
        problems.append("every line needs its own wording, 3 to 200 characters")
    if {r.get("id") for r in lines} & {r.get("id") for r in never}:
        problems.append("a line cannot be both offered and never offered")
    if not 2 <= len(offered) <= MOST_PACKAGES or not 2 <= len(lines) or len(lines) + len(never) > MOST_LINES:
        problems.append(f"list two or three packages and at most {MOST_LINES} lines")
    order, seen = [r.get("id") for r in lines], []
    for p in offered:
        inside = p.get("includes")
        if not p.get("name") or not p.get("for"):
            problems.append(f"package {p.get('id')}: a name and who it is for are required")
        if not isinstance(inside, list) or not inside or [i for i in inside if i not in order] or len(set(map(str, inside))) != len(inside):
            problems.append(f"package {p.get('id')}: includes must name offered lines, once each")
        elif set(inside) in seen:
            problems.append(f"package {p.get('id')}: includes the same as another package")
        else:
            seen.append(set(inside))
    if len({str(p.get("name")).lower() for p in offered}) != len(offered):
        problems.append("two packages have the same name")
    names = methods._known_names()
    words = {**{k: v for k, v in data.items() if k not in ("id", "version")},
             "evidence": [{k: v for k, v in e.items() if k != "decision"} for e in evidence]}  # an entry's link holds its date
    for text in methods._strings(words):
        for pattern, what in methods.PATTERNS:
            if re.search(pattern, text):
                problems.append(f"contains {what} ('{text[:40]}'); packages hold no price or client data")
                break
        problems += [f"contains the name '{n}'; packages hold no client data" for n in names if n.lower() in text.lower()]
    return problems


def load(path=None):
    try:
        data = json.loads((path or FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PackageError(f"the package file cannot be read: {type(exc).__name__}") from None
    problems = check(data)
    if problems:
        raise PackageError("the packages cannot be used: " + "; ".join(problems))
    return data


def compare(data):
    """What each package includes and leaves out, with the kind of evidence behind each line."""
    kinds = {e["id"]: e for e in data["evidence"]}

    def basis(row):
        best = [kinds[i] for i in row["evidence"]]
        reported = sum(e.get("interviews", 0) for e in best)
        return [KINDS[k] + (f" ({reported} interview{'' if reported == 1 else 's'})" if k == "customer_reported" else "")
                for k in KINDS if any(e["kind"] == k for e in best)]
    return {"version": data["version"], "note": data["note"], "evidence": [{**e, "label": KINDS[e["kind"]]} for e in data["evidence"]],
            "packages": [{k: p[k] for k in ("id", "name", "for", "includes")} | {"basis": basis(p)} for p in data["packages"]],
            "lines": [{"id": r["id"], "text": r["text"], "basis": basis(r), "never": r in data["never"],
                       "in": [p["id"] for p in data["packages"] if r["id"] in p["includes"]]} for r in data["lines"] + data["never"]]}


def coverage(data, line):
    """Which packages include a line a person picked. Works on the file and on a signed page's copy."""
    row = next((r for r in data["lines"] + data["never"] if r["id"] == line), None)
    if row is None:
        return None
    return {"line": line, "text": row["text"], "covered_by": [p["name"] for p in data["packages"] if line in p["includes"]]}
