# Collab project: instructions for every AI agent

This folder is a **Worker/Reviewer collab project**. Two AI tools take turns through the files in `_collab/`. Either tool can fill either role, and your role is set in `_collab/STATUS.md` → **Roles**. Codex reads this file automatically; Claude reads it through `CLAUDE.md`.

**The laptop safety rules in your global instructions apply to you and to every subagent you start.** If they're missing (for example, the system isn't installed on this computer), read `_collab/PROTOCOL.md` §8 before doing anything else.

## You probably have no memory of earlier turns, and that's expected

Every turn may run in a fresh session, possibly in a different tool. **Everything is in the files.** Never assume something happened unless it's written in `_collab/STATUS.md`, `_collab/WORK_LOG.md` or `_collab/REVIEW_CHAT.md`.

## Folder map

| Path | What it is | Worker | Reviewer |
|---|---|---|---|
| `START_HERE.md` | One-page guide for the human | read | read |
| `AGENTS.md`, `CLAUDE.md` | These instructions | read | read |
| `inputs/` | Source material from the human | **read only** | **read only** |
| `deliverables/` | Finished outputs for the human | **write** | read |
| `_collab/BRIEF.md` | The agreed task: goal, acceptance criteria, limits | read (edited only at kickoff, or on the human's instruction) | read |
| `_collab/STATUS.md` | Whose turn it is, and the relay controls | **overwrite** at the end of its turn | **overwrite** at the end of its turn |
| `_collab/REVIEW_CHAT.md` | The conversation between the roles | **append** | **append** |
| `_collab/WORK_LOG.md` | The Worker's record of actions | **append** | read |
| `_collab/RELAY_NOTES.md` | Auto-relay notices for the human (for example "the other app looks stuck") | **append** | **append** |
| `_collab/worker/` | The Worker's working files and raw subagent output | **write** | read |
| `_collab/reviewer/` | The Reviewer's evidence (audits, checks) | read | **write** |
| `_collab/tools/` | Vetted helper scripts, fixed for the whole project. Your own scripts go in your role's `scripts/` folder (protocol §14) | read and run | read and run |
| `_collab/PROTOCOL.md`, `ROLE_*.md`, `AUTO_RELAY.md`, `KICKOFF.md`, `templates/` | The rules | read | read |

## Taking a turn (when the human says "take your turn", or auto-relay wakes you)

1. Read `_collab/STATUS.md`. Find your role: compare your tool (Claude Code or Codex) with **Roles**.
2. **If "Whose turn" isn't your role, stop** and tell the human whose turn it is. Do this unless the human explicitly told you to go ahead anyway.
3. If **Brief approved by human** is "no", the project is still in kickoff. Follow `_collab/KICKOFF.md`.
   - **If it's "yes" but Work mode is `not chosen yet`,** the human hasn't been shown the work-mode message. Don't start the turn. Do `_collab/KICKOFF.md` Step 6 now: the message is your whole reply. Then stop.
4. Otherwise, read `_collab/PROTOCOL.md` in full, then your role file: `_collab/ROLE_WORKER.md` or `_collab/ROLE_REVIEWER.md`. Then read `_collab/BRIEF.md`. In a chat that has already read them, and hasn't been summarised since, re-read them only if the human changed them or you're unsure (protocol, top). If in doubt, read them.
   - **If Work mode is `WORKER ONLY`:** the Worker works alone and never hands over to a Reviewer (`ROLE_WORKER.md` → "Worker-only mode"). The Reviewer takes no turns.
5. Do your turn exactly as your role file says. End it by appending a handoff block to `REVIEW_CHAT.md` and overwriting `STATUS.md`.

## Plain-English commands from the human (act on the meaning, not the exact words)

| The human says something like… | What you do |
|---|---|
| "Take your turn" | The steps above |
| "Approved" / "go" / "start now" / any approval of the brief (typed or clicked) | `_collab/KICKOFF.md` Step 6. Always show its work-mode message. |
| "Start auto-relay" / "Resume" | `_collab/AUTO_RELAY.md` → Starting |
| "Worker only" / "no collab" / "no reviewer" | `_collab/AUTO_RELAY.md` → Worker only |
| "Pause" / "stop the relay" | `_collab/AUTO_RELAY.md` → Pausing |
| "Status" / "where are we?" | Read `STATUS.md`, the last handoff in `REVIEW_CHAT.md`, and the last few lines of `RELAY_NOTES.md`. Explain in plain words: whose turn it is, the stage, what's done, open issues, whether the relay is on, and anything waiting for the human. **Change nothing.** |
| "Help" / "what can I say?" | List these commands in plain words |
| New instructions, feedback or decisions | Discuss them with the human. When agreed, record them in `REVIEW_CHAT.md` as a **Human** entry (protocol §5) so the other role sees them. If STATUS said `HUMAN: decision needed`, also set **Whose turn** to the role that acts next and **Turn state** to READY (protocol §7, "Resuming"). Then tell the human what to type next. |

## Hard rules (breaking any of these makes the work invalid)

1. **Never modify, move, rename or delete anything in `inputs/`.** Copy it if you need a working version.
2. **The Reviewer never changes the work** (deliverables, worker files, log, brief).
3. **Never edit or delete text written by the other role.** The one exception is the single `Status:` line of a chat item (protocol §5).
4. **Laptop safety rules first.** No compiling, installing, downloading, running self-made programs, getting around security, or one AI launching another. If something is blocked, stop and tell the human.
5. **Only one role works at a time.** Respect "Whose turn" and "Turn state" in STATUS.
