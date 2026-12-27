# STATUS

<!-- Overwrite the values at the end of every turn. Keep the fields, and keep this file under 40 lines. History lives in WORK_LOG.md and REVIEW_CHAT.md. -->

| Field | Value |
|---|---|
| **Whose turn** | WORKER |
| **Turn state** | READY |
| **Roles** | Worker = Claude Code · Reviewer = Codex |
| **Brief approved by human** | no |
| **Work mode** | not chosen yet |
| **Auto-relay** | OFF |
| **Relay started** | — |
| **Max run time** | 6 hours |
| **Round** | 0 (kickoff) |
| **Stage** | Kickoff: not started |
| **What to do next** | Run the kickoff (`_collab/KICKOFF.md`) with the human. |
| **Open items** | OPEN 0 · DISPUTED 0 · FIXED 0 · ESCALATED 0 |
| **Last updated** | — |
| **Message for the human** | — |

Values for **Whose turn**: `WORKER` · `REVIEWER` · `HUMAN REVIEW` · `HUMAN: decision needed`.
Values for **Turn state**: `READY` · `IN PROGRESS: <Role> (<Tool>) since <YYYY-MM-DD HH:MM>`.
Values for **Work mode**: `not chosen yet` · `COLLAB (message shown <YYYY-MM-DD HH:MM>)` · `WORKER ONLY (human's choice, <YYYY-MM-DD HH:MM>)`. Set at the brief's approval (KICKOFF.md Step 6); COLLAB is the default.
Values for **Auto-relay**: `OFF` · `ON` · `PAUSED (by the human, <time>)` · `OFF (<reason>)`.
Format for **Round**: `<N> · Checkpoint <k> · fix round <m> of 3` (PROTOCOL §7). **Open items**: copy the counts from `python -B _collab/tools/open_items.py`.
After you overwrite this file, run `python -B _collab/tools/status_tool.py check`.
Notices from the alarms (for example "the other app looks stuck") are in `RELAY_NOTES.md`.
