#!/usr/bin/env python3
"""Block personal data from reaching the repository.

Usage (run with -I from the repo root):
  python3 -I tools/privacy_scan.py                 # tracked files in the working tree
  python3 -I tools/privacy_scan.py --all-history   # + every blob in history + commit emails
  python3 -I tools/privacy_scan.py --text FILE     # also scan extra text (release notes, descriptions)

What it flags: real-looking emails and phone numbers (fictional ranges and example.com are
allowed), street addresses, Canva edit links and design/page ids, signed export URLs, absolute
home-folder paths, private workspace files committed at the repo root, and every line of a local
deny-list (default ~/.config/canva-cv-tailor/deny.txt or $CV_TAILOR_DENY). PDFs are scanned
including links, annotations, bookmarks, both metadata stores and every object; images are
checked for metadata chunks. Matches are masked in the output so logs stay clean.

Exit code 0 = clean, 1 = findings, 2 = could not verify (e.g. a PDF but no PyMuPDF).
"""
import argparse
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
ALLOWED_EMAIL_DOMAINS = ("example.com", "example.org", "example.net", "users.noreply.github.com")
PHONE = re.compile(r"(?:\+|\b00|\(0|\b0|\(\d{3}\))[\d ()./-]{6,}\d|\b(?:1[-. ])?\d{3}[-. ]\d{3}[-. ]\d{4}\b")
STREET = re.compile(
    r"\b[A-ZÄÖÜ][a-zäöüß]+(?:straße|strasse|str\.)\s*\d+"
    r"|\b\d+\s+[A-Z][a-z]+\s+(?:Street|St\.|Road|Rd\.|Avenue|Ave\.|Lane|Drive|Way)\b"
    r"|\b[A-Z][a-z]+\s+(?:Street|Road|Avenue|Lane)\s+\d+")
def _mixed_case(s):
    return any(c.islower() for c in s) and any(c.isupper() for c in s[2:])


