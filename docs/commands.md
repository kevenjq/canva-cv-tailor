# Commands

`tailor-cv` is one skill with several commands, in the style of a command router: `SKILL.md` holds a Commands table, and each command has its own instruction file in `skills/tailor-cv/commands/`. Claude loads only the file the command needs.

How to call them:
- Claude Code, personal skill: `/tailor-cv <command>`.
- Claude Code, plugin: `/canva-cv-tailor:tailor-cv <command>`.
- Claude chat: no slash commands; type the words, for example "tailor-cv stay-true".
- Plain requests work too: "tailor my CV for <link>", "what could I improve on my CV?", "polish my CV but keep the layout".

With no command, the skill shows a menu: two or three suggestions based on your workspace, then every command. It never runs a command by itself. **More options are coming soon.**

## `<job link>`: tailor a CV

The original workflow (`commands/tailor.md`): analyse the posting, check the fit, find one company detail for the summary, draft from your profile, ask up to three questions, run the text checks, build a new Canva page (your approval), export and run the PDF checks, log it.

## `stay-true [job link]`: better wording, same structure

For when you like your CV's layout and just want it sharper (`commands/stay-true.md`, rule R11).
- **Stays exactly:** sections, their order and headings, every entry and the number of bullets, every element, fonts, sizes, colours, columns.
- **May change:** wording (same meaning, stronger verbs, better keywords), even vertical spacing, and at the end only fixes for overlaps and errors.
- **Too long for its box:** the wording is shortened; if it still does not fit, Claude stops and asks. Content is never cut and text never shrinks.
- **With a job link,** the wording leans toward the posting's keywords (only words your profile supports). Without one, it is a general refinement.
- **Proof:** gate G10 compares the new page's PDF with your template page's PDF: page count, headings and their order in each column, heading positions and sizes, fonts and sizes, and the entry titles and bullets per section. Where the PDF gives nothing to count (Canva drops bullet markers from its text), G10 says so as a warning and Claude compares that part by eye in the preview.

## `whats missing [job link]`: read-only review

A detailed review of how your CV could sell you better, using only what is already true in your profile (`commands/whats-missing.md`, rule R12).
- **Changes nothing:** no Canva write, no change to your existing files; the report goes to `reports/<date>-<slug>/`.
- **Covers:** every CV line traced to your profile; strong facts you have not used, ranked; bullets without an outcome, turned into questions; the summary against the hook tests; missing keywords vs real gaps (with a job); missing basics; and the top 3 changes as before → after, with what a recruiter sees in 5 seconds.
- **Honest by script:** gate G11 (`scripts/check_report.py`) checks that every row of the report names a real profile fact, or is a question to you.
- **Output:** a short summary in chat, then you choose: the full report in chat, or as a report page (an artifact in Claude chat; a private Markdown file in Claude Code).

## `harvard` / `germany` [job link]: a CV in a template (preview)

A new CV in the Harvard-style or modern German template (`commands/templates.md`). The first time, you import the template PDF into Canva, which creates a new design; Claude checks that every slot came through. CVs are then new pages in that design. See [templates.md](templates.md).

## `stay-true harvard` / `stay-true germany`: your content, template structure (preview)

Your own CV's content, entry for entry, reworded only, moved into the template's sections. Anything that has no matching section, or more entries than the template has room for, is listed for you to decide.

## `setup`

The first run (`onboarding.md`): pick your design and template page (or a template), audit it, map its layout, build your profile, ask at most seven questions.
