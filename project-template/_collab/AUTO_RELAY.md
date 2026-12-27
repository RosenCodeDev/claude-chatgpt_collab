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
   - **Work mode** = `COLLAB (message shown <time>)`, if it's `not chosen yet`.
     - If it's `WORKER ONLY` and you're the **Worker**, leave it: the human is only switching on the Worker's alarm.
     - If it's `WORKER ONLY` and you're the **Reviewer**, the human wants the Reviewer back. Set COLLAB and record a Human entry (protocol §5).
   - **Auto-relay** = `ON`;
   - **Relay started** = now, if Auto-relay was OFF or PAUSED before (otherwise leave it);
   - **Last updated**.
3. Create **your own** alarm (above). Never try to create the other app's alarm.
4. **Reply with the status board,** in the same format and under the same rules as the work-mode message (`KICKOFF.md` Step 6, step 4): plain text, names from STATUS Roles, and your own line first written as `on`. Use the version that fits:
   - **Auto-relay was already ON when you read STATUS** (the other app is on):

     > **Both sides on. Mode: collab with auto-relay (default).**
     >
     > - <Worker app> (Worker): on.
     > - <Reviewer app> (Reviewer): on, checking each stage when <Worker app> hands it over.
     >
     > You can leave now. Keep both apps open and the laptop awake.
     > To work without <Reviewer app> (Reviewer), type **worker only** here.

     If you're the Worker, your line is `on, starting in a few minutes.` (or `on, working.` if the work is under way), and the Reviewer's line is `on.`
   - **Otherwise** (you're the first one on): the work-mode message from `KICKOFF.md` Step 6 for your role, with the headline `**Auto-relay on. Mode: collab with auto-relay (default).**`.
   - **Work mode is `WORKER ONLY` and you're the Worker:** the worker-only board (below, "Worker only").
5. **End your reply there.** If it's your turn, your alarm takes it at its next tick (`AGENTS.md` → Taking a turn). Don't start it in the same reply.

## Worker only (the human says "worker only", "no collab", "no reviewer" or "no relay")

Collab mode is the default. This is the human's explicit opt-out: there's no Reviewer, and the Worker does the whole job alone. **Auto-relay stays as it is.** The Worker's alarm keeps the work going, and brings it back after an interruption; the Reviewer's alarm switches itself off.

1. Update STATUS:
   - **Work mode** = `WORKER ONLY (human's choice, YYYY-MM-DD HH:MM)`;
   - **Whose turn** = WORKER (unless it's the human's turn);
   - **Last updated**.
   Then run `status_tool.py check`.
2. Record a Human entry: `Hn.m Worker only`, quoting the human's words, `**Status:** NOTED`.
3. **If you're the Reviewer,** remove your own alarm. **If you're the Worker,** keep yours. If it isn't on yet, create it (above) and set Auto-relay = `ON` and **Relay started** = now.
4. **Reply with the worker-only board** (plain text, names from STATUS Roles), then end your reply:

   > **Worker only. Mode: no Reviewer.**
   >
   > - <Worker app> (Worker): on, doing the whole job alone.
   > - <Reviewer app> (Reviewer): off for this project.
   >
   > To bring <Reviewer app> back, type **start auto-relay** in <Reviewer app>.

   If you're the Reviewer and the Worker's alarm isn't on (Auto-relay isn't ON), the Worker's line is `<Worker app> (Worker): type **start auto-relay** there to switch it on.`
   The Worker carries on under `ROLE_WORKER.md` → "Worker-only mode".

## Each tick (when your alarm fires)

Keep idle ticks cheap. Run `python -B _collab/tools/status_tool.py tick --me claude` (in Codex: `--me codex`). It reads only STATUS.md, does the clock arithmetic, and prints one `VERDICT:` line naming which case below applies. Act on that case and reply in one short line. If it prints `CANNOT DECIDE`, or the script can't run, **read only the top table of STATUS.md** and apply the cases yourself. Don't read other files unless you're taking a turn.

0. **The brief is approved but Work mode is `not chosen yet`** (the tool says WORK MODE NOT CHOSEN) → don't take a turn. Reply with the work-mode message from `KICKOFF.md` Step 6, follow that step, and stop.
0b. **Work mode is `WORKER ONLY` and you're the Reviewer** (the tool says WORKER ONLY) → remove your alarm. Reply "Worker only: no review in this project; my alarm is off." Stop.
0c. **Work mode is `WORKER ONLY`, you're the Worker, and Whose turn says REVIEWER** (the tool says HANDED TO A REVIEWER) → there's no Reviewer, so never wait. Set **Whose turn** back to WORKER and **Turn state** to READY, then take the turn (`ROLE_WORKER.md` → "Worker-only mode").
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
