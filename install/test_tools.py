"""test_tools.py: self-test of the six helper scripts in project-template/_collab/tools. READ-ONLY.

Every test file (Excel, Word, PowerPoint, PDF, CSV, chat, status board) is built in memory. Nothing is written
to disk, nothing is installed, downloaded or compiled, and there is no network. Run it with the approved
Python and -B, after every change to the tools and in the monthly check (INSTALL.md D):

    python -B install/test_tools.py                 tests the tools in project-template/_collab/tools
    python -B install/test_tools.py --tools <dir>   tests the copy in a project's _collab/tools folder
    python -B install/test_tools.py --show          also prints what the reader made of each test document

Each line is PASS, FAIL or SKIP (a bundled library is missing, so those cases could not be built: tell the
human, never install it). Exit code 0 if nothing failed, 1 otherwise.
"""
import argparse
import contextlib
import datetime
import io
import os
import struct
import sys
import zipfile

RESULTS = {"PASS": 0, "FAIL": 0, "SKIP": 0}
SHOW = False


def case(name, ok, detail=""):
    word = "PASS" if ok else "FAIL"
    RESULTS[word] += 1
    print("%s  %s%s" % (word, name, "" if ok or not detail else "\n        got: %s" % str(detail)[:600]))


def skip(name, why):
    RESULTS["SKIP"] += 1
    print("SKIP  %s (%s)" % (name, why))


def has(text, *parts):
    return all(p in text for p in parts)


