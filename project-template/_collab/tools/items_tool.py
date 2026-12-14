"""items_tool.py: checks for the master item list (a CSV), READ-ONLY on its inputs and with no network.

Both roles use it, so completeness, change detection and disagreement-finding are done by a script over EVERY
item, not by an agent reading hundreds of rows. Standard library only. Run with the approved Python and -B:

  python -B items_tool.py check   items.csv [--expected expected.txt] [--require col1,col2]
        Problems: missing or duplicate ids, blank required fields, confidence not High/Medium/Low, and (with
        --expected, one id per line) expected items that are missing or extra. Prints counts per confidence.
        Exit code 1 if anything is wrong.
  python -B items_tool.py merge   out.csv batch-01.csv batch-02.csv ...
        Joins batch files that have the same columns into one list (out.csv must not be one of the inputs).
  python -B items_tool.py list    items.csv [--confidence High]
        Prints the ids (optionally of one confidence level), one per line, e.g. to draw a sample with shuf.
  python -B items_tool.py diff    old.csv new.csv [--ignore changed_in_round]
        Lists every item added, removed or changed between two versions, and which columns changed.
  python -B items_tool.py compare answers.csv checks.csv --fields result[,col2...] [--out disagreements.csv]
        For every id in checks.csv, compares the named fields with answers.csv and lists the disagreements.
        Text is compared ignoring case and extra spaces; numbers are compared as numbers (1,000 = 1000).

The CSV must have a column "id". "check" also needs a column "confidence". Other columns are whatever the
brief needs (for example: item, result, evidence, source, changed_in_round).
"""
import argparse
import csv
import os
import re
import sys

LEVELS = ("High", "Medium", "Low")


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        r = csv.DictReader(fh)
        rows = list(r)
        cols = r.fieldnames or []
    if "id" not in cols:
        sys.exit("%s: no column named 'id' (columns: %s)" % (path, ", ".join(cols)))
    return cols, rows


def by_id(rows):
    out = {}
    for row in rows:
        out.setdefault((row.get("id") or "").strip(), row)
    return out


def norm(v):
    v = re.sub(r"\s+", " ", (v or "").strip()).casefold()
    n = re.sub(r"[,$%\s]", "", v)
    try:
        return ("num", float(n))
    except ValueError:
        return ("text", v)


def cmd_check(a):
    cols, rows = read(a.file)
    problems = []
    if "confidence" not in cols:
        problems.append("no column named 'confidence'")
    required = ["id"] + [c for c in ("confidence", "evidence") if c in cols]
    required += [c.strip() for c in (a.require or "").split(",") if c.strip()]
    for c in required:
        if c not in cols:
            problems.append("required column missing: %s" % c)
    seen, counts = {}, {k: 0 for k in LEVELS}
    for n, row in enumerate(rows, start=2):  # row 1 is the header
        i = (row.get("id") or "").strip()
        if i:
            seen.setdefault(i, []).append(n)
        for c in required:
            if c in cols and not (row.get(c) or "").strip():
                problems.append("line %d (id %s): blank %s" % (n, i or "?", c))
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
        with open(a.expected, encoding="utf-8-sig") as fh:
            exp = [x.strip() for x in fh if x.strip() and not x.lstrip().startswith("#")]
        missing = [x for x in exp if x not in seen]
        extra = [x for x in seen if x not in set(exp)]
        if missing:
            problems.append("%d expected item(s) missing: %s" % (len(missing), ", ".join(missing)))
        if extra:
            problems.append("%d item(s) not in the expected list: %s" % (len(extra), ", ".join(extra)))
        print("expected items: %d" % len(exp))
    print("items: %d (unique ids %d) | High %d · Medium %d · Low %d"
          % (len(rows), len(seen), counts["High"], counts["Medium"], counts["Low"]))
    if problems:
        print("PROBLEMS: %d" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    print("OK: no problems found")
    return 0


def cmd_merge(a):
    out = os.path.abspath(a.out)
    if any(os.path.abspath(p) == out for p in a.inputs):
        sys.exit("the output file must not be one of the inputs")
    header, allrows = None, []
    for p in a.inputs:
        cols, rows = read(p)
        if header is None:
            header = cols
        elif cols != header:
            sys.exit("%s has different columns from %s:\n  %s\n  %s" % (p, a.inputs[0], cols, header))
        allrows += rows
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        w.writeheader()
        w.writerows(allrows)
    print("merged %d file(s), %d row(s) -> %s (run 'check' on it next)" % (len(a.inputs), len(allrows), a.out))
    return 0


def cmd_list(a):
    _, rows = read(a.file)
    for row in rows:
        if a.confidence and (row.get("confidence") or "").strip() != a.confidence:
            continue
        print((row.get("id") or "").strip())
    return 0


def cmd_diff(a):
    c1, r1 = read(a.old)
    c2, r2 = read(a.new)
    ignore = {c.strip() for c in (a.ignore or "").split(",") if c.strip()}
    o, n = by_id(r1), by_id(r2)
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


def cmd_compare(a):
    _, ans = read(a.answers)
    _, chk = read(a.checks)
    fields = [f.strip() for f in a.fields.split(",") if f.strip()]
    A = by_id(ans)
    dis, agree, notfound = [], 0, []
    for row in chk:
        i = (row.get("id") or "").strip()
        if i not in A:
            notfound.append(i)
            continue
        diffs = [f for f in fields if norm(A[i].get(f)) != norm(row.get(f))]
        if diffs:
            for f in diffs:
                dis.append({"id": i, "field": f, "answer": A[i].get(f, ""), "check": row.get(f, "")})
        else:
            agree += 1
    for d in dis:
        print("DISAGREE %s [%s]: answer=%r | check=%r" % (d["id"], d["field"], d["answer"], d["check"]))
    for i in notfound:
        print("NOT IN ANSWERS %s" % i)
    print("summary: %d checked · %d agree · %d item(s) disagree · %d not in answers"
          % (len(chk), agree, len({d['id'] for d in dis}), len(notfound)))
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["id", "field", "answer", "check"])
            w.writeheader()
            w.writerows(dis)
        print("disagreements written to %s" % a.out)
    return 0


def main():
    ap = argparse.ArgumentParser(description="Checks for the master item list (read-only on inputs, no network).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check"); p.add_argument("file"); p.add_argument("--expected"); p.add_argument("--require")
    p = sub.add_parser("merge"); p.add_argument("out"); p.add_argument("inputs", nargs="+")
    p = sub.add_parser("list"); p.add_argument("file"); p.add_argument("--confidence", choices=LEVELS)
    p = sub.add_parser("diff"); p.add_argument("old"); p.add_argument("new"); p.add_argument("--ignore", default="changed_in_round")
    p = sub.add_parser("compare"); p.add_argument("answers"); p.add_argument("checks")
    p.add_argument("--fields", required=True); p.add_argument("--out")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit({"check": cmd_check, "merge": cmd_merge, "list": cmd_list, "diff": cmd_diff, "compare": cmd_compare}[a.cmd](a))


if __name__ == "__main__":
    main()
