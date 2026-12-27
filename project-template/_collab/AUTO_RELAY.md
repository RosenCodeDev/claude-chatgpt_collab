# AUTO-RELAY: taking turns without the human pressing Enter

Each AI app wakes **itself** up every few minutes using its own built-in feature ("the alarm"), reads `STATUS.md`, and takes its turn when it's due. **Neither app ever launches, types into or controls the other.** They cooperate only through the files. Stopping needs one app; starting needs both, because each app can only switch on its own alarm.

**The alarm in each tool:**
- **Claude Code (VS Code extension, or the Code tab of the Claude desktop app; never both on the same project):** create a session-scoped recurring task with your scheduling tool (CronCreate). Use a cron of `*/<interval> * * * *`, with the prompt `Auto-relay tick: follow _collab/AUTO_RELAY.md → Each tick`. If you have no scheduling tool, ask the human to type: `/loop <interval>m Auto-relay tick: follow _collab/AUTO_RELAY.md → Each tick`. To stop it, find it with CronList and remove it with CronDelete (or tell the human to stop the loop). To change its interval, remove it and create it again with the new cron (hourly: `7 * * * *`). The alarm runs only while VS Code and this chat stay open.
- **Codex (desktop app):** use the automation tool to create a **heartbeat** automation attached to **this thread**, every `<interval>` minutes, with the prompt `Auto-relay tick: follow _collab/AUTO_RELAY.md → Each tick`. Propose it for the human's approval if your tool asks for that. To stop it, delete that automation. To change its interval, update the automation.
- **Any other tool:** if it has no built-in self-wake feature, it runs in manual mode. Tell the human to type "Take your turn" in that app when STATUS says it's that app's turn.

`<interval>` = **Check interval** in BRIEF.md (default 10 minutes). The **slow interval** is 60 minutes; it's used only while the other app looks stuck (see Each tick, step 4).

---

## Starting (the human says "start auto-relay", "resume", "let them run"…)

1. Read STATUS.md. **If "Brief approved by human" isn't "yes" with a date, don't start.** Tell the human the brief must be approved first, and what's still missing.
   - **If Whose turn still starts with `HUMAN`,** the human's decisions haven't been recorded yet. Record them first (protocol §7, "Resuming"), then continue. Otherwise the alarms would switch straight off again.
2. Update STATUS:
   - **Work mode** = `COLLAB (message shown <time>)`, if it isn't COLLAB already. If it was `WORKER ONLY`, the human has changed their mind: record that as a Human entry (protocol §5);
   - **Auto-relay** = `ON`;
   - **Relay started** = now, if Auto-relay was OFF or PAUSED before (otherwise leave it);
   - **Last updated**.
3. Create **your own** alarm (above). Never try to create the other app's alarm.
4. Tell the human, in plain words:
   - If Auto-relay was already ON when you read STATUS, the other app started first. Say: "Both alarms are on. You can leave. I'll stop by myself when the work is ready for your review."
   - Otherwise say: "My alarm is on. Now type **start auto-relay** in **<the other app>**. It will ask you to approve its alarm."
5. If it's your turn now and **Turn state** is READY, start the turn straight away (`AGENTS.md` → Taking a turn).

## Worker only (the human says "worker only", "no collab", "no reviewer" or "no relay")

Collab mode is the default. This is the human's explicit opt-out: the Worker does the whole job alone, without the Reviewer's check.

1. Update STATUS:
   - **Work mode** = `WORKER ONLY (human's choice, YYYY-MM-DD HH:MM)`;
   - **Auto-relay** = `OFF (worker only)`;
   - **Whose turn** = WORKER (unless it's the human's turn);
   - **Last updated**.
   Then run `status_tool.py check`.
2. Record a Human entry: `Hn.m Worker only`, quoting the human's words, `**Status:** NOTED`.
3. Remove **your own** alarm, if you have one. The other app's alarm switches itself off at its next tick, because Auto-relay is OFF.
4. Tell the human, in plain words:
   - If you're the Worker: "Done: worker only. I'll do the whole job here, without the Reviewer's check, and tell you when it's ready. You don't need <the other app> for this project. To switch back to collab mode, type **start auto-relay**." Then start or continue the Worker's turn (`ROLE_WORKER.md` → "Worker-only mode").
   - If you're the Reviewer: "Done: worker only. I won't check the work. Now type **take your turn** in **<the Worker's app>**. To switch back to collab mode, type **start auto-relay** in both apps."

