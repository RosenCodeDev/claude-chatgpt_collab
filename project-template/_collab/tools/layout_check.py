#!/usr/bin/env python3
"""layout_check.py: looks for layout problems in a finished deck, document or workbook WITHOUT drawing it.

  python -B layout_check.py <file or folder> [more ...] [--min-font 10] [--out report.txt]

This laptop has no program that can draw a PowerPoint, Word or Excel file as a picture, so nobody (no AI either)
can see the finished pages. This tool measures instead: it reads the positions, sizes, fonts and text of every
shape and estimates what will not fit. It only reads the file and makes no network connection.

  PowerPoint (.pptx)  text that probably does not fit in its box or runs off the slide; tables that grow past
                      the slide; text, pictures, charts and tables that overlap; things outside the slide;
                      empty placeholders; leftover text (TBD, lorem ipsum, "Click to add"); very small text;
                      stretched pictures; slides without a title.
  Word (.docx)        tables and pictures wider than the page's text area; empty headings and skipped heading
                      levels; "Error! Reference source not found"; a table of contents that was never filled;
                      leftover text; tracked changes, comments and highlighting still in the file.
  Excel (.xlsx)       formulas without a saved result; error values; numbers and dates too wide for their column
                      (they show as #####); text cut off by the next cell; empty sheets.
  PDF                 text that runs off a page; empty pages. For the look itself, make pictures of the pages
                      and look at them:  office_to_text.py <file> --pictures <folder> --pages all

  PROBLEM = very likely real: fix it, or explain it in the handoff.     CHECK = look at it and decide.
  These are ESTIMATES (text is measured with the fonts on this computer, not drawn). A clean result does not
  prove the layout is right, and a chart or SmartArt cannot be checked at all. A person must still look.

Exit code: 0 = no PROBLEM line, 1 = at least one PROBLEM, 2 = a file could not be checked.
"""
import argparse
import os
import re
import sys

from lxml import etree

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
EMU_PT = 12700.0
EMU_CM = 360000.0
KINDS = {".pptx": "pptx", ".pptm": "pptx", ".ppsx": "pptx", ".docx": "docx", ".docm": "docx",
         ".xlsx": "xlsx", ".xlsm": "xlsx", ".pdf": "pdf"}
LEFTOVER = re.compile(r"lorem ipsum|click to (?:add|edit)|placeholder text|(?-i:\bT(?:BD|BC|ODO)\b)|(?-i:\bX{3,}\b)"
                      r"|\[(?:insert|placeholder|your |to be |add )[^\]]{0,60}\]|<<[^<>]{1,60}>>", re.I)
WORD_ERRORS = re.compile(r"Error! (?:Reference source not found|Bookmark not defined|No text of specified style"
                         r"|Not a valid [a-z ]+|Unknown [a-z ]+)[^.]{0,40}\.?", re.I)
MASTER_TYPE = {"title": "title", "ctrTitle": "title", "dt": "dt", "ftr": "ftr", "sldNum": "sldNum"}
FURNITURE = ("dt", "ftr", "sldNum", "hdr")


# ---------------------------------------------------------------- small helpers
def local(el):
    return el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""


def first_attr(els, name):
    for e in els:
        if e is not None and e.get(name) is not None:
            return e.get(name)
    return None


def cm(emu):
    return "%.1f cm" % (emu / EMU_CM)


def short(text, n=48):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def ranges(nums):
    out, nums = [], sorted(set(nums))
    i = 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(str(nums[i]) if i == j else "%d-%d" % (nums[i], nums[j]))
        i = j + 1
    return ", ".join(out)


