"""test_tools.py: self-test of the five helper scripts in project-template/_collab/tools. READ-ONLY.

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

    def verdict(board, me, now, **kw):
        code, v, _ = st.tick(board, me, T(now), **kw)
        return code, v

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
                       ("status_tool", test_status), ("md_to_xlsx", test_md_to_xlsx)):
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
