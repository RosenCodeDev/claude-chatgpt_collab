"""status_tool.py: check the status board and decide an auto-relay tick BY SCRIPT. READ-ONLY, no network.

STATUS.md is the one place where the two apps coordinate, and it is rewritten by hand every turn. This tool
checks it, and does the clock arithmetic of an auto-relay tick, so neither depends on an agent's mental sums.
It never writes anything: you still make every change yourself. Standard library only; run with -B:

  python -B _collab/tools/status_tool.py check
        Run it after you overwrite STATUS.md. Problems (exit code 1): a missing field, a value that is not
        allowed, a time that cannot be read, more than 40 lines, or open-item counts that differ from what
        open_items.py finds in REVIEW_CHAT.md. Once the Worker has handed over its first checkpoint, a missing
        or empty method sheet (_collab/worker/method.md, PROTOCOL §10) is a problem too. So is an approved brief
        whose Work mode is still 'not chosen yet': the human was never shown the work-mode message (KICKOFF.md
        Step 6), and the problem line repeats that message. Notes are not errors.

  python -B _collab/tools/status_tool.py tick --me claude        (or: --me codex)
        Run it at every auto-relay tick. It prints one VERDICT line (what applies now and what to do) and one
        line of facts. The rules themselves are in AUTO_RELAY.md -> Each tick. If it prints CANNOT DECIDE
        (exit code 2), read the top table of STATUS.md and decide yourself.

Options: --status <path to STATUS.md>, --chat <path to REVIEW_CHAT.md>, --method <path to the method sheet>,
--now "YYYY-MM-DD HH:MM" (for tests),
--stale-ready 30 and --stale-progress 90 (minutes after which the other app counts as stuck).
"""
import argparse
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import open_items  # noqa: E402  (same folder)

FIELDS = ["Whose turn", "Turn state", "Roles", "Brief approved by human", "Work mode", "Auto-relay", "Relay started",
          "Max run time", "Round", "Stage", "What to do next", "Open items", "Last updated", "Message for the human"]
ROW = re.compile(r"^\|\s*\*\*(.+?)\*\*\s*\|\s*(.*?)\s*\|\s*$")
STAMP = re.compile(r"(\d{4}-\d{2}-\d{2})[ T](\d{1,2}:\d{2})")
IN_PROGRESS = re.compile(r"^IN PROGRESS:\s*(Worker|Reviewer)\s*\((.+?)\)\s*since\s*(.+)$", re.I)
ROLES = re.compile(r"Worker\s*=\s*(.+?)\s*[·,;|/]\s*Reviewer\s*=\s*(.+?)\s*$", re.I)
EMPTY = ("", "-", "—", "–", "n/a")
MODE = re.compile(r"^(COLLAB|WORKER ONLY)\b.*\d{4}-\d{2}-\d{2}[ T]\d{1,2}:\d{2}")
# Repeated here (word for word as in KICKOFF.md Step 6) so that an agent that skipped that step is shown the
# message by the check itself, with the app names filled in from the Roles line.
WORKER_MSG = [
    "**Brief approved. Mode: collab with auto-relay (default).**",
    "- {worker} (Worker): on, starting in a few minutes.",
    "- {reviewer} (Reviewer): type **start auto-relay** there to switch it on.",
    "To work without {reviewer} (Reviewer), type **worker only** here.",
]
REVIEWER_MSG = [
    "**Brief approved. Mode: collab with auto-relay (default).**",
    "- {worker} (Worker): type **start auto-relay** there to switch it on. The work starts there.",
    "- {reviewer} (Reviewer): on, checking each stage when {worker} hands it over.",
    "To work without {reviewer} (Reviewer), type **worker only** here.",
]


