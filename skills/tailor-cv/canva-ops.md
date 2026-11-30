# Canva operations

Contents: settings used · tools · what editing can and cannot do · procedure: new company page · bringing a template into Canva · reusing elements

## Settings used

From the user's `cv-tailor.json`: `design_id`, `template_page`, `template_page_id`. From `canva-layout.md`: the element catalogue, layout budget, reuse map and layer reading order of the template page.

For the template commands (`commands/templates.md`) the design is `templates.<name>.design_id`, its template page is page 1 (`templates.<name>.page_id`), and the slot map is the template's `layout.md`. Everything else below is the same.

HARD: never edit, move or delete an existing page, older company CVs included. The template page is only copied, never edited. Users also edit pages themselves, so always re-read a page's saved content before relying on it.

## Tools (Canva connector)

The tools come from the Canva connector (`https://mcp.canva.com/mcp`). In Claude Code they may be deferred: load them by searching for `read-design edit-design merge-designs export-design`. Pass `user_intent` on every call.

| Tool | Use |
|---|---|
| read-design | `fields` design_content / thumbnails / page_metadata. `open_transaction: true` with `page_indices` also returns element `locator_id`s and a `transaction_id`. |
| edit-design | operations inside a transaction, then `finalize`: `keep_open`, `commit` (permanent), `cancel`. Commit and operations never go in the same call. |
| merge-designs | `modify_existing_design` with `insert_pages` (source design + page numbers) appends pages. It can also delete and move pages: never use those. |
| export-design | PDF export of selected pages. |
| resolve-shortlink | turns a `canva.com/d/…` link into a design id. |

Advise users not to "always allow" `merge-designs` or `edit-design`, so every page copy and commit is approved one by one. The approval request for a commit names the page number (N+1) it saves.

## What editing can and cannot do (verified)

- CAN: replace text (`replace_text`, `find_and_replace_text`), restyle text (size, weight, colour, alignment, line height, list level and marker), move and resize elements, delete elements, change layer order (`layer_element`), edit lines.
- CANNOT: change font family, set letter spacing, format part of a text box differently from the rest, or duplicate a page inside `edit-design`.
- Consequences:
  - `add_text` creates default-font text that will not match the CV. Prefer repurposing an existing box with the right font (`replace_text` + `format_text` + `position_element`). The reuse map in `canva-layout.md` lists spare boxes.
  - Boxes with mixed runs (bold employer + normal title, label + link) keep their run formatting and font only with `find_and_replace_text`; `replace_text` can switch the font variant. To change a link target, run `format_text` with only `link` afterwards (the visible link run keeps its colour and underline). Use `replace_text` on uniform boxes. After every batch, re-read and confirm formatting survived; repair with `format_text`.
  - Text boxes do not push neighbours. After changing text, read the box's new height and move everything below it.
  - Locator ids are per page and per transaction. After inserting a page, re-read it and map elements by content and position.
  - Transactions can expire within minutes ("transaction not found" on commit). Commit right after the user approves the preview. If the transaction is gone: re-open it, re-read the page and re-map element ids by content and position, re-apply the edits, compare the page's `design_content` text with the approved draft, show the new preview and ask again before committing page N+1.
  - Thumbnails of saved pages can be stale (`fallbackstale=T` in the URL). Trust `design_content`.
  - Canva writes PDF text in layer order, not visual order. Without the layer step below, simple ATS parsers read scrambled text.

## Procedure: new company page

All Canva tools number pages from 1. Below, **N** is the page count *before* the copy, so the new page is always **N+1**. Never pass a page number other than N+1 to an editing or export call.

