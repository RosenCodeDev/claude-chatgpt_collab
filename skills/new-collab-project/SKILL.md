---
name: new-collab-project
description: Set up the current folder as a Worker/Reviewer collab project (Claude + ChatGPT/Codex taking turns), then run the guided kickoff interview. Use when the user says anything like "set up this folder as a collab project", "new collab project", "start a new project with my worker/reviewer system", or "use my collab template here".
---

# Set up a collab project in the current folder

- **Template (bundled with this skill, v{{VERSION}}):** `{{TEMPLATE}}`. This is what new projects are copied from. It doesn't depend on the master copy or on any old project.
- **Master copy** (only for changing, updating or reinstalling the system): `{{MASTER_FOLDER}}`

The user isn't technical. Keep every message short and plain.

## 1. Check the folder
- Find the current working folder and tell the user its name. If it's clearly the wrong place, ask them to create or open a dedicated project folder first, and stop there. Wrong places: their home folder, the Desktop itself, the master copy, or this skill's folder.
- **If it already has `_collab/`,** it's already a collab project. Don't copy anything. Read `_collab/STATUS.md`, explain where things stand, and stop.
- If it has other files, keep them. Never overwrite or delete anything. After setup, offer to copy (not move) the user's source files into `inputs/`.

## 2. Find the template (read-only)
Use the first of these that exists and contains `_collab/STATUS.md`:
1. the bundled template above;
2. `{{MASTER_FOLDER}}/project-template`, the master copy's template.

**If you use the master copy's template,** tell the user in one line: "Your installed settings are missing their own copy of the template. Open the master copy and say 'update my installed settings' to fix this." Then carry on.

**If the master copy's `VERSION` is higher than v{{VERSION}},** carry on with the bundled template. Add one line: "Your master copy is newer than your installed settings. Say 'update my installed settings' there when convenient."

**If neither exists,** stop. Don't search other folders, don't copy from an old project, and never download anything. Tell the user in plain words:
> The collab template isn't on this computer anymore. To get it back:
> 1. Restore the master copy from the OneDrive recycle bin, or download it again: open https://github.com/RosenCodeDev/claude-chatgpt_collab in your browser, click **Code → Download ZIP**, unzip it, and name the folder `Collab System MASTER - do not work in or delete`.
> 2. Open that folder in Claude or ChatGPT and say "update my installed settings".
> 3. Then come back here and ask again.

## 3. Copy the template, without overwriting anything
`<TEMPLATE>` below is the folder found in step 2. Use the method that fits your shell. All of these are plain copies of files: nothing is downloaded, installed or compiled.

- **Git Bash:**
  ```bash
  cp -rn "<TEMPLATE>/." .
  ```
- **PowerShell:**
  ```powershell
  $src = (Resolve-Path -LiteralPath '<TEMPLATE>').Path
  Get-ChildItem -LiteralPath $src -Recurse -Force | ForEach-Object {
    $dest = Join-Path (Get-Location) $_.FullName.Substring($src.Length + 1)
    if ($_.PSIsContainer) { New-Item -ItemType Directory -Force -Path $dest | Out-Null }
    elseif (-not (Test-Path -LiteralPath $dest)) { Copy-Item -LiteralPath $_.FullName -Destination $dest }
  }
  ```

Then check that `AGENTS.md`, `CLAUDE.md`, `START_HERE.md`, `inputs/`, `deliverables/` and `_collab/STATUS.md` exist.

## 4. Run the kickoff
Tell the user in one line: "The folder is set up. Now let's agree the task. I'll ask a few questions." Then follow `_collab/KICKOFF.md` from Step 1. It ends with the user approving the brief and the **work-mode message** (Step 6): collab mode with auto-relay is the default, and the message gives the keywords for the other app and for opting out. Always show it, whatever form the approval takes.