def call(fn, argv):
    """Run a tool's main(argv). Returns (exit code, everything it printed)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            code = fn(argv)
        except SystemExit as e:
            code = e.code
            if isinstance(code, str):
                out.write(code + "\n")
                code = 1
    return (code or 0), out.getvalue()


# ================================================================ the document reader
def read(o, data, ext):
    """Read an in-memory document the way office_to_text.extract() does. Returns the text with its !!! lines."""
    o.NOTES["not_read"], o.NOTES["partial"] = [], []
    o.READ.clear()
    body = o.read_file(io.BytesIO(data), ext)
    head = "".join("!!! NOT READ: %s\n" % x for x in o.NOTES["not_read"]) + "".join("!!! PARTIAL: %s\n" % x for x in o.NOTES["partial"])
    if SHOW:
        print("----- %s\n%s%s-----" % (ext, head, body))
    return head + body


def make_xlsx():
    import openpyxl
    from openpyxl.comments import Comment
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Data"
    ws.append(["Item", "Value"])
    ws.append(["Signed on", datetime.date(2026, 3, 15)])
    ws["B2"].number_format = "yyyy-mm-dd"
    ws.append(["Hidden row", 7])
    ws.row_dimensions[3].hidden = True
    ws.append(["Margin", 0.125])
    ws["B4"].number_format = "0.0%"
    ws.append(["Revenue", 1500000])
    ws["B5"].number_format = '#,##0.0,,"M"'
    ws["B5"].comment = Comment("Estimate, not audited", "CFO")
    ws.append(["Site", "Annual report"])
    ws["B6"].hyperlink = "https://example.com/report"
    ws["D1"] = "secret column"
    ws.column_dimensions["D"].hidden = True
    for i in range(60):
        ws.append(["row %d" % i, i])
    other = wb.create_sheet("Other")
    other["A1"] = "text on the second sheet"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def make_docx():
    import docx
    from docx.oxml import parse_xml
    w = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    d = docx.Document()
    p = d.add_paragraph("The fee is ")
    p._p.append(parse_xml('<w:del %s w:id="901" w:author="t"><w:r><w:delText>100</w:delText></w:r></w:del>' % w))
    p._p.append(parse_xml('<w:ins %s w:id="902" w:author="t"><w:r><w:t>120</w:t></w:r></w:ins>' % w))
    p.add_run(" EUR.")
    d.add_paragraph("First clause", style="List Number")
    d.add_paragraph("Société Générale")
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).text, t.cell(0, 1).text = "Key", "Amount"
    t.cell(1, 0).text, t.cell(1, 1).text = "Alpha", "42"
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def make_pptx():
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.util import Inches
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[5])
    s.shapes.title.text = "Market size"
    cd = CategoryChartData()
    cd.categories = ["2024", "2025"]
    cd.add_series("Sales", (10.5, 12.25))
    s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1), Inches(2), Inches(4), Inches(3), cd)
    tb = s.shapes.add_table(2, 3, Inches(5), Inches(2), Inches(4), Inches(1)).table
    for c, v in enumerate(["Region", "Share", "Rank"]):
        tb.cell(0, c).text = v
    tb.cell(1, 0).text, tb.cell(1, 2).text = "Europe", "3"     # the middle cell stays empty on purpose
    s.notes_slide.notes_text_frame.text = "Speaker note here"
    h = prs.slides.add_slide(prs.slide_layouts[5])
    h.shapes.title.text = "Backup numbers"
    h._element.set("show", "0")
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def make_pdf():
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 720, "Page one: revenue 100")
    c.showPage()
    c.drawString(72, 720, "Page two: revenue 200")
    c.showPage()
    c.save()
    return buf.getvalue()


def make_formulas():
    """Formulas written by openpyxl: no result is saved with them."""
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Calc"
    ws["A1"], ws["A2"], ws["A3"] = 10, 20, "=SUM(A1:A2)"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def make_formulas_saved():
    """Formulas written by xlsxwriter with the result the script worked out, and one error value."""
    import xlsxwriter
    buf = io.BytesIO()
    wb = xlsxwriter.Workbook(buf, {"in_memory": True})
    ws = wb.add_worksheet("Calc")
    ws.write("A1", 10)
    ws.write("A2", 20)
    ws.write_formula("A3", "=SUM(A1:A2)", None, 30)
    ws.write_formula("B1", "=A1/0", None, "#DIV/0!")
    wb.close()
    return buf.getvalue()


def png(size, colour):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", size, colour).save(b, "PNG")
    b.seek(0)
    return b


def make_pptx_pictures():
    from pptx import Presentation
    from pptx.util import Inches
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[6])
    for size, colour, descr in (((300, 120), "navy", "Pasted table"), ((8, 8), "red", "dot")):
        pic = s.shapes.add_picture(png(size, colour), Inches(1), Inches(1))
        pic._element.nvPicPr.cNvPr.set("descr", descr)
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def make_eml(html_only=False):
    from email.message import EmailMessage
    m = EmailMessage()
    m["From"], m["To"] = "Ana <ana@example.com>", "bo@example.com"
    m["Date"], m["Subject"] = "Sun, 15 Mar 2026 09:30:00 +0000", "Société numbers"
    if html_only:
        m.set_content("<html><body><p>Revenue was <b>412m</b></p><p>Second line</p></body></html>", subtype="html")
    else:
        m.set_content("Revenue was 412m €\n")
        m.add_attachment(b"%PDF-1.4 not a real file", maintype="application", subtype="pdf", filename="q4.pdf")
    return m.as_bytes()


def make_cfb(nodes):
    """A compound file (the container of Outlook .msg) written by hand from the published layout (MS-CFB,
    version 3: 512-byte sectors, 64-byte mini sectors). nodes: [name, type (5 root, 1 folder, 2 stream), data,
    indexes of the entries inside it]; nodes[0] is the root."""
    SS, MS, CUT, END, NONE = 512, 64, 4096, 0xFFFFFFFE, 0xFFFFFFFF
    sectors, fat, mini, minifat, starts = [], [], bytearray(), [], {}

    def add_big(data):
        n, start = max(1, -(-len(data) // SS)), len(sectors)
        for i in range(n):
            sectors.append(bytes(data[i * SS:(i + 1) * SS]).ljust(SS, b"\0"))
            fat.append(start + i + 1 if i < n - 1 else END)
        return start

    for i, (name, typ, data, kids) in enumerate(nodes):
        if typ != 2:
            continue
        if len(data) < CUT:                      # small streams live in the mini stream
            n, first = max(1, -(-len(data) // MS)), len(minifat)
            for k in range(n):
                mini += data[k * MS:(k + 1) * MS].ljust(MS, b"\0")
                minifat.append(first + k + 1 if k < n - 1 else END)
            starts[i] = first
        else:
            starts[i] = add_big(data)
    root_start = add_big(mini) if mini else END
    mf = struct.pack("<%dI" % len(minifat), *minifat)
    mf += struct.pack("<I", NONE) * ((-len(mf) // 4) % (SS // 4))
    mf_start, n_mf = (add_big(mf), len(mf) // SS) if minifat else (END, 0)
    right, child = {}, {}
    for i, (name, typ, data, kids) in enumerate(nodes):
        order = sorted(kids, key=lambda k: (len(nodes[k][0]), nodes[k][0].upper()))
        child[i] = order[0] if order else NONE
        for a, b in zip(order, order[1:]):
            right[a] = b
    d = bytearray()
    for i, (name, typ, data, kids) in enumerate(nodes):
        raw = name.encode("utf-16-le") + b"\0\0"
        start, size = (root_start, len(mini)) if typ == 5 else (starts[i], len(data)) if typ == 2 else (0, 0)
        d += struct.pack("<64sHBBIII16sIQQIQ", raw, len(raw), typ, 1, NONE, right.get(i, NONE), child[i],
                         b"", 0, 0, 0, start, size)
    while len(d) % SS:
        d += struct.pack("<64sHBBIII16sIQQIQ", b"", 0, 0, 0, NONE, NONE, NONE, b"", 0, 0, 0, 0, 0)
    dir_start = add_big(d)
    n_fat = 1
    while n_fat * (SS // 4) < len(sectors) + n_fat:
        n_fat += 1
    fat_start = len(sectors)
    table = fat + [0xFFFFFFFD] * n_fat
    table += [NONE] * (n_fat * (SS // 4) - len(table))
    fat_bytes = struct.pack("<%dI" % len(table), *table)
    head = struct.pack("<8s16sHHHHH6sIIIIIIIII", b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1", b"", 0x3E, 3, 0xFFFE, 9, 6, b"",
                       0, n_fat, dir_start, 0, CUT, mf_start, n_mf, END, 0)
    difat = [fat_start + i for i in range(n_fat)] + [NONE] * (109 - n_fat)
    return head + struct.pack("<109I", *difat) + b"".join(sectors) + fat_bytes


def make_msg(body, wide=True, attachment=None):
    """A small Outlook .msg: subject, sender, recipients, time sent, body and (optionally) one attachment name."""
    enc, suffix = ("utf-16-le", "001F") if wide else ("cp1252", "001E")
    ticks = int((datetime.datetime(2026, 3, 15, 9, 30) - datetime.datetime(1601, 1, 1)).total_seconds()) * 10000000
    nodes = [["Root Entry", 5, b"", []]]

    def add(parent, name, typ, data=b""):
        nodes.append([name, typ, data, []])
        nodes[parent][3].append(len(nodes) - 1)
        return len(nodes) - 1

    add(0, "__properties_version1.0", 2, b"\0" * 32 + struct.pack("<HHIQ", 0x0040, 0x0039, 6, ticks))
    for pid, text in (("0037", "Q4 numbers – Société"), ("0C1A", "Ana Ruiz"), ("5D01", "ana@example.com"),
                      ("0E04", "Bo Chen; Cy Diaz"), ("1000", body)):
        add(0, "__substg1.0_%s%s" % (pid, suffix), 2, text.encode(enc))
    if attachment:
        folder = add(0, "__attach_version1.0_#00000000", 1)
        add(folder, "__substg1.0_3707%s" % suffix, 2, attachment.encode(enc))
    return make_cfb(nodes)


def test_reader(o):
    try:
        x = make_xlsx()
    except ImportError as e:
        skip("reader: Excel cases", "library missing: %s" % e.name)
    else:
        o.FULL, o.SHEETS = True, None
        t = read(o, x, ".xlsx")
        case("reader/Excel: a date cell shows the date", "[date 2026-03-15]" in t, t[:900])
        case("reader/Excel: a percentage shows as a percentage", "0.125 [12.5%]" in t, t[:900])
        case("reader/Excel: an unusual number format (millions) is shown", "[format: #,##0.0,," in t, t[:900])
        case("reader/Excel: a cell note is read", has(t, "Estimate, not audited", "CFO"), t[-900:])
        case("reader/Excel: a hidden row is marked", "R3 (hidden)" in t, t[:900])
        case("reader/Excel: a hidden column is named", any("hidden" in ln and "D" in ln for ln in t.splitlines() if not ln.startswith("R")), t[:900])
        case("reader/Excel: a link address is read", "https://example.com/report" in t, t[-900:])
        case("reader/Excel: --full reads every row", has(t, "row 0", "row 59") and "TRUNCATED" not in t, t[-400:])
        o.FULL = False
        t = read(o, x, ".xlsx")
        case("reader/Excel: summary mode says that it was cut off", has(t, "!!! TRUNCATED", "30 of 66 rows") and t.count("\nR") < 40, t[:500])
        o.FULL, o.SHEETS = True, {"other"}
        t = read(o, x, ".xlsx")
        case("reader/Excel: --sheet reads one sheet and says PARTIAL",
             has(t, "!!! PARTIAL", "text on the second sheet") and "Signed on" not in t, t[:600])
        o.SHEETS = None
    o.FULL = False

    try:
        d = make_docx()
    except ImportError as e:
        skip("reader: Word cases", "library missing: %s" % e.name)
    else:
        t = read(o, d, ".docx")
        case("reader/Word: a tracked change shows both versions", "[deleted: 100][inserted: 120]" in t and "100120" not in t, t)
        case("reader/Word: tracked changes raise a PARTIAL line", "!!! PARTIAL" in t, t)
        case("reader/Word: automatic numbering is marked", "[#] First clause" in t, t)
        case("reader/Word: table cells and accents are read", has(t, "Alpha", "42", "Société Générale"), t)

    try:
        p = make_pptx()
    except ImportError as e:
        skip("reader: PowerPoint cases", "library missing: %s" % e.name)
    else:
        t = read(o, p, ".pptx")
        case("reader/PowerPoint: chart numbers are read", has(t, "Sales", "10.5", "12.25", "2024", "2025"), t)
        row = [ln for ln in t.splitlines() if "Europe" in ln]
        case("reader/PowerPoint: a table keeps its empty cell", bool(row) and row[0].count("|") >= 4 and "3" in row[0], t)
        case("reader/PowerPoint: speaker notes are read", "Speaker note here" in t, t)
        case("reader/PowerPoint: a hidden slide is marked", any("hidden" in ln.lower() for ln in t.splitlines() if "slide" in ln.lower()), t)

    body, n, blank = o.pdf_pages("one\ftwo\f\f")
    case("reader/PDF: pages are labelled, an empty page is flagged",
         n == 3 and blank == [3] and has(body, "=== PAGE 1\none", "=== PAGE 2\ntwo", "=== PAGE 3 (no text layer"), body)
    try:
        import pypdf  # noqa: F401
        pdf_bytes = make_pdf()
    except ImportError as e:
        skip("reader: PDF fallback (pypdf)", "library missing: %s" % e.name)
    else:
        text, problem = o.pdf_pypdf(io.BytesIO(pdf_bytes))
        case("reader/PDF: the fallback reader (pypdf) reads both pages",
             problem is None and has(text or "", "revenue 100", "revenue 200") and (text or "").count("\f") == 2, (text, problem))

    t = o.decode_text("Société,1\r\n".encode("cp1252"))
    case("reader/text: a Windows-encoded file is read with a note", has(t, "Société", "Windows-1252"), t)
    t = o.decode_text("﻿Héllo".encode("utf-16-le"))
    case("reader/text: a UTF-16 file is read", "Héllo" in t, t)
    bad = io.BytesIO()
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("xl/workbook.xml", "<workbook xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'/>")
        z.writestr("xl/media/image1.png", b"x" * 5000)
        z.writestr("xl/embeddings/oleObject1.bin", b"y")
    t = read(o, bad.getvalue(), ".xlsx")
    case("reader: pictures and embedded files are named as NOT READ", has(t, "!!! NOT READ", "1 picture(s)", "embedded file"), t)
    o.NOTES["not_read"], o.NOTES["partial"] = [], []
    o.read_file("x.xlsb", ".xlsb")
    case("reader: an unsupported format (.xlsb) is named as NOT READ", bool(o.NOTES["not_read"]), o.NOTES)

    # ---- formulas and error values
    o.FULL = True
    try:
        t = read(o, make_formulas(), ".xlsx")
    except ImportError as e:
        skip("reader/Excel: formulas without a saved result", "library missing: %s" % e.name)
    else:
        case("reader/Excel: a formula without a saved result raises a PARTIAL line",
             has(t, "!!! PARTIAL", "1 formula cell(s) have no saved result") and "SUM(A1:A2)" in t, t)
    try:
        t = read(o, make_formulas_saved(), ".xlsx")
    except ImportError as e:
        skip("reader/Excel: formula results saved by a script; error values", "library missing: %s" % e.name)
    else:
        case("reader/Excel: results saved by the script that built the workbook are flagged as not calculated by Excel",
             has(t, "!!! PARTIAL", "saved by the script that built this workbook", "-> 30"), t)
        case("reader/Excel: an error value is named with its cell", "hold an error value: Calc!B1 #DIV/0!" in t, t)
    o.FULL = False

    # ---- pictures (--pictures): nothing is written here, the saving step is replaced by a recorder
    try:
        deck = make_pptx_pictures()
    except ImportError as e:
        skip("reader: picture cases", "library missing: %s" % e.name)
    else:
        saved, keep = [], o.save_image
        o.save_image = lambda img, label: (saved.append((label, img.size)),
                                           o.PICS["saved"].append("%s.%s.png" % (o.PICS["name"], label)))
        o.PICS.update(dir="pictures", pages=None, name="deck.pptx", saved=[], failed=[], small=0)
        try:
            t = read(o, deck, ".pptx")
        finally:
            o.save_image = keep
        state = (saved, o.PICS["small"], o.PICS["failed"])
        case("reader/pictures: a picture is handed over for saving, a tiny one (8x8) is only counted",
             len(saved) == 1 and saved[0][1] == (300, 120) and o.PICS["small"] == 1 and not o.PICS["failed"], state)
        case("reader/pictures: the saved file is named after the document and the picture",
             len(o.PICS["saved"]) == 1 and o.PICS["saved"][0].startswith("deck.pptx.image") and o.PICS["saved"][0].endswith(".png")
             and not o.PICS["saved"][0].endswith(".png.png"), o.PICS["saved"])
        case("reader/pictures: the text names each picture's file and its description",
             "[picture image" in t and "Pasted table]" in t, t)
        o.PICS.update(dir=None, pages=None, name="", saved=[], failed=[], small=0)
        t = read(o, deck, ".pptx")
        case("reader/pictures: without --pictures, pictures are still named as NOT READ", has(t, "!!! NOT READ", "picture(s)"), t)
    case("reader/pictures: --pages accepts a list, a range and 'all'",
         o.parse_pages("1-3, 7") == [1, 2, 3, 7] and o.parse_pages("ALL") == "all", o.parse_pages("1-3, 7"))

    # ---- emails
    def fresh():
        o.NOTES["not_read"], o.NOTES["partial"] = [], []

    fresh()
    t = o.eml_bytes(make_eml())
    case("reader/email: an .eml shows sender, date, subject and body",
         has(t, "From: Ana <ana@example.com>", "Date: Sun, 15 Mar 2026", "Subject: Société numbers", "Revenue was 412m €"), t)
    case("reader/email: .eml attachments are named as NOT READ", any("q4.pdf" in x for x in o.NOTES["not_read"]), o.NOTES)
    fresh()
    t = o.eml_bytes(make_eml(html_only=True))
    case("reader/email: an HTML-only email is read as text, with a note",
         has(t, "Revenue was 412m", "Second line", "only an HTML body") and "<p>" not in t, t)
    fresh()
    t = o.msg_bytes(make_msg("Hello Bo,\nrevenue was 412m.\n", True, "deck.pptx")) or ""
    case("reader/email: an Outlook .msg shows sender, recipients, date, subject and body",
         has(t, "From: Ana Ruiz <ana@example.com>", "To: Bo Chen; Cy Diaz", "Date: 2026-03-15 09:30 UTC",
             "Subject: Q4 numbers – Société", "revenue was 412m."), t)
    case("reader/email: .msg attachments are named as NOT READ", any("deck.pptx" in x for x in o.NOTES["not_read"]), o.NOTES)
    case("reader/email: the .msg text says how far this reader was tested", "tested on files made for the test" in t, t)
    fresh()
    long_body = "\n".join("Line %d of a long message." % i for i in range(400))
    t = o.msg_bytes(make_msg(long_body, False)) or ""
    case("reader/email: a long .msg body and Windows-encoded text are read in full",
         has(t, "Line 0 of a long message.", "Line 399 of a long message.", "Société") and t.count("of a long message.") == 400, t[-300:])
    case("reader/email: a file that is not an Outlook message is not passed off as one",
         o.msg_bytes(b"not a compound file " * 40) is None)
    fresh()


# ================================================================ the item-list checker
ANSWERS = ("id,item,result,evidence,confidence\r\n"
           "A,first,12%,page 3,High\r\n"
           "B,second,\"1,000\",page 4,High\r\n"
           "C,third,yes,page 5,Medium\r\n"
           "D,fourth,no,page 6,Low\r\n"
           "E,fifth,blue,page 7,High\r\n")


def test_items(it):
    files = {}

    def read_bytes(path):
        if path not in files:
            it.die("cannot open %s" % path)
        v = files[path]
        return v if isinstance(v, bytes) else v.encode("utf-8")

    it.read_bytes = read_bytes
    it.write_text = lambda path, text: files.__setitem__(path, text)
    files["ans.csv"] = ANSWERS

    code, out = call(it.main, ["check", "ans.csv"])
    case("items/check: a clean list passes", code == 0 and has(out, "OK: no problems", "High 3"), out)

    files["bad.csv"] = "id,result,evidence,confidence\r\nA,yes,page 1,High\r\nB,1,000,page 2,High\r\nC,no\r\n"
    code, out = call(it.main, ["check", "bad.csv"])
    case("items/check: rows with too many or too few cells are reported", code == 1 and out.count("cell(s)") == 2, out)
    code, out = call(it.main, ["merge", "out.csv", "ans.csv", "bad.csv"])
    case("items/merge: refuses a damaged batch with a plain message",
         code == 1 and has(out, "ERROR", "wrong number of cells") and "out.csv" not in files and "Traceback" not in out, out)

    files["b1.csv"] = "id,result,confidence\r\nA,1,High\r\n"
    files["b2.csv"] = "confidence,id,result\r\nLow,B,2\r\n"
    code, out = call(it.main, ["merge", "out.csv", "b1.csv", "b2.csv"])
    case("items/merge: same columns in another order are joined correctly",
         code == 0 and files.get("out.csv", "").replace("\r", "") == "id,result,confidence\nA,1,High\nB,2,Low\n", (out, files.get("out.csv")))

    files["ph.csv"] = "id,result,evidence,confidence\r\nA,yes,n/a,High\r\nA,no,page 2,Sure\r\n"
    files["exp.txt"] = "# expected\nA\nsrc/File.txt\nZ\nZ\n"
    files["ph2.csv"] = "id,result,evidence,confidence\r\nA,yes,p1,High\r\nsrc\\file.txt,no,p2,High\r\n"
    code, out = call(it.main, ["check", "ph.csv"])
    case("items/check: placeholder evidence, duplicate ids and a bad confidence are reported",
         code == 1 and has(out, "placeholder", "duplicate id A", "not High/Medium/Low"), out)
    code, out = call(it.main, ["check", "ph2.csv", "--expected", "exp.txt"])
    case("items/check: missing and extra items, with a 'written differently' hint",
         code == 1 and has(out, "expected item(s) missing", "not in the expected list", "probably the same item", "more than once"), out)

    files["u16.csv"] = b"\xff\xfe" + ANSWERS.encode("utf-16-le")
    code, out = call(it.main, ["list", "u16.csv", "--confidence", "Medium"])
    case("items: a UTF-16 file (saved by PowerShell) is read with a warning", code == 0 and has(out, "WARNING", "UTF-16") and out.strip().endswith("C"), out)
    files["cp.csv"] = "id,result,confidence\r\nSociété,1,High\r\n".encode("cp1252")
    code, out = call(it.main, ["list", "cp.csv"])
    case("items: a Windows-encoded file is read with a warning", code == 0 and has(out, "WARNING", "Société"), out)
    files["noid.csv"] = "ID,result\r\nA,1\r\n"
    code, out = call(it.main, ["list", "noid.csv"])
    case("items: a missing 'id' column gives a plain message", code == 1 and has(out, "ERROR", "no column named 'id'") and "Traceback" not in out, out)

    # sample
    rows = "".join("H%02d,x,p,High\r\n" % i for i in range(40)) + "M1,x,p,Medium\r\nL1,x,p,Low\r\n"
    files["big.csv"] = "id,result,evidence,confidence\r\n" + rows
    c1, o1 = call(it.main, ["sample", "big.csv", "--out", "s1.txt", "--seed", "7"])
    c2, o2 = call(it.main, ["sample", "big.csv", "--out", "s2.txt", "--seed", "7"])
    c3, o3 = call(it.main, ["sample", "big.csv", "--out", "s3.txt", "--seed", "8"])
    ids = lambda name: [x for x in files.get(name, "").splitlines() if x and not x.startswith("#")]
    case("items/sample: every Medium and Low item, plus at least 10 High",
         c1 == 0 and {"M1", "L1"} <= set(ids("s1.txt")) and len(ids("s1.txt")) == 12, (o1, files.get("s1.txt")))
    case("items/sample: the same seed repeats the draw, another seed changes it",
         ids("s1.txt") == ids("s2.txt") and ids("s1.txt") != ids("s3.txt") and "# seed: 7" in files.get("s1.txt", ""), files.get("s1.txt"))
    call(it.main, ["sample", "big.csv", "--out", "s4.txt", "--all"])
    case("items/sample: --all takes every item", len(ids("s4.txt")) == 42, files.get("s4.txt"))
    case("items/sample: the id file is readable as an --expected list", it.read_ids("s1.txt") == ids("s1.txt"), it.read_ids("s1.txt"))

    # compare
    files["chk.csv"] = "id,result\r\nA,12\r\nB,1000.0\r\nC,no\r\nD,No\r\nQ,1\r\n"
    files["smp.txt"] = "A\nB\nC\nD\nE\n"
    code, out = call(it.main, ["compare", "ans.csv", "chk.csv", "--fields", "reslt"])
    case("items/compare: a mistyped column name is an error, not 'all agree'",
         code == 1 and has(out, "ERROR", "'reslt'") and "agree" not in out.replace("disagree", ""), out)
    code, out = call(it.main, ["compare", "ans.csv", "chk.csv", "--fields", "result", "--expected", "smp.txt",
                               "--out", "dis.csv", "--referee-out", "ref.csv", "--seed", "3"])
    case("items/compare: numbers match as numbers, a real difference is found",
         has(out, "DISAGREE C [result]", "3 agree", "1 item(s) disagree") and "DISAGREE A" not in out
         and "DISAGREE B" not in out and "DISAGREE D" not in out, out)
    case("items/compare: an item no checker returned is listed, and the run fails",
         code == 1 and has(out, "NOT CHECKED E", "NOT IN ANSWERS Q", "PROBLEMS"), out)
    case("items/compare: counts per confidence level are printed", has(out, "by confidence of the answer", "Medium 1 checked, 1 disagree"), out)
    ref, key = files.get("ref.csv", ""), files.get("ref-key.csv", "")
    case("items/compare: the referee file hides whose answer is whose; the key is separate",
         ref.startswith("id,field,A,B") and "answer" not in ref and "check" not in ref and has(ref, "C,result") and has(key, "A_is", "B_is"), (ref, key))
    files["chk2.csv"] = "id,result\r\nE,Blue \r\n"
    code, out = call(it.main, ["compare", "ans.csv", "chk.csv", "chk2.csv", "--fields", "result"])
    case("items/compare: several checker files at once", has(out, "5 agree") or has(out, "4 agree"), out)

    case("items: number matching ($ % , ignored; Unicode minus; nan is text)",
         it.norm("$1,000") == it.norm("1000.0") and it.norm("12%") == it.norm("12") and it.norm("−5") == it.norm("-5")
         and it.norm("nan") == it.norm("NaN") and it.norm("nan")[0] == "text" and it.norm("1.5") != it.norm("1.50001"), it.norm("nan"))

    files["old.csv"] = "id,result,changed_in_round\r\nA,1,1\r\nB,2,1\r\nC,3,1\r\n"
    files["new.csv"] = "id,result,changed_in_round\r\nA,1,2\r\nB,9,2\r\nD,4,2\r\n"
    code, out = call(it.main, ["diff", "old.csv", "new.csv"])
    case("items/diff: added, removed and changed items", code == 0 and has(out, "ADDED   D", "REMOVED C", "CHANGED B: result") and "CHANGED A" not in out, out)

    files["report.md"] = ("## 2.1 Market\n\nIn 2025 the market reached €412m, up 12.5% (see https://example.com/2031/77, read 2026-03-15).\n\n"
                          "1. Margin fell −5%.\n\n| Sites | Share |\n|---|---|\n| 1,250 | 33% |\n\nUnsourced: 777 staff.\n")
    files["claims.csv"] = ("id,claim,location,source,quote,confidence\r\n"
                           "c1,The market reached 412m,p1,ar.pdf p.31,revenues of 412 million,High\r\n"
                           "c2,Up 12.5%; margin down 5%,p1,ar.pdf,12.5 per cent,High\r\n"
                           "c3,1250 sites and a 33% share,p1,x,\"1,250 sites, 33%\",High\r\n"
                           "c4,An old row about 9999 units,p9,x,\"9,999\",Low\r\n")
    code, out = call(it.main, ["numbers", "report.md", "claims.csv", "--out", "missing.csv"])
    case("items/numbers: a number with no row in the list is reported",
         code == 1 and has(out, "NOT IN THE LIST 777", "1 NOT in the list") and out.count("NOT IN THE LIST") == 1
         and "777" in files.get("missing.csv", ""), out)
    case("items/numbers: a row whose number is not in the deliverable is noted", "c4" in out and "out of date" in out, out)
    files["report2.md"] = files["report.md"].replace("Unsourced: 777 staff.\n", "")
    code, out = call(it.main, ["numbers", "report2.md", "claims.csv"])
    case("items/numbers: years, dates, link addresses and section numbers are not counted; 1,250 = 1250; -5% = 5%",
         code == 0 and "OK: every counted number" in out, out)
    code, out = call(it.main, ["numbers", "report2.md", "claims.csv", "--years"])
    case("items/numbers: --years also counts years", code == 1 and "NOT IN THE LIST 2025" in out, out)
    code, out = call(it.main, ["numbers", "report2.md", "claims.csv", "--columns", "nope"])
    case("items/numbers: a mistyped column name is an error", code == 1 and "ERROR" in out and "Traceback" not in out, out)

    # ---- work a helper could not finish (PROTOCOL §13): never an answer, never "nothing found"
    files["nf.csv"] = ("id,result,evidence,confidence\r\n"
                       "alpha,yes,page 1,High\r\n"
                       "beta,,ran out of searches after the annual report,Not finished\r\n"
                       "gamma,,,not finished\r\n"
                       "delta,none found,Not fully searched: annual report read; press search not done,Medium\r\n")
    code, out = call(it.main, ["check", "nf.csv"])
    case("items/check: 'Not finished' rows are named and the check fails; their blank cells are not listed one by one",
         code == 1 and has(out, "2 item(s) NOT FINISHED: beta, gamma", "Not finished 2")
         and "not High/Medium/Low" not in out and "blank" not in out, out)
    case("items/check: rows kept as 'Not fully searched' are counted", "not fully searched (kept): 1" in out, out)
    files["nf2.csv"] = "id,result,evidence,confidence\r\nalpha,none found,Not fully searched: only the summary page,High\r\n"
    code, out = call(it.main, ["check", "nf2.csv"])
    case("items/check: a 'Not fully searched' row cannot be High", code == 1 and "Medium at most" in out, out)
    code, out = call(it.main, ["list", "nf.csv", "--confidence", "Not finished"])
    case("items/list: the unfinished ids can be listed for the second pass", code == 0 and out.split() == ["beta", "gamma"], out)
    code, out = call(it.main, ["sample", "nf.csv", "--out", "s5.txt", "--seed", "1"])
    case("items/sample: warns when unfinished rows are still in the list", has(out, "WARNING", "Not finished"), out)
    files["gap.csv"] = "id,result,evidence,confidence\r\nalpha,none found,searched the filings and the press,High\r\nbeta,12,page 2,High\r\n"
    files["gapchk.csv"] = ("id,result,evidence,confidence\r\nalpha,none found,ran out of searches,Not finished\r\n"
                           "beta,12,page 2,High\r\n")
    code, out = call(it.main, ["compare", "gap.csv", "gapchk.csv", "--fields", "result"])
    case("items/compare: a checker's 'Not finished' row is NOT CHECKED, never an agreement",
         code == 1 and has(out, "NOT CHECKED alpha", "1 agree", "PROBLEMS") and "2 agree" not in out, out)
    files["gapchk2.csv"] = "id,result\r\nalpha,Not finished\r\nbeta,12\r\n"
    files["gapsmp.txt"] = "alpha\nbeta\n"
    code, out = call(it.main, ["compare", "gap.csv", "gapchk2.csv", "--fields", "result", "--expected", "gapsmp.txt"])
    case("items/compare: 'Not finished' written in the result field counts the same, and is listed once",
         code == 1 and out.count("NOT CHECKED alpha") == 1 and "DISAGREE" not in out and "1 NOT CHECKED" in out, out)

    # ---- the per-batch report: does a batch thin out toward its end?
    head = "id,result,evidence,confidence\r\n"
    full = "quoted from the annual report on page %d in the section on revenue by region"
    files["bt1.csv"] = head + "".join("e%02d,x,%s,High\r\n" % (i, full % i) for i in range(10))
    files["bt2.csv"] = (head + "".join("t%02d,x,%s,High\r\n" % (i, full % i) for i in range(5))
                        + "".join("t%02d,x,see p%d,Medium\r\n" % (i, i) for i in range(5, 9))
                        + "t09,,ran out of searches,Not finished\r\n")
    # each helper's own closing line sits in <batch>-notes.md; the tests keep those in the same in-memory store
    it.try_read = lambda path: ((files[path] if isinstance(files[path], bytes) else files[path].encode("utf-8"))
                                if path in files else None)
    files["bt1-notes.md"] = "All sources were readable.\nEnded: done 10, not finished 0, hit a limit: no, searches 4, pages 12\n"
    files["bt2-notes.md"] = "Ended: done 9, not finished 1, hit a limit: yes, searches 8, pages ?\n"
    files["bt3-notes.md"] = "Ended: done 7, not finished 3, hit a limit: yes, searches ?, pages ?\n"
    files["btc-notes.md"] = "**Ended:** done 10 · not finished 0 · hit a limit: no\n"
    code, out = call(it.main, ["batches", "bt1.csv", "bt2.csv"])
    line = lambda name: next((ln for ln in out.splitlines() if name in ln), "")
    case("items/batches: an even batch gets no mark, a batch that thins toward its end is marked CHECK",
         code == 1 and "CHECK" not in line("bt1.csv") and "CHECK" in line("bt2.csv")
         and has(line("bt1.csv"), "10 rows", "not High 0") and "WARNING" not in out, out)
    case("items/batches: unfinished rows are counted per batch and in the summary",
         "Not finished 1" in line("bt2.csv") and "Not finished 0" in line("bt1.csv") and has(out, "summary: 2 batch(es)", "1 Not finished"), out)
    files["bt3.csv"] = head + "".join("u%02d,x,%s,%s\r\n" % (i, full % i, "Not finished" if i > 6 else "High") for i in range(10))
    code, out = call(it.main, ["batches", "bt3.csv"])
    case("items/batches: more than 1 in 5 rows unfinished says the batches are too big", code == 1 and "1 in 5" in out, out)
    files["btc.csv"] = ("id,claim,location,source,quote,confidence\r\n"
                        + "".join("c%02d,claim,p1,ar.pdf,%s,High\r\n" % (i, full % i) for i in range(5))
                        + "".join("c%02d,claim,p1,ar.pdf,ok,High\r\n" % i for i in range(5, 10)))
    code, out = call(it.main, ["batches", "btc.csv"])
    case("items/batches: a claims list is read by its quote column", code == 1 and "CHECK" in out and "evidence length" in out, out)
    code, out = call(it.main, ["batches", "bt1.csv"])
    case("items/batches: a clean run says so and exits 0", code == 0 and "CHECK" not in out, out)

    # ---- the helper's closing line ("Ended: ...") is read and cross-checked against the rows it saved
    code, out = call(it.main, ["batches", "bt1.csv", "bt2.csv"])
    case("items/batches: the helper's closing line is shown, and the searches used are added up",
         has(line("bt1.csv"), "ended:", "searches 4") and has(line("bt2.csv"), "limit yes") and "searches used 12 for 20 rows" in out, out)
    even = head + "".join("%s%02d,x,%s,High\r\n" % ("%s", i, full % i) for i in range(10))
    files["bt4.csv"] = even % (("n",) * 10)
    code, out = call(it.main, ["batches", "bt4.csv"])
    case("items/batches: a batch whose helper did not say how it ended is marked CHECK",
         code == 1 and has(out, "CHECK", "did not say how it ended", "bt4-notes.md"), out)
    files["bt5.csv"] = even % (("s",) * 10)
    files["bt5-notes.md"] = "Ended: done 10, not finished 0, hit a limit: yes, searches 9, pages 3\n"
    code, out = call(it.main, ["batches", "bt5.csv"])
    case("items/batches: a helper that says it hit a limit but marked no row 'Not finished' is marked CHECK",
         code == 1 and has(out, "CHECK", "hit a limit", "no row is marked Not finished"), out)
    files["bt6.csv"] = even % (("m",) * 10)
    files["bt6-notes.md"] = "Ended: done 6, not finished 2, hit a limit: no, searches 2, pages 1\n"
    code, out = call(it.main, ["batches", "bt6.csv"])
    case("items/batches: a closing line whose counts do not match the saved rows is marked CHECK",
         code == 1 and has(out, "CHECK", "handled 8 row(s), the file has 10", "2 row(s) not finished, the file marks 0"), out)
    files["bt7.csv"] = even % (("w",) * 10)
    files["bt7-notes.md"] = "Ended: all good\n"
    code, out = call(it.main, ["batches", "bt7.csv"])
    case("items/batches: a closing line without numbers is marked CHECK, with the expected wording",
         code == 1 and has(out, "CHECK", "could not be read", "Ended: done N"), out)

    # ---- with 4 or more batches, "thinner toward the end" is judged against the other batches: when the later
    #      rows are harder in EVERY batch (the same fields in the same order), that is the work, not the helper
    short = "see page %d"
    for k in range(1, 7):
        worse = k == 6
        files["fl%d.csv" % k] = (head + "".join("f%d-%02d,x,%s,High\r\n" % (k, i, full % i) for i in range(5))
                                 + "".join("f%d-%02d,x,%s,%s\r\n" % (k, i, full % i, "Medium" if (worse or i > 7) else "High")
                                           for i in range(5, 10)))
        files["fl%d-notes.md" % k] = "Ended: done 10, not finished 0, hit a limit: no, searches 3, pages 2\n"
        files["fe%d.csv" % k] = (head + "".join("g%d-%02d,x,%s,High\r\n" % (k, i, full % i) for i in range(5))
                                 + "".join("g%d-%02d,x,%s,High\r\n" % (k, i, "p1" if worse else (full % i)[:38]) for i in range(5, 10)))
        files["fe%d-notes.md" % k] = "Ended: done 10, not finished 0, hit a limit: no, searches 3, pages 2\n"
    code, out = call(it.main, ["batches", "fl1.csv"])
    case("items/batches: with fewer than 4 batches, a batch is judged on its own (as before)", code == 1 and "CHECK" in out, out)
    code, out = call(it.main, ["batches"] + ["fl%d.csv" % k for k in range(1, 6)])
    case("items/batches: later rows that are harder in every batch are not marked", code == 0 and "CHECK" not in out, out)
    code, out = call(it.main, ["batches"] + ["fl%d.csv" % k for k in range(1, 7)])
    case("items/batches: a batch that drops much more than the other batches is the only one marked",
         code == 1 and out.count("CHECK") == 1 and "CHECK" in line("fl6.csv") and "the other batches" in line("fl6.csv"), out)
    code, out = call(it.main, ["batches"] + ["fe%d.csv" % k for k in range(1, 7)])
    case("items/batches: evidence that is shorter at the end of every batch is not marked; a much shorter one is",
         code == 1 and out.count("CHECK") == 1 and "CHECK" in line("fe6.csv"), out)

    # ---- the blind-check sample is aimed first at the rows most likely to hide unfinished work
    for name in "abcd":
        files["sb-%s.csv" % name] = even % ((name,) * 10)
        files["sb-%s-notes.md" % name] = "Ended: done 10, not finished 0, hit a limit: %s, searches 5, pages 2\n" % (
            "yes" if name == "c" else "no")
    files["sball.csv"] = head + "".join(files["sb-%s.csv" % n][len(head):] for n in "abcd") + "zz,x,p,Medium\r\n"
    sb = ["--batches", "sb-a.csv", "sb-b.csv", "sb-c.csv", "sb-d.csv"]
    risky = {"c%02d" % i for i in range(5, 10)}
    late = lambda picked: sum(1 for x in picked if x != "zz" and int(x[1:]) >= 5)
    draws = []
    for seed in ("1", "2", "3", "4", "5", "6"):
        code, out = call(it.main, ["sample", "sball.csv", "--out", "sb.txt", "--seed", seed] + sb)
        draws.append((code, ids("sb.txt")))
    case("items/sample --batches: the later rows of a batch that hit a limit are drawn first, the sample stays the same size",
         all(c == 0 and risky <= set(d) and len(d) == 11 and "zz" in d for c, d in draws), draws)
    case("items/sample --batches: the sample file records how the draw was aimed",
         has(files.get("sb.txt", ""), "# rule:", "drawn first", "sb-a.csv"), files.get("sb.txt"))
    call(it.main, ["sample", "sball.csv", "--out", "sb2.txt", "--seed", "6"] + sb)
    case("items/sample --batches: the same seed repeats the aimed draw", ids("sb2.txt") == ids("sb.txt"), (ids("sb.txt"), ids("sb2.txt")))
    files["sb-c-notes.md"] = "Ended: done 10, not finished 0, hit a limit: no, searches 5, pages 2\n"
    draws = []
    for seed in ("1", "2", "3", "4", "5", "6"):
        code, out = call(it.main, ["sample", "sball.csv", "--out", "sb3.txt", "--seed", seed] + sb)
        draws.append(ids("sb3.txt"))
    case("items/sample --batches: with no batch marked, half the High sample still comes from the later rows of batches",
         all(late(d) >= 5 and len(d) == 11 for d in draws) and len({tuple(d) for d in draws}) > 1, draws)
    for name in "cd":
        files["sb-%s-notes.md" % name] = "Ended: done 10, not finished 0, hit a limit: yes, searches 5, pages 2\n"
    code, out = call(it.main, ["sample", "sball.csv", "--out", "sb4.txt", "--seed", "3"] + sb)
    at_risk = {"%s%02d" % (n, i) for n in "cd" for i in range(5, 10)}
    case("items/sample --batches: when more rows are at risk than the aimed half holds, it says how many are left out",
         code == 0 and len(at_risk & set(ids("sb4.txt"))) >= 5 and has(out, "5 more", "not in this sample"), (out, ids("sb4.txt")))
    c1, o1 = call(it.main, ["sample", "sball.csv", "--out", "sb5.txt", "--seed", "7"])
    c2, o2 = call(it.main, ["sample", "big.csv", "--out", "sb6.txt", "--seed", "7"])
    case("items/sample: without --batches the draw is the plain random one, unchanged",
         c1 == 0 and "drawn first" not in files.get("sb5.txt", "") and ids("sb6.txt") == ids("s1.txt"), (o1, files.get("sb5.txt")))

    # ---- fingerprint of the shared rules (the method sheet and the Worker's scripts)
    store = {"w/method.md": b"Rule 1: revenue is the group figure.\n", "w/scripts/calc.py": b"print(1)\n"}
    listing = {"w/scripts": ["calc.py"]}
    it.try_read = lambda path: store.get(path.replace("\\", "/"))
    it.list_files = lambda folder: sorted(listing.get(folder.replace("\\", "/").rstrip("/"), []))
    rules = ["rules", "--method", "w/method.md", "--scripts", "w/scripts"]
    code, out = call(it.main, rules + ["--out", "r1.txt"])
    case("items/rules: the fingerprint of the method sheet and the scripts is saved",
         code == 0 and has(files.get("r1.txt", ""), "  method.md", "  scripts/calc.py"), (out, files.get("r1.txt")))
    code, out = call(it.main, rules + ["--out", "r2.txt", "--against", "r1.txt"])
    case("items/rules: nothing changed since the last review", code == 0 and "no change" in out, out)
    store["w/method.md"] = b"Rule 1: revenue is the chemicals segment figure.\n"
    store["w/scripts/new.py"] = b"print(2)\n"
    del store["w/scripts/calc.py"]
    listing["w/scripts"] = ["new.py"]
    code, out = call(it.main, rules + ["--out", "r3.txt", "--against", "r1.txt"])
    case("items/rules: a changed method sheet and added or removed scripts are listed, and the run fails",
         code == 1 and has(out, "CHANGED method.md", "ADDED   scripts/new.py", "REMOVED scripts/calc.py", "counts as changed"), out)
    del store["w/method.md"]
    code, out = call(it.main, rules + ["--out", "r4.txt"])
    case("items/rules: a missing method sheet is a problem", code == 1 and "no method sheet" in out, out)


# ================================================================ the open-items lister
CHAT = """# REVIEW CHAT

