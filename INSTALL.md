# INSTALL: instructions for the AI agent doing an install, update or uninstall

The human isn't technical. Explain each step in one plain sentence, and ask before changing anything outside this folder. **Safety first:** installing this system never needs downloading, installing software, compiling, admin rights, registry changes or scheduled tasks. If any step seems to need one of these, stop and tell the human.

## A. Update on a computer where it's already installed ("update my installed settings")

1. Find the approved Python from the machine profile in use. On the work laptop it's `~/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe`.
2. From this folder, run `<python> -B install/install.py --check` and show the human what's outdated.
3. Run `<python> -B install/install.py --profile <profile>`, using the profile named in the installed `~/.claude/CLAUDE.md` header (default `work-laptop-windows`).
4. If a script in `project-template/_collab/tools/` changed, run `<python> -B install/test_tools.py` (read-only, in memory). Every line must say PASS.
   - The installer also refreshes the copy of `project-template/` bundled in each app's `new-collab-project` skill folder. That copy is what new projects are set up from, so any template change needs this step.
5. Tell the human to restart the Codex app and open a new Claude chat.

## B. Install on a new computer ("install this system on this computer")

### B0. Name the folder
The master copy's folder should be named `Collab System MASTER - do not work in or delete` (a GitHub download unzips as `claude-chatgpt_collab-main`). If it has another name, ask the human whether to rename it before installing, because the installed settings record its path.

### B1. Look around (read-only commands only)
- **OS and shells:** Windows/macOS/Linux; Git Bash? PowerShell version?
- **AI tools present:**
  - Claude Code: `~/.claude/` exists?
  - Codex: `~/.codex/` exists?
  - Others?
- **A usable Python that is already there:**
  - one bundled with an AI tool (for example `~/.cache/codex-runtimes/*/dependencies/python/python.exe`);
  - or a real system Python. On Windows, a `python` that opens the Microsoft Store doesn't count.
  - **Never install one.**
- **Self-wake features:**
  - Claude Code: session scheduled tasks / `/loop`.
  - Codex app: heartbeat automations.
  - If unsure, mark "to be tested in a pilot".
- **Org policy hints:** for example `~/.claude/policy-limits.json`. Read only.

### B2. Ask the human (plain language, a few questions at a time)
- Is this a company computer? Is it monitored by security tools? Is there a web filter?
- Which AI apps does the company allow, and in which form (desktop app, VS Code extension, browser)?
- Is anything explicitly forbidden (compilers, scripting, certain sites)?
- Which app should usually be the Worker, and which the Reviewer?

### B3. Write the machine profile
Copy `global/machine-profiles/_TEMPLATE.md` to `global/machine-profiles/<short-name>.md` and fill it in from B1 and B2. Show the human a short summary and get their OK.

### B4. Check the blocking rules
- `global/claude-deny-rules.json` and `global/codex-rules/collab-safety.rules` are written for Windows plus Git Bash. Keep them on any computer, because blocking downloads, installs and compilers is always safe.
- Add anything the new company forbids.
- If Codex isn't present, the installer still writes its files harmlessly.
- On a computer without the Codex-bundled Python, update the Python line in `project-template/.claude/settings.json` (the `allow` list) to the approved Python.

### B5. Install
- **If a Python is available:**
  1. Run `<python> -B install/install.py --profile <short-name> --dry-run`, and show the human what will change.
  2. Then run it without `--dry-run`.
- **If no Python is available,** do by hand what `install/install.py` does (its docstring lists every target):
  - build the global text: core rules + machine profile + collab-system, with `{{MASTER_FOLDER}}` and `{{VERSION}}` filled in, between the BEGIN/END markers;
  - write it into `~/.claude/CLAUDE.md` and/or `~/.codex/AGENTS.md`, keeping any text already there;
  - add the deny rules to `~/.claude/settings.json`;
  - copy the rules file and the skill (with `{{TEMPLATE}}` filled in as that skill folder's `project-template`);
  - copy `project-template/` into each app's `new-collab-project` skill folder, as `project-template/`.
  Back up every file before changing it.

### B6. Verify
1. Open a **new** chat in each app, in an unrelated folder, and ask: "What are the laptop safety rules?" It should answer from the installed rules.
2. In Claude, ask it to run the harmless `curl --version`. It must be **blocked**.
3. Run `<python> -B install/test_tools.py`. Every line must say PASS. A SKIP means a library is missing in this computer's Python: record that in the machine profile, and never install it.
4. Optionally, run a small pilot project with auto-relay (see README §2) to confirm both alarms work on this computer.

Record anything learned in the machine profile, and add a line to `CHANGELOG.md`.

## C. Uninstall ("uninstall the collab system")

1. Run `<python> -B install/install.py --uninstall --dry-run` and show the human the list.
2. Then run it without `--dry-run`. It removes only what it added, keeps the human's own text and settings, and backs everything up to `~/.collab-install-backups/<timestamp>/` first.

## D. Monthly check of this computer ("check this computer", or when the check is due)

The installed rules (section 4) say when to offer this: once a month, at most once per conversation, never during an unattended turn. Also offer it whenever part of the profile turns out to be wrong.

1. Run the **read-only** check: `<python> -B install/check_machine.py --profile <profile>`. It looks at the approved Python and its libraries, the command-line tools, which AI apps are present, Claude's organisation policy, the install state, whether the Python named in the project permission list exists, when the last tool review was, and whether the project tools still work (it runs `install/test_tools.py`, in memory). It changes nothing.
   - If the self-test shows a FAIL or SKIP (for example after a Codex update changed its Python), tell the human which tool is affected. Don't install anything, and don't start a new project until it's sorted out.
2. Compare the report with `global/machine-profiles/<profile>.md`. Tell the human in plain words what has changed, if anything: for example "Codex's Python now also has X" or "the Claude desktop app is no longer installed".
   - Facts only the human knows (company rules, which apps are allowed) aren't detected. Ask one short question: "Has anything changed in what your company allows?"
   - If the report's **Tool review** line says there has been none yet, or that the last one is over four months old, add one line: "When you like, say 'improve the tools from past projects' and I'll look at what your finished projects needed." Don't run it as part of this check (`TOOL_REVIEW.md`).
3. **With the human's yes:**
   - update the profile to match;
   - set **Last checked** to today and **Next check due** to one month later. If nothing changed, update only these two dates;
   - bump the last number of `VERSION`, and add a line to `CHANGELOG.md`;
   - re-run `<python> -B install/install.py`, so both apps get the new profile;
   - if the master folder is a git repository with a remote, commit and push, so GitHub stays in step.
4. If the human says "not now", change nothing. The check is offered again next time it's due.

**Limits on what this check may change:**
- **Only** the machine profile (the notes about this computer) and its two dates. The version number and changelog are bookkeeping.
- **Never** the safety rules (`global/core-rules.md`), the blocking rules, the protocol or the project template.
- If the check suggests one of those should change (for example, a newly allowed app), say so and explain why. Change it only if the human asks for that specifically.
- A check never loosens a safety rule on its own.
