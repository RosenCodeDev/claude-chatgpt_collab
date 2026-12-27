# Design notes: why it's built this way

For the human and for future agents changing the system. First written for version 1.0.0 (2026-12-10); last updated for 1.8.1 (2026-12-16).

## The problem

Two company-approved AI tools, used together as a Worker and a Reviewer:
- **Claude Code**, at first only as a VS Code extension; since 2026-12-11 also the Code tab of the Claude desktop app, with the same settings, but one Claude app per project;
- **ChatGPT/Codex**, as a desktop app.

They take turns through shared files. Earlier versions of this way of working needed the human to type "you are the WORKER/REVIEWER, take your turn" for every turn, so the human was the bottleneck. The laptop is locked down and monitored, and harmless work was flagged twice for compiling code that a script then ran.

## Lessons carried over

1. **The safety rules must be global, not per project.** The second incident happened in a project that didn't yet carry the rules. → The rules are installed into `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md`, so they apply to every chat, plus blocking rules in both apps.
2. **A stricter requirement never justifies a riskier tool.** The second incident came from a new reading rule (read every Excel sheet separately) that seemed beyond the approved tools. → The rule is stated explicitly, and a vetted reader (`office_to_text.py`) ships with every project.
3. **Subagents must carry the rules.** → Every brief template starts with the security block.
4. **Independent QC inside each role:**
   - the Worker runs its own blind verifiers;
   - the Reviewer runs its own blind auditors and draws its own random samples;
   - disagreements are settled by the orchestrator reading the source itself, or, when there are many, by blind referees whose quotes the orchestrator checks.
   (Kept from the earlier protocol; referees added in 1.5.0.)
