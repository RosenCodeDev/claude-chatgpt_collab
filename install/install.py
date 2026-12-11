"""install.py: install (or update, check, uninstall) the collab system's global files for the current user.

Plain Python standard library. It copies and merges TEXT files in the user's own profile only:
no downloads, no installs, nothing compiled, no admin rights, no registry, no scheduled tasks.

    python -B install/install.py --dry-run           show what would change, change nothing
    python -B install/install.py                     install or update (default profile: work-laptop-windows)
    python -B install/install.py --profile <name>    use global/machine-profiles/<name>.md
    python -B install/install.py --check             report what is installed and whether it is up to date
    python -B install/install.py --uninstall         remove exactly what this script added

What it touches (anything it changes is first backed up to ~/.collab-install-backups/<timestamp>/):
  ~/.claude/CLAUDE.md                          managed block (text outside the block is kept)
  ~/.codex/AGENTS.md                           managed block (text outside the block is kept)
  ~/.claude/settings.json                      adds the deny rules from global/claude-deny-rules.json (keeps everything else)
  ~/.codex/rules/collab-safety.rules           copied
  ~/.claude/skills/new-collab-project/SKILL.md copied, with the master folder path filled in
  ~/.codex/skills/new-collab-project/SKILL.md  copied, with the master folder path filled in
"""
import argparse
import datetime
import json
import os
import shutil
import sys

MASTER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_FWD = MASTER.replace("\\", "/")
HOME = os.path.expanduser("~")
BEGIN = "<!-- BEGIN claude-chatgpt_collab"
END = "<!-- END claude-chatgpt_collab -->"
BACKUP_ROOT = os.path.join(HOME, ".collab-install-backups")


def read(path):
    with open(path, encoding="utf-8-sig") as fh:
        return fh.read()


def version():
    return read(os.path.join(MASTER, "VERSION")).strip()


def fill(text):
    return text.replace("{{MASTER_FOLDER}}", MASTER_FWD).replace("{{VERSION}}", version())


def global_block(profile):
    parts = [
        "%s v%s (managed block: don't edit here; edit the master copy and say \"update my installed settings\") -->" % (BEGIN, version()),
        "# Global instructions: laptop safety rules, working preferences and the collab system",
        "",
        "Installed from `%s` (v%s, profile `%s`), %s." % (MASTER_FWD, version(), profile, datetime.date.today().isoformat()),
        "",
        read(os.path.join(MASTER, "global", "core-rules.md")).strip(),
        "",
        read(os.path.join(MASTER, "global", "machine-profiles", profile + ".md")).strip(),
        "",
        fill(read(os.path.join(MASTER, "global", "collab-system.md"))).strip(),
        END,
    ]
    return "\n".join(parts) + "\n"


def strip_block(text):
    """Return text with our managed block removed (and whether one was found)."""
    b = text.find(BEGIN)
    if b < 0:
        return text, False
    e = text.find(END, b)
    e = len(text) if e < 0 else e + len(END)
    before, after = text[:b].strip("\n"), text[e:].strip("\n")
    rest = "\n\n".join(x for x in (before, after) if x.strip())
    return (rest + "\n") if rest else "", True


def merged_md(path, block):
    old = read(path) if os.path.exists(path) else ""
    rest, _ = strip_block(old)
    rest = rest.strip("\n")
    return block + ("\n" + rest + "\n" if rest else "")


def deny_rules():
    return json.loads(read(os.path.join(MASTER, "global", "claude-deny-rules.json")))["permissions"]["deny"]


