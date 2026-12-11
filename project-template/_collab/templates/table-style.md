# Table style for files the human reads

Every file in `deliverables/` (and `START_HERE.md`) that has a table uses this format. Never use native markdown `|` tables in those files.

1. Put **one** `<style>` block in the file, directly under its `# Title` line. Copy it unchanged from the fenced block below, without the fence lines. Don't add a second copy when you append.
2. Use the table skeleton below, with a blank line before and after it.
3. Inside cells, write HTML (`<b>bold</b>`, `<code>code</code>`, `<a href="x.md">link</a>`), and escape `&`, `<` and `>` as `&amp;`, `&lt;` and `&gt;`.
4. `<td class="null-cell">` (yellow) is **only** for cells that need the human's attention.
5. For an Excel copy: `python -B _collab/tools/md_to_xlsx.py deliverables/<file>.md`

## The style block

```html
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
```

## Table skeleton

```html
<div class="product-table-scroll">
<table class="product-table">
    <thead>
      <tr>
      <th>Column A</th>
      <th>Column B</th>
      </tr>
    </thead>
    <tbody>
    <tr>
      <td>value</td>
      <td class="null-cell">needs the human's attention</td>
    </tr>
    </tbody>
</table>
</div>
```
