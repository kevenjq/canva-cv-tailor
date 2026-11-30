#!/usr/bin/env python3
"""Deterministic QA for a one-page CV (gates G1, G2, G4-G7 and G10 in rules.md).

Usage (always run Python with -I):
  python3 -I check_cv.py CV.pdf    --keywords keywords.json   # exported PDF: all checks
  python3 -I check_cv.py draft.txt --keywords keywords.json   # draft text: content checks only
  python3 -I check_cv.py CV.pdf    --layout-only              # layout and integrity checks only
  python3 -I check_cv.py CV.pdf    --dump-text                # print the raw text stream and exit
  python3 -I check_cv.py new.pdf   --same-structure ref.pdf --headings "Profile|Experience|Education"
                                                              # G10: structure kept (stay-true)

Options (CLI flags override --settings, which overrides the defaults):
  --settings cv-tailor.json   read defaults from the "checks" object of the user's settings
                              (and "cv_language" from its top level)
  --links mailto:,linkedin.com,github.com   link targets that must be live in the PDF
  --phone required|optional|off             whether a phone number must appear
  --order "summary,skills,experience,projects,education|certifications|languages"
                                            expected section order; '|' joins equal ranks
  --min-font 9   --margin 28
  --date-style mon-yyyy|month-yyyy|mm/yyyy  the one date style the CV uses (default mon-yyyy);
                                            mm/yyyy also allows dd.mm.yyyy (birth or signature date)
  --cv-language en|de                       de also flags German first-person words

G10 (structure kept), PDF only:
  --same-structure ref.pdf   the reference export (template page) to compare against
  --headings-from FILE       read the headings (and optional sections) from canva-layout.md
                             ("## Structure") or a template's settings.json; preferred, because
                             design text never goes on a command line
  --headings "A|B|C"         the exact heading texts, for tests and manual runs
                             (no headings, or fewer than 2 found in the reference: G10 fails)
  --optional-sections "B"    headings that may be missing from the new PDF
  --entries                  also compare entry titles (all-bold lines) and bullets (lines that start
                             with a list marker) per section; "not identifiable" is a WARN, never a PASS

German and Harvard-style heading names are recognised only with a non-English CV language, a
non-default date style or an order that names "activities", so default output matches v0.1.0.

keywords.json
  {
    "must_have":    ["Java", ["React", "React.js"], "PostgreSQL"],  # the profile supports these
    "nice_to_have": ["Jira"],
    "top":          ["Java", "React"],                             # top posting keywords
    "gaps":         ["Kubernetes"]                                 # posting asks, user lacks: must NOT appear
  }
Each entry is a string or a list of aliases. Avoid single-letter terms.

Exit code 0 = no FAIL, 1 = at least one FAIL, 2 = PDF checks could not run (PyMuPDF
missing), 3 = usage error (bad option or input). WARN never fails the run.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

BANNED = [
    r"passionate", r"motivated", r"hard[- ]?working", r"team player", r"detail[- ]oriented",
    r"dynamic(?!\s+(?:pricing|ui|data|rendering|content|forms?)\b)", r"results[- ]driven", r"go[- ]getter", r"self[- ]starter", r"proven ability",
    r"versatile", r"cutting[- ]edge", r"innovative", r"keen interest", r"eager to",
    r"seeking an opportunity", r"spearhead\w*", r"leverag\w*", r"utili[sz]\w*", r"seamless\w*",
    r"robust", r"synergy", r"state[- ]of[- ]the[- ]art", r"various", r"numerous", r"extensive\w*",
    r"etc\.?", r"responsible for", r"worked on", r"helped", r"assisted", r"involved in",
    r"participated in", r"tasked with",
]
FIRST_PERSON = r"\b(?:I|I'm|I've|my|me)\b"
FIRST_PERSON_DE = r"\b(?:ich|mein|meine|meinen|meinem|meiner|meines|mich|mir)\b"
CONTRACTION = r"\b\w+(?:n't|'re|'ve|'ll|'m)\b"
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")


def norm(text):
    """Normalise a line for heading matching: NFC, casefold, '&' -> 'and', single spaces, no trailing colon."""
    text = unicodedata.normalize("NFC", text).strip().rstrip(":").casefold().replace("&", "and")
    return re.sub(r"\s+", " ", text)


# v0.1.0 heading names: the only ones used unless extended names are switched on (see extended_names()),
# so default output stays identical to v0.1.0.
_BASE_HEADINGS = {
    "summary": {"summary", "personal summary", "professional summary", "profile", "profile summary",
                "career summary", "about", "about me", "personal profile", "professional profile",
                "objective", "career objective", "summary of qualifications"},
    "skills": {"skills", "technical skills", "tech skills", "core skills", "key skills", "skills summary",
               "core competencies", "competencies", "technologies", "tech stack", "it skills",
               "skills and tools", "technical skills and tools"},
    "experience": {"work experience", "experience", "professional experience", "employment history",
                   "work history", "employment", "relevant experience", "career history"},
    "projects": {"projects", "selected projects", "personal projects", "key projects", "academic projects",
                 "side projects"},
    "education": {"education", "academic background", "qualifications", "academic qualifications",
                  "education and training"},
    "certifications": {"certifications", "certificates", "licences", "licenses", "certifications and licences",
                       "certifications and licenses", "courses", "certificates and courses"},
    "languages": {"languages", "language skills"},
    "activities": set(),
    # recognised as headings, never part of the order check
    "other": {"volunteering", "volunteer experience", "awards", "honours", "honors", "achievements",
              "interests", "hobbies", "publications", "references", "soft skills"},
}
# v0.2.0: German and Harvard-style names, used for a non-English CV, a non-default date style or an
# order that names "activities" (the template settings do all three as needed).
_EXTRA_HEADINGS = {
    "summary": {"kurzprofil", "profil"},
    "skills": {"skills and interests", "kenntnisse", "it-kenntnisse", "edv-kenntnisse", "it- und edv-kenntnisse",
               "kenntnisse und fähigkeiten", "fähigkeiten"},
    "experience": {"berufserfahrung", "berufliche erfahrung", "praktische erfahrung", "praktische erfahrungen"},
    "projects": {"projekte"},
    "education": {"ausbildung", "studium", "bildungsweg", "akademischer werdegang", "schulbildung"},
    "certifications": {"weiterbildung", "weiterbildungen", "zertifikate"},
    "languages": {"sprachen", "sprachkenntnisse"},
    "activities": {"leadership and activities", "activities and leadership", "activities", "leadership",
                   "extracurricular activities"},
    "other": {"interessen", "hobbys", "persönliche daten", "persönliche angaben", "ehrenamt",
              "ehrenamtliches engagement", "interessen und engagement", "auslandserfahrung"},
}
HEADINGS_BASE = {name: {norm(n) for n in names} for name, names in _BASE_HEADINGS.items()}
HEADINGS = {name: HEADINGS_BASE[name] | {norm(n) for n in _EXTRA_HEADINGS[name]} for name in HEADINGS_BASE}
RANKABLE = [name for name in HEADINGS if name != "other"]
DEFAULT_RANKS = {"summary": 0, "skills": 1, "experience": 2, "projects": 3,
                 "education": 4, "certifications": 4, "languages": 4}
REQUIRED_HEADINGS = ("summary", "experience", "education")
DEFAULT_LINKS = ["mailto:", "linkedin.com", "github.com"]
LINK_NAMES = {"mailto:": "email", "linkedin.com": "LinkedIn", "github.com": "GitHub"}

EMAIL_RE = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+\.[\w.]+")
MAX_LINES = 1500  # a one-page CV has far fewer; protects the quadratic overlap check
# international (+…/00…), national trunk prefix (0…), or US style "(555) …" / "415-555-0100"
PHONE_RE = re.compile(r"(?:\+|\b00|\(0|\b0|\(\d{3}\))[\d ()./-]{6,}\d|\b(?:1[-. ])?\d{3}[-. ]\d{3}[-. ]\d{4}\b")


USAGE_ERROR = 3


def usage_error(msg):
    print(f"usage error: {msg}", file=sys.stderr)
    raise SystemExit(USAGE_ERROR)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        usage_error(message)


def aliases(entry):
    return [entry] if isinstance(entry, str) else list(entry)


def term_regex(alias):
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(alias) + r"(?![A-Za-z0-9])", re.I)


def lines_with(entry, texts):
    pats = [term_regex(a) for a in aliases(entry)]
    return [i for i, t in enumerate(texts) if any(p.search(t) for p in pats)]


def heading_of(text, ranks=DEFAULT_RANKS, extended=False):
    """Return (section, rank) for a heading line; rank is None for unranked sections.
    extended=True also knows the German and Harvard-style names (see extended_names())."""
    key = norm(text)
    table = HEADINGS if extended else HEADINGS_BASE
    for name, names in table.items():
        if key in names:
            return name, ranks.get(name)
    return None


def extended_names(ranks, date_style, language):
    """German and Harvard-style heading names apply only when the settings ask for them."""
    return language != "en" or date_style != "mon-yyyy" or "activities" in ranks


def find_phone(text):
    for m in PHONE_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 8 <= len(digits) <= 15:
            return m.group(0)
    return None


def parse_order(spec):
    """'a,b,c|d' or ['a', 'b', ['c', 'd']] -> {section: rank}."""
    groups = spec.split(",") if isinstance(spec, str) else spec
    ranks = {}
    for rank, group in enumerate(groups):
        names = group.split("|") if isinstance(group, str) else group
        for name in names:
            name = name.strip()
            if name not in RANKABLE:
                usage_error(f"unknown section in order: {name!r} (use: {', '.join(RANKABLE)})")
            ranks[name] = rank
    return ranks


MONTHS_EN = r"(?:January|February|March|April|June|July|August|September|October|November|December)"
DATE_STYLES = {
    # style: (label, {name: pattern that must NOT appear}, hyphen-range pattern)
    "mon-yyyy": ("Mon YYYY", {
        "full month name": r"\b" + MONTHS_EN + r"\s+\d{4}",
        "dd.mm.yyyy": r"\b\d{1,2}\.\d{1,2}\.\d{4}\b",
        "mm.yyyy": r"\b\d{2}\.\d{4}\b",
        "mm/yyyy": r"\b\d{1,2}/\d{4}\b",
        "iso date": r"\b\d{4}-\d{2}(?:-\d{2})?\b",
    }, r"\d{4}\s*-\s*(?:[A-Z][a-z]{2}\b|Present)"),
    "month-yyyy": ("Month YYYY", {
        "abbreviated month": r"\b(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.?\s+\d{4}",
        "German month name": r"\b(?:Januar|Jänner|Februar|März|Mai|Juni|Juli|Oktober|Dezember)\s+\d{4}",
        "dd.mm.yyyy": r"\b\d{1,2}\.\d{1,2}\.\d{4}\b",
        "mm.yyyy": r"\b\d{2}\.\d{4}\b",
        "mm/yyyy": r"\b\d{1,2}/\d{4}\b",
        "iso date": r"\b\d{4}-\d{2}(?:-\d{2})?\b",
    }, r"\d{4}\s*-\s*(?:[A-Z][a-z]+\b|Present)"),
    "mm/yyyy": ("MM/YYYY", {
        "month name": r"\b(?:Jan(?:uary|uar)?|Jän(?:ner)?|Feb(?:ruary|ruar)?|Mar(?:ch)?|März|Apr(?:il)?|Ma[iy]|June?|Juni|"
                      r"July?|Juli|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Okt(?:ober)?|Nov(?:ember)?|"
                      r"Dec(?:ember)?|Dez(?:ember)?)\.?\s+\d{4}",
        "dd/mm/yyyy": r"\b\d{1,2}/\d{1,2}/\d{4}\b",
        "m/yyyy (use two digits)": r"(?<![\d/])\d/\d{4}\b",
        "mm.yyyy": r"(?<![\d.])\d{2}\.\d{4}\b",
        "iso date": r"\b\d{4}-\d{2}(?:-\d{2})?\b",
    }, r"\d{2}/\d{4}\s*-\s*(?:\d{2}/\d{4}|(?i:heute|present))"),
}


def check_content(texts, kw, res, date_style="mon-yyyy", language="en"):
    add = lambda *r: res.append(r)  # noqa: E731
    full = "\n".join(texts)

    must = kw.get("must_have", [])
    missing, found = [], 0
    for entry in must:
        hits = lines_with(entry, texts)
        if hits:
            found += 1
        else:
            missing.append(aliases(entry)[0])
    if must:
        pct = 100 * found / len(must)
        add("PASS" if pct >= 80 else "FAIL", "G2 must-have coverage",
            f"{found}/{len(must)} = {pct:.0f}% (need >= 80%)" + (f"; missing: {', '.join(missing)}" if missing else ""))

    weak = []
    for entry in kw.get("top", []):
        n = len(lines_with(entry, texts))
        if n < 2:
            weak.append(f"{aliases(entry)[0]} (in {n} line{'s' if n != 1 else ''})")
    if kw.get("top"):
        add("FAIL" if weak else "PASS", "G2 top keywords in >= 2 places",
            "; ".join(weak) if weak else "all top keywords appear in at least 2 lines")

    stuffed = [aliases(e)[0] for e in must if len(lines_with(e, texts)) > 5]
    add("WARN" if stuffed else "PASS", "G2 keyword stuffing (> 5 lines)", ", ".join(stuffed) or "none")

    gap_hits = [aliases(e)[0] for e in kw.get("gaps", []) if lines_with(e, texts)]
    add("FAIL" if gap_hits else "PASS", "G1 unsupported claims (GAP terms present)",
        ", ".join(gap_hits) or "no GAP term appears")

    banned = sorted({m.group(0).lower() for p in BANNED for m in re.finditer(r"\b" + p + r"\b", full, re.I)})
    first = sorted({m.group(0) for m in re.finditer(FIRST_PERSON, full)})
    if language == "de":
        first = sorted(set(first) | {m.group(0) for m in re.finditer(FIRST_PERSON_DE, full, re.I)})
    contr = sorted({m.group(0) for m in re.finditer(CONTRACTION, full)})
    problems = []
    if banned:
        problems.append("banned: " + ", ".join(banned))
    if first:
        problems.append("first person: " + ", ".join(first))
    if contr:
        problems.append("contractions: " + ", ".join(contr))
    if "!" in full:
        problems.append("exclamation mark")
    if EMOJI.search(full):
        problems.append("emoji")
    add("FAIL" if problems else "PASS", "G4 banned language", "; ".join(problems) or "0 hits")

    label, bad_dates, hyphen_range = DATE_STYLES[date_style]
    found_bad = [name for name, p in bad_dates.items() if re.search(p, full, re.I)]
    add("FAIL" if found_bad else "PASS", f"G7 date format ({label} only)",
        ("found: " + ", ".join(found_bad)) if found_bad else f"only '{label}' style")
    soft = []
    if re.search(r"\bCurrent\b", full, re.I):
        soft.append("'Current' (use 'Present')")
    if re.search(hyphen_range, full):
        soft.append("hyphen in date range (use en dash)")
    add("WARN" if soft else "PASS", "G7 date range style", "; ".join(soft) or "ok")
    return res


def load_pdf_lib():
    try:
        import pymupdf as lib
    except ImportError:
        try:
            import fitz as lib  # PyMuPDF < 1.24
        except ImportError:
            return None
    return lib


def extract_lines(fitz, page):
    lines, blocks = [], []
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") != 0:
            continue
        blk = []
        for ln in b["lines"]:
            spans = [s for s in ln["spans"] if s["text"].strip()]
            if not spans:
                continue
            rec = {
                "text": "".join(s["text"] for s in ln["spans"]).strip(),
                "bbox": fitz.Rect(ln["bbox"]),
                "min": min(s["size"] for s in spans),
                "fonts": {s["font"] for s in spans},
            }
            lines.append(rec)
            blk.append(rec)
        if blk:
            blocks.append(blk)
    return lines, blocks


def check_pdf(fitz, path, kw, opts, res):
    add = lambda *r: res.append(r)  # noqa: E731
    min_font, margin, ranks = opts["min_font"], opts["margin"], opts["ranks"]

    doc = fitz.open(path)
    add("PASS" if len(doc) == 1 else "FAIL", "G5 exactly 1 page", f"{len(doc)} page(s)")
    page = doc[0]
    W, H = page.rect.width, page.rect.height

    lines, blocks = extract_lines(fitz, page)
    stream = [l["text"] for l in lines]
    visual = [l["text"] for l in sorted(lines, key=lambda l: (round(l["bbox"].y0 / 4), l["bbox"].x0))]
    full = "\n".join(stream)

    add("PASS" if len(full) >= 300 else "FAIL", "G6 text is extractable", f"{len(full)} characters")

    small = [l for l in lines if l["min"] < min_font - 0.05]
    smallest = min((l["min"] for l in lines), default=0)
    add("FAIL" if small else "PASS", f"G5 smallest text >= {min_font} pt",
        f"smallest {smallest:.1f} pt" + (f"; e.g. '{small[0]['text'][:50]}'" if small else ""))

    families = set()
    for l in lines:
        for f in l["fonts"]:
            families.add(re.split(r"[-,]", f)[0].replace("MT", "").strip())
    add("PASS" if len(families) <= 2 else "WARN", "G5 font families <= 2", ", ".join(sorted(families)))

    off = [l for l in lines if l["bbox"].x0 < margin - 0.5 or l["bbox"].x1 > W - margin + 0.5
           or l["bbox"].y0 < margin - 0.5 or l["bbox"].y1 > H - margin + 0.5]
    lowest = max((l["bbox"].y1 for l in lines), default=0)
    add("FAIL" if off else "PASS", f"G5 margins >= {margin} pt",
        f"content ends at {lowest:.0f}/{H:.0f} pt" + (f"; outside: '{off[0]['text'][:50]}'" if off else ""))

    overlaps = []
    if len(lines) > MAX_LINES:
        add("FAIL", "G5 no overlapping text", f"{len(lines)} text lines: too many for a one-page CV, not checked")
    else:
        for i in range(len(lines)):
            for j in range(i + 1, len(lines)):
                inter = lines[i]["bbox"] & lines[j]["bbox"]
                if inter.is_empty:
                    continue
                small_area = min(lines[i]["bbox"].get_area(), lines[j]["bbox"].get_area())
                if small_area and inter.get_area() / small_area > 0.25:
                    overlaps.append((lines[i]["text"][:30], lines[j]["text"][:30]))
        add("FAIL" if overlaps else "PASS", "G5 no overlapping text",
            "; ".join(f"'{a}' x '{b}'" for a, b in overlaps[:3]) or "none")

    ext = opts.get("extended", False)

    def is_heading_line(line):
        # v0.1.0 names always; the extended names only for bold lines, so a wrapped last word such as
        # "leadership" in a bullet is still reported
        if heading_of(line["text"]):
            return True
        return ext and heading_of(line["text"], extended=True) and any(BOLD_RE.search(f) for f in line["fonts"])

    orphans = [blk[-1]["text"] for blk in blocks
               if len(blk) >= 2 and len(blk[-1]["text"].split()) == 1 and len(blk[-1]["text"]) > 2
               and not is_heading_line(blk[-1]) and "@" not in blk[-1]["text"] and "://" not in blk[-1]["text"]]
    add("WARN" if orphans else "PASS", "G5 single-word last lines", ", ".join(orphans[:5]) or "none")

    def order(texts):
        seq = [h for h in (heading_of(t, ranks, ext) for t in texts) if h and h[1] is not None]
        rk = [r for _, r in seq]
        return [n for n, _ in seq], all(a <= b for a, b in zip(rk, rk[1:]))

    v_names, v_ok = order(visual)
    s_names, s_ok = order(stream)
    add("PASS" if v_ok else "FAIL", "G6 heading order (visual)", " > ".join(v_names) or "no standard headings found")
    add("PASS" if s_ok else "WARN", "G6 heading order (raw text stream)",
        " > ".join(s_names) if s_ok else "stream order differs from visual order; ATS using raw stream may scramble: " + " > ".join(s_names))
    for need in REQUIRED_HEADINGS:
        if need in ranks and need not in v_names:
            add("FAIL", f"G6 standard heading '{need}'", "missing")

    garble = full.count("�") + full.count("(cid:")
    private = sum(1 for ch in full if unicodedata.category(ch) == "Co")
    add("FAIL" if garble else "PASS", "G6 no garbled glyphs", f"{garble} replacement chars")
    if private:
        add("WARN", "G6 private-use glyphs (often bullet icons)", f"{private} found; verify bullets extract cleanly")

    email = EMAIL_RE.search(full)
    phone_mode = opts["phone"]
    if phone_mode == "off":
        add("PASS" if email else "FAIL", "G6 email as plain text", f"email {'ok' if email else 'MISSING'}")
    else:
        phone = find_phone(full)
        ok = bool(email and (phone or phone_mode == "optional"))
        phone_note = "ok" if phone else ("MISSING" if phone_mode == "required" else "not shown (optional)")
        add("PASS" if ok else "FAIL", "G6 email and phone as plain text",
            f"email {'ok' if email else 'MISSING'}, phone {phone_note}")

    uris = {l.get("uri", "") for l in page.get_links() if l.get("uri")}
    miss = [LINK_NAMES.get(key, key) for key in opts["links"] if not any(key in u for u in uris)]
    add("WARN" if miss else "PASS", "G6 live links", ("missing link: " + ", ".join(miss)) if miss else f"{len(uris)} link(s)")

    title = (doc.metadata or {}).get("title", "")
    size_kb = Path(path).stat().st_size / 1024
    add("WARN" if not title else "PASS", "document title metadata", title or "empty")
    add("PASS" if size_kb < 2048 else "WARN", "file size", f"{size_kb:.0f} KB")

    if kw is not None:
        check_content(stream, kw, res, opts["date_style"], opts["language"])
    return res


BOLD_RE = re.compile(r"bold|black|heavy|semibold|demi", re.I)
BULLET_RE = re.compile(r"^[•·▪●◦‣∙*–-]\s")


def font_family(name):
    return re.split(r"[-,]", name.split("+", 1)[-1])[0].replace("MT", "").strip()


def is_bold(span):
    return bool(span["flags"] & 16) or bool(BOLD_RE.search(span["font"]))


def structure(fitz, path, wanted):
    """(page count, lines in visual order, [(line index, heading key)]) for G10.
    `wanted` maps a normalised heading text to its key; aliases map to the same key."""
    doc = fitz.open(path)
    lines = []
    for pno, page in enumerate(doc):
        for b in page.get_text("dict")["blocks"]:
            if b.get("type") != 0:
                continue
            for ln in b["lines"]:
                spans = [s for s in ln["spans"] if s["text"].strip()]
                if not spans:
                    continue
                text = "".join(s["text"] for s in ln["spans"]).strip()
                lines.append({
                    "page": pno,
                    "text": text,
                    "bbox": fitz.Rect(ln["bbox"]),
                    "size": round(max(s["size"] for s in spans), 1),
                    "sizes": {round(s["size"], 1) for s in spans},
                    "fonts": {font_family(s["font"]) for s in spans},
                    "bold": all(is_bold(s) for s in spans),
                    "bullet": bool(BULLET_RE.match(text)),
                })
    lines.sort(key=lambda l: (l["page"], round(l["bbox"].y0 / 4), l["bbox"].x0))
    heads = [(i, wanted[norm(l["text"])]) for i, l in enumerate(lines) if norm(l["text"]) in wanted]
    return len(doc), lines, heads


def x_overlap(a, b):
    return a["bbox"].x0 < b["bbox"].x1 and b["bbox"].x0 < a["bbox"].x1


def columns(lines, heads):
    """Heading columns, left to right, each a list of keys top to bottom. Headings whose x ranges
    overlap share a column, so a sidebar or a row of side-by-side headings is its own column."""
    idx = [i for i, _ in heads]
    parent = {i: i for i in idx}

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i

    for a in idx:
        for b in idx:
            if a < b and lines[a]["page"] == lines[b]["page"] and x_overlap(lines[a], lines[b]):
                parent[root(a)] = root(b)
    groups = {}
    for i, key in heads:
        groups.setdefault(root(i), []).append((i, key))
    ordered = sorted(groups.values(), key=lambda g: min(lines[i]["bbox"].x0 for i, _ in g))
    return [[(i, key) for i, key in sorted(g)] for g in ordered]


def owner(line, heads, lines):
    """Index of the heading a line belongs to: among headings above it on the same page, prefer
    those that share its x range (same column), then the nearest row, then the closest x."""
    above = [i for i, _ in heads if lines[i]["page"] == line["page"] and lines[i]["bbox"].y0 <= line["bbox"].y0 + 1]
    same_col = [i for i in above if x_overlap(lines[i], line)]
    pool = same_col or above
    if not pool:
        return None
    row = max(round(lines[i]["bbox"].y0 / 4) for i in pool)
    return min((i for i in pool if round(lines[i]["bbox"].y0 / 4) == row),
               key=lambda i: abs(lines[i]["bbox"].x0 - line["bbox"].x0))


def owned_lines(lines, heads):
    """{heading line index: [indexes of the non-heading lines in its section]}."""
    head_idx = {i for i, _ in heads}
    owned = {i: [] for i in head_idx}
    for n, line in enumerate(lines):
        if n not in head_idx:
            o = owner(line, heads, lines)
            if o is not None:
                owned[o].append(n)
    return owned


def section_counts(lines, heads, field):
    """{heading key: number of lines with `field` set (bold entry titles, or bullets)}; first key wins."""
    owned = owned_lines(lines, heads)
    counts = {}
    for i, key in heads:
        counts.setdefault(key, sum(1 for n in owned[i] if lines[n][field]))
    return counts


def section_gaps(lines, heads):
    """[[(key, gap)] per column]: space between each heading and the end of the section above it in
    the same column. Columns are compared separately (a sidebar may be spaced differently)."""
    owned = owned_lines(lines, heads)
    per_col = []
    for col in columns(lines, heads):
        gaps = []
        for (prev, _), (i, key) in zip(col, col[1:]):
            bottom = max([lines[prev]["bbox"].y1] + [lines[n]["bbox"].y1 for n in owned[prev]
                                                     if lines[n]["bbox"].y1 <= lines[i]["bbox"].y0 + 2])
            gaps.append((key, lines[i]["bbox"].y0 - bottom))
        per_col.append(gaps)
    return per_col


def check_structure(fitz, path, ref, headings, optional, entries, res, aliases=None):
    """G10: the new PDF keeps the reference's pages, headings, heading order per column, heading
    positions and sizes, fonts and sizes, and (with entries) entries and bullets per section.
    `aliases` maps a heading to another accepted text in the new PDF (e.g. German -> English)."""
    add = lambda *r: res.append(r)  # noqa: E731
    if not headings:
        add("FAIL", "G10 structure kept", "cannot identify structure: pass --headings-from (canva-layout.md or "
            "the template's settings.json) or --headings with the design's exact heading texts")
        return res
    wanted = {norm(h): norm(h) for h in headings}
    name = {norm(h): h for h in headings}
    wanted_new = dict(wanted)
    for h, alt in (aliases or {}).items():
        if norm(h) in wanted:
            wanted_new[norm(alt)] = norm(h)
    opt = {norm(h) for h in optional}
    ref_pages, ref_lines, ref_heads = structure(fitz, ref, wanted)
    new_pages, new_lines, new_heads = structure(fitz, path, wanted_new)
    if len(ref_heads) < 2:
        add("FAIL", "G10 structure kept", f"cannot identify structure: {len(ref_heads)} of the listed headings "
            "found in the reference (need at least 2); check the headings against the reference text")
        return res
    show = lambda keys: " > ".join(name[k] for k in keys) or "none"  # noqa: E731
    show_cols = lambda cols: " | ".join(show(c) for c in cols)  # noqa: E731

    add("PASS" if new_pages == ref_pages else "FAIL", "G10 page count kept",
        f"{new_pages} page(s), reference {ref_pages}")

    ref_cols = [[k for _, k in col] for col in columns(ref_lines, ref_heads)]
    new_cols = [[k for _, k in col] for col in columns(new_lines, new_heads)]
    new_keys = [k for col in new_cols for k in col]
    ref_keys = [k for col in ref_cols for k in col]
    expected = [c for c in ([k for k in col if k in new_keys or k not in opt] for col in ref_cols) if c]
    detail = show_cols(new_cols)
    if new_cols != expected:
        missing = [k for k in ref_keys if k not in new_keys and k not in opt]
        extra = [k for k in new_keys if k not in ref_keys]
        detail += f"; reference: {show_cols(ref_cols)}"
        if missing:
            detail += f"; missing: {show(missing)}"
        if extra:
            detail += f"; new: {show(extra)}"
    add("PASS" if new_cols == expected else "FAIL", "G10 headings kept in order", detail)

    first_ref = {k: ref_lines[i] for i, k in reversed(ref_heads)}
    moved = []
    for i, k in new_heads:
        r, n = first_ref.get(k), new_lines[i]
        if r is None:
            continue
        if abs(n["bbox"].x0 - r["bbox"].x0) > 3:
            moved.append(f"{name[k]} x {r['bbox'].x0:.0f} -> {n['bbox'].x0:.0f}")
        if abs(n["size"] - r["size"]) > 0.25:
            moved.append(f"{name[k]} size {r['size']} -> {n['size']}")
    add("FAIL" if moved else "PASS", "G10 heading positions and sizes kept", "; ".join(moved[:4]) or "kept")

    new_fonts = set().union(*(l["fonts"] for l in new_lines)) - set().union(*(l["fonts"] for l in ref_lines))
    new_sizes = set().union(*(l["sizes"] for l in new_lines)) - set().union(*(l["sizes"] for l in ref_lines))
    changes = ([f"new font: {', '.join(sorted(new_fonts))}"] if new_fonts else []) + \
              ([f"new size: {', '.join(f'{s:g} pt' for s in sorted(new_sizes))}"] if new_sizes else [])
    add("FAIL" if changes else "PASS", "G10 no new fonts or sizes", "; ".join(changes) or "none")

    if entries:
        for field, label, unknown in (
                ("bold", "G10 entries per section kept (bold lines)",
                 "not identifiable: the reference has no all-bold entry lines; compare entries by eye in the preview"),
                ("bullet", "G10 bullets per section kept (lines starting with a list marker)",
                 "not identifiable: the reference text has no list markers (Canva exports drop them); "
                 "compare bullets by eye in the preview")):
            ref_counts = section_counts(ref_lines, ref_heads, field)
            new_counts = section_counts(new_lines, new_heads, field)
            if not sum(ref_counts.values()):
                add("WARN", label, unknown)
                continue
            diff = [f"{name[k]} {ref_counts[k]} -> {new_counts[k]}" for k in ref_counts
                    if k in new_counts and new_counts[k] != ref_counts[k]]
            add("FAIL" if diff else "PASS", label, "; ".join(diff) or "kept")

    per_col = [g for g in section_gaps(new_lines, new_heads) if g]
    if any(len(g) >= 2 for g in per_col):
        uneven = any(max(v for _, v in g) - min(v for _, v in g) > 6 for g in per_col if len(g) >= 2)
        add("WARN" if uneven else "PASS", "G10 even gaps before headings",
            " | ".join(", ".join(f"{name[k]} {v:.0f} pt" for k, v in g) for g in per_col))
    return res


def read_structure(path):
    """(headings, optional sections, {heading: alias}) from canva-layout.md ("## Structure") or a
    template's settings.json ("template"), so design text never has to go on a command line."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    split = lambda s: [h.strip() for h in s.split("|") if h.strip() and h.strip().lower() != "none"]  # noqa: E731
    if p.suffix.lower() == ".json":
        try:
            tpl = json.loads(text).get("template") or {}
        except (ValueError, AttributeError):
            usage_error(f"{path}: not a settings file with a 'template' object")
        return list(tpl.get("headings", [])), list(tpl.get("optional_sections", [])), dict(tpl.get("english", {}))
    section = re.split(r"^## Structure\b.*$", text, maxsplit=1, flags=re.M)
    if len(section) < 2:
        usage_error(f"{path}: no '## Structure' section")
    headings, optional = [], []
    for line in section[1].split("\n## ", 1)[0].splitlines():
        label, _, value = line.lstrip("- ").partition(": ")
        if label.lower().startswith("headings"):
            headings = split(value)
        elif label.lower().startswith("optional sections"):
            optional = split(value)
    return headings, optional, {}


