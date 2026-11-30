#!/usr/bin/env python3
"""G11: every finding in a "whats missing" report traces to the user's profile, or is a question.

Usage (always run Python with -I):
  python3 -I check_report.py report.md profile.md [--keywords keywords.json]

Rules (each break is a FAIL):
- Findings live in tables, and every table has a "Profile ID" column. A list item outside a table
  ("- …", "* …", "1. …") is unchecked text, so it fails.
- Each ID in that column (W1-2, P1, J-W6, P-CT, §4 …) must exist in profile.md: the first cell of a
  table whose first header is "ID", or "§N" for a "## N." section.
- A row without an ID ("", "-" or "—") must be a question: its last cell ends with "?".
- Unconfirmed facts only in questions: an ID whose profile row is marked ❓ with no ✅ or 📄
  (keyword columns ignored), and any row that names an unconfirmed item: the first cell of a ❓-only
  row in a table such as languages or certificates (not "ID" or "Field" tables), a "Tier C" or
  "Not claimed" skill, or (with --keywords) a gap term from the posting.

Exit code 0 = PASS, 1 = at least one FAIL, 3 = usage error.
"""
import json
import re
import sys
from pathlib import Path

ID_RE = re.compile(r"§\d+|\b[A-Z][A-Za-z0-9]*-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*\b|\b[A-Z]{1,3}\d+(?:-\d+)?\b")
LIST_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\S")
ID_HEADERS = {"profile id", "profile ids", "profile id(s)"}


def cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def tables(text):
    """[(header cells, [row cells, ...])] for every Markdown table in `text`."""
    out, current, fence = [], None, False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            fence = not fence
        if not fence and line.strip().startswith("|"):
            row = cells(line)
            if current is None:
                current = (row, [])
                out.append(current)
            elif not all(re.fullmatch(r":?-{3,}:?", c) for c in row if c):
                current[1].append(row)
        else:
            current = None
    return out


def list_lines(text):
    fence, found = False, []
    for no, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            fence = not fence
        elif not fence and LIST_RE.match(line):
            found.append((no, line.strip()))
    return found


def status_cells(header, row):
    """Row cells without keyword columns: a ✅ next to a keyword does not confirm the fact."""
    return [c for h, c in zip(header, row) if not re.search(r"\bkw\b|keyword", h, re.I)] + row[len(header):]


def unconfirmed(cell_text):
    return "❓" in cell_text and "✅" not in cell_text and "📄" not in cell_text


def profile_ids(text):
    """{id: unconfirmed?} from profile.md."""
    ids = {}
    for header, rows in tables(text):
        if header and header[0].strip().lower() == "id":
            for row in rows:
                if row and row[0]:
                    ids[row[0]] = unconfirmed("|".join(status_cells(header, row)))
    for m in re.finditer(r"^## (\d+)\.", text, re.M):
        ids[f"§{m.group(1)}"] = False
    return ids


