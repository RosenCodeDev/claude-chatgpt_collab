# Changelog

## 1.11.1 (2026-12-27)
In worker-only mode, the Worker can no longer end up waiting for a Reviewer that never comes. Before, the exception sat only at the end of ROLE_WORKER.md, while three ordinary steps still said "hand over to the Reviewer".
- **ROLE_WORKER.md:** a first line says to read Work mode before anything else, and that in worker-only mode the Worker never hands over or waits. The handoff step, the stage gate and the checkpoint step each carry the worker-only exception. AGENTS.md → "Taking a turn" says the same.
- **Alarm check:** in worker-only mode, a Worker that handed over to a Reviewer anyway gets the verdict HANDED TO A REVIEWER at its next tick: take the turn back and carry on. Before, it would have counted the missing Reviewer as "not picking up" and kept waiting. `status_tool.py check` already refused a Reviewer's turn in worker-only mode.
- **Self-test:** 157 cases (was 156).

## 1.11.0 (2026-12-27)
The work-mode message is now a short status board, the same in both apps, worded the way the human chose. The app the kickoff runs in is the Worker by default. Nothing is installed; the tool change uses the standard library only.
- **The message (KICKOFF.md Step 6)** has one line per app:
  > **Brief approved. Mode: collab with auto-relay (default).**
  > - <Worker app> (Worker): on, starting in a few minutes.
  > - <Reviewer app> (Reviewer): type **start auto-relay** there to switch it on.
  >
  > To work without <Reviewer app> (Reviewer), type **worker only** here.

  If the approval comes in the Reviewer's app, the lines swap ("…switch it on. The work starts there." / "on, checking each stage when <Worker app> hands it over."). The app names always come from STATUS Roles.
- **The Reviewer reminds too:** the reply to "start auto-relay" (AUTO_RELAY.md → Starting) uses the same board. The headline is "Both sides on" once both alarms are on, with "You can leave now"; otherwise it's "Auto-relay on". "Worker only" is answered with a worker-only board. The turn starts at the next tick, never in the same reply.
- **The check fills in the names:** `status_tool.py check` now prints both versions of the message, with the real app names taken from Roles. The self-test checks that they match KICKOFF.md word for word, and that the names swap when Codex is the Worker.
- **Roles by default (KICKOFF item 9):** the app running the kickoff is the Worker, unless the human says otherwise. It's stated in the brief summary, not asked.
- **Worker only keeps the Worker's alarm:** Auto-relay stays ON, so the Worker resumes by itself after an interruption, within the max run time. The Reviewer's alarm switches itself off (new tick verdict WORKER ONLY). "Worker only" can be typed in either app, and "start auto-relay" in the Reviewer's app brings the Reviewer back.
- **Self-test:** 156 cases (was 152).

## 1.10.0 (2026-12-27)
Collab mode is the default, and the message that says so can't be skipped. In a project kicked off in the Claude desktop app, the approval came as "Approved, start now". The Worker never showed the auto-relay keywords and worked alone. Nothing is installed; the tool change uses the standard library only.
- **The work-mode message (KICKOFF.md Step 6)** is shown after any approval, typed or clicked. It says that collab mode with auto-relay is on and that the app's own alarm is already on. It gives the keyword for the other app (**start auto-relay**) and the opt-out (**worker only**). It's the agent's whole reply, as plain text in the chat, never only a button or a box. The work starts at the alarm's next tick, not in the same reply. Approval questions no longer offer a combined "approve and start" choice (Step 2).
- **New STATUS field, Work mode:** `not chosen yet` · `COLLAB (message shown <time>)` · `WORKER ONLY (human's choice, <time>)`.
- **The message is checked by script:**
  - `status_tool.py check` fails while the brief is approved and Work mode is `not chosen yet`, and its problem line repeats the full message;
  - `tick` answers WORK MODE NOT CHOSEN and no turn is taken;
  - AGENTS.md → "Taking a turn" stops a turn in that state;
  - a self-test case checks that the script's copy of the message matches KICKOFF.md word for word.