def mode_message(board):
    """The problem line for an approved brief whose work-mode message was never shown, with both versions filled in."""
    m = ROLES.search(board.get("Roles", ""))
    worker, reviewer = (m.group(1), m.group(2)) if m else ("<Worker app>", "<Reviewer app>")
    fill = lambda lines: "\n".join("        " + l.format(worker=worker, reviewer=reviewer) for l in lines)
    return ("the human has not been shown the work-mode message (KICKOFF.md Step 6). Do that step now: set Work mode to "
            "'COLLAB (message shown <time>)', switch on auto-relay on your side, and make the message below your WHOLE "
            "reply, as plain text in the chat, never only in a button or a box. Then end your reply; don't start work in it."
            "\n      If you are %s (the Worker), the message is:\n%s"
            "\n      If you are %s (the Reviewer), the message is:\n%s"
            % (worker, fill(WORKER_MSG), reviewer, fill(REVIEWER_MSG)))


def parse_board(text):
    """The top table of STATUS.md as {field: value}; a repeated field keeps its first value."""
    out = {}
    for line in text.splitlines():
        m = ROW.match(line)
        if m:
            out.setdefault(m.group(1).strip(), m.group(2).strip())
    return out


def stamp(value):
    m = STAMP.search(value or "")
    if not m:
        return None
    try:
        return datetime.datetime.strptime("%s %s" % (m.group(1), m.group(2)), "%Y-%m-%d %H:%M")
    except ValueError:
        return None


def max_minutes(value):
    """'6 hours' -> 360; None if the text gives no number (for example 'none')."""
    v = (value or "").lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(hours?|hrs?|h\b|minutes?|mins?|m\b)", v)
    if not m:
        return None
    n = float(m.group(1))
    return n * 60 if m.group(2).startswith("h") else n


def span(minutes):
    minutes = max(0, int(round(minutes)))
    return "%d min" % minutes if minutes < 60 else "%d h %02d min" % divmod(minutes, 60)


def turn_role(whose):
    w = (whose or "").strip().upper()
    return w.capitalize() if w in ("WORKER", "REVIEWER") else None


def my_role(board, me):
    m = ROLES.search(board.get("Roles", ""))
    if not m:
        return None, "the Roles line is not 'Worker = <tool> · Reviewer = <tool>'"
    key = me.strip().lower()
    names = ("codex", "chatgpt", "gpt") if key in ("codex", "chatgpt", "gpt") else (key,)
    hits = [role for role, tool in (("Worker", m.group(1)), ("Reviewer", m.group(2))) if any(n in tool.lower() for n in names)]
    if len(hits) != 1:
        return None, "'%s' matches %s in Roles (%s)" % (me, "both roles" if hits else "neither role", board.get("Roles", ""))
    return hits[0], None


