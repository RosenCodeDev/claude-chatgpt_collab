"""open_items.py: list the chat items that still need action, READ-ONLY and with no network.

Instead of re-reading the whole (growing) REVIEW_CHAT.md every turn, run this, then read only the latest round
plus the line ranges it prints. Standard library only. Run with the approved Python and -B:

  python -B _collab/tools/open_items.py                  -> items not yet closed, with their line ranges
  python -B _collab/tools/open_items.py --all            -> every item
  python -B _collab/tools/open_items.py <path/to/REVIEW_CHAT.md>

An item starts at a heading "### R2.3 ...", "### W2.1 ..." or "### H2.1 ..." and its status is the first
"**Status:** ..." line under it. Closed statuses: RESOLVED, APPLIED, NOTED. Everything else counts as open
(OPEN, FIXED, DISPUTED, ESCALATED, ANSWERED, TO APPLY, or a missing Status line).

It also prints:
  - the counts for STATUS.md;
  - the STAGE GATE: whether the next checkpoint may start, and what blocks it (PROTOCOL §5);
  - PROBLEMS (exit code 1): an item written with the wrong kind of heading (it would otherwise be invisible
    here), a duplicate item number, a missing or misspelled Status line, or a status that is not allowed.
    Fix these in the chat before handing over. Text inside ``` code blocks is ignored.
"""
import argparse
import os
import re
import sys

CLOSED = ("RESOLVED", "APPLIED", "NOTED")
COUNTED = ("OPEN", "DISPUTED", "FIXED", "ESCALATED")
KNOWN = COUNTED + CLOSED + ("ANSWERED", "TO APPLY")
ITEM = re.compile(r"^###\s+([RWH]\d+\.\d+)\b\s*(.*)$")
ALMOST_HEAD = re.compile(r"^\s*#{1,6}\s*\**\s*([RWH]\d+\.\d+)\b")
ALMOST_BOLD = re.compile(r"^\s*\*\*\s*([RWH]\d+\.\d+)\b")
TAG = re.compile(r"\[\s*(must[ -]?fix|suggestion|question)\s*\]", re.I)
STATUS = re.compile(r"^\*\*Status:\*\*\s*(.+?)\s*$")
STATUS_ALMOST = re.compile(r"^\s*(?:[-+]\s+)?[*_]{0,2}\s*Status\s*[*_]{0,2}\s*:\s*[*_]{0,2}\s*(.+?)\s*[*_]{0,2}\s*$", re.I)


def parse(lines):
    """Return {"items": [...], "last_round": (number, line) or (None, None), "problems": [...]}."""
    items, problems, cur, last_round, fenced = [], [], None, (None, None), False
    for n, line in enumerate(lines, start=1):
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        m = ITEM.match(line)
        if m or re.match(r"^#{1,3}\s", line) or line.strip() == "---":
            if cur:
                cur["end"] = n - 1
                cur = None
        r = re.match(r"^##\s+Round\s+(\d+)", line)
        if r:
            last_round = (r.group(1), n)
        if m:
            tag = TAG.search(m.group(2))
            sev = re.sub(r"[ -]+", " ", tag.group(1)).capitalize() if tag else None
            cur = {"id": m.group(1), "title": m.group(2).strip(), "start": n, "end": len(lines),
                   "status": None, "severity": sev}
            items.append(cur)
            continue
        # something that looks like an item but would not be found
        if not line.lstrip().startswith(">"):
            am = ALMOST_HEAD.match(line)
            if not am:
                bm = ALMOST_BOLD.match(line)
                if bm and (TAG.search(line) or line.rstrip().endswith("**")):
                    am = bm
            if am:
                problems.append("line %d looks like item %s but is not written as '### %s [Must fix | Suggestion | "
                                "Question] title', so it is NOT counted: %s" % (n, am.group(1), am.group(1), line.strip()[:90]))
            elif re.match(r"^#{1,6}\s", line) and TAG.search(line):
                problems.append("line %d has a severity tag but no item number (### R<round>.<k> ...), so it is "
                                "NOT counted: %s" % (n, line.strip()[:90]))
        if cur and cur["status"] is None:
            s = STATUS.match(line)
            if s:
                cur["status"] = s.group(1).strip().strip("*`_ ").upper()
            elif not line.lstrip().startswith(">"):
                s = STATUS_ALMOST.match(line)
                if s:
                    cur["status"] = s.group(1).strip().strip("*`_ ").upper()
                    problems.append("%s (line %d): write the status line exactly as '**Status:** %s'"
                                    % (cur["id"], n, cur["status"]))
    seen = {}
    for it in items:
        seen.setdefault(it["id"], []).append(it["start"])
        st = it["status"]
        if st is None:
            if not it["id"].startswith("H"):
                problems.append("no Status line under %s (line %d)" % (it["id"], it["start"]))
        elif not any(st.startswith(k) for k in KNOWN):
            problems.append("%s (line %d): status '%s' is not one of %s" % (it["id"], it["start"], st, ", ".join(KNOWN)))
    for i, where in seen.items():
        if len(where) > 1:
            problems.append("item number %s is used %d times (lines %s); every item needs its own number"
                            % (i, len(where), ", ".join(map(str, where))))
    return {"items": items, "last_round": last_round, "problems": problems}


