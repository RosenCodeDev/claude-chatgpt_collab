---
name: new-collab-project
description: Set up the current folder as a Worker/Reviewer collab project (Claude + ChatGPT/Codex taking turns), then run the guided kickoff interview. Use when the user says anything like "set up this folder as a collab project", "new collab project", "start a new project with my worker/reviewer system", or "use my collab template here".
---

# Set up a collab project in the current folder

Master folder (installed copy): `{{MASTER_FOLDER}}`
Template: `{{MASTER_FOLDER}}/project-template`

The user isn't technical. Keep every message short and plain.

## 1. Check the folder
- Find the current working folder and tell the user its name. If it's clearly the wrong place (their home folder, the Desktop itself, or the master folder), ask them to create or open a dedicated project folder first. Stop there.
- **If it already has `_collab/`,** it's already a collab project. Don't copy anything. Read `_collab/STATUS.md`, explain where things stand, and stop.
- If it has other files, keep them. Never overwrite or delete anything. After setup, offer to copy (not move) the user's source files into `inputs/`.

## 2. Copy the template, without overwriting anything
Use the method that fits your shell. All of these are plain copies of files: nothing is downloaded, installed or compiled.

- **Git Bash:**
  ```bash
  cp -rn "{{MASTER_FOLDER}}/project-template/." .
  ```
- **PowerShell:**
  ```powershell
  $src = (Resolve-Path -LiteralPath '{{MASTER_FOLDER}}/project-template').Path
  Get-ChildItem -LiteralPath $src -Recurse -Force | ForEach-Object {
    $dest = Join-Path (Get-Location) $_.FullName.Substring($src.Length + 1)
    if ($_.PSIsContainer) { New-Item -ItemType Directory -Force -Path $dest | Out-Null }
    elseif (-not (Test-Path -LiteralPath $dest)) { Copy-Item -LiteralPath $_.FullName -Destination $dest }
  }
  ```

Then check that `AGENTS.md`, `CLAUDE.md`, `START_HERE.md`, `inputs/`, `deliverables/` and `_collab/STATUS.md` exist.

## 3. Run the kickoff
Tell the user in one line: "The folder is set up. Now let's agree the task. I'll ask a few questions." Then follow `_collab/KICKOFF.md` from Step 1. It ends with the user approving the brief and the instructions for starting auto-relay in both apps.
