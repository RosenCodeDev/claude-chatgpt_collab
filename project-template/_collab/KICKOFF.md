# KICKOFF: agreeing the task with the human (Round 0)

Whichever app the human starts with runs this kickoff. The human isn't technical. Use plain language, ask a few questions at a time, offer sensible defaults, and give a recommendation rather than a list of options.

## Step 1: Interview

Cover all of these. Skip anything the human has already told you.

1. **Goal:** what should exist at the end, and who is it for?
2. **Inputs:** which files or information should be used? Suggest copying them into `inputs/`. If they must stay where they are, record their full paths in the brief as read-only references, and read one of them now, in each app, while the human is there. A permission prompt then appears now, not in the middle of an unattended turn.
3. **Deliverables:** what files should come out, in `deliverables/`, **in the human's chosen format**: Word, PDF, PowerPoint, Excel, markdown, or something else. Also ask about rough size or length, and any template or layout to follow.
   - Check each format against the machine profile ("Producing files"), and say plainly whether the approved tools can make it.
   - If they can't, say so now, and propose the closest safe alternative. Never plan to install a converter.
   - For a deck, a Word document or a workbook, tell the human now: the agents can't see the finished pages on this computer. They measure the layout by script (`layout_check.py`), which catches most problems but not all, so the human should page through the file at the end.
   - Only if a deliverable is a markdown file with tables, ask: "Do you also want an Excel copy of the tables?" (default: no).
