# Worked example: mapping a real Canva CV

This is how the first user's design was mapped. It is an A4 page (794 × 1123 px) built from an older two-column CV. IDs and personal details are removed. Use it as a guide for what `canva-layout.md` should capture.

## Problems found on the original page

- Body text was 10.67 px (8 pt), below the 9 pt minimum, so content had to be cut, not shrunk.
- There was no Skills section; skills sat in per-project sidebars.
- A "Soft Skills" box held unprovable adjectives.
- Dates were mixed ("Current", dd.mm.yyyy).
- The PDF text stream was scrambled: certificates and education came out before the summary.

## Layout v2 (the template after fixing a copy)

Margins 48 px, content width 698 px, body text 12 px with line height 1.25 (≈ 15 px per line), bullets of at most 2 lines (≈ 210 characters). Content ends above y = 1086.

| Block | Approx. y range | Content |
|---|---|---|
| Header | 0–105 | name, headline, contact block (right), links line, rule |
| Summary | 110–190 | heading + up to 4 lines |
| Technical Skills | 196–290 | heading + 4 one-line groups: Languages · Frontend · Backend and Data · Tools and Practices |
| Work Experience | 296–650 | employer, then each role: title line, dates (right-aligned), 2–4 bullets |
| Projects | 658–900 | two projects: title + dates, a meta line ending in "Tech: …", 1–2 bullets |
| Education · Certifications · Languages | 915–1075 | three columns (kept because the raw-stream order check passed) |

## Element reuse (no duplicate tool exists)

To fit three roles at one employer, spare boxes with the right font were repurposed:

- **Third role line:** an unused project meta box.
- **Role dates:** spare certificate date boxes, restyled to 13 px bold, end-aligned.
- **Third bullet list:** a removed "Skill per Project" sidebar (list level 1, disc marker).
- **Project tech lists:** moved inline as "Group project · Tech: …".
- **Timeline lines** beside the roles were deleted.
- **Headings:** "Personal Summary" became "Summary", "Certificates" became "Certifications", and the "Soft Skills" heading became "Technical Skills".

## Reading-order fix

After all edits, every text box was brought to the front in reading order: name, headline, contact, links, summary, skills, each role top to bottom, projects, education, certifications, languages. The page looked the same, and the raw text stream then read Summary → Skills → Experience → Projects → Education → Certifications → Languages.
