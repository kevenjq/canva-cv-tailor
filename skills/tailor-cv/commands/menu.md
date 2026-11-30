# Menu (no argument)

The user invoked the skill with nothing after it. They are asking "what can I do here?". Make the menu fit their workspace. **Never run a command from the menu; the user picks.**

## 1. Look, read-only

Find the workspace (Step −1 in `SKILL.md`) but do not start onboarding. Read only what exists; never write a file or call a Canva tool that changes anything.

| Signal | Suggest |
|---|---|
| No `cv-tailor.json` found | `setup` first: nothing else works without a workspace |
| The user's message or the chat already has a job posting link | the job link itself (tailor a CV to it) |
| `applications.md` has at least one row | `whats missing` on the latest CV page; `stay-true` to tidy the template page without changing its structure |
| `profile.md` has ❓ items | `whats missing`: it turns open items into questions |
| `cv-tailor.json` has no `templates` entry | `harvard` or `germany` to try a classic layout (preview) |

Suggest only commands that appear in the Commands table in `SKILL.md`.

## 2. Show

1. First line: `tailor-cv <version>` (the `version` under `metadata` in `SKILL.md`), so the user knows which copy is running.
2. **2–3 picks**, each with the exact words to type and a one-line reason taken from the signals above.
3. **All commands**, from the Commands table in `SKILL.md`, grouped as **Build** (new CV pages), **Improve** (existing CVs) and **Set up**. One line each.
4. Write commands in the form the user invoked the skill: `/tailor-cv <command>`, `/canva-cv-tailor:tailor-cv <command>` when installed as a plugin, or plain words in Claude chat ("tailor-cv whats missing").
5. End with this exact line, as plain text, with nothing after it:

   More options are coming soon.

The same menu (version line, picks, all commands, closing line) answers an unknown command word, after one line saying that command does not exist yet. Keep it short: no explanations of rules or gates unless the user asks.
