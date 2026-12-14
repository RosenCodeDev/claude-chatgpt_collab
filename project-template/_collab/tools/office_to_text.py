"""office_to_text.py: read Office, PDF and legacy files as plain text, READ-ONLY and with no network.

This is the vetted way to read documents on a locked-down computer. Don't write your own extractor, and never
compile one (that is what security tools flag). Generalised from a text-cache script tested on Windows 11.

Run with the approved Python (see the machine profile), always with -B:
    python -B office_to_text.py <file>                      -> prints the text
    python -B office_to_text.py <file or folder> ... --out <folder>
                                                            -> writes one <name>.txt per file, mirroring subfolders
    add --full                                              -> Excel: EVERY row and full cell values (no cut-offs)

Two modes for Excel (Word, PowerPoint, PDF and the rest are always read in full):
  default (summary) : good for "what is this file?"; long sheets and long cells are cut off, and the output then
                      starts with a "!!! TRUNCATED" line (also printed to the screen).
  --full            : use it whenever numbers or values must be checked against the source.

Per format:
  Excel .xlsx/.xlsm : sheet by sheet: name, state, used range, non-empty cell and row counts, then the rows with
                      cell refs and values (formulas as =F -> value). Default: the first 30 non-empty rows, cells
                      cut at 100 characters, then up to 150 further distinct text values. --full: every row, whole.
  Excel .xls        : same layout, from a pure-Python BIFF8 reader.
  Word .docx/.dotx  : body in document order, headings marked [H1]..[Title], tables as | cell | cell |,
                      then headers, footers, footnotes, endnotes and comments.
  PowerPoint .pptx  : slides in presentation order, each followed by its speaker notes.
  Visio .vsdx       : text of every page.
  .doc -> antiword; .pdf -> pdftotext -layout (both ship with Git for Windows);
  .ppt/.msg/.rtf and anything else -> printable ASCII and UTF-16LE runs.
  All OOXML: docProps/core.xml first.

Safety: source files are opened read-only (zipfile / open(..., "rb")); the XML parser has network access and
entity resolution switched off; the only external programs are the installed antiword and pdftotext.
"""
import argparse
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
FULL = False          # set by --full: no row limit and no cell cut-off
CUT = {"files": 0}    # how many files had something cut off in summary mode

PARSER = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True, recover=True)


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


class Sheet:
    def __init__(self, name, kind="worksheet"):
        self.name, self.kind, self.ref, self.rows = name, kind, "", {}

    def set(self, r, c, v):
        if v is None or str(v).strip() == "":
            return
        self.rows.setdefault(r, {})[c] = str(v)


def render(sheets, note=None):
    out = ["--- workbook: %d sheet(s): %s" % (len(sheets), " | ".join(s.name for s in sheets))]
    if note:
        out.append("--- note: " + note)
    cut_sheets = []
    for sh in sheets:
        cells = sum(len(r) for r in sh.rows.values())
        out.append('=== SHEET "%s" (%s) used range %s; non-empty cells %d; non-empty rows %d'
                   % (sh.name, sh.kind, sh.ref or "n/a", cells, len(sh.rows)))
        if FULL:
            for r in sorted(sh.rows):
                row = sh.rows[r]
                out.append("R%d: %s" % (r + 1, " | ".join("%s=%s" % (col_name(c), clean(row[c])) for c in sorted(row))))
            continue
        extra, seen, long_cells = [], set(), 0
        for i, r in enumerate(sorted(sh.rows)):
            row = sh.rows[r]
            if i < MAX_ROWS:
                long_cells += sum(1 for c in row if len(row[c]) > MAX_CELL)
                out.append("R%d: %s" % (r + 1, " | ".join("%s=%s" % (col_name(c), clean(row[c])) for c in sorted(row))))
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
        if len(sh.rows) > MAX_ROWS or long_cells:
            cut_sheets.append('"%s" (%s)' % (sh.name, ", ".join(x for x in (
                "%d of %d rows shown" % (min(MAX_ROWS, len(sh.rows)), len(sh.rows)) if len(sh.rows) > MAX_ROWS else "",
                "%d long cells cut at %d characters" % (long_cells, MAX_CELL) if long_cells else "") if x)))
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