# kind -> (regex, extra predicate on the match)
PATTERNS = {
    "Canva edit link": (re.compile(r"canva\.com/(?:d|design)/[A-Za-z0-9_-]{6,}"), None),
    "Canva design id": (re.compile(r"(?<![A-Za-z0-9])DA[A-Za-z0-9_-]{9}(?![A-Za-z0-9])"), _mixed_case),
    "Canva page id": (re.compile(r"(?<![A-Za-z0-9])PB[A-Za-z0-9_-]{14}(?![A-Za-z0-9])"), _mixed_case),
    "signed export URL": (re.compile(r"export-download\.canva|X-Amz-Signature|X-Amz-Credential"), None),
    "absolute home path": (re.compile(r"/Users/(?!<)[A-Za-z0-9._-]+|/home/(?!<)[a-z0-9._-]+|[A-Z]:\\Users\\"), None),
}
PRIVATE_ROOT_FILES = {"profile.md", "cv-tailor.json", "canva-layout.md", "applications.md"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
SKIP_SELF = {"tools/privacy_scan.py"}  # holds the patterns themselves


def norm(s):
    return unicodedata.normalize("NFKC", s)


def mask(value):
    return value[:3] + "…" if len(value) > 3 else "…"


def digits(s):
    return re.sub(r"\D", "", s)


def fictional_phone(d):
    # UK drama range 020 7946 0000-0999 and US 555-0100..0199
    return "2079460" in d or d[-7:-2] == "55501"


def load_deny(path=None):
    explicit = path or os.environ.get("CV_TAILOR_DENY")
    p = Path(explicit).expanduser() if explicit else Path.home() / ".config" / "canva-cv-tailor" / "deny.txt"
    if not p.exists():
        if explicit:
            raise SystemExit(f"deny-list not found: {p}")
        return []
    entries = [ln.strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    return entries


def allowed_domain(domain):
    return any(domain == d or domain.endswith("." + d) for d in ALLOWED_EMAIL_DOMAINS)


def scan_deny(text, deny):
    """Deny-list matches only: [(line_no, kind, '…')]. Numeric entries match by digits."""
    findings = []
    prepared = []
    for i, entry in enumerate(deny):
        d = digits(entry)
        numeric = len(d) >= 7 and len(d) >= 0.6 * len(re.sub(r"\s", "", entry))
        prepared.append((i + 1, norm(entry).casefold(), d if numeric else None))
    for no, line in enumerate(text.splitlines(), 1):
        low, line_digits = norm(line).casefold(), digits(line)
        for idx, entry, entry_digits in prepared:
            if entry in low or (entry_digits and entry_digits in line_digits):
                findings.append((no, f"deny-list entry #{idx}", "…"))
    return findings


def scan_text(text, deny, raw=False):
    """Return [(line_no, kind, masked_value)].

    raw=True is for binary-ish content (PDF objects, image bytes): phone and street patterns are
    skipped there because number runs in drawing operators would give false alarms.
    """
    text = norm(text)
    findings = scan_deny(text, deny)
    for no, line in enumerate(text.splitlines(), 1):
        for m in EMAIL.finditer(line):
            domain = m.group(1).lower()
            if not allowed_domain(domain) and "noreply" not in m.group(0).lower():
                findings.append((no, "email", mask(m.group(0))))
        for kind, (pat, keep) in PATTERNS.items():
            for m in pat.finditer(line):
                if keep is None or keep(m.group(0)):
                    findings.append((no, kind, mask(m.group(0))))
        if raw:
            continue
        for m in PHONE.finditer(line):
            d = digits(m.group(0))
            if 8 <= len(d) <= 15 and not fictional_phone(d):
                findings.append((no, "phone number", mask(m.group(0))))
        for m in STREET.finditer(line):
            if "Example" not in m.group(0):
                findings.append((no, "street address", mask(m.group(0))))
    return findings


def printable_runs(data):
    return "\n".join(r.decode("ascii") for r in re.findall(rb"[\x20-\x7e]{6,}", data))


def image_metadata(name, data):
    """Return a reason if the image carries metadata a person cannot see by looking at it."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        pos = 8
        while pos + 8 <= len(data):
            length = int.from_bytes(data[pos:pos + 4], "big")
            kind = data[pos + 4:pos + 8]
            if kind in (b"tEXt", b"zTXt", b"iTXt", b"eXIf"):
                return f"PNG {kind.decode()} metadata chunk"
            pos += 12 + length
        return None
    if data[:2] == b"\xff\xd8":
        pos = 2
        while pos + 4 <= len(data) and data[pos] == 0xFF:
            marker = data[pos + 1]
            if marker in (0xE1, 0xED):
                return "JPEG EXIF/XMP/IPTC segment"
            if marker == 0xDA:
                break
            pos += 2 + int.from_bytes(data[pos + 2:pos + 4], "big")
        return None
    return "image type not checked for metadata (use PNG or JPEG without metadata)"


def pdf_texts(data):
    """Yield (where, text, raw) for everything a PDF can hide text in. Raises ImportError without PyMuPDF.

    Covers page text (also outside the visible page), links, annotations, bookmarks, both metadata
    stores, and every object and decoded stream in the file (raw=True). Embedded files and images
    are yielded as markers for the caller.
    """
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    doc = fitz.open(stream=data, filetype="pdf")
    flags = fitz.TEXTFLAGS_TEXT & ~fitz.TEXT_MEDIABOX_CLIP
    for i, page in enumerate(doc):
        yield f"page {i + 1} text", page.get_text("text", flags=flags, clip=fitz.INFINITE_RECT()), False
        yield f"page {i + 1} links", "\n".join(l.get("uri", "") or "" for l in page.get_links()), False
        for annot in page.annots() or []:
            info = annot.info or {}
            yield f"page {i + 1} annotation", "\n".join(str(v) for v in info.values() if v), False
        if page.get_images():
            yield f"page {i + 1} images", "\0IMAGES", False
    yield "bookmarks", "\n".join(str(entry[1]) for entry in doc.get_toc()), False
    yield "metadata", "\n".join(f"{k}: {v}" for k, v in (doc.metadata or {}).items() if v), False
    yield "XMP metadata", doc.get_xml_metadata() or "", False
    if doc.embfile_count():
        yield "embedded files", "\0EMBEDDED", False
    for x in range(1, doc.xref_length()):
        try:
            yield f"object {x}", doc.xref_object(x, compressed=True), True
            if doc.xref_is_stream(x):
                stream = doc.xref_stream(x) or b""
                yield f"object {x} stream", printable_runs(stream), True
        except Exception:  # damaged object: report it rather than skip silently
            yield f"object {x}", "\0UNREADABLE", False


def scan_blob(name, data, deny, report):
    ext = Path(name).suffix.lower()
    for no, kind, val in scan_text(name + "\n" + re.sub(r"[_/]", " ", name), deny):
        report["findings"].append(f"file name {name!r}: {kind} {val}")
    if name in SKIP_SELF:  # the scanner's own patterns: deny-list only
        for no, kind, val in scan_deny(data.decode("utf-8", "replace"), deny):
            report["findings"].append(f"{name}:{no}: {kind} {val}")
        return
    if ext in IMAGE_EXT:
        report["images"].add(name)
        reason = image_metadata(name, data)
        if reason:
            report["unverified"].append(f"{name}: {reason}; strip it before committing")
        for no, kind, val in scan_text(printable_runs(data), deny, raw=True):
            report["findings"].append(f"{name} (image bytes): {kind} {val}")
        return
    if ext == ".pdf" or data[:5] == b"%PDF-":
        if data.count(b"%%EOF") > 1:
            report["findings"].append(f"{name}: PDF has incremental updates (older text may hide in it); re-save it clean")
        try:
            seen = set()
            for where, text, raw in pdf_texts(data):
                if text == "\0IMAGES":
                    report["images"].add(f"{name} ({where})")
                    continue
                if text in ("\0EMBEDDED", "\0UNREADABLE"):
                    report["unverified"].append(f"{name}: {where} cannot be scanned")
                    continue
                for no, kind, val in scan_text(text, deny, raw=raw):
                    key = (kind, val, raw)
                    if raw and key in seen:
                        continue
                    seen.add(key)
                    report["findings"].append(f"{name} ({where}) line {no}: {kind} {val}")
        except ImportError:
            report["unverified"].append(f"{name}: PyMuPDF missing, PDF not scanned")
        return
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        report["unverified"].append(f"{name}: binary or non-UTF-8 file cannot be scanned; remove it or review it by hand")
        return
    for no, kind, val in scan_text(text, deny):
        report["findings"].append(f"{name}:{no}: {kind} {val}")


def git(root, *args, binary=False):
    out = subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)
    return out.stdout if binary else out.stdout.decode("utf-8", "replace")


def scan_repo(root, deny, all_history=False, extra_texts=()):
    root = Path(root)
    report = {"findings": [], "images": set(), "unverified": [], "checked": 0}
    tracked = [p for p in git(root, "ls-files", "-z").split("\0") if p]
    for rel in tracked:
        if ("/" not in rel and rel in PRIVATE_ROOT_FILES) or rel.startswith("jobs/"):
            report["findings"].append(f"{rel}: private workspace file is tracked")
        path = root / rel
        if path.is_file():
            scan_blob(rel, path.read_bytes(), deny, report)
            report["checked"] += 1
    if all_history:
        seen = set()
        for commit in git(root, "rev-list", "--all").split():
            for row in git(root, "ls-tree", "-r", "-z", commit).split("\0"):
                if not row:
                    continue
                meta, rel = row.split("\t", 1)
                kind, sha = meta.split()[1], meta.split()[2]
                if kind != "blob" or (sha, rel) in seen:
                    continue
                seen.add((sha, rel))
                scan_blob(rel, git(root, "cat-file", "-p", sha, binary=True), deny, report)
                report["checked"] += 1
        emails = set(git(root, "log", "--all", "--format=%ae%n%ce").split())
        emails |= set(git(root, "for-each-ref", "refs/tags", "--format=%(taggeremail)").replace("<", " ").replace(">", " ").split())
        for email in emails:
            if "noreply" not in email and not allowed_domain(email.rpartition("@")[2].lower()):
                report["findings"].append(f"commit/tag author email is not a noreply address: {mask(email)}")
        messages = git(root, "log", "--all", "--format=%B%x00").split("\0")
        messages += git(root, "for-each-ref", "refs/tags", "--format=%(contents)%00").split("\0")
        for msg_no, msg in enumerate(messages):
            for no, kind, val in scan_text(msg, deny):
                report["findings"].append(f"commit/tag message #{msg_no + 1} line {no}: {kind} {val}")
    for extra in extra_texts:
        for no, kind, val in scan_text(Path(extra).read_text(encoding="utf-8"), deny):
            report["findings"].append(f"{extra}:{no}: {kind} {val}")
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--all-history", action="store_true")
    ap.add_argument("--deny")
    ap.add_argument("--text", action="append", default=[])
    args = ap.parse_args(argv)

    deny = load_deny(args.deny)
    report = scan_repo(args.root, deny, args.all_history, args.text)
    for line in sorted(set(report["findings"])):
        print("FINDING", line)
    for line in report["unverified"]:
        print("NOT VERIFIED", line)
    if report["images"]:
        print(f"REVIEW BY EYE ({len(report['images'])} image(s) cannot be text-scanned):", ", ".join(sorted(report["images"])))
    print(f"privacy_scan: {report['checked']} file(s)/blob(s) checked, deny-list entries: {len(deny)}, "
          f"findings: {len(set(report['findings']))}")
    if report["findings"]:
        return 1
    return 2 if report["unverified"] else 0


if __name__ == "__main__":
    sys.exit(main())
