"""check_machine.py: READ-ONLY health check of this computer against its machine profile.

It changes nothing, downloads nothing and installs nothing. It only looks at files and folders that already exist,
and tries importing libraries that are already there. Run it with the approved Python, always with -B:

    python -B install/check_machine.py [--profile work-laptop-windows]

The agent then compares this report with global/machine-profiles/<profile>.md, explains any differences to the user
in plain words, and updates the profile and its "Last checked" date only with the user's OK (INSTALL.md section D).
"""
import argparse
import datetime
import importlib
import json
import os
import re
import shutil
import sys

MASTER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~")
LOCAL = os.environ.get("LOCALAPPDATA", "")
LIBS = ["numpy", "pandas", "PIL", "lxml", "docx", "pptx", "openpyxl", "xlsxwriter", "reportlab", "pypdf", "pdfplumber",
        "pdfminer", "pypdfium2", "dateutil", "sqlite3", "matplotlib", "scipy"]
TOOLS = ["git", "unzip", "md5sum", "antiword", "pdftotext", "sed", "awk", "diff"]


def line(ok, text):
    print("  [%s] %s" % ({True: "ok", False: "--", None: "??"}[ok], text))


def main():
    ap = argparse.ArgumentParser(description="Read-only check of this computer against its machine profile.")
    ap.add_argument("--profile", default="work-laptop-windows")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    today = datetime.date.today()
    print("Machine check, %s (read-only)" % today.isoformat())

    prof = os.path.join(MASTER, "global", "machine-profiles", a.profile + ".md")
    print("\nProfile: %s" % a.profile)
    if os.path.exists(prof):
        text = open(prof, encoding="utf-8").read()
        m = re.search(r"Last checked:\*\*\s*(\d{4}-\d{2}-\d{2}).*?Next check due:\*\*\s*(\d{4}-\d{2}-\d{2})", text)
        if m:
            due = datetime.date.fromisoformat(m.group(2))
            line(today < due, "last checked %s, next check due %s%s" % (m.group(1), m.group(2), "" if today < due else " (DUE NOW)"))
        else:
            line(None, "no 'Last checked / Next check due' line found")
    else:
        line(False, "profile file not found")

    print("\nPython (the one running this check)")
    line(True, "%s, version %s" % (sys.executable, sys.version.split()[0]))
    for lib in LIBS:
        try:
            mod = importlib.import_module(lib)
            line(True, "%s %s" % (lib, getattr(mod, "__version__", "")))
        except Exception as e:  # missing or broken: report only
            line(False, "%s not available (%s)" % (lib, type(e).__name__))
    # Everything else in this Python's library folder, so new bundled libraries are noticed too
    known = {l.lower() for l in LIBS}
    others = set()
    for p in sys.path:
        if p.lower().endswith("site-packages") and os.path.isdir(p):
            for n in os.listdir(p):
                base = n.split(".")[0].split("-")[0]
                if (n.endswith((".dist-info", ".egg-info", ".pth")) or n.startswith("_")
                        or n in ("__pycache__", "README.txt") or base.lower() in known):
                    continue
                others.add(base)
    line(None, "other libraries present: " + (", ".join(sorted(others, key=str.lower)) or "none"))

    print("\nPython named in the project template's permission list (project-template/.claude/settings.json)")
    try:
        allow = json.load(open(os.path.join(MASTER, "project-template", ".claude", "settings.json"), encoding="utf-8"))["permissions"]["allow"]
        named = [m.group(1) for m in (re.match(r"^Bash\((.+?python(?:\.exe)?) -B \*\)$", r) for r in allow) if m]
    except (OSError, ValueError, KeyError) as e:
        allow, named = [], []
        line(False, "could not read it (%s)" % type(e).__name__)
    if allow and not named:
        line(False, "no rule of the form Bash(<python> -B *): Claude would ask before every script")
    for n in named:
        full = os.path.expanduser(n)
        if not os.path.isfile(full):
            line(False, "%s does not exist on this computer: Claude's unattended turns would stop at a prompt" % n)
        else:
            try:
                same = os.path.samefile(full, sys.executable)
            except OSError:
                same = False
            line(True if same else None, "%s exists%s" % (n, "" if same else " (but it is not the Python running this check)"))

    print("\nCommand-line tools found on PATH")
    for t in TOOLS:
        p = shutil.which(t)
        line(bool(p), "%s%s" % (t, (": " + p) if p else " not found"))

    print("\nAI apps present (folders only)")
    checks = [
        ("Codex/ChatGPT app settings (~/.codex)", os.path.isdir(os.path.join(HOME, ".codex"))),
        ("Codex bundled runtimes (~/.cache/codex-runtimes)", os.path.isdir(os.path.join(HOME, ".cache", "codex-runtimes"))),
        ("Claude settings (~/.claude)", os.path.isdir(os.path.join(HOME, ".claude"))),
        ("Claude desktop app (%LOCALAPPDATA%/AnthropicClaude)", os.path.isdir(os.path.join(LOCAL, "AnthropicClaude"))),
    ]
    ext = os.path.join(HOME, ".vscode", "extensions")
    checks.append(("Claude VS Code extension", os.path.isdir(ext) and any(n.startswith("anthropic.claude-code") for n in os.listdir(ext))))
    for name, ok in checks:
        line(ok, name)

    print("\nClaude organisation policy (~/.claude/policy-limits.json)")
    pl = os.path.join(HOME, ".claude", "policy-limits.json")
    if os.path.exists(pl):
        try:
            r = json.load(open(pl, encoding="utf-8")).get("restrictions", {})
            off = sorted(k for k, v in r.items() if isinstance(v, dict) and v.get("allowed") is False)
            on = sorted(k for k, v in r.items() if isinstance(v, dict) and v.get("allowed") is True)
            line(None, "switched off: " + (", ".join(off) or "none"))
            if on:
                line(None, "switched on: " + ", ".join(on))
        except ValueError:
            line(None, "could not read it")
    else:
        line(None, "no policy file (no organisation limits recorded)")

    print("\nCollab system install state")
    ver = open(os.path.join(MASTER, "VERSION"), encoding="utf-8").read().strip()
    for f in (os.path.join(HOME, ".claude", "CLAUDE.md"), os.path.join(HOME, ".codex", "AGENTS.md")):
        if not os.path.exists(f):
            line(False, "%s: not installed" % f)
            continue
        m = re.search(r"BEGIN claude-chatgpt_collab v([\d.]+)", open(f, encoding="utf-8").read())
        if not m:
            line(False, "%s: not installed" % f)
        else:
            line(m.group(1) == ver, "%s: v%s installed, master is v%s" % (f, m.group(1), ver))
    for app in (".claude", ".codex"):
        if not os.path.isdir(os.path.join(HOME, app)):
            continue
        b = os.path.join(HOME, app, "skills", "new-collab-project", "project-template")
        ok = os.path.exists(os.path.join(b, "_collab", "STATUS.md"))
        line(ok, "%s: template bundled with the skill %s" % (b, "is present" if ok else
             "is MISSING (new projects would fall back to the master copy): run install.py"))

    print("\nTool review (TOOL_REVIEW.md: runs only when the human asks)")
    try:
        m = re.search(r"\*\*Last tool review:\*\*\s*(\d{4}-\d{2}-\d{2})", open(os.path.join(MASTER, "TOOL_REVIEW.md"), encoding="utf-8").read())
        if m:
            age = (today - datetime.date.fromisoformat(m.group(1))).days
            line(age <= 120, "last tool review %s%s" % (m.group(1), "" if age <= 120 else
                 " (over four months ago: mention that the human can say 'improve the tools from past projects')"))
        else:
            line(None, "no tool review yet: once a few projects are finished, the human can say 'improve the tools from past projects'")
    except OSError:
        line(None, "TOOL_REVIEW.md not found")

    print("\nSelf-test of the project tools (install/test_tools.py, in memory)")
    try:
        import contextlib
        import io
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import test_tools
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = test_tools.main([])
        out = buf.getvalue().splitlines()
        for l in out:
            if l.startswith(("FAIL", "SKIP", "        got:")):
                print("      " + l[:300])
        line(code == 0 and test_tools.RESULTS["SKIP"] == 0, next((l for l in reversed(out) if l.startswith("RESULT")), "no result line"))
    except BaseException as e:  # the self-test must never break the check itself
        line(False, "the self-test could not run (%s: %s)" % (type(e).__name__, e))
    print("\nNothing was changed.")


if __name__ == "__main__":
    main()