4. **What one item is** (for list-like work): a file, a company, a contract…? Where does the full list come from, and what is each item's id? Use a natural key anyone can derive from the sources, such as the file path or the company name as written in the list. Ids that are file paths use forward slashes. If each item has several result fields that each need their own evidence (for example 75 companies × 40 columns), agree one row per item and field, with the id `<item> | <field>`. This lets both sides check by script that nothing was skipped. For a single report, the agents keep a list of its claims instead.
5. **Web research** (ask only if the machine profile says built-in web search is allowed; otherwise it's no): does the task need information from the internet? If yes, the agents use only their app's own built-in web search, read-only, with exact citations, and they save no files. Ask whether client or company names may appear in search queries (default: no). Default: no web research.
6. **What "done and good" looks like:** turn the human's answer into **3–8 acceptance criteria that a reviewer can test**. Propose them yourself, and the human confirms. Example: "Every number in the summary matches the source spreadsheet," not "high quality".
   - **If the work could run short** (web research, or a lot of material), also ask: "If the agents can't cover everything, what matters most?" Write the answer in the brief under **Priority if work runs short**. Default: the acceptance criteria, in order. The agents look into those things first, and they still report what they didn't finish.
7. **Decisions reserved for the human:** what the agents must never decide on their own.
8. **Sensitive content:** client names, personal data or anything confidential in the inputs? Note how it should be handled.
9. **Roles:** **the app running this kickoff is the Worker, and the other app is the Reviewer**, unless the human explicitly says otherwise. Don't ask about it: state it in the summary ("I'll be the Worker, Codex the Reviewer"), so the human can change it if they want. Either way works.
10. **Checkpoints:** propose 1–3. A typical set is Checkpoint 1 = plan or first draft, and Checkpoint 2 = final version.
   - **For large, repetitive tasks** (for example, research on 100 companies), recommend making **Checkpoint 1 a small pilot batch**, about 10% of the items. The Reviewer checks every pilot item, and the rest of the work starts only after the pilot's fixes are confirmed.
   - That way the Reviewer catches a systematic mistake (a wrong method, source or format) before it's repeated 100 times.
   - Checkpoint 2 is then the remaining items.
11. **Limits** (offer the defaults): at most **3 fix rounds per checkpoint**, maximum auto-relay run time **6 hours**, check interval **10 minutes**.

## Step 2: Write the brief and agree it

- Fill in `_collab/BRIEF.md` (keep its headings).
- Show the human a **short plain-language summary**, not the whole file, and ask: "Is this right?"
- Repeat until they're happy.
- When you ask for approval, ask only about the brief. If your app offers answer buttons, label them like "Approve the brief" or "Change something". **Never offer a combined choice such as "Approved, start now".** How the work runs is settled in Step 6, which always shows the work-mode message.

## Step 3: Set up the project files

- `_collab/STATUS.md`:
  - Roles as agreed; **Brief approved by human** = `no`; **Work mode** = `not chosen yet`; **Auto-relay** = `OFF`; Round `0 (kickoff)`; Stage = `Kickoff: brief check by the other app`; **Turn state** = READY; **Last updated**.
  - **Whose turn** = the role of the **other** app. The app that didn't write the brief checks it with fresh eyes.
  - Then run `python -B _collab/tools/status_tool.py check` and fix anything it reports.
- `_collab/REVIEW_CHAT.md`: add `## Round 0: Kickoff, YYYY-MM-DD` with a three-line summary of the brief, then a handoff block.
- `_collab/WORK_LOG.md`: add L-001 "Kickoff: brief written".
- **Only if the brief says `Web research: yes`:** add `"WebSearch"` and `"WebFetch"` to the `allow` list in `.claude/settings.json`, so Claude's unattended turns aren't stopped by web prompts. Tell the human you're doing it. Never add them when the brief says no.

## Step 4: Hand the brief check to the other app

Tell the human exactly what to do, in plain words:

> Now open this same folder in **<the other app>**:
> - **ChatGPT/Codex app:** start a new chat, and pick this folder as the project or workspace.
> - **Claude:** in VS Code (File → Open Folder → this folder, then a new Claude chat), or in the Claude desktop app's **Code** tab with this folder selected. Use only one Claude app per project.
>
> Then paste: **Please check the brief of this collab project.**

## Step 5: The brief check (done by the other app)

- Read AGENTS.md, BRIEF.md and STATUS.md.
- Check that:
  - every acceptance criterion is testable;
  - it's clear what one item is and where the full list comes from;
  - the inputs exist and can be read with the approved tools: actually read one, including any that stay outside this folder, and look for `!!! NOT READ` lines (protocol §4);
  - each deliverable's format can actually be produced with the approved tools (machine profile → "Producing files");
  - the deliverables, checkpoints and limits are clear.
- If you're the Reviewer, make the inputs baseline (`ROLE_REVIEWER.md` → R1).
- **Ask the human directly** about anything unclear. With their OK, append the answers to BRIEF.md under **Clarifications agreed at kickoff**.
- Post a short note under Round 0 in the chat: "Brief checked; <n> clarifications added."

## Step 6: The human's approval, and the work-mode message (in whichever app the human is in)

**This step is never skipped, shortened or merged into the work.** It applies to **any** approval, however it comes:
- typed ("approved", "looks good", "go", "start now");
- clicked on an answer button;
- implied ("fine, carry on").

**The default is collab mode:** both apps take turns automatically (auto-relay). The human can opt out only by saying so explicitly.

1. In STATUS, set:
   - **Brief approved by human** = `yes, YYYY-MM-DD HH:MM`;
   - **Work mode** = `COLLAB (message shown YYYY-MM-DD HH:MM)`;
   - **Whose turn** = WORKER and **Turn state** = READY;
   - Round `0 (kickoff)`;
   - Stage = `Checkpoint 1: W1 Plan`;
   - **Last updated**.
   - Then follow `AUTO_RELAY.md` → Starting, steps 2–3 (Auto-relay ON and your own alarm), but **not** its steps 4–5. The message below replaces them.
2. Record a Human entry `H0.1 Brief approved` in REVIEW_CHAT.md, with `**Status:** NOTED`, and the line `Work mode: COLLAB (default); work-mode message shown.`
3. Run `python -B _collab/tools/status_tool.py check`. It must say STATUS OK.
4. **Your whole reply to the human is the work-mode message: the status board below.** It's the same format in both apps, and the same in `AUTO_RELAY.md` → Starting.
   - **Names come from STATUS Roles,** never from memory. `<Worker app>` and `<Reviewer app>` are `Claude Code` or `Codex`. Check which one you are (the app you're running in) against Roles before writing.
   - **Your own line says `on, …`.** If your alarm is still waiting for the human's OK, write `waiting for your OK above` instead of `on`. If you have no alarm tool, write `type /loop … (see AUTO_RELAY.md)`.
   - **The other app's line** says `type **start auto-relay** there to switch it on.` If the other app is the Worker, add `The work starts there.`
   - **Write it as plain text in the chat.** Never put it only in a button, a question box, a summary card or a task list. If your app also shows answer buttons, they come after it. An "approve" button never stands in for this message.
   - **End your reply there. Don't start the work in the same reply.** Your alarm starts the first turn at its next tick.

**The work-mode message, if you're the Worker:**

> **Brief approved. Mode: collab with auto-relay (default).**
>
> - <Worker app> (Worker): on, starting in a few minutes.
> - <Reviewer app> (Reviewer): type **start auto-relay** there to switch it on.
>
> To work without <Reviewer app> (Reviewer), type **worker only** here.

**If you're the Reviewer:**

> **Brief approved. Mode: collab with auto-relay (default).**
>
> - <Worker app> (Worker): type **start auto-relay** there to switch it on. The work starts there.
> - <Reviewer app> (Reviewer): on, checking each stage when <Worker app> hands it over.
>
> To work without <Reviewer app> (Reviewer), type **worker only** here.

**If the human then says "worker only"** (or "no collab", "no reviewer", "no relay"): follow `AUTO_RELAY.md` → "Worker only".

**The check catches a skipped message:** `status_tool.py check` fails while the brief is approved and **Work mode** is still `not chosen yet`. `AGENTS.md` → "Taking a turn" stops any turn in that state, and `status_tool.py tick` does the same for an alarm.
