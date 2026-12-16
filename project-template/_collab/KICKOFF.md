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
9. **Roles:** who is the Worker and who is the Reviewer? Default: Worker = Claude Code, Reviewer = Codex. Either way works.
10. **Checkpoints:** propose 1–3. A typical set is Checkpoint 1 = plan or first draft, and Checkpoint 2 = final version.
   - **For large, repetitive tasks** (for example, research on 100 companies), recommend making **Checkpoint 1 a small pilot batch**, about 10% of the items. The Reviewer checks every pilot item, and the rest of the work starts only after the pilot's fixes are confirmed.
   - That way the Reviewer catches a systematic mistake (a wrong method, source or format) before it's repeated 100 times.
   - Checkpoint 2 is then the remaining items.
11. **Limits** (offer the defaults): at most **3 fix rounds per checkpoint**, maximum auto-relay run time **6 hours**, check interval **10 minutes**.

## Step 2: Write the brief and agree it

- Fill in `_collab/BRIEF.md` (keep its headings).
- Show the human a **short plain-language summary**, not the whole file, and ask: "Is this right?"
- Repeat until they're happy.

## Step 3: Set up the project files

- `_collab/STATUS.md`:
  - Roles as agreed; **Brief approved by human** = `no`; **Auto-relay** = `OFF`; Round `0 (kickoff)`; Stage = `Kickoff: brief check by the other app`; **Turn state** = READY; **Last updated**.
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

## Step 6: The human's approval (in whichever app the human is in)

When the human says something like "approved", "looks good, go" or "approved, start auto-relay":

1. In STATUS, set:
   - **Brief approved by human** = `yes, YYYY-MM-DD HH:MM`;
   - **Whose turn** = WORKER and **Turn state** = READY;
   - Round `0 (kickoff)`;
   - Stage = `Checkpoint 1: W1 Plan`;
   - **Last updated**.
2. Record a Human entry `H0.1 Brief approved` in REVIEW_CHAT.md, with `**Status:** NOTED`.
3. If they also said "start auto-relay", follow `AUTO_RELAY.md` → Starting. Otherwise tell them:

> The brief is approved. To let the agents work on their own, type **start auto-relay** here and then in **<the other app>**. Or, to run turn by turn, type **take your turn** in **<the Worker's app>**.
