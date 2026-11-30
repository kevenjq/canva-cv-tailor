# Install in Claude Code

## Option A: plugin (terminal Claude Code)

```
/plugin marketplace add kevenjq/canva-cv-tailor
```
```
/plugin install canva-cv-tailor@canva-cv-tailor
```

Update later with `/plugin marketplace update canva-cv-tailor`. Third-party marketplaces do not auto-update by default.

## Option B: manual (works everywhere, including the desktop app's Code tab)

```bash
git clone https://github.com/kevenjq/canva-cv-tailor ~/.claude/skill-sources/canva-cv-tailor
```
```bash
mkdir -p ~/.claude/skills && ln -s ~/.claude/skill-sources/canva-cv-tailor/skills/tailor-cv ~/.claude/skills/tailor-cv
```

Claude Code picks up new personal skills without a restart. To update, run `git -C ~/.claude/skill-sources/canva-cv-tailor pull`.

Use only one route. With both, two copies of the skill are active.

## Python for the PDF checks

The checker needs Python 3.9+ and PyMuPDF. Use a virtual environment, because `pip install --user` packages are not visible to `python3 -I`, which the skill uses:

```bash
python3 -m venv ~/.venvs/cv && ~/.venvs/cv/bin/pip install pymupdf
```

Then tell Claude to use `~/.venvs/cv/bin/python3` for the checker, or put that venv first on your PATH. Without PyMuPDF the PDF checks report NOT VERIFIED, never PASS.

## Canva

Claude Code uses the Canva connector from your Claude account (Customize → Connectors on claude.ai) when you sign in with that account. Check with `/mcp` that Canva is listed.

## Your workspace

Make one folder for your CVs, for example `~/CV`, and open Claude Code there. Say "Set up my CV. Here is my Canva design: <link>". The skill writes `cv-tailor.json`, `profile.md`, `canva-layout.md`, `applications.md` and `jobs/` into that folder. Keep the folder private. Never put it inside a public repository.

## Approvals

Leave Canva's `merge-designs` and `edit-design` on "ask every time". Every page copy and every commit should be a deliberate yes.