def counts(items):
    out = {k: 0 for k in COUNTED}
    for it in items:
        for k in COUNTED:
            if (it["status"] or "").startswith(k):
                out[k] += 1
    return out


def is_open(it):
    return not any((it["status"] or "").startswith(c) for c in CLOSED)


def gate(items):
    """(blockers, to decide by hand) for the stage gate of PROTOCOL §5."""
    block, by_hand = [], []
    for it in items:
        st, i = it["status"] or "", it["id"]
        if i.startswith("H"):
            if st.startswith("TO APPLY"):
                block.append("%s (Human entry still TO APPLY)" % i)
            continue
        if not st:
            block.append("%s (no Status line)" % i)
        elif st.startswith("OPEN") or st.startswith("DISPUTED"):
            block.append("%s (%s)" % (i, st.split()[0]))
        elif st.startswith("FIXED") and it["severity"] == "Must fix":
            block.append("%s (Must fix still at FIXED: the Reviewer must confirm the fix first)" % i)
        elif st.startswith("ESCALATED") and it["severity"] == "Must fix":
            by_hand.append(i)
        elif not any(st.startswith(k) for k in KNOWN):
            block.append("%s (status '%s' is not allowed)" % (i, st))
    return block, by_hand


def read_lines(path):
    with open(path, encoding="utf-8-sig") as fh:
        return fh.read().splitlines()


def default_chat():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "REVIEW_CHAT.md")


def main(argv=None):
    ap = argparse.ArgumentParser(description="List chat items that still need action (read-only).")
    ap.add_argument("chat", nargs="?", default=default_chat())
    ap.add_argument("--all", action="store_true", help="list every item, including closed ones")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        lines = read_lines(a.chat)
    except OSError as e:
        sys.exit("ERROR: cannot open %s (%s)" % (a.chat, e.strerror or e))
    res = parse(lines)
    items, last_round = res["items"], res["last_round"]
    shown = 0
    for it in items:
        if a.all or is_open(it):
            shown += 1
            print("%-7s %-16s lines %d-%d  %s" % (it["id"], it["status"] or "NO STATUS LINE", it["start"], it["end"], it["title"]))
    if last_round[0] is not None:
        print("latest round: Round %s, starting at line %d (read from there to the end)" % last_round)
    c = counts(items)
    print("items: %d total · %d listed | for STATUS: OPEN %d · DISPUTED %d · FIXED %d · ESCALATED %d"
          % (len(items), shown, c["OPEN"], c["DISPUTED"], c["FIXED"], c["ESCALATED"]))
    block, by_hand = gate(items)
    extra = (" | decide by hand: %s (an ESCALATED Must fix blocks only if it concerns the method or many items)"
             % ", ".join(by_hand)) if by_hand else ""
    if block:
        print("stage gate: BLOCKED, the next checkpoint may not start: %s%s" % ("; ".join(block), extra))
    else:
        print("stage gate: CLEAR (no OPEN or DISPUTED item, no Must fix waiting at FIXED, no Human entry TO APPLY)%s" % extra)
    if res["problems"]:
        print("PROBLEMS: %d (fix these in the chat, then run this again)" % len(res["problems"]))
        for p in res["problems"]:
            print("  - " + p)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
