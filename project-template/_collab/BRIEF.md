# BRIEF: the agreed task

<!-- Filled in at kickoff (KICKOFF.md). The human approves it. After approval, only the human changes it, or an agent on the human's instruction. -->

## Goal
<What should exist at the end, and who it is for.>

## Inputs (read only)
- `inputs/<file>`: <what it is>
- <full path outside this folder, if any>: <what it is>

## Deliverables (in `deliverables/`)
<!-- Exactly the formats the human asked for (Word, PDF, PowerPoint, Excel, markdown…). Check at kickoff that the approved tools can produce each one (machine profile → "Producing files"). -->
- `<file name.docx | .pdf | .pptx | .xlsx | .md | …>`: <purpose, rough size or length, any layout or template to follow>
- `HUMAN_REVIEW.md`: the short review summary for the human (always included)
- Excel copy of markdown tables: no  <!-- "yes" only if the human wants one; it applies to markdown files only -->

## Can the approved tools make these formats?
<For example: "Word via python-docx in the bundled Python: yes; PDF via reportlab: yes". Or "not possible here; agreed alternative: …">.

## Acceptance criteria (each must be testable)
1. <criterion>
2. <criterion>
3. <criterion>

## Decisions reserved for the human
- <the agents must not decide this on their own>

## Sensitive content and handling
- <none / client names in inputs: do not copy into deliverables / …>

## Roles
- Worker: <Claude Code | Codex>
- Reviewer: <Codex | Claude Code>

## Checkpoints
1. Checkpoint 1: <for example, a plan and first draft>
2. Checkpoint 2: <for example, the final version and HUMAN_REVIEW.md>

## Limits
- Maximum review rounds: 4
- Maximum auto-relay run time: 6 hours
- Check interval: 5 minutes

## Clarifications agreed at kickoff
<added during the brief check, with the human's OK>