def inter(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


def area(a):
    return max(a[2] - a[0], 0.0) * max(a[3] - a[1], 0.0)


class Report:
    def __init__(self, name):
        self.name, self.lines, self.problems, self.checks, self.failed = name, [], 0, 0, False

    def say(self, text):
        self.lines.append(text)

    def add(self, level, msg):
        if level == "PROBLEM":
            self.problems += 1
        else:
            self.checks += 1
        self.lines.append("  %-8s %s" % (level, msg))

    def fail(self, why):
        self.failed = True
        self.lines.append("  NOT CHECKED: %s" % why)

    def result(self):
        if self.failed:
            return "RESULT %s: NOT CHECKED" % self.name
        return "RESULT %s: %d PROBLEM · %d CHECK" % (self.name, self.problems, self.checks)


# ---------------------------------------------------------------- measuring text
def rough(text, bold):
    """Width of a text in 'font sizes' when no font file can be used."""
    w = 0.0
    for ch in text:
        if ch in "iljtfrI.,;:'|!()[] ":
            w += 0.3
        elif ch in "mwMW@%":
            w += 0.87
        elif ord(ch) > 0x2E80:
            w += 1.0
        elif ch.isupper() or ch.isdigit():
            w += 0.62
        else:
            w += 0.52
    return w * (1.07 if bold else 1.0)


class Fonts:
    """Measures text with the font files already on this computer (read-only). Falls back to Arial, then to
    an average letter width."""
    MAP = {"arial": ("arial.ttf", "arialbd.ttf"), "calibri": ("calibri.ttf", "calibrib.ttf"),
           "calibri light": ("calibril.ttf", "calibril.ttf"), "times new roman": ("times.ttf", "timesbd.ttf"),
           "segoe ui": ("segoeui.ttf", "segoeuib.ttf"), "verdana": ("verdana.ttf", "verdanab.ttf"),
           "tahoma": ("tahoma.ttf", "tahomabd.ttf"), "georgia": ("georgia.ttf", "georgiab.ttf"),
           "cambria": ("cambria.ttc", "cambriab.ttf"), "consolas": ("consola.ttf", "consolab.ttf"),
           "courier new": ("cour.ttf", "courbd.ttf"), "trebuchet ms": ("trebuc.ttf", "trebucbd.ttf"),
           "century gothic": ("gothic.ttf", "gothicb.ttf"), "garamond": ("gara.ttf", "garabd.ttf"),
           "aptos": ("aptos.ttf", "aptos-bold.ttf"), "aptos display": ("aptos-display.ttf", "aptos-display-bold.ttf")}

    def __init__(self):
        self.cache, self.index, self.missing = {}, None, set()
        try:
            from PIL import ImageFont
            self.pil = ImageFont
        except Exception:
            self.pil = None
        dirs = [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
                os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"),
                "/Library/Fonts", "/System/Library/Fonts", "/usr/share/fonts"]
        self.dirs = [d for d in dirs if d and os.path.isdir(d)]

    def _open(self, path):
        try:
            return self.pil.truetype(path, 100)
        except Exception:
            return None

    def _scan(self):
        if self.index is None:
            self.index = {}
            for d in self.dirs:
                for root, _, files in os.walk(d):
                    for f in files:
                        if f.lower().endswith((".ttf", ".otf", ".ttc")):
                            font = self._open(os.path.join(root, f))
                            if font is None:
                                continue
                            family, style = font.getname()
                            style = (style or "").lower()
                            if "italic" in style or "oblique" in style:
                                continue
                            self.index.setdefault(((family or "").lower(), "bold" in style), os.path.join(root, f))
        return self.index

    def load(self, face, bold):
        key = ((face or "").strip().lower(), bool(bold))
        if key in self.cache:
            return self.cache[key]
        font = None
        if self.pil is not None and key[0]:
            names = self.MAP.get(key[0])
            if names:
                for d in self.dirs:
                    path = os.path.join(d, names[1 if bold else 0])
                    if os.path.isfile(path):
                        font = self._open(path)
                        break
            if font is None:
                idx = self._scan()
                path = idx.get(key) or idx.get((key[0], False))
                font = self._open(path) if path else None
            if font is None:
                self.missing.add(face.strip())
        if font is None and key[0] != "arial" and self.pil is not None:
            font = self.load("Arial", bold)
        self.cache[key] = font
        return font

    def width(self, text, face, bold, size):
        font = self.load(face, bold)
        if font is not None:
            try:
                return font.getlength(text) * size / 100.0
            except Exception:
                pass
        return rough(text, bold) * size


def wrap_runs(runs, avail, fonts):
    """runs: (text, face, bold, size) or None for a line break. Returns (number of lines, widest line) in points.
    avail None = no wrapping."""
    lines, cur, gap, widest = 1, 0.0, 0.0, 0.0
    for r in runs:
        if r is None:
            widest, lines, cur, gap = max(widest, cur), lines + 1, 0.0, 0.0
            continue
        text, face, bold, size = r
        for m in re.finditer(r"\S+|\s+", text):
            tok = m.group(0)
            w = fonts.width(tok, face, bold, size)
            if tok.isspace():
                gap += w if cur > 0 else 0.0
                continue
            if avail is not None and cur > 0 and cur + gap + w > avail:
                widest, lines, cur, gap = max(widest, cur), lines + 1, 0.0, 0.0
            if avail is not None and w > avail:
                extra = int(w // avail)
                lines, widest, cur, gap = lines + extra, max(widest, avail), w - extra * avail, 0.0
            else:
                cur, gap = cur + gap + w, 0.0
    return lines, max(widest, cur)


def run_style(rPr, styles, theme, is_title):
    srcs = [rPr] + [s.find(A + "defRPr") for s in styles]
    sz = first_attr(srcs, "sz")
    size = int(sz) / 100.0 if sz else 18.0
    bold = first_attr(srcs, "b") in ("1", "true")
    face = None
    for s in srcs:
        lat = s.find(A + "latin") if s is not None else None
        if lat is not None and lat.get("typeface"):
            face = lat.get("typeface")
            break
    if face == "+mj-lt" or (face is None and is_title):
        face = theme[0]
    elif face is None or face.startswith("+"):
        face = theme[1]
    return size, bold, face


def spacing(srcs, tag):
    for e in srcs:
        s = e.find(A + tag) if e is not None else None
        if s is not None:
            pct, pt = s.find(A + "spcPct"), s.find(A + "spcPts")
            if pct is not None:
                return "pct", int(pct.get("val", "100000").rstrip("%")) / 100000.0
            if pt is not None:
                return "pts", int(pt.get("val", "0")) / 100.0
    return None


def measure(tx, levels, avail, fonts, theme, is_title=False, scale=1.0, reduce=0.0, wrap=True):
    """Estimated height and widest line (points) of a text body, its smallest font size and its text."""
    res = {"h": 0.0, "w": 0.0, "min": None, "align": set(), "text": []}
    first = True
    for p in tx.findall(A + "p"):
        pPr = p.find(A + "pPr")
        lvl = int(pPr.get("lvl", "0")) if pPr is not None else 0
        styles = levels(lvl)
        srcs = [pPr] + styles
        mar = max(int(first_attr(srcs, "marL") or 0), 0) / EMU_PT
        res["align"].add(first_attr(srcs, "algn") or "l")
        runs, words = [], []
        for node in p:
            if node.tag in (A + "r", A + "fld"):
                t = node.find(A + "t")
                text = (t.text or "") if t is not None else ""
                size, bold, face = run_style(node.find(A + "rPr"), styles, theme, is_title)
                if text.strip():
                    res["min"] = size if res["min"] is None else min(res["min"], size)
                    words.append(text)
                runs.append((text, face, bold, size * scale))
            elif node.tag == A + "br":
                runs.append(None)
        sizes = [r[3] for r in runs if r and r[0]]
        if sizes:
            pmax = max(sizes)
        else:
            pmax = run_style(p.find(A + "endParaRPr"), styles, theme, is_title)[0] * scale
        n, widest = wrap_runs(runs, max(avail - mar, 1.0) if wrap else None, fonts)
        line = 1.2 * pmax
        ls = spacing(srcs, "lnSpc")
        if ls:
            line = 1.2 * pmax * max(ls[1] - reduce, 0.1) if ls[0] == "pct" else ls[1]
        elif reduce:
            line *= 1.0 - reduce
        h = n * line
        for tag in ("spcBef", "spcAft"):
            s = None if (tag == "spcBef" and first) else spacing(srcs, tag)
            if s:
                h += s[1] * pmax * 1.2 if s[0] == "pct" else s[1]
        res["h"] += h
        res["w"] = max(res["w"], widest + mar)
        if words:
            res["text"].append("".join(words))
        first = False
    res["text"] = " ".join(res["text"])
    return res


# ---------------------------------------------------------------- PowerPoint
def ph_info(el):
    for nv in el:
        if local(nv).startswith("nv"):
            ph = nv.find(P + "nvPr/" + P + "ph")
            if ph is not None:
                return ph.get("type", "obj"), ph.get("idx", "0")
    return None


def placeholders(root):
    tree = root.find(P + "cSld/" + P + "spTree")
    out = []
    for el in (tree if tree is not None else []):
        info = ph_info(el) if isinstance(el.tag, str) else None
        if info:
            out.append((info[0], info[1], el))
    return out


def theme_fonts(master):
    try:
        for rel in master.part.rels.values():
            if rel.reltype.endswith("/theme"):
                fs = etree.fromstring(rel.target_part.blob).find(".//" + A + "fontScheme")
                return (fs.find(A + "majorFont/" + A + "latin").get("typeface") or None,
                        fs.find(A + "minorFont/" + A + "latin").get("typeface") or None)
    except Exception:
        pass
    return (None, None)


class SlideStyles:
    """Where a shape's text settings come from: the shape, then its placeholder on the layout, then on the
    master, then the master's text styles, then the deck's default."""

    def __init__(self, slide, deck_default, cache):
        layout = slide.slide_layout
        master = layout.slide_master
        self.lay = placeholders(layout._element)
        self.mas = placeholders(master._element)
        self.tx = master._element.find(P + "txStyles")
        self.deck = deck_default
        if id(master) not in cache:
            cache[id(master)] = theme_fonts(master)
        self.theme = cache[id(master)]

    def sources(self, el):
        info, chain, style = ph_info(el), [el], None
        if info:
            typ, idx = info
            lay = next((e for t, i, e in self.lay if i == idx), None)
            if lay is None:
                lay = next((e for t, i, e in self.lay if t == typ), None)
            mt = MASTER_TYPE.get(typ, "body")
            mas = next((e for t, i, e in self.mas if t == mt), None)
            chain += [x for x in (lay, mas) if x is not None]
            if self.tx is not None:
                style = self.tx.find(P + {"title": "titleStyle", "body": "bodyStyle"}.get(mt, "otherStyle"))
        return info, chain, style

    def levels(self, chain, style):
        def at(lvl):
            tag, out = A + "lvl%dpPr" % (min(lvl, 8) + 1), []
            for el in chain:
                ls = el.find(P + "txBody/" + A + "lstStyle")
                if ls is not None and ls.find(tag) is not None:
                    out.append(ls.find(tag))
            for src in (style, self.deck):
                if src is not None and src.find(tag) is not None:
                    out.append(src.find(tag))
            return out
        return at


def leaves(shapes, tf, out):
    """Every shape that is not a group, with the transform that places it on the slide."""
    for sh in shapes:
        el = sh._element
        if local(el) == "grpSp":
            xf = el.find(P + "grpSpPr/" + A + "xfrm")
            ntf = tf
            try:
                off, ext = xf.find(A + "off"), xf.find(A + "ext")
                cho, che = xf.find(A + "chOff"), xf.find(A + "chExt")
                kx = int(ext.get("cx")) / float(che.get("cx"))
                ky = int(ext.get("cy")) / float(che.get("cy"))
                ntf = (tf[0] * kx, tf[1] * ky,
                       tf[2] + tf[0] * (int(off.get("x")) - int(cho.get("x")) * kx),
                       tf[3] + tf[1] * (int(off.get("y")) - int(cho.get("y")) * ky))
            except Exception:
                pass
            leaves(sh.shapes, ntf, out)
        else:
            out.append((sh, tf))


def visible_box(el):
    sp = el.find(P + "spPr")
    if sp is None:
        return False
    if sp.find(A + "noFill") is None and (el.find(P + "style") is not None or any(
            sp.find(A + t) is not None for t in ("solidFill", "gradFill", "pattFill", "blipFill"))):
        return True
    ln = sp.find(A + "ln")
    return ln is not None and ln.find(A + "noFill") is None and len(ln) > 0


def table_heights(tbl, fonts, theme, found):
    """(height as drawn, height once every row has grown to fit its text) in EMU; collects text and font sizes."""
    grid = [int(g.get("w", "0")) for g in (tbl.find(A + "tblGrid") if tbl.find(A + "tblGrid") is not None else [])]
    drawn = grown = 0.0
    for tr in tbl.findall(A + "tr"):
        h, need, col = int(tr.get("h", "0")), 0.0, 0
        for tc in tr.findall(A + "tc"):
            span = int(tc.get("gridSpan", "1"))
            w = sum(grid[col:col + span])
            col += span
            tx = tc.find(A + "txBody")
            if tc.get("hMerge") or tc.get("vMerge") or tx is None:
                continue
            pr = tc.find(A + "tcPr")
            mg = [int(pr.get(k, d)) if pr is not None else d
                  for k, d in (("marL", 91440), ("marR", 91440), ("marT", 45720), ("marB", 45720))]
            m = measure(tx, lambda lvl: [], max(w - mg[0] - mg[1], EMU_PT) / EMU_PT, fonts, theme)
            if m["text"]:
                found["text"].append(m["text"])
                found["min"] = m["min"] if found["min"] is None else min(found["min"], m["min"])
            if int(tc.get("rowSpan", "1")) == 1:
                need = max(need, m["h"] * EMU_PT + mg[2] + mg[3])
        drawn += h
        grown += max(h, need)
    return drawn, grown


def text_extent(rect, ins, m, wrap, anchor, cols):
    x0, y0, x1, y1 = rect
    h = m["h"] * EMU_PT / cols
    w = m["w"] * EMU_PT
    inner = (x0 + ins[0], x1 - ins[2])
    if wrap:
        w = min(w, inner[1] - inner[0]) if cols == 1 else inner[1] - inner[0]
    al = next(iter(m["align"])) if len(m["align"]) == 1 else None
    if al == "l":
        ex = (inner[0], inner[0] + w)
    elif al == "r":
        ex = (inner[1] - w, inner[1])
    elif al == "ctr":
        ex = ((inner[0] + inner[1] - w) / 2.0, (inner[0] + inner[1] + w) / 2.0)
    else:
        ex = (inner[0], inner[1] if wrap else inner[0] + w)
    if anchor == "ctr":
        mid = (y0 + ins[1] + y1 - ins[3]) / 2.0
        ey = (mid - h / 2.0, mid + h / 2.0)
    elif anchor == "b":
        ey = (y1 - ins[3] - h, y1 - ins[3])
    else:
        ey = (y0 + ins[1], y0 + ins[1] + h)
    return (ex[0], ey[0], ex[1], ey[1])


def check_pptx(src, rep, opt, fonts):
    from pptx import Presentation
    prs = Presentation(src)
    SW, SH = float(prs.slide_width), float(prs.slide_height)
    deck_default = prs.part._element.find(P + "defaultTextStyle")
    cache, clean, untitled = {}, [], []
    unchecked = {"chart": [], "SmartArt or embedded object": [], "rotated or vertical text": []}
    n_slides = len(prs.slides)
    rep.say("=== layout check: %s · %d slide(s) · %s x %s" % (rep.name, n_slides, cm(SW), cm(SH)))
    for n, slide in enumerate(prs.slides, start=1):
        st = SlideStyles(slide, deck_default, cache)
        found, items, small, title = [], [], [], ""
        flat = []
        leaves(slide.shapes, (1.0, 1.0, 0.0, 0.0), flat)
        for sh, tf in flat:
            el = sh._element
            kind = local(el)
            name = "'%s'" % (sh.name or kind)
            info, chain, style = st.sources(el)
            is_title = bool(info) and MASTER_TYPE.get(info[0]) == "title"
            tx = el.find(P + "txBody")
            raw = "".join(t.text or "" for t in tx.iter(A + "t")) if tx is not None else ""
            if is_title and raw.strip():
                title = title or short(raw, 60)
            # ---- placeholders left empty
            if info and kind == "sp" and info[0] not in FURNITURE and not raw.strip():
                found.append(("PROBLEM", "the title placeholder is empty" if is_title else
                              "empty placeholder %s: fill it or delete it (it shows as 'Click to add ...' when the deck is opened)" % name))
                continue
            if kind == "cxnSp":
                continue
            try:
                box = (sh.left, sh.top, sh.width, sh.height)
            except Exception:
                box = (None,) * 4
            if None in box:
                continue
            x0 = tf[2] + tf[0] * box[0]
            y0 = tf[3] + tf[1] * box[1]
            w, h = tf[0] * box[2], tf[1] * box[3]
            rot = (getattr(sh, "rotation", 0.0) or 0.0) % 180.0
            turned = False
            if abs(rot - 90.0) < 1.0:
                x0, y0, w, h = x0 + (w - h) / 2.0, y0 + (h - w) / 2.0, h, w
            elif 1.0 < rot < 179.0:
                turned = True
            rect = (x0, y0, x0 + w, y0 + h)
            tol = (SW * 0.005, SH * 0.005)
            outside = rect[2] <= 0 or rect[0] >= SW or rect[3] <= 0 or rect[1] >= SH
            beyond = [s for s, c in (("left", rect[0] < -tol[0]), ("right", rect[2] > SW + tol[0]),
                                     ("top", rect[1] < -tol[1]), ("bottom", rect[3] > SH + tol[1])) if c]
            label = name
            # ---- text shapes
            if kind == "sp":
                if not raw.strip():
                    continue
                label = "%s (\"%s\")" % (name, short(raw))
                if LEFTOVER.search(raw):
                    found.append(("PROBLEM", "leftover text \"%s\" in %s" % (LEFTOVER.search(raw).group(0), label)))
                if outside:
                    found.append(("PROBLEM", "%s is completely outside the slide: it will not show" % label))
                    continue
                bps = [b for b in (c.find(P + "txBody/" + A + "bodyPr") for c in chain) if b is not None]
                vert = first_attr(bps, "vert")
                if turned or vert not in (None, "horz"):
                    unchecked["rotated or vertical text"].append(n)
                    items.append({"kind": "text", "label": label, "ext": rect, "box": rect})
                    continue
                ins = [int(first_attr(bps, k) or d) * s for k, d, s in
                       (("lIns", 91440, tf[0]), ("tIns", 45720, tf[1]), ("rIns", 91440, tf[0]), ("bIns", 45720, tf[1]))]
                wrap = (first_attr(bps, "wrap") or "square") != "none"
                anchor = first_attr(bps, "anchor") or "t"
                cols = max(int(first_attr(bps, "numCol") or 1), 1)
                fit = next((c for b in bps for c in b if local(c) in ("normAutofit", "spAutoFit", "noAutofit")), None)
                scale = reduce = 0.0
                if fit is not None and local(fit) == "normAutofit":
                    scale = int(fit.get("fontScale", "100000").rstrip("%")) / 100000.0
                    reduce = int(fit.get("lnSpcReduction", "0").rstrip("%")) / 100000.0
                avail_w = max(w - ins[0] - ins[2], EMU_PT) / EMU_PT / cols
                avail_h = max(h - ins[1] - ins[3], EMU_PT) / EMU_PT
                m = measure(tx, st.levels(chain, style), avail_w, fonts, st.theme, is_title, scale or 1.0, reduce, wrap)
                if m["min"] is not None and m["min"] < opt.min_font:
                    small.append((m["min"], name))
                ratio = m["h"] / cols / avail_h
                ext = text_extent(rect, ins, m, wrap, anchor, cols)
                off = [s for s, c in (("left", ext[0] < -tol[0]), ("right", ext[2] > SW + tol[0]),
                                      ("top", ext[1] < -tol[1]), ("bottom", ext[3] > SH + tol[1])) if c]
                shrink = (" (shrink-to-fit is on, but PowerPoint only works the shrink out when the text is edited)"
                          if fit is not None and local(fit) == "normAutofit" and not fit.get("fontScale") else "")
                seen = visible_box(el)
                if off:
                    found.append(("PROBLEM", "text probably runs off the %s of the slide: %s%s" % (" and ".join(off), label, shrink)))
                elif wrap and ratio > 1.15:
                    found.append(("PROBLEM" if seen else "CHECK", "text probably does not fit in its box (needs about %d%% of the box height): %s%s"
                                  % (round(ratio * 100), label, shrink) if seen else
                                  "text is longer than its box (about %d%% of the box height) and spills %s it: %s%s"
                                  % (round(ratio * 100), {"b": "above", "ctr": "above and below"}.get(anchor, "below"), label, shrink)))
                elif not wrap and seen and m["w"] > avail_w * 1.15:
                    found.append(("PROBLEM", "text is wider than its box and the box does not wrap lines (about %d%% of the box width): %s"
                                  % (round(m["w"] / avail_w * 100), label)))
                elif wrap and ratio > 1.0:
                    found.append(("CHECK", "tight fit (about %d%% of the box height): %s" % (round(ratio * 100), label)))
                items.append({"kind": "text", "label": label, "ext": ext, "box": rect})
                continue
            # ---- pictures, charts, tables, other frames
            what = "picture"
            if kind == "graphicFrame":
                what = "chart" if getattr(sh, "has_chart", False) else "table" if getattr(sh, "has_table", False) else "object"
            elif kind != "pic":
                continue
            label = "%s %s" % (what, name)
            if outside:
                found.append(("PROBLEM", "%s is completely outside the slide: it will not show" % label))
                continue
            if what == "table":
                tfound = {"text": [], "min": None}
                drawn, grown = table_heights(el.find(".//" + A + "tbl"), fonts, st.theme, tfound)
                for t in tfound["text"]:
                    if LEFTOVER.search(t):
                        found.append(("PROBLEM", "leftover text \"%s\" in %s" % (LEFTOVER.search(t).group(0), label)))
                        break
                if tfound["min"] is not None and tfound["min"] < opt.min_font:
                    small.append((tfound["min"], name))
                if grown > drawn * 1.02:
                    rect = (rect[0], rect[1], rect[2], rect[1] + grown)
                    if rect[3] > SH + tol[1]:
                        found.append(("PROBLEM", "%s probably runs off the bottom of the slide: its rows grow to fit their text (about %s tall, drawn as %s)"
                                      % (label, cm(grown), cm(drawn))))
                        beyond = [s for s in beyond if s != "bottom"]
                    elif grown > drawn * 1.1:
                        found.append(("CHECK", "%s will be taller than drawn, because its rows grow to fit their text (about %s instead of %s)"
                                      % (label, cm(grown), cm(drawn))))
            elif what == "chart":
                unchecked["chart"].append(n)
            elif what == "object":
                unchecked["SmartArt or embedded object"].append(n)
            if beyond:
                found.append(("CHECK" if what == "picture" else "PROBLEM", "%s reaches past the %s of the slide%s"
                              % (label, " and ".join(beyond), ": that part is cut off" if what == "picture" else "")))
            if what == "picture" and not turned:
                try:
                    pw, phh = sh.image.size
                    nat = (pw * (1 - sh.crop_left - sh.crop_right)) / float(phh * (1 - sh.crop_top - sh.crop_bottom))
                    dif = (w / h) / nat
                    if abs(dif - 1.0) > 0.05:
                        found.append(("CHECK", "%s looks %s (drawn %d%% %s than its natural shape)"
                                      % (label, "stretched sideways" if dif > 1 else "squashed sideways",
                                         round(abs(dif - 1) * 100), "wider" if dif > 1 else "narrower")))
                except Exception:
                    pass
            items.append({"kind": what, "label": label, "ext": rect, "box": rect})
        # ---- overlaps
        over = []
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                common = inter(a["ext"], b["ext"])
                least = min(area(a["ext"]), area(b["ext"]))
                if least <= 0 or common / least < 0.10:
                    continue
                if a["kind"] == "text" and b["kind"] == "text":
                    over.append(("PROBLEM", "the text of %s and of %s probably overlap" % (a["label"], b["label"])))
                elif "text" in (a["kind"], b["kind"]):
                    t, o = (a, b) if a["kind"] == "text" else (b, a)
                    if inter(t["ext"], o["box"]) / area(t["ext"]) < 0.95:
                        over.append(("CHECK", "%s partly overlaps the %s" % (t["label"], o["label"])))
                elif common / least < 0.95:
                    over.append(("CHECK", "the %s and the %s overlap" % (a["label"], b["label"])))
        found += over[:6]
        if len(over) > 6:
            found.append(("CHECK", "%d more overlap(s) on this slide" % (len(over) - 6)))
        if small:
            small.sort()
            found.append(("CHECK", "text smaller than %g pt: %s" % (opt.min_font, ", ".join(
                "%g pt in %s" % s for s in small[:4]) + (" and %d more" % (len(small) - 4) if len(small) > 4 else ""))))
        if not title:
            untitled.append(n)
        hidden = " (hidden slide)" if slide._element.get("show") in ("0", "false") else ""
        if found:
            rep.say("slide %d%s%s" % (n, " \"%s\"" % title if title else "", hidden))
            for level, msg in found:
                rep.add(level, msg)
        else:
            clean.append(n)
    if untitled and len(untitled) < n_slides:
        rep.say("deck")
        rep.add("CHECK", "no text in a title placeholder on slide(s) %s (the other slides have one)" % ranges(untitled))
    if clean:
        rep.say("nothing found on slide(s): %s" % ranges(clean))
    left = ["%d %s(s) on slide(s) %s" % (len(v), k, ranges(v)) for k, v in unchecked.items() if v]
    if left:
        rep.say("cannot be checked by script, look at them: " + "; ".join(left))
    if fonts.missing:
        rep.say("font(s) not on this computer, measured with Arial instead (rougher estimates): %s" % ", ".join(sorted(fonts.missing)))
        fonts.missing.clear()


# ---------------------------------------------------------------- Word
def check_docx(src, rep, opt, fonts):
    import docx
    doc = docx.Document(src)
    rep.say("=== layout check: %s" % rep.name)
    widths, heights = [], []
    for sec in doc.sections:
        pw, ph_ = sec.page_width or 7772400, sec.page_height or 10058400
        widths.append(pw - (sec.left_margin or 914400) - (sec.right_margin or 914400))
        heights.append(ph_ - (sec.top_margin or 914400) - (sec.bottom_margin or 914400))
    text_w, text_h = max(widths or [5943600]), max(heights or [8229600])
    body = doc.element.body
    # ---- text in every part
    left, errors, highlighted = [], [], 0
    for part in doc.part.package.iter_parts():
        if not re.match(r"^/word/(document|header\d*|footer\d*|footnotes|endnotes)\.xml$", str(part.partname)):
            continue
        root = body.getparent() if str(part.partname) == "/word/document.xml" else etree.fromstring(part.blob)
        for p in root.iter(W + "p"):
            text = "".join(t.text or "" for t in p.iter(W + "t"))
            if LEFTOVER.search(text):
                left.append("\"%s\" in \"%s\"" % (LEFTOVER.search(text).group(0), short(text)))
            if WORD_ERRORS.search(text):
                errors.append(short(WORD_ERRORS.search(text).group(0), 60))
        highlighted += sum(1 for r in root.iter(W + "r") if r.find(W + "rPr/" + W + "highlight") is not None
                           and "".join(t.text or "" for t in r.iter(W + "t")).strip())
    for e in errors[:5]:
        rep.add("PROBLEM", "broken cross-reference shown in the text: \"%s\"" % e)
    for item in left[:6]:
        rep.add("PROBLEM", "leftover text %s" % item)
    if len(left) > 6:
        rep.add("PROBLEM", "%d more piece(s) of leftover text" % (len(left) - 6))
    # ---- tables
    for i, tbl in enumerate(body.iter(W + "tbl"), start=1):
        if any(local(x) == "tc" for x in tbl.iterancestors()):
            continue
        grid = tbl.find(W + "tblGrid")
        total = sum(int(g.get(W + "w", "0")) for g in (grid if grid is not None else []))
        for tr in tbl.findall(W + "tr"):            # cell widths set by a script are not always in the grid
            cells = [tc.find(W + "tcPr/" + W + "tcW") for tc in tr.findall(W + "tc")]
            if cells and all(c is not None and c.get(W + "type", "dxa") == "dxa" for c in cells):
                total = max(total, sum(int(float(c.get(W + "w", "0"))) for c in cells))
        total *= 635
        if total > text_w * 1.03:
            lay = tbl.find(W + "tblPr/" + W + "tblLayout")
            fixed = lay is not None and lay.get(W + "type") == "fixed"
            first = short("".join(t.text or "" for t in tbl.iter(W + "t")), 40) or "no text"
            rep.add("PROBLEM" if fixed else "CHECK", "table %d (\"%s\") is %s wide but the text area is %s%s"
                    % (i, first, cm(total), cm(text_w), "" if fixed else ": Word may squeeze it to fit, or it may run past the margin"))
    # ---- pictures
    for tag, level in (("inline", "PROBLEM"), ("anchor", "CHECK")):
        for d in body.iter(WP + tag):
            ext = d.find(WP + "extent")
            if ext is None:
                continue
            cx, cy = int(ext.get("cx", "0")), int(ext.get("cy", "0"))
            pr = d.find(WP + "docPr")
            nm = "'%s'" % pr.get("name") if pr is not None and pr.get("name") else ""
            if cx > text_w * 1.02:
                rep.add(level, "picture %s is %s wide but the text area is %s" % (nm, cm(cx), cm(text_w)))
            if cy > text_h * 1.02:
                rep.add(level, "picture %s is %s tall but the page's text area is %s" % (nm, cm(cy), cm(text_h)))
    # ---- headings
    last, prev = 0, ""
    for p in doc.paragraphs:
        try:
            m = re.match(r"heading (\d)$", p.style.name or "", re.I)
        except Exception:
            m = None
        if not m:
            prev = p.text if p.text.strip() else prev
            continue
        lvl = int(m.group(1))
        if not p.text.strip():
            rep.add("PROBLEM", "empty heading (level %d) after \"%s\"" % (lvl, short(prev) or "the start of the document"))
        elif last and lvl > last + 1:
            rep.add("CHECK", "heading level jumps from %d to %d at \"%s\"" % (last, lvl, short(p.text)))
        if p.text.strip():
            last, prev = lvl, p.text
    # ---- table of contents
    instr = " ".join((i.text or "") for i in body.iter(W + "instrText")) + " ".join(
        f.get(W + "instr", "") for f in body.iter(W + "fldSimple"))
    if re.search(r"\bTOC\b", instr):
        entries = 0
        for p in doc.paragraphs:
            try:
                entries += 1 if re.match(r"toc \d", p.style.name or "", re.I) else 0
            except Exception:
                pass
        if entries == 0:
            rep.add("PROBLEM", "the table of contents has no entries: Word fills it only when someone opens the file and updates the field (right-click, Update field)")
        else:
            rep.add("CHECK", "the table of contents (%d entries) was saved earlier: update it in Word before sending, its entries and page numbers may be out of date" % entries)
    # ---- review marks still in the file
    marks = sum(1 for _ in body.iter(W + "ins")) + sum(1 for _ in body.iter(W + "del"))
    if marks:
        rep.add("CHECK", "%d tracked change(s) are still in the document" % marks)
    for part in doc.part.package.iter_parts():
        if str(part.partname) == "/word/comments.xml":
            k = sum(1 for _ in etree.fromstring(part.blob).iter(W + "comment"))
            if k:
                rep.add("CHECK", "%d comment(s) are still in the document" % k)
    if highlighted:
        rep.add("CHECK", "%d piece(s) of highlighted text (often a note to self)" % highlighted)
    rep.say("cannot be checked by script: where the pages break, how many pages there are, and anything else that depends on how Word lays the text out")


# ---------------------------------------------------------------- Excel
def display_len(v, fmt):
    """About how many characters Excel needs to show a number with this number format."""
    sec = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.|_.|\*.', lambda m: "t" * (len(m.group(0)) - 2) if m.group(0)[0] == '"' else "", (fmt or "General").split(";")[0])
    if not re.search(r"[0#?]", sec):
        return len(str(int(abs(v)))) + (1 if v < 0 else 0)          # General: decimals are rounded to fit
    x = v * 100.0 if "%" in sec else float(v)
    m = re.search(r"[0#?](,+)(?=[^0#?]*$)", sec)
    if m:
        x /= 1000.0 ** len(m.group(1))
    dec = len(re.sub(r"[^0#?]", "", sec.split(".", 1)[1])) if "." in sec else 0
    whole = len(str(int(round(abs(x), dec))))
    n = whole + (dec + 1 if dec else 0) + (1 if x < 0 else 0)
    if re.search(r"[0#?],[0#?]", sec):
        n += (whole - 1) // 3
    return n + len(re.sub(r"[0#?,.]", "", sec))


def check_xlsx(src, rep, opt, fonts):
    import openpyxl
    from openpyxl.utils import get_column_letter
    if hasattr(src, "seek"):
        data = src.read()
        import io
        one, two = io.BytesIO(data), io.BytesIO(data)
    else:
        one = two = src
    wb = openpyxl.load_workbook(one)
    wv = openpyxl.load_workbook(two, data_only=True)
    rep.say("=== layout check: %s · %d sheet(s)" % (rep.name, len(wb.worksheets)))
    for ws in wb.worksheets:
        vals = wv[ws.title]
        if ws.max_row <= 1 and ws.max_column <= 1 and ws.cell(1, 1).value is None:
            rep.say("sheet \"%s\"" % ws.title)
            rep.add("CHECK", "the sheet is empty")
            continue
        default = ws.sheet_format.defaultColWidth or 8.43
        widths, hidden = {}, set()
        for dim in ws.column_dimensions.values():
            lo = dim.min or openpyxl.utils.column_index_from_string(dim.index)
            for c in range(lo, (dim.max or lo) + 1):
                widths[c] = dim.width if dim.width else default
                if dim.hidden:
                    hidden.add(c)
        merged = set()
        for rng in ws.merged_cells.ranges:
            if (rng.max_row - rng.min_row + 1) * (rng.max_col - rng.min_col + 1) <= 5000:
                merged.update((r, c) for r in range(rng.min_row, rng.max_row + 1) for c in range(rng.min_col, rng.max_col + 1))
        noresult, errors, narrow, cut = [], [], [], []
        for row in ws.iter_rows():
            filled = {c.column for c in row if c.value is not None}
            for c in row:
                v = c.value
                if v is None:
                    continue
                if c.data_type == "f":
                    v = vals.cell(c.row, c.column).value
                    if v is None:
                        noresult.append(c.coordinate)
                        continue
                if c.data_type == "e" or (isinstance(v, str) and re.match(r"#(DIV/0!|N/A|NAME\?|NULL!|NUM!|REF!|VALUE!|SPILL!|CALC!)", v)):
                    errors.append("%s %s" % (c.coordinate, v))
                    continue
                if (c.row, c.column) in merged or c.column in hidden:
                    continue
                width = widths.get(c.column, default)
                if c.is_date:
                    need = len(re.sub(r'\[[^\]]*\]|"|\\|AM/PM', "", (c.number_format or "").split(";")[0])) or 10
                    need = 10 if (c.number_format or "General") == "General" else need
                elif isinstance(v, bool) or not isinstance(v, (int, float)):
                    if (isinstance(v, str) and len(v) > width * 1.3 + 2 and not (c.alignment and c.alignment.wrap_text)
                            and (c.column + 1) in filled):
                        cut.append(c.coordinate)
                    continue
                else:
                    try:
                        need = display_len(v, c.number_format)
                    except Exception:
                        continue
                if need > width:
                    narrow.append("%s (needs about %d characters, column %s is %.0f wide)"
                                  % (c.coordinate, need, get_column_letter(c.column), width))
        lines = []
        if noresult:
            lines.append(("PROBLEM", "%d formula(s) have no saved result (%s%s): anything that reads the file without Excel sees empty cells. "
                          "Calculate the value in the script and save it, or explain it in the handoff"
                          % (len(noresult), ", ".join(noresult[:5]), " ..." if len(noresult) > 5 else "")))
        if errors:
            lines.append(("PROBLEM", "%d cell(s) show an error value: %s%s" % (len(errors), ", ".join(errors[:5]), " ..." if len(errors) > 5 else "")))
        if narrow:
            lines.append(("PROBLEM", "%d number or date cell(s) are probably too wide for their column and will show as #####: %s%s"
                          % (len(narrow), "; ".join(narrow[:3]), " ..." if len(narrow) > 3 else "")))
        if cut:
            lines.append(("CHECK", "%d text cell(s) are longer than their column and are cut off by the cell to their right (%s%s): widen the column or wrap the text"
                          % (len(cut), ", ".join(cut[:5]), " ..." if len(cut) > 5 else "")))
        if lines:
            rep.say("sheet \"%s\"" % ws.title)
            for level, msg in lines:
                rep.add(level, msg)
    if wb.chartsheets or any(getattr(ws, "_charts", None) for ws in wb.worksheets):
        rep.say("cannot be checked by script, look at them: the charts in this workbook")


# ---------------------------------------------------------------- PDF
def check_pdf(src, rep, opt, fonts):
    import pdfplumber
    with pdfplumber.open(src) as pdf:
        rep.say("=== layout check: %s · %d page(s)" % (rep.name, len(pdf.pages)))
        off, blank = [], []
        for n, page in enumerate(pdf.pages, start=1):
            words = page.extract_words() or []
            if not words and not page.images and not page.rects and not page.curves and not page.lines:
                blank.append(n)
            x0, top, x1, bottom = page.bbox
            if any(w["x0"] < x0 - 1 or w["x1"] > x1 + 1 or w["top"] < top - 1 or w["bottom"] > bottom + 1 for w in words):
                off.append(n)
        if off:
            rep.add("PROBLEM", "text runs off the page on page(s) %s" % ranges(off))
        if blank:
            rep.add("CHECK", "empty page(s): %s" % ranges(blank))
    rep.say("a PDF can be looked at: make pictures of its pages and look at every one: "
            "python -B _collab/tools/office_to_text.py \"%s\" --pictures <folder> --pages all" % rep.name)


CHECKS = {"pptx": check_pptx, "docx": check_docx, "xlsx": check_xlsx, "pdf": check_pdf}


def check(src, kind, name, opt=None, fonts=None):
    """Check one file (a path or an open binary file). Returns a Report."""
    opt = opt or argparse.Namespace(min_font=10.0)
    rep = Report(name)
    try:
        CHECKS[kind](src, rep, opt, fonts or Fonts())
    except Exception as e:
        rep.say("=== layout check: %s" % name) if not rep.lines else None
        rep.fail("the file could not be opened or read (%s: %s)" % (type(e).__name__, short(str(e), 120)))
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description="Estimate layout problems in decks, documents and workbooks without drawing them.")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--min-font", type=float, default=10.0, help="text smaller than this many points is listed (default 10)")
    ap.add_argument("--out", help="also write the report to this text file")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    files, bad = [], []
    for p in a.paths:
        if os.path.isdir(p):
            for root, dirs, names in os.walk(p):
                dirs.sort()
                for f in sorted(names):
                    if os.path.splitext(f)[1].lower() in KINDS and not f.startswith("~$"):
                        files.append(os.path.join(root, f))
        elif os.path.isfile(p):
            files.append(p)
        else:
            bad.append(p)
    out = ["layout_check: ESTIMATES made without drawing the pages. PROBLEM = very likely real: fix it or explain it in the handoff.",
           "CHECK = look at it and decide. A clean result does not prove the layout is right: a person must still look at the file.", ""]
    fonts, reports = Fonts(), []
    for path in files:
        kind = KINDS.get(os.path.splitext(path)[1].lower())
        if not kind:
            rep = Report(path)
            rep.say("=== layout check: %s" % path)
            rep.fail("not a file type this check knows (it knows .pptx, .docx, .xlsx and .pdf)")
        else:
            rep = check(path, kind, path, a, fonts)
        reports.append(rep)
        out += rep.lines + [rep.result(), ""]
    for p in bad:
        out.append("NOT FOUND: %s" % p)
    problems = sum(r.problems for r in reports)
    failed = [r for r in reports if r.failed]
    out.append("TOTAL: %d PROBLEM · %d CHECK in %d file(s)%s" % (problems, sum(r.checks for r in reports), len(reports),
               " · %d file(s) NOT CHECKED" % (len(failed) + len(bad)) if failed or bad else ""))
    text = "\n".join(out) + "\n"
    try:
        sys.stdout.write(text)
    except UnicodeEncodeError:
        sys.stdout.buffer.write(text.encode("utf-8", "replace"))
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    if failed or bad or not reports:
        return 2
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
