"""office_to_text.py: read Office, PDF and legacy files as plain text, READ-ONLY and with no network.

This is the vetted way to read documents on a locked-down computer. Don't write your own extractor, and never
compile one (that is what security tools flag). Generalised from a text-cache script tested on Windows 11.

Run with the approved Python (see the machine profile), always with -B:
    python -B office_to_text.py <file>                      -> prints the text
    python -B office_to_text.py <file or folder> ... --out <folder>
                                                            -> writes one <name>.txt per file, mirroring subfolders
    add --full                                              -> Excel: EVERY row and full cell values (no cut-offs)
    add --sheet "<name>" (may be repeated)                  -> Excel: only that sheet (the output says PARTIAL)
    add --pictures <folder>                                 -> also save a viewable PNG of every picture inside
                                                               the files, and of PDF pages that are scans or
                                                               carry pictures, so that you can LOOK at them
    add --pages "1-5,9" or --pages all (with --pictures)    -> PDF: save these pages as PNG

THE RULE THIS TOOL FOLLOWS: every part of a file is either read, or named in a line that starts with "!!!" at
the top of the output. Nothing is skipped silently. Read those lines first:
  !!! NOT READ  : content that is NOT in the text below (pictures, embedded files, a scanned PDF page ...).
                  "It isn't in the text" is then no evidence that it isn't in the file.
  !!! PARTIAL   : the text below is incomplete or approximate (one sheet only, an old format, tracked changes).
  !!! TRUNCATED : Excel summary mode cut rows or cells. Re-run with --full before checking any value.

Two modes for Excel (Word, PowerPoint, PDF and the rest are always read in full):
  default (summary) : good for "what is this file?"; long sheets and long cells are cut off (TRUNCATED).
  --full            : use it whenever numbers or values must be checked against the source.

Per format:
  Excel .xlsx/.xlsm : sheet by sheet: name, state, used range, non-empty cell and row counts, then the rows with
                      cell refs and values (formulas as =F -> value; formulas without a saved result and
                      error values such as #REF! are named in a PARTIAL line). A stored number is followed by what the
                      cell shows when that differs: 46096 [date 2026-03-15], 0.125 [12.5%], and
                      [format: ...] for numbers shown in thousands or millions. Hidden rows and columns are
                      marked. Cell notes and comments, text boxes, charts (series and values) and link addresses
                      (as <L1>, listed at the end) are included. Default: the first 30 non-empty rows, cells cut
                      at 100 characters, then up to 150 further distinct text values. --full: every row, whole.
  Excel .xls        : same layout, from a pure-Python BIFF8 reader. Dates and percentages appear as stored
                      numbers; notes, links, charts and hidden rows are not shown (PARTIAL).
  Word .docx/.dotx  : body in document order, headings marked [H1]..[Title], tables as | cell | cell |, then
                      headers, footers, footnotes, endnotes and comments. Tracked changes are shown as
                      [deleted: ...] and [inserted: ...]. Link addresses follow the linked text as <address>.
                      Charts (series and values), SmartArt text and [picture: description] are shown where they
                      sit. [#] marks a paragraph whose automatic number (1., 2.3, (a)) is NOT in the text.
  PowerPoint .pptx  : slides in presentation order, shape by shape: text, tables as | cell | cell | (empty
                      cells kept), charts (series and values), SmartArt text, [picture: description], link
                      addresses, comments, then the speaker notes. Hidden slides are marked.
  PDF               : pdftotext -layout, with an "=== PAGE n" line before each page; pages without a text layer
                      are marked. If pdftotext is missing or fails, the bundled pypdf is used and the output
                      says so.
  Visio .vsdx       : text of every page.
  Email .eml/.msg   : sender, recipients, date, subject and the body text; attachments are named as NOT READ.
  .doc -> antiword; .txt/.csv/.md ... -> as text (UTF-8, UTF-16 or Windows-1252);
  .odt/.ods/.odp -> text only (PARTIAL); .xlsb -> NOT READ;
  .ppt/.rtf and anything else -> a rough scan for readable text (PARTIAL).
  Pictures          : shown in place as [picture <name>: <description>]. Their content is never in the text.
                      --pictures saves them as <file>.<name>.png (re-encoded copies, never raw embedded files).
  All OOXML: docProps/core.xml first.

Safety: source files are opened read-only (zipfile / open(..., "rb")); the XML parser has network access and
entity resolution switched off; the only external programs are the installed antiword and pdftotext. The
only files this tool writes are the .txt files of --out and the .png files of --pictures.
"""
import argparse
import datetime
import io
import os
import posixpath
import re
import shutil
import struct
import subprocess
import sys
import zipfile

from lxml import etree

MAX_ROWS, MAX_CELL, MAX_EXTRA = 30, 100, 150
MAX_LINKS, MAX_POINTS = 50, 30   # summary mode only: link list, and points per chart series
FULL = False          # set by --full: no row limit and no cell cut-off
SHEETS = None         # set by --sheet: lower-case names of the only sheets to read
CUT = {"files": 0, "flagged": 0}   # files cut off in summary mode; files with a NOT READ / PARTIAL line
NOTES = {"not_read": [], "partial": []}   # what the file being read contains that is not (fully) in the text
READ = set()          # parts of the current Office file that were read (charts, embedded chart data ...)
LAST = {"why": ""}    # why the last external program gave nothing

PARSER = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True, recover=True)
IMAGES = {"png", "jpg", "jpeg", "gif", "bmp", "tif", "tiff", "emf", "wmf", "svg", "wdp", "jxr", "ico"}
# --pictures: the folder for viewable copies, the PDF pages asked for, and what happened for the current file
PICS = {"dir": None, "pages": None, "name": "", "saved": [], "failed": [], "small": 0}
MAX_PAGE_IMAGES = 150


def not_read(msg):
    if msg not in NOTES["not_read"]:
        NOTES["not_read"].append(msg)


def partial(msg):
    if msg not in NOTES["partial"]:
        NOTES["partial"].append(msg)


