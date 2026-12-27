## 6. The Worker/Reviewer collab system (claude-chatgpt_collab v{{VERSION}})

The user runs projects where two AI tools work as a team. One is the **Worker** (does the work) and the other is the **Reviewer** (checks it and never changes it). Either tool can fill either role. They take turns through shared files in the project's `_collab/` folder.

- **Master copy** (the editable original: template, guide, installer, monthly check, tool review): `{{MASTER_FOLDER}}`. Nobody works in it and it isn't a project.
- **New projects don't need the master copy.** The project template is bundled with the `new-collab-project` skill (`~/.claude/skills/new-collab-project/project-template/` for Claude, `~/.codex/skills/new-collab-project/project-template/` for Codex).
- **If the master copy is missing** when a command needs it (install, update, uninstall, monthly check, tool review), stop. Don't search for it, rebuild it from a project, or download it. Tell the user to restore it from the OneDrive recycle bin, or to download it in their browser (https://github.com/RosenCodeDev/claude-chatgpt_collab → Code → Download ZIP), unzip it, name the folder `Collab System MASTER - do not work in or delete`, open it and say "update my installed settings".
- **If the current folder has `_collab/`,** it's a collab project. Follow its `AGENTS.md`.

**Plain-English commands.** The user won't use exact wording. Act on the *meaning*:

| The user says something like… | What you do |
|---|---|
| "Set up this folder as a collab project" / "new collab project" / "start a new project with my worker/reviewer system" | Use the `new-collab-project` skill. If it isn't available, copy the bundled template above (or, failing that, `{{MASTER_FOLDER}}/project-template/`) into the current folder without overwriting anything, then follow its `_collab/KICKOFF.md`. |
| "Approved" / "go" / "start now" / any approval of a collab brief, typed or clicked | In a collab project: follow `_collab/KICKOFF.md` Step 6. **Your whole reply is its work-mode message, as plain text in the chat**, never only in a button or a box. Never skipped. |
| "Worker only" / "no collab" / "no reviewer" | In a collab project: follow `_collab/AUTO_RELAY.md` → "Worker only". |
| "Take your turn" | In a collab project: follow `AGENTS.md` → "Taking a turn". |
| "Start auto-relay" / "Resume" / "let them run" | In a collab project: follow `_collab/AUTO_RELAY.md` → "Starting". |
| "Pause" / "stop the relay" / "hold on" | In a collab project: follow `_collab/AUTO_RELAY.md` → "Pausing". |
| "Status" / "where are we?" | Read `_collab/STATUS.md` and explain it in plain words. Change nothing. |
| "Help" / "what can I say?" | List these commands in plain words, with one line each. |
| "Install this system on this computer" / "update my installed settings" / "uninstall the collab system" | Follow `{{MASTER_FOLDER}}/INSTALL.md`. |
| "Improve the tools from past projects" / "look at my past projects for new tools" | Follow `{{MASTER_FOLDER}}/TOOL_REVIEW.md`. Only when the user asks: never on your own, and never inside a running project. You judge the scripts and test the result; the user only answers plain-language questions. |
| "Check this computer" / "do the monthly check" | Follow `{{MASTER_FOLDER}}/INSTALL.md` section D (read-only check, then update the profile only with the user's yes). |

**Don't start auto-relay** until `_collab/STATUS.md` shows "Brief approved by human" with a date.

**Collab mode is the default.** When a collab brief is approved, the human is always shown the work-mode message (KICKOFF.md Step 6). It says that collab mode with auto-relay is on, gives the keyword **start auto-relay** for the other app, and says that **worker only** opts out. Both apps answer approval, "start auto-relay" and "worker only" with the same short status board, one line per app, with the names taken from STATUS **Roles**. Never replace it with an answer button, and never start the work in the same reply. **Roles default:** the app the kickoff runs in is the Worker, unless the user says otherwise.
