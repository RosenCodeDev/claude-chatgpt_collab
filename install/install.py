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

All or nothing: every new file is worked out first, and nothing is written if any of them can't be (a settings
file that isn't valid, a managed block that has lost its END line, a file that is locked). Each file is written
to a temporary file next to it and then swapped in, so a crash can't leave a half-written file.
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


class Stop(Exception):
    """Something makes a safe install impossible. Raised before anything is written."""


def short(path):
    rel = os.path.relpath(path, HOME)
    return path.replace("\\", "/") if rel.startswith("..") else "~/" + rel.replace("\\", "/")


def read(path):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return fh.read()
    except UnicodeDecodeError:
        raise Stop("%s is not saved as UTF-8 text, so it can't be merged safely. Save it as UTF-8, then run this again." % short(path))
    except OSError as e:
        raise Stop("cannot read %s (%s)" % (short(path), e.strerror or e))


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


def strip_block(text, path=""):
    """Return text with our managed block(s) removed, and whether one was found.
    A block without its END line is never guessed at: the text below it may be the user's own."""
    found = False
    while True:
        b = text.find(BEGIN)
        if b < 0:
            return text, found
        e = text.find(END, b)
        if e < 0:
            raise Stop("the managed block in %s has lost its last line (%s), so its end can't be told apart from your own "
                       "text below it. Put that line back at the end of the block, or delete the whole block by hand, "
                       "then run this again." % (short(path) if path else "the file", END))
        found = True
        before, after = text[:b].strip("\n"), text[e + len(END):].strip("\n")
        rest = "\n\n".join(x for x in (before, after) if x.strip())
        text = (rest + "\n") if rest else ""


def merged_md(path, block):
    old = read(path) if os.path.exists(path) else ""
    rest, _ = strip_block(old, path)
    rest = rest.strip("\n")
    return block + ("\n" + rest + "\n" if rest else "")


def deny_rules():
    src = os.path.join(MASTER, "global", "claude-deny-rules.json")
    try:
        rules = json.loads(read(src))["permissions"]["deny"]
    except (ValueError, KeyError, TypeError) as e:
        raise Stop("the master file global/claude-deny-rules.json is not valid (%s)" % e)
    if not isinstance(rules, list) or not all(isinstance(r, str) for r in rules):
        raise Stop("the master file global/claude-deny-rules.json must hold a list of text rules")
    if len(set(rules)) != len(rules):
        raise Stop("global/claude-deny-rules.json lists a rule twice: %s" % ", ".join(sorted({r for r in rules if rules.count(r) > 1})))
    return rules


def merged_settings(path, remove=False):
    raw = read(path) if os.path.exists(path) else ""
    try:
        data = json.loads(raw) if raw.strip() else {}
    except ValueError as e:
        raise Stop("%s is not valid JSON (%s), so the blocking rules can't be merged into it. Repair or restore that "
                   "file first, then run this again." % (short(path), e))
    perms = data.get("permissions", {}) if isinstance(data, dict) else None
    if not isinstance(perms, dict) or not isinstance(perms.get("deny", []), list):
        raise Stop("%s doesn't have the usual layout (\"permissions\": {\"deny\": [...]}), so it was left alone. "
                   "Repair or restore that file first." % short(path))
    data["permissions"] = perms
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
    """(destination, function that returns the new content, kind)."""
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
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(path, dest)
    except OSError as e:
        raise Stop("could not back up %s (%s), so it was not changed" % (short(path), e.strerror or e))


def writable(path):
    """Stop early if a file we are about to change is locked or read-only (nothing is written by this test)."""
    if os.path.exists(path):
        try:
            with open(path, "a", encoding="utf-8"):
                pass
        except OSError as e:
            raise Stop("%s can't be written (%s). Close the program that has it open, then run this again."
                       % (short(path), e.strerror or e))


def write(path, text):
    """Write through a temporary file next to the target, then swap it in, then read it back."""
    tmp = path + ".collab-tmp"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except OSError as e:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
        raise Stop("could not write %s (%s)" % (short(path), e.strerror or e))
    with open(path, encoding="utf-8", newline="") as fh:
        if fh.read() != text:
            raise Stop("%s does not read back as written; restore it from the backup" % short(path))


def strip_date(text):
    return "\n".join(l for l in text.splitlines() if not l.startswith("Installed from `"))