def ln(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def xml(z, name):
    try:
        return etree.fromstring(z.read(name), PARSER)
    except KeyError:
        return None


def resolve(base, target):
    if target.startswith("/"):
        return target[1:]
    return posixpath.normpath(posixpath.join(base, target))


def rid(el, name="id"):
    """The value of a relationship attribute such as r:id, r:embed or r:dm."""
    return next((v for k, v in el.attrib.items() if k.startswith("{") and ln(k) == name), None)


def attr(el, name):
    """An attribute by its local name, whatever its namespace (w:val, w:id ...)."""
    return next((v for k, v in el.attrib.items() if ln(k) == name), None)


def rels_of(z, part):
    """Relationships of one part: id -> (target, type, is_external). Internal targets are resolved to part names."""
    d = xml(z, posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels"))
    out = {}
    if d is not None:
        for r in d:
            if not isinstance(r.tag, str):
                continue
            tgt, ext = r.get("Target", ""), r.get("TargetMode") == "External"
            out[r.get("Id")] = (tgt if ext else resolve(posixpath.dirname(part), tgt), r.get("Type", ""), ext)
    return out


def clean(v):
    v = str(v).replace("\r", " ").replace("\n", " / ").replace("\t", " ")
    return v if FULL or len(v) <= MAX_CELL else v[:MAX_CELL] + "..."


def col_name(c):
    s, c = "", c + 1
    while c > 0:
        c, m = divmod(c - 1, 26)
        s = chr(65 + m) + s
    return s


def parse_ref(r):
    m = re.match(r"([A-Za-z]+)(\d+)", r)
    col = 0
    for ch in m.group(1).upper():
        col = col * 26 + ord(ch) - 64
    return int(m.group(2)) - 1, col - 1


def num(v):
    if isinstance(v, float) and v.is_integer() and abs(v) < 1e15:
        return str(int(v))
    return repr(v)


# ---------------------------------------------------------------- number formats (what a cell shows)
DATE_IDS = set([14, 15, 16, 17, 22] + list(range(27, 37)) + list(range(50, 59)))
TIME_IDS = {18, 19, 20, 21, 45, 46, 47}


def fmt_unit(code):
    """The literal text of a number format (a currency sign or a unit such as "M", "bps"), or ""."""
    parts = re.findall(r'"([^"]*)"', code) + re.findall(r"\[\$([^\]-]*)", code) + re.findall(r"\\(.)", code)
    parts += re.findall(r"[$€£¥]", re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", code))
    seen = []
    for p in (p.strip() for p in parts):
        if p and p not in seen:
            seen.append(p)
    text = " ".join(seen)
    return text if re.search(r"[A-Za-z$%]|[^\x00-\x7f]", text) else ""


def fmt_kind(fid, code):
    """What a number format does to a stored number: ('date'|'datetime'|'time'|'percent'|'scaled'|'unit'|None, text)."""
    if not code:
        if fid in (9, 10):
            return "percent", ""
        if fid == 22:
            return "datetime", ""
        if fid in DATE_IDS:
            return "date", ""
        if fid in TIME_IDS:
            return "time", ""
        return None, ""
    if re.search(r"\[(h+|m+|s+)\]", code, re.I):
        return "time", ""
    bare = re.sub(r'"[^"]*"|\\.|_.|\*.|\[[^\]]*\]', "", code)
    low = bare.lower()
    if "general" not in low:
        has_time = bool(re.search(r"[hs]", low)) or "am/pm" in low
        if re.search(r"[dy]", low) or ("m" in low and not has_time and not re.search(r"[0#?]", low)):
            return ("datetime" if has_time else "date"), ""
        if has_time:
            return "time", ""
        if "%" in bare:
            return "percent", ""
        if re.search(r"[0#?],+(?![0#?,])", bare.split(";")[0]):
            return "scaled", code
    unit = fmt_unit(code)
    return ("unit", unit) if unit else (None, "")


def serial_date(x, kind, d1904=False):
    """An Excel date serial as text, or None if it is out of range."""
    if kind == "time" and x >= 1:
        secs = int(round(x * 86400))
        return "time %d:%02d:%02d" % (secs // 3600, secs % 3600 // 60, secs % 60)
    if not 0 <= x < 2958466:
        return None
    base = datetime.datetime(1904, 1, 1) if d1904 else datetime.datetime(1899, 12, 31 if x < 60 else 30)
    try:
        dt = base + datetime.timedelta(seconds=int(round(x * 86400)))
    except (OverflowError, ValueError):
        return None
    if kind == "time" or x < 1:
        return "time " + dt.strftime("%H:%M:%S")
    return "date " + dt.strftime("%Y-%m-%d") + ("" if x == int(x) else dt.strftime(" %H:%M:%S"))


def shown(v, kind, text, d1904=False):
    """The note to put after a stored number so the reader knows what the cell shows ('' if nothing to add)."""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return ""
    if kind in ("date", "datetime", "time"):
        d = serial_date(x, kind, d1904)
        return " [%s]" % d if d else ""
    if kind == "percent":
        return " [%s%%]" % ("%.6f" % (x * 100)).rstrip("0").rstrip(".")
    if kind == "scaled":
        return " [format: %s]" % text
    return ""


def col_span(cols):
    """Column numbers as text: 'C-F', or 'B, D-F'."""
    out, cols = [], sorted(set(cols))
    i = 0
    while i < len(cols):
        j = i
        while j + 1 < len(cols) and cols[j + 1] == cols[j] + 1:
            j += 1
        out.append(col_name(cols[i]) if i == j else "%s-%s" % (col_name(cols[i]), col_name(cols[j])))
        i = j + 1
    return ", ".join(out)


# ---------------------------------------------------------------- charts and SmartArt (all Office formats)
def pts(el):
    """idx -> value of the points saved under a chart reference (strCache, numCache, strLit, numLit)."""
    out = {}
    for p in el.iter():
        if ln(p.tag) == "pt":
            v = next((c.text for c in p if ln(c.tag) == "v"), None)
            try:
                out[int(p.get("idx"))] = v or ""
            except (TypeError, ValueError):
                pass
    return out


def chart_labels(el):
    """Category labels by index; several levels (year / quarter) are joined with ' / '."""
    lvls = [e for e in el.iter() if ln(e.tag) == "lvl"]
    if not lvls:
        return pts(el)
    maps = [pts(l) for l in lvls]
    top = max([max(m) for m in maps if m] or [-1])
    out, last = {}, [""] * len(maps)
    for i in range(top + 1):
        for k, m in enumerate(maps):
            if i in m:
                last[k] = m[i]
        out[i] = " / ".join(x for x in reversed(last) if x)   # outer level first
    return out


def a_text(el):
    return "".join(t.text or "" for t in el.iter() if ln(t.tag) == "t").strip()


def chart_lines(root, cap=None):
    """A chart part as text: its type, title, axis titles, and every series with its categories and values."""
    kinds = []
    for e in root.iter():
        n = ln(e.tag)
        if n.endswith("Chart") and n not in kinds:
            kinds.append(n)
    chart = next((e for e in root.iter() if ln(e.tag) == "chart"), root)
    title = next((a_text(e) for e in chart if ln(e.tag) == "title"), "")
    out = ["[chart: %s]%s" % (", ".join(kinds) or "unknown type", ' "%s"' % title if title else "")]
    axes = [a_text(t) for ax in root.iter() if ln(ax.tag) in ("catAx", "valAx", "dateAx", "serAx")
            for t in ax if ln(t.tag) == "title"]
    if any(axes):
        out.append("  axis titles: " + " | ".join(a for a in axes if a))
    n_ser = 0
    for ser in root.iter():
        if ln(ser.tag) != "ser":
            continue
        n_ser += 1
        name, cats, vals, fmt, ref = "", {}, {}, "", ""
        for ch in ser:
            n = ln(ch.tag)
            if n == "tx":
                name = " ".join(pts(ch).values()) or next((c.text or "" for c in ch if ln(c.tag) == "v"), "") or a_text(ch)
            elif n in ("cat", "xVal"):
                cats = chart_labels(ch)
            elif n in ("val", "yVal"):
                vals = pts(ch)
                fmt = next((e.text or "" for e in ch.iter() if ln(e.tag) == "formatCode"), "")
                ref = next((e.text or "" for e in ch.iter() if ln(e.tag) == "f"), "")
        idx = sorted(set(cats) | set(vals))
        cut = cap is not None and len(idx) > cap
        shown_idx = idx[:cap] if cut else idx
        cells = ["%s=%s" % (cats[i], vals.get(i, "")) if i in cats else vals.get(i, "") for i in shown_idx]
        out.append('  series "%s"%s: %s%s' % (
            name.strip(), " [number format %s]" % fmt if fmt and fmt.lower() != "general" else "",
            " | ".join(cells) if cells else "(no saved values%s)" % ("; the data is in " + ref if ref else ""),
            " ... (+%d more points; use --full)" % (len(idx) - cap) if cut else ""))
        if cut:
            CUT["chart"] = True
        if not vals:
            partial("a chart has a series without saved values")
    if not n_ser:
        out.append("  (no data series found)")
    out.append("[/chart]")
    return out


def linked_lines(z, kind, part, cap=None):
    """The text of a chart or SmartArt part that a slide, page or sheet points to."""
    root = xml(z, part) if part else None
    if root is None:
        return []
    READ.add(part)
    for tgt, _, ext in rels_of(z, part).values():
        if not ext:
            READ.add(tgt)   # the chart's own data workbook, colours and style: nothing more to read there
    if kind == "chart":
        return chart_lines(root, cap)
    lines = a_paras(root)
    return ["[SmartArt]"] + lines + ["[/SmartArt]"] if lines else []


def pic_mark(node, rels, descr=None):
    """[picture <its file name inside the document>: <description>] for a picture element."""
    if descr is None:
        pr = next((e for e in node.iter() if ln(e.tag) == "cNvPr"), None)
        descr = (pr.get("descr") or pr.get("title") or "") if pr is not None else ""
    blip = next((e for e in node.iter() if ln(e.tag) == "blip"), None)
    tgt = (rels or {}).get(rid(blip, "embed")) if blip is not None and rid(blip, "embed") else None
    name = posixpath.basename(tgt[0]) if tgt else ""
    descr = descr.strip().replace("\n", " ")
    return "[picture%s%s]" % (" " + name if name else "", ": " + descr if descr else "")


def save_image(img, label):
    """Save a Pillow image as PNG in the --pictures folder: a re-encoded copy, never the raw embedded file."""
    if max(img.size) > 2200:
        img.thumbnail((2200, 2200))
    if img.mode not in ("RGB", "RGBA", "L"):
        img = img.convert("RGBA" if (img.mode in ("P", "LA", "PA") or "A" in img.mode) else "RGB")
    name = "%s.%s.png" % (PICS["name"], label)
    dest = os.path.join(PICS["dir"], name)
    os.makedirs(_long(os.path.dirname(dest)), exist_ok=True)
    img.save(_long(dest), "PNG")
    PICS["saved"].append(name.replace("\\", "/"))


def save_pictures(z):
    """--pictures: save a viewable PNG of each picture inside an Office file."""
    try:
        from PIL import Image
    except ImportError:
        PICS["failed"].append("this Python has no picture library (Pillow)")
        return
    for n in z.namelist():
        ext = n.rsplit(".", 1)[-1].lower() if "." in n else ""
        if "/media/" not in n or ext not in IMAGES:
            continue
        base = posixpath.basename(n)
        try:
            img = Image.open(io.BytesIO(z.read(n)))
            img.load()
            if min(img.size) < 24:
                PICS["small"] += 1   # dots, lines, colour swatches
                continue
            stem = base.rsplit(".", 1)[0]
            used = ("%s.%s.png" % (PICS["name"], stem)).replace("\\", "/")
            save_image(img, base if used in PICS["saved"] else stem)   # image1.png and image1.emf must not collide
        except Exception as e:  # a format Pillow cannot show (often .emf/.wmf/.svg): say so, carry on
            PICS["failed"].append("%s (%s)" % (base, type(e).__name__))


def pdf_page_images(path, pages):
    """--pictures: save PDF pages as PNG with the bundled pdfplumber. pages: a list of page numbers, or "all"."""
    try:
        import pdfplumber
    except ImportError:
        PICS["failed"].append("this Python cannot turn PDF pages into pictures (no pdfplumber)")
        return
    try:
        with pdfplumber.open(path) as doc:
            total = len(doc.pages)
            want = list(range(1, total + 1)) if pages == "all" else [i for i in pages if 1 <= i <= total]
            if len(want) > MAX_PAGE_IMAGES:
                PICS["failed"].append("only the first %d of %d page(s) asked for were saved; name the others with --pages"
                                      % (MAX_PAGE_IMAGES, len(want)))
                want = want[:MAX_PAGE_IMAGES]
            for i in want:
                try:
                    save_image(doc.pages[i - 1].to_image(resolution=110).original, "page-%03d" % i)
                except Exception as e:
                    PICS["failed"].append("page %d (%s)" % (i, type(e).__name__))
    except Exception as e:
        PICS["failed"].append("the PDF pages (%s)" % type(e).__name__)


def parse_pages(text):
    if text.strip().lower() == "all":
        return "all"
    out = set()
    for part in text.split(","):
        m = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+))?\s*", part)
        if not m:
            sys.exit('ERROR: --pages must look like "1-5,9" or "all"')
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        out.update(range(a, b + 1))
    return sorted(out)


def census(z):
    """Name what this Office file contains that the text does not show. Call it after reading the file."""
    pics = av = big = 0
    emb, charts, newer, art = [], 0, 0, 0
    for n in z.namelist():
        ext = n.rsplit(".", 1)[-1].lower() if "." in n else ""
        if "/media/" in n:
            if ext in IMAGES:
                pics += 1
                big = max(big, z.getinfo(n).file_size)
            else:
                av += 1
        elif "/embeddings/" in n and n not in READ:
            emb.append(posixpath.basename(n))
        elif re.search(r"/charts/chart\d*\.xml$", n) and n not in READ:
            charts += 1
        elif re.search(r"/charts/chartEx\d*\.xml$", n, re.I):
            newer += 1
        elif re.search(r"/diagrams/data\d*\.xml$", n) and n not in READ:
            art += 1
        elif n.endswith("vbaProject.bin"):
            partial("the file contains macros, which are not read")
        elif "/externalLinks/" in n and n.endswith(".xml") and "_rels" not in n:
            partial("the workbook links to other workbooks: those values are the last saved ones")
    if PICS["dir"] and pics:
        save_pictures(z)
    if pics:
        not_read("%d picture(s), the largest %s: anything that exists only as a picture (a pasted chart or table, "
                 "a scan, a screenshot) is not read" % (pics, "%d KB" % (big // 1024) if big >= 1024 else "under 1 KB"))
    if av:
        not_read("%d audio, video or other media file(s)" % av)
    if emb:
        not_read("%d embedded file(s): %s%s" % (len(emb), ", ".join(emb[:5]), " ..." if len(emb) > 5 else ""))
    if charts:
        not_read("%d chart(s) that no slide, page or sheet read here points to" % charts)
    if newer:
        not_read("%d chart(s) of a newer type (waterfall, funnel, treemap, map ...)" % newer)
    if art:
        not_read("%d SmartArt diagram(s) that no slide or page read here points to" % art)


class Sheet:
    def __init__(self, name, kind="worksheet"):
        self.name, self.kind, self.ref, self.rows = name, kind, "", {}
        self.hidden_rows, self.hidden_cols = set(), []
        self.comments, self.shapes, self.extra = [], [], []   # (ref, author, text); text boxes; chart lines
        self.units = {}                                        # unit text -> columns that use it

    def set(self, r, c, v):
        if v is None or str(v).strip() == "":
            return
        self.rows.setdefault(r, {})[c] = str(v)


def render(sheets, note=None, links=()):
    out = ["--- workbook: %d sheet(s): %s" % (len(sheets), " | ".join(s.name for s in sheets))]
    if note:
        out.append("--- note: " + note)
    cut_sheets = []
    if SHEETS:
        have = {s.name.lower() for s in sheets}
        for missing in sorted(SHEETS - have):
            out.append('--- note: there is no sheet named "%s" in this workbook' % missing)
        chosen = [s for s in sheets if s.name.lower() in SHEETS]
        partial("only %d of %d sheet(s) were read (--sheet): %s"
                % (len(chosen), len(sheets), ", ".join('"%s"' % s.name for s in chosen) or "none"))
        sheets = chosen

    def row_text(sh, r):
        row = sh.rows[r]
        return "R%d%s: %s" % (r + 1, " (hidden)" if r in sh.hidden_rows else "",
                              " | ".join("%s=%s" % (col_name(c), clean(row[c])) for c in sorted(row)))

    for sh in sheets:
        cells = sum(len(r) for r in sh.rows.values())
        out.append('=== SHEET "%s" (%s) used range %s; non-empty cells %d; non-empty rows %d'
                   % (sh.name, sh.kind, sh.ref or "n/a", cells, len(sh.rows)))
        if sh.hidden_cols:
            out.append("--- hidden columns: %s (their cells are shown below like any other)" % col_span(sh.hidden_cols))
        if sh.units:
            out.append("--- units from the number formats (not part of the stored numbers): "
                       + " | ".join('"%s" in column(s) %s' % (u, col_span(c)) for u, c in sh.units.items()))
        long_cells = 0
        if FULL:
            for r in sorted(sh.rows):
                out.append(row_text(sh, r))
        else:
            extra, seen = [], set()
            for i, r in enumerate(sorted(sh.rows)):
                row = sh.rows[r]
                if i < MAX_ROWS:
                    long_cells += sum(1 for c in row if len(row[c]) > MAX_CELL)
                    out.append(row_text(sh, r))
                else:
                    for c in sorted(row):
                        v = row[c]
                        if re.fullmatch(r"[-+0-9.,E%$ ]+", v):
                            continue
                        t = clean(v)
                        if len(extra) < MAX_EXTRA and t not in seen:
                            seen.add(t)
                            extra.append(t)
            if len(sh.rows) > MAX_ROWS:
                out.append("... rows beyond the first %d: %d; further distinct text values (max %d): %s"
                           % (MAX_ROWS, len(sh.rows) - MAX_ROWS, MAX_EXTRA, " ; ".join(extra)))
        if sh.comments:
            out.append("--- notes and comments on this sheet: %d" % len(sh.comments))
            out += ["  %s%s: %s" % (ref, " [%s]" % who if who else "", clean(txt)) for ref, who, txt in sh.comments]
        if sh.shapes:
            out.append("--- text boxes and shapes on this sheet: " + " ; ".join(clean(s) for s in sh.shapes))
        out += sh.extra
        if not FULL and (len(sh.rows) > MAX_ROWS or long_cells):
            cut_sheets.append('"%s" (%s)' % (sh.name, ", ".join(x for x in (
                "%d of %d rows shown" % (min(MAX_ROWS, len(sh.rows)), len(sh.rows)) if len(sh.rows) > MAX_ROWS else "",
                "%d long cells cut at %d characters" % (long_cells, MAX_CELL) if long_cells else "") if x)))
    if links:
        out.append("--- links (the <L..> marks in the cells above): %d" % len(links))
        show = links if FULL else links[:MAX_LINKS]
        out += ["L%d = %s" % (i, u) for i, u in enumerate(show, 1)]
        if len(show) < len(links):
            cut_sheets.append("the link list (%d of %d shown)" % (len(show), len(links)))
    if CUT.pop("chart", None):
        cut_sheets.append("chart series (first %d points of each shown)" % MAX_POINTS)
    if cut_sheets:
        CUT["files"] += 1
        out.insert(0, "!!! TRUNCATED (summary mode): %s. NOT a full read. Re-run with --full before checking any "
                      "values against this file." % "; ".join(cut_sheets))
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- XLSX
def text_of(el, skip_phonetic=True):
    parts = []
    for t in el.iter():
        if ln(t.tag) == "t":
            p = t.getparent()
            if skip_phonetic and p is not None and ln(p.tag) == "rPh":
                continue
            parts.append(t.text or "")
    return "".join(parts)


def cell_formats(z, part):
    """For each cell style number (the s= of a cell): what its number format does, as fmt_kind() returns it."""
    st = xml(z, part)
    if st is None:
        return []
    custom, xfs = {}, None
    for el in st.iter():
        n = ln(el.tag)
        if n == "numFmt":
            try:
                custom.setdefault(int(el.get("numFmtId")), el.get("formatCode") or "")
            except (TypeError, ValueError):
                pass
        elif n == "cellXfs":
            xfs = el
    kinds = []
    for xf in (xfs if xfs is not None else []):
        if ln(xf.tag) != "xf":
            continue
        try:
            fid = int(xf.get("numFmtId") or 0)
        except ValueError:
            fid = 0
        kinds.append(fmt_kind(fid, custom.get(fid)))
    return kinds


def sheet_comments(z, part):
    """Cell notes and threaded comments of one sheet: [(cell, author, text)]."""
    d = xml(z, part)
    out = []
    if d is None:
        return out
    authors = [a.text or "" for a in d.iter() if ln(a.tag) == "author"]
    for c in d.iter():
        n = ln(c.tag)
        if n == "comment":
            txt = text_of(c).strip()
            if txt.startswith("[Threaded comment]"):
                continue   # Excel's placeholder for a threaded comment, which is read from its own part
            try:
                who = authors[int(c.get("authorId"))]
            except (TypeError, ValueError, IndexError):
                who = ""
            out.append((c.get("ref", "?"), who, txt))
        elif n == "threadedComment":
            out.append((c.get("ref", "?"), "", "".join(t.text or "" for t in c.iter() if ln(t.tag) == "text").strip()))
    return out


def sheet_drawings(z, part, sh):
    """Text boxes, shapes and charts that sit on a sheet (or are a chart sheet)."""
    for tgt, typ, ext in rels_of(z, part).values():
        if ext or not typ.endswith("/drawing"):
            continue
        d = xml(z, tgt)
        if d is None:
            continue
        sh.shapes += a_paras(d)
        drels = rels_of(z, tgt)
        for e in d.iter():
            if ln(e.tag) == "chart" and rid(e) in drels:
                sh.extra += linked_lines(z, "chart", drels[rid(e)][0], None if FULL else MAX_POINTS)
            elif ln(e.tag) == "pic":
                sh.shapes.append(pic_mark(e, drels))


def xlsx(z):
    sst = []
    sd = xml(z, "xl/sharedStrings.xml")
    if sd is not None:
        sst = [text_of(si) for si in sd if ln(si.tag) == "si"]
    wb = xml(z, "xl/workbook.xml")
    wrels = rels_of(z, "xl/workbook.xml")
    rmap = {k: v[0] for k, v in wrels.items()}
    styles = next((v[0] for v in wrels.values() if v[1].endswith("/styles")), "xl/styles.xml")
    kinds = cell_formats(z, styles)
    d1904 = any(ln(e.tag) == "workbookPr" and e.get("date1904") in ("1", "true") for e in wb.iter())
    by_script = any(ln(e.tag) == "calcPr" and e.get("fullCalcOnLoad") in ("1", "true") for e in wb.iter())
    n_formulas = 0
    links, link_no = [], {}
    sheets = []
    no_result, errors = [], []   # formula cells without a saved result; cells that hold an error value
    for s in wb.iter():
        if ln(s.tag) != "sheet":
            continue
        sh = Sheet(s.get("name"))
        if s.get("state") not in (None, "visible"):
            sh.kind = "worksheet, " + s.get("state")
        sheets.append(sh)
        part = rmap.get(rid(s))
        if not part:
            continue
        if SHEETS and sh.name.lower() not in SHEETS:
            continue
        if "chartsheets/" in part:
            sh.kind = "chart sheet"
            sheet_drawings(z, part, sh)
            continue
        try:
            data = z.open(part)
        except KeyError:
            continue
        srels = rels_of(z, part)
        cur_row, cur_col = -1, -1
        for ev, el in etree.iterparse(data, events=("start", "end"), huge_tree=True, recover=True):
            name = ln(el.tag)
            if ev == "start":
                if name == "row":
                    r = el.get("r")
                    cur_row = int(r) - 1 if r else cur_row + 1
                    cur_col = -1
                    if el.get("hidden") in ("1", "true"):
                        sh.hidden_rows.add(cur_row)
                elif name == "dimension":
                    sh.ref = el.get("ref", "")
                continue
            if name == "c":
                r, t = el.get("r"), el.get("t")
                if r:
                    row, col = parse_ref(r)
                else:
                    row, col = cur_row, cur_col + 1
                cur_col = col
                v = f = inl = None
                for ch in el:
                    cn = ln(ch.tag)
                    if cn == "v":
                        v = ch.text
                    elif cn == "f":
                        f = ch.text or "(shared)"
                    elif cn == "is":
                        inl = text_of(ch)
                val = v
                if t == "s" and v is not None:
                    try:
                        val = sst[int(v)]
                    except (ValueError, IndexError):
                        pass
                elif t == "inlineStr":
                    val = inl
                elif t == "b" and v is not None:
                    val = "TRUE" if v == "1" else "FALSE"
                elif t in (None, "n") and v is not None:
                    try:
                        kind, text = kinds[int(el.get("s") or 0)]
                    except (ValueError, IndexError):
                        kind, text = None, ""
                    if kind == "unit":
                        sh.units.setdefault(text, []).append(col)
                    elif kind:
                        val = v + shown(v, kind, text, d1904)
                where = "%s!%s" % (sh.name, r or "?")
                if t == "e" and v:
                    errors.append("%s %s" % (where, v))
                if f is not None:
                    n_formulas += 1
                    if val is None or val == "":
                        no_result.append(where)
                    val = "=%s -> %s" % (f, val if val is not None else "")
                sh.set(row, col, val)
                el.clear()
            elif name == "row":
                el.clear()
            elif name == "col" and el.get("hidden") in ("1", "true"):
                try:
                    sh.hidden_cols += range(int(el.get("min")) - 1, int(el.get("max")))
                except (TypeError, ValueError):
                    pass
            elif name == "hyperlink" and el.get("ref"):
                url = srels.get(rid(el), ("", "", True))[0] if rid(el) else ""
                if el.get("location"):
                    url += "#" + el.get("location")
                if url:
                    if url not in link_no:
                        links.append(url)
                        link_no[url] = len(links)
                    try:
                        row, col = parse_ref(el.get("ref").split(":")[0])
                    except AttributeError:
                        continue
                    cells = sh.rows.setdefault(row, {})
                    cells[col] = (cells[col] + " " if col in cells else "") + "<L%d>" % link_no[url]
        for tgt, typ, ext in srels.values():
            if not ext and (typ.endswith("/comments") or "threadedComment" in typ):
                sh.comments += sheet_comments(z, tgt)
        sheet_drawings(z, part, sh)
    if no_result:
        partial("%d formula cell(s) have no saved result, so their values are NOT in the text (the workbook was built by "
                "a script, or never recalculated and saved in Excel): %s%s"
                % (len(no_result), ", ".join(no_result[:8]), " ..." if len(no_result) > 8 else ""))
    if by_script and n_formulas > len(no_result):
        partial("the %d formula result(s) shown were saved by the script that built this workbook, not calculated by "
                "Excel (it recalculates when opened; a result of 0 may simply mean 'not calculated'): check them "
                "against your own calculation" % (n_formulas - len(no_result)))
    if errors:
        partial("%d cell(s) hold an error value: %s%s" % (len(errors), ", ".join(errors[:8]), " ..." if len(errors) > 8 else ""))
    return render(sheets, links=links)


# ---------------------------------------------------------------- XLS (BIFF8)
def cfb_stream(data, wanted):
    if len(data) < 512 or data[:8] != b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1":
        return None, None
    ss = 1 << struct.unpack_from("<H", data, 0x1E)[0]
    mss = 1 << struct.unpack_from("<H", data, 0x20)[0]
    n_fat, dir_start = struct.unpack_from("<iI", data, 0x2C)[0], struct.unpack_from("<i", data, 0x30)[0]
    cutoff = struct.unpack_from("<I", data, 0x38)[0]
    mini_start, n_mini, dif_start, n_dif = struct.unpack_from("<iiii", data, 0x3C)
    off = lambda s: (s + 1) * ss
    fat_secs = [s for s in struct.unpack_from("<109i", data, 0x4C) if s >= 0][:n_fat]
    ds, guard = dif_start, 0
    while ds >= 0 and len(fat_secs) < n_fat and guard < n_dif + 2:
        guard += 1
        vals = struct.unpack_from("<%di" % (ss // 4), data, off(ds))
        fat_secs += [s for s in vals[:-1] if s >= 0][: n_fat - len(fat_secs)]
        ds = vals[-1]
    fat = []
    for s in fat_secs:
        o = off(s)
        if o + ss <= len(data):
            fat += struct.unpack_from("<%di" % (ss // 4), data, o)

    def chain(start, table, size, base, read):
        out, s, g = bytearray(), start, 0
        while 0 <= s < len(table) and g < 2000000:
            g += 1
            out += read(s)
            s = table[s]
        return bytes(out)

    big = lambda s: data[off(s): off(s) + ss]
    dirs = chain(dir_start, fat, None, None, big)
    mini, minifat = b"", []
    for e in range(len(dirs) // 128):
        b = e * 128
        nl = struct.unpack_from("<H", dirs, b + 64)[0]
        typ = dirs[b + 66]
        if nl < 2:
            continue
        name = dirs[b: b + nl - 2].decode("utf-16-le", "replace")
        start, size = struct.unpack_from("<iI", dirs, b + 116)
        if typ == 5:
            mini = chain(start, fat, None, None, big)
            mf = chain(mini_start, fat, None, None, big)
            minifat = list(struct.unpack_from("<%di" % (len(mf) // 4), mf)) if mf else []
            continue
        if typ != 2 or name not in wanted:
            continue
        if size < cutoff and mini:
            s = chain(start, minifat, None, None, lambda k: mini[k * mss:(k + 1) * mss])
        else:
            s = chain(start, fat, None, None, big)
        return name, s[:size]
    return None, None


class Seg:
    """Reads across SST + CONTINUE records; a new option byte starts each CONTINUE inside a string."""

    def __init__(self, segs):
        self.segs, self.i, self.p = segs, 0, 0

    def _fix(self):
        while self.i < len(self.segs) and self.p >= len(self.segs[self.i]):
            self.i += 1
            self.p = 0

    def end(self):
        self._fix()
        return self.i >= len(self.segs)

    def u8(self):
        self._fix()
        b = self.segs[self.i][self.p]
        self.p += 1
        return b

    def u16(self):
        return self.u8() | (self.u8() << 8)

    def u32(self):
        return self.u16() | (self.u16() << 16)

    def skip(self, n):
        for _ in range(n):
            self.u8()

    def chars(self, cch, high):
        out = []
        for _ in range(cch):
            if self.i < len(self.segs) and self.p >= len(self.segs[self.i]):
                self.i += 1
                self.p = 0
                if self.i >= len(self.segs):
                    break
                high = bool(self.segs[self.i][self.p] & 1)
                self.p += 1
            out.append(chr(self.u16()) if high else chr(self.u8()))
        return "".join(out)

    def xlstring(self):
        cch, fl = self.u16(), self.u8()
        runs = self.u16() if fl & 8 else 0
        ext = self.u32() if fl & 4 else 0
        s = self.chars(cch, bool(fl & 1))
        self.skip(runs * 4 + ext)
        return s


def short_str(d, o):
    cch, fl = d[o], d[o + 1]
    raw = d[o + 2:]
    return raw[: cch * 2].decode("utf-16-le", "replace") if fl & 1 else raw[:cch].decode("latin-1")


def long_str(d, o):
    cch, fl = struct.unpack_from("<H", d, o)[0], d[o + 2]
    p = o + 3 + (2 if fl & 8 else 0) + (4 if fl & 4 else 0)
    return d[p: p + cch * 2].decode("utf-16-le", "replace") if fl & 1 else d[p: p + cch].decode("latin-1")


def rk(v):
    if v & 2:
        x = float(struct.unpack("<i", struct.pack("<I", v))[0] >> 2)
    else:
        x = struct.unpack("<d", struct.pack("<Q", (v & 0xFFFFFFFC) << 32))[0]
    return x / 100 if v & 1 else x


def xls(path):
    with open(path, "rb") as fh:
        data = fh.read()
    name, w = cfb_stream(data, ("Workbook", "Book"))
    if w is None:
        return "--- note: no Workbook stream found (not an OLE BIFF file)\n"
    if name == "Book":
        return "--- note: BIFF5 or older 'Book' stream; sheet-by-sheet parse not supported\n"
    sheets, by_off, sst = [], {}, []
    cur, depth, pend, note, p = None, 0, None, None, 0
    while p + 4 <= len(w):
        typ, ln_ = struct.unpack_from("<HH", w, p)
        rec_start, p = p, p + 4
        d = w[p: p + ln_]
        p += ln_
        try:
            if typ == 0x0809:  # BOF
                if rec_start in by_off:
                    cur, depth = by_off[rec_start], 1
                elif cur is not None:
                    depth += 1
            elif typ == 0x000A:  # EOF
                if cur is not None:
                    depth -= 1
                    if depth <= 0:
                        cur = None
            elif typ == 0x002F:
                note = "file is password-protected (FILEPASS); cells may be unreadable"
            elif typ == 0x0085:  # BOUNDSHEET
                vis, kind = d[4], d[5]
                sh = Sheet(short_str(d, 6), {2: "chart sheet", 1: "macro sheet"}.get(kind, "worksheet") + (", hidden" if vis else ""))
                sheets.append(sh)
                by_off[struct.unpack_from("<I", d, 0)[0]] = sh
            elif typ == 0x00FC:  # SST (+ CONTINUE)
                segs = [d]
                while p + 4 <= len(w) and struct.unpack_from("<H", w, p)[0] == 0x003C:
                    l2 = struct.unpack_from("<H", w, p + 2)[0]
                    segs.append(w[p + 4: p + 4 + l2])
                    p += 4 + l2
                sr = Seg(segs)
                sr.skip(4)
                uniq = sr.u32()
                for _ in range(uniq):
                    if sr.end():
                        break
                    sst.append(sr.xlstring())
            elif cur is not None and depth == 1 and ln_ >= 4:
                row, col = struct.unpack_from("<HH", d, 0)
                if typ == 0x0200:  # DIMENSIONS
                    r1, r2, c1, c2 = struct.unpack_from("<IIHH", d, 0)
                    cur.ref = "rows %d-%d, cols %s-%s" % (r1 + 1, r2, col_name(c1), col_name(max(0, c2 - 1)))
                elif typ == 0x00FD:  # LABELSST
                    k = struct.unpack_from("<I", d, 6)[0]
                    cur.set(row, col, sst[k] if k < len(sst) else "(sst %d)" % k)
                elif typ == 0x0204:  # LABEL
                    cur.set(row, col, long_str(d, 6))
                elif typ == 0x0203:  # NUMBER
                    cur.set(row, col, num(struct.unpack_from("<d", d, 6)[0]))
                elif typ == 0x027E:  # RK
                    cur.set(row, col, num(rk(struct.unpack_from("<I", d, 6)[0])))
                elif typ == 0x00BD:  # MULRK
                    last = struct.unpack_from("<H", d, ln_ - 2)[0]
                    o, c = 4, col
                    while c <= last and o + 6 <= ln_ - 2:
                        cur.set(row, c, num(rk(struct.unpack_from("<I", d, o + 2)[0])))
                        o += 6
                        c += 1
                elif typ == 0x0205:  # BOOLERR
                    cur.set(row, col, ("TRUE" if d[6] else "FALSE") if d[7] == 0 else "#ERR")
                elif typ == 0x0006:  # FORMULA
                    if d[12] == 0xFF and d[13] == 0xFF:
                        if d[6] == 0:
                            pend = (row, col)
                        elif d[6] == 1:
                            cur.set(row, col, "=(formula) -> " + ("TRUE" if d[8] else "FALSE"))
                    else:
                        cur.set(row, col, "=(formula) -> " + num(struct.unpack_from("<d", d, 6)[0]))
                elif typ == 0x0207 and pend:  # STRING (formula result)
                    cur.set(pend[0], pend[1], "=(formula) -> " + long_str(d, 0))
                    pend = None
        except (struct.error, IndexError):
            continue
    partial("old .xls format: dates, times and percentages appear as stored numbers (a date looks like 46096); "
            "cell notes, links, charts, text boxes and hidden rows or columns are not shown")
    return render(sheets, note)


# ---------------------------------------------------------------- DOCX
class DocCtx:
    """What para_text needs to know about the Word part it is reading."""

    def __init__(self, z, part, stats, num, style_num=None):
        self.z, self.part, self.stats, self.num, self.style_num = z, part, stats, num, style_num or {}
        self.rels = rels_of(z, part)
        self.links = {k: v[0] for k, v in self.rels.items() if v[2]}
        self.after = []   # charts and SmartArt found in the paragraph being read: ("chart" | "smartart", r:id)

    def flush(self, out):
        for kind, r in self.after:
            out += linked_lines(self.z, kind, self.rels.get(r, ("",))[0])
        self.after = []


def para_text(p, ctx=None):
    """The text of one Word paragraph. Tracked changes, links, text boxes and pictures are marked."""
    out = []
    state = {"url": None, "descr": ""}

    def mark(node, label, counter):
        i = len(out)
        walk(node)
        seg = "".join(out[i:]).strip()
        del out[i:]
        if seg:
            out.append("[%s: %s]" % (label, seg))
            if ctx is not None:
                ctx.stats[counter] += 1

    def walk(n):
        for ch in n:
            t = ln(ch.tag)
            if t in ("t", "delText"):
                if ch.text:
                    out.append(ch.text)
            elif t == "tab":
                out.append(" ")
            elif t in ("br", "cr"):
                out.append(" / ")
            elif t in ("pPr", "rPr", "sectPr", "Fallback"):
                pass   # formatting; and the older copy of a text box or shape, which would repeat its text
            elif t in ("del", "moveFrom"):
                mark(ch, "deleted", "dels")
            elif t in ("ins", "moveTo"):
                mark(ch, "inserted", "ins")
            elif t == "hyperlink":
                i = len(out)
                walk(ch)
                url = ctx.links.get(rid(ch)) if ctx is not None else None
                if url and "".join(out[i:]).strip():
                    out.append(" <%s>" % url)
            elif t == "instrText":
                m = re.search(r'HYPERLINK\s+"([^"]+)"', ch.text or "")
                if m:
                    state["url"] = m.group(1)
            elif t == "fldChar":
                if attr(ch, "fldCharType") == "end" and state["url"]:
                    out.append(" <%s>" % state["url"])
                    state["url"] = None
            elif t == "txbxContent":
                box = [x for x in (para_text(q, ctx) for q in ch.iter() if ln(q.tag) == "p") if x]
                if box:
                    out.append(" [text box: %s] " % " / ".join(box))
            elif t == "docPr":
                state["descr"] = (ch.get("descr") or ch.get("title") or "").strip()
            elif t == "pic" and "picture" in ch.tag:
                out.append(pic_mark(ch, ctx.rels if ctx is not None else None, state["descr"]))
            elif t == "imagedata":
                out.append("[picture]")
            elif t == "chart" and rid(ch):
                if ctx is not None:
                    ctx.after.append(("chart", rid(ch)))
            elif t == "relIds" and rid(ch, "dm"):
                if ctx is not None:
                    ctx.after.append(("smartart", rid(ch, "dm")))
            elif t in ("footnoteReference", "endnoteReference"):
                out.append("[%s %s]" % ("fn" if t.startswith("foot") else "en", attr(ch, "id") or "?"))
            else:
                walk(ch)

    walk(p)
    return "".join(out).strip()


def para_tag(p):
    for ppr in p:
        if ln(ppr.tag) == "pPr":
            for s in ppr:
                if ln(s.tag) == "pStyle":
                    st = next((v for k, v in s.attrib.items() if ln(k) == "val"), "") or ""
                    sl = st.lower()
                    if sl.startswith(("heading", "berschrift", "titre")):
                        return "[H%s] " % "".join(ch for ch in st if ch.isdigit())
                    if sl == "title":
                        return "[Title] "
                    if sl == "subtitle":
                        return "[Subtitle] "
                    if sl.startswith("toc"):
                        return "[TOC] "
    return ""


def numbered(p, ctx):
    """True if the paragraph carries an automatic NUMBER (not a bullet) that is not part of its text."""
    if ctx is None or not ctx.num:
        return False
    style = None
    for ppr in p:
        if ln(ppr.tag) == "pPr":
            for npr in ppr:
                if ln(npr.tag) == "numPr":
                    nid = next((attr(x, "val") for x in npr if ln(x.tag) == "numId"), None)
                    lvl = next((attr(x, "val") for x in npr if ln(x.tag) == "ilvl"), "0")
                    return bool(ctx.num.get((nid, lvl)))   # numId 0 switches numbering off
                if ln(npr.tag) == "pStyle":
                    style = attr(npr, "val")
    return bool(ctx.style_num.get(style))


def block(parent, out, ctx=None):
    for n in parent:
        t = ln(n.tag)
        if t == "p":
            s = para_text(n, ctx)
            if s:
                mark = ""
                if numbered(n, ctx):
                    mark = "[#] "
                    ctx.stats["numbered"] += 1
                out.append(para_tag(n) + mark + s)
            if ctx is not None:
                ctx.flush(out)
        elif t == "tbl":
            out.append("[table]")
            for tr in n:
                if ln(tr.tag) != "tr":
                    continue
                cells = []
                for tc in tr:
                    if ln(tc.tag) != "tc":
                        continue
                    ps = [para_text(p, ctx) for p in tc.iter() if ln(p.tag) == "p"
                          and not any(ln(a.tag) == "txbxContent" for a in p.iterancestors())]
                    cells.append(" / ".join(x for x in ps if x))
                if any(cells):
                    out.append("| " + " | ".join(cells) + " |")
            out.append("[/table]")
            if ctx is not None:
                ctx.flush(out)
        elif t in ("sdt", "sdtContent", "customXml", "body", "footnote", "endnote", "txbxContent", "ins", "smartTag",
                   "moveTo", "AlternateContent", "Choice"):
            block(n, out, ctx)


def numbering(z):
    """(numId, level) -> True where Word puts an automatic number (not a bullet) in front of the paragraph."""
    d = xml(z, "word/numbering.xml")
    out = {}
    if d is None:
        return out
    abstract = {}
    for a in d:
        if ln(a.tag) == "abstractNum":
            for lvl in a:
                if ln(lvl.tag) == "lvl":
                    fmt = next((attr(f, "val") for f in lvl if ln(f.tag) == "numFmt"), "decimal")
                    abstract.setdefault(attr(a, "abstractNumId"), {})[attr(lvl, "ilvl")] = fmt not in ("bullet", "none")
    for nm in d:
        if ln(nm.tag) == "num":
            aid = next((attr(x, "val") for x in nm if ln(x.tag) == "abstractNumId"), None)
            for lvl, is_num in abstract.get(aid, {}).items():
                out[(attr(nm, "numId"), lvl)] = is_num
    return out


def style_numbering(z, num):
    """Style id -> True where the paragraph STYLE itself carries an automatic number (numbered headings, lists)."""
    d = xml(z, "word/styles.xml")
    out, based = {}, {}
    if d is None:
        return out
    for st in d:
        if ln(st.tag) != "style":
            continue
        sid = attr(st, "styleId")
        for ch in st:
            n = ln(ch.tag)
            if n == "basedOn":
                based[sid] = attr(ch, "val")
            elif n == "pPr":
                for npr in ch:
                    if ln(npr.tag) == "numPr":
                        nid = next((attr(x, "val") for x in npr if ln(x.tag) == "numId"), None)
                        lvl = next((attr(x, "val") for x in npr if ln(x.tag) == "ilvl"), "0")
                        out[sid] = bool(num.get((nid, lvl)))
    for sid in list(based):   # a style without its own numbering inherits it from the style it is based on
        seen, cur = set(), sid
        while cur in based and cur not in out and cur not in seen:
            seen.add(cur)
            cur = based[cur]
        if cur in out:
            out.setdefault(sid, out[cur])
    return out


def docx(z):
    out = []
    names = z.namelist()
    stats = {"dels": 0, "ins": 0, "numbered": 0}
    num = numbering(z)
    style_num = style_numbering(z, num)
    parts = ["word/document.xml"] + sorted(n for n in names if re.match(r"^word/(header\d*|footer\d*|footnotes|endnotes|comments)\.xml$", n))
    for part in parts:
        d = xml(z, part)
        if d is None:
            continue
        ctx = DocCtx(z, part, stats, num, style_num)
        lines = []
        if part.endswith("comments.xml"):
            for c in d:
                who = next((v for k, v in c.attrib.items() if ln(k) == "author"), "")
                ps = [para_text(p, ctx) for p in c.iter() if ln(p.tag) == "p"]
                lines.append("[comment %s] %s" % (who, " / ".join(x for x in ps if x)))
        elif part.endswith(("footnotes.xml", "endnotes.xml")):
            tag = "fn" if part.endswith("footnotes.xml") else "en"
            for note in d:
                if ln(note.tag) not in ("footnote", "endnote") or attr(note, "type") in (
                        "separator", "continuationSeparator", "continuationNotice"):
                    continue
                sub = []
                block(note, sub, ctx)
                if sub:
                    sub[0] = "[%s %s] %s" % (tag, attr(note, "id") or "?", sub[0])
                    lines += sub
        else:
            body = next((e for e in d.iter() if ln(e.tag) == "body"), None)
            block(body if body is not None else d, lines, ctx)
        if lines:
            out.append("--- " + part)
            out += lines
    if stats["numbered"]:
        out.insert(0, "--- note: %d paragraph(s) marked [#] have an automatic number (1., 2.3, (a) ...) that is NOT in "
                      "this text. Cite headings or quotes, not clause numbers." % stats["numbered"])
    if stats["dels"] or stats["ins"]:
        partial("the document has tracked changes that are not accepted yet: %d deletion(s) and %d insertion(s). "
                "Both versions are in the text, marked [deleted: ...] and [inserted: ...]" % (stats["dels"], stats["ins"]))
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- PPTX
def a_para(p, links=None):
    """The text of one DrawingML paragraph (a:p). A link address follows the linked text as <address>."""
    out, pending = [], None
    for ch in p:
        t = ln(ch.tag)
        if t in ("pPr", "endParaRPr"):
            continue
        if t == "br":
            if pending:
                out.append(" <%s>" % pending)
                pending = None
            out.append(" / ")
            continue
        url = None
        if links:
            url = next((links.get(rid(h)) for h in ch.iter() if ln(h.tag) == "hlinkClick"), None)
        if pending and url != pending:
            out.append(" <%s>" % pending)
        out.append("".join(x.text or "" for x in ch.iter() if ln(x.tag) == "t"))
        pending = url
    if pending:
        out.append(" <%s>" % pending)
    return "".join(out).strip()


def a_paras(root, links=None):
    """Every non-empty DrawingML paragraph under root, in document order."""
    out = []
    for p in root.iter():
        if ln(p.tag) != "p" or not p.tag.startswith("{http://schemas.openxmlformats.org/drawingml"):
            continue
        s = a_para(p, links)
        if s:
            out.append(s)
    return out


def a_table(tbl, links=None):
    """A PowerPoint table as | cell | cell | rows; empty cells are kept so values stay under their headings."""
    out = ["[table]"]
    for tr in tbl:
        if ln(tr.tag) != "tr":
            continue
        cells = [" / ".join(a_paras(tc, links)) for tc in tr if ln(tc.tag) == "tc"]
        if cells:
            out.append("| " + " | ".join(cells) + " |")
    out.append("[/table]")
    return out


def shape_lines(node, z, rels, links, out):
    """The shapes of a slide (or of a group) in order: text, tables, charts, SmartArt, pictures."""
    for sh in node:
        t = ln(sh.tag)
        if t in ("nvGrpSpPr", "grpSpPr", "extLst"):
            continue
        if t == "grpSp":
            shape_lines(sh, z, rels, links, out)
        elif t == "pic":
            out.append(pic_mark(sh, rels))
        elif t == "graphicFrame":
            done = False
            for e in sh.iter():
                n = ln(e.tag)
                if n == "tbl":
                    out += a_table(e, links)
                    done = True
                elif n == "chart" and rid(e) in rels:
                    out += linked_lines(z, "chart", rels[rid(e)][0])
                    done = True
                elif n == "relIds" and rid(e, "dm") in rels:
                    out += linked_lines(z, "smartart", rels[rid(e, "dm")][0])
                    done = True
                elif n == "oleObj" and not done:
                    out.append("[embedded object%s]" % (": " + e.get("progId") if e.get("progId") else ""))
                    done = True
            if not done:
                out += a_paras(sh, links)
        elif t == "AlternateContent":
            before = len(out)
            for want in ("Choice", "Fallback"):
                part = next((c for c in sh if ln(c.tag) == want), None)
                if part is not None and len(out) == before:
                    shape_lines(part, z, rels, links, out)
        else:
            out += a_paras(sh, links)


def pptx(z):
    pres = xml(z, "ppt/presentation.xml")
    rmap = {k: v[0] for k, v in rels_of(z, "ppt/presentation.xml").items()}
    order = []
    for e in pres.iter():
        if ln(e.tag) == "sldId" and rid(e) in rmap:
            order.append(rmap[rid(e)])
    out = ["--- slide count: %d (presentation order)" % len(order)]
    hidden = 0
    for i, sp in enumerate(order, 1):
        s = xml(z, sp)
        if s is None:
            continue
        hide = s.get("show") in ("0", "false")
        hidden += hide
        out.append("=== SLIDE %d (%s)%s" % (i, sp, " (hidden slide)" if hide else ""))
        rels = rels_of(z, sp)
        links = {k: v[0] for k, v in rels.items() if v[2]}
        tree = next((e for e in s.iter() if ln(e.tag) == "spTree"), None)
        if tree is not None:
            shape_lines(tree, z, rels, links, out)
        else:
            out += a_paras(s, links)
        for tgt, typ, ext in rels.values():
            if ext:
                continue
            if "notesSlide" in typ + tgt:
                nd = xml(z, tgt)
                if nd is not None:
                    notes = [x for x in a_paras(nd) if not re.fullmatch(r"\d+", x)]
                    if notes:
                        out.append("--- notes for slide %d:" % i)
                        out += notes
            elif "comments" in typ.lower():
                cd = xml(z, tgt)
                for cm in (cd.iter() if cd is not None else []):
                    if ln(cm.tag) == "cm":
                        txt = "".join(t.text or "" for t in cm.iter() if ln(t.tag) in ("text", "t")).strip()
                        if txt:
                            out.append("[comment] " + txt)
    if hidden:
        out.insert(1, "--- note: %d hidden slide(s), marked below; they are not shown when the deck is presented" % hidden)
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- other
def core_props(z):
    d = xml(z, "docProps/core.xml")
    if d is None:
        return ""
    vals = ["%s=%s" % (ln(e.tag), e.text.strip()) for e in d.iter() if e is not d and e.text and e.text.strip()]
    return "--- docProps/core.xml: " + " | ".join(vals) + "\n"



def _tool_dir(exe):
    """Find the folder that holds an installed Git-for-Windows tool (antiword, pdftotext). Never downloads."""
    found = shutil.which(exe)
    if found:
        return os.path.dirname(found)
    for base in (os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Git", "mingw64", "bin"),
                 os.path.join(os.environ.get("ProgramFiles", ""), "Git", "mingw64", "bin")):
        if os.path.isfile(os.path.join(base, exe)):
            return base
    return None


def run(exe, args, timeout=120):
    """Run an installed helper program and return what it printed ('' if it gave nothing; LAST["why"] says why)."""
    LAST["why"] = ""
    d = _tool_dir(exe)
    if not d:
        LAST["why"] = "%s is not installed" % exe
        return ""
    env = dict(os.environ, HOME=os.environ.get("USERPROFILE", os.environ.get("HOME", "")),
               ANTIWORDHOME=os.path.join(os.path.dirname(d), "share", "antiword"))
    try:
        r = subprocess.run([os.path.join(d, exe)] + args, capture_output=True, env=env, timeout=timeout)
    except subprocess.TimeoutExpired:
        LAST["why"] = "%s took longer than %d seconds" % (exe, timeout)
        return ""
    except OSError as e:
        LAST["why"] = "%s could not be started (%s)" % (exe, e.strerror or e)
        return ""
    if r.returncode != 0:
        msg = r.stderr.decode("utf-8", "replace").strip().splitlines()
        LAST["why"] = "%s reported an error (%s)" % (exe, msg[0][:200] if msg else "exit code %d" % r.returncode)
    return r.stdout.decode("utf-8", "replace")


def bin_text(path):
    partial("there is no proper reader for %s files: the text below is a rough scan for readable characters and "
            "may miss or garble content" % (os.path.splitext(path)[1].lower() or "this kind of"))
    with open(path, "rb") as fh:
        b = fh.read()
    asc = [m.group().decode() for m in re.finditer(rb"[\x20-\x7E]{8,}", b) if re.search(rb"[A-Za-z ]{8,}", m.group())]
    u = b[: len(b) - len(b) % 2].decode("utf-16-le", "replace")
    uni = [m.group() for m in re.finditer(r"[\x20-\x7E]{6,}", u) if re.search(r"[A-Za-z]{3,}", m.group())]
    return "--- ascii-runs\n" + "\n".join(asc) + "\n--- utf16-runs\n" + "\n".join(uni) + "\n"


def text_file(path):
    """A plain-text file, whatever Windows saved it as: UTF-8, UTF-16 (with a BOM) or Windows-1252."""
    with open(path, "rb") as fh:
        return decode_text(fh.read())


def decode_text(b):
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16", "replace")
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return "--- note: this file is not UTF-8; it was read as Windows-1252 (check accented characters)\n" + b.decode("cp1252", "replace")


def pdf_pages(text):
    """Label the pages of pdftotext output (it separates pages with a form feed). Returns (text, pages, blank pages)."""
    pages = text.split("\f")
    if len(pages) > 1 and not pages[-1].strip():
        pages.pop()
    out, blank = [], []
    for i, pg in enumerate(pages, 1):
        if pg.strip():
            out.append("=== PAGE %d\n%s" % (i, pg.strip("\r\n")))
        else:
            blank.append(i)
            out.append("=== PAGE %d (no text layer: a scanned page or a picture. NOT read)" % i)
    return "\n".join(out) + "\n", len(pages), blank


def pdf_pypdf(path):
    """Fallback PDF reader from the bundled Python. Returns (text with form feeds between pages, problem)."""
    try:
        import pypdf
    except ImportError:
        return None, "pypdf is not available either"
    try:
        rd = pypdf.PdfReader(path)
        if rd.is_encrypted:
            try:
                ok = rd.decrypt("")
            except Exception:
                ok = 0
            if not ok:
                return None, "the PDF is password-protected"
        return "\f".join((pg.extract_text() or "") for pg in rd.pages) + "\f", None
    except Exception as e:  # a damaged PDF can fail in many ways; report it, never crash
        return None, "pypdf could not read it either (%s)" % type(e).__name__


def pdf_pictures(path):
    """Numbers of the PDF pages that carry pictures (never raises; an empty list if it cannot tell)."""
    try:
        import pypdf
        rd = pypdf.PdfReader(path)
        if rd.is_encrypted:
            rd.decrypt("")
        hits = []
        for i, pg in enumerate(rd.pages, 1):
            res = pg.get("/Resources")
            xo = res.get_object().get("/XObject") if res is not None else None
            if xo is not None and any(o.get_object().get("/Subtype") == "/Image" for o in xo.get_object().values()):
                hits.append(i)
        return hits
    except Exception:  # a hint only: the text itself was read another way
        return []


def pdf(path):
    text = run("pdftotext.exe" if os.name == "nt" else "pdftotext", ["-layout", path, "-"], timeout=300)
    why, head = LAST["why"], ""
    if not text.strip() and why:
        text, problem = pdf_pypdf(path)
        if text is None or not text.strip():
            not_read("the PDF could not be read: %s; %s" % (why, problem or "pypdf found no text"))
            return "(PDF not read; treat as UNREADABLE)\n"
        head = "--- note: read with pypdf because %s. The layout of columns and tables may differ from the page.\n" % why
    elif why:
        partial("the PDF may be incomplete: %s" % why)
    if not text.strip():
        not_read("the PDF has no text layer (scanned pages or pictures only): nothing was read")
        if PICS["dir"]:
            pdf_page_images(path, PICS["pages"] or "all")
        return "(no text layer: scanned PDF; treat as UNREADABLE unless you look at the saved page pictures)\n"
    body, n, blank = pdf_pages(text)
    if blank:
        partial("%d of %d PDF page(s) have no text layer and were not read: page(s) %s"
                % (len(blank), n, ", ".join(map(str, blank[:40])) + (" ..." if len(blank) > 40 else "")))
    pics = [i for i in pdf_pictures(path) if i not in blank]
    if pics:
        not_read("picture(s) on %d of %d PDF page(s) (page(s) %s): anything that exists only as a picture (a chart, a "
                 "scanned table, a screenshot) is not read"
                 % (len(pics), n, ", ".join(map(str, pics[:40])) + (" ..." if len(pics) > 40 else "")))
    if PICS["dir"]:
        pdf_page_images(path, PICS["pages"] or sorted(set(blank) | set(pics)))
    return head + "--- pages: %d\n" % n + body


def html_text(s):
    """The visible text of an HTML fragment, one line per paragraph, row or line break."""
    import html
    s = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</li>|</h\d>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return "\n".join(x for x in (re.sub(r"[ \t\xa0]+", " ", l).strip() for l in s.splitlines()) if x)


def eml_bytes(b):
    """An email saved as .eml (standard library email parser)."""
    import email
    import email.policy
    m = email.message_from_bytes(b, policy=email.policy.default)
    out = ["--- email"]
    for h in ("From", "To", "Cc", "Bcc", "Date", "Subject"):
        if m[h]:
            out.append("%s: %s" % (h, re.sub(r"\s+", " ", str(m[h]))))
    if len(out) == 1:
        partial("no email headers (From, To, Date, Subject) were found: this may not be a real .eml file")
    body, text = m.get_body(preferencelist=("plain", "html")), ""
    if body is None:
        partial("no text body was found in this email")
    else:
        try:
            text = body.get_content()
        except Exception:
            text = (body.get_payload(decode=True) or b"").decode("utf-8", "replace")
        if body.get_content_type() == "text/html":
            text = html_text(text)
            out.append("--- note: this email has only an HTML body; its text follows without the layout")
    names = [part.get_filename() or part.get_content_type() for part in m.iter_attachments()]
    if names:
        not_read("%d email attachment(s): %s%s. Ask for them as separate files"
                 % (len(names), ", ".join(names[:8]), " ..." if len(names) > 8 else ""))
    return "\n".join(out) + "\n--- body\n" + text.strip() + "\n"


def cfb_entries(data):
    """Every entry of a compound file (the container of .msg): (entries, read(entry) -> bytes, kids(index) ->
    the indexes directly inside that storage). None if the data is not a compound file."""
    if len(data) < 512 or data[:8] != b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1":
        return None
    ss = 1 << struct.unpack_from("<H", data, 0x1E)[0]
    mss = 1 << struct.unpack_from("<H", data, 0x20)[0]
    n_fat, dir_start = struct.unpack_from("<iI", data, 0x2C)[0], struct.unpack_from("<i", data, 0x30)[0]
    cutoff = struct.unpack_from("<I", data, 0x38)[0]
    mini_start, n_mini, dif_start, n_dif = struct.unpack_from("<iiii", data, 0x3C)
    off = lambda k: (k + 1) * ss
    fat_secs = [k for k in struct.unpack_from("<109i", data, 0x4C) if k >= 0][:n_fat]
    ds, guard = dif_start, 0
    while ds >= 0 and len(fat_secs) < n_fat and guard < n_dif + 2:
        guard += 1
        vals = struct.unpack_from("<%di" % (ss // 4), data, off(ds))
        fat_secs += [k for k in vals[:-1] if k >= 0][: n_fat - len(fat_secs)]
        ds = vals[-1]
    fat = []
    for k in fat_secs:
        if off(k) + ss <= len(data):
            fat += struct.unpack_from("<%di" % (ss // 4), data, off(k))

    def chain(start, table, read):
        out, k, g = bytearray(), start, 0
        while 0 <= k < len(table) and g < 2000000:
            g += 1
            out += read(k)
            k = table[k]
        return bytes(out)

    big = lambda k: data[off(k): off(k) + ss]
    dirs = chain(dir_start, fat, big)
    ents = []
    for e in range(len(dirs) // 128):
        b = e * 128
        nl = struct.unpack_from("<H", dirs, b + 64)[0]
        left, right, child = struct.unpack_from("<III", dirs, b + 68)
        start, size = struct.unpack_from("<iI", dirs, b + 116)
        ents.append({"name": dirs[b: b + max(nl - 2, 0)].decode("utf-16-le", "replace"), "type": dirs[b + 66],
                     "left": left, "right": right, "child": child, "start": start, "size": size})
    root = next((x for x in ents if x["type"] == 5), None)
    mini = chain(root["start"], fat, big) if root else b""
    mf = chain(mini_start, fat, big) if mini_start >= 0 else b""
    minifat = list(struct.unpack_from("<%di" % (len(mf) // 4), mf)) if mf else []

    def read(ent):
        if ent["size"] < cutoff and mini:
            return chain(ent["start"], minifat, lambda k: mini[k * mss:(k + 1) * mss])[:ent["size"]]
        return chain(ent["start"], fat, big)[:ent["size"]]

    def kids(i):
        out, stack, seen = [], [ents[i]["child"]], set()
        while stack:
            k = stack.pop()
            if k >= len(ents) or k in seen:   # 0xFFFFFFFF means "none"
                continue
            seen.add(k)
            out.append(k)
            stack += [ents[k]["left"], ents[k]["right"]]
        return out

    return ents, read, kids


def msg_bytes(data):
    """An Outlook .msg file: sender, recipients, date, subject, body; attachments are named. None if it is not one."""
    tree = cfb_entries(data)
    if tree is None:
        return None
    ents, read, kids = tree
    root = next((i for i, e in enumerate(ents) if e["type"] == 5), None)
    if root is None:
        return None
    top = {ents[i]["name"]: i for i in kids(root)}
    if not any(n.startswith("__substg1.0_") for n in top):
        return None

    def prop(table, pid):
        for suffix, enc in (("001F", "utf-16-le"), ("001E", "cp1252")):
            i = table.get("__substg1.0_%s%s" % (pid, suffix))
            if i is not None:
                return read(ents[i]).decode(enc, "replace").replace("\x00", "").strip()
        return ""

    when = {}
    i = top.get("__properties_version1.0")
    if i is not None:
        props = read(ents[i])
        for o in range(32, len(props) - 15, 16):
            typ, pid = struct.unpack_from("<HH", props, o)
            if typ == 0x0040 and pid in (0x0039, 0x0E06):   # time sent, time delivered
                ticks = struct.unpack_from("<Q", props, o + 8)[0]
                try:
                    when[pid] = (datetime.datetime(1601, 1, 1) + datetime.timedelta(microseconds=ticks // 10)).strftime("%Y-%m-%d %H:%M UTC")
                except OverflowError:
                    pass
    out = ["--- email (Outlook .msg)"]
    sender, addr = prop(top, "0C1A"), prop(top, "5D01") or prop(top, "0C1F")
    if sender or addr:
        out.append("From: %s%s" % (sender, " <%s>" % addr if "@" in addr and addr != sender else ""))
    for label, pid in (("To", "0E04"), ("Cc", "0E03")):
        if prop(top, pid):
            out.append("%s: %s" % (label, prop(top, pid)))
    out.append("Date: %s" % (when.get(0x0039) or when.get(0x0E06) or "(not found)"))
    out.append("Subject: %s" % prop(top, "0037"))
    out.append("--- note: read by this tool's own Outlook reader, which was tested on files made for the test, not on "
               "mail saved by every Outlook version. If anything looks incomplete, ask the human to save the message as .eml or .txt.")
    text = prop(top, "1000")
    if not text:
        i = top.get("__substg1.0_10130102")
        if i is not None:
            raw = read(ents[i])
            try:
                text = html_text(raw.decode("utf-8"))
            except UnicodeDecodeError:
                text = html_text(raw.decode("cp1252", "replace"))
            out.append("--- note: this email has only an HTML body; its text follows without the layout")
        elif prop(top, "1013"):
            text = html_text(prop(top, "1013"))
            out.append("--- note: this email has only an HTML body; its text follows without the layout")
        elif "__substg1.0_10090102" in top:
            partial("the body of this email is stored only as compressed rich text, which this tool cannot read")
        else:
            partial("no body was found in this email")
    names = []
    for name, i in sorted(top.items()):
        if name.startswith("__attach_version1.0_"):
            sub = {ents[k]["name"]: k for k in kids(i)}
            names.append(prop(sub, "3707") or prop(sub, "3704") or "(unnamed)")
    if names:
        not_read("%d email attachment(s): %s%s. Ask for them as separate files"
                 % (len(names), ", ".join(names[:8]), " ..." if len(names) > 8 else ""))
    return "\n".join(out) + "\n--- body\n" + text.strip() + "\n"


def email_file(path, ext):
    with open(path, "rb") as fh:
        data = fh.read()
    if ext == ".eml":
        return eml_bytes(data)
    try:
        text = msg_bytes(data)
    except Exception:  # a damaged or unusual container: fall back to the rough scan, which says PARTIAL
        text = None
    return text if text is not None else bin_text(path)


def odf(z):
    """OpenDocument (.odt/.ods/.odp): the text of content.xml, one line per paragraph or heading."""
    d = xml(z, "content.xml")
    partial("OpenDocument file: text only (no table layout, cell references, notes or charts)")
    if d is None:
        return ""
    lines = ("".join(e.itertext()).strip() for e in d.iter() if ln(e.tag) in ("p", "h"))
    return "\n".join(x for x in lines if x) + "\n"


OOXML = (".docx", ".dotx", ".docm", ".dotm", ".pptx", ".pptm", ".ppsx", ".ppsm", ".potx", ".potm",
         ".xlsx", ".xlsm", ".xltx", ".xltm", ".vsdx")


def read_file(path, ext):
    if ext in OOXML:
        with zipfile.ZipFile(path) as z:
            body = core_props(z)
            if ext.startswith(".do"):
                body += docx(z)
            elif ext.startswith((".pp", ".po")):
                body += pptx(z)
            elif ext.startswith(".xl"):
                body += xlsx(z)
            else:
                for n in sorted(n for n in z.namelist() if re.match(r"^visio/pages/page\d+\.xml$", n)):
                    body += "--- %s\n%s\n" % (n, "\n".join(x for x in (t.strip() for t in etree.fromstring(z.read(n), PARSER).itertext()) if x))
            census(z)
        return body
    if ext in (".odt", ".ods", ".odp"):
        with zipfile.ZipFile(path) as z:
            return odf(z)
    if ext == ".xls":
        return xls(path)
    if ext == ".xlsb":
        not_read("binary Excel workbook (.xlsb): this tool cannot read it. Ask the human to save it as .xlsx")
        return "(.xlsb workbook: NOT read)\n"
    if ext == ".doc":
        return run("antiword.exe" if os.name == "nt" else "antiword", [path]) or bin_text(path)
    if ext == ".pdf":
        return pdf(path)
    if ext in (".eml", ".msg"):
        return email_file(path, ext)
    if ext in (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff"):
        not_read("image file: this tool reads no text from pictures")
        return "(image file: view it directly if your tool can show images)\n"
    if ext in (".txt", ".md", ".csv", ".tsv", ".json", ".xml", ".html", ".htm", ".log", ".yaml", ".yml"):
        return text_file(path)
    return bin_text(path)


def extract(path, rel=None):
    """Return the text of one file (never raises). Lines starting with !!! at the top say what was NOT read."""
    ext = os.path.splitext(path)[1].lower()
    NOTES["not_read"], NOTES["partial"] = [], []
    READ.clear()
    PICS.update(name=rel or os.path.basename(path), saved=[], failed=[], small=0)
    try:
        body = read_file(path, ext)
    except zipfile.BadZipFile:
        try:
            with open(path, "rb") as fh:
                locked = fh.read(8) == b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1"
        except OSError:
            locked = False
        not_read("the file is password-protected or encrypted" if locked
                 else "not a valid Office file (damaged, or it has the wrong file extension)")
        body = "(file could not be opened: NOT read)\n"
    except Exception as e:  # keep going; the error is visible in the output
        not_read("extraction error (%s): nothing, or only part, of this file was read" % type(e).__name__)
        body = "!!! extraction error: %r\n" % (e,)
    head = ""
    if NOTES["not_read"]:
        head += ("!!! NOT READ: %s. This content is NOT in the text below: look at it another way, or treat it as "
                 "unverified.\n" % "; ".join(NOTES["not_read"]))
    if NOTES["partial"]:
        head += "!!! PARTIAL: %s.\n" % "; ".join(NOTES["partial"])
    if head:
        CUT["flagged"] += 1
    if PICS["dir"]:
        if PICS["saved"]:
            head += ("--- pictures saved for viewing in %s: %s%s. LOOK at each one that could hold content (a chart, a "
                     "table, a scan): only looking settles a NOT READ line about pictures.\n"
                     % (PICS["dir"], ", ".join(PICS["saved"][:60]), " ..." if len(PICS["saved"]) > 60 else ""))
        if PICS["small"]:
            head += "--- %d very small picture(s) (dots, lines, colour swatches) were not saved.\n" % PICS["small"]
        if PICS["failed"]:
            head += "!!! PICTURES NOT SAVED: %s. Treat their content as unverified.\n" % "; ".join(PICS["failed"][:20])
    return head + body


def _long(p):
    """Get around the Windows 260-character path limit when writing."""
    p = os.path.abspath(p)
    prefix = "\\\\?\\"  # the Windows long-path prefix: two backslashes, a question mark, one backslash
    if os.name == "nt" and len(p) >= 240 and not p.startswith(prefix):
        # realpath expands 8.3 short names (e.g. PROGRA~1), which the long-path form does not accept
        return prefix + os.path.realpath(p)
    return p


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read Office/PDF/legacy files as text (read-only, no network).")
    ap.add_argument("paths", nargs="+", help="files or folders to read")
    ap.add_argument("--out", help="folder for the .txt files (required for folders or several files)")
    ap.add_argument("--full", action="store_true",
                    help="Excel: every row and full cell values (use it whenever values are checked)")
    ap.add_argument("--sheet", action="append", metavar="NAME",
                    help="Excel: read only this sheet (may be repeated); the output is then marked PARTIAL")
    ap.add_argument("--pictures", metavar="FOLDER",
                    help="also save a viewable PNG of each picture inside the files, and of PDF pages that are scans "
                         "or carry pictures, in this folder, so that you can look at them")
    ap.add_argument("--pages", metavar="LIST", help='with --pictures, for PDFs: the pages to save, "1-5,9" or "all"')
    a = ap.parse_args(argv)
    global FULL, SHEETS
    FULL = a.full
    SHEETS = {s.strip().lower() for s in a.sheet} if a.sheet else None
    if a.pages and not a.pictures:
        ap.error("--pages needs --pictures <folder>")
    PICS["dir"] = os.path.abspath(a.pictures) if a.pictures else None
    PICS["pages"] = parse_pages(a.pages) if a.pages else None
    for src in a.paths:
        if PICS["dir"] and os.path.isdir(src) and os.path.commonpath([os.path.abspath(src), PICS["dir"]]) == os.path.abspath(src):
            ap.error("--pictures must not be inside an input folder (inputs are read-only)")
    flags = (" --full" if FULL else "") + ("".join(' --sheet "%s"' % s for s in a.sheet) if a.sheet else "")

    jobs, used, missing = [], set(), 0  # (source file, relative name for output)
    for p in a.paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in sorted(files):
                    if f.startswith("~$") or f.lower() in ("desktop.ini", "thumbs.db", ".ds_store"):
                        continue   # Office lock files and system files, not documents
                    full = os.path.join(root, f)
                    jobs.append((full, os.path.relpath(full, p)))
        elif os.path.isfile(p):
            rel, k = os.path.basename(p), 2
            while rel.lower() in used:   # two files with the same name from different folders
                rel, k = "%s (%d)%s" % (os.path.splitext(os.path.basename(p))[0], k, os.path.splitext(p)[1]), k + 1
            used.add(rel.lower())
            jobs.append((p, rel))
        else:
            print("not found: %s" % p, file=sys.stderr)
            missing += 1

    if not a.out:
        if len(jobs) != 1:
            ap.error("use --out <folder> when reading a folder or several files")
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write("### %s | office_to_text.py%s\n%s" % (jobs[0][0], flags, extract(jobs[0][0], jobs[0][1])))
        warn_if_cut()
        return 1 if missing else 0

    out_root = os.path.abspath(a.out)
    for src in a.paths:
        if os.path.isdir(src) and os.path.commonpath([os.path.abspath(src), out_root]) == os.path.abspath(src):
            ap.error("--out must not be inside an input folder (inputs are read-only)")
    n = 0
    for src, rel in jobs:
        dest = os.path.join(out_root, rel + ".txt")
        os.makedirs(_long(os.path.dirname(dest)), exist_ok=True)
        with open(_long(dest), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("### %s | office_to_text.py%s\n%s" % (src, flags, extract(src, rel)))
        n += 1
    print("written: %d text file(s) to %s" % (n, out_root))
    warn_if_cut()
    return 1 if missing else 0


def warn_if_cut():
    if CUT["files"]:
        print("!!! TRUNCATED: %d Excel file(s) were only partly read (summary mode; see the '!!! TRUNCATED' line at "
              "the top of each). Re-run with --full before checking values." % CUT["files"], file=sys.stderr)
    if CUT["flagged"]:
        print("!!! NOT READ / PARTIAL: %d file(s) have content that is not (fully) in the text. See the '!!!' lines "
              "at the top of each, and treat that content as unverified." % CUT["flagged"], file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