def xlsx(z):
    sst = []
    sd = xml(z, "xl/sharedStrings.xml")
    if sd is not None:
        sst = [text_of(si) for si in sd if ln(si.tag) == "si"]
    wb = xml(z, "xl/workbook.xml")
    rels = xml(z, "xl/_rels/workbook.xml.rels")
    rmap = {}
    if rels is not None:
        for r in rels:
            rmap[r.get("Id")] = resolve("xl", r.get("Target", ""))
    sheets = []
    for s in wb.iter():
        if ln(s.tag) != "sheet":
            continue
        sh = Sheet(s.get("name"))
        if s.get("state") not in (None, "visible"):
            sh.kind = "worksheet, " + s.get("state")
        sheets.append(sh)
        rid = next((v for k, v in s.attrib.items() if ln(k) == "id"), None)
        part = rmap.get(rid)
        if not part:
            continue
        if "chartsheets/" in part:
            sh.kind = "chart sheet"
            continue
        try:
            data = z.open(part)
        except KeyError:
            continue
        cur_row, cur_col = -1, -1
        for ev, el in etree.iterparse(data, events=("start", "end"), huge_tree=True, recover=True):
            name = ln(el.tag)
            if ev == "start":
                if name == "row":
                    r = el.get("r")
                    cur_row = int(r) - 1 if r else cur_row + 1
                    cur_col = -1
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
                if f is not None:
                    val = "=%s -> %s" % (f, val if val is not None else "")
                sh.set(row, col, val)
                el.clear()
            elif name == "row":
                el.clear()
    return render(sheets)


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
    return render(sheets, note)


# ---------------------------------------------------------------- DOCX
def para_text(p):
    out = []
    for n in p.iter():
        t = ln(n.tag)
        if t in ("t", "delText") and n.text:
            out.append(n.text)
        elif t == "tab":
            out.append(" ")
        elif t == "br":
            out.append(" / ")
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


def block(parent, out):
    for n in parent:
        t = ln(n.tag)
        if t == "p":
            s = para_text(n)
            if s:
                out.append(para_tag(n) + s)
        elif t == "tbl":
            out.append("[table]")
            for tr in n:
                if ln(tr.tag) != "tr":
                    continue
                cells = []
                for tc in tr:
                    if ln(tc.tag) != "tc":
                        continue
                    ps = [para_text(p) for p in tc.iter() if ln(p.tag) == "p"]
                    cells.append(" / ".join(x for x in ps if x))
                if any(cells):
                    out.append("| " + " | ".join(cells) + " |")
            out.append("[/table]")
        elif t in ("sdt", "sdtContent", "customXml", "body", "footnote", "endnote", "txbxContent", "ins", "smartTag"):
            block(n, out)


def docx(z):
    out = []
    names = z.namelist()
    parts = ["word/document.xml"] + sorted(n for n in names if re.match(r"^word/(header\d*|footer\d*|footnotes|endnotes|comments)\.xml$", n))
    for part in parts:
        d = xml(z, part)
        if d is None:
            continue
        lines = []
        if part.endswith("comments.xml"):
            for c in d:
                who = next((v for k, v in c.attrib.items() if ln(k) == "author"), "")
                ps = [para_text(p) for p in c.iter() if ln(p.tag) == "p"]
                lines.append("[comment %s] %s" % (who, " / ".join(x for x in ps if x)))
        else:
            body = next((e for e in d.iter() if ln(e.tag) == "body"), None)
            block(body if body is not None else d, lines)
        if lines:
            out.append("--- " + part)
            out += lines
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- PPTX
def a_paras(root):
    out = []
    for p in root.iter():
        if ln(p.tag) != "p" or not p.tag.startswith("{http://schemas.openxmlformats.org/drawingml"):
            continue
        txt = []
        for n in p.iter():
            t = ln(n.tag)
            if t == "fld" and n.get("type") == "slidenum":
                txt.append("\x00")
            if t == "t" and n.text:
                txt.append(n.text)
            elif t == "br":
                txt.append(" / ")
        s = "".join(x for x in txt if x != "\x00").strip()
        if s:
            out.append(s)
    return out


def pptx(z):
    pres = xml(z, "ppt/presentation.xml")
    prels = xml(z, "ppt/_rels/presentation.xml.rels")
    rmap = {r.get("Id"): resolve("ppt", r.get("Target", "")) for r in prels} if prels is not None else {}
    order = []
    for e in pres.iter():
        if ln(e.tag) == "sldId":
            rid = next((v for k, v in e.attrib.items() if ln(k) == "id" and k.startswith("{")), None)
            if rid in rmap:
                order.append(rmap[rid])
    out = ["--- slide count: %d (presentation order)" % len(order)]
    for i, sp in enumerate(order, 1):
        s = xml(z, sp)
        if s is None:
            continue
        out.append("=== SLIDE %d (%s)" % (i, sp))
        out += a_paras(s)
        rels = xml(z, posixpath.join(posixpath.dirname(sp), "_rels", posixpath.basename(sp) + ".rels"))
        if rels is None:
            continue
        for r in rels:
            if "notesSlide" in (r.get("Type", "") + r.get("Target", "")):
                nd = xml(z, resolve(posixpath.dirname(sp), r.get("Target")))
                if nd is not None:
                    notes = [x for x in a_paras(nd) if not re.fullmatch(r"\d+", x)]
                    if notes:
                        out.append("--- notes for slide %d:" % i)
                        out += notes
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


def run(exe, args):
    d = _tool_dir(exe)
    if not d:
        return ""
    env = dict(os.environ, HOME=os.environ.get("USERPROFILE", os.environ.get("HOME", "")),
               ANTIWORDHOME=os.path.join(os.path.dirname(d), "share", "antiword"))
    try:
        r = subprocess.run([os.path.join(d, exe)] + args, capture_output=True, env=env, timeout=120)
        return r.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired):
        return ""


