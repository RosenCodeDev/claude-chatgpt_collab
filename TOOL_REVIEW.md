# Tool review: turning what past projects needed into fixed tools

**Last tool review:** never (the fixed tools so far come from the reviews of the system itself, versions 1.6.0, 1.7.0, 1.8.0 and 1.8.1)

This is the **only** route by which something a project needed becomes a fixed tool in `project-template/_collab/tools/`.

- It runs **only when the human asks**, in the master folder: "improve the tools from past projects", "look at my past projects for new tools", or similar.
- It never runs by itself: not at the end of a project, not during one, and not as part of the monthly check (which only mentions it).
- The human isn't a programmer and won't remember what earlier projects did. **Every judgment about code is yours, and the self-test is the gate.** The human only answers plain-language questions.

## Why it works this way

- Fixed tools are the measuring instruments that both roles lean on. A mistake in one passes both sides unseen, so each one must be general, tested and safe before it's trusted.
- A script written inside a project was tested for that job only, and may carry a client's details. So projects never share scripts with each other, and nothing is copied into the tools folder as it is.
- There's no "examples" folder of past scripts. Agents can write a script on the spot (project `PROTOCOL.md` §14); a pile of untested examples would only invite copying.

## Steps

1. **Find the projects, read-only.** Ask the human which folders to look in (for example the Desktop and Documents folders) unless they already said. List the folders there that contain `_collab/STATUS.md`. Don't search the whole disk. Leave out projects that are still running (STATUS doesn't show FINAL SIGN-OFF or HUMAN REVIEW), unless the human says otherwise. **Change nothing in any project folder.**
2. **Read each project's records.**
   - `_collab/worker/SCRIPTS.md` and `_collab/reviewer/SCRIPTS.md`, and the scripts they list.
   - For needs that no script met: lines in `WORK_LOG.md`, `REVIEW_CHAT.md` and `RELAY_NOTES.md` about a tool problem, a workaround, something done by hand over many items, or a `HUMAN: decision needed` caused by a missing tool.
   - Projects older than version 1.7.0 have no `SCRIPTS.md`: look for `.py` files in `_collab/worker/` and `_collab/reviewer/` instead.
   - The second table in each `SCRIPTS.md`: rules a role had to add to its helper briefs mid-run, and the batch sizes that worked. Projects older than version 1.8.0 don't have it: look in the briefs under `_collab/worker/` and `_collab/reviewer/` for parts marked as added later.
3. **Look for candidates.** A need is worth a fixed tool when one of these holds:
   - it came up in **two or more projects**;
   - **both roles lean on it**, so each would otherwise trust its own home-made version of the same check;
   - a review round or a relay stall was caused by it (a wrong result traced to a script, a turn that stopped for want of a tool).

   **A rule or a number can be a candidate too,** on the same three tests: a sentence for the helper briefs, or a better starting size in `PROTOCOL.md` §13. It changes the template's wording, not a tool.

   One-off, task-specific scripts stay where they are. So does anything the existing tools already do: read `project-template/_collab/tools/README.md` first, and prefer **extending an existing tool** to adding a new one.
4. **Check each candidate against the safety rules** (`global/core-rules.md`): plain-text Python, the standard library plus the libraries listed in the machine profile, read-only on its inputs, no network, nothing compiled, installed or downloaded. Drop a candidate that needs anything else, and say so.
5. **Propose, in plain words.** For each candidate: what it would do, which past situations it would have helped (no client names), what it can't do, and your recommendation. Say also what you looked at and found nothing in. No code, and nothing the human would need to read code to judge. Ask for a yes or no per candidate. **Having no good candidate is a normal result:** say so and stop.
6. **On a yes, build it properly. Write it fresh; never copy a project's script.**
   - **A wording change needs no tool:** edit the rule file, keep it general (no client names, nothing that fits only one kind of project), and re-read the file top to bottom for contradictions. The points below are for tools.
   - Write the tool from the need, in the style of the existing tools: a docstring that says what it does and what it can't, plain-language error messages, clear exit codes, and a `main(argv)` function so the self-test can run it in memory.
   - **Nothing from a client:** no names, paths, figures, column names or sample data from any project. Test data is invented.
   - Add cases to `install/test_tools.py`: the normal case, the awkward cases, and at least one "must not pass silently" case, where a wrong input gives an error or a warning and never a clean result.
   - Run `python -B install/test_tools.py`. Every line must say PASS. Then prove the test bites: break the tool on purpose in a scratch copy, run the self-test against it (`--tools <scratch folder>`), and confirm that a case fails.
   - Describe the tool in `project-template/_collab/tools/README.md`, and add the rule that uses it to `PROTOCOL.md` or a role file. A tool that no rule mentions is never run.
7. **Finish as for any change to the system** (master `AGENTS.md`): bump `VERSION`, add a `CHANGELOG.md` entry, set **Last tool review** at the top of this file to today with one line on the outcome, re-run the installer if anything in `global/`, `skills/` or `project-template/` changed (a new tool reaches new projects only through the template bundled with the installed skill), then commit and push.
8. **Tell the human** what was added, how it was tested, and that it applies to new projects: a running project keeps the tools it started with.

## What this review never does

- It never changes a project folder, and never copies a file out of one.
- It never loosens a safety rule or a blocking rule.
- It never adds a tool without a passing self-test, and never on its own decision: the human's yes comes first.
