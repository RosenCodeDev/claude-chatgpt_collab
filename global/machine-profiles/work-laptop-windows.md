## Machine profile: locked-down Windows work laptop

- **Computer:** Windows 11 Enterprise company laptop, monitored by company security tools (endpoint detection, plus a Security Operations Centre that reviews alerts).
- **AI tools allowed here:**
  - **ChatGPT / Codex desktop app.**
  - **Claude Code, but only as the VS Code extension.** The Claude desktop app isn't allowed on this laptop.
- **Network:** a company web filter blocks package sites such as PyPI. `pip install` fails with a "Restricted Website" page. Don't try mirrors or proxies.

### Approved toolbox

- **Python: use the copy bundled with Codex**, never `python` on PATH (that's only a Microsoft Store stub).
  - Git Bash: `~/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe -B script.py`
  - PowerShell: `& "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -B script.py`
  - Python 3.12 with the standard library plus (checked 2026-12-10): **numpy, pandas, Pillow, lxml, python-docx, python-pptx, openpyxl, reportlab, pypdf, pdfplumber**. No matplotlib. Codex updates may change this list; check with `python -B -c "import docx"` and similar. Never install anything that's missing.
  - **Always pass `-B`**, so no compiled `.pyc` files are written.
  - If a Codex update moves it, find it again (read-only): `find ~ -maxdepth 7 -iname "python.exe" | grep -v WindowsApps`
- **Git Bash** and its tools: `sed`, `awk`, `grep`, `find`, `diff`, `cmp`, `unzip`, `md5sum`, `shuf`, `cp -p`, plus `antiword` (.doc) and `pdftotext` (.pdf). `curl` is present but falls under the download rule.
- **Windows PowerShell 5.1**, built-in cmdlets only. There's no `&&`; use `; if ($?) { ... }`. Avoid function names that clash with built-in aliases.
- **Reading Office files:** use the project's `_collab/tools/office_to_text.py` (read-only, no network). Never open source files in Office applications.
- **C#, `dotnet` and `csc.exe` are on this machine, but don't use them** (rule 1).

### Producing files (deliverables come in whatever format the user asks for)

| Format | How, with the approved tools | Tested |
|---|---|---|
| Word `.docx` | `python-docx` in the bundled Python | yes, 2026-12-10 |
| PowerPoint `.pptx` | `python-pptx` | yes, 2026-12-10 |
| Excel `.xlsx` | `openpyxl` (or `_collab/tools/md_to_xlsx.py` for an Excel copy of markdown tables) | yes |
| PDF | `reportlab`, which draws the PDF directly. There's no Word→PDF converter here, so don't drive Word from a script. | yes, 2026-12-10 |
| Images `.png` | Pillow | yes |
| Markdown, CSV, text | Write directly | yes |

- Codex also has its own built-in document, PDF, presentation and spreadsheet plugins, which can be used when Codex is the Worker.
- Charts: there's no matplotlib. Draw them with Pillow, use native charts in `python-pptx`/`openpyxl`, or ask the user.
- If a format isn't in this table, say so at kickoff and agree an alternative. Never install a converter.

### How each AI tool wakes itself up for auto-relay

- **Claude Code (VS Code):** a session-scoped recurring task, which Claude can create itself when asked (`/loop` is the manual way to do the same).
  - It runs only while VS Code and that chat stay open, and it expires on its own after 30 days at most.
  - Cloud "routines" (cloud scheduled tasks) are disabled by company policy and aren't used.
- **Codex (desktop app):** a **heartbeat automation** attached to the current thread, every N minutes. Codex creates it with its automation tool after the user approves.

### Past incidents on this machine (why the rules exist)

1. A session compiled a C# renderer into an `.exe` and ran it from a temp folder through a script. Security asked about it.
2. Weeks later, a different project, which didn't yet carry these rules, wrote a C# text extractor and loaded it with `Add-Type`, which compiles in the background. It was flagged again. The trigger was a stricter reading requirement that the approved tools seemed unable to meet. The right move would have been to ask.

### Gotchas

- **Windows path limit (260 characters).** Long OneDrive paths can make saves fail. Keep names short. In Python, prefix with `\\?\` if needed.
- **OneDrive:** only one agent writes at a time. Wait for a turn to end before the other side writes, so OneDrive doesn't create conflict copies.
