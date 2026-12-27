# START HERE: how to run this project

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

Two AI assistants work on this project as a team. The **Worker** does the work, and the **Reviewer** checks it independently. Either app can play either role. You agree the task with them first. After that, they can take turns on their own and hand the work back to you only when it's ready for your review.

You don't need exact wording: say things in your own words. If you forget, type **Help** in either app.

## The phrases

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
      <td>It sets up the folder and interviews you about the task</td>
    </tr>
    <tr>
      <td><b>Please check the brief of this collab project</b></td>
      <td>The other app</td>
      <td>It checks the agreed task with fresh eyes and asks you about anything unclear</td>
    </tr>
    <tr>
      <td><b>Approved</b></td>
      <td>Either app</td>
      <td>Your go-ahead. The agents may not start without it. The app always replies with a short message: collab mode (both apps, auto-relay) is the default; type <b>start auto-relay</b> in the other app to switch on its side, or <b>worker only</b> to opt out.</td>
    </tr>
    <tr>
      <td><b>Worker only</b></td>
      <td>Either app</td>
      <td>Your opt-out from collab mode: the Worker does the whole job alone, without the Reviewer's check. Type <b>start auto-relay</b> later to switch back.</td>
    </tr>
    <tr>
      <td><b>Start auto-relay</b> / <b>Resume</b></td>
      <td><b>Both apps</b></td>
      <td>Each app switches on its own alarm and takes its turn when it's due</td>
    </tr>
    <tr>
      <td><b>Pause</b></td>
      <td>Either app</td>
      <td>Both alarms switch off (the other app's within about 10 minutes). Press an app's Stop button to halt it mid-task.</td>
    </tr>
    <tr>
      <td><b>Status</b> / <b>where are we?</b></td>
      <td>Either app</td>
      <td>A plain-language update. It changes nothing.</td>
    </tr>
    <tr>
      <td><b>Take your turn</b></td>
      <td>The app whose turn it is</td>
      <td>Manual mode: one turn at a time, without alarms</td>
    </tr>
    <tr>
      <td><b>Help</b></td>
      <td>Either app</td>
      <td>Lists these phrases</td>
    </tr>
    </tbody>
</table>
</div>

**Rule of thumb:** stopping needs one app; starting needs both.

## The steps

1. Put your source files in `inputs/`.
2. Open this folder in both apps:
   - **Claude:** in VS Code (File → Open Folder, then a new Claude chat), **or** in the Claude desktop app's **Code** tab with this folder selected. Use only one of the two per project.
   - **ChatGPT/Codex app:** a new chat, with this folder picked as the project.
3. Kick off in the Worker's app, then let the other app check the brief. The agents tell you exactly what to paste where.
4. Give your approval. The app replies with the work-mode message: collab mode is the default and its side is already on. Type **start auto-relay** in the other app, and you can leave (keep the laptop awake and both apps open). If you don't want the Reviewer, type **worker only** instead.
5. Come back when you like. The alarms switch off on their own when the work is ready, when something needs you, or after the maximum run time (6 hours by default). Open `deliverables/HUMAN_REVIEW.md`.
6. Give your decisions in either app, in your own words. When you've agreed the changes, type **resume** in both apps.

## What's in this folder

<div class="product-table-scroll">
<table class="product-table">
    <thead>
      <tr>
      <th>Folder or file</th>
      <th>For you?</th>
      </tr>
    </thead>
    <tbody>
    <tr>
      <td><code>inputs/</code></td>
      <td>Yes. Your source material goes here (the agents never change it).</td>
    </tr>
    <tr>
      <td><code>deliverables/</code></td>
      <td>Yes. The results appear here, in the formats you asked for (Word, PDF, PowerPoint, Excel…), plus a short <code>HUMAN_REVIEW.md</code> listing what needs your decision.</td>
    </tr>
    <tr>
      <td><code>_collab/</code></td>
      <td>No. This is the agents' paperwork (status board, their chat, work log, rules). You can read <code>_collab/STATUS.md</code> to see whose turn it is.</td>
    </tr>
    <tr>
      <td><code>AGENTS.md</code>, <code>CLAUDE.md</code>, <code>.claude/</code></td>
      <td>No. These are the agents' instructions.</td>
    </tr>
    </tbody>
</table>
</div>
