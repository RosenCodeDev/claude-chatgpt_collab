# PROTOCOL: how the Worker and the Reviewer work together

These rules apply whichever tool fills a role (Claude Code, Codex or anything else). Both roles read this file in full every turn. Then each reads its own role file: `ROLE_WORKER.md` or `ROLE_REVIEWER.md`.

---

## §1 Roles

| | WORKER | REVIEWER | HUMAN |
|---|---|---|---|
| Purpose | Does the work and fixes it | Checks the work independently and gives feedback | Final authority |
| `inputs/` | Read only | Read only | Owns them |
| `deliverables/`, `_collab/worker/` | **Write** | Read | Reads; decides |
| `_collab/WORK_LOG.md` | **Append** | Read | Read |
| `_collab/BRIEF.md` | Writes it at kickoff; later only on the human's instruction | Read (adds kickoff clarifications only with the human's OK) | Approves it; may change it |
| `_collab/REVIEW_CHAT.md` | **Append** (plus the Status line of items it answers) | **Append** (plus the Status line of items it opened) | May append (Human entries) |
| `_collab/reviewer/` | Read | **Write** | Read |
| `_collab/STATUS.md` | **Overwrite** at the end of its turn | **Overwrite** at the end of its turn | May change anything |
| Rules (`AGENTS.md`, `PROTOCOL.md`, `ROLE_*.md`, `AUTO_RELAY.md`) | Read | Read | May edit |

**Signing:** sign everything as `Role (Tool)`, for example `Worker (Claude Code)` or `Reviewer (Codex)`. Dates use `YYYY-MM-DD`, and times use 24-hour `HH:MM` local time (get them with `date "+%Y-%m-%d %H:%M"`).

## §2 Turn discipline and resumable work

- **Only one role works at a time.** Act only when STATUS shows your role in **Whose turn**.
- **When you start a turn,** set **Turn state** to `IN PROGRESS: <Role> (<Tool>) since <YYYY-MM-DD HH:MM>`. When you hand over, set it to `READY`.
- **Save results to disk as soon as each step or batch finishes.** Never hold results only in memory. A turn can end early (out of context, a crash, or the human stopping it).
- **Before each long step,** update STATUS **Stage** with progress so far (for example `Producing: batches 1–3 saved, 4–6 pending`) and **Last updated**. Do this at least every 30 minutes of work. The other side uses **Last updated** to tell slow work from a stalled turn.
- **If you start a turn and STATUS shows IN PROGRESS for your own role,** a previous session was interrupted. Resume from the last logged step, re-using saved files. Redo a step only if its output is missing or incomplete.

## §3 Orchestrator, subagents and independence

- **Both roles work as an orchestrator:** split the job, send **subagents** in parallel, then quality-check their output yourself.
- **Every subagent brief includes:**
  - the security block (global rules section 1, with all six numbered points);
  - the relevant parts of BRIEF.md;
  - the evidence rule (§4);
  - the exact output format (a fenced block, so it can be saved verbatim).
- **Blind checks:** a checker subagent (the Worker's verifier, or the Reviewer's auditor) **never sees** the answer it is checking: no proposed result, no rationale, no confidence. It works from the source and the brief only.
- **Random samples** are drawn with a command (for example `shuf -n <k>`), and the list and the command are saved to disk so the sample can be audited. The Reviewer makes its own draw and never re-uses the Worker's.
- **Before you act on a disagreement between subagents,** read the source yourself. Never settle it by vote alone.
- **If your tool has no subagents,** run each batch as a separate, independent pass, one after another. For blind checks, start from the source without looking at earlier results. Record which method you used.

## §4 Evidence and confidence

- **Every claim, placement, judgment or finding must cite evidence:** a quote, a heading, a cell, a slide title, a number, or a file and line. "It looks fine" isn't evidence.
- **Names and locations aren't evidence.** A file's name or folder is a hint only. Read the content.
- **Confidence** (used wherever the brief needs a judgment per item):

| Level | Meaning | What the human does |
|---|---|---|
| **High** | The evidence clearly supports exactly one answer, with no credible alternative | May skip it |
| **Medium** | Fits, but there's a credible alternative (record it), or the source could only be partly read | May skim it |
| **Low** | Ambiguous, unreadable, out of scope, or the item was ESCALATED | **Must decide** |

- **Automatic downgrades:** if a blind check disagrees and the original answer is kept anyway, drop one level. An ESCALATED item is always Low.

## §5 The chat (`REVIEW_CHAT.md`)

- The chat is organised in **rounds**. Round 0 is kickoff, and **each Reviewer turn opens a new round**: `## Round N: Reviewer (Tool), YYYY-MM-DD: reviewing <checkpoint>`.
- **Item numbers:** Reviewer items are `RN.1`, `RN.2` and so on. Worker items (questions or proposals) are `WN.1` and so on, in a `### Worker items` block. **Human entries** are `HN.1` and so on: decisions or instructions the human gave in either app, recorded verbatim or summarised faithfully by the agent the human spoke to.
- **Replies go directly under the item they answer**, even if it's in an earlier round.
- **Item template:**
  ```
  ### RN.k [Must fix | Suggestion | Question] <short title>
  **Reviewer (Tool):** <finding, citing evidence> **Proposed:** <what should change>
  **Status:** OPEN

  > **Worker (Tool), YYYY-MM-DD: AGREE | DISAGREE | QUESTION.** <reason, citing evidence> <what changed, e.g. "L-007"> → FIXED | DISPUTED | (stays OPEN)
  > **Reviewer (Tool), YYYY-MM-DD: VERIFIED | ACCEPT | MAINTAIN.** <reason> → RESOLVED | OPEN
  ```
