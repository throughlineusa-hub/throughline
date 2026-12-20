"""Check local Markdown references and shared pilot facts without network access."""

import os
import posixpath
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
PROPOSAL = "business/executive-summary-property-condos.md"


def project_files():
    """Keep original path casing even on case-insensitive machines."""
    for folder, directories, names in os.walk(ROOT):
        directories[:] = [d for d in directories if not d.startswith(".") and
                          d not in {"client-data", "private", "raw", "__pycache__", "node_modules", "venv"}]
        for name in names:
            yield (Path(folder) / name).relative_to(ROOT).as_posix()


def markdown_lines(text):
    # The learning materials show example Markdown in code blocks and inline code.
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced:
            yield number, re.sub(r"`[^`]*`", "", line)


def check_links(docs, files, errors):
    anchors = defaultdict(set)
    targets = defaultdict(set)
    links = []
    for name, text in docs.items():
        for number, line in markdown_lines(text):
            heading = re.match(r"^#+ (.*)", line)
            if heading:
                slug = re.sub(r"[^\w -]", "", heading[1].lower()).replace(" ", "-")
                anchors[name].add(slug)
            for url in re.findall(r"\[[^]]*\]\(([^)\s]+)\)", line):
                parts = urlsplit(url)
                if parts.scheme or parts.netloc:
                    continue
                target = name
                if parts.path:
                    target = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(parts.path)))
                links.append((name, number, url, target, unquote(parts.fragment)))
                if target in docs:
                    targets[name].add(target)

    for name, line, url, target, fragment in links:
        if target not in files or (fragment and fragment not in anchors[target]):
            errors.append(f"{name}:{line}: broken link or heading: {url}")

    seen = set()
    pending = {"README.md"}
    while pending:
        page = pending.pop()
        seen.add(page)
        pending.update(targets[page] - seen)
    for name in sorted(docs.keys() - seen):
        errors.append(f"{name}: no path from README.md")
    return len(links)


def check_pilot(docs, errors):
    required = {"AGENTS.md", "business/pricing.md", "business/decision-log.md", PROPOSAL}
    missing = required - docs.keys()
    if missing:
        errors.append("Missing project files: " + ", ".join(sorted(missing)))
        return
    rules = docs["AGENTS.md"]
    sections = re.split(r"^## ", rules, flags=re.MULTILINE)[1:]
    if not sections:
        errors.append("AGENTS.md: missing working rules")
    for section in sections:
        if not re.search(r"^\*\*Business basis:\*\* .*\]\(business/[^)]+\.md", section, re.MULTILINE):
            errors.append(f"AGENTS.md: missing business basis for {section.splitlines()[0]}")

    terms = re.findall(r"^\*\*Pilot terms:\*\* .+$", docs["business/pricing.md"], re.MULTILINE)
    quoted = re.findall(r"^\*\*Pilot terms:\*\* .+$", docs[PROPOSAL], re.MULTILINE)
    if len(terms) != 1 or quoted != terms:
        errors.append(f"{PROPOSAL}: use the single Pilot terms line from business/pricing.md")
    else:
        fees = [int(s.replace(",", "")) for s in re.findall(r"\$([\d,]+)", terms[0])]
        if len(fees) != 3 or fees[0] + fees[1] != fees[2]:
            errors.append("business/pricing.md: check setup + two-month service = total")

    for name, text in docs.items():
        if not name.startswith("business/"):
            continue
        if re.search(r"\b(two|2) (?:\w+ )?pilots\b|\bpilot [12]\b", text, re.IGNORECASE):
            errors.append(f"{name}: review possible reference to multiple pilots")
        if name.startswith("business/executive-summary") or name == "business/overview.md":
            proposed = "**Status:** Proposed pilot" in text
            if proposed != (name == PROPOSAL):
                errors.append(f"{name}: check which summary is the active proposal")
        if "**Version:**" in text:
            contact = re.search(r"^\*\*Contact:\*\* (.+)$", text, re.MULTILINE)
            if not contact or contact[1] not in rules or contact[1] not in docs["business/decision-log.md"]:
                errors.append(f"{name}: contact differs from the working rules or founder decision")


def main():
    files = set(project_files())
    docs = {name: (ROOT / name).read_text(encoding="utf-8") for name in sorted(files) if name.endswith(".md")}
    errors = []
    count = check_links(docs, files, errors)
    check_pilot(docs, errors)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"OK: {len(docs)} Markdown files, {count} local links, business references and pilot terms.")


if __name__ == "__main__":
    main()
