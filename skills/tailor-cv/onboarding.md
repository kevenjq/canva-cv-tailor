# Onboarding: first run for a new user

Goal: a private CV workspace with three files, built from the user's own CV and answers, without changing any existing Canva page.

- `cv-tailor.json`: settings (from `templates/cv-tailor.json`)
- `profile.md`: facts with status marks (from `templates/profile.template.md`)
- `canva-layout.md`: map of the template page (from `templates/canva-layout.template.md`)

Also create an empty `applications.md` (from `templates/applications.template.md`) and a `jobs/` folder. In Claude chat these files cannot be saved between chats: give them to the user as downloads and ask them to add them to a Claude Project (see `platforms.md`).

Tell the user up front: nothing in their Canva design is changed during onboarding unless they approve a page copy in step 3. Skip any question the user already answered (for example a design link in their first message).

## 1. Canva connection

Check that the Canva tools are available. If not, stop and explain: Claude chat → Customize → Connectors → Canva → Connect; Claude Code → the same connector is used when signed in with a Claude account. Canva Free works.

Without Canva the user can still use text-only mode (steps 0–6 in `commands/tailor.md`). Ask whether they want that instead.

## 2. Pick the design and page

0. Ask where to start: **their own Canva CV design** (default), or one of the skill's templates, **Harvard-style** or **modern German** (preview; see `commands/templates.md`). For a template, bring it into Canva as in `canva-ops.md` "Bringing a template into Canva", then use that new design and its page 1 below. For the German template, ask once which optional details they want (photo frame, date of birth, nationality, place and date line), saying that a photo is common in Germany but not required and anonymised hiring advises leaving it out.
1. Ask for the link to the Canva design that holds their CV. Resolve short links with `resolve-shortlink`.
2. `read-design` with `page_metadata` and `thumbnails` (no transaction). Show the page thumbnails and ask which page is their best, most current CV. That page is the **template candidate**.

## 3. Audit the template candidate (read-only)

1. Export only that page as PDF (`export-design`, `pages: [p]`) and, with permission, download it with `scripts/fetch_export.py --job-dir 'jobs/template-reference'`. Keep it: it is the reference for gate G10 (`stay-true`). If the template page changes later (a fixed copy in step 4, or a re-map), export the new template page to the same folder.
2. Run `check_cv.py <pdf> --layout-only --phone optional` (contact choices are settled in step 6) and also `--dump-text`.
3. If layout checks pass (one page, text ≥ 9 pt, margins, no overlaps, raw-stream heading order), the page becomes the template as it is. It is never edited.
4. If they fail, explain each failure in plain words and offer: append a copy of the page as a new last page (show the exact `merge-designs insert_pages` operation, wait for approval), fix the copy in a transaction (larger text, cut content, layer order; preview; approval; commit), and use the copy as the template. The original page is never touched.
5. Typical blockers that need the user to simplify the page in Canva first: text inside images, contact details as icons only, grouped or locked elements that cannot be read, tables.

## 4. Catalogue the template page → `canva-layout.md`

Read the page's `design_content` and thumbnail (no transaction: onboarding never opens an edit transaction on an existing page). Element positions and locator ids are read later, from the new page's own transaction at the first CV build (`canva-ops.md` step 3), and added to `canva-layout.md` then.

1. Sort all text elements by top, then left.
2. Name: the largest text near the top. Contact: lines with an email, phone, city or URL.
3. Headings: short lines that match the checker's heading synonyms (summary/profile, skills, work experience/employment history, projects, education, certifications/licences, languages, …). Sections are the vertical bands between headings; columns come from separate x ranges. Write the exact heading texts, in order, into the "Structure" section of `canva-layout.md`, with the reference PDF path from step 3.
4. Inside each section, label elements: entry title (first bold line), dates (month/year, Present), meta line, bullet list (list marker), paragraph. Flag boxes with mixed bold/normal runs (edit them with `find_and_replace_text`).
5. Spare pool: elements in sections the user does not need (soft-skill lists, sidebars, extra date boxes, decorative captions) that can be reused with the same font.
6. Layout budget: page size, margins, body font size, characters per line (≈ box width / (0.5 × font size)), lines that fit in each section, and where content must end.
7. Reading order for the layer step: the element list in visual order.
8. Risks: anything an ATS cannot read (text in images, icons), and text below 9 pt.

Write `canva-layout.md`, show it as a table, and ask the user to correct anything mislabelled.

## 5. Import facts → `profile.md`

Sources, in order: the template page text, other CV pages in the same design (read only), an uploaded CV PDF (`check_cv.py --dump-text`), LinkedIn screenshots or exports, and the chat.

- Mark each fact: 📄 taken from the user's own document (note which), ✅ confirmed by the user in chat, ❓ conflicting between sources or too vague to use. Keep both values when sources conflict.
- Give every fact an ID (for example `W1-3` for job 1, fact 3; `P2` for project 2) so CVs can trace each line.
- Sort skills into tiers: A used in a job, B used in a project or course, C only listed somewhere (ask before use), and Not claimed.
- Fill the Preferences section: always-include items, always-exclude items (for example unrelated older jobs), casing list.

## 6. Ask the gaps (one message, at most 7 questions)

Target role(s) and seniority, which contact fields may appear (street address, photo, date of birth), work authorisation and location, language levels, conflicting dates, unconfirmed (❓ / Tier C) skills, and whether they have any numbers for their main achievements.

Record the answers, write `cv-tailor.json` (design id, template page number and page id, full name, file-name pattern, English variety, seniority cap, CV language, checks), and confirm: "Setup done. Send me a job link to build your first tailored CV."
