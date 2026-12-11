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
   - disagreements are settled by the orchestrator reading the source itself.
   (Kept from the earlier protocol.)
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
- the alarms switch off at human review, escalation, a security block, PAUSED, a stalled partner or the maximum run time;
- permission prompts stay on, so an unattended turn waits rather than working around them.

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
