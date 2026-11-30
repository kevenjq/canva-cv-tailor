# Modern German template (tabellarischer Lebenslauf): rule overrides (preview)

Our own layout, built from the public guidance of the Bundesagentur für Arbeit and German university career services. These points replace the matching parts of R3, R6, R7 and R10 for CVs in this template; everything else in `rules.md` applies.

- **R3: Profil** (optional, on by default) holds the summary: 2–3 sentences, no first person in English or German (ich, mein, mich, mir), and the S3 company sentence when there is a job. If the user turns it off, delete the heading and paragraph.
- **R6 dates:** `MM/YYYY – heute` (English CV: `MM/YYYY – Present`), a single `MM/YYYY` for Weiterbildung (`date_style: mm/yyyy`). `DD.MM.YYYY` only for the date of birth and the signature date.
- **R6 languages:** word level plus CEFR from the profile, for example "Deutsch – Muttersprache · Englisch – fließend (C1)".
- **R7 headings:** Profil, Berufserfahrung, Ausbildung, Weiterbildung (optional), Projekte (optional), Kenntnisse, Interessen (optional). With `cv_language: en`, use the English names in `settings.json` (`template.english`).
- **R7 layout:** two columns without lines: dates and labels left, content right. In the layer step, each row's date comes before its content, so an ATS reads them together.
- **R7 personal details:** photo frame, date and place of birth, nationality and the "place, date" line are **off by default**. Keep one only if the user chose it in setup and `profile.md` has the fact with ✅. Setup says once: a photo is common in Germany but not required, and anonymised hiring advises leaving it out. The skill never adds, draws or generates a photo or a signature; the user adds their own in Canva.
- **R10:** German headings mean a German CV. Use them only if the user approved a German CV (R10); otherwise use the English names.
- **Slots:** experience 3 (3, 2 and 1 bullets) · education 2 (with one note line) · Weiterbildung 2 · Projekte 1 (1 bullet) · Kenntnisse 3 rows (IT-Kenntnisse, Sprachen, Methoden) · Interessen 1. R2 fills them; unused slots are deleted on the new page; anything that did not fit is listed in chat.
- **Page:** one A4 page. German guidance allows two pages; a two-page option is a later command.