def resolve_options(args):
    checks, data = {}, {}
    if args.settings:
        data = json.loads(Path(args.settings).read_text(encoding="utf-8"))
        data = data if isinstance(data, dict) else {}
        checks = data.get("checks") or {}

    def pick(cli, key, default):
        return cli if cli is not None else checks.get(key, default)

    links = pick(args.links, "links", DEFAULT_LINKS)
    if isinstance(links, str):
        links = [s.strip() for s in links.split(",") if s.strip()]
    order = pick(args.order, "section_order", None)
    phone = pick(args.phone, "phone", "required")
    if phone not in ("required", "optional", "off"):
        usage_error(f"--phone must be required, optional or off, not {phone!r}")
    date_style = pick(args.date_style, "date_style", "mon-yyyy")
    if date_style not in DATE_STYLES:
        usage_error(f"--date-style must be one of {', '.join(DATE_STYLES)}, not {date_style!r}")
    language = str(args.cv_language if args.cv_language is not None else data.get("cv_language", "en")).lower()
    language = "de" if language.startswith("de") or language == "german" else language[:2]
    ranks = parse_order(order) if order else DEFAULT_RANKS
    return {
        "links": links,
        "phone": phone,
        "ranks": ranks,
        "min_font": float(pick(args.min_font, "min_font", 9.0)),
        "margin": float(pick(args.margin, "margin", 28.0)),
        "date_style": date_style,
        "language": language,
        "extended": extended_names(ranks, date_style, language),
    }


