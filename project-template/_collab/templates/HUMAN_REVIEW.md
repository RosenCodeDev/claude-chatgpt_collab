# Human review: <project name>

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

> **Prepared by:** Worker (<Tool>), checked by Reviewer (<Tool>), YYYY-MM-DD. Review rounds: <n>. Status: FINAL SIGN-OFF.
> *(Worker-only mode: write instead "Prepared by: Worker (<Tool>), YYYY-MM-DD. **Not checked by a Reviewer:** you chose worker only on <date>. The error rates below are the Worker's own blind checks.")*

## In one minute

<Three to five plain-language sentences: what was produced, where it is, and how it was checked (independent blind checks by both roles).>

## What needs your decision

<div class="product-table-scroll">
<table class="product-table">
    <thead>
      <tr>
      <th>#</th>
      <th>Item</th>
      <th>Why it needs you</th>
      <th>Worker's view</th>
      <th>Reviewer's view</th>
      <th>Your decision</th>
      </tr>
    </thead>
    <tbody>
    <tr>
      <td>1</td>
      <td class="null-cell">&lt;item&gt;</td>
      <td>&lt;Low confidence | Escalated | Reserved for the human&gt;</td>
      <td>&lt;short&gt;</td>
      <td>&lt;short&gt;</td>
      <td></td>
    </tr>
    </tbody>
</table>
</div>

## How reliable is the rest? (measured, not guessed)

Both sides re-did a share of the items blind. This shows how often the original answer turned out to be wrong, before fixes. It uses the Reviewer's random samples from the first review of each checkpoint, added up; later re-checks of fixes aren't counted.

<div class="product-table-scroll">
<table class="product-table">
    <thead>
      <tr>
      <th>Confidence</th>
      <th>Items</th>
      <th>Checked blind by the Reviewer</th>
      <th>Found wrong (then fixed)</th>
      <th>What it means for you</th>
      </tr>
    </thead>
    <tbody>
    <tr>
      <td>High</td>
      <td>&lt;n&gt;</td>
      <td>&lt;n&gt;</td>
      <td>&lt;n (x%)&gt;</td>
      <td>&lt;for example: "about 1 in 20 unchecked High items may still be wrong"&gt;</td>
    </tr>
    <tr>
      <td>Medium</td>
      <td>&lt;n&gt;</td>
      <td>all</td>
      <td>&lt;n (x%)&gt;</td>
      <td>Worth a skim (list below)</td>
    </tr>
    <tr>
      <td>Low</td>
      <td>&lt;n&gt;</td>
      <td>all</td>
      <td>&lt;n&gt;</td>
      <td>Listed above for your decision</td>
    </tr>
    </tbody>
</table>
</div>

## Medium items (worth a skim)

<One line each: item, the answer, the credible alternative. If there are more than about 30, give the count here and point to the full list, for example the Medium rows in the deliverable.>

## Suggestions the Worker declined, and sources that couldn't be checked

<One line each, with the reason. "None" if there are none.>

## Not fully searched

<Leave this section out if there are none. Otherwise: how many results the agents could not finish looking into (the count that `items_tool.py check` prints), what stopped them (a search limit, a blocked site, an unreadable file), and where they are in the deliverable. These are not "nothing found": nobody finished looking. One line each, or the count and a pointer if there are more than about 30. Ask the human to choose: accept them as unknown, or ask for another pass.>

## Please look at these files yourself

<One line per Word, PowerPoint or Excel deliverable. The agents can't see a finished page on this computer: the layout was measured by script (text that doesn't fit, things off the slide or overlapping, numbers too wide for their column), not seen. Say what the layout check found and what was left as it is. Ask the human to page through each file once. Leave this section out if every deliverable is markdown, CSV or text. For a PDF, say that both roles looked at a picture of every page.>

## Acceptance criteria: results

<div class="product-table-scroll">
<table class="product-table">
    <thead>
      <tr>
      <th>#</th>
      <th>Criterion (from the brief)</th>
      <th>Result</th>
      <th>Evidence</th>
      </tr>
    </thead>
    <tbody>
    <tr>
      <td>1</td>
      <td>&lt;criterion&gt;</td>
      <td>&lt;Met | Not met | Partly&gt;</td>
      <td>&lt;where it was checked&gt;</td>
    </tr>
    </tbody>
</table>
</div>

## How to give your decisions

Write them in the **Your decision** column above, or just tell either app in your own words. The agent records them, the Worker applies them, and the Reviewer does a final check.