def plan(profile, uninstall):
    """Work out every change before anything is written. Returns a list of dicts."""
    steps = []
    for path, make, kind in targets(profile):
        exists = os.path.exists(path)
        current = read(path) if exists else None
        step = {"path": path, "exists": exists, "kind": kind, "new": None, "note": None, "act": False}
        if uninstall:
            if not exists:
                step["note"] = "absent"
            elif kind == "block":
                new, found = strip_block(current, path)
                if not found:
                    step["note"] = "not ours"
                else:
                    step["act"], step["new"] = True, (new if new.strip() else None)  # only our block: delete the file
            elif kind == "settings":
                new = merged_settings(path, remove=True)
                step["act"], step["new"] = new != current, new
                if not step["act"]:
                    step["note"] = "clean"
            else:
                step["act"] = True
        else:
            new = make(path)
            if kind == "block" and current is not None:
                # compare ignoring the install date line, so --check doesn't report a same-version re-install as outdated
                same = strip_date(current) == strip_date(new)
            else:
                same = current == new
            step["new"], step["act"] = new, not same
            step["note"] = "up to date" if same else ("outdated" if exists else "missing")
        steps.append(step)
    return steps


def run(a):
    if not os.path.exists(os.path.join(MASTER, "global", "machine-profiles", a.profile + ".md")):
        raise Stop("no such profile: global/machine-profiles/%s.md" % a.profile)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    print("master folder: %s (v%s), profile: %s" % (MASTER_FWD, version(), a.profile))
    try:
        steps = plan(a.profile, a.uninstall)
    except Stop as e:
        raise Stop("%s Nothing was changed." % e)

    if a.uninstall:
        for s in steps:
            if not s["act"]:
                print("  %-11s %s%s" % (s["note"], short(s["path"]),
                                        " (no managed block; left alone)" if s["note"] == "not ours" else ""))
            elif a.dry_run:
                print("  would %s %s" % ("delete" if s["new"] is None else "clean ", short(s["path"])))
        if a.dry_run:
            return 0
    elif a.check or a.dry_run:
        for s in steps:
            print("  %-10s  %s" % (s["note"], short(s["path"])))
        return 0
    else:
        for s in steps:
            if not s["act"]:
                print("  unchanged   %s" % short(s["path"]))

    todo = [s for s in steps if s["act"]]
    try:
        for s in todo:
            writable(s["path"])
        for s in todo:
            backup(s["path"], stamp)
    except Stop as e:
        raise Stop("%s Nothing was changed." % e)
    done = []
    try:
        for s in todo:
            path = s["path"]
            if s["new"] is None:
                os.remove(path)
                if os.path.basename(path) == "SKILL.md" and not os.listdir(os.path.dirname(path)):
                    os.rmdir(os.path.dirname(path))
                word = "deleted"
            else:
                write(path, s["new"])
                word = "cleaned" if a.uninstall else ("updated  " if s["exists"] else "installed")
            done.append(path)
            print("  %s %s" % (word, short(path)))
    except (Stop, OSError) as e:
        left = [short(s["path"]) for s in todo if s["path"] not in done]
        raise Stop("%s\n  already changed: %s\n  NOT changed: %s\n  Backups of the changed files are in %s. Fix the "
                   "problem and run this again; it carries on where it stopped."
                   % (e, ", ".join(short(p) for p in done) or "none", ", ".join(left), short(os.path.join(BACKUP_ROOT, stamp))))
    has_backup = os.path.isdir(os.path.join(BACKUP_ROOT, stamp))
    print("done: %d file(s) changed%s" % (len(done), (", backups in " + short(os.path.join(BACKUP_ROOT, stamp))) if done and has_backup else ""))
    if done:
        print("Restart the Codex app and open a new Claude chat so they load the new global files.")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Install the collab system's global files for this user.")
    ap.add_argument("--profile", default="work-laptop-windows", help="machine profile name in global/machine-profiles/")
    ap.add_argument("--dry-run", action="store_true", help="show what would change; change nothing")
    ap.add_argument("--check", action="store_true", help="report install state; change nothing")
    ap.add_argument("--uninstall", action="store_true", help="remove what this script added")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        return run(a)
    except Stop as e:
        print("STOPPED: %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
