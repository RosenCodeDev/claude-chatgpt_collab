"""open_items.py: list the chat items that still need action, READ-ONLY and with no network.

Instead of re-reading the whole (growing) REVIEW_CHAT.md every turn, run this, then read only the latest round
plus the line ranges it prints. Standard library only. Run with the approved Python and -B:

  python -B _collab/tools/open_items.py                  -> items not yet closed, with their line ranges
  python -B _collab/tools/open_items.py --all            -> every item
  python -B _collab/tools/open_items.py <path/to/REVIEW_CHAT.md>

An item starts at a heading "### R2.3 ...", "### W2.1 ..." or "### H2.1 ..." and its status is the first
"**Status:** ..." line under it. Closed statuses: RESOLVED, APPLIED, NOTED. Everything else counts as open
(OPEN, FIXED, DISPUTED, ESCALATED, TO APPLY, or a missing Status line, which is reported as a problem).
"""
import argparse
import os
import re
import sys

CLOSED = {"RESOLVED", "APPLIED", "NOTED"}
COUNTED = ("OPEN", "DISPUTED", "FIXED", "ESCALATED")


def main():
    ap = argparse.ArgumentParser(description="List chat items that still need action (read-only).")
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "REVIEW_CHAT.md")
    ap.add_argument("chat", nargs="?", default=here)
    ap.add_argument("--all", action="store_true", help="list every item, including closed ones")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    with open(a.chat, encoding="utf-8-sig") as fh:
        lines = fh.read().splitlines()

    items, cur, last_round = [], None, (None, None)
    for n, line in enumerate(lines, start=1):
        m = re.match(r"^###\s+([RWH]\d+\.\d+)\b\s*(.*)$", line)
        if m or re.match(r"^#{1,3}\s", line) or line.strip() == "---":
            if cur:
                cur["end"] = n - 1
                cur = None
        r = re.match(r"^##\s+Round\s+(\d+)", line)
        if r:
            last_round = (r.group(1), n)
        if m:
            cur = {"id": m.group(1), "title": m.group(2).strip(), "start": n, "end": len(lines), "status": None}
            items.append(cur)
            continue
        if cur and cur["status"] is None:
            s = re.match(r"^\*\*Status:\*\*\s*(.+?)\s*$", line)
            if s:
                cur["status"] = s.group(1).strip().upper()

    counts = {k: 0 for k in COUNTED}
    shown = 0
    for it in items:
        st = it["status"] or "NO STATUS LINE"
        for k in COUNTED:
            if st.startswith(k):
                counts[k] += 1
        is_open = not any(st.startswith(c) for c in CLOSED)
        if a.all or is_open:
            shown += 1
            print("%-7s %-16s lines %d-%d  %s" % (it["id"], st, it["start"], it["end"], it["title"]))
    if last_round[0] is not None:
        print("latest round: Round %s, starting at line %d (read from there to the end)" % last_round)
    print("items: %d total · %d listed | for STATUS: OPEN %d · DISPUTED %d · FIXED %d · ESCALATED %d"
          % (len(items), shown, counts["OPEN"], counts["DISPUTED"], counts["FIXED"], counts["ESCALATED"]))
    missing = [it["id"] for it in items if it["status"] is None and not it["id"].startswith("H")]
    if missing:
        print("PROBLEM: no Status line under %s" % ", ".join(missing))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
