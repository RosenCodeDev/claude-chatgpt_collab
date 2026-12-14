# Master folder of the Claude + ChatGPT collab system: instructions for AI agents

This is the **master copy** of the collab system, not a project. Codex reads this file automatically; Claude reads it through `CLAUDE.md`. The human isn't technical: use plain language.

**Don't run Worker or Reviewer turns here.** Projects live in their own folders, set up from `project-template/`.

## What's in here
- **General part** (the same on every computer):
  - `global/core-rules.md`: safety rules for any locked-down computer;
  - `global/collab-system.md`: the plain-English commands;
  - `project-template/`: the project binder;
  - `skills/new-collab-project/`: the "set up this folder" instructions;
  - the blocking rules in `global/claude-deny-rules.json` and `global/codex-rules/`.
- **Machine part** (one file per computer): `global/machine-profiles/<name>.md` records what this particular computer allows and offers: approved Python, tools, file formats it can produce, how each AI app wakes itself, past incidents. `_TEMPLATE.md` is the blank form for a new computer.
- **Tool review:** `TOOL_REVIEW.md`, the only route by which something past projects needed becomes a fixed tool in `project-template/_collab/tools/`. It runs only when the human asks.
- **Installer:** `install/install.py`, which combines the general part with **one** machine profile into the global instructions of both apps. Full steps: `INSTALL.md`.

## Is the system installed on this computer? Check first, read-only
- Look for the managed block `<!-- BEGIN claude-chatgpt_collab vX.Y.Z` in `~/.claude/CLAUDE.md` and/or `~/.codex/AGENTS.md`.
  - **No block** → not installed here. If the human wants it, follow `INSTALL.md` section B ("install on a new computer"). That creates a machine profile for this computer first. Don't reuse another computer's profile unless the human confirms it's the same kind of computer under the same company rules.
  - **Block present with an older version than `VERSION`** → follow `INSTALL.md` section A ("update").
  - **Block present with the same version** → installed and up to date. `python -B install/install.py --check` confirms it.
- Never install, download or compile anything to do this. The installer only copies and merges text files in the user's profile, after a dry run shown to the human.

## Commands the human may give here (act on the meaning)
- "Install this system on this computer" → `INSTALL.md` B.
- "Update my installed settings" → `INSTALL.md` A.
- "Uninstall the collab system" → `INSTALL.md` C.
- "Check this computer" / "do the monthly check" → `INSTALL.md` D.
- "Improve the tools from past projects" / "look at my past projects for new tools" → `TOOL_REVIEW.md`. Only on request. The human can't judge code and won't remember past projects: you read the projects' script records, judge, propose in plain words, and build with self-test cases after a yes.
- "Is it installed?" / "Status" → the check above. Explain it in plain words and change nothing.
- Changes to the system itself (rules, template, tools):
  - edit the files here;
  - bump `VERSION`, and add a line to `CHANGELOG.md`;
  - run `python -B install/test_tools.py` if a script in `project-template/_collab/tools/` changed (every line must say PASS). A new tool, or a new feature of one, gets its own cases there first;
  - re-run the installer if anything in `global/` or `skills/` changed;
  - when the change is finished and its checks pass, commit on `main` (message `vX.Y.Z: summary`) and push, without asking (the human's standing instruction, 2026-12-14). Ask first only for something beyond that: a force-push, rewriting history, or pushing anywhere new.