- **Worker-only mode** (AUTO_RELAY.md → "Worker only", ROLE_WORKER.md → "Worker-only mode"): the human's explicit opt-out. The Worker does every checkpoint alone, still with its own QC and blind checks. It hands straight to the human, and HUMAN_REVIEW.md says that no Reviewer checked the work. The check rejects worker only with the relay ON, or with a Reviewer's turn. "Start auto-relay" switches back to collab mode.
- **Always-loaded rule:** the global commands (installed into both apps) say that any approval of a collab brief is answered with the work-mode message.
- **Self-test:** now 152 cases (was 145).

## 1.9.0 (2026-12-27)
New projects no longer depend on the master copy. The master folder had gone missing, and setting up a new project broke, because the skill copied the template from the master folder's path. Nothing is installed or downloaded; the installer change uses the standard library only.
- **Template bundled with the skill:** the installer copies `project-template/` byte for byte into `~/.claude/skills/new-collab-project/project-template/` and `~/.codex/skills/new-collab-project/project-template/`. "Set up this folder as a collab project" copies from there, so it works even if the master copy and every old project are deleted. Re-running the installer keeps the bundled copy identical to the master's: changed files are copied again, and files the master no longer has are removed (only inside that bundled folder). `--check` and `--dry-run` report the bundled folder in one line per app. `--uninstall` removes it.
- **Fallback, in plain words:** if the bundled copy is missing, the skill uses the master copy's template and says so. If both are missing, it stops and tells the user how to get the master copy back: the OneDrive recycle bin, or Code → Download ZIP on GitHub in their browser. It never searches other folders, copies from an old project, or downloads anything itself. The global commands give the same instruction for any command that needs the master copy.
- **The master copy is named as such:** `Collab System MASTER - do not work in or delete`. README, AGENTS.md and INSTALL.md say what the folder is for, and that the GitHub repo is its backup.
- **A template change now needs "update my installed settings"** (master AGENTS.md, README §7, INSTALL A, TOOL_REVIEW step 7), because new projects are copied from the installed copy.

## 1.8.1 (2026-12-16)
Three follow-ups to 1.8.0, aimed at the one case it left open: a helper that runs out and doesn't say so. Nothing is installed; the tool changes use the standard library only.
- **Closing line, checked by script:** every helper's notes file (`<batch>-notes.md`) ends with `Ended: done N, not finished N, hit a limit: yes/no, searches N, pages N`. `items_tool.py batches` reads it and marks a batch `CHECK` if the line is missing, if its counts differ from the saved rows, or if it reports a limit while no row is marked `Not finished`. In the pilot, 16 researchers admitted a search limit in their notes, and only 7 said so on a row.
- **Aimed blind check (Worker only):** `items_tool.py sample --batches <batch files>` keeps the sample the same size, but draws half of its High items first from the later rows of batches that hit a limit or thin out, then from the later rows of the other batches. The Reviewer's draw stays plain random, because the error rate is measured from it; the Reviewer runs `batches` on the Worker's files instead.
- **Fewer false alarms from the batch report:** with 4 or more batches, a batch is marked "thinner toward the end" only if it drops clearly more than the other batches do. Run on a copy of the pilot's 70 researcher files, the 1.8.0 rule marked 29 (24 of them had not run out: the later fields were simply harder); the new rule marks 1.
- **Searches are counted:** `batches` adds up the searches the helpers used, so the next batches are sized from a measurement.
- **Web starting size, checked against the pilot's files:** about 30 rows per helper where rows share their sources (unchanged: 53 of the 56 pilot researchers sent after the first wave finished at that size), about 10 where each row needs a search of its own (new, and a guess). In the first wave, 13 of 14 researchers started in the same minute ran out, while 7 sent nine minutes later with the same brief did not; so protocol §13 now says to send fewer helpers at a time when helpers that ran together run out.
- **Wording:** repeated sentences in the protocol and role files were merged, so the new rules add little to their length (about 1% for the protocol plus one role file).
- **Self-test:** now 145 cases (was 130).