## Round 1 (Reviewer)

### R1.1 [Must fix] Wrong total
**Reviewer (Codex):** the total is wrong.
**Status:** FIXED

> **Worker (Claude Code), 2026-01-05: AGREE.** Corrected. → FIXED

### R1.2 [Suggestion] Typo
**Status:** RESOLVED

#### R1.3 [Must fix] Wrong heading level
**Status:** OPEN

**R1.4 [Must fix] Written in bold**
**Status:** OPEN

### R1.5 [Suggestion] Odd status
**Status:** DONE

### R1.5 [Suggestion] Same number again
- Status: open

```
### R9.9 [Must fix] Only an example inside a code block
**Status:** OPEN
```
"""

CLEAN_CHAT = """# REVIEW CHAT

### R1.1 [Must fix] Wrong total
**Status:** RESOLVED

### R1.2 [Suggestion] Typo
**Status:** FIXED

### H1.1 Decision by the human
**Status:** APPLIED
"""


def test_open_items(oi):
    res = oi.parse(CHAT.splitlines())
    ids = [i.get("id") for i in res["items"]]
    probs = " | ".join(res["problems"])
    case("open_items: an example inside a code block is ignored", "R9.9" not in ids and "R9.9" not in probs, (ids, probs))
    case("open_items: items written with the wrong heading are flagged", has(probs, "R1.3", "R1.4"), probs)
    case("open_items: an unknown status and a duplicate number are flagged", has(probs, "status 'DONE' is not one of", "R1.5 is used 2 times"), probs)
    case("open_items: a status line written loosely ('- Status: open') is read and flagged",
         res["items"][-1]["status"] == "OPEN" and "write the status line exactly" in probs, (res["items"][-1], probs))
    block, by_hand = oi.gate(res["items"])
    case("open_items: stage gate is BLOCKED while a Must fix is only FIXED", any("R1.1" in b and "FIXED" in b for b in block), block)
    res = oi.parse(CLEAN_CHAT.splitlines())
    block, by_hand = oi.gate(res["items"])
    c = oi.counts(res["items"])
    case("open_items: a clean chat gives the right counts and a CLEAR gate",
         not res["problems"] and c == {"OPEN": 0, "DISPUTED": 0, "FIXED": 1, "ESCALATED": 0} and not block and not by_hand,
         (res["problems"], c, block))


# ================================================================ the status tool
BOARD = """# STATUS

