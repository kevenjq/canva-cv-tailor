# Commands: `harvard [job link]`, `germany [job link]`, `stay-true harvard|germany [job link]` (preview)

Builds a CV in one of the skill's own templates instead of the user's design. Paths are relative to the skill folder; workspace paths are relative to the workspace. The non-negotiables in `SKILL.md` apply.

Say once, at the start: these templates are a **preview**: the import into Canva has not yet been verified end to end. "Harvard-style" is not affiliated with Harvard.

| Template | Files |
|---|---|
| `harvard` (Harvard-style, one column, serif) | `templates/designs/harvard/` |
| `germany` (modern German, tabellarisch, sans-serif) | `templates/designs/germany/` |

Each folder holds `template.pdf` (what the user imports), `layout.md` (every slot and its exact placeholder text), `rules.md` (overrides of R3, R6, R7 and R10) and `settings.json` (checker settings, headings, optional sections and slots). Read all four before drafting.

## 1. The template in the user's Canva

Use `templates.<name>` in `cv-tailor.json` if present: read that design's `page_metadata` and check that page 1 still has the saved page id; if not, stop and ask. Otherwise bring it in with `canva-ops.md` "Bringing a template into Canva", which creates a new design and never touches an existing one. A template import that fails its checks is not repaired with a fixed copy (as onboarding does for a user's own page): stop and tell the user.

## 2. Content

- **`harvard` / `germany`:** with a job link, `commands/tailor.md` steps 0–6, with the template's `rules.md` and slot counts. Without one, slug `general-<YYYY-MM-DD>`, R2 against the target role in `profile.md`, and empty keywords as in `commands/stay-true.md` step 3.
- **`stay-true harvard|germany`:** the content of the user's template page (`template_page`), entry for entry and bullet for bullet, reworded only (R11) and moved into the template's sections. Content with no matching section, or more entries than the template has slots, is listed in chat for the user to decide; nothing is dropped silently.
- Every draft keeps the traceability table (every line → profile ID). Optional sections and slots that stay empty are marked "delete".

## 3. Build

`canva-ops.md` "Procedure" with the design set to `templates.<name>.design_id` and the template page set to page 1 of that design: copy page 1 to a new last page (approval), then in a transaction on the new page only:
- replace each placeholder found by its exact text in `layout.md` (`find_and_replace_text` for boxes with mixed runs);
- delete the slots and sections marked "delete" (on the new page only), then move lower blocks up so the gaps stay even;
- layer order, preview (G8), approval (G9), commit.

## 4. Gates

Export the new page, download with permission, and run the checker with the template's settings and the user's contact rules:

`<python> -I scripts/check_cv.py 'jobs/<slug>/<File>.pdf' --settings 'templates/designs/<name>/settings.json' --cv-language '<the CV's language: en or de>' --phone '<user's phone setting>' --links '<user's links setting>' --keywords 'jobs/<slug>/keywords.json' --same-structure 'jobs/template-reference/<Name>_Template.pdf' --headings-from 'templates/designs/<name>/settings.json'`

`--headings-from` reads the template's headings and optional sections; with `--cv-language en` it also accepts the English heading names from `template.english`. G1, G2 (a warning only for `stay-true`), G4–G7 and G10 must pass. G3 applies only where the template has a summary (Profil in `germany`).

## 5. Close out

Log the page in `applications.md` with the template name in the Design column. The template design's page 1 stays untouched.