## 1.8.0 (2026-12-16)
Two gaps found by a second review of the first pilot's process files. Both were about enforcement: the right idea existed, but nothing checked it. Nothing is installed; the tool changes use the standard library only.
- **Sizing the helpers (protocol §13, both roles, every kind of work):** a batch is sized by two measured loads, the text a helper must read and the results it must produce (fewer where each needs web research). Nobody assigns a label. With more than about 4 batches, one or two go first and the rest are sized from how they ended; a pilot checkpoint is that trial. Small jobs skip the trial and get no extra helpers.
- **Work a helper can't finish:** in the pilot, 23 of 70 researchers ran out of web searches, and a cell left empty for that reason looked the same as "nothing found". Every helper brief now says: work in the order of importance, and mark what you couldn't finish as `Not finished`, never as a gap or a low rating. "Nothing found" must say what was searched.
- **Item-list checker:** `check` fails while a `Not finished` row is in the list, and counts rows kept as `Not fully searched:` (Medium at most). `compare` counts a checker's `Not finished` row as `NOT CHECKED`, never as an agreement. `sample` warns; `list --confidence "Not finished"` gives the rows to re-send. New `batches` command: per batch file, the unfinished rows and whether the batch thinned toward its end (a hint for re-sizing). New `rules` command: a fingerprint of the method sheet and the Worker's scripts, and what changed since the last one.
- **Second pass:** only the unfinished rows are re-sent, in small batches. What still can't be finished stays visible: in the deliverable in words, and counted and listed in a new "Not fully searched" section of `HUMAN_REVIEW.md`.
- **Method sheet:** `status_tool.py check` reports a missing `_collab/worker/method.md` once the first checkpoint is handed over. The Reviewer runs `items_tool.py rules` at every review, so a change to the shared rules is found by script, even in a fresh chat.
- **Kickoff:** one question when the work could run short: "If the agents can't cover everything, what matters most?" (BRIEF.md → "Priority if work runs short").
- **Lessons that aren't scripts:** each `SCRIPTS.md` has a second table for rules a role had to add to its helper briefs mid-run, and the batch sizes that worked. The tool review reads it and can propose a wording change to the template.
- **Self-test:** now 130 cases (was 112).
- Not done, on purpose: "one item per helper" as a default, a fixed number of searches, light/medium/heavy labels, a separate agent that sizes the work. The starting sizes are guesses from one pilot; each project's trial corrects them.

