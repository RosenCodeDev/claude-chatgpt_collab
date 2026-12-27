# Claude + ChatGPT collab system: how it works

<style>
.product-table-scroll {
  width: 100%;
  max-width: 100%;
  overflow-x: auto;
  border: 0;
  box-shadow: none;
  background: transparent;
  scrollbar-width: thin;
}

.product-table {
  width: max-content;
  min-width: 100%;
  table-layout: auto;
  border: 0 !important;
  border-collapse: collapse;
  border-spacing: 0;
  box-shadow: none !important;
  background: transparent !important;
  font-family: ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  font-size: 14px;
  line-height: 1.5;
  color: #202123;
}

.product-table tr {
  background: transparent !important;
}

.product-table th,
.product-table td {
  padding: 12px;
  text-align: left;
  vertical-align: top;
  white-space: nowrap;
  width: auto;
  min-width: max-content;
  max-width: none;
  overflow: visible;
  text-overflow: clip;
  border: 0 !important;
  border-bottom: 1px solid #e5e7eb !important;
  background: transparent !important;
  box-shadow: none !important;
}

.product-table thead,
.product-table thead tr,
.product-table th {
  border-top: 0 !important;
  background: transparent !important;
  background-color: transparent !important;
}

.product-table th {
  font-weight: 600;
  color: #111827;
  border-bottom: 2px solid #000000 !important;
}

.product-table tbody tr:last-child td {
  border-bottom: 1px solid #d1d5db !important;
}

.product-table tbody tr:hover td {
  background: #f9fafb !important;
}


