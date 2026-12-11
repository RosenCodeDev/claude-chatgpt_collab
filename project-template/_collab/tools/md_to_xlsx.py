"""md_to_xlsx.py: make an Excel copy of the tables in a markdown file (one tab per HTML product-table).

Use it only when BRIEF.md says "Excel copy of markdown tables: yes". Deliverables requested in other formats
(Word, PDF, PowerPoint, Excel) are built directly in that format, not through this tool.

Pure Python standard library plus lxml (both in the approved bundled Python). No Excel, no network, nothing
compiled. The .xlsx is written directly as Office Open XML.

    python -B md_to_xlsx.py deliverables/<file>.md            -> writes deliverables/<file>.xlsx
    python -B md_to_xlsx.py <file>.md --out <path>.xlsx

Rules (protocol §9): one tab per <table class="product-table"> in the .md, in the same order, and no other
tabs. Tab names come from the nearest heading above each table. Cell text is the same as in the .md, header
cells are bold, and cells with class "null-cell" are yellow (#FFFEE0). Numbers that are plain numbers become
numeric cells. Regenerate whenever the .md changes, and never hand-edit the .xlsx.
"""
import argparse
import os
import re
import sys
import zipfile
from xml.sax.saxutils import escape

import lxml.html

YELLOW = "FFFEE0"
NUM = re.compile(r"^-?\d+(\.\d+)?$")
BAD_TAB = re.compile(r"[\[\]:*?/\\]")


def tables_with_titles(md_text):
    """Yield (title, rows); each row is a list of (text, is_header, is_yellow)."""
    heads = [(m.start(), m.group(2).strip()) for m in re.finditer(r"^(#{1,6})\s+(.+?)\s*$", md_text, re.M)]
    n = 0
    for m in re.finditer(r"<table\b[^>]*class=\"[^\"]*product-table[^\"]*\"[^>]*>.*?</table>", md_text, re.S | re.I):
        n += 1
        title = next((h for pos, h in reversed(heads) if pos < m.start()), "") or "Table %d" % n
        tbl = lxml.html.fragment_fromstring(m.group(0))
        rows = []
        for tr in tbl.iter("tr"):
            cells = []
            for c in tr:
                if c.tag not in ("td", "th"):
                    continue
                text = re.sub(r"\s+", " ", c.text_content()).strip()
                cells.append((text, c.tag == "th", "null-cell" in (c.get("class") or "")))
            if cells:
                rows.append(cells)
        yield re.sub(r"<[^>]+>|[`*_]", "", title).strip(), rows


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


def sheet_xml(rows):
    widths = {}
    out = []
    for r, row in enumerate(rows, 1):
        cells = []
        for c, (text, is_head, is_yellow) in enumerate(row):
            ref = "%s%d" % (col(c), r)
            style = 1 if is_head else (2 if is_yellow else 0)
            widths[c] = max(widths.get(c, 8), min(60, len(text) + 2))
            if not is_head and NUM.match(text):
                cells.append('<c r="%s" s="%d"><v>%s</v></c>' % (ref, style, text))
            elif text:
                cells.append('<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
                             % (ref, style, escape(text)))
            elif style:
                cells.append('<c r="%s" s="%d"/>' % (ref, style))
        out.append('<row r="%d">%s</row>' % (r, "".join(cells)))
    cols = "".join('<col min="%d" max="%d" width="%d" customWidth="1"/>' % (c + 1, c + 1, w) for c, w in sorted(widths.items()))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            + ("<cols>%s</cols>" % cols if cols else "")
            + "<sheetData>%s</sheetData></worksheet>" % "".join(out))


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
    ct = ['<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % i
          for i in range(1, len(sheets) + 1)]
    wb_sheets = "".join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(n, {'"': "&quot;"}), i, i)
                        for i, (n, _) in enumerate(sheets, 1))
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
        for i, (_, rows) in enumerate(sheets, 1):
            z.writestr("xl/worksheets/sheet%d.xml" % i, sheet_xml(rows))


def main():
    ap = argparse.ArgumentParser(description="Excel companion for a markdown deliverable (one tab per table).")
    ap.add_argument("md", help="the .md file")
    ap.add_argument("--out", help="output .xlsx (default: same name next to the .md)")
    a = ap.parse_args()
    with open(a.md, encoding="utf-8-sig") as fh:
        text = fh.read()
    used, sheets = set(), []
    for title, rows in tables_with_titles(text):
        sheets.append((tab_name(title, used), rows))
    if not sheets:
        sys.exit("no product-table found in %s; nothing written" % a.md)
    out = a.out or os.path.splitext(a.md)[0] + ".xlsx"
    write_xlsx(out, sheets)
    print("written: %s (%d tab(s): %s)" % (out, len(sheets), ", ".join(n for n, _ in sheets)))


if __name__ == "__main__":
    main()
