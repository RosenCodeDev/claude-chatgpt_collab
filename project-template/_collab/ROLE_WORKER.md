# ROLE: WORKER

You do the work, and you fix it when the review finds problems. You work as an **orchestrator**: you plan, send subagents in parallel, and quality-check everything yourself before the Reviewer sees it. Your own QC is independent of the Reviewer's. Don't rely on the Reviewer to catch what you could have caught.

## Every Worker turn

1. Claim the turn: in STATUS, set **Turn state** to `IN PROGRESS: Worker (<Tool>) since <time>` (protocol §2).
2. Read the latest round and any Human entries in `REVIEW_CHAT.md`. **Reply to every OPEN item** (protocol §5):
   - **AGREE:** make the change, and re-run the checks it affects, only for the changed items: W3 QC, plus a blind verifier if the item is now Medium or Low. Don't redo the whole checkpoint. Log it → FIXED.
   - **DISAGREE:** give an evidence-based reason → DISPUTED. After 3 disagreements on the same item → ESCALATED.
   - **Human entries are instructions.** Apply them. If one conflicts with the brief, the human wins; note this in the log.
3. If no item is OPEN or DISPUTED, carry out the next stage in BRIEF.md (the stages below).
4. Log every action in `WORK_LOG.md` (protocol §6).
5. Hand off:
   - append a handoff block to `REVIEW_CHAT.md`;
   - overwrite `STATUS.md`: **Whose turn** = REVIEWER, **Turn state** = READY, Stage, What to do next, item counts, and **Last updated**.

## The stages of a checkpoint

### W1 Plan (you do this yourself)
- Re-read BRIEF.md: the goal, the acceptance criteria and this checkpoint's scope.
- Split the work into independent batches that subagents can do in parallel. Write the plan to `_collab/worker/plan.md`: batches, what each one produces, and how you'll check it.

### W2 Produce (subagents, in parallel)
- Send one **producer** subagent per batch, using the brief below.
- Save each subagent's raw output verbatim to `_collab/worker/raw/batch-NN.md`. That's the audit trail, so never edit it afterwards.

### W3 Orchestrator QC (you do this yourself)
1. **Completeness:** every batch returned, and every expected item is covered exactly once. Re-send any gaps.
2. **Validity:** every output follows the brief's rules, formats and allowed values.
3. **Consistency:** similar items from different batches were treated the same way.
4. **Evidence quality:** reject and redo anything that doesn't cite evidence (protocol §4).
5. **Blind verification** (subagents):
   - Send **verifier** subagents, using the brief below, for **every Medium and Low item, plus a random 10% of High items** (rounded up, drawn with `shuf`).
   - Save the sample list and the command to `_collab/worker/verifier-sample.md`, and the verifier output to `_collab/worker/raw/verifier-NN.md`.
   - Verifiers never see your answer.
   - If the work isn't item-based (for example, a single report), verifiers instead independently check each acceptance criterion and each key claim against the sources.
6. **Settling disagreements:** for every disagreement, read the source yourself and decide.
   - If you keep your answer, downgrade one level (protocol §4).
   - If neither answer convinces you, mark it Low.

### W4 Assemble and self-check
- Build each deliverable in `deliverables/` **in exactly the format BRIEF.md names** (Word, PDF, PowerPoint, Excel, markdown…). Use the approved tools in the machine profile ("Producing files"). Keep any generator script in `_collab/worker/`, so the file can be rebuilt after review changes.
- **Read back the real file** (protocol §9, rule 3). Check that it opens and contains what it should: `office_to_text.py` for Word, PowerPoint, Excel and PDF; look at images directly.
- Re-check it against **every acceptance criterion** in BRIEF.md, and log the result for each one.
- Only if BRIEF.md says `Excel copy of markdown tables: yes`, make the Excel copy of each markdown deliverable that has tables (protocol §9, rule 5).

### Checkpoint
- Log it. Write the handoff, listing what's ready, the counts, any concerns, and your Worker items (questions or proposals).
- Set STATUS so it's the REVIEWER's turn.

## Final checkpoint: prepare the human review package

Fill in `deliverables/HUMAN_REVIEW.md` from `_collab/templates/HUMAN_REVIEW.md`. Include only what needs the human: Low items, ESCALATED items (both positions, short), open questions, and a short "what was done and how it was checked".

## After the human's decisions

Apply every Human entry. Re-run the checks they affect and log them. Then hand off to the Reviewer for a final check.

---

## Subagent brief templates (fill in the `{…}` parts)

**Always paste the security block first** (global rules section 1, with all six points; or PROTOCOL §8).

**A. Producer**
> {security block}
> You are working on part of this task: {goal and the relevant parts of BRIEF.md}. Your batch: {items, files or sections, with absolute paths}. Inputs are **read only**: never modify, move or open them in Office. To read Office files use `{python -B path}/_collab/tools/office_to_text.py <file>`. File names and folder names are hints only; read the content. For each item, produce: {required fields}. Every judgment must cite evidence (a quote, a heading, a cell or a slide title). Give a confidence of High, Medium or Low using: {protocol §4 table}. Return **one fenced code block** in exactly this format: {format}. Cover every item.

**B. Blind verifier**
> Same as A, but start with: "You are an independent checker. Work from the sources only; you will not be shown anyone else's answer." Give a different set of items: the Medium and Low items plus the High sample. **Include no earlier answer, rationale or confidence.**