## Each tick (when your alarm fires)

Keep idle ticks cheap. Run `python -B _collab/tools/status_tool.py tick --me claude` (in Codex: `--me codex`). It reads only STATUS.md, does the clock arithmetic, and prints one `VERDICT:` line naming which case below applies. Act on that case and reply in one short line. If it prints `CANNOT DECIDE`, or the script can't run, **read only the top table of STATUS.md** and apply the cases yourself. Don't read other files unless you're taking a turn.

0. **The brief is approved but Work mode is `not chosen yet`** (the tool says WORK MODE NOT CHOSEN) → don't take a turn. Reply with the work-mode message from `KICKOFF.md` Step 6, follow that step, and stop.
1. **Auto-relay is OFF or PAUSED** → remove your alarm. Reply in one line, for example "Relay paused by the human; my alarm is off." Stop.
2. **Whose turn is `HUMAN REVIEW` or starts with `HUMAN`** → remove your alarm. Reply "Waiting for the human: <reason>; my alarm is off." Stop.
3. **It's your role's turn:**
   - If your alarm is on the slow interval, set it back to the normal interval first.
   - **Turn state READY:**
     - First check the **max run time**. If now minus **Relay started** is more than **Max run time**, don't start. Set Auto-relay = `OFF (max run time reached)`, write a line in **Message for the human**, remove your alarm, and stop.
     - Otherwise, take the full turn (`AGENTS.md` → Taking a turn).
   - **Turn state IN PROGRESS for your own role** → a previous session was interrupted. Resume it (protocol §2).
4. **It's the other role's turn:**
   - Turn state READY and **Last updated** more than **30 minutes** ago → the other app isn't picking up its turn. It may be closed, or its alarm may be off.
   - Turn state IN PROGRESS and **Last updated** more than **90 minutes** ago → the other app looks stuck. It may be waiting for a permission prompt.
   - **In either case, don't switch off. Slow down instead,** so the relay carries on by itself once the other app recovers (for example, after the human approves its waiting permission prompt in the morning):
     - If your alarm is on the normal interval, change it to the **slow interval** (60 minutes).
     - Append one line to `_collab/RELAY_NOTES.md`: `YYYY-MM-DD HH:MM <Role (Tool)>: <other app> looks stuck since <Last updated> (<not picking up its turn | turn not progressing>). Checking hourly now. Please check that <other app> is open and isn't waiting for a permission prompt.`
     - Reply with the same message, so the human sees it in this chat too.
     - If your alarm is already slow, reply in one line and do nothing else.
     - **Don't write to STATUS:** it isn't your turn.
   - **Max run time** still applies. If now minus **Relay started** is more than **Max run time**, remove your alarm, append a line to `RELAY_NOTES.md` saying so, and stop.
   - Otherwise (the other app is working normally): if your alarm is on the slow interval, set it back to normal, and append "recovered" to `RELAY_NOTES.md`. Reply in one line ("Not my turn: <role>, <state>.") and do nothing else.

## Ending a turn under auto-relay

Follow your role file as usual. **When you set Whose turn to `HUMAN REVIEW` or `HUMAN: …`:**
- also set **Auto-relay** = `OFF (<reason>)`;
- write a plain-language **Message for the human**: what's ready, where to look (`deliverables/HUMAN_REVIEW.md`) and what they need to decide;
- remove your alarm.

The other app switches its alarm off at its next tick.

**Never work around a permission prompt or a security block** to keep the relay going. Waiting for the human is the correct behaviour.

## Pausing (the human says "pause", "stop the relay", "hold on"…)

1. Set **Auto-relay** = `PAUSED (by the human, <time>)` and **Last updated**. If you're the app whose turn it is and you were interrupted mid-turn, leave Turn state as `IN PROGRESS`, so the turn can resume later.
2. Remove your own alarm.
3. Tell the human: "Paused. My alarm is off. **<The other app>** will notice within about <interval> minutes and switch its alarm off too. If it's in the middle of a turn, it finishes that turn first, unless you press its Stop button. Tell me what you'd like to change. When you're ready, type **resume** in both apps."
4. When the human then gives new direction:
   - discuss it until you're aligned;
   - record it as a **Human entry** (`HN.k`) in `REVIEW_CHAT.md`, and update BRIEF.md only if the human says the brief itself changes;
   - then remind them to type **resume** in both apps.
