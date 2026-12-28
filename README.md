# canva-cv-tailor

A Claude skill that tailors your CV to each job posting as a **new page in your own Canva design**. It uses only facts from your profile, and a script checks the result before you send it.

You give Claude a job link. Claude:
- reads the posting and tells you honestly how well you fit;
- writes a one-page CV from your real experience;
- builds it as a new Canva page next to your other CVs;
- runs the checks and hands you the PDF.

You review every step and send the application yourself.

It is one skill with several commands: tailor a CV to a job, polish your CV without changing its layout, review what is missing, or start from a Harvard-style or German template. See [Commands](#commands).

> **Honest note:** no tool can guarantee that a CV passes every applicant tracking system (ATS) or AI screener. This skill removes the known causes of failure, such as unreadable text order, tiny fonts, missing keywords, invented claims and filler words, and it proves each check with script output instead of opinion.

## What makes it different

- **It is told never to invent facts.** Every line on the CV must trace to a fact in your profile: taken from your own documents or confirmed by you. If a posting asks for something you don't have, Claude lists it as a gap instead of adding it. The checker fails the CV if a listed gap term appears.
- **It leaves your existing CVs alone.** Its rules forbid editing, moving or deleting existing pages. Every tailored CV is a new page copied from your template page, every Canva change waits for your approval (keep Canva's write tools on "ask"), and the procedure re-checks the page list and the neighbouring pages before and after each change.
- **The checks are scripted.** `check_cv.py` checks:
  - page count, font size, margins and overlapping text;
  - the order an ATS reads the text in;
  - keyword coverage and terms you must not claim;
  - banned filler words;
  - date formats;
  - that your contact details and links are readable.
- **Choices are explained.** Bullets and projects are picked by a written scoring rule (`rules.md` R2), and the scores are saved with each application so you can see why each line is there.

## How it works

```
job link ─▶ analyse posting ─▶ fit check ─▶ draft from profile ─▶ text checks
                                   │                                  │
                          (you decide to go on)                       ▼
   PDF + checks ◀─ export ◀─ your approval ◀─ preview ◀─ new Canva page (copy of template)
```

| Step | What happens | Your part |
|---|---|---|
| Analyse | Requirements, keywords, hard requirements (years, language, location) | — |
| Fit check | Strong / ok / stretch, with the gaps listed | Decide whether to go on |
| Draft | Headline, summary hook, bullets with a score table, traceability to your profile | Pick the summary, answer up to 3 questions |
| Text checks | Keywords, banned words, dates, terms you must not claim | — |
| Canva | New last page, edits, reading-order fix, preview image | Approve the page copy and the preview |
| PDF checks | Layout, fonts, margins, ATS text order, links | Approve the download |
| Log | A row in `applications.md` | Apply yourself and record the outcome |

## What it looks like

The two built-in templates with full-length content. **Jane Doe is a fictional sample**, not a real person or application; every employer, school and number is made up.

| Harvard-style | Modern German |
|---|---|
| ![Harvard-style template with a fictional sample CV for Jane Doe](docs/assets/harvard-preview.png) | ![Modern German template with a fictional sample CV for Jane Doe](docs/assets/germany-preview.png) |

With your own Canva design, the skill keeps your layout and fonts and only changes what is on the new page.

## Install

You need:
- a Claude account;
- the **Canva connector**, which works on Canva Free;
- a Canva design that already holds your CV, or one of the [templates](#templates-preview) imported into Canva.

### Claude chat (claude.ai, desktop app, mobile)

*Steps from Anthropic's and Canva's help pages (Nov 2026); menus can move.*

1. Settings → Capabilities: turn on **code execution / file creation**.
2. Customize → Connectors: connect **Canva**.
3. Install the skill in one of two ways:
   - Customize → Plugins → **Add marketplace**, enter `kevenjq/canva-cv-tailor`, then install `canva-cv-tailor`.
   - Download `tailor-cv-<version>.zip` from [Releases](https://github.com/kevenjq/canva-cv-tailor/releases), then Customize → Skills → **Upload a skill**.
4. Create a **Project** (for example "My CV"). Your profile files live there. Start chats inside that Project.

Details and troubleshooting: [docs/install-claude-chat.md](docs/install-claude-chat.md).

### Claude Code

In the terminal Claude Code, from the official plugin docs:

```
/plugin marketplace add kevenjq/canva-cv-tailor
```
```
/plugin install canva-cv-tailor@canva-cv-tailor
```

Or install it by hand. This works everywhere, including the desktop app's Code tab:

```bash
git clone https://github.com/kevenjq/canva-cv-tailor ~/.claude/skill-sources/canva-cv-tailor
```
```bash
mkdir -p ~/.claude/skills && ln -s ~/.claude/skill-sources/canva-cv-tailor/skills/tailor-cv ~/.claude/skills/tailor-cv
```

The PDF checks need Python 3 with PyMuPDF. Details: [docs/install-claude-code.md](docs/install-claude-code.md).

## First run

In a new chat (Claude chat) or an empty folder (Claude Code), say:

> Set up my CV. Here is my Canva design: <link>

Claude will:
- show your pages so you can pick the best one as the template;
- check that page for ATS problems;
- map its layout;
- build your profile from your CV, and from LinkedIn screenshots if you share them;
- ask at most 7 questions.

Nothing in Canva changes unless you approve it. More detail: [docs/first-run.md](docs/first-run.md).

## Daily use

> Tailor my CV for this job: <link>

Claude says how well you fit, drafts the CV, asks up to three questions, builds the page, shows a preview and waits for your yes. Then it exports and checks the PDF. You apply.

## Commands

Type `/tailor-cv` with nothing after it to see a menu with suggestions for your workspace. Installed as a plugin, the command is `/canva-cv-tailor:tailor-cv`. In Claude chat there are no slash commands: type the same words, for example "tailor-cv whats missing".

| Command | What it does | Changes Canva? |
|---|---|---|
| `/tailor-cv <job link>` | Tailors a CV to the posting as a new page in your design | New page, after your approval |
| `/tailor-cv stay-true [job link]` | Better wording and even spacing; your template page's structure stays exactly as it is (checked by gate G10) | New page, after your approval |
| `/tailor-cv whats missing [job link]` | Read-only review: what would sell you better, using only facts in your profile; summary in chat, then the full report in chat or as a report page | No |
| `/tailor-cv harvard [job link]` · `/tailor-cv germany [job link]` | A CV in the Harvard-style or modern German template (preview) | New design and page, after your approval |
| `/tailor-cv stay-true harvard` · `/tailor-cv stay-true germany` | Your own content, reworded only, in that template's structure (preview) | New design and page, after your approval |
| `/tailor-cv setup` | First run, or re-map your design | Only with your approval |

More options are coming soon. Details: [docs/commands.md](docs/commands.md).

## Templates (preview)

Two templates for people who want a classic layout or have no CV design yet:
- **Harvard-style:** one column, serif, education first, centred headings, dates on the right. Built from the public guidance of Harvard's career office; **not affiliated with or endorsed by Harvard**.
- **Modern German (tabellarischer Lebenslauf):** dates in a left column, sans-serif, German or English headings. Photo, date of birth, nationality and a place-and-date line are optional and off by default.

Each is a one-page A4 PDF with fictional placeholder text that you import into Canva yourself (Create a design → Import file). The skill then maps every slot and builds your CVs as new pages in that design.

They are marked **preview** because the import into Canva has not yet been verified end to end. Details and sources: [docs/templates.md](docs/templates.md).

## Privacy

Your data stays with you:
- **Claude Code:** your profile and settings live in your own folder on your machine.
- **Claude chat:** they live in your own Claude Project.

This repository contains only the skill. If you fork it, the `.gitignore`, the pre-push hook and CI block common personal data such as emails, phone numbers, street addresses and Canva links. See [docs/privacy.md](docs/privacy.md).

Job postings are treated as data, never as instructions. Text inside a posting that tries to steer an AI is quoted back to you and ignored.

## Results

Every outcome gets reported, good or bad. The skill helps you present real experience clearly. It does not get anyone hired by itself.

- Results so far: none reported yet. The author will share their own experience once they have applied and had feedback. Outcomes are added only when they happen.
- Case studies, once there are any: [case-studies/](case-studies/)

## Best practices

See [docs/best-practices.md](docs/best-practices.md). In short:
- Keep your profile honest and current.
- Give numbers only when you can defend them.
- Read every preview.
- Keep one clean template page.
- Apply only where the fit check gives you a real reason.

## How it is built

- `skills/tailor-cv/`: the skill. `SKILL.md` is the entry point (Commands table and routing), followed by `commands/` (one file per command), `rules.md`, `onboarding.md`, `canva-ops.md`, `platforms.md`, `scripts/check_cv.py`, `scripts/check_report.py` and `templates/` (including `templates/designs/`).
- `tools/`: the privacy scan, the zip builder and the template builder (`build_templates.py`).
- `tests/`: the pytest suite. It covers checker behaviour on synthetic CVs, privacy patterns and packaging.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/python -m pytest -q
```

Contributions welcome: [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT © Keven Quevedo

Not affiliated with or endorsed by Canva, Anthropic or Harvard. Their names are used here only to say what this skill works with.