| Field | Value |
|---|---|
| **Whose turn** | REVIEWER |
| **Turn state** | READY |
| **Roles** | Worker = Claude Code · Reviewer = Codex |
| **Brief approved by human** | yes, 2026-01-05 09:00 |
| **Work mode** | COLLAB (message shown 2026-01-05 09:00) |
| **Auto-relay** | ON |
| **Relay started** | 2026-01-05 22:00 |
| **Max run time** | 6 hours |
| **Round** | 2 · Checkpoint 1 · fix round 1 of 3 |
| **Stage** | Fix round |
| **What to do next** | Reviewer: re-check the changed items. |
| **Open items** | OPEN 0 · DISPUTED 0 · FIXED 1 · ESCALATED 0 |
| **Last updated** | 2026-01-05 23:50 |
| **Message for the human** | — |
"""


def test_status(st):
    T = lambda s: datetime.datetime.strptime(s, "%Y-%m-%d %H:%M")
    probs, notes = st.check(BOARD, CLEAN_CHAT.splitlines(), T("2026-01-05 23:52"))
    case("status/check: a correct board passes", not probs, probs)
    probs, _ = st.check(BOARD.replace("FIXED 1", "FIXED 0"), CLEAN_CHAT.splitlines(), T("2026-01-05 23:52"))
    case("status/check: open-item counts that differ from the chat are reported", len(probs) == 1 and "REVIEW_CHAT" in probs[0], probs)
    broken = BOARD.replace("| **Whose turn** | REVIEWER |", "| **Whose turn** | Reviewer's turn |").replace("2026-01-05 23:50", "yesterday evening")
    broken = "\n".join(ln for ln in broken.splitlines() if "Max run time" not in ln)
    probs, _ = st.check(broken, None, T("2026-01-05 23:52"))
    case("status/check: a wrong value, an unreadable time and a missing field are reported",
         len(probs) == 3 and has(" ".join(probs), "Whose turn", "Last updated", "Max run time"), probs)
    probs, _ = st.check(BOARD.replace("23:50", "23:59"), None, T("2026-01-05 23:40"))
    case("status/check: a time in the future is reported", any("future" in p for p in probs), probs)
    probs, _ = st.check(BOARD, CLEAN_CHAT.splitlines(), T("2026-01-05 23:52"), method_ok=False)
    case("status/check: a missing method sheet after the Worker's first handover is a problem",
         len(probs) == 1 and "method sheet" in probs[0], probs)
    probs, _ = st.check(BOARD, CLEAN_CHAT.splitlines(), T("2026-01-05 23:52"), method_ok=True)
    kickoff = BOARD.replace("yes, 2026-01-05 09:00", "no")
    first_turn = BOARD.replace("| REVIEWER |", "| WORKER |").replace("2 · Checkpoint 1 · fix round 1 of 3", "0 (kickoff)")
    early = [st.check(b, CLEAN_CHAT.splitlines(), T("2026-01-05 23:52"), method_ok=False)[0] for b in (kickoff, first_turn)]
    case("status/check: the method sheet is not asked for when it is there, during kickoff, or in the Worker's first turn",
         not probs and not any("method sheet" in p for ps in early for p in ps), (probs, early))

    # the work-mode message (KICKOFF.md Step 6) can't be skipped silently
    unchosen = BOARD.replace("COLLAB (message shown 2026-01-05 09:00)", "not chosen yet")
    probs, _ = st.check(unchosen, CLEAN_CHAT.splitlines(), T("2026-01-05 23:52"))
    case("status/check: an approved brief whose work-mode message was never shown is a problem that repeats the message",
         len(probs) == 1 and has(probs[0], "work-mode message", "WHOLE reply", "start auto-relay", "worker only"), probs)
    filled = probs[0] if probs else ""
    case("status/check: the repeated message has the real app names from Roles, for both roles",
         has(filled, "If you are Claude Code (the Worker)", "- Claude Code (Worker): on, starting in a few minutes.",
             "- Codex (Reviewer): type **start auto-relay** there", "If you are Codex (the Reviewer)",
             "- Codex (Reviewer): on, checking each stage when Claude Code hands it over.",
             "To work without Codex (Reviewer), type **worker only** here.") and "{" not in filled and "app>" not in filled, filled)
    swapped = unchosen.replace("Worker = Claude Code · Reviewer = Codex", "Worker = Codex · Reviewer = Claude Code")
    probs, _ = st.check(swapped, CLEAN_CHAT.splitlines(), T("2026-01-05 23:52"))
    case("status/check: with Codex as the Worker, the names swap",
         probs and has(probs[0], "- Codex (Worker): on, starting in a few minutes.",
                       "To work without Claude Code (Reviewer), type **worker only** here."), probs)
    probs, _ = st.check(unchosen.replace("yes, 2026-01-05 09:00", "no"), CLEAN_CHAT.splitlines(), T("2026-01-05 23:52"))
    case("status/check: during kickoff, 'not chosen yet' is fine", not probs, probs)
    solo = BOARD.replace("COLLAB (message shown 2026-01-05 09:00)", "WORKER ONLY (human's choice, 2026-01-05 09:00)")
    probs, _ = st.check(solo, CLEAN_CHAT.splitlines(), T("2026-01-05 23:52"))
    case("status/check: worker only with the Reviewer's turn is a problem", len(probs) == 1 and "no Reviewer" in probs[0], probs)
    solo_ok = solo.replace("| REVIEWER |", "| WORKER |")
    probs, _ = st.check(solo_ok, CLEAN_CHAT.splitlines(), T("2026-01-05 23:52"))
    case("status/check: a worker-only board with the Worker's alarm on passes", not probs, probs)
    probs, _ = st.check(BOARD.replace("COLLAB (message shown 2026-01-05 09:00)", "collab"), CLEAN_CHAT.splitlines(), T("2026-01-05 23:52"))
    case("status/check: a work mode without its time is reported", len(probs) == 1 and "Work mode is" in probs[0], probs)
    kick = os.path.join(os.path.dirname(os.path.abspath(st.__file__)), "..", "KICKOFF.md")
    if os.path.exists(kick):
        text = open(kick, encoding="utf-8").read()
        step6 = text[text.find("## Step 6"):]
        norm = lambda s: " ".join(s.replace("<Worker app>", "{worker}").replace("<Reviewer app>", "{reviewer}").split())
        in_kickoff = [norm(l[1:]) for l in step6.splitlines() if l.startswith(">") and l[1:].strip()]
        in_script = [norm(l) for l in st.WORKER_MSG + st.REVIEWER_MSG]
        case("status/check: the message the check repeats is word for word the one in KICKOFF.md Step 6",
             in_kickoff == in_script, (in_kickoff, in_script))

    def verdict(board, me, now, **kw):
        code, v, _ = st.tick(board, me, T(now), **kw)
        return code, v

    code, v = verdict(unchosen, "claude", "2026-01-06 00:05")
    case("status/tick: an approved brief with no work mode chosen says don't take a turn", "WORK MODE NOT CHOSEN" in v, v)
    code, v = verdict(solo_ok, "codex", "2026-01-06 00:05")
    case("status/tick: worker only switches the Reviewer's alarm off", "WORKER ONLY" in v and "remove your alarm" in v, v)
    code, v = verdict(solo_ok, "claude", "2026-01-06 00:05")
    case("status/tick: worker only keeps the Worker going", "MY TURN, READY" in v, v)
    code, v = verdict(solo, "claude", "2026-01-06 00:45")
    case("status/tick: in worker only, a Worker that handed over to a Reviewer is told to take the turn back, not to wait",
         "HANDED TO A REVIEWER" in v and "never wait" in v and "PARTNER" not in v, v)

    code, v = verdict(BOARD, "codex", "2026-01-06 00:05")
    case("status/tick: my turn, ready (across midnight)", code == 0 and "MY TURN, READY" in v, v)
    code, v = verdict(BOARD, "claude", "2026-01-06 00:05")
    case("status/tick: not my turn", code == 0 and "NOT MY TURN" in v, v)
    code, v = verdict(BOARD, "claude", "2026-01-06 00:45")
    case("status/tick: the other app has not picked up its turn (55 min, across midnight)", "PARTNER NOT PICKING UP" in v and "55 min" in v, v)
    working = BOARD.replace("| READY |", "| IN PROGRESS: Reviewer (Codex) since 2026-01-05 23:50 |")
    code, v = verdict(working, "codex", "2026-01-06 00:05")
    case("status/tick: my own interrupted turn is resumed", "MY TURN, INTERRUPTED" in v, v)
    code, v = verdict(working, "claude", "2026-01-06 00:30")
    case("status/tick: the other app is working (40 min is normal)", "NOT MY TURN" in v, v)
    code, v = verdict(working, "claude", "2026-01-06 01:30")
    case("status/tick: the other app looks stuck (100 min without an update)", "PARTNER LOOKS STUCK" in v, v)
    code, v = verdict(BOARD, "codex", "2026-01-06 04:30")
    case("status/tick: max run time reached, the turn is not started", "MAX RUN TIME REACHED" in v and "do NOT start" in v, v)
    code, v = verdict(BOARD.replace("| ON |", "| PAUSED (by the human, 23:55) |"), "codex", "2026-01-06 00:05")
    case("status/tick: relay paused", "RELAY IS OFF" in v, v)
    code, v = verdict(BOARD.replace("| REVIEWER |", "| HUMAN: decision needed |"), "codex", "2026-01-06 00:05")
    case("status/tick: waiting for the human", "WAITING FOR THE HUMAN" in v, v)
    code, v = verdict(BOARD.replace("| REVIEWER |", "| the reviewer |"), "codex", "2026-01-06 00:05")
    case("status/tick: an unreadable board says CANNOT DECIDE", code == 2 and "CANNOT DECIDE" in v, v)
    code, v = verdict(BOARD.replace("Reviewer = Codex", "Reviewer = Claude Code"), "claude", "2026-01-06 00:05")
    case("status/tick: unclear roles say CANNOT DECIDE", code == 2 and "CANNOT DECIDE" in v, v)


# ================================================================ the Excel-copy tool
MD = """# Report

