# Privacy

## Where your data lives

- **Claude Code:** in your workspace folder (`cv-tailor.json`, `profile.md`, `canva-layout.md`, `applications.md`, `jobs/`), on your machine.
- **Claude chat:** in your own Claude Project's files.
- **Canva:** your CV pages stay in your own Canva account.

The skill folder contains no personal data and the skill never writes into it.

## If you fork or contribute

This repository is set up so personal data is hard to commit by accident:

- `.gitignore` excludes the workspace files at the repo root, `jobs/`, PDFs and images outside `docs/assets/` (the design templates' PDFs are the only exception).
- `tools/privacy_scan.py` flags:
  - real-looking emails and phone numbers (fictional ranges and `example.com` are allowed);
  - street addresses;
  - Canva edit links and design or page IDs;
  - signed export URLs;
  - absolute home-folder paths;
  - workspace files at the root.

  It reads PDF text, links and both metadata stores. With `--all-history` it also checks every blob in history and every commit author email.
- **A personal deny-list.** Put exact strings (your phone number, street, email, design ID) one per line in `~/.config/canva-cv-tailor/deny.txt`. The scan blocks them and never prints them.
- **The pre-push hook.** Turn it on with `git config core.hooksPath .githooks`. It runs the scan before every push. CI runs it again.
- **Commit email.** Use your GitHub noreply address (`git config user.email <id>+<user>@users.noreply.github.com`), and turn on GitHub's "Block command line pushes that expose my email".

Images cannot be text-scanned. Look at every image yourself before committing it.

## Publishing a CV as an example

1. Redact the PDF with real redactions, not black boxes drawn on top:
   - remove `mailto:`/`tel:` links;
   - clear the Info metadata and the XMP metadata (Canva PDFs store the design ID in both);
   - re-check the extracted text.
2. Render preview images from the redacted PDF, never from Canva thumbnails.
3. Run `python3 -I tools/privacy_scan.py --all-history` before every push.

## Job postings

Postings belong to the companies that wrote them. The skill keeps them in your private `jobs/` folder. Examples in this repository summarise a posting and link to it, never copy it.