# ---------------------------------------------------------------- check
def check(text, chat_lines=None, now=None, method_ok=None):
    """Return (problems, notes). method_ok: is the method sheet there and not empty? (None = not looked at)"""
    now = now or datetime.datetime.now()
    board = parse_board(text)
    problems, notes = [], []
    for f in FIELDS:
        if f not in board:
            problems.append("field missing from the table: **%s**" % f)
    n_lines = len(text.splitlines())
    if n_lines > 40:
        problems.append("STATUS.md has %d lines; keep it under 40 (history belongs in WORK_LOG.md and REVIEW_CHAT.md)" % n_lines)

    whose = board.get("Whose turn", "")
    if "Whose turn" in board and not (whose in ("WORKER", "REVIEWER", "HUMAN REVIEW") or whose.startswith("HUMAN:")):
        problems.append("Whose turn is '%s'; it must be exactly WORKER, REVIEWER, HUMAN REVIEW or 'HUMAN: decision needed'. "
                        "The other app acts only on these exact words." % whose)
    state = board.get("Turn state", "")
    ip = IN_PROGRESS.match(state)
    if "Turn state" in board and state != "READY":
        if not ip:
            problems.append("Turn state is '%s'; it must be READY or 'IN PROGRESS: <Role> (<Tool>) since <YYYY-MM-DD HH:MM>'" % state)
        else:
            if not stamp(ip.group(3)):
                problems.append("Turn state: the time after 'since' is not YYYY-MM-DD HH:MM")
            if turn_role(whose) and ip.group(1).capitalize() != turn_role(whose):
                problems.append("Turn state says %s is working, but Whose turn is %s" % (ip.group(1), whose))
    if "Roles" in board and not ROLES.search(board["Roles"]):
        problems.append("Roles is '%s'; write it as 'Worker = <tool> · Reviewer = <tool>'" % board["Roles"])
    approved = board.get("Brief approved by human", "").lower()
    if "Brief approved by human" in board and not (approved == "no" or approved.startswith("yes")):
        problems.append("Brief approved by human is '%s'; it must be 'no' or 'yes, <YYYY-MM-DD HH:MM>'" % board["Brief approved by human"])
    mode = board.get("Work mode", "")
    if "Work mode" in board:
        if mode.lower().startswith("not chosen"):
            if approved.startswith("yes"):
                problems.append(mode_message(board))
        elif not MODE.match(mode):
            problems.append("Work mode is '%s'; it must be 'not chosen yet', 'COLLAB (message shown <YYYY-MM-DD HH:MM>)' "
                            "or 'WORKER ONLY (human's choice, <YYYY-MM-DD HH:MM>)'" % mode)
    relay = board.get("Auto-relay", "")
    if mode.startswith("WORKER ONLY") and whose == "REVIEWER":
        problems.append("Work mode is WORKER ONLY, so there is no Reviewer: Whose turn must not be REVIEWER "
                        "(ROLE_WORKER.md -> Worker-only mode)")
    if "Auto-relay" in board and not re.match(r"^(ON|OFF|PAUSED)\b", relay):
        problems.append("Auto-relay is '%s'; it must start with ON, OFF or PAUSED" % relay)
    if relay.startswith("ON") and whose.startswith("HUMAN"):
        problems.append("Whose turn is the human's but Auto-relay is still ON; set it to 'OFF (<reason>)' when you hand "
                        "over to the human (AUTO_RELAY.md -> Ending a turn)")
    if relay.startswith("ON") and not stamp(board.get("Relay started", "")):
        problems.append("Auto-relay is ON but Relay started has no time (YYYY-MM-DD HH:MM); the max run time cannot be checked")
    last = board.get("Last updated", "")
    if "Last updated" in board:
        t = stamp(last)
        if not t:
            if approved.startswith("yes") or last not in EMPTY:
                problems.append("Last updated is '%s'; write the time as YYYY-MM-DD HH:MM (get it with: date \"+%%Y-%%m-%%d %%H:%%M\")" % last)
        elif t > now + datetime.timedelta(minutes=5):
            problems.append("Last updated (%s) is in the future; get the time with: date \"+%%Y-%%m-%%d %%H:%%M\"" % last)
        elif now - t > datetime.timedelta(minutes=10) and state == "READY" and turn_role(whose):
            notes.append("Last updated is %s old. If you have just finished your turn, set it to the time now." % span((now - t).total_seconds() / 60))
    if "Max run time" in board and max_minutes(board["Max run time"]) is None:
        notes.append("Max run time is '%s', not a number of hours: the relay will not stop by itself on a time limit" % board["Max run time"])
    if "Open items" in board:
        got = dict((k.upper(), int(v)) for k, v in re.findall(r"(OPEN|DISPUTED|FIXED|ESCALATED)\s*(\d+)", board["Open items"], re.I))
        if len(got) != 4:
            problems.append("Open items is '%s'; write it as 'OPEN n · DISPUTED n · FIXED n · ESCALATED n' "
                            "(copy the counts from open_items.py)" % board["Open items"])
        elif chat_lines is not None:
            real = open_items.counts(open_items.parse(chat_lines)["items"])
            if real != got:
                problems.append("Open items says %s, but REVIEW_CHAT.md has %s (run open_items.py and copy its counts)"
                                % (" · ".join("%s %d" % (k, got[k]) for k in open_items.COUNTED),
                                   " · ".join("%s %d" % (k, real[k]) for k in open_items.COUNTED)))
    # The method sheet is written at W1 of the first checkpoint. From the Worker's first handover on, it must exist.
    round_no = re.match(r"\s*(\d+)", board.get("Round", ""))
    handed_over = whose in ("REVIEWER", "HUMAN REVIEW") or (round_no and int(round_no.group(1)) >= 1)
    if method_ok is False and approved.startswith("yes") and handed_over:
        problems.append("no method sheet: _collab/worker/method.md is missing or empty. The Worker writes it at W1 of the "
                        "first checkpoint (PROTOCOL §10); every helper and the Reviewer work from it. If the rules of "
                        "this job are kept in another file, method.md must still exist and hold them")
    return problems, notes