5. **Everything has to be resumable from files.** Any turn can run in a fresh session or a different tool. (Kept.)
6. **Smaller files.** The earlier protocol was 48 KB and was re-read every turn. → The core protocol and the role files are split, so each role reads only its own file. STATUS stays under 40 lines, which keeps idle auto-relay checks cheap.
7. **The output format is the human's choice, per project.** The earlier project's "markdown report plus Excel copy" was specific to that task.
   - Deliverables now come in whatever format the brief names (Word, PDF, PowerPoint, Excel, markdown…), checked at kickoff against what the approved tools can produce.
   - HTML tables apply only to markdown files the human reads.
   - The Excel copy of markdown tables happens only if the brief asks for it.
   - Agent files use plain markdown.
   (The human's decisions, 2026-12-10.)

## How the relay is automated, and why this way

Each app wakes **itself** with its own built-in feature:
- Claude: a session-scoped recurring task (`/loop`);
- Codex: a heartbeat automation on the thread.

Each one reads `STATUS.md` and acts only on its own turn. No process launches another, and nothing is scheduled in Windows. These features run inside apps that IT already allows. Safety valves:
- the relay can't start without the human's recorded approval;
- the alarms switch off at human review, escalation, a security block, PAUSED or the maximum run time;
- if the partner looks stalled, the healthy app slows to hourly checks and leaves a note in `RELAY_NOTES.md`, so the relay carries on by itself once the human approves a waiting prompt (1.5.0; before that it switched off);
- permission prompts stay on, so an unattended turn waits rather than working around them.

## Quality and efficiency rules (1.5.0), and why

The human's standard: no change may lower quality in normal cases. Token savings are kept only where quality is unaffected, or only affected in rare edge cases.

| Rule | Problem it solves |
|---|---|
| One master item list (CSV), with completeness, duplicates, changes and disagreements checked **by script** over every item (`items_tool.py`) | "Every item covered exactly once" and "re-check what changed" had nothing to rest on. A skipped file could go unnoticed, and the Reviewer had to trust the Worker's own account of what changed. |
| The Reviewer builds its own expected list and diffs the item list itself; a change to a shared rule, source or script counts as changing every item that uses it | Re-checking only changed items could miss a fix that ripples to other items. |
| A Must-fix fix must be confirmed before the next checkpoint starts | A wrong pilot fix could otherwise be copied into all the remaining items in the same turn. |
| Method sheet, given to every helper | Different helpers read the brief differently, which causes false disagreements and wasted rounds. It holds rules, not answers, so checks stay blind. |
| Full-read mode in `office_to_text.py`, plus a loud TRUNCATED warning | It showed only 30 rows per Excel sheet (enough for the earlier project's sorting task), so values beyond row 30 were never really checked. |
| A document mode: every claim checked, a blind coverage pass and a consistency pass | Item-style blind sampling didn't fit reports: gaps and internal contradictions weren't looked for. |
| Web research rules (built-in search only, exact citations, a citation check) | Web claims had no way of being checked. The human allowed built-in web search on 2026-12-13. |
| Pilot audited 100%; at least 15 High items sampled; error rate measured and reported; Medium items listed for the human | A 20% sample of a small pilot is about 2 items, which proves nothing, and the human never saw how reliable "High" really was. |
| Round limit per checkpoint (3 fix rounds); declined suggestions aren't argued back and forth | A whole-project cap of 4 rounds would stop a normal pilot-then-full job before it finished. |
| Helpers save their own files and return summaries; open items listed by script; referees for many disagreements; rulebooks re-read only in a new or summarised chat; 10-minute alarm | Token savings without losing checks. Raw output is also more trustworthy when saved by the helper itself. |
| Big-job mode (waves plus QC helpers; the lead still runs every script check, settles every disagreement and spot-checks one batch per helper) | An overloaded lead starts forgetting things. The mode switches on only for big jobs, so small ones don't pay for it. |

**Rejected:** checking Low items less often (the human decides them anyway). That would lower quality in a common case, because the checkers' views help the human decide.

## Hardening the tools the process leans on (1.6.0), and why

Both apps, and every producer, verifier, auditor and referee, read sources and compare answers with the **same scripts**. Two independent checkers can't catch what neither of them was shown, and a script that says "all agree" is believed. So a blind spot in a tool defeats the blind checks. An independent review tested each tool and read the process files of the first pilot; each row below was a failure reproduced on this laptop.

| Rule | Problem it solves |
|---|---|
| The reader either reads each part of a file or names it in a `!!! NOT READ` / `!!! PARTIAL` line; such content is "unverified, not absent" (protocol §4) | PowerPoint charts and tables, Excel cell notes, hidden rows and tracked changes were skipped or garbled without a word, so "the source doesn't say" could be wrong for both sides at once. |
| Excel dates, percentages and unusual number formats are shown with their meaning | A date read as `46096` and a share read as `0.125` invite wrong values and false disagreements. |
| `compare` stops on an unknown column, lists sampled items nobody checked, and writes the referee file itself | A mistyped column name reported "all agree"; a checker that skipped an item wasn't noticed; hiding whose answer is whose depended on the agent remembering to. |
| The sample is drawn by `items_tool.py sample`, with its seed recorded | `shuf` isn't available to Codex on Windows; the pilot's Reviewer wrote its own sampling code each round. |
| `open_items.py` flags near-miss items and prints the stage gate | A Must-fix written as `#### R1.2` or in bold was invisible to the counts, so the gate could open with work still outstanding. |
| `status_tool.py` checks the board and does the alarm's clock arithmetic | The board is the only link between the two apps and was written and read by hand. The pilot's log records a wrong hand-written time. |
| Checker and referee briefs name the only files they may open | "Blind" rested on the checker not looking. The answers sit in the same folder tree. |
| The Reviewer keeps the text of each deliverable and compares it between rounds | Fix rounds re-read the whole deliverable (190 KB in the pilot) and could still miss an unintended change elsewhere in the file. |
| The installer works out everything first and writes through a temporary file | A settings file that wasn't valid stopped it halfway, and a damaged block marker could remove the human's own text. |
| A self-test of the tools, run after every change and in the monthly check | The tools depend on libraries bundled with Codex, which Codex updates can change. |

**Not changed, on purpose:** the auto-relay design, the intervals, the sampling percentages and the size of the rule files. The review found no real gain there. Old `.xls` files still show dates and percentages as stored numbers (the reader says so), and Word's automatic clause numbers are marked `[#]`, not reconstructed: neither can be made reliable with the approved tools.

## Fixed tools and scripts written on the spot (1.7.0), and why

**The question:** should everything be a pre-made tool, or should the agents write what they need? Neither alone. Pre-made tools give the same result every time, but can't cover every task. Scripts written on the spot can do anything the laptop allows, but nobody has tested them.

**The split:**
- **Fixed, tested tools** for what *both* roles lean on: reading sources, comparing answers, drawing samples, the status board, measuring layout, tracing numbers. A blind spot there defeats the blind checks, so these are written once, carefully, with a self-test.
- **Scripts written during the project** for the task itself: calculations, data cleaning, building the deliverable. Protocol §14 sets the guardrails.

| Rule | Problem it solves |
|---|---|
| Writing a plain-text script with what's already on the computer is stated as allowed (core rules, protocol §14); needing anything else means asking | The rules said what's forbidden and left the allowed route implied. An agent that isn't sure may refuse a job it could do, or reach for a workaround. Both incidents on this laptop started with "the approved tools can't do this". |
| Each script is tested on a case with a known answer and recorded in one line (`SCRIPTS.md`) | A calculation script is believed like a calculator. Without a test, nobody knows whether it's right; without a record, the Reviewer doesn't know results depend on it. |
| The Reviewer never runs or copies the Worker's script; it recalculates its own way | Checking a number with the script that produced it proves nothing: the same mistake passes twice. |
| `layout_check.py` measures decks, documents and workbooks, and the human is told to page through them | Nothing on this laptop can draw an Office file as a picture, so neither AI can see a finished slide. Text that overflows its box was invisible to both sides. The tool estimates, so the review summary says plainly that a person must still look. |
| The reader saves pictures and scanned pages as images (`--pictures`) | "Pictures: NOT READ" was honest but a dead end. Both apps can look at an image, so a pasted table or a scan can now be checked by looking. Each side looks for itself. |
| The reader names formulas without a saved result, results saved by a script, and error values | A formula written by a script has no result until Excel opens the file: the reader showed an empty value and nobody was warned. `xlsxwriter` saves `0` for an uncalculated formula, which looks like a real number. |
| `items_tool.py numbers` lists every number in a report that has no row in the claims list | "Find claims without a row" depended on a checker reading carefully. Numbers are what a consulting report is judged on, and a script can find every one. |
| Emails (`.eml`, `.msg`) are read; attachments are named, not read | Client material often arrives as saved emails. They were read by a rough text scan. |

**How a good script becomes a fixed tool, and why there's no examples folder.** A script written in a project is lost when the project ends. Three routes were weighed:
- *Ask the human at the end of each project whether to keep it.* Rejected: most users can't read code, and with many projects nobody remembers which script was good. The system must not rest on a judgment the human can't make.
- *An "examples" folder that agents may look at but not rely on.* Rejected: an untested example that agents are told not to trust is either ignored (dead weight) or copied (an untested script spreading between projects, possibly with a client's details in it). Agents can already write a script on the spot; examples add little.
- *A tool review on request (`TOOL_REVIEW.md`).* Chosen. Each project leaves a one-line record per script. When the human asks, an agent reads the records of finished projects, looks for a need that came up twice or that both roles lean on, and proposes a tool in plain words. On a yes it writes the tool fresh (nothing copied, nothing from a client), with cases in the self-test. The agent judges the code and the test is the gate; the human only says yes or no to a plain description.

**Not changed, on purpose:** no library or program is installed to close a gap (no LibreOffice for drawing slides, no OCR, no scipy). Those gaps are written in the machine profile under "What this laptop can't do", so an agent says so instead of looking for a way round.

## Sizing the helpers, and work a helper can't finish (1.8.0), and why

**What the pilot showed** (found by a second review of its process files, 2026-12-16): 23 of the 70 company researchers ran out of web searches, 29 blind checks came back "inconclusive" for the same reason, and the Worker had to invent a search-budget rule and a gap-filling pass mid-run. Without that rule, a researcher that ran out would have left a "gap" cell that looks exactly like a company that discloses nothing. The rule stayed in that one project folder.

**The design:** measure, try, stop honestly, deepen only where needed (protocol §13). It uses only what every project has: helpers, a brief and a register of results.

| Rule | Problem it solves |
|---|---|
| A batch is sized by two measured loads: the text to read, and the results to produce (fewer where each needs web research) | "Split into batches" had no size. Too big, and helpers run out or get careless toward the end. Too small, and every extra helper re-reads the brief and the rules. Loads that are measured need no label, and fit a list, a report or a deck alike. |
| With more than about 4 batches, one or two go first; a pilot checkpoint is that trial | What a helper can finish can't be worked out in advance: it depends on the app, the sources and the day. A trial costs nothing, because its output is real work. Small jobs skip it. |
| `Not finished` is a state the scripts know: `check` fails on it, and `compare` counts a checker's unfinished row as not checked | "Say so if you run out" is only a sentence. A blind checker that also ran out would "agree" with a gap. Now unfinished work can't pass as an answer or as an agreement. |
| A second pass re-sends only the unfinished rows; what still can't be done is kept as "Not fully searched", Medium at most, and listed for the human | Depth goes where it was missing, not everywhere. The human sees the difference between "nothing there" and "nobody finished looking". |
| `items_tool.py batches` reports, per batch, the unfinished rows and whether the evidence thins toward the end | A helper that runs low doesn't always say so; its later rows just get weaker. The report gives the lead a measured hint for re-sizing. It is only a hint: later items can simply be harder. |
| One kickoff question when the work could run short: "what matters most?" | The order in which a helper spends its effort is a business choice. In the pilot the Worker had to guess it. |
| `status_tool.py check` reports a missing method sheet after the first handover; `items_tool.py rules` fingerprints the method sheet and the Worker's scripts | The method sheet was required by name, but no script looked for it. The Reviewer was told to notice changes to it, with nothing to compare against; in a fresh chat it couldn't know. (The pilot itself broke no rule here: it ran before the method sheet existed.) |
| A second table in each `SCRIPTS.md` for brief rules added mid-run and batch sizes that worked; the tool review reads it | The tool review only looked for scripts, so a good rule invented in one project never reached the template. This is also how the starting sizes get corrected. |

**The numbers are provisional.** 300,000 characters, 100 rows, 30 or 10 web rows, 4 batches and 1 in 5 are starting points, partly from one pilot. Each project corrects them by its own trial.

### Added in 1.8.1: the helper that runs out and doesn't say so

| Rule | Problem it solves |
|---|---|
| Every helper's notes file ends with one line: `Ended: done N, not finished N, hit a limit: yes/no, searches N, pages N`. `items_tool.py batches` reads it, and marks a batch whose line is missing, doesn't match its rows, or reports a limit while no row is marked `Not finished` | In the pilot, 16 researchers wrote in their notes that they had run out of searches, but only 7 of them said so on any row. The admission was in the file; nothing compared it with the rows. Asking for a count also makes a helper say "0 not finished" outright, which is harder to get wrong than leaving something out. |
| The Worker's blind-check sample is aimed (`sample --batches`): same size, but half of its High items come first from the later rows of batches that hit a limit or thin out, then from the later rows of the other batches | A row filled in without a full search and rated High had a 1 in 10 chance of a blind check. In the pilot, 10 of the 11 rows that admitted a search limit were in the last third of the helper's list of 32. Aiming costs nothing: the sample is no bigger. |
| The Reviewer's sample stays plain random | The error rate shown to the human is measured from it. An aimed sample would overstate it. The Reviewer runs `batches` on the Worker's files instead. |
| With 4 or more batches, "thinner toward the end" is judged against the other batches, not on each batch alone | Run on a copy of the pilot's 70 researcher files, the 1.8.0 rule marked 29 of them, 24 of which had not run out: the later fields were simply harder in every file. Judged against the typical batch, 1 is marked. A mark that fires on four batches in ten sends the lead to read them all, and is soon ignored. |
| The searches each helper used are added up by `batches` | Sizing by "rows" hides what really runs out. With the count in the report, the next batches, and later the template's starting numbers, are set from a measurement. |

**What the pilot's files say about the web number** (measured 2026-12-16, read-only, 70 researcher files of 32 fields each, one company per helper):
- Of the first 14 researchers, all started in the same minute, 13 said they ran out of searches. Of the other 56, at most 3 mention any limit. That includes 7 sent nine minutes later with exactly the same brief, none of whom ran out.
- So neither the batch size nor the wording of the brief explains the first wave: both were the same for researchers who finished. The files can't say what did. The likeliest cause is a limit shared by helpers that run at the same time, which is why protocol §13 now says to send fewer at a time when that pattern shows.
- What it does show: at about 30 web rows that share their sources, 53 of 56 helpers finished. So 30 stays the starting size for such rows. It also shows that the limit can't be predicted, only measured, and that sending 14 helpers before seeing how one ended is what the trial rule prevents.
- The pilot has no case of rows that each need a search of their own. The "about 10" for those is a guess, set low because the one researcher that counted reported 6 searches for its 32 fields.

**Still true:** no script can know what a helper never looked for. These checks catch a helper that admits a limit anywhere, and raise the odds of a second look where it doesn't. They don't remove the risk.

## The template travels with the installed skill (1.9.0), and why

Before 1.9.0, the installed skill copied each new project from the master folder's path. When that folder went missing, setting up a new project failed, even though everything else was still installed. Now the installer puts a copy of `project-template/` inside each app's skill folder, in the user's profile, away from the Desktop and OneDrive. A project is set up from that copy.

- **The master copy is still kept:** it's where the system is changed, the installer and monthly check live, and the tool review runs, and it's the git working copy that GitHub backs up. Without it, nothing can be changed or updated, but new projects still start.
- **The two copies can drift apart:** a template edit reaches new projects only after "update my installed settings". The skill compares the master's `VERSION` with its own and says so in one line when the master is newer.
- **Fallback:** first the bundled copy, then the master's template. If neither is there, a plain message explains how to restore the master copy (recycle bin, or browser download from GitHub). Agents never rebuild it from an old project: that copy may be outdated and may carry client details.

## Collab mode by default, and a message that can't be skipped (1.10.0), and why

The approval step used to rely on the agent to "tell the human" the auto-relay keywords, and on the human to type them. In the Claude desktop app, an approval button ("Approved, start now") let the agent treat approval as "start working alone", and the step was skipped silently. A rule that is only written down can be skipped, so this one is now enforced in four places, from the most to the least general:
1. **The global commands** (always loaded, in every chat): any approval of a collab brief gets the work-mode message as the whole reply.
2. **KICKOFF.md Step 6:** the exact wording, the "plain text, never only a button" rule, and the "end the reply there" rule. Ending the reply there keeps the message from being buried under hours of work, or cut to a summary by an app that shortens messages written mid-task.
3. **STATUS Work mode + `status_tool.py`:** every turn ends with the check, and the check fails until the message has been shown. Its problem line carries the message itself, so even an agent that never read Step 6 sees the words. `tick` and AGENTS.md stop any turn in that state.
4. **A self-test case** keeps the script's copy of the message identical to KICKOFF.md.

**The message is a status board (1.11.0):** one line per app, with its role and whether it's on. The human chose this wording because it's short and neutral. Each app writes the same board whenever the relay state changes (approval, "start auto-relay", "worker only"). Whichever app the human is in, they see what's on and what's left to do. The names come from STATUS Roles, not from the agent's memory, and the check prints them filled in.

**Worker only** is the opt-out the human asked for: no Reviewer at all, rather than the old "turn by turn" manual collab. From 1.11.0, the Worker keeps its alarm, so an interrupted session resumes by itself. Turn-by-turn collab is still possible ("pause", then "take your turn"), but it's no longer offered at approval: the human asked for two choices only.

## Options rejected, and why

| Option | Why not |
|---|---|
| Claude runs Codex's CLI (`codex exec`, or Codex as an MCP server), or Codex runs `claude` | One agent launching another agent program from a script is exactly the pattern security tools watch, and it's not the approved desktop app. **Only with written IT approval.** |
| Windows Task Scheduler, PowerShell loops, or keystroke/UI automation driving the other app | Banned by the safety rules, and it looks like attacker behaviour. |
| Codex's `notify` hook used to trigger Claude | Same as one app launching the other. |
| Third-party multi-model tools (Roo Code, Cline, OpenRouter, LiteLLM) | They need API keys outside the company's enterprise accounts and route data through third parties. That's a data-governance problem as well as a security one. |
| Both AIs inside one app (a ChatGPT extension in VS Code) | It needs an install, and even then the two chat panels can't trigger each other. It doesn't solve the bottleneck. |
| A shared "examples" folder of scripts from past projects | Untested and possibly carrying client details; agents told not to trust it would ignore it or copy it. Replaced by the tool review on request (see the 1.7.0 section). |
| Asking the human, at the end of each project, whether a script should become a tool | Most users can't judge code and won't remember earlier projects. Agents judge; the self-test is the gate. |
| Installing a slide renderer (LibreOffice), OCR or statistics packages | Installing is banned by the safety rules, and the package sites are blocked. The gaps are written down and worked around honestly: the layout is measured, pictures are looked at, the human is told. |
| "One item per helper" as the default, or a fixed number of web searches per helper | Right for heavy research, wasteful for light work: 300 files would mean 300 helpers, each re-reading the rules. The search limit differs by app and changes. |
| Light / medium / heavy labels for the work | Someone has to assign them, and they only fit list-shaped work. Two measured loads do the same job for every kind of project. |
| A separate agent that sizes the work | It would re-read what the lead already knows, and still couldn't know what only a trial shows. |
| Rating every "nothing found" Medium, so that all are blind-checked | Safer, but it roughly doubles the checking on research with many gaps. Instead, "nothing found" must say what was searched, and unfinished work has its own state. |
| Fetching the template from GitHub at setup time | Downloads, `git clone` and `curl` are blocked on the work laptop, and are banned by the safety rules. Even where allowed, every setup would pull whatever was last pushed. GitHub stays the backup, downloaded by the human in a browser when needed. |
| Rebuilding a lost master copy from an old project's `_collab/` | The copy may be an older version and may carry another client's details. The human restores the master copy instead. |
| Everything in global settings, no per-project files | Each project needs its own status board, chat and log. Those are how the two tools talk to each other. |

## Confirmed in the first pilot (2026-12-10/11; Worker = Claude Code in VS Code, Reviewer = Codex)

- Company policy doesn't block Claude's session loop in VS Code: the alarm woke Claude for its turns.
- The Codex heartbeat woke Codex for its turns.

## Still to confirm on this laptop

- That the session loop also works in the Code tab of the Claude desktop app. The pilot ran before that app was approved. Until it's confirmed, use VS Code for auto-relay.
- That Codex loads `~/.codex/rules/collab-safety.rules`, and that its syntax is accepted. If Codex reports a rules error, delete that file; the written rules still apply.
- How well the layout check's estimates match real decks: it was tested on decks built for the test, not yet on a client deck. Expect some false alarms and some misses, which is why the human still looks.
- The Outlook `.msg` reader on real saved mail: it was tested only on message files built for the test from the published format.
- Whether the starting sizes in protocol §13 are about right for each app. They're guesses until a project's trial has corrected them.
- Whether the batch report's "thinner toward the end" mark ever catches a real case. On a copy of the pilot's files it marked none of the 16 researchers who wrote that they ran out: their evidence stayed as long as before. (The pilot had no confidence column, so its Confirmed/Inferred/Gap status stood in for it.) The closing-line check is the one that would have caught them.
- A helper that runs out and says so nowhere is still not caught by any script. Since 1.8.1 the closing line and the aimed sample narrow that gap; the brief wording, the rule that "nothing found" needs evidence, and the blind checks cover the rest.
- Whether helpers in each app reliably write the `Ended:` line, and can count their own searches. If a line is missing, `batches` marks the batch and the lead reads its end.
- The "about 10 rows per helper where each needs its own search" start: no project has measured it yet.
- Whether each app's subagents can save their own files (protocol §3). If they can't, the lead saves their output word for word, as before.
- Whether Codex's built-in web search is switched on in its settings. If it isn't, Codex says so; it must not use the command line instead.
