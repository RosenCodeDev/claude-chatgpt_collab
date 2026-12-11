# Changelog

## 1.1.1 (2026-12-10)
- Added AGENTS.md and CLAUDE.md at the master-folder root. Both apps read them automatically, so on a new computer the AI knows what this folder is, can tell whether the system is installed, and follows INSTALL.md.

## 1.1.0 (2026-12-10)
- Deliverables now come in exactly the format the brief names (Word, PDF, PowerPoint, Excel, markdown...). Kickoff checks that each format can be produced with the approved tools; Worker and Reviewer check the real files.
- The Excel copy of markdown tables is now optional (brief setting; default no) and never applies to non-markdown deliverables.
- Machine profile corrected: the Codex-bundled Python now includes python-docx, python-pptx, openpyxl, reportlab, pypdf, pdfplumber and pandas (tested). New "Producing files" table.

## 1.0.0 (2026-12-10)
- First version:
  - global safety rules (core plus machine profile) and blocking rules for Claude and Codex;
  - a generic Worker/Reviewer protocol with blind QC inside each role;
  - auto-relay through each app's own self-wake feature;
  - a guided kickoff, the `new-collab-project` skill, and the installer;
  - vetted tools `office_to_text.py` and `md_to_xlsx.py`.
- Installed on the Windows work laptop (profile `work-laptop-windows`).
