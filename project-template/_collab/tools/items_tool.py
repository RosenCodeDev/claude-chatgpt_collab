"""items_tool.py: checks for the master item list (a CSV), READ-ONLY on its inputs and with no network.

Both roles use it, so completeness, sampling, change detection and disagreement-finding are done by a script
over EVERY item, not by an agent reading hundreds of rows. Standard library only. Run with the approved Python
and -B:

  python -B items_tool.py check   items.csv [--expected expected.txt] [--require col1,col2]
        Problems: missing or duplicate ids, blank required fields, placeholder evidence, confidence not
        High/Medium/Low, rows with too many or too few cells, and (with --expected, one id per line) expected
        items that are missing or extra. Prints counts per confidence. Exit code 1 if anything is wrong.
  python -B items_tool.py merge   out.csv batch-01.csv batch-02.csv ...      (or "raw/cp1-batch-*.csv")
        Joins batch files that have the same columns into one list (out.csv must not be one of the inputs).
  python -B items_tool.py list    items.csv [--confidence High]
        Prints the ids (optionally of one confidence level), one per line.
  python -B items_tool.py sample  items.csv --out sample.txt [--pct 10] [--min 10] [--all] [--seed N]
        Draws the sample to check blind: EVERY item that is not High, plus --pct percent of the High items
        but at least --min (all of them if there are fewer). --all takes every item (a pilot). Writes the ids
        to --out with the rule and the random seed, so the draw can be repeated and audited.
  python -B items_tool.py diff    old.csv new.csv [--ignore changed_in_round]
        Lists every item added, removed or changed between two versions, and which columns changed.
  python -B items_tool.py compare answers.csv checks.csv [more-checks.csv ...] --fields result[,col2...]
                                  [--expected sample.txt] [--out disagreements.csv] [--referee-out referee.csv]
        For every id in the checks files, compares the named fields with answers.csv and lists the
        disagreements. --expected: also lists every sampled id that NO checker returned (NOT CHECKED).
        --referee-out: writes the disagreements with the two answers labelled A and B in random order, and a
        separate key file, so a referee cannot tell whose answer is whose. Exit code 1 if an item was not
        checked or a checked id is not in the answers.
        Text is compared ignoring case and extra spaces; numbers are compared as numbers (1,000 = 1000, and
        the signs $ and % are ignored, so 12% = 12).
  python -B items_tool.py numbers deliverable claims.csv [--columns claim,quote] [--years] [--small] [--out f.csv]
        Number tracing for a report, memo or deck: finds every number in the deliverable (a Word, PowerPoint,
        Excel or PDF file read with office_to_text.py, or a .md/.txt file) and lists each one that is in no row
        of the list (NOT IN THE LIST). Default columns: every column except id, confidence, location, source
        and changed_in_round. Years (1900-2100) and the single digits 0-9 are left out unless you add --years
        or --small. Dates, times, link addresses and section numbers are never counted. Signs are ignored
        (-5% = 5%). Exit code 1 if a number is not in the list.

The CSV must have a column "id". "check" also needs a column "confidence". Other columns are whatever the
brief needs (for example: item, result, evidence, source, changed_in_round). Write CSV files with Python's csv
module (or quote every value that contains a comma), and save them as UTF-8.
"""
import argparse
import csv
import datetime
import glob
import io
import math
import os
import random
import re
import secrets
import sys
import unicodedata

LEVELS = ("High", "Medium", "Low")
PLACEHOLDERS = {"-", "--", "n/a", "na", "none", "tbd", "todo", "?", "??", "...", "…", "null", "x"}
TRANS = str.maketrans({"−": "-", "–": "-", "—": "-", "‘": "'", "’": "'",
                       "“": '"', "”": '"', " ": " "})


def die(msg):
    sys.exit("ERROR: " + msg)


def warn(msg):
    print("WARNING: " + msg)


# ---------------------------------------------------------------- reading and writing (tests replace these)
def read_bytes(path):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError as e:
        die("cannot open %s (%s)" % (path, e.strerror or e))


def write_text(path, text):
    try:
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
    except PermissionError:
        die("cannot write %s: it is open in another program, or read-only. Close it and run again." % path)
    except OSError as e:
        die("cannot write %s (%s)" % (path, e.strerror or e))


