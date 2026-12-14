# Design notes: why it's built this way

For the human and for future agents changing the system. Version 1.0.0, 2026-12-10.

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

## Options rejected, and why

| Option | Why not |
|---|---|
| Claude runs Codex's CLI (`codex exec`, or Codex as an MCP server), or Codex runs `claude` | One agent launching another agent program from a script is exactly the pattern security tools watch, and it's not the approved desktop app. **Only with written IT approval.** |
| Windows Task Scheduler, PowerShell loops, or keystroke/UI automation driving the other app | Banned by the safety rules, and it looks like attacker behaviour. |
| Codex's `notify` hook used to trigger Claude | Same as one app launching the other. |
| Third-party multi-model tools (Roo Code, Cline, OpenRouter, LiteLLM) | They need API keys outside the company's enterprise accounts and route data through third parties. That's a data-governance problem as well as a security one. |
| Both AIs inside one app (a ChatGPT extension in VS Code) | It needs an install, and even then the two chat panels can't trigger each other. It doesn't solve the bottleneck. |
| Everything in global settings, no per-project files | Each project needs its own status board, chat and log. Those are how the two tools talk to each other. |

## Still to confirm in a pilot on this laptop

- That company policy doesn't block Claude's session loop. Cloud "routines" are blocked; the local loop appeared to be available.
- That the Codex heartbeat fires while the app is minimized.
- That Codex loads `~/.codex/rules/collab-safety.rules`, and that its syntax is accepted. If Codex reports a rules error, delete that file; the written rules still apply.
- Whether each app's subagents can save their own files (protocol §3). If they can't, the lead saves their output word for word, as before.
- Whether Codex's built-in web search is switched on in its settings. If it isn't, Codex says so; it must not use the command line instead.
