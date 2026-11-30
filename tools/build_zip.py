#!/usr/bin/env python3
"""Build the Claude chat upload zip from git-tracked skill files only.

Usage (from the repo root):
  python3 -I tools/build_zip.py            # writes dist/tailor-cv-<version>.zip
  python3 -I tools/build_zip.py --check    # validate frontmatter and zip layout, write nothing

The zip is built from the files committed at HEAD (never from uncommitted edits), with the
skill folder `tailor-cv/` at its root (required by Claude's skill upload), fixed timestamps and
sorted entries, so the same commit always gives the same bytes.
"""
import argparse
import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

SKILL = "tailor-cv"
SKILL_DIR = f"skills/{SKILL}"
ALLOWED_KEYS = {"name", "description", "license", "metadata"}
FIXED_TIME = (1980, 1, 1, 0, 0, 0)


def frontmatter(text):
    """Parse the simple YAML frontmatter used by SKILL.md (top-level scalars + one nested map)."""
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with '---'")
    block = text[4:text.index("\n---", 4)]
    data, current = {}, None
    for line in block.splitlines():
        if not line.strip():
            continue
        if line.startswith((" ", "\t")):
            if current is None:
                raise ValueError(f"indented line without parent: {line!r}")
            key, _, value = line.strip().partition(":")
            data[current][key.strip()] = value.strip().strip('"')
            continue
        key, _, value = line.partition(":")
        key, value = key.strip(), value.strip()
        if value.startswith("'") or (": " in value and not value.startswith('"')):
            raise ValueError(f"{key}: use double quotes for values with ': ' and never single quotes")
        if value:
            data[key], current = value.strip('"'), None
        else:
            data[key], current = {}, key
    return data


def validate_skill(skill_md: Path):
    """Return a list of problems with SKILL.md (empty = valid)."""
    text = skill_md.read_text(encoding="utf-8")
    problems = []
    try:
        fm = frontmatter(text)
    except ValueError as exc:
        return [str(exc)]
    extra = set(fm) - ALLOWED_KEYS
    if extra:
        problems.append(f"frontmatter keys not accepted by Claude chat uploads: {sorted(extra)}")
    name, desc = fm.get("name", ""), fm.get("description", "")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64:
        problems.append("name must be 1-64 lowercase letters, digits and single hyphens")
    if name != skill_md.parent.name:
        problems.append(f"name {name!r} must match folder {skill_md.parent.name!r}")
    if "claude" in name or "anthropic" in name:
        problems.append("name must not contain 'claude' or 'anthropic'")
    if not desc or len(desc) > 200:
        problems.append(f"description must be 1-200 characters (is {len(desc)})")
    if "Use when" not in desc:
        problems.append("description should say 'Use when …'")
    if "<" in desc or ">" in desc:
        problems.append("description must not contain angle brackets")
    lines = text.count("\n") + 1
    if lines > 100:
        problems.append(f"SKILL.md has {lines} lines (keep it at or under 100)")
    refs = set(re.findall(r"`([\w./-]+\.(?:md|py|json))`", text))
    for ref in sorted(refs):
        if "/" in ref and not ref.startswith(SKILL_PREFIXES):
            continue  # workspace paths such as jobs/<slug>/...
        if not (skill_md.parent / ref).exists() and ref not in WORKSPACE_FILES:
            problems.append(f"SKILL.md references missing file {ref}")
    commands = skill_md.parent / "commands"
    if commands.is_dir():
        for cmd in sorted(commands.glob("*.md")):
            if f"commands/{cmd.name}" not in refs:
                problems.append(f"commands/{cmd.name} is not in the SKILL.md Commands table")
    return problems


SKILL_PREFIXES = ("scripts/", "templates/", "commands/")


WORKSPACE_FILES = {"cv-tailor.json", "profile.md", "canva-layout.md", "applications.md", "draft.txt",
                   "keywords.json", "content.md", "analysis.md", "jd.md"}


def tracked_files(root: Path):
    out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", SKILL_DIR],
                         check=True, capture_output=True).stdout.decode()
    return sorted(p for p in out.split("\0") if p)


def committed_files(root: Path, ref="HEAD"):
    """[(path, blob bytes)] for the skill folder at `ref`."""
    out = subprocess.run(["git", "-C", str(root), "ls-tree", "-r", "-z", ref, SKILL_DIR],
                         check=True, capture_output=True).stdout.decode()
    files = []
    for row in filter(None, out.split("\0")):
        meta, rel = row.split("\t", 1)
        sha = meta.split()[2]
        blob = subprocess.run(["git", "-C", str(root), "cat-file", "-p", sha], check=True, capture_output=True).stdout
        files.append((rel, blob))
    return sorted(files)


def dirty(root: Path):
    return subprocess.run(["git", "-C", str(root), "status", "--porcelain", SKILL_DIR],
                          check=True, capture_output=True, text=True).stdout.strip()


def build(root: Path, ref="HEAD") -> bytes:
    files = committed_files(root, ref)
    if not files:
        raise SystemExit(f"no committed files under {SKILL_DIR} at {ref}")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel, blob in files:
            arc = SKILL + "/" + rel[len(SKILL_DIR) + 1:]
            info = zipfile.ZipInfo(arc, FIXED_TIME)
            info.external_attr = (0o755 if rel.endswith(".py") else 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, blob)
    return buf.getvalue()


def check_zip(data: bytes):
    problems = []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = zf.namelist()
    if f"{SKILL}/SKILL.md" not in names:
        problems.append("zip lacks tailor-cv/SKILL.md")
    for n in names:
        if not n.startswith(SKILL + "/"):
            problems.append(f"entry outside {SKILL}/: {n}")
        if Path(n).name in {".DS_Store", "profile.md", "cv-tailor.json", "canva-layout.md"} and "/templates/" not in n:
            problems.append(f"private or junk file in zip: {n}")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()

    problems = validate_skill(root / SKILL_DIR / "SKILL.md")
    data = build(root)
    problems += check_zip(data)
    for p in problems:
        print("PROBLEM", p)
    if problems:
        return 1
    version = json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    if dirty(root):
        print(f"NOTE: uncommitted changes under {SKILL_DIR} are NOT in the zip (it is built from HEAD)")
    if args.check:
        print(f"OK: {SKILL}-{version}.zip would contain {len(committed_files(root))} files")
        return 0
    out = root / "dist" / f"{SKILL}-{version}.zip"
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(data)
    print(f"wrote {out.relative_to(root)} ({len(data) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
