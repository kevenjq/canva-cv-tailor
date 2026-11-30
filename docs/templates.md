# Templates (preview)

Two one-page A4 templates, for people who want a classic layout or have no CV design yet. Both are our own layouts, built from public guidance; no text or file from the sources is copied.

**Preview** means the import into Canva has not yet been verified end to end. The skill checks every import before use (all slots found, PDF checks pass) and stops if something is missing.

| | Harvard-style | Modern German (tabellarischer Lebenslauf) |
|---|---|---|
| Look | One column, serif (Times), name and headings centred, organisation and position bold with place and dates on the right | Two columns without lines: dates and labels left, content right; sans-serif (Helvetica, Arial-like) |
| Sections | Education, Experience, Projects (optional), Leadership & Activities (optional), Skills & Interests | Profil (optional, on), Berufserfahrung, Ausbildung, Weiterbildung (optional), Projekte (optional), Kenntnisse, Interessen (optional) |
| Summary | None (as in Harvard's own template) | "Profil" holds the summary and the company hook |
| Dates | `September 2024 – Present` | `09/2024 – heute` (English CV: `– Present`) |
| Personal details | None | Photo frame, date of birth, nationality, place-and-date line: optional, **off by default** |
| Language | English | German headings, or English ones when your CV language is English |

"Harvard-style" is not affiliated with or endorsed by Harvard.

## Files

In `skills/tailor-cv/templates/designs/<name>/`:
- `template.pdf`: what you import into Canva (fictional placeholder text: "Alex Example", example.com email, a phone number from the UK drama range).
- `layout.md`: every slot, its exact placeholder text and how long it may be (generated).
- `rules.md`: how the template changes the skill's style rules (dates, headings, personal details).
- `settings.json`: the checker settings for the template.
- `template.json` and `sample.json`: the placeholder text and a full-length fictional sample. `tools/build_templates.py` builds the PDF and `layout.md` from them; the tests check that both the template and the full sample fit one page and pass the checker.

## Getting a template into Canva

1. Run `/tailor-cv harvard` or `/tailor-cv germany` (or choose a template during `setup`).
2. Claude gives you `template.pdf`. In Canva: Create a design → Import file, then choose the file. Canva may replace the fonts with similar ones.
3. Paste the new design's link. Claude reads it (no changes), checks that every slot is there, exports page 1 and runs the PDF checks. That export becomes the reference for gate G10.
4. Your CVs are then new pages in that design. Page 1 stays untouched.

Importing straight from this repository by URL will be added once the repository is public and the import has been tested.

## About the German optional details

A photo is common in Germany but not required. Germany's anti-discrimination agency recommends anonymised hiring that leaves out photos and similar details, and the law limits what employers may ask, not what you may include. The skill asks once during setup, keeps them off by default, and never adds, draws or generates a photo or a signature. You add your own in Canva if you want them.

## Sources (read 2026-11-11)

Harvard-style:
- Harvard FAS Mignone Center, bullet-point resume template (2025): https://careerservices.fas.harvard.edu/resources/bullet-point-resume-template/
- Create a strong resume: https://careerservices.fas.harvard.edu/resources/create-a-strong-resume/
- GSAS master's resume guide: https://careerservices.fas.harvard.edu/resources/masters-resume-cover-letter-template/

German:
- Bundesagentur für Arbeit, Lebenslauf: https://www.arbeitsagentur.de/bildung/bewerbung/lebenslauf
- LMU Career Service, Bewerbungstipps: https://www.lmu.de/de/workspace-fuer-studierende/career-service/tipps-fuer-bewerbungen/
- Universität Gießen, Lebenslauf: https://www.uni-giessen.de/de/fbz/zentren/zfbk/career/international/bewerbung/lebenslauf
- Antidiskriminierungsstelle des Bundes, "Fair in den Job" (2019): https://www.antidiskriminierungsstelle.gov.de/SharedDocs/downloads/DE/publikationen/Leitfaeden/leitfaden_fair_in_den_job.pdf
- Europass, CEFR self-assessment: https://europass.europa.eu/en/how-self-assess-your-language-skills

Canva:
- Import and edit PDFs: https://www.canva.com/help/import-and-edit-pdfs-canva/
- Import HTML (imports as a "Code design", so not used): https://www.canva.com/help/import-html/