1. Load the Canva tools. Read `page_metadata`, record N and the ordered list of page ids (the "before" list). Confirm the template page id is still at `template_page`; if it moved, find it by id and tell the user. Also read `design_content` of the template page and of page N and keep the text (the "before" text).
2. Create the page: `merge-designs` `modify_existing_design`, `design_id` from settings, `insert_pages` with `source` = the same design, `page_numbers: [template_page]`, no position (append). Show the user the exact operation and wait for approval. Afterwards read `page_metadata` again: the count must be N+1, the page at N+1 must be new (its id is not in the before list), and pages 1…N must have the same ids in the same order. Stop on anything unexpected.
3. Open a transaction on the new page only: `read-design` with `open_transaction: true`, `page_indices: [N+1]`, fields `design_content` and `thumbnails`. Confirm the returned page id is the new id from step 2; every `edit-design` call uses `page_index: N+1`.
4. Apply the edits top to bottom in batches (`keep_open`), using `canva-layout.md`. After each batch, check the returned state: new heights, no overlap, nothing below the bottom margin, no single-word last lines. Move lower blocks; delete leftover elements on the new page only.
5. Layer order (mandatory): `layer_element` with `position: front` on every text element in visual reading order (name, headline, contact, links, then each section top to bottom; in multi-column rows, left column first). No visual change.
6. G8 preview: take a thumbnail of the draft page and show it to the user (see `platforms.md` for how). Wait for an explicit yes (G9). On "no", edit again or `cancel`.
7. `finalize: commit` with no operations.
8. Export: `export-design` with `type: pdf`, `pages: [N+1]` (A4 or Letter as in the template).
9. Ask permission to download (filename, Canva as source), then run `<python> -I scripts/fetch_export.py --url '<export url>' --job-dir 'jobs/<slug>' --name '<File_Name>.pdf'` from the workspace root (R0.4, R0.6). It only accepts an https canva.com URL and safe names. If it cannot download (exit 4, e.g. no network in a sandbox), give the user the link and check the PDF they upload.
10. Run the checker on the PDF. Raw-stream heading order must PASS. Fix any FAIL with a new transaction, preview and approval, then re-export and re-run.
11. Read `page_metadata` once more and confirm pages 1…N still have the same ids in the same order as the before list, and that `design_content` of the template page and page N matches the before text. Any difference: stop and tell the user (they may also have edited a page themselves in the meantime). Log page N+1 in `applications.md`.

Never leave a transaction open: end every transaction with `commit` or `cancel`.

## Bringing a template into Canva (preview)

The connector cannot set fonts, so a template comes in as a file and becomes a **new design**. No existing design or page is touched. Canva may replace the PDF's fonts with similar ones and shift the layout slightly (Canva help: "Import and edit PDFs").

**Route A (works now): the user uploads the file.**
1. Give the user `templates/designs/<name>/template.pdf`: in Claude Code its path in this skill's folder, in Claude chat as a download.
2. Ask them to import it in Canva (Create a design, then Import file; menus can move) and paste the new design's link. Resolve short links with `resolve-shortlink`.

**Route B (only once the repository is public): import by URL.** `import-design-from-url` with `https://raw.githubusercontent.com/kevenjq/canva-cv-tailor/v<version>/skills/tailor-cv/templates/designs/<name>/template.pdf` (`<version>` = this skill's version). Show the exact call and wait for approval. If it fails, use Route A.

**Then, for both routes:**
1. `read-design` with `page_metadata` and `design_content` (no transaction). Expect one page. Every placeholder in the template's `layout.md` must be found in the text (compare with all whitespace removed, since Canva may split lines into separate boxes). If the page came in as an image (no text) or placeholders are missing, stop: tell the user the import did not work and record nothing.
2. Export page 1 as PDF, download it with permission (`scripts/fetch_export.py --job-dir 'jobs/template-reference' --name '<Name>_Template.pdf'`) and run the checker with `--settings 'templates/designs/<name>/settings.json' --layout-only`. Tell the user which fonts Canva used. This export is the G10 reference for CVs in this template.
3. Save in `cv-tailor.json`: `templates.<name>` = `{"design_id", "page_id", "version", "route", "reference_pdf"}`.

Page 1 of the template design is the template page: only copied, never edited.

## Reusing elements (when a CV needs more blocks than the template has)

No duplicate-element tool exists, so extra blocks come from spare elements of the same font: an unused date box becomes a role date, a removed sidebar list becomes a bullet list, an unneeded meta line becomes a role line. Restyle with `format_text`, move with `position_element`, and record what was reused in `canva-layout.md` so the next CV can repeat it. A worked example: https://github.com/kevenjq/canva-cv-tailor/blob/main/docs/worked-example-layout.md