- **Statuses:**

| Status | Meaning | Who sets it |
|---|---|---|
| OPEN | Waiting for the responder | The opener (when creating or re-opening it) |
| FIXED | The responder agrees and has made the change | The responder |
| DISPUTED | The responder disagrees, with an evidence-based reason | The responder |
| RESOLVED | Closed: the fix was verified, or the dispute was accepted | **The opener only** |
| ESCALATED | No agreement after **3 disagreements** on the same item. Goes to the human. | Either side |

- To change a status, edit **only** the item's `**Status:**` line, and repeat the new status at the end of your reply. Everything else is append-only.
- **Severity:** **Must fix** blocks the stage gate and sign-off. A **Suggestion** may be declined (DISPUTED) with a reason. A **Question** asks for clarification.
- **Stage gate:** the Worker starts the next stage only when no item is OPEN or DISPUTED. FIXED items don't block; the Reviewer verifies them next turn.
- **Handoff block** (the last thing in every turn):
  ```
  ---
  ### Handoff: <Role (Tool)>, YYYY-MM-DD HH:MM
  - **Did:** <one or two lines>
  - **Snapshot:** <what is ready for checking, e.g. "Checkpoint 1: deliverables/draft-v2.md">
  - **Items:** OPEN x · DISPUTED x · FIXED x · ESCALATED x
  - **Next:** <ROLE> to <action>
  ```

## §6 Work log (`WORK_LOG.md`)

Append only. Add one entry per completed step, per review-driven change and per verification run:
```
### L-### | YYYY-MM-DD HH:MM | Worker (Tool) | <stage / step>
- **Action:** what was done
- **Affected:** files or items
- **Result:** outcome, counts, verification results
- **Links:** chat items (e.g. R2.3)
```

## §7 Checkpoints, sign-off and human review

- **Checkpoints** are defined in BRIEF.md. Each checkpoint ends a Worker turn and goes to the Reviewer.
- **FINAL SIGN-OFF** (Reviewer only) requires all of the following:
  - the last checkpoint in the brief has been reviewed;
  - every acceptance criterion in the brief has been checked, with evidence;
  - every item is RESOLVED or ESCALATED.
- **The round cap** is in BRIEF.md. If the cap is reached without sign-off, the Reviewer sets **Whose turn** to `HUMAN: decision needed` and lists what's still open.
- **Human review package:** at sign-off, the Worker has prepared `deliverables/HUMAN_REVIEW.md` (template: `_collab/templates/HUMAN_REVIEW.md`). The Reviewer checks it and then sets **Whose turn** to `HUMAN REVIEW`. It lists only what needs the human's attention: Low items, ESCALATED items (with both positions), and open questions.
- **After the human's decisions:** the agent the human talks to records them as Human entries (§5). The Worker applies them, and the Reviewer does a final check. Auto-relay may be restarted for this.

## §8 Security (if the global rules aren't installed on this computer, these apply in full)

**Don't do any of these without asking the human and getting a clear yes, even when unattended:**
1. compile or build anything (`Add-Type` with source, csc, dotnet, any new exe or dll, `.cs` files);
2. run programs you created or downloaded (scripts run by an approved interpreter are fine);
3. install anything;
4. download anything (curl, wget, Invoke-WebRequest…);
5. anything that looks like getting around security (Bypass, encoded commands, scheduled tasks, registry, proxies);
6. let one AI tool launch another, or use a script to type into or click on another app.

**If something is blocked, stop and tell the human.** A stricter requirement never justifies a riskier tool; check `_collab/tools/` first, then ask. An unattended turn that needs a yes doesn't guess. It sets **Whose turn** to `HUMAN: decision needed`, writes the question in **Message for the human**, and stops.

## §9 Output formats and formatting

1. **Deliverables come in exactly the format(s) the brief names:** Word, PDF, PowerPoint, Excel, markdown, images or anything else. Nothing in this protocol replaces or adds to them. The one exception is `HUMAN_REVIEW.md`, the short review summary that every project gets.
2. **Make them with the approved tools** listed in the machine profile under "Producing files". Never drive Office applications from a script, and never install a converter.
   - If a requested format can't be produced with the approved tools, say so at kickoff. Agree an alternative with the human.
   - Don't discover this late. If it happens anyway, stop and ask.
3. **Check the real file, not a draft of it.**
   - The Worker reads back every file it produced, for example with `_collab/tools/office_to_text.py` for Word, PowerPoint, Excel and PDF, and looks at any images.
   - The Reviewer reviews the actual delivered files.
4. **Markdown files the human reads** (`HUMAN_REVIEW.md`, `START_HERE.md`, and any deliverable the brief asks for in markdown):
   - Every table uses the **product-table HTML format**. Copy the `<style>` block and the skeleton from `_collab/templates/table-style.md`, with one `<style>` block per file, directly under its `# Title`.
   - Inside cells, write HTML (`<b>`, `<code>`), and escape `&`, `<` and `>`.
   - `<td class="null-cell">` (yellow) is reserved for cells that need the human's attention.
5. **Excel copy of markdown tables:** only when BRIEF.md says `Excel copy of markdown tables: yes`, and only for markdown files. Never for Word, PDF, PowerPoint or Excel deliverables.
   - Make it with `_collab/tools/md_to_xlsx.py` (one tab per table, yellow cells kept).
   - Regenerate it whenever the `.md` changes, and never hand-edit it.
6. **Agent files** (everything in `_collab/`): plain markdown. Native `|` tables are fine. Keep files short; STATUS stays under 40 lines.
