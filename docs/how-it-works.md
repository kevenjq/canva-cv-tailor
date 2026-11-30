# How it works

## Files

| Where | File | Purpose |
|---|---|---|
| Skill (read-only) | `SKILL.md` | Entry point: Commands table and routing, workspace lookup, non-negotiables |
| | `commands/` | One file per command: `menu.md` (no argument), `tailor.md` (job link, workflow steps 0–9), `stay-true.md`, `whats-missing.md`, `templates.md` (see [commands.md](commands.md)) |
| | `rules.md` | R0 untrusted input, R1 truth, R2 deterministic selection, R3 hook, R4 bullets, R5 banned words, R6 style, R7 ATS format, R8 layout, R9 gates, R10 language, R11 stay true, R12 read-only reviews |
| | `templates/designs/` | Harvard-style and German templates (preview; see [templates.md](templates.md)) |
| | `scripts/check_report.py` | G11: every row of a `whats missing` report traces to the profile or is a question |
| | `onboarding.md` | First run for any Canva design |
| | `canva-ops.md` | Canva tool rules, verified limits, the new-page procedure |
| | `platforms.md` | Claude Code vs Claude chat |
| | `scripts/check_cv.py` | Deterministic checks |
| Your workspace | `cv-tailor.json` | Settings: design, template page, file name, English variety, seniority cap, check options |
| | `profile.md` | Facts with ✅ / 📄 / ❓ status |
| | `canva-layout.md` | Map of your template page |
| | `applications.md` | Log of every CV and outcome |
| | `jobs/<slug>/` | Posting, analysis, keywords, draft, PDF for each application; `jobs/template-reference/` holds the template page export used by G10 |
| | `reports/<date>-<slug>/` | `whats missing` reports (private) |

## Quality gates

| Gate | When | Proof |
|---|---|---|
| G1 Truth | before build | every CV line maps to a profile ID; no term you lack appears (script) |
| G2 Keywords | draft and PDF | ≥ 80 % of must-have keywords present, top keywords in ≥ 2 lines, stuffing warning above 5 lines (script) |
| G3 Hook | before build | the summary passes five hook tests |
| G4 Language | draft and PDF | no filler or AI-sounding words, no first person, no contractions or exclamation marks (script) |
| G5 Layout | PDF | page count, text ≥ 9 pt, margins, no overlaps, ≤ 2 font families (script) |
| G6 Integrity | PDF | heading order both visually and in the raw text stream an ATS reads, readable glyphs, email, phone and links (script) |
| G7 Consistency | draft | one date format, en dashes, tense and casing |
| G8 Visual | before commit | preview image shown to you |
| G9 Approval | before commit | your explicit yes |
| G10 Structure kept | `stay-true` and template CVs, PDF | same page count, headings and order, heading positions and sizes, no new font or size, same entries per section (script) |
| G11 Report trace | `whats missing` | every report row names real profile facts or is a question (script) |

## Checker

```bash
python3 -I skills/tailor-cv/scripts/check_cv.py CV.pdf --keywords keywords.json --settings cv-tailor.json
```

Exit code: 0 no failures · 1 at least one FAIL · 2 PDF checks could not run (PyMuPDF missing) · 3 usage error. Options: `--links`, `--phone required|optional|off`, `--order`, `--min-font`, `--margin`, `--layout-only`, `--dump-text`, `--date-style mon-yyyy|month-yyyy|mm/yyyy`, `--cv-language en|de`. You can also run it on a CV made in Word or Google Docs, exported as PDF.

German headings (Berufserfahrung, Ausbildung, Kenntnisse, …) and Harvard-style ones (Leadership & Activities, Skills & Interests) are recognised when the settings ask for them: a non-English `cv_language`, a non-default date style, or a section order that names `activities`. Without these settings, output is the same as in version 0.1.0.

G10, structure kept:

```bash
python3 -I skills/tailor-cv/scripts/check_cv.py new.pdf --same-structure template.pdf --headings-from canva-layout.md --entries
```

`--headings-from` reads your design's exact heading texts from the "Structure" section of `canva-layout.md` (or a template's `settings.json`), so text from your design never goes on a command line. `--headings "A|B|C"` works for manual runs. Without headings, or if fewer than two are found in the reference, G10 fails rather than passing on nothing. Headings are compared column by column, so a sidebar keeps its own order. With `--entries`, entry titles (all-bold lines) and bullets (lines that start with a list marker) are counted per section; when the PDF has none to count (Canva drops list markers from its text), the result is a WARN to check by eye, never a PASS.

G11, report trace:

```bash
python3 -I skills/tailor-cv/scripts/check_report.py report.md profile.md --keywords keywords.json
```

Every table needs a Profile ID column and bullet lists outside tables fail. A row that names a ❓, Tier C, not-claimed or gap item must be a question.

## Canva limits the skill works around

- The tools cannot change font family. New text reuses existing text boxes, so the fonts match.
- Text boxes do not push neighbours down, so the skill moves lower blocks itself.
- Canva writes PDF text in **layer order**, not visual order. The skill brings every text box to the front in reading order, so an ATS reads Summary → Skills → Experience instead of a jumble.
- Edit transactions expire after a few days. Preview, approval and commit happen in one session.
