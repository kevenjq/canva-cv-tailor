# First run: setting up your CV workspace

Say: **"Set up my CV. Here is my Canva design: <link>"**. Claude follows `skills/tailor-cv/onboarding.md`:

1. **Checks Canva.** If the connector is missing, it tells you how to connect, or offers text-only mode.
2. **Shows your pages.** You pick the best, most current CV page. That page becomes the **template**: it is copied for every new CV and never edited.
3. **Audits the template.** Claude exports it and runs the checker in layout mode. If the template has problems (text under 9 pt, contact details only as icons, text in images, a reading order an ATS scrambles), Claude explains them and offers to fix a **copy** of the page, never the original.
4. **Maps the layout.** Claude lists every text box: name, headings, entries, dates, bullets, spare boxes it can reuse, and the reading order. You correct anything it labels wrong.
5. **Builds your profile.** It collects facts from your CV pages, an uploaded CV PDF and LinkedIn screenshots, and marks each one:
   - ✅ you confirmed it;
   - 📄 taken from your own document;
   - ❓ unclear (not used until you answer).
6. **Asks at most 7 questions:** target role and seniority, which contact details may appear, work authorisation, language levels, conflicting dates, skills it cannot verify.

Result: `cv-tailor.json`, `profile.md`, `canva-layout.md`, `applications.md`. After that, send a job link.

## Tips for the template page

- Use one font family, body text of at least 12 px in Canva (9 pt), and margins of at least 37 px.
- Type contact details as text: email, phone, city, LinkedIn URL.
- Use standard headings: Summary, Skills, Work Experience, Projects, Education, Certifications, Languages.
- Avoid text inside images, skill bars, tables and grouped or locked text.