def bin_text(path):
    with open(path, "rb") as fh:
        b = fh.read()
    asc = [m.group().decode() for m in re.finditer(rb"[\x20-\x7E]{8,}", b) if re.search(rb"[A-Za-z ]{8,}", m.group())]
    u = b[: len(b) - len(b) % 2].decode("utf-16-le", "replace")
    uni = [m.group() for m in re.finditer(r"[\x20-\x7E]{6,}", u) if re.search(r"[A-Za-z]{3,}", m.group())]
    return "--- ascii-runs\n" + "\n".join(asc) + "\n--- utf16-runs\n" + "\n".join(uni) + "\n"


def extract(path):
    """Return the text of one file (never raises; errors are reported inside the text)."""
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in (".docx", ".dotx", ".docm", ".pptx", ".pptm", ".xlsx", ".xlsm", ".vsdx"):
            with zipfile.ZipFile(path) as z:
                body = core_props(z)
                if ext.startswith(".do"):
                    body += docx(z)
                elif ext.startswith(".pp"):
                    body += pptx(z)
                elif ext.startswith(".xl"):
                    body += xlsx(z)
                else:
                    for n in sorted(n for n in z.namelist() if re.match(r"^visio/pages/page\d+\.xml$", n)):
                        body += "--- %s\n%s\n" % (n, "\n".join(x for x in (t.strip() for t in etree.fromstring(z.read(n), PARSER).itertext()) if x))
        elif ext == ".xls":
            body = xls(path)
        elif ext == ".doc":
            body = run("antiword.exe" if os.name == "nt" else "antiword", [path]) or bin_text(path)
        elif ext == ".pdf":
            body = run("pdftotext.exe" if os.name == "nt" else "pdftotext", ["-layout", path, "-"])
            if not body.strip():
                body = "(no text layer: scanned PDF or no pdftotext; treat as UNREADABLE)\n"
        elif ext in (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff"):
            body = "(image file: view it directly if your tool can show images)\n"
        elif ext in (".txt", ".md", ".csv", ".tsv", ".json", ".xml", ".html", ".htm"):
            with open(path, "rb") as fh:
                body = fh.read().decode("utf-8", "replace")
        else:
            body = bin_text(path)
    except Exception as e:  # keep going; the error is visible in the output
        body = "!!! extraction error: %r\n" % (e,)
    return body


def _long(p):
    """Get around the Windows 260-character path limit when writing."""
    p = os.path.abspath(p)
    prefix = "\\\\?\\"  # the Windows long-path prefix: two backslashes, a question mark, one backslash
    if os.name == "nt" and len(p) >= 240 and not p.startswith(prefix):
        # realpath expands 8.3 short names (e.g. PROGRA~1), which the long-path form does not accept
        return prefix + os.path.realpath(p)
    return p


def main():
    ap = argparse.ArgumentParser(description="Read Office/PDF/legacy files as text (read-only, no network).")
    ap.add_argument("paths", nargs="+", help="files or folders to read")
    ap.add_argument("--out", help="folder for the .txt files (required for folders or several files)")
    ap.add_argument("--full", action="store_true",
                    help="Excel: every row and full cell values (use it whenever values are checked)")
    a = ap.parse_args()
    global FULL
    FULL = a.full

    jobs = []  # (source file, relative name for output)
    for p in a.paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in sorted(files):
                    full = os.path.join(root, f)
                    jobs.append((full, os.path.relpath(full, p)))
        elif os.path.isfile(p):
            jobs.append((p, os.path.basename(p)))
        else:
            print("not found: %s" % p, file=sys.stderr)

    if not a.out:
        if len(jobs) != 1:
            ap.error("use --out <folder> when reading a folder or several files")
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write("### %s | office_to_text.py%s\n%s" % (jobs[0][0], " --full" if FULL else "", extract(jobs[0][0])))
        warn_if_cut()
        return

    out_root = os.path.abspath(a.out)
    for src in a.paths:
        if os.path.isdir(src) and os.path.commonpath([os.path.abspath(src), out_root]) == os.path.abspath(src):
            ap.error("--out must not be inside an input folder (inputs are read-only)")
    n = 0
    for src, rel in jobs:
        dest = os.path.join(out_root, rel + ".txt")
        os.makedirs(_long(os.path.dirname(dest)), exist_ok=True)
        with open(_long(dest), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("### %s | office_to_text.py%s\n%s" % (src, " --full" if FULL else "", extract(src)))
        n += 1
    print("written: %d text file(s) to %s" % (n, out_root))
    warn_if_cut()


def warn_if_cut():
    if CUT["files"]:
        print("!!! TRUNCATED: %d Excel file(s) were only partly read (summary mode; see the '!!! TRUNCATED' line at "
              "the top of each). Re-run with --full before checking values." % CUT["files"], file=sys.stderr)


if __name__ == "__main__":
    main()
