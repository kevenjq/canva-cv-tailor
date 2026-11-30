# Platform differences

| Topic | Claude Code (terminal, desktop Code tab, IDE) | Claude chat (claude.ai, desktop and mobile apps) |
|---|---|---|
| Workspace | The folder the session is opened in. Files persist. | No files persist between chats. Keep `cv-tailor.json`, `profile.md`, `canva-layout.md` and `applications.md` as files in a Claude Project; Claude reads them from there. |
| Saving changes | Write the files directly. | Give each changed file back as a download and ask the user to replace it in the Project. Job folders can be returned as one zip. |
| Checker path | `${CLAUDE_SKILL_DIR}/scripts/check_cv.py`. If the variable is empty, find `scripts/check_cv.py` next to this skill's `SKILL.md`. | The script sits in this skill's folder in the sandbox: locate `scripts/check_cv.py` next to `SKILL.md`. |
| PDF checks | Need Python 3 with PyMuPDF (`pip install pymupdf`, ideally in a virtual environment; `pip install --user` is not visible to `python3 -I`). Save that interpreter's absolute path as the `python` setting, after the user confirms it. | Try `pip install pymupdf` in the sandbox. If it fails (no network), the PDF gates are reported as "not verified" (exit code 2), never as passed. Text checks need only the standard library. |
| Downloading the exported PDF | `<python> -I scripts/fetch_export.py --url '<export url>' --job-dir 'jobs/<slug>' --name '<File>.pdf'` from the workspace root, after the user agrees. | The sandbox may block the download. Give the user the export link, ask them to download the PDF and upload it to the chat, then run the checker on the upload. |
| Showing the preview (G8) | Save the thumbnail and show it with the app's file-sharing tool, or give its path. | Show the thumbnail URL or image inline. |
| Canva tools | May be deferred: load them by tool search before use. | Available when the Canva connector is on for the chat. |
| Fetching postings | Web fetch; if blocked, a browser tool if available; else ask the user to paste the posting. | Web fetch if enabled; else ask the user to paste the posting. |

Python is always run with `-I` (isolated mode), and downloaded or uploaded files are passed as arguments, never executed.
