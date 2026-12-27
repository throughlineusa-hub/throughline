"""A small, defensive XLSX reader and writer using only the standard library.

An .xlsx file is a ZIP archive of XML parts. The reader takes cell values only: it never runs
macros, follows links or resolves external entities, and it refuses archives that would expand
far beyond their size (a "zip bomb"). The writer exists to create fictional exports for practice.
"""

import io
import re
import zipfile
from xml.etree import ElementTree

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "rel": "http://schemas.openxmlformats.org/package/2006/relationships"}
MAX_EXPANDED = 200 * 1024 * 1024   # total uncompressed bytes accepted from one workbook
MAX_RATIO = 200                    # uncompressed / compressed for any one part
FIXED_TIME = (2026, 1, 1, 0, 0, 0)  # deterministic archives for fictional exports


class WorkbookError(ValueError):
    """The file is not a readable workbook (plain-language message for an admin)."""


def _xml(archive, name):
    data = archive.read(name)
    if b"<!DOCTYPE" in data[:2048].upper() or b"<!ENTITY" in data.upper():
        raise WorkbookError("the workbook contains XML declarations that are not allowed")
    return ElementTree.fromstring(data)


def _column(ref):
    letters = re.match(r"[A-Z]+", ref).group(0)
    number = 0
    for ch in letters:
        number = number * 26 + ord(ch) - 64
    return number - 1


def read(data):
    """Return {sheet name: [rows]}, each row a list of str, float or None, in sheet order."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise WorkbookError("not a valid .xlsx workbook") from None
    with archive:
        total = 0
        for info in archive.infolist():
            total += info.file_size
            if info.file_size > MAX_RATIO * max(info.compress_size, 1) and info.file_size > 1_000_000:
                raise WorkbookError("the workbook expands far beyond its size and was refused")
        if total > MAX_EXPANDED:
            raise WorkbookError("the workbook is too large to read safely")
        names = set(archive.namelist())
        if len(names) != len(archive.infolist()):
            raise WorkbookError("duplicate workbook parts are not allowed")
        if "xl/workbook.xml" not in names:
            raise WorkbookError("not a valid .xlsx workbook")
        if any(n.endswith(".bin") and "vbaProject" in n for n in names):
            raise WorkbookError("macro-enabled workbooks are not accepted")
        try:
            shared = []
            if "xl/sharedStrings.xml" in names:
                for item in _xml(archive, "xl/sharedStrings.xml").findall("m:si", NS):
                    shared.append("".join(t.text or "" for t in item.iter(f"{{{NS['m']}}}t")))
            book = _xml(archive, "xl/workbook.xml")
            links = {r.get("Id"): r.get("Target") for r in _xml(archive, "xl/_rels/workbook.xml.rels")}
            sheets = {}
            for sheet in book.find("m:sheets", NS):
                if sheet.get("name") in sheets:
                    raise WorkbookError("duplicate sheets are not allowed")
                target = links[sheet.get(f"{{{NS['r']}}}id")].lstrip("/")
                path = target if target.startswith("xl/") else "xl/" + target
                rows = []
                for row in _xml(archive, path).iter(f"{{{NS['m']}}}row"):
                    values = {}
                    for cell in row.findall("m:c", NS):
                        kind, ref = cell.get("t"), cell.get("r")
                        column = _column(ref)
                        if column in values or column >= 16384 or cell.find("m:f", NS) is not None:
                            raise WorkbookError("duplicate or invalid columns and formulas are not allowed")
                        if kind == "inlineStr":
                            value = "".join(t.text or "" for t in cell.iter(f"{{{NS['m']}}}t"))
                        else:
                            raw = cell.find("m:v", NS)
                            text = raw.text if raw is not None else None
                            if text is None:
                                value = None
                            elif kind == "s":
                                value = shared[int(text)]
                            elif kind in ("str", "e"):
                                value = text
                            elif kind == "b":
                                value = "TRUE" if text == "1" else "FALSE"
                            else:
                                value = float(text)
                        values[column] = value
                    width = max(values) + 1 if values else 0
                    rows.append([values.get(i) for i in range(width)])
                sheets[sheet.get("name")] = rows
            return sheets
        except (KeyError, IndexError, ValueError, ElementTree.ParseError, AttributeError, TypeError) as exc:
            if isinstance(exc, WorkbookError):
                raise
            raise WorkbookError("the workbook structure could not be read") from None


def _escape(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _cell(ref, value):
    if value is None or value == "":
        return ""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f'<c r="{ref}"><v>{value}</v></c>'
    text = str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'


def _ref(row, col):
    letters = ""
    col += 1
    while col:
        col, rem = divmod(col - 1, 26)
        letters = chr(65 + rem) + letters
    return f"{letters}{row}"


def write(sheets):
    """Build a workbook from {sheet name: [rows]}; numbers stay numbers, everything else is text."""
    out = io.BytesIO()
    names = list(sheets)

    def add(archive, name, text):
        info = zipfile.ZipInfo(name, FIXED_TIME)
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, text)

    with zipfile.ZipFile(out, "w") as archive:
        add(archive, "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
                      'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                      for i in range(1, len(names) + 1)) + "</Types>")
        add(archive, "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<Relationships xmlns="{NS["rel"]}"><Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="xl/workbook.xml"/></Relationships>')
        add(archive, "xl/workbook.xml",
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="{NS["m"]}" '
            f'xmlns:r="{NS["r"]}"><sheets>'
            + "".join(f'<sheet name="{_escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(names, 1))
            + "</sheets></workbook>")
        add(archive, "xl/_rels/workbook.xml.rels",
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{NS["rel"]}">'
            + "".join(f'<Relationship Id="rId{i}" '
                      'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
                      f'Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(names) + 1))
            + "</Relationships>")
        for i, name in enumerate(names, 1):
            body = "".join(f'<row r="{r}">' + "".join(_cell(_ref(r, c), v) for c, v in enumerate(row)) + "</row>"
                           for r, row in enumerate(sheets[name], 1))
            add(archive, f"xl/worksheets/sheet{i}.xml",
                f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="{NS["m"]}">'
                f"<sheetData>{body}</sheetData></worksheet>")
    return out.getvalue()
