## Machine profile: <short name for this computer>

<!-- The installing agent fills this in on a new computer, using read-only checks and the user's answers. See INSTALL.md. Remove these comments when done. -->

- **Last checked:** <YYYY-MM-DD> · **Next check due:** <the same date + 1 month>. This is checked every month (section 4 above; how: master folder `INSTALL.md` section D).

- **Computer:** <OS and version; company or personal; monitored by security tools? (ask the user)>
- **AI tools allowed here:** <which apps the company allows, for example a ChatGPT/Codex desktop app, Claude Code in VS Code, Claude desktop; ask the user>
- **Network:** <is there a web filter? Are package sites blocked? Ask the user; never test by downloading>
  - **Built-in web search:** <allowed | not allowed>. <Ask the user whether the apps' own web search may be used for research (core rule 4). If unsure: not allowed until IT agrees.>

### Approved toolbox

- **Python:** <path to a Python that is already installed or bundled with an AI tool, and the command to run it with `-B`; or "none">
- **Shell tools:** <Git Bash? PowerShell version? Which text tools exist?>
- **Reading Office files:** `_collab/tools/office_to_text.py`, if a Python is available; otherwise <alternative>
- **Present but not to be used:** <compilers or SDKs that exist but fall under rule 1>

### Producing files

| Format | How, with the approved tools | Tested |
|---|---|---|
| Word `.docx` | <for example, python-docx in the available Python, if importable; never install it> | <yes/no> |
| PowerPoint `.pptx` | <…> | <…> |
| Excel `.xlsx` | <…> | <…> |
| PDF | <…> | <…> |

### How each AI tool wakes itself up for auto-relay

- **<Tool A>:** <its built-in self-wake feature, or "none: manual mode ('Take your turn')">
- **<Tool B>:** <same>

### Past incidents on this machine

- <none yet>

### Gotchas

- <path length limits, sync folders, and so on>