def sections(text):
    """{"§N": section text} for every "## N." heading."""
    parts = re.split(r"^## (\d+)\.", text, flags=re.M)
    return {f"§{parts[i]}": parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def field_terms(text):
    """{"§N": labels of ❓-only rows in that section's "Field" tables (Availability, …)}. Field labels
    are generic words, so they only block rows that cite that section."""
    out = {}
    for sec, body in sections(text).items():
        for header, rows in tables(body):
            if header and header[0].strip().lower() == "field":
                for row in rows:
                    if row and row[0] and unconfirmed("|".join(row[1:])):
                        out.setdefault(sec, set()).add(re.sub(r"\s*\(.*?\)", "", row[0]).strip())
    return out


def unconfirmed_terms(text):
    """Items the profile marks as not usable anywhere: ❓-only rows of tables such as languages or
    certificates (first cell), Tier C and Not claimed skills."""
    terms = set()
    for header, rows in tables(text):
        if header and header[0].strip().lower() in ("id", "field"):
            continue  # ID rows are checked through their IDs; Field labels through field_terms()
        for row in rows:
            if row and row[0] and unconfirmed("|".join(row[1:])):
                terms.add(re.sub(r"\s*\(.*?\)", "", row[0]).strip())
    for m in re.finditer(r"^\s*[-*]\s+\*\*(?:Tier C|Not claimed)[^*]*\*\*[^:]*:(.*)$", text, re.M | re.I):
        for item in re.split(r",(?![^(]*\))", re.sub(r"\(.*?\)", "", m.group(1))):
            item = item.strip().strip(".").strip()
            if 1 < len(item) <= 40:
                terms.add(item)
    return {t for t in terms if t}


def mentions(text, term):
    return re.search(r"(?<![\w])" + re.escape(term) + r"(?![\w])", text, re.I) is not None


def check(report_text, profile_text, gap_terms=()):
    ids = profile_ids(profile_text)
    blocked = unconfirmed_terms(profile_text) | {t for t in gap_terms if t}
    by_section = field_terms(profile_text)
    results, checked = [], 0
    for no, line in list_lines(report_text):
        results.append(("FAIL", "list item outside a table (findings go in a table with a Profile ID column)",
                        f"line {no}: {line[:50]}"))
    for header, rows in tables(report_text):
        cols = [c.lower() for c in header]
        col = next((n for n, c in enumerate(cols) if c in ID_HEADERS), None)
        if col is None:
            results.append(("FAIL", "table without a 'Profile ID' column", " | ".join(header)[:60]))
            continue
        for row in rows:
            checked += 1
            cell = row[col] if col < len(row) else ""
            found = ID_RE.findall(cell)
            question = bool(row) and row[-1].rstrip().endswith("?")
            label = (row[0] if row and col != 0 else cell)[:60] or "(empty row)"
            unknown = [i for i in found if i not in ids]
            not_ok = [i for i in found if ids.get(i)]
            scoped = set().union(*(by_section.get(i, set()) for i in found)) if found else set()
            named = sorted(t for t in blocked | scoped if mentions(" ".join(row), t))
            if unknown:
                results.append(("FAIL", f"unknown profile ID {', '.join(unknown)}", label))
            elif not question and not_ok:
                results.append(("FAIL", f"ID {', '.join(not_ok)} is ❓ in the profile: ask, do not claim", label))
            elif not question and named:
                results.append(("FAIL", f"names {', '.join(named)}, which the profile or posting marks as "
                                        "unconfirmed, not claimed or a gap: ask, do not claim", label))
            elif not found and not question:
                results.append(("FAIL", "no profile ID and not a question", label))
    if checked == 0:
        results.append(("FAIL", "no table with a 'Profile ID' column", "the report must use one"))
    return results, checked


def gap_terms_from(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for entry in data.get("gaps", []) if isinstance(data, dict) else []:
        out.extend([entry] if isinstance(entry, str) else entry)
    return out


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    keywords, flag = None, "--keywords" in argv
    if flag:
        i = argv.index("--keywords")
        keywords = argv[i + 1] if i + 1 < len(argv) else None
        del argv[i:i + 2]
    files = argv + ([keywords] if keywords else [])
    if len(argv) != 2 or (flag and not keywords) or not all(Path(a).is_file() for a in files):
        print("usage: check_report.py report.md profile.md [--keywords keywords.json] (files must exist)",
              file=sys.stderr)
        return 3
    report, profile = (Path(a).read_text(encoding="utf-8") for a in argv)
    results, checked = check(report, profile, gap_terms_from(keywords) if keywords else ())
    for status, what, where in results:
        print(f"[{status}] G11 {what}: {where}")
    fails = sum(1 for r in results if r[0] == "FAIL")
    if not fails:
        print(f"[PASS] G11 every row traces to the profile or is a question: {checked} row(s)")
    print(f"RESULT: {'FAIL' if fails else 'PASS'} ({fails} fail, 0 warn)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
