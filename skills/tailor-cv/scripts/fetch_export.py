#!/usr/bin/env python3
"""Download a Canva export safely (rule R0).

Usage:
  python3 -I fetch_export.py --url '<export url from export-design>' --job-dir jobs/<slug> --name <File_Name>.pdf
  python3 -I fetch_export.py --url '<export url>' --job-dir reports/<YYYY-MM-DD>-<slug> --name <File_Name>.pdf

Refuses unless:
  - the URL is https and its host is canva.com or a subdomain of it,
  - the folder is jobs/<slug> with slug = lowercase [a-z0-9-], max 60 characters, or (read-only
    reviews, rule R12) reports/<YYYY-MM-DD>-<slug>, where an existing file is never overwritten,
  - the file name is [A-Za-z0-9_-] plus .pdf,
  - the download starts with %PDF- and is under 20 MB.
Exit code 0 = saved, 3 = refused (usage or safety), 4 = download failed.
"""
import argparse
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
REPORT = re.compile(r"\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*")
NAME = re.compile(r"[A-Za-z0-9_-]{1,120}\.pdf")
MAX_BYTES = 20 * 1024 * 1024


def refuse(msg):
    print(f"refused: {msg}", file=sys.stderr)
    raise SystemExit(3)


def check_url(url):
    parts = urllib.parse.urlsplit(url)
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or not (host == "canva.com" or host.endswith(".canva.com")):
        refuse("only https downloads from canva.com hosts are allowed (use the URL export-design returned)")
    return url


def check_dest(job_dir, name):
    """Relative jobs/<slug> or reports/<date>-<slug> inside the current workspace, no symlinks, safe file name."""
    job = Path(job_dir)
    top = job.parts[0] if job.parts else ""
    ok = len(job.parts) == 2 and (
        (top == "jobs" and SLUG.fullmatch(job.name) and len(job.name) <= 60)
        or (top == "reports" and REPORT.fullmatch(job.name) and len(job.name) <= 71))
    if not ok:
        refuse("folder must be the relative path jobs/<slug> or reports/<YYYY-MM-DD>-<slug> "
               "(slug: lowercase a-z, 0-9, '-', at most 60 characters)")
    if not NAME.fullmatch(name):
        refuse("file name must use only letters, digits, '_' and '-' and end in .pdf")
    for part in (Path(top), job, job / name):
        if part.is_symlink():
            refuse(f"{part} is a symlink")
    return job / name


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    """Every redirect hop must pass the same https canva.com check as the first URL."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--job-dir", required=True)
    ap.add_argument("--name", required=True)
    args = ap.parse_args(argv)

    url = check_url(args.url)
    dest = check_dest(args.job_dir, args.name)
    try:
        opener = urllib.request.build_opener(SafeRedirect)
        with opener.open(url, timeout=60) as resp:  # noqa: S310 (host checked above and on every redirect)
            data = resp.read(MAX_BYTES + 1)
    except Exception as exc:  # network errors, HTTP errors, sandbox without network
        print(f"download failed: {exc.__class__.__name__}; download the PDF by hand and pass its path to the checker",
              file=sys.stderr)
        return 4
    if len(data) > MAX_BYTES or not data.startswith(b"%PDF-"):
        refuse("the download is not a PDF of a sensible size")
    dest.parent.mkdir(parents=True, exist_ok=True)
    # a review never changes an existing file (R12): O_EXCL refuses to overwrite in reports/
    keep = os.O_EXCL if dest.parts[0] == "reports" else os.O_TRUNC
    try:
        fd = os.open(dest, os.O_WRONLY | os.O_CREAT | keep | getattr(os, "O_NOFOLLOW", 0), 0o644)
    except FileExistsError:
        refuse(f"{dest} already exists; reviews never overwrite a file (use a new report folder)")
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)
    print(f"saved {dest} ({len(data) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
