# Contributing

Thanks for helping. Ground rules:

1. **No personal data in the repo.** Run `git config core.hooksPath .githooks` once, so the privacy scan runs before every push. The hook needs a deny-list file at `~/.config/canva-cv-tailor/deny.txt` (or `$CV_TAILOR_DENY`); put your own phone, email, street and Canva IDs in it, or leave it empty. Use your GitHub noreply email for commits. Keep your own CV workspace outside the clone.
2. **Tests first.** Behaviour changes to `check_cv.py` need a test in `tests/` using the synthetic CV generator (`tests/cvgen.py`). Default output changes must be listed in `CHANGELOG.md`.
3. **Keep `SKILL.md` lean** (at most 100 lines; `tests/test_package.py` checks it). Put detail in the reference files.
4. **The truth rules are not negotiable.** No change may let the skill add facts, numbers or skills that are not in the user's profile, or edit existing Canva pages.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
```
```bash
.venv/bin/python -m pytest -q && .venv/bin/python -I tools/privacy_scan.py --all-history && .venv/bin/python -I tools/build_zip.py --check
```
