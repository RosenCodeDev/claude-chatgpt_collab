"""md_to_xlsx.py: make an Excel copy of the tables in a markdown file (one tab per HTML product-table).

Use it only when BRIEF.md says "Excel copy of markdown tables: yes". Deliverables requested in other formats
(Word, PDF, PowerPoint, Excel) are built directly in that format, not through this tool.

Pure Python standard library plus lxml (both in the approved bundled Python). No Excel, no network, nothing
compiled. The .xlsx is written directly as Office Open XML.

    python -B md_to_xlsx.py deliverables/<file>.md            -> writes deliverables/<file>.xlsx
    python -B md_to_xlsx.py <file>.md --out <path>.xlsx

Rules (protocol §9): one tab per <table class="product-table"> in the .md, in the same order, and no other
tabs. Tab names come from the nearest heading above each table. Cell text is the same as in the .md, header
cells are bold, and cells with class "null-cell" are yellow (#FFFEE0). Merged cells (colspan/rowspan) stay
merged. Plain numbers become numeric cells, EXCEPT codes that Excel would damage: anything with a leading zero
(00123) or more than 15 digits stays text. Line breaks inside a cell become spaces. Regenerate whenever the .md
changes, and never hand-edit the .xlsx.

After writing, the file is opened again (with openpyxl, if it is there) to confirm that it loads and has the
right tabs. Tables in the .md that are not product-tables are not copied; the tool says how many.
"""
import argparse
import io
import os
import re
import sys
import zipfile
from xml.sax.saxutils import escape

import lxml.html

YELLOW = "FFFEE0"
NUM = re.compile(r"^-?\d+(\.\d+)?$")
BAD_TAB = re.compile(r"[\[\]:*?/\\]")
BAD_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
PRODUCT = re.compile(r"<table\b[^>]*class\s*=\s*[\"'][^\"']*product-table[^\"']*[\"'][^>]*>.*?</table>", re.S | re.I)


def is_number(text):
    """A plain number that Excel can hold without changing it (no leading zeros, at most 15 digits)."""
    if not NUM.match(text):
        return False
    digits = text.lstrip("-").replace(".", "")
    whole = text.lstrip("-").split(".")[0]
    return len(digits) <= 15 and not (len(whole) > 1 and whole.startswith("0"))


def cell_text(c):
    for el in c.iter("br", "p", "div", "li"):
        el.tail = " " + (el.tail or "")
        if el.tag != "br":
            el.text = " " + (el.text or "")
    return BAD_XML.sub("", re.sub(r"\s+", " ", c.text_content()).strip())


def span(c, name):
    try:
        return max(1, int(c.get(name) or 1))
    except ValueError:
        return 1


def tables_with_titles(md_text):
    """Yield (title, rows, merges). Each row is a list of (text, is_header, is_yellow), or None where a merged
    cell from the left or from above covers the position. merges are (row, col, rows, cols), counted from 0."""
    heads = [(m.start(), m.group(2).strip()) for m in re.finditer(r"^(#{1,6})\s+(.+?)\s*$", md_text, re.M)]
    n = 0
    for m in PRODUCT.finditer(md_text):
        n += 1
        title = next((h for pos, h in reversed(heads) if pos < m.start()), "") or "Table %d" % n
        tbl = lxml.html.fragment_fromstring(m.group(0))
        rows, merges, carry = [], [], {}  # carry: col -> rows still covered from above
        for tr in tbl.iter("tr"):
            cells, col = [], 0
            for c in tr:
                if c.tag not in ("td", "th"):
                    continue
                while carry.get(col, 0) > 0:
                    carry[col] -= 1
                    cells.append(None)
                    col += 1
                cs, rs = span(c, "colspan"), span(c, "rowspan")
                cells.append((cell_text(c), c.tag == "th", "null-cell" in (c.get("class") or "")))
                cells += [None] * (cs - 1)
                if cs > 1 or rs > 1:
                    merges.append((len(rows), col, rs, cs))
                if rs > 1:
                    for k in range(col, col + cs):
                        carry[k] = rs - 1
                col += cs
            while carry.get(col, 0) > 0:
                carry[col] -= 1
                cells.append(None)
                col += 1
            if cells:
                rows.append(cells)
        yield re.sub(r"<[^>]+>|[`*_]", "", title).strip(), rows, merges


def other_tables(md_text):
    """How many tables in the .md are NOT product-tables (other HTML tables, and markdown | tables)."""
    rest = PRODUCT.sub("", md_text)
    html = len(re.findall(r"<table\b", rest, re.I))
    pipe = len(re.findall(r"^[ \t]*\|.*\|[ \t]*\n[ \t]*\|?[ \t]*:?-{3,}", rest, re.M))
    return html + pipe


def tab_name(title, used):
    base = re.sub(r"\s+", " ", BAD_TAB.sub(" ", title)).strip().strip("'")[:31] or "Table"
    name, k = base, 2
    while name.lower() in used:
        suffix = " (%d)" % k
        name, k = base[: 31 - len(suffix)] + suffix, k + 1
    used.add(name.lower())
    return name


def col(c):
    s = ""
    c += 1
    while c:
        c, r = divmod(c - 1, 26)
        s = chr(65 + r) + s
    return s


