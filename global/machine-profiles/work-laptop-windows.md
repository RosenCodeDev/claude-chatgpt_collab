## Machine profile: locked-down Windows work laptop

- **Last checked:** 2026-12-14 · **Next check due:** 2027-01-14. This is checked every month (section 4 above; how: master folder `INSTALL.md` section D).

- **Computer:** Windows 11 Enterprise company laptop, monitored by company security tools (endpoint detection, plus a Security Operations Centre that reviews alerts).
- **AI tools allowed here:**
  - **ChatGPT / Codex desktop app.**
  - **Claude Code**, as the VS Code extension and, since 2026-12-11 (approved for this laptop), in the **Code tab of the Claude desktop app**. Both use the same settings in `~/.claude/` (these rules, the deny rules, the skills).
  - For collab projects, use only Claude's **Code** tab or VS Code. Don't use desktop **chat** or **Cowork**: they don't follow the project's file and shell rules in the same way, and Cowork tasks may run in Anthropic's cloud.
  - **Use only one Claude app per project at a time.** Both count as "Claude Code" in STATUS, so two Claude windows on the same project could both take the same turn.
- **Network:** a company web filter blocks package sites such as PyPI. `pip install` fails with a "Restricted Website" page. Don't try mirrors or proxies.
  - **Built-in web search: allowed** (the user's decision, 2026-12-13). The apps' own web search and page reading may be used for research, under core rule 4. Sites the filter blocks are skipped, never worked around.

### Approved toolbox

- **Python: use the copy bundled with Codex**, never `python` on PATH (that's only a Microsoft Store stub).
  - It's the **only** working Python on this laptop, and **every** AI app uses it: Codex, Claude in VS Code, and Claude in the desktop app.
  - The Claude apps bring no Python or Node of their own (checked 2026-12-11: only Claude's own `claude.exe` and an updater).
  - Running this Python isn't "one AI launching another": it's a script runner, not the Codex agent.
  - If the Codex app is ever uninstalled, this Python goes with it. Then stop and ask the user; never install a replacement.
  - Git Bash: `~/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe -B script.py`
  - PowerShell: `& "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -B script.py`
  - Python 3.12 with the standard library (which includes `sqlite3`, `csv`, `email`, `statistics`) plus (checked 2026-12-14): **numpy, pandas, Pillow, lxml, python-docx, python-pptx, openpyxl, xlsxwriter, reportlab, pypdf, pdfplumber** (with pdfminer and pypdfium2) and **dateutil**.
  - **Not there** (checked 2026-12-14): matplotlib, scipy, statsmodels, scikit-learn, any text recognition (OCR), xlrd, pyxlsb, olefile, win32com, BeautifulSoup, yaml. Nor any of these programs: LibreOffice, pandoc, ImageMagick, Ghostscript, Tesseract, Node, Java.
  - Codex updates may change these lists; check with `python -B -c "import docx"` and similar, or the monthly check. Never install anything that's missing.
  - **Always pass `-B`**, so no compiled `.pyc` files are written.
  - If a Codex update moves it, find it again (read-only): `find ~ -maxdepth 7 -iname "python.exe" | grep -v WindowsApps`
- **Git Bash** and its tools: `sed`, `awk`, `grep`, `find`, `diff`, `cmp`, `unzip`, `md5sum`, `shuf`, `cp -p`, plus `antiword` (.doc) and `pdftotext` (.pdf). `curl` is present but falls under the download rule.
- **Windows PowerShell 5.1**, built-in cmdlets only. There's no `&&`; use `; if ($?) { ... }`. Avoid function names that clash with built-in aliases.
- **Reading Office files, PDFs and emails:** use the project's `_collab/tools/office_to_text.py` (read-only, no network). Never open source files in Office applications. With `--pictures <folder>` it saves the pictures inside a file, and scanned PDF pages, as images the AI app can look at.
- **Writing your own scripts** for a task (calculations, data cleaning, building a file) is within the approved tools: plain-text Python, run with the Python above, using only the libraries listed there (core rules, section 1; in a collab project, `PROTOCOL.md` §14).
- **C#, `dotnet` and `csc.exe` are on this machine, but don't use them** (rule 1).

### Producing files (deliverables come in whatever format the user asks for)

| Format | How, with the approved tools | Tested |
|---|---|---|
| Word `.docx` | `python-docx` in the bundled Python | yes, 2026-12-10 |
| PowerPoint `.pptx` | `python-pptx` | yes, 2026-12-10 |
| Excel `.xlsx` | `openpyxl` for values (or `_collab/tools/md_to_xlsx.py` for an Excel copy of markdown tables). If live formulas are wanted: `xlsxwriter`, saving the calculated value with each formula, because a formula written without its result shows as empty to everything except Excel. | yes, 2026-12-14 |
| PDF | `reportlab`, which draws the PDF directly. There's no Word→PDF converter here, so don't drive Word from a script. | yes, 2026-12-10 |
| Images `.png` | Pillow | yes |
| Markdown, CSV, text | Write directly | yes |

- Codex also has its own built-in document, PDF, presentation and spreadsheet plugins, which can be used when Codex is the Worker.
- Charts: there's no matplotlib. Use native charts in `python-pptx`, `openpyxl` or `xlsxwriter` (they stay editable), draw them with Pillow, or ask the user.
- If a format isn't in this table, say so at kickoff and agree an alternative. Never install a converter.

### What this laptop can't do (don't look for a way round; say so, and ask)

- **It can't draw a Word, PowerPoint or Excel file as a picture.** There's no LibreOffice, and Office is never driven from a script. So no AI can see a finished slide or page here. `_collab/tools/layout_check.py` measures the layout instead (it estimates), and the human pages through the finished file.
- **A PDF page can be drawn** (pdfplumber with pypdfium2): `office_to_text.py <file> --pictures <folder> --pages all`.
- **No text recognition (OCR).** A scan or screenshot is saved as an image and looked at with the AI app's own image viewer; its text can't be searched or extracted by script.
- **Statistics:** numpy and pandas only. A simple regression can be done with numpy; anything that needs scipy or statsmodels means asking the user first.
- **Formats not read:** `.xlsb`, password-protected files, OpenDocument beyond plain text. Old `.xls` is read with dates and percentages as stored numbers. Outlook `.msg` is read by the tool's own reader, which was tested on files made for the test: if anything looks incomplete, ask for the message as `.eml` or text.

### How each AI tool wakes itself up for auto-relay

- **Claude Code (VS Code):** a session-scoped recurring task, which Claude can create itself when asked (`/loop` is the manual way to do the same).
  - It runs only while VS Code and that chat stay open, and it expires on its own after 30 days at most.
- **Claude Code (desktop app, Code tab):** expected to work the same way (a session loop), but **not yet confirmed**. The docs don't say whether `/loop` works there; test it in a pilot.
  - The desktop app's own "scheduled tasks" have a minimum interval of one hour in the form, which is too slow for relaying turns.
  - If the session loop doesn't work in the desktop app, use VS Code for auto-relay, or manual mode.
  - Cloud "routines" (cloud scheduled tasks) are disabled by company policy and aren't used.
- **Codex (desktop app):** a **heartbeat automation** attached to the current thread, every N minutes. Codex creates it with its automation tool after the user approves.

### Past incidents on this machine (why the rules exist)

1. A session compiled a C# renderer into an `.exe` and ran it from a temp folder through a script. Security asked about it.
2. Weeks later, a different project, which didn't yet carry these rules, wrote a C# text extractor and loaded it with `Add-Type`, which compiles in the background. It was flagged again. The trigger was a stricter reading requirement that the approved tools seemed unable to meet. The right move would have been to ask.

### Gotchas

- **Windows path limit (260 characters).** Long OneDrive paths can make saves fail. Keep names short. In Python, prefix with `\\?\` if needed.
- **OneDrive:** only one agent writes at a time. Wait for a turn to end before the other side writes, so OneDrive doesn't create conflict copies.