def read_text(path):
    """UTF-8 (with or without BOM), UTF-16 with a BOM, otherwise Windows-1252 with a warning."""
    raw = read_bytes(path)
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        warn("%s is saved as UTF-16 (PowerShell does that); it was read anyway. Save CSV files as UTF-8." % path)
        return raw.decode("utf-16", "replace")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        warn("%s is not UTF-8; it was read as Windows-1252. Check accented characters, and save as UTF-8." % path)
        return raw.decode("cp1252", "replace")


def to_csv(header, rows):
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(header)
    for row in rows:
        w.writerow([row.get(c, "") for c in header])
    return buf.getvalue()


class Table:
    """One CSV file: cols, rows (dicts), the line each row starts on, and the rows with a wrong cell count."""

    def __init__(self, path):
        self.path, self.cols, self.rows, self.lines, self.bad = path, [], [], [], []
        rdr = csv.reader(io.StringIO(read_text(path), newline=""))
        header = None
        try:
            for cells in rdr:
                if not any(c.strip() for c in cells):
                    continue  # blank line
                if header is None:
                    if cells[0].startswith("#TYPE"):
                        continue  # PowerShell Export-Csv type line
                    header = [c.strip() for c in cells]
                    continue
                if len(cells) != len(header):
                    self.bad.append((rdr.line_num, len(cells)))
                row = dict(zip(header, cells))
                for h in header[len(cells):]:
                    row[h] = ""
                self.rows.append(row)
                self.lines.append(rdr.line_num)
        except csv.Error as e:
            die("%s, line %d: not valid CSV (%s). Write CSV files with Python's csv module." % (path, rdr.line_num, e))
        self.cols = header or []
        if "id" not in self.cols:
            near = [c for c in self.cols if c.strip().casefold() == "id"]
            die("%s: no column named 'id'%s (columns: %s)"
                % (path, " (found '%s'; it must be written exactly 'id')" % near[0] if near else "",
                   ", ".join(self.cols) or "none"))

    def ids(self):
        return [(r.get("id") or "").strip() for r in self.rows]

    def bad_text(self):
        return "; ".join("line %d has %d cell(s), the header has %d" % (ln_, n, len(self.cols)) for ln_, n in self.bad)

    def dup_ids(self):
        seen, dups = set(), []
        for i in self.ids():
            if i and i in seen and i not in dups:
                dups.append(i)
            seen.add(i)
        return dups


def by_id(table):
    out = {}
    for row in table.rows:
        out.setdefault((row.get("id") or "").strip(), row)
    return out


def read_ids(path):
    """An id list: one id per line; blank lines and lines starting with # are skipped."""
    return [x.strip() for x in read_text(path).splitlines() if x.strip() and not x.lstrip().startswith("#")]


def expand(paths):
    """Expand * and ? patterns ourselves, because PowerShell does not."""
    out = []
    for p in paths:
        if any(ch in p for ch in "*?["):
            hits = sorted(glob.glob(p))
            if not hits:
                die("no file matches %s" % p)
            out += hits
        else:
            out.append(p)
    return out


def norm(v):
    v = unicodedata.normalize("NFKC", v or "").translate(TRANS)
    v = re.sub(r"\s+", " ", v.strip()).casefold()
    n = re.sub(r"[,$%\s]", "", v)
    if re.fullmatch(r"[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?", n):
        f = float(n)
        if math.isfinite(f):
            return ("num", f)
    return ("text", v)


def loose(i):
    """An id with the differences that usually don't matter removed (used only for hints, never for matching)."""
    i = unicodedata.normalize("NFKC", i or "").translate(TRANS).replace("\\", "/")
    i = re.sub(r"\s+", " ", i.strip()).casefold()
    return i[2:] if i.startswith("./") else i


def near_misses(missing, extra):
    table = {}
    for e in extra:
        table.setdefault(loose(e), e)
    return [(m, table[loose(m)]) for m in missing if loose(m) in table]