def run(path, kw, opts):
    """Run all checks; return a list of (status, label, detail) or None if PyMuPDF is missing."""
    p = Path(path)
    if p.suffix.lower() == ".pdf":
        fitz = load_pdf_lib()
        if fitz is None:
            return None
        return check_pdf(fitz, p, kw, opts, [])
    texts = [t.strip() for t in p.read_text(encoding="utf-8").splitlines() if t.strip()]
    return check_content(texts, kw or {}, [], opts["date_style"], opts["language"])


def main(argv=None):
    ap = Parser(description="Deterministic QA for a one-page CV.")
    ap.add_argument("path")
    ap.add_argument("--keywords")
    ap.add_argument("--settings")
    ap.add_argument("--links")
    ap.add_argument("--phone")
    ap.add_argument("--order")
    ap.add_argument("--min-font", type=float)
    ap.add_argument("--margin", type=float)
    ap.add_argument("--layout-only", action="store_true")
    ap.add_argument("--dump-text", action="store_true")
    ap.add_argument("--date-style")
    ap.add_argument("--cv-language")
    ap.add_argument("--same-structure", metavar="REF_PDF")
    ap.add_argument("--headings")
    ap.add_argument("--headings-from", metavar="FILE")
    ap.add_argument("--optional-sections")
    ap.add_argument("--entries", action="store_true")
    args = ap.parse_args(argv)
    for f in (args.path, args.keywords, args.settings, args.same_structure, args.headings_from):
        if f and not Path(f).is_file():
            usage_error(f"file not found: {f}")

    is_pdf = Path(args.path).suffix.lower() == ".pdf"
    split = lambda s: [h.strip() for h in (s or "").split("|") if h.strip()]  # noqa: E731
    headings, optional, aliases = split(args.headings), split(args.optional_sections), {}
    if args.same_structure:
        if not is_pdf or Path(args.same_structure).suffix.lower() != ".pdf":
            usage_error("--same-structure compares two PDFs")
        if args.headings and args.headings_from:
            usage_error("use --headings or --headings-from, not both")
        if args.headings_from:
            headings, file_optional, aliases = read_structure(args.headings_from)
            optional = optional or file_optional
        unknown = {norm(o) for o in optional} - {norm(h) for h in headings}
        if unknown:
            usage_error(f"optional sections must be listed in the headings too: {', '.join(sorted(unknown))}")
        if not args.keywords:
            args.layout_only = True
    elif args.headings or args.headings_from or args.optional_sections or args.entries:
        usage_error("--headings, --headings-from, --optional-sections and --entries need --same-structure")
    if args.dump_text:
        if not is_pdf:
            usage_error("--dump-text needs a PDF")
        fitz = load_pdf_lib()
        if fitz is None:
            print("[NOT VERIFIED] PyMuPDF is not installed (pip install pymupdf)")
            return 2
        doc = fitz.open(args.path)
        for i, page in enumerate(doc):
            print(f"--- page {i + 1} ---")
            for rec in extract_lines(fitz, page)[0]:
                print(rec["text"])
        return 0
    if args.layout_only and not is_pdf:
        usage_error("--layout-only needs a PDF")
    if not args.keywords and not args.layout_only:
        usage_error("--keywords is required (or use --layout-only / --dump-text)")

    opts = resolve_options(args)
    kw = None if args.layout_only else json.loads(Path(args.keywords).read_text(encoding="utf-8"))
    results = run(args.path, kw, opts)
    if results is None:
        gates = "G5, G6 and G10" if args.same_structure else "G5 and G6"
        print(f"[NOT VERIFIED] PDF gates {gates}: PyMuPDF is not installed (pip install pymupdf)")
        print("RESULT: NOT VERIFIED")
        return 2
    if args.same_structure:
        # template settings list English names for an English CV in a German template
        check_structure(load_pdf_lib(), Path(args.path), Path(args.same_structure), headings, optional,
                        args.entries, results, aliases if opts["language"] == "en" else None)

    fails = sum(1 for s, _, _ in results if s == "FAIL")
    warns = sum(1 for s, _, _ in results if s == "WARN")
    for status, label, detail in results:
        print(f"[{status}] {label}" + (f": {detail}" if detail else ""))
    print(f"RESULT: {'FAIL' if fails else 'PASS'} ({fails} fail, {warns} warn)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
