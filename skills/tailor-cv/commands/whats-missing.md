# Command: `whats missing [job link]` (read-only review)

Shows the user, in detail, how their CV could sell them better using only what is already true in `profile.md`: the strongest true framing, never a new fact. Paths are relative to the skill folder; workspace paths are relative to the workspace. The non-negotiables in `SKILL.md` apply.

## Hard limits (R12)

1. **Read-only in Canva.** Only `read-design` with `design_content`, `thumbnails` or `page_metadata`. Never `open_transaction`, never copy, edit or commit. A PDF export only if the user allows it; exporting changes nothing in the design.
2. **No existing workspace file changes.** Everything this command writes goes to a new folder `reports/<YYYY-MM-DD>-<slug>/` (slug per R0.3: company-role with a job, `general` without; if the folder exists, add `-2`, `-3` …). It never writes to `jobs/` and never overwrites a file. If the user answers a question afterwards, follow "Updating the profile" in `SKILL.md` as a separate step.
3. **Truth (R1).** Suggest only ✅/📄 facts. ❓ items, Tier C skills and anything not in the profile become questions. A rewrite may change order, emphasis, vocabulary and verb strength, never the meaning (R1.3 interview test).

## Inputs

1. The workspace (Step −1 in `SKILL.md`).
2. The CV to review. Default: with a job that already has a page logged in `applications.md`, that page; otherwise the template page (`template_page`), since a page tailored to another company is not a fair general review. Ask if unclear. Read its `design_content` (text) and thumbnail. A PDF the user gives works too.
3. Optional job link. If `jobs/<slug>/` exists, read its `jd.md`, `analysis.md` and `keywords.json` and write nothing there. Otherwise fetch the posting as in `commands/tailor.md` step 0 and analyse it as in step 1, but save all three files (`jd.md`, `analysis.md`, `keywords.json`) in the report folder; never create `jobs/<slug>/`.

## Steps

1. **Trace first.** Write the page text to `<report>/cv.txt`. Map every CV line to profile IDs. A line with no ID goes in the report as "Confirm or remove?"; no suggestion builds on it.
2. **Checks.** Run the checker on `<report>/cv.txt` with the job's `keywords.json`, or without a job with a `<report>/keywords.json` that holds `{"must_have": [], "top": [], "gaps": []}`. For the PDF checks: if the reviewed page is the template page and `jobs/template-reference/` holds its export, read that file (read only). Otherwise, with the user's OK, export the page and download it into the report folder: `<python> -I scripts/fetch_export.py --url '<export url>' --job-dir 'reports/<YYYY-MM-DD>-<slug>' --name '<File_Name>.pdf'` (it refuses to overwrite). Never download any other way (R0.4).
3. **Strong facts not on the CV.** Score ✅/📄 facts that are missing with R2: against the posting's keywords, or without a job against the target role in `profile.md` (shows the work the target role names, for example frontend and backend work for "full-stack" = 3, recency +1, confirmed metric +1). List the top 5 with scores. A fact scoring below what it would replace is listed, not recommended.
4. **Bullets without an outcome.** For each, one question: "Do you have a number for …? For example hours saved, integrations, users, tests." At most 5.
5. **Hook (R3).** Run hook tests 1–4 on the summary (without a job, tests 1–2 use the target role). Offer up to 2 rewritten summaries, each sentence traced to IDs.
6. **Keywords (with a job).** Must-haves the profile supports but the CV lacks (add them), and real gaps (never add; R1.7).
7. **Missing basics.** Live links, location or work-permit line, CEFR levels, certificate dates, consistent dates (G7), anything the checker flagged.
8. **Sell yourself: top 3.** The three changes with the biggest effect. For each: before → after, the profile ID behind it, and what a recruiter now sees in 5 seconds.
9. **Next step.** The command that applies it: `stay-true` (better wording and spacing, same structure), the job link (a full tailored page), or `harvard` / `germany` (a classic layout).

## Report: `<report>/report.md`

- One heading per step, and every finding in a table with the columns `# | Finding | Profile ID | Suggestion`. Top 3 adds `Before | After`. No bullet lists: G11 cannot check them.
- Profile ID: IDs from `profile.md` (`W1-2`, `P1`, `§5`), several joined with `+`. A row without an ID, or one that names a ❓, Tier C, not-claimed or gap item, must end with "?".
- Then run G11 and fix until it passes: `<python> -I scripts/check_report.py '<report>/report.md' 'profile.md' --keywords '<keywords.json>'` (the job's or the report folder's).

## Output: ask each time

1. In chat, short: the top 3 (one line each), the counts (strong facts unused, questions, keyword gaps, basics) and the G11 result.
2. Ask: "Full report here in chat, or as a report page?"
   - Here: show `report.md` in chat.
   - Report page, Claude chat: an artifact with the same content.
   - Report page, Claude Code: the private file `<report>/report.md`. Publish a claude.ai Artifact only if the user says yes after hearing it is stored on claude.ai, private to them.
   - A report page is never a Canva page.
3. Never put the report in a public place: it holds the user's private data.