## 1.7.0 (2026-12-14)
Closes the gaps between what consulting work needs and what the fixed tools did, and says clearly what the agents may build for themselves. Nothing is installed: every addition uses libraries that were already in the bundled Python.
- **Scripts written during a project (protocol §14, core rules):** writing a plain-text script with what's already on the computer is now stated as allowed. Each script lives in the role's own `scripts/` folder, is tested on a case with a known answer, and gets one line in `SCRIPTS.md`. The Reviewer never checks the Worker's numbers with the Worker's script. Needing a library or program that isn't there means asking, never installing.
- **New `layout_check.py`:** measures a finished deck, document or workbook without drawing it (nothing on this laptop can). PowerPoint: text that won't fit its box or runs off the slide, tables that grow past the slide, overlaps, empty placeholders, leftover text, very small text, stretched pictures. Word: tables and pictures wider than the page, empty headings, broken cross-references, an unfilled table of contents, tracked changes left in. Excel: formulas without a saved result, error values, numbers that will show as `#####`. Both roles run it. It estimates, so the review summary now asks the human to page through each such file.
- **Document reader:** `--pictures <folder>` saves the pictures inside Office files and scanned PDF pages as images the AI can look at (`--pages` for chosen PDF pages), and the text names each picture file. Formulas without a saved result, results saved by a script and error values are named in a `!!! PARTIAL` line. Emails are read: `.eml` fully, Outlook `.msg` by the tool's own reader (sender, recipients, date, subject, body; attachments named).
- **Item-list checker:** new `numbers` command lists every number in a report, memo or deck that has no row in the claims list.
- **Excel deliverables:** values are worked out in Python; live formulas only with their calculated value saved (`xlsxwriter`).
- **Tool review (`TOOL_REVIEW.md`, new command "improve the tools from past projects"):** the only route by which something projects needed becomes a fixed tool. Only on the human's request. An agent reads the script records of finished projects, proposes in plain words, and after a yes writes the tool fresh with self-test cases. No examples folder, and no question about scripts at the end of a project.
- **Laptop profile:** libraries found by test added (xlsxwriter, pdfminer, pypdfium2, dateutil, sqlite3), with a new section "What this laptop can't do" (draw Office files, OCR, scipy and statsmodels).
- **Self-test:** now 112 cases over six tools (was 72 over five).
- **Master folder:** finished, checked changes are committed and pushed without asking (the human's standing instruction).

## 1.6.0 (2026-12-14)
One hardening pass over everything the process leans on. Both apps and every checker use the same scripts, so a blind spot in a script is a blind spot in every check. Found by an independent review, by tests of each tool, and by reading the process files of the first finished pilot (75 companies × 42 columns, 10 rounds).
- **Document reader (`office_to_text.py`): every part of a file is now either read or named.** New: PowerPoint tables (empty cells kept), charts, SmartArt, picture descriptions, links, comments and hidden slides; Excel dates and percentages shown with their meaning (`46096 [date 2026-03-15]`, `0.125 [12.5%]`), unusual number formats, cell notes, links, hidden rows and columns, charts, `--sheet <name>`; Word tracked changes (`[deleted: …][inserted: …]`), text boxes, charts, links, a mark on automatically numbered paragraphs; PDF page markers, pictures per page, and a fallback to the bundled `pypdf` when `pdftotext` fails; text and CSV files in Windows or UTF-16 encoding. Anything it can't read (pictures, embedded files, password-protected or unsupported files, charts without saved numbers) is named in a `!!! NOT READ` or `!!! PARTIAL` line at the top. Protocol §4: such content is unverified, not absent.
- **Item-list checker (`items_tool.py`):** `compare` now stops on a mistyped column name (it used to report "all agree"), takes several checker files, lists every sampled item no checker returned (`--expected`), counts results per confidence level, and writes a referee file that hides whose answer is whose (`--referee-out`). New `sample` command draws the blind-check sample and records its rule and random seed (it replaces `shuf`, which the pilot's Reviewer could not use). `check` reports damaged rows, placeholder evidence and ids that are probably the same item written differently. Files saved by Excel or PowerShell in other encodings are read instead of crashing.
- **Open-items lister (`open_items.py`):** flags anything that looks like an item but is written in the wrong form (it used to be silently left out of the counts), unknown statuses and duplicate numbers; ignores examples in code blocks; prints a `stage gate:` line (CLEAR or BLOCKED, with the reason).
- **New `status_tool.py` (read-only):** `check` validates the status board after every turn (fields, allowed values, times, counts against the chat); `tick` does the alarm's clock arithmetic and prints one verdict line, so an idle check no longer depends on mental sums. If it can't decide, the agent reads the board as before.
- **Excel-copy tool (`md_to_xlsx.py`):** codes with leading zeros and long ids stay text, line breaks become spaces, merged cells stay aligned, tables that aren't copied are counted, and the written file is opened again to confirm it loads.
- **Rules:** every checker and referee brief now says which files it may open, so a checker can't see an answer by accident; ids for work with several fields per item (`item | field`); a mirror or cached copy of a page the company filter blocks counts as getting around the block; the Reviewer saves the text of each deliverable and, in fix rounds, reads only what changed; what to do when a deliverable is open in Excel; test-read inputs that stay outside the project folder at kickoff.
- **Installer:** all or nothing. It works out every file first and stops, changing nothing, if a settings file isn't valid or a managed block has lost its END line (it used to remove the text below it). Files are written through a temporary file and read back.
- **New `install/test_tools.py`:** a read-only self-test of the five tools (72 cases, built in memory). The monthly check runs it, and also checks that the Python named in the project permission list exists, so a Codex update that breaks a tool is noticed.
- **Blocking rules:** Claude's list now also covers the PowerShell download shortcuts (`iwr`, `irm`, `curl`, `wget`), `certutil`, `bitsadmin`, `git clone`, web-client downloads, hidden windows, `claude` launched from a script, and the PowerShell forms of rules that existed only for Git Bash. Codex's list gains `iwr`, `irm`, `certutil`, `bitsadmin` and `Install-Package`.
- **Project permission list:** `cp` is pre-allowed for Claude (the rules ask for a copy every round).
- **Pilot results recorded:** Claude's session alarm (VS Code) and Codex's heartbeat both worked in the pilot. The Claude desktop app's Code tab is still to be confirmed.
- Not changed, on purpose: the auto-relay design and intervals, the sampling percentages, the size of the rule files. The review found nothing to gain there.

## 1.5.1 (2026-12-14)
- Web research: always ask the page reader for the exact words of a passage, never a summary. Some built-in page readers condense pages with a smaller model, which can turn a quote into a paraphrase. A quote counts as evidence only if it's word for word; the citation check confirms the exact words.
- Considered and rejected (the human's decision, 2026-12-14): routing helpers to lighter models. Codex can't yet reliably choose a model per helper, and on Claude only a narrow, low-saving version would have been safe. Every helper keeps using the model the human selected.

## 1.5.0 (2026-12-13)
Quality first, plus token savings that don't cost quality in normal cases:
- **Item list and script checks:** one master item list (`_collab/worker/items.csv`), or a claims list for documents. New tool `items_tool.py` checks completeness, duplicates and blank evidence over every item, merges batches, lists ids for sampling, diffs versions and finds disagreements. Ids are natural keys from the sources. Each checkpoint has its own expected subset, so a pilot isn't flagged as incomplete. Later checkpoints merge only their new batches, so earlier fixes are never overwritten. The Reviewer builds its own expected list and works out what changed itself. A change to a shared rule, source or script counts as changing every item that uses it.
- **Stage gate:** the next checkpoint starts only after the Reviewer has confirmed every Must-fix fix. An escalated method-level issue goes to the human first.
- **Method sheet** (`method.md`), given to every producer, verifier, auditor and referee; checked by the Reviewer at checkpoint 1.
- **`office_to_text.py --full`:** reads every Excel row and full cell values. By default it now warns `!!! TRUNCATED` whenever it cut something off. Value checks must use a full read.
- **Document mode:** every claim checked, a blind coverage pass and a consistency pass.
- **Web research** (allowed on this laptop by the human, 2026-12-13): only the apps' built-in search and page reading, only if the brief says yes; no files saved; no confidential details in queries; pages treated as information, not instructions; exact citations; a citation check. Core rule 4 says it's allowed only where the machine profile says so (this laptop: yes). Claude's WebSearch and WebFetch are added to a project's settings at kickoff, and only when its brief says yes.
- **Sampling:** the pilot is audited 100%; at least 10 High items (Worker) and 15 (Reviewer) are sampled. The measured error rate per confidence level is recorded and shown in `HUMAN_REVIEW.md`, which now also lists Medium items, declined suggestions and unreadable sources.
- **Rounds:** up to 3 fix rounds per checkpoint, instead of 4 rounds for the whole project. The rules now say how to resume after a human decision, and how the fix-round counter works. Worker items get an ANSWERED status, so they can't block the work. Declined suggestions aren't argued back and forth, and closed items aren't reopened without new evidence.
- **Auto-relay:** if the partner looks stuck, slow to hourly checks and note it in the new `RELAY_NOTES.md`, instead of switching off. The default check interval is now 10 minutes.
- **Token savings:** helpers save their own output and return summaries; new tool `open_items.py` lists open chat items, so the whole chat isn't re-read; referees settle large numbers of disagreements; rulebooks are re-read only in a new or summarised chat.
- **Big-job mode** (protocol §13): waves and QC helpers, only above about 15 batches or 150 items.

## 1.4.0 (2026-12-13)
- Fix rounds re-check only what changed: the Reviewer re-runs the cheap integrity check and blind re-checks only changed items (a fresh full sample only if calibration failed or more than ~20% of items changed); the Worker re-runs QC only on changed items. Effort per round now shrinks with the number of items in dispute instead of repeating the whole review.
- Kickoff: for large repetitive tasks, recommend Checkpoint 1 = a small pilot batch (~10%) reviewed in full, to catch systematic mistakes early.

## 1.3.1 (2026-12-11)
- check_machine.py also lists every other library in the bundled Python, so newly bundled libraries are noticed.
- Stated the limits of the monthly check: it may update only the machine profile and its dates, never the safety rules, blocking rules, protocol or template unless the user asks specifically.

## 1.3.0 (2026-12-11)
- Monthly check of the computer: the machine profile now has "Last checked" and "Next check due" dates (monthly). The global rules say agents offer the check once, in one line, only when it's due (or when part of the profile is found to be wrong), never during unattended turns.
- New read-only script install/check_machine.py (Python and libraries, tools, AI apps present, Claude org policy, install state) and INSTALL.md section D.

## 1.2.1 (2026-12-11)
- Machine profile: noted that the Codex-bundled Python is the only Python on the laptop and is used by every AI app (Codex, Claude in VS Code, Claude desktop). The Claude apps bring no Python or Node of their own (checked).

## 1.2.0 (2026-12-11)
- The Claude desktop app is now approved on the work laptop. Its Code tab can fill the Claude role: it uses the same ~/.claude settings (rules, deny rules, skills).
- New rule: use only one Claude app per project at a time (VS Code or the desktop Code tab), so two Claude windows can't take the same turn. Desktop chat and Cowork are not used for collab projects.
- Desktop app's session loop for auto-relay is not yet confirmed (to test in a pilot). Fall back to VS Code or manual mode.

## 1.1.1 (2026-12-10)
- Added AGENTS.md and CLAUDE.md at the master-folder root. Both apps read them automatically, so on a new computer the AI knows what this folder is, can tell whether the system is installed, and follows INSTALL.md.

## 1.1.0 (2026-12-10)
- Deliverables now come in exactly the format the brief names (Word, PDF, PowerPoint, Excel, markdown...). Kickoff checks that each format can be produced with the approved tools; Worker and Reviewer check the real files.
- The Excel copy of markdown tables is now optional (brief setting; default no) and never applies to non-markdown deliverables.
- Machine profile corrected: the Codex-bundled Python now includes python-docx, python-pptx, openpyxl, reportlab, pypdf, pdfplumber and pandas (tested). New "Producing files" table.

## 1.0.0 (2026-12-10)
- First version:
  - global safety rules (core plus machine profile) and blocking rules for Claude and Codex;
  - a generic Worker/Reviewer protocol with blind QC inside each role;
  - auto-relay through each app's own self-wake feature;
  - a guided kickoff, the `new-collab-project` skill, and the installer;
  - vetted tools `office_to_text.py` and `md_to_xlsx.py`.
- Installed on the Windows work laptop (profile `work-laptop-windows`).