.product-table td.null-cell {
  background-color: #fffee0 !important;
  color: inherit !important;
  font: inherit !important;
  text-shadow: none !important;
  opacity: 1 !important;
  filter: none !important;
  mix-blend-mode: normal !important;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.product-table tbody tr:hover td:not(.null-cell) {
  background: #f9fafb !important;
}

.product-table tbody tr:hover td.null-cell {
  background-color: #fffee0 !important;
}</style>

A reusable starting point for any project where **two AI assistants work as a team**. One is the **Worker**, which does the work. The other is the **Reviewer**, which checks it independently and never changes it. Either Claude (in VS Code) or ChatGPT/Codex (desktop app) can play either role. Each one sends out its own helper agents and checks their work before passing it on. You agree the task with them at the start. After that, they can take turns on their own and hand the work back only when it's ready for your review.

> **This folder is the master copy** (folder name: `Collab System MASTER - do not work in or delete`). Don't work in it, and don't delete it. Projects live in their own folders. You need this folder only to change or update the system. New projects are set up without it, from a copy bundled with the installed settings. Its backup is the GitHub repo.

Everything is built to stay inside the safety rules of a locked-down, monitored work laptop. Nothing is installed, downloaded or compiled, and neither AI app ever launches or controls the other. They cooperate only through shared files.

---

## 1. How it's organised

<div class="product-table-scroll">
<table class="product-table">
    <thead>
      <tr>
      <th>Layer</th>
      <th>Like…</th>
      <th>What it holds</th>
      <th>Set up</th>
      </tr>
    </thead>
    <tbody>
    <tr>
      <td><b>Global settings</b></td>
      <td>A staff handbook every employee knows</td>
      <td>The laptop safety rules, your working preferences, and how to recognise the collab phrases. Every Claude and ChatGPT chat on this laptop reads them automatically, even outside a project.</td>
      <td>Once per computer (already done here)</td>
    </tr>
    <tr>
      <td><b>Project template</b></td>
      <td>A blank project binder with forms</td>
      <td>The status board (whose turn it is), the agents' chat page, the work log, the rulebooks and the vetted tools</td>
      <td>Copied into each new project for you</td>
    </tr>
    <tr>
      <td><b>Project brief</b></td>
      <td>The job sheet</td>
      <td>This project's goal, inputs, deliverables, the tests for "done", and limits</td>
      <td>Agreed with you at kickoff</td>
    </tr>
    </tbody>
</table>
</div>

**For a new project, you never copy anything by hand.** Make an empty folder anywhere, open it, and say "set up this folder as a collab project". The blank binder comes from a copy kept with the installed settings, so this works even if you've deleted every old project.

## 2. A project from start to finish

<div class="product-table-scroll">
<table class="product-table">
    <thead>
      <tr>
      <th>#</th>
      <th>Phase</th>
      <th>What you do</th>
      <th>What the agents do</th>
    </tr>
    </thead>
    <tbody>
    <tr>
      <td>1</td>
      <td>Prepare</td>
      <td>Make a folder. Open it in Claude, either VS Code (File → Open Folder, then a new Claude chat) or the Claude desktop app's <b>Code</b> tab (only one of the two per project). Also open it in the ChatGPT app (a new chat with this folder as the project).</td>
      <td>—</td>
    </tr>
    <tr>
      <td>2</td>
      <td>Kickoff</td>
      <td>In the app you want as <b>Worker</b>, say <b>"set up this folder as a collab project"</b>. Answer its questions.</td>
      <td>Sets up the folder and interviews you: goal, inputs, deliverables <b>in whatever format you want</b> (Word, PDF, PowerPoint, Excel, markdown…), tests for "done", decisions reserved for you, roles, limits. It tells you straight away if a format can't be made safely on this laptop. Writes the brief and shows you a summary.</td>
    </tr>
    <tr>
      <td>3</td>
      <td>Brief check</td>
      <td>Paste the sentence the agent gives you into the <b>other</b> app. Answer any questions there.</td>
      <td>The other app checks the brief with fresh eyes, so that every test for "done" can actually be checked.</td>
    </tr>
    <tr>
      <td>4</td>
      <td>Approval</td>
      <td>Say <b>"approved"</b>. The app always answers with the work-mode message, and its own alarm is already on. Then type <b>"start auto-relay"</b> in the other app and leave (keep the laptop awake and both apps open). Or type <b>"worker only"</b> if you don't want the Reviewer.</td>
      <td>Records your approval and the work mode on the status board. Collab mode (auto-relay) is the default. A script check stops the work if the message wasn't shown.</td>
    </tr>
    <tr>
      <td>5</td>
      <td>Agentic work</td>
      <td>Nothing. Check in with <b>"status"</b> if you like.</td>
      <td>They take turns. The Worker writes a "method sheet" (the rules of the game), sends helpers in parallel (sized by how much each must read and produce, with a second pass for anything a helper couldn't finish), checks their output, and has separate checkers redo samples blind. Scripts check that no item was skipped or duplicated. The Reviewer runs its own independent blind checks and raises issues. For big repetitive jobs, a small pilot is checked in full first, and the rest starts only once its fixes are confirmed. This repeats until the Reviewer signs off.</td>
    </tr>
    <tr>
      <td>6</td>
      <td>Your review</td>
      <td>Open <code>deliverables/HUMAN_REVIEW.md</code>. Discuss and decide in either app, in your own words.</td>
      <td>Both alarms switch off by themselves. The summary lists what needs your decision, how often each confidence level turned out wrong when re-checked, and the "medium" items worth a skim.</td>
    </tr>
    <tr>
      <td>7</td>
      <td>Changes</td>
      <td>When you've agreed the changes, type <b>"resume"</b> in both apps.</td>
      <td>The Worker applies your decisions, and the Reviewer does a final check.</td>
    </tr>
    </tbody>
</table>
</div>

During phases 1–4 you're the bridge between the two apps, on purpose: that's where your judgment matters. From phase 5 on, they relay by themselves.

## 3. The phrases (meaning matters, not exact words)

<div class="product-table-scroll">
<table class="product-table">
    <thead>
      <tr>
      <th>Say something like…</th>
      <th>Where</th>
      <th>What happens</th>
      </tr>
    </thead>
    <tbody>
    <tr>
      <td><b>Set up this folder as a collab project</b></td>
      <td>The app you want as Worker</td>
      <td>Sets up the folder and starts the kickoff interview</td>
    </tr>
    <tr>
      <td><b>Approved</b></td>
      <td>Either app</td>
      <td>Your go-ahead. Without it, the relay can't start. The answer is always the work-mode message (collab is the default).</td>
    </tr>
    <tr>
      <td><b>Worker only</b></td>
      <td>Either app</td>
      <td>Opt out of collab mode: the Worker does the whole job alone, without the Reviewer's check</td>
    </tr>
    <tr>
      <td><b>Start auto-relay</b> / <b>Resume</b></td>
      <td><b>Both apps</b></td>
      <td>Each app switches on its own alarm (ChatGPT asks you to approve it)</td>
    </tr>
    <tr>
      <td><b>Pause</b></td>
      <td>Either app</td>
      <td>Stops the relay; the other app notices within about 10 minutes. To halt an app mid-task, press its <b>Stop</b> button first.</td>
    </tr>
    <tr>
      <td><b>Status</b> / <b>where are we?</b></td>
      <td>Either app</td>
      <td>A plain update: whose turn it is, progress, open issues, whether the relay is on. It changes nothing.</td>
    </tr>
    <tr>
      <td><b>Take your turn</b></td>
      <td>The app whose turn it is</td>
      <td>Manual mode, if you'd rather not use alarms</td>
    </tr>
    <tr>
      <td><b>Help</b></td>
      <td>Either app</td>
      <td>Lists the phrases</td>
    </tr>
    <tr>
      <td><b>Install this system on this computer</b> / <b>update my installed settings</b></td>
      <td>Either app, with this folder open</td>
      <td>Installs or refreshes the global settings (see §7)</td>
    </tr>
    <tr>
      <td><b>Improve the tools from past projects</b></td>
      <td>Either app, with this folder open</td>
      <td>The agent reads the script records of your finished projects, works out whether anything they needed deserves a permanent, tested tool, and proposes it in plain words. Nothing is added without your yes and a passing self-test. It only happens when you ask.</td>
    </tr>
    </tbody>
</table>
</div>

**Rule of thumb: stopping needs one app; starting needs both.** Each app may switch on only its own alarm.

## 4. Auto-relay: what happens while you're away

- **The alarm:** every 10 minutes each app wakes itself and looks at the status board. If it's not its turn, it goes straight back to sleep, which costs very little. If it is its turn, it does the full turn and then flips the board.
  - Claude uses its built-in session loop.
  - ChatGPT uses a "heartbeat" automation on that chat.
- **The alarms switch themselves off:**
  - when the work is ready for your review;
  - when something needs your decision (a disagreement they can't settle after 3 tries, issues still open after 3 fix rounds on one checkpoint, or a safety question);
  - when the maximum run time is reached (6 hours by default).
  So if the work takes 1 hour and you sleep for 8, nothing runs for the other 7.
- **If the other app seems stuck** (it may be waiting for you to click "allow"), the healthy app doesn't switch off. It slows down to one check an hour and writes a note in `_collab/RELAY_NOTES.md`. When you approve the waiting prompt, the relay carries on by itself.
- **Permission prompts stay on.** If an agent needs your OK while you're away, it simply waits. That's deliberate: the system never works around a safety check to keep going.
- **To change direction mid-way:** say **pause**, explain what you want, and when you're aligned say **resume** in both apps.

## 5. Swapping roles

The roles are job descriptions in the files, not built into either app. The status board has a who's-who line, such as "Worker = Claude Code · Reviewer = Codex". Each app reads it to know which rulebook to follow. To swap, say at kickoff "this time ChatGPT is the Worker".

## 6. What the agents will never do without your clear yes

Compile or build programs · run programs they created or downloaded · install anything · download anything · do anything that looks like getting around security (bypass flags, scheduled tasks, registry changes, proxies) · let one AI app launch or control the other.

**Web research is allowed on this laptop** (your decision, 2026-12-13), but only through each app's own built-in web search and page reading, without saving any files. In a collab project, it's used only when the brief says so, with exact citations. Confidential names stay out of search queries unless you allow them.

**Writing small scripts is allowed, and normal.** For calculations, data work and building files, the agents write plain-text Python scripts and run them with the Python that's already on the laptop. Each script is tested on a small example with a known answer and recorded in the project. The Reviewer never checks the Worker's numbers with the Worker's own script. If a job needs a program or library that isn't on the laptop, they ask you; they never install it.

**What they can't see.** Nothing on this laptop can draw a slide or a Word page as a picture, so the agents measure the layout of decks and documents by script. That catches most problems, not all: page through a finished deck or document yourself before you send it. The review summary reminds you.

**What they couldn't finish.** A helper can run out of web searches or reading room. It then says "not finished", never "nothing found", and a script makes sure that can't slip through as an answer. Unfinished parts get a second, narrower pass. What still can't be covered is listed in the review summary as "not fully searched", for you to accept or send back.

If something is blocked, they stop and tell you, rather than look for another route. These rules live in the global settings, so they apply to every chat on this laptop. They're also backed by blocking rules in both apps' settings.

## 7. Installing on this computer or another one

- **This laptop:** already installed. After anything in `global/`, `skills/` or `project-template/` changes, open this folder in either app and say **"update my installed settings"**. That also refreshes the copy of the blank binder that new projects come from.
- **Another computer:** get this folder onto it (for example from the GitHub repo with Code → Download ZIP, if the new employer allows that), and name it `Collab System MASTER - do not work in or delete`. Open it in Claude or ChatGPT, and say **"install this system on this computer"**. The agent follows <code>INSTALL.md</code>:
  1. It looks around without changing anything.
  2. It asks you about the new company's rules.
  3. It writes a new machine profile and installs.
  If the new place has only one of the two AIs, or one without an alarm feature, the system still works; that side runs in manual mode.
- **Monthly check:** computers change (app updates, new company permissions). So once a month, an agent will offer, in one line, a quick read-only check of this computer's notes. Say yes, and it shows you what changed and updates the notes only with your OK. Say "not now", and it asks again in a later conversation. You can also ask any time: "check this computer".
- **To remove it:** say "uninstall the collab system". Everything it changed was backed up first.

## 8. What's in this folder

<div class="product-table-scroll">
<table class="product-table">
    <thead>
      <tr>
      <th>Path</th>
      <th>What it is</th>
      </tr>
    </thead>
    <tbody>
    <tr>
      <td><code>README.md</code></td>
      <td>This guide</td>
    </tr>
    <tr>
      <td><code>AGENTS.md</code>, <code>CLAUDE.md</code></td>
      <td>Instructions the AI apps read automatically when this folder is opened. They explain what this folder is and how to tell whether the system is installed on the computer.</td>
    </tr>
    <tr>
      <td><code>project-template/</code></td>
      <td>The blank project binder. The installer copies it into the installed skill, and each new project is copied from there.</td>
    </tr>
    <tr>
      <td><code>global/</code></td>
      <td>Master copies of the global settings: <code>core-rules.md</code> (any locked-down computer), <code>machine-profiles/</code> (one per computer), <code>collab-system.md</code> (the phrases), and the blocking rules for each app</td>
    </tr>
    <tr>
      <td><code>skills/new-collab-project/</code></td>
      <td>The "set up this folder" instructions, installed into both apps</td>
    </tr>
    <tr>
      <td><code>install/install.py</code>, <code>install/check_machine.py</code>, <code>install/test_tools.py</code>, <code>INSTALL.md</code></td>
      <td>The installer, the read-only monthly check, the self-test of the project tools, and the instructions the agent follows</td>
    </tr>
    <tr>
      <td><code>TOOL_REVIEW.md</code></td>
      <td>How something your past projects needed becomes a permanent, tested tool. Runs only when you ask ("improve the tools from past projects").</td>
    </tr>
    <tr>
      <td><code>DESIGN_NOTES.md</code></td>
      <td>Why it's built this way, and the options that were rejected for safety reasons</td>
    </tr>
    <tr>
      <td><code>VERSION</code>, <code>CHANGELOG.md</code></td>
      <td>The version number and the history of changes</td>
    </tr>
    </tbody>
</table>
</div>

**Keep this folder, under this name.** New projects no longer need it, but changing, updating or checking the system does. If you move or rename it, open it in its new place and say "update my installed settings". If it's ever lost, download it again from GitHub (Code → Download ZIP), unzip it, give it the name above, and say the same.