# ---------------------------------------------------------------- tick
def tick(text, me, now=None, stale_ready=30, stale_progress=90):
    """Return (exit code, verdict line, facts line) for one auto-relay tick (AUTO_RELAY.md -> Each tick)."""
    now = now or datetime.datetime.now()
    board = parse_board(text)

    def cannot(why):
        return 2, "VERDICT: CANNOT DECIDE (%s) -> read the top table of STATUS.md and decide yourself (AUTO_RELAY.md -> Each tick)." % why, ""

    for f in ("Whose turn", "Turn state", "Auto-relay"):
        if f not in board:
            return cannot("no **%s** row in the table" % f)
    whose, state, relay = board["Whose turn"], board["Turn state"], board["Auto-relay"]
    last, started = stamp(board.get("Last updated", "")), stamp(board.get("Relay started", ""))
    limit = max_minutes(board.get("Max run time", ""))
    ran = (now - started).total_seconds() / 60 if started else None
    idle = (now - last).total_seconds() / 60 if last else None
    facts = "facts: now %s | whose turn: %s | turn state: %s | last updated: %s | relay has run: %s of %s" % (
        now.strftime("%Y-%m-%d %H:%M"), whose, state,
        "%s ago" % span(idle) if idle is not None else "unknown",
        span(ran) if ran is not None else "unknown", span(limit) if limit else "no limit")

    if (board.get("Brief approved by human", "").lower().startswith("yes")
            and board.get("Work mode", "").lower().startswith("not chosen")):
        return 0, ("VERDICT: WORK MODE NOT CHOSEN (the brief is approved, but the human was never shown the work-mode "
                   "message) -> do NOT take a turn. Reply with the message in KICKOFF.md Step 6, follow that step, stop."), facts
    if not relay.startswith("ON"):
        return 0, "VERDICT: RELAY IS OFF (Auto-relay = %s) -> remove your alarm, reply in one line, stop." % relay, facts
    if whose.startswith("HUMAN"):
        return 0, "VERDICT: WAITING FOR THE HUMAN (%s) -> remove your alarm, reply in one line, stop." % whose, facts
    turn = turn_role(whose)
    if not turn:
        return cannot("Whose turn is '%s'" % whose)
    mine, why = my_role(board, me)
    if not mine:
        return cannot(why)
    if mine == "Reviewer" and board.get("Work mode", "").startswith("WORKER ONLY"):
        return 0, ("VERDICT: WORKER ONLY (the human chose no Reviewer) -> remove your alarm, reply in one line, stop."), facts
    if mine == "Worker" and board.get("Work mode", "").startswith("WORKER ONLY") and turn == "Reviewer":
        return 0, ("VERDICT: WORKER ONLY, BUT HANDED TO A REVIEWER (there is none; never wait for it) -> set Whose turn "
                   "back to WORKER, Turn state READY, then take the turn: carry on with the next checkpoint, or finish "
                   "with HUMAN_REVIEW.md (ROLE_WORKER.md -> Worker-only mode)."), facts
    ip = IN_PROGRESS.match(state)
    if state != "READY" and not ip:
        return cannot("Turn state is '%s'" % state)
    over = limit is not None and ran is not None and ran > limit

    if turn == mine:
        if ip:
            if ip.group(1).capitalize() != mine:
                return cannot("it is %s's turn but Turn state names %s" % (mine, ip.group(1)))
            return 0, ("VERDICT: MY TURN, INTERRUPTED (%s) -> if your alarm is on the slow interval set it back to normal; "
                       "then resume the turn from the last logged step (PROTOCOL §2)." % state), facts
        if over:
            return 0, ("VERDICT: MAX RUN TIME REACHED (%s, limit %s) -> do NOT start the turn. Set Auto-relay = "
                       "'OFF (max run time reached)', write a line in Message for the human, remove your alarm, stop."
                       % (span(ran), span(limit))), facts
        return 0, ("VERDICT: MY TURN, READY (I am the %s) -> if your alarm is on the slow interval set it back to normal; "
                   "then take the full turn (AGENTS.md -> Taking a turn)." % mine), facts

    if over:
        return 0, ("VERDICT: MAX RUN TIME REACHED (%s, limit %s) and it is not my turn -> remove your alarm, append a line "
                   "to RELAY_NOTES.md saying so, stop. Don't write to STATUS." % (span(ran), span(limit))), facts
    if idle is None:
        return cannot("Last updated is '%s'" % board.get("Last updated", ""))
    if state == "READY" and idle > stale_ready:
        return 0, ("VERDICT: PARTNER NOT PICKING UP ITS TURN (%s, READY for %s; limit %d min) -> slow down, don't switch off: "
                   "follow AUTO_RELAY.md -> Each tick, step 4. Don't write to STATUS." % (whose, span(idle), stale_ready)), facts
    if ip and idle > stale_progress:
        return 0, ("VERDICT: PARTNER LOOKS STUCK (%s, no progress update for %s; limit %d min) -> slow down, don't switch off: "
                   "follow AUTO_RELAY.md -> Each tick, step 4. Don't write to STATUS." % (whose, span(idle), stale_progress)), facts
    return 0, ("VERDICT: NOT MY TURN (%s, %s, updated %s ago) -> if your alarm is on the slow interval, set it back to normal "
               "and append 'recovered' to RELAY_NOTES.md. Reply in one line and do nothing else."
               % (whose, "READY" if state == "READY" else "IN PROGRESS", span(idle))), facts


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Check STATUS.md, or decide an auto-relay tick (read-only).")
    ap.add_argument("cmd", choices=("check", "tick"))
    ap.add_argument("--me", help="tick: which app you are: claude or codex")
    ap.add_argument("--status", default=os.path.join(here, "..", "STATUS.md"))
    ap.add_argument("--chat", default=os.path.join(here, "..", "REVIEW_CHAT.md"))
    ap.add_argument("--method", default=os.path.join(here, "..", "worker", "method.md"))
    ap.add_argument("--now", help='for tests: "YYYY-MM-DD HH:MM"')
    ap.add_argument("--stale-ready", type=int, default=30)
    ap.add_argument("--stale-progress", type=int, default=90)
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    now = stamp(a.now) if a.now else None
    if a.now and not now:
        sys.exit('ERROR: --now must be "YYYY-MM-DD HH:MM"')
    try:
        with open(a.status, encoding="utf-8-sig") as fh:
            text = fh.read()
    except OSError as e:
        if a.cmd == "tick":
            print("VERDICT: CANNOT DECIDE (cannot open %s) -> read the top table of STATUS.md and decide yourself." % a.status)
            return 2
        sys.exit("ERROR: cannot open %s (%s)" % (a.status, e.strerror or e))

    if a.cmd == "tick":
        if not a.me:
            sys.exit("ERROR: tick needs --me claude or --me codex")
        code, verdict, facts = tick(text, a.me, now, a.stale_ready, a.stale_progress)
        print(verdict)
        if facts:
            print(facts)
        return code

    chat_lines = None
    if os.path.exists(a.chat):
        chat_lines = open_items.read_lines(a.chat)
    try:
        with open(a.method, "rb") as fh:
            method_ok = bool(fh.read().strip())
    except OSError:
        method_ok = False
    problems, notes = check(text, chat_lines, now, method_ok)
    for n in notes:
        print("note: " + n)
    if chat_lines is None:
        print("note: %s not found, so the open-item counts were not compared" % a.chat)
    if problems:
        print("PROBLEMS: %d (fix STATUS.md, then run this again)" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    print("STATUS OK: every field is present and readable")
    return 0


if __name__ == "__main__":
    sys.exit(main())