def sheet_xml(rows, merges=()):
    widths = {}
    out = []
    for r, row in enumerate(rows, 1):
        cells = []
        for c, cell in enumerate(row):
            if cell is None:
                continue
            text, is_head, is_yellow = cell
            ref = "%s%d" % (col(c), r)
            style = 1 if is_head else (2 if is_yellow else 0)
            widths[c] = max(widths.get(c, 8), min(60, len(text) + 2))
            if not is_head and is_number(text):
                cells.append('<c r="%s" s="%d"><v>%s</v></c>' % (ref, style, text))
            elif text:
                cells.append('<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
                             % (ref, style, escape(text)))
            elif style:
                cells.append('<c r="%s" s="%d"/>' % (ref, style))
        out.append('<row r="%d">%s</row>' % (r, "".join(cells)))
    cols = "".join('<col min="%d" max="%d" width="%d" customWidth="1"/>' % (c + 1, c + 1, w) for c, w in sorted(widths.items()))
    merged = "".join('<mergeCell ref="%s%d:%s%d"/>' % (col(c), r + 1, col(c + cs - 1), r + rs)
                     for r, c, rs, cs in merges if r + rs <= len(rows))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            + ("<cols>%s</cols>" % cols if cols else "")
            + "<sheetData>%s</sheetData>" % "".join(out)
            + ('<mergeCells count="%d">%s</mergeCells>' % (merged.count("<mergeCell "), merged) if merged else "")
            + "</worksheet>")


STYLES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
          '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
          '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
          '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
          '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
          '<fill><patternFill patternType="solid"><fgColor rgb="FF' + YELLOW + '"/><bgColor indexed="64"/></patternFill></fill></fills>'
          '<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border>'
          '<border><left/><right/><top/><bottom style="medium"><color rgb="FF000000"/></bottom><diagonal/></border></borders>'
          '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
          '<cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
          '<xf numFmtId="0" fontId="1" fillId="0" borderId="1" xfId="0" applyFont="1" applyBorder="1"/>'
          '<xf numFmtId="0" fontId="0" fillId="2" borderId="0" xfId="0" applyFill="1"/></cellXfs>'
          '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
          '</styleSheet>')


def write_xlsx(path, sheets):
    """sheets: [(tab name, rows, merges)]. path may be a file name or an open binary file."""
    ct = ['<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % i
          for i in range(1, len(sheets) + 1)]
    wb_sheets = "".join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(s[0], {'"': "&quot;"}), i, i)
                        for i, s in enumerate(sheets, 1))
    wb_rels = "".join('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>' % (i, i)
                      for i in range(1, len(sheets) + 1))
    n = len(sheets)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                   + "".join(ct) + "</Types>")
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                   "</Relationships>")
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                   '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                   "<sheets>%s</sheets></workbook>" % wb_sheets)
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + wb_rels
                   + '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>' % (n + 1)
                   + "</Relationships>")
        z.writestr("xl/styles.xml", STYLES)
        for i, s in enumerate(sheets, 1):
            z.writestr("xl/worksheets/sheet%d.xml" % i, sheet_xml(s[1], s[2] if len(s) > 2 else ()))


def reopen(source, names):
    """Open the written workbook again and compare its tabs. Returns a message, or None if all is well.
    Returns "" (nothing to say) when openpyxl is not available."""
    try:
        import openpyxl
    except ImportError:
        return ""
    try:
        wb = openpyxl.load_workbook(source, read_only=True)
        got = list(wb.sheetnames)
        wb.close()
    except Exception as e:  # any failure to load means the file is not usable
        return "the written file does not open again (%s: %s)" % (type(e).__name__, e)
    return None if got == list(names) else "the written file has tabs %s, expected %s" % (got, list(names))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Excel companion for a markdown deliverable (one tab per table).")
    ap.add_argument("md", help="the .md file")
    ap.add_argument("--out", help="output .xlsx (default: same name next to the .md)")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        with open(a.md, encoding="utf-8-sig") as fh:
            text = fh.read()
    except OSError as e:
        sys.exit("ERROR: cannot open %s (%s)" % (a.md, e.strerror or e))
    used, sheets = set(), []
    for title, rows, merges in tables_with_titles(text):
        sheets.append((tab_name(title, used), rows, merges))
    skipped = other_tables(text)
    if not sheets:
        sys.exit("no product-table found in %s; nothing written%s"
                 % (a.md, " (%d other table(s) are not in the product-table format, protocol §9)" % skipped if skipped else ""))
    out = a.out or os.path.splitext(a.md)[0] + ".xlsx"
    buf = io.BytesIO()
    write_xlsx(buf, sheets)
    try:
        with open(out, "wb") as fh:
            fh.write(buf.getvalue())
    except PermissionError:
        sys.exit("ERROR: cannot write %s: it is open in another program (Excel?). Nothing was changed. "
                 "Ask the human to close it, then run this again; don't work around it." % out)
    except OSError as e:
        sys.exit("ERROR: cannot write %s (%s)" % (out, e.strerror or e))
    names = [s[0] for s in sheets]
    print("written: %s (%d tab(s): %s)" % (out, len(sheets), ", ".join(names)))
    if skipped:
        print("note: %d other table(s) in %s are not product-tables and were NOT copied (protocol §9, rule 4)" % (skipped, a.md))
    bad = reopen(out, names)
    if bad:
        print("PROBLEM: " + bad)
        return 1
    if bad is None:
        print("re-opened OK: %d tab(s)" % len(names))
    return 0


if __name__ == "__main__":
    sys.exit(main())