def merged_settings(path, remove=False):
    data = json.loads(read(path)) if os.path.exists(path) and read(path).strip() else {}
    perms = data.setdefault("permissions", {})
    deny = perms.get("deny", [])
    ours = deny_rules()
    if remove:
        deny = [r for r in deny if r not in ours]
    else:
        deny = deny + [r for r in ours if r not in deny]
    if deny:
        perms["deny"] = deny
    else:
        perms.pop("deny", None)
    if not perms:
        data.pop("permissions", None)
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def targets(profile):
    """(destination, new content or None for 'remove on uninstall', kind)."""
    skill = fill(read(os.path.join(MASTER, "skills", "new-collab-project", "SKILL.md")))
    block = global_block(profile)
    return [
        (os.path.join(HOME, ".claude", "CLAUDE.md"), lambda p: merged_md(p, block), "block"),
        (os.path.join(HOME, ".codex", "AGENTS.md"), lambda p: merged_md(p, block), "block"),
        (os.path.join(HOME, ".claude", "settings.json"), lambda p: merged_settings(p), "settings"),
        (os.path.join(HOME, ".codex", "rules", "collab-safety.rules"),
         lambda p: read(os.path.join(MASTER, "global", "codex-rules", "collab-safety.rules")), "file"),
        (os.path.join(HOME, ".claude", "skills", "new-collab-project", "SKILL.md"), lambda p: skill, "file"),
        (os.path.join(HOME, ".codex", "skills", "new-collab-project", "SKILL.md"), lambda p: skill, "file"),
    ]


def backup(path, stamp):
    if not os.path.exists(path):
        return
    rel = os.path.relpath(path, HOME)
    dest = os.path.join(BACKUP_ROOT, stamp, rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copy2(path, dest)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def short(path):
    return "~/" + os.path.relpath(path, HOME).replace("\\", "/")


def main():
    ap = argparse.ArgumentParser(description="Install the collab system's global files for this user.")
    ap.add_argument("--profile", default="work-laptop-windows", help="machine profile name in global/machine-profiles/")
    ap.add_argument("--dry-run", action="store_true", help="show what would change; change nothing")
    ap.add_argument("--check", action="store_true", help="report install state; change nothing")
    ap.add_argument("--uninstall", action="store_true", help="remove what this script added")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    if not os.path.exists(os.path.join(MASTER, "global", "machine-profiles", a.profile + ".md")):
        sys.exit("no such profile: global/machine-profiles/%s.md" % a.profile)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    changed = 0
    print("master folder: %s (v%s), profile: %s" % (MASTER_FWD, version(), a.profile))

    for path, make, kind in targets(a.profile):
        exists = os.path.exists(path)
        current = read(path) if exists else None
        if a.uninstall:
            if not exists:
                print("  absent      %s" % short(path))
                continue
            if kind == "block":
                new, found = strip_block(current)
                if not found:
                    print("  not ours    %s (no managed block; left alone)" % short(path))
                    continue
                if not new.strip():
                    new = None  # the file held only our block: delete it
            elif kind == "settings":
                new = merged_settings(path, remove=True)
            else:
                new = None
            if a.dry_run:
                print("  would %s %s" % ("delete" if new is None else "clean ", short(path)))
                continue
            backup(path, stamp)
            if new is None:
                os.remove(path)
                if os.path.basename(path) == "SKILL.md" and not os.listdir(os.path.dirname(path)):
                    os.rmdir(os.path.dirname(path))
            else:
                write(path, new)
            changed += 1
            print("  %s %s" % ("deleted" if new is None else "cleaned", short(path)))
            continue

        new = make(path)
        if kind == "block" and current is not None:
            # compare ignoring the install date line, so --check doesn't report a same-version re-install as outdated
            same = strip_date(current) == strip_date(new)
        else:
            same = current == new
        state = "up to date" if same else ("outdated" if exists else "missing")
        if a.check or a.dry_run:
            print("  %-10s  %s" % (state, short(path)))
            continue
        if same:
            print("  unchanged   %s" % short(path))
            continue
        backup(path, stamp)
        write(path, new)
        changed += 1
        print("  %s %s" % ("updated  " if exists else "installed", short(path)))

    if not (a.check or a.dry_run):
        print("done: %d file(s) changed%s" % (changed, (", backups in " + short(os.path.join(BACKUP_ROOT, stamp))) if changed and os.path.isdir(os.path.join(BACKUP_ROOT, stamp)) else ""))
        if changed:
            print("Restart the Codex app and open a new Claude chat so they load the new global files.")


def strip_date(text):
    return "\n".join(l for l in text.splitlines() if not l.startswith("Installed from `"))


if __name__ == "__main__":
    main()