# ---------------------------------------------------------------- check
def cmd_check(a):
    t = Table(a.file)
    cols, rows = t.cols, t.rows
    problems = []
    if "confidence" not in cols:
        problems.append("no column named 'confidence'")
    for c in sorted({c for c in cols if cols.count(c) > 1}):
        problems.append("the column name '%s' appears more than once in the header" % (c or "(blank)"))
    required = ["id"] + [c for c in ("confidence", "evidence") if c in cols]
    required += [c.strip() for c in (a.require or "").split(",") if c.strip()]
    for c in required:
        if c not in cols:
            problems.append("required column missing: %s" % c)
    for ln_, n in t.bad:
        problems.append("line %d: %d cell(s), but the header has %d. A comma inside a value that isn't in quotes? "
                        "Re-save this file with Python's csv module." % (ln_, n, len(cols)))
    seen, counts = {}, {k: 0 for k in LEVELS}
    for n, row in zip(t.lines, rows):
        i = (row.get("id") or "").strip()
        if i:
            seen.setdefault(i, []).append(n)
        for c in required:
            if c in cols and not (row.get(c) or "").strip():
                problems.append("line %d (id %s): blank %s" % (n, i or "?", c))
        if "evidence" in cols and (row.get("evidence") or "").strip().casefold() in PLACEHOLDERS:
            problems.append("line %d (id %s): evidence is only a placeholder ('%s')" % (n, i or "?", row["evidence"].strip()))
        if "confidence" in cols:
            conf = (row.get("confidence") or "").strip()
            if conf in counts:
                counts[conf] += 1
            elif conf:
                problems.append("line %d (id %s): confidence '%s' is not High/Medium/Low" % (n, i or "?", conf))
    for i, lines in seen.items():
        if len(lines) > 1:
            problems.append("duplicate id %s on lines %s" % (i, ", ".join(map(str, lines))))
    if a.expected:
        exp = read_ids(a.expected)
        exp_set = set(exp)
        if len(exp_set) != len(exp):
            dups = sorted({x for x in exp if exp.count(x) > 1})
            problems.append("%d id(s) appear more than once in the expected list: %s" % (len(dups), ", ".join(dups)))
        missing = [x for x in dict.fromkeys(exp) if x not in seen]
        extra = [x for x in seen if x not in exp_set]
        if missing:
            problems.append("%d expected item(s) missing: %s" % (len(missing), ", ".join(missing)))
        if extra:
            problems.append("%d item(s) not in the expected list: %s" % (len(extra), ", ".join(extra)))
        for m, e in near_misses(missing, extra):
            problems.append("probably the same item written differently: expected '%s', the list has '%s' "
                            "(ids must match exactly: same slashes, capitals and spaces)" % (m, e))
        print("expected items: %d" % len(exp_set))
    print("items: %d (unique ids %d) | High %d · Medium %d · Low %d"
          % (len(rows), len(seen), counts["High"], counts["Medium"], counts["Low"]))
    if problems:
        print("PROBLEMS: %d" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    print("OK: no problems found")
    return 0


# ---------------------------------------------------------------- merge
def cmd_merge(a):
    inputs = expand(a.inputs)
    out = os.path.abspath(a.out)
    if any(os.path.abspath(p) == out for p in inputs):
        die("the output file must not be one of the inputs")
    header, allrows = None, []
    for p in inputs:
        t = Table(p)
        if t.bad:
            die("%s has rows with the wrong number of cells (%s). Nothing was written. Have that batch saved "
                "again with Python's csv module; raw files are not edited by hand." % (p, t.bad_text()))
        if header is None:
            header = t.cols
        elif set(t.cols) != set(header) or len(t.cols) != len(header):
            die("%s has different columns from %s. Nothing was written.\n  only in %s: %s\n  only in %s: %s"
                % (p, inputs[0], p, ", ".join(c for c in t.cols if c not in header) or "-",
                   inputs[0], ", ".join(c for c in header if c not in t.cols) or "-"))
        allrows += t.rows
    write_text(a.out, to_csv(header, allrows))
    ids = [(r.get("id") or "").strip() for r in allrows]
    dups = len(ids) - len(set(ids))
    print("merged %d file(s), %d row(s) -> %s%s (run 'check' on it next)"
          % (len(inputs), len(allrows), a.out, " | %d duplicate id(s)" % dups if dups else ""))
    return 0


# ---------------------------------------------------------------- list and sample
def cmd_list(a):
    t = Table(a.file)
    for row in t.rows:
        if a.confidence and (row.get("confidence") or "").strip() != a.confidence:
            continue
        print((row.get("id") or "").strip())
    return 0


def cmd_sample(a):
    t = Table(a.file)
    if t.bad:
        warn("%s has rows with the wrong number of cells (%s). Run 'check' and fix them first." % (a.file, t.bad_text()))
    if "confidence" not in t.cols and not a.all:
        die("%s has no column named 'confidence' (use --all to take every item)" % a.file)
    high, other, order = [], [], []
    for row in t.rows:
        i = (row.get("id") or "").strip()
        if not i or i in order:
            continue
        order.append(i)
        (high if (row.get("confidence") or "").strip() == "High" else other).append(i)
    if any(i.startswith("#") for i in order):
        warn("some ids start with '#'; id lists skip lines that start with '#', so those items cannot be sampled")
    seed = a.seed if a.seed is not None else secrets.randbits(32)
    if a.all:
        chosen = set(order)
        rule = "--all: every item (%d)" % len(order)
        k = len(high)
    else:
        k = min(len(high), max(a.min, math.ceil(len(high) * a.pct / 100.0)))
        chosen = set(other) | set(random.Random(seed).sample(sorted(high), k))
        rule = ("every item that is not High (%d) + %g%% of the High items, at least %d -> %d of %d High"
                % (len(other), a.pct, a.min, k, len(high)))
    picked = [i for i in order if i in chosen]
    again = "items_tool.py sample %s --out %s%s --seed %d" % (
        a.file, a.out, " --all" if a.all else " --pct %g --min %d" % (a.pct, a.min), seed)
    head = ["# sample drawn by items_tool.py from %s on %s" % (a.file, datetime.datetime.now().strftime("%Y-%m-%d %H:%M")),
            "# rule: " + rule,
            "# seed: %d   (to repeat this exact draw: %s)" % (seed, again),
            "# items in this sample: %d" % len(picked)]
    write_text(a.out, "\n".join(head + picked) + "\n")
    print("sample: %d item(s) = %d not High + %d of %d High | seed %d -> %s"
          % (len(picked), len(picked) - sum(1 for i in picked if i in set(high)), sum(1 for i in picked if i in set(high)),
             len(high), seed, a.out))
    return 0


# ---------------------------------------------------------------- diff
def cmd_diff(a):
    t1, t2 = Table(a.old), Table(a.new)
    for t in (t1, t2):
        if t.bad:
            warn("%s has rows with the wrong number of cells (%s); their values may be in the wrong columns" % (t.path, t.bad_text()))
        if t.dup_ids():
            warn("%s has duplicate ids (%s); only the first row of each is compared" % (t.path, ", ".join(t.dup_ids())))
    c1, c2 = t1.cols, t2.cols
    ignore = {c.strip() for c in (a.ignore or "").split(",") if c.strip()}
    o, n = by_id(t1), by_id(t2)
    added = [i for i in n if i not in o]
    removed = [i for i in o if i not in n]
    changed = []
    for i in n:
        if i in o:
            cols = [c for c in c2 if c not in ignore and (o[i].get(c) or "").strip() != (n[i].get(c) or "").strip()]
            if cols:
                changed.append((i, cols))
    if set(c1) != set(c2):
        print("columns changed: old %s | new %s" % (c1, c2))
    for i in added:
        print("ADDED   %s" % i)
    for i in removed:
        print("REMOVED %s" % i)
    for i, cols in changed:
        print("CHANGED %s: %s" % (i, ", ".join(cols)))
    print("summary: %d added · %d removed · %d changed · %d unchanged (of %d in the new file)"
          % (len(added), len(removed), len(changed), len(n) - len(added) - len(changed), len(n)))
    return 0


# ---------------------------------------------------------------- numbers
NUMBER = re.compile(r"(?<![A-Za-z0-9_.,])(\d+(?:,\d{3})+(?:\.\d+)?|\d+(?:[.,]\d+)?)(?![.,]?\d)(\s?%)?")
STRUCT = re.compile(r"^(###|---|===|!!!|L\d+ = |\[/?chart|\s*series \")")
SKIP_COLS = ("id", "confidence", "location", "source", "changed_in_round")


def clean_line(line):
    """Remove what is not a number of the text itself: reader marks, link addresses, dates, times, numbering."""
    line = re.sub(r"https?://\S+|www\.\S+|<L\d+>|<[^<>\s]+@[^<>\s]+>", " ", line)
    line = re.sub(r"\S+ \[(?:date|time) [^\]]*\]", " ", line)                 # 46096 [date 2026-03-15]
    line = re.sub(r"\S+ \[(-?[\d.]+%)\]", r" \1 ", line)                      # 0.125 [12.5%] -> 12.5%
    line = re.sub(r"\[format: [^\]]*\]|\[picture[^\]]*\]|\[fn \d+\]", " ", line)
    line = re.sub(r"^R\d+(?: \(hidden\))?: ", " ", line)
    line = re.sub(r"(^| \| | )[A-Z]{1,3}==?", " ", line)                        # cell references: A=, AB==
    line = re.sub(r"\b\d{4}-\d{1,2}-\d{1,2}\b|\b\d{1,2}[/.]\d{1,2}[/.]\d{2,4}\b|\b\d{1,2}:\d{2}(?::\d{2})?\b", " ", line)
    line = re.sub(r"^\s*(?:\[H\d\]|#{1,6})\s+\d{1,3}(?:\.\d{1,3})*\.?(?=\s)", " ", line)   # a heading's section number: 2.3
    line = re.sub(r"^\s*(?:[-*>#|]\s*)*\(?\d{1,3}[.)](?=\s)", " ", line)        # "1." or "2)" at the start of a line
    return line


def numbers_in(text, small=True, years=True):
    """Every number in a text: (value, as written, line number, place, the text around it). Also returns how many
    digit groups could not be read as a number (for example 1.234,56)."""
    text = re.sub(r"(?is)<style\b.*?</style>|<script\b.*?</script>", " ", text)
    found, odd, place = [], 0, ""
    for n, raw in enumerate(text.splitlines(), start=1):
        if STRUCT.match(raw):
            if raw.startswith("==="):
                place = raw.strip("= ").split("(")[0].strip()
            continue
        line = clean_line(re.sub(r"<[^<>]{1,200}>", " ", raw)).translate(TRANS)
        spans = []
        for m in NUMBER.finditer(line):
            tok = m.group(1)
            spans.append(m.span(1))
            if "," in tok and not re.fullmatch(r"\d+(?:,\d{3})+(?:\.\d+)?", tok):
                tok = tok.replace(",", ".")          # a decimal comma: 12,5
            val = abs(float(tok.replace(",", "")))
            plain = re.fullmatch(r"\d+", m.group(1)) and not m.group(2)
            if plain and val < 10 and not small:
                continue
            if plain and 1900 <= val <= 2100 and not years:
                continue
            a, b = max(0, m.start() - 35), min(len(line), m.end() + 35)
            found.append((val, m.group(0).strip(), n, place, re.sub(r"\s+", " ", line[a:b]).strip()))
        for m in re.finditer(r"(?<![A-Za-z0-9_])\d+", line):
            if not any(a <= m.start() < b for a, b in spans):
                odd += 1
    return found, odd


def deliverable_text(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".md", ".txt", ".csv", ".htm", ".html", ""):
        return read_text(path)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import office_to_text
    except ImportError as e:
        die("cannot read %s: office_to_text.py must be in the same folder as this tool (%s)" % (path, e))
    if not os.path.isfile(path):
        die("cannot open %s" % path)
    office_to_text.FULL = True
    return office_to_text.extract(path)


def cmd_numbers(a):
    t = Table(a.list)
    if a.columns:
        cols = [c.strip() for c in a.columns.split(",") if c.strip()]
        gone = [c for c in cols if c not in t.cols]
        if gone:
            die("column %s is not in %s (its columns: %s)" % (", ".join("'%s'" % g for g in gone), a.list, ", ".join(t.cols)))
    else:
        cols = [c for c in t.cols if c not in SKIP_COLS]
    listed = set()
    for row in t.rows:
        vals, _ = numbers_in("\n".join(row.get(c) or "" for c in cols))
        listed.update(v for v, *_ in vals)
    text = deliverable_text(a.deliverable)
    for line in text.splitlines():
        if line.startswith("!!!"):
            warn("the reader says about %s: %s" % (a.deliverable, line[:300]))
    found, odd = numbers_in(text, small=a.small, years=a.years)
    distinct, missing = {}, []
    for val, shown, n, place, around in found:
        distinct.setdefault(val, shown)
        if val not in listed:
            missing.append({"number": shown, "place": place, "line": n, "text": around})
    for m in missing:
        print("NOT IN THE LIST %s%s: \"%s\"" % (m["number"], " (%s)" % m["place"] if m["place"] else "", m["text"]))
    gone = sorted({v for v in distinct if v not in listed})
    print("numbers in %s: %d distinct · %d in the list (columns: %s) · %d NOT in the list (%d place(s))"
          % (a.deliverable, len(distinct), len(distinct) - len(gone), ", ".join(cols), len(gone), len(missing)))
    left = "years 1900-2100" if not a.years else ""
    left += (" and " if left and not a.small else "") + ("single digits 0-9" if not a.small else "")
    if left:
        print("not counted: %s (add %s to include them); dates, times, link addresses and section numbers never are"
              % (left, " ".join(x for x, off in (("--years", a.years), ("--small", a.small)) if not off)))
    if odd:
        print("note: %d group(s) of digits could not be read as a number (for example 1.234,56 or 3-5): check those by eye" % odd)
    if "claim" in t.cols:
        there = {v for v, *_ in numbers_in(text)[0]}
        stale = []
        for row in t.rows:
            vals, _ = numbers_in(row.get("claim") or "", small=False, years=False)
            if any(v not in there for v, *_ in vals):
                stale.append((row.get("id") or "").strip())
        if stale:
            print("note: %d row(s) of the list state a number that is not in the deliverable (a row may be out of date): %s%s"
                  % (len(stale), ", ".join(stale[:15]), " ..." if len(stale) > 15 else ""))
    if a.out:
        write_text(a.out, to_csv(["number", "place", "line", "text"], missing))
        print("numbers that are not in the list written to %s" % a.out)
    if missing:
        print("PROBLEMS: %d number(s) in the deliverable have no row in the list. Add the row with its source, or correct the deliverable."
              % len(gone))
        return 1
    print("OK: every counted number in the deliverable is in the list")
    return 0


# ---------------------------------------------------------------- compare
def cmd_compare(a):
    ans = Table(a.answers)
    check_files = expand(a.checks)
    checks = [Table(p) for p in check_files]
    fields = [f.strip() for f in a.fields.split(",") if f.strip()]
    if not fields:
        die("--fields needs at least one column name")
    for t in [ans] + checks:
        gone = [f for f in fields if f not in t.cols]
        if gone:
            die("column %s is not in %s (its columns: %s). Nothing was compared: check the spelling of --fields."
                % (", ".join("'%s'" % g for g in gone), t.path, ", ".join(t.cols)))
        if t.bad:
            warn("%s has rows with the wrong number of cells (%s); their values may be in the wrong columns" % (t.path, t.bad_text()))
    if ans.dup_ids():
        warn("%s has duplicate ids (%s); only the first row of each is compared" % (ans.path, ", ".join(ans.dup_ids())))
    A = by_id(ans)
    many = len(checks) > 1
    dis, agree, notfound, checked = [], 0, [], []
    for t in checks:
        tag = os.path.basename(t.path)
        for row in t.rows:
            i = (row.get("id") or "").strip()
            if not i:
                continue
            if i not in A:
                notfound.append((i, tag))
                continue
            checked.append(i)
            diffs = [f for f in fields if norm(A[i].get(f)) != norm(row.get(f))]
            for f in diffs:
                dis.append({"id": i, "field": f, "answer": A[i].get(f, ""), "check": row.get(f, ""), "check_file": tag})
            if not diffs:
                agree += 1
    for d in dis:
        print("DISAGREE %s [%s]: answer=%r | check=%r%s"
              % (d["id"], d["field"], d["answer"], d["check"], " (%s)" % d["check_file"] if many else ""))
    for i, tag in notfound:
        print("NOT IN ANSWERS %s%s" % (i, " (%s)" % tag if many else ""))
    for m, e in near_misses([i for i, _ in notfound], list(A)):
        print("  hint: '%s' is probably '%s' written differently (ids must match exactly)" % (m, e))
    checked_set, dis_ids = set(checked), {d["id"] for d in dis}
    not_checked = []
    if a.expected:
        exp = list(dict.fromkeys(read_ids(a.expected)))
        not_checked = [i for i in exp if i not in checked_set]
        for i in not_checked:
            print("NOT CHECKED %s" % i)
        outside = [i for i in checked_set if i not in set(exp)]
        print("sample: %d id(s) in %s · %d checked · %d NOT CHECKED%s"
              % (len(exp), a.expected, len(exp) - len(not_checked), len(not_checked),
                 " · %d checked id(s) are not in the sample" % len(outside) if outside else ""))
    print("summary: %d checked · %d agree · %d item(s) disagree · %d not in answers"
          % (len(checked) + len(notfound), agree, len(dis_ids), len(notfound)))
    if "confidence" in ans.cols and checked_set:
        per = {}
        for i in checked_set:
            lvl = (A[i].get("confidence") or "").strip() or "(none)"
            c = per.setdefault(lvl, [0, 0])
            c[0] += 1
            c[1] += i in dis_ids
        order = [k for k in LEVELS if k in per] + sorted(k for k in per if k not in LEVELS)
        print("by confidence of the answer: " + " · ".join("%s %d checked, %d disagree" % (k, per[k][0], per[k][1]) for k in order)
              + "  (a disagreement is not yet an error: settle each one first, PROTOCOL §3)")
    if a.out:
        write_text(a.out, to_csv(["id", "field", "answer", "check", "check_file"], dis))
        print("disagreements written to %s" % a.out)
    if a.referee_out:
        seed = a.seed if a.seed is not None else secrets.randbits(32)
        rng = random.Random(seed)
        ref, key = [], []
        for d in dis:
            flip = rng.random() < 0.5
            first, second = ("check", "answer") if flip else ("answer", "check")
            ref.append({"id": d["id"], "field": d["field"], "A": d[first], "B": d[second]})
            key.append({"id": d["id"], "field": d["field"], "A_is": first, "B_is": second, "check_file": d["check_file"]})
        root, ext = os.path.splitext(a.referee_out)
        key_path = root + "-key" + (ext or ".csv")
        write_text(a.referee_out, to_csv(["id", "field", "A", "B"], ref))
        write_text(key_path, to_csv(["id", "field", "A_is", "B_is", "check_file"], key))
        print("referee file written to %s (%d row(s); give ONLY this file to the referees)" % (a.referee_out, len(ref)))
        print("key written to %s (which answer is A and which is B; never show it to a referee) | seed %d" % (key_path, seed))
    if not_checked or notfound:
        print("PROBLEMS: %d item(s) not checked, %d checked id(s) not in the answers. The blind check is not complete."
              % (len(not_checked), len(notfound)))
        return 1
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Checks for the master item list (read-only on inputs, no network).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check"); p.add_argument("file"); p.add_argument("--expected"); p.add_argument("--require")
    p = sub.add_parser("merge"); p.add_argument("out"); p.add_argument("inputs", nargs="+")
    p = sub.add_parser("list"); p.add_argument("file"); p.add_argument("--confidence", choices=LEVELS)
    p = sub.add_parser("sample"); p.add_argument("file"); p.add_argument("--out", required=True)
    p.add_argument("--pct", type=float, default=10.0); p.add_argument("--min", type=int, default=10)
    p.add_argument("--all", action="store_true"); p.add_argument("--seed", type=int)
    p = sub.add_parser("diff"); p.add_argument("old"); p.add_argument("new"); p.add_argument("--ignore", default="changed_in_round")
    p = sub.add_parser("compare"); p.add_argument("answers"); p.add_argument("checks", nargs="+")
    p.add_argument("--fields", required=True); p.add_argument("--out"); p.add_argument("--expected")
    p.add_argument("--referee-out"); p.add_argument("--seed", type=int)
    p = sub.add_parser("numbers"); p.add_argument("deliverable"); p.add_argument("list"); p.add_argument("--columns")
    p.add_argument("--years", action="store_true"); p.add_argument("--small", action="store_true"); p.add_argument("--out")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    return {"check": cmd_check, "merge": cmd_merge, "list": cmd_list, "sample": cmd_sample,
            "diff": cmd_diff, "compare": cmd_compare, "numbers": cmd_numbers}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
