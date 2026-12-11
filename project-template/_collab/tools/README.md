# Vetted tools

Plain-text Python scripts, tested on the locked-down Windows laptop. Run them with the approved Python from the machine profile, **always with `-B`**. Reach for these **before** writing anything new. Never replace them with compiled code.

| Tool | What it does | Example |
|---|---|---|
| `office_to_text.py` | Reads .docx/.xlsx (sheet by sheet)/.pptx (with notes)/.xls/.doc/.pdf/.vsdx as plain text. Read-only, no network. | `python -B _collab/tools/office_to_text.py inputs/report.docx` · `python -B _collab/tools/office_to_text.py inputs --out _collab/worker/text` |
| `md_to_xlsx.py` | Makes an Excel copy of the tables in a **markdown** file: one tab per product-table, with yellow cells kept. Use it only when BRIEF.md asks for an Excel copy. | `python -B _collab/tools/md_to_xlsx.py deliverables/report.md` |

**Creating Word, PowerPoint, Excel or PDF deliverables:** use the libraries already in the bundled Python (`python-docx`, `python-pptx`, `openpyxl`, `reportlab`; see the machine profile, "Producing files"). Keep the generator script in `_collab/worker/`, so the file can be rebuilt after review changes. Then read the result back with `office_to_text.py`.

On the work laptop, `python` means `~/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe` (Git Bash). Don't use the `python` on PATH, which is only a Store stub.

**Adding a tool:** only plain-text scripts that use the standard library plus libraries already in the approved Python (listed in the machine profile). No downloads, no compiled parts and no network access. Describe it here.
