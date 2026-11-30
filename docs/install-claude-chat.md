# Install in Claude chat (claude.ai, desktop app, mobile)

Steps follow Anthropic's and Canva's help pages as of Nov 2026. Menu names can change; if a step looks different, search the help centre for "skills" or "connectors".

## 1. Turn on code execution

Settings → Capabilities → **Code execution and file creation** (newer layouts call it "Create and edit files"). On Team or Enterprise plans an owner enables it in the organisation settings. Skills do not run without it.

## 2. Connect Canva

Customize → Connectors → **Canva** → Connect, and sign in to Canva. Canva Free works. In each chat, make sure Canva is switched on in the connectors menu.

## 3. Add the skill

Pick one:

- **From GitHub as a plugin.** Customize → Plugins → Add → **Add marketplace** → enter `kevenjq/canva-cv-tailor` → install `canva-cv-tailor`.
- **As a zip.** Download `tailor-cv-<version>.zip` from the repository's Releases page. Customize → Skills → "+" → **Upload a skill** → choose the zip → switch the skill on. Do not unzip it first: the zip must contain the `tailor-cv/` folder at its root.

## 4. Make a Project for your CV

Claude chat does not keep files between chats, so your data lives in a Project:

1. Create a Project, for example "My CV".
2. Start a chat inside it and say: "Set up my CV. Here is my Canva design: <link>".
3. At the end of setup Claude gives you `cv-tailor.json`, `profile.md`, `canva-layout.md` and `applications.md` to download. Add them to the Project's files.
4. Whenever Claude changes one of them (a new fact, a new log row), it gives you the new version: replace the old file in the Project.

## Limits in chat

- The PDF checks need the PyMuPDF library. Claude tries to install it in the sandbox. If your plan blocks network access, the PDF checks report **NOT VERIFIED** instead of passing, and the text checks still run.
- The sandbox may not be able to download the exported PDF from Canva. Claude then gives you the Canva export link: download the PDF and upload it to the chat so Claude can check it.
- Keep Canva's write tools (`merge-designs`, `edit-design`) on "ask" rather than "always allow", so every page copy and save is approved by you.
- Only install skills from sources you trust, and read what they contain. This one is Markdown plus two Python scripts: `check_cv.py` (offline checks) and `fetch_export.py` (downloads your own Canva export, only from canva.com).
