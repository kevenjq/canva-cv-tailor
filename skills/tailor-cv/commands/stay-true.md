# Command: `stay-true [job link]` (better wording, same structure)

Refines the wording of the user's own CV and evens out its spacing, without changing its structure. The result is a new page; the base page is never edited. Paths are relative to the skill folder; workspace paths are relative to the workspace. The non-negotiables in `SKILL.md` and rule R11 apply.

## What stays and what may change (R11)

| Stays exactly | May change |
|---|---|
| Sections, their order and their headings | Wording of every sentence and bullet, within R1.3 (same meaning, stronger verbs, better keyword fit) |
| Entries (roles, projects, certificates, languages) and the number of bullets in each | Vertical spacing, evened out inside the margins |
| Every element (none added, none deleted), columns, fonts, sizes, colours | At the end only: overlap fixes and error fixes (typos, mixed date styles, broken link targets, layer reading order) |

FROZEN fields (R1.4) stay as they are. No new facts: a number goes into an existing bullet only if the user gives it (at most 3 questions, as in `commands/tailor.md` step 5).

## Steps

1. **Base page.** The template page (`template_page` in `cv-tailor.json`). Read its `design_content` and thumbnail (no transaction) and keep to what is there, even where it differs from these rules' defaults.
2. **Structure record.** If `canva-layout.md` has no "Structure" section, add it (format in `templates/canva-layout.template.md`): the exact heading texts in order, the optional sections (none for the user's own design), and the reference PDF. For the reference, export the template page (`export-design`, PDF, that page only), ask permission to download it, and save it with `scripts/fetch_export.py --job-dir 'jobs/template-reference'`. Run the checker on it with `--layout-only` and note any existing FAIL: only overlaps and errors may be fixed later.
   **Date style.** Dates are frozen, so G7 checks the page's own style. If the page uses `Month YYYY` or `MM/YYYY` throughout, save `checks.date_style` (`month-yyyy` or `mm/yyyy`) in `cv-tailor.json` after telling the user. If it uses another style, or mixes styles, report it and treat G7 as a manual check (one style, consistently) instead of a script pass.
3. **Job (optional).** With a job link, do `commands/tailor.md` steps 0–2 (intake, analysis, fit check): the wording then leans toward the posting's keywords, using only words the profile supports. Without one, the slug is `general-<YYYY-MM-DD>` and `jobs/<slug>/keywords.json` holds `{"must_have": [], "top": [], "gaps": []}`.
4. **Draft** → `jobs/<slug>/content.md`: for every text element of the base page, its current text and the new text, plus the traceability table (every line → profile ID). With a job, the summary may get an S3 company sentence only by rewording its existing last sentence (R3); without one, R3 tests 3–4 apply.
5. **Fit.** Estimate each new text against its box (characters per line from the layout budget). If a text gets longer than its box, shorten the wording first. If it still does not fit, stop and ask the user. Never cut an entry or bullet and never shrink text.
6. **Pre-build gates.** `jobs/<slug>/draft.txt`, checker: G1, G4 and G7 must pass. G2 is reported but only a warning in stay-true, because entries cannot change. Show the draft.
7. **Build** with the `canva-ops.md` "Procedure" (copy the template page to a new last page, approval, transaction on the new page only), with these limits: only `replace_text` / `find_and_replace_text` in the existing boxes, `position_element` for even spacing, no `add_text`, no `delete_element`. Then the end-only fixes, the layer step, the preview (G8) and approval (G9), commit.
8. **Export and gates.** Export the new page, download with permission, then run the checker with G10:
   `<python> -I scripts/check_cv.py 'jobs/<slug>/<File>.pdf' --settings 'cv-tailor.json' --keywords 'jobs/<slug>/keywords.json' --same-structure 'jobs/template-reference/<Reference>.pdf' --headings-from 'canva-layout.md' --entries`
   The headings are read from `canva-layout.md`: never type design text into the command (R0.6). G5, G6 and G10 must pass. A G10 FAIL means the structure changed: fix it with a new edit, preview and approval. A "not identifiable" WARN (for example bullets, whose markers Canva drops from the PDF text) means: compare that part by eye in the preview and say so in the reply.
9. **Close out.** Log the page in `applications.md` (for a general run: company "—", role "general refinement (stay-true)").

## Reply format

- One line: page N added, base page, PDF path.
- What changed: a short before → after list of the strongest rewordings, and the spacing change in one line.
- Gate table G1, G2 (warning only), G4–G10 with the script's evidence lines.
- Anything that did not fit and what the user decided.
