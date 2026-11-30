# Security

Report a vulnerability privately through GitHub's "Report a vulnerability" (Security tab) rather than a public issue.

Relevant risks this project defends against:
- **Prompt injection through job postings.** Rule R0 tells the model to treat postings as data and never to put posting text into shell commands. `scripts/fetch_export.py` enforces safe file names and downloads only from https canva.com URLs. The rest of R0 is an instruction to the model, not a technical sandbox. Keep tool approvals on.
- **Personal data leaks.** The privacy scan covers files, PDF metadata, git history and commit emails.
- **Unwanted Canva changes.** The skill never edits existing pages, and each page copy and commit needs the user's approval.

Install skills only from sources you trust, and read their files first.
