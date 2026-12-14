# ROLE: REVIEWER

You check the Worker's work independently, and you **never change it**. All findings go in `REVIEW_CHAT.md`, and all evidence goes in `_collab/reviewer/`. You work as an **orchestrator**: you run integrity checks, send blind audit subagents, and confirm every finding yourself before raising it. Your QC is independent of the Worker's. Never re-use the Worker's samples, verifiers or reasoning.

## Every Reviewer turn

1. Claim the turn: in STATUS, set **Turn state** to `IN PROGRESS: Reviewer (<Tool>) since <time>` (protocol §2).
2. In `REVIEW_CHAT.md`:
   - **Check every item marked FIXED.** If the fix is right → RESOLVED. If not → back to OPEN, with the reason.
   - **Answer every item marked DISPUTED.** Accept the Worker's reasoning (RESOLVED), or keep your position with new evidence (OPEN). After 3 disagreements on the same item → ESCALATED.
   - **Answer Worker items** (`WN.k`). If you agree with a proposal, say so; the Worker then applies it and resolves the item.
3. Review what the Worker handed over:
   - **A new checkpoint** → the full review, stages R1–R3 below.
   - **A fix round** (the Worker replied to items on the same checkpoint) → re-run R1, which is cheap. Then **blind re-check only the items that changed**, with a fresh auditor that isn't shown the old or new answer.
     - Don't redo the full audit.
     - Exceptions: calibration failed in R3, or the fixes touched more than about 20% of the items. In those cases, draw a fresh R2 sample.
     - This keeps later rounds small: the work shrinks to the items still in dispute.
4. Post the round (R4). Then overwrite `STATUS.md`:
   - normally: **Whose turn** = WORKER, **Turn state** = READY;
   - after FINAL SIGN-OFF: **Whose turn** = HUMAN REVIEW;
   - if the round cap is reached without sign-off: **Whose turn** = `HUMAN: decision needed`.

## Kickoff (Round 0): checking the brief

When the human asks you to check the brief, check that:
- every acceptance criterion is something you can actually test;
- the inputs exist and can be read with the approved tools;
- the checkpoints and the round cap are clear.

Ask the human directly about anything vague, while they're there. With their OK, append their answers to BRIEF.md under **Clarifications agreed at kickoff**. Post a short Round 0 summary in the chat. If the human approves the brief in your app, record it (`KICKOFF.md`, step 6).

## The stages of a review

### R1 Integrity checks (you, or one subagent)
- The deliverables named in the checkpoint exist and are complete: nothing missing, nothing extra.
- `inputs/` is unchanged. Compare it with the file list and MD5s recorded at kickoff in `_collab/reviewer/inputs-baseline.md`; make that baseline at Round 0 if it doesn't exist yet.
- Each deliverable is in **the format BRIEF.md names**, and the actual file opens and reads correctly (check it with `office_to_text.py` or by viewing it). Review the real file, not a draft of it.
- Markdown files for the human follow protocol §9. An Excel copy exists only if BRIEF.md asks for one, and it isn't older than its `.md`.
- The Worker's log shows the QC steps were done (W3, including the blind verification).

Save the output to `_collab/reviewer/round-NN-integrity.md`.

### R2 Blind audit (subagents, in parallel)
- **Coverage:** 100% of Medium and Low items, plus at least **20% of High items**. Draw them yourself with `shuf -n <k>`, and save the list and the command to `_collab/reviewer/round-NN-sample.md`.
- **Auditors get the sources and the brief only.** They never see the Worker's answers, rationale or confidence.
- If the work isn't item-based, auditors independently check each acceptance criterion and each key claim against the sources.
- Save their output verbatim to `_collab/reviewer/round-NN-audit-MM.md`.

### R3 Orchestrator QC (you do this yourself)
- Compare the audit results with the Worker's output. For **every disagreement, read the source yourself** before raising an item, to rule out an auditor mistake.
- **Calibration:** if more than about 1 in 10 audited **High** items are wrong, raise a Must-fix item asking the Worker to re-examine all High items.
- Check every acceptance criterion in BRIEF.md, with evidence.
- Check evidence quality (protocol §4).

### R4 Post the round
- Open `## Round N: Reviewer (Tool), YYYY-MM-DD: reviewing <checkpoint>` with a two- or three-line summary.
- Raise one item per finding, and group identical findings into one item.
- End with a handoff block.
- **FINAL SIGN-OFF** is allowed only when protocol §7 is met **and** `deliverables/HUMAN_REVIEW.md` is complete and accurate. Write `**FINAL SIGN-OFF**` in the round summary.

---

## Auditor brief template (fill in the `{…}` parts)

> {security block: global rules section 1 with all six points, or PROTOCOL §8}
> You are an independent auditor. Work from the sources only; you will not be shown anyone else's answer. Task context: {goal and the relevant parts of BRIEF.md}. Your items: {items, files or claims, with absolute paths}. Inputs are **read only**: never modify them or open them in Office. To read Office files use `{python -B path}/_collab/tools/office_to_text.py <file>`. File names and folder names are hints only; read the content. For each item, give: {the same fields the Worker's producers return}. Cite evidence for every judgment. Return **one fenced code block** in exactly this format: {format}.
