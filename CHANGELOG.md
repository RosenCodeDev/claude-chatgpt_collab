# Changelog

## 1.4.0 (2026-12-13)
- Fix rounds re-check only what changed: the Reviewer re-runs the cheap integrity check and blind re-checks only changed items (a fresh full sample only if calibration failed or more than ~20% of items changed); the Worker re-runs QC only on changed items. Effort per round now shrinks with the number of items in dispute instead of repeating the whole review.
- Kickoff: for large repetitive tasks, recommend Checkpoint 1 = a small pilot batch (~10%) reviewed in full, to catch systematic mistakes early.

## 1.3.1 (2026-12-11)
- check_machine.py also lists every other library in the bundled Python, so newly bundled libraries are noticed.
- Stated the limits of the monthly check: it may update only the machine profile and its dates, never the safety rules, blocking rules, protocol or template unless the user asks specifically.

## 1.3.0 (2026-12-11)
- Monthly check of the computer: the machine profile now has "Last checked" and "Next check due" dates (monthly). The global rules say agents offer the check once, in one line, only when it's due (or when part of the profile is found to be wrong), never during unattended turns.
- New read-only script install/check_machine.py (Python and libraries, tools, AI apps present, Claude org policy, install state) and INSTALL.md section D.

## 1.2.1 (2026-12-11)
- Machine profile: noted that the Codex-bundled Python is the only Python on the laptop and is used by every AI app (Codex, Claude in VS Code, Claude desktop). The Claude apps bring no Python or Node of their own (checked).

## 1.2.0 (2026-12-11)
- The Claude desktop app is now approved on the work laptop. Its Code tab can fill the Claude role: it uses the same ~/.claude settings (rules, deny rules, skills).
- New rule: use only one Claude app per project at a time (VS Code or the desktop Code tab), so two Claude windows can't take the same turn. Desktop chat and Cowork are not used for collab projects.
- Desktop app's session loop for auto-relay is not yet confirmed (to test in a pilot). Fall back to VS Code or manual mode.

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