### Table 1: Codes

<table class="product-table">
<tr><th>Code</th><th>Long id</th><th>Note</th><th>Amount</th></tr>
<tr><td>00123</td><td>1234567890123456789</td><td>line one<br>line two</td><td>1234.5</td></tr>
<tr><td colspan="2">merged across two</td><td>after merge</td><td>-7</td></tr>
</table>

<table><tr><td>not a product table</td></tr></table>
"""


def test_md_to_xlsx(mx):
    sheets = [(mx.tab_name(title, set()), rows, merges) for title, rows, merges in mx.tables_with_titles(MD)]
    case("md_to_xlsx: one tab per product-table; other tables are counted", len(sheets) == 1 and mx.other_tables(MD) == 1, (len(sheets), mx.other_tables(MD)))
    buf = io.BytesIO()
    mx.write_xlsx(buf, sheets)
    try:
        import openpyxl
    except ImportError:
        skip("md_to_xlsx: reading the written workbook back", "library missing: openpyxl")
        return
    ws = openpyxl.load_workbook(io.BytesIO(buf.getvalue())).worksheets[0]
    case("md_to_xlsx: a code with leading zeros stays text", ws["A2"].value == "00123", repr(ws["A2"].value))
    case("md_to_xlsx: a 19-digit id is not rounded", ws["B2"].value == "1234567890123456789", repr(ws["B2"].value))
    case("md_to_xlsx: a line break becomes a space", ws["C2"].value == "line one line two", repr(ws["C2"].value))
    case("md_to_xlsx: plain numbers are numbers", ws["D2"].value == 1234.5 and ws["D3"].value == -7, (ws["D2"].value, ws["D3"].value))
    case("md_to_xlsx: a merged cell keeps the columns aligned",
         ws["A3"].value == "merged across two" and ws["C3"].value == "after merge" and "A3:B3" in [str(r) for r in ws.merged_cells.ranges],
         (ws["A3"].value, ws["C3"].value, [str(r) for r in ws.merged_cells.ranges]))


# ================================================================ the layout check
def make_layout_deck():
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.util import Inches, Pt
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[5])                      # slide 1: nothing wrong
    s.shapes.title.text = "A clean slide"
    tb = s.shapes.add_textbox(Inches(1), Inches(2), Inches(6), Inches(1))
    tb.text_frame.word_wrap = True
    tb.text_frame.text = "Short text that fits."
    box = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5), Inches(4), Inches(4), Inches(2))
    box.text_frame.text = ""
    s.shapes.add_textbox(Inches(5.2), Inches(4.2), Inches(3), Inches(0.5)).text_frame.text = "Label on a box"
    s = prs.slides.add_slide(prs.slide_layouts[1])                      # slide 2: box too small, text off the slide
    s.shapes.title.text = "Overflow"                                    # (its content placeholder stays empty)
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(4), Inches(3), Inches(1))
    r.text_frame.word_wrap = True
    r.text_frame.text = "This is far too much text for such a small box. " * 6
    tb = s.shapes.add_textbox(Inches(6), Inches(6), Inches(1), Inches(0.4))
    tb.text_frame.text = "An unwrapped line that keeps going well past the right-hand edge of the slide for sure"
    s = prs.slides.add_slide(prs.slide_layouts[6])                      # slide 3: overlap, leftover text, table, picture
    for top in (0.3, 0.5):
        tb = s.shapes.add_textbox(Inches(1), Inches(top), Inches(5), Inches(1))
        tb.text_frame.word_wrap = True
        tb.text_frame.text = "Two boxes of text placed almost on top of each other, which nobody could read."
    tb = s.shapes.add_textbox(Inches(6.5), Inches(0.3), Inches(3), Inches(0.5))
    tb.text_frame.word_wrap = True
    tb.text_frame.text = "Source: TBD"
    tb.text_frame.paragraphs[0].runs[0].font.size = Pt(7)
    t = s.shapes.add_table(8, 3, Inches(0.5), Inches(3.2), Inches(5), Inches(3.5)).table
    for r_ in range(8):
        for c in range(3):
            t.cell(r_, c).text = "A fairly long cell text that wraps over several lines in a narrow column"
    s.shapes.add_picture(png((400, 200), "navy"), Inches(7), Inches(4), Inches(2), Inches(2))
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def make_layout_docx(clean=False):
    import docx
    from docx.shared import Inches
    d = docx.Document()
    d.add_heading("Report", 1)
    d.add_paragraph("Revenue grew in every region.")
    if not clean:
        d.add_heading("Deep", 3)
        d.add_heading("", 2)
        d.add_paragraph("Revenue is XXX. See Error! Reference source not found. for details.")
        t = d.add_table(rows=1, cols=12)
        t.autofit = False
        for cell in t.rows[0].cells:
            cell.width = Inches(1)
        d.add_picture(png((900, 300), "green"), width=Inches(8))
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def make_layout_xlsx():
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Data"
    ws["A1"], ws["B1"] = "A long text label that will be cut off by its neighbour", "next"
    ws["A2"] = 1234567890123
    ws["A2"].number_format = "#,##0.00"
    ws["B2"], ws["C2"], ws["D2"] = datetime.date(2026, 3, 15), "=A2*2", 12
    wb.create_sheet("Empty")
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_layout(lc):
    def run(data, kind, name):
        r = lc.check(io.BytesIO(data), kind, name)
        text = "\n".join(r.lines)
        if SHOW:
            print("----- %s\n%s\n-----" % (name, text))
        return r, text

    try:
        deck = make_layout_deck()
    except ImportError as e:
        skip("layout: PowerPoint cases", "library missing: %s" % e.name)
    else:
        r, t = run(deck, "pptx", "deck.pptx")
        case("layout/PowerPoint: the file is read and a slide with nothing wrong gives no finding",
             not r.failed and "nothing found on slide(s): 1" in t, t)
        case("layout/PowerPoint: text too long for a filled box is a PROBLEM", "PROBLEM  text probably does not fit in its box" in t, t)
        case("layout/PowerPoint: text running off the slide is a PROBLEM", "PROBLEM  text probably runs off the right of the slide" in t, t)
        case("layout/PowerPoint: an empty placeholder is a PROBLEM", "PROBLEM  empty placeholder" in t, t)
        case("layout/PowerPoint: overlapping text is a PROBLEM", "probably overlap" in t and "Two boxes" in t, t)
        case("layout/PowerPoint: a label sitting on a box is not reported", "Label on a box" not in t, t)
        case("layout/PowerPoint: leftover text (TBD) is a PROBLEM", 'PROBLEM  leftover text "TBD"' in t, t)
        case("layout/PowerPoint: a table whose rows grow past the slide is a PROBLEM", "probably runs off the bottom of the slide" in t, t)
        case("layout/PowerPoint: very small text and a stretched picture are CHECK lines",
             has(t, "CHECK    text smaller than 10 pt: 7 pt", "CHECK    picture 'Picture") and "squashed sideways" in t, t)
        case("layout: the result line counts PROBLEM and CHECK", r.problems >= 6 and r.checks >= 2 and "PROBLEM" in r.result(), r.result())
    try:
        r, t = run(make_layout_docx(), "docx", "report.docx")
    except ImportError as e:
        skip("layout: Word cases", "library missing: %s" % e.name)
    else:
        case("layout/Word: a table and a picture wider than the text area are PROBLEMs",
             has(t, "PROBLEM  table 1", "PROBLEM  picture") and t.count("but the text area is") == 2, t)
        case("layout/Word: an empty heading, a broken cross-reference and leftover text are PROBLEMs",
             has(t, "PROBLEM  empty heading", "PROBLEM  broken cross-reference", 'PROBLEM  leftover text "XXX"'), t)
        case("layout/Word: a skipped heading level is a CHECK", "CHECK    heading level jumps from 1 to 3" in t, t)
        r, t = run(make_layout_docx(clean=True), "docx", "clean.docx")
        case("layout/Word: a clean document gives no finding", r.problems == 0 and r.checks == 0 and not r.failed, t)
    try:
        r, t = run(make_layout_xlsx(), "xlsx", "book.xlsx")
    except ImportError as e:
        skip("layout: Excel cases", "library missing: %s" % e.name)
    else:
        case("layout/Excel: a formula without a saved result is a PROBLEM", "1 formula(s) have no saved result (C2)" in t, t)
        case("layout/Excel: a number and a date too wide for their column are a PROBLEM",
             has(t, "will show as #####", "A2 (needs", "B2 (needs"), t)
        case("layout/Excel: cut-off text and an empty sheet are CHECK lines", has(t, "cut off by the cell to their right (A1)", "the sheet is empty"), t)
    r, t = run(b"this is not a deck", "pptx", "broken.pptx")
    case("layout: a file that cannot be opened is NOT CHECKED, never 'no problems'", r.failed and "NOT CHECKED" in r.result(), r.result())
    code, out = call(lc.main, ["no-such-file.pptx"])
    case("layout: a missing file gives exit code 2", code == 2 and "NOT FOUND" in out, out)


def main(argv=None):
    global SHOW
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Read-only self-test of the collab helper scripts.")
    ap.add_argument("--tools", default=os.path.join(here, "..", "project-template", "_collab", "tools"))
    ap.add_argument("--show", action="store_true", help="print what the reader made of each test document")
    a = ap.parse_args(argv)
    SHOW = a.show
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    tools = os.path.abspath(a.tools)
    if not os.path.isfile(os.path.join(tools, "office_to_text.py")):
        sys.exit("ERROR: no tools found in %s" % tools)
    sys.dont_write_bytecode = True
    sys.path.insert(0, tools)
    print("testing the tools in %s (in memory; nothing is written)" % tools)
    for name, test in (("office_to_text", test_reader), ("items_tool", test_items), ("open_items", test_open_items),
                       ("status_tool", test_status), ("md_to_xlsx", test_md_to_xlsx), ("layout_check", test_layout)):
        try:
            mod = __import__(name)
        except ImportError as e:
            if e.name in (name, None):
                case("%s: the script loads" % name, False, e)
            else:
                skip("%s: all cases" % name, "library missing: %s" % e.name)
            continue
        except Exception as e:  # a syntax error or similar in the tool itself
            case("%s: the script loads" % name, False, repr(e))
            continue
        try:
            test(mod)
        except Exception as e:  # a crash inside a tool is a failure of the test, with its place
            import traceback
            case("%s: ran without crashing" % name, False, traceback.format_exc()[-900:])
    print("\nRESULT: %d passed · %d failed · %d skipped" % (RESULTS["PASS"], RESULTS["FAIL"], RESULTS["SKIP"]))
    if RESULTS["SKIP"]:
        print("Skipped cases need a library that is not in this Python. Tell the human; never install it.")
    return 1 if RESULTS["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
