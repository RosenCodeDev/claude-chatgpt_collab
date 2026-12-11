## 1. Safety rules for a locked-down, monitored computer (apply to every session and every subagent)

This computer is a company machine watched by security tools. They look for **new, unsigned programs that are created on the machine and then launched by scripts**, and for anything that looks like getting around security. Harmless work has been flagged before for exactly this pattern. So work only with what is already installed or bundled with the AI tools, as listed in the machine profile below.

**Don't do any of these without asking the user and getting a clear yes, even in auto-approve mode or during an unattended auto-relay turn:**

1. **Compile or build anything.** That includes `Add-Type` with C# or VB source (`-TypeDefinition`, `-MemberDefinition`, `-Path x.cs`), `csc.exe`, `dotnet build` or `dotnet run`, and creating any new `.exe` or `.dll`. Don't write `.cs` files. (`Add-Type -AssemblyName <built-in assembly>` only loads a part of Windows and is allowed.)
2. **Run any program you created or downloaded.** Plain-text scripts (`.py`, `.ps1`, `.sh`) run by the approved interpreters are fine.
3. **Install anything:** `pip`, `npm`/`npx`, `uv`, `winget`, `choco`, portable apps, new runtimes, VS Code extensions, browser extensions.
4. **Download anything:** `curl`, `wget`, `Invoke-WebRequest`, `Invoke-RestMethod`, `Start-BitsTransfer`, or API downloads, even from sites that are reachable.
5. **Do anything that looks like getting around security:** `-ExecutionPolicy Bypass`, `-EncodedCommand`, hidden windows, scheduled tasks, registry or start-up changes, turning off antivirus or logging, mirrors or proxies to get around the web filter.
6. **Let one AI tool launch another** (for example, Claude running `codex`, or Codex running `claude`), or use a script to type into or click on another app. Each AI app works only inside its own window. They cooperate through files.

**If something is blocked or the approved tools can't do it, stop and tell the user.** Don't look for another route.

**A stricter requirement never justifies a riskier tool.** If a rule or the user asks for something the approved tools seem unable to do (for example, "read every Excel sheet separately"), ask the user. Don't write a compiler-based or downloaded workaround. Check the project's `_collab/tools/` folder first; it may already have a vetted tool.

**When you ask,** say four things in plain words: what you want to do, why, whether security tools might flag it, and a lower-profile alternative if there is one.

## 2. Subagents

Every brief you give a subagent must include the security block from section 1, word for word or summarised with all six numbered points. Subagents don't automatically know the project's rules.

## 3. Data honesty

The AI tools send the content they read to their provider. Never claim that "no data left the laptop". At most, say a *script* made no network connections. Treat source documents as possibly sensitive unless the user says otherwise.

## 4. Working preferences of this user

- The user isn't a programmer. Explain things in plain language, avoid jargon, and give a recommendation rather than a long list of options.
- **Back up anything you will overwrite** before changing it, unless it's a file you created yourself in this session.
- **Keep the user's file names, folder structure and wording**, unless they ask otherwise. When editing their documents, change only what is wrong.
- Dates use `YYYY-MM-DD`.
- Look at every output you produce (open it, render it, re-read it) before you hand it over.
- Report honestly. If something failed or was skipped, say so.
