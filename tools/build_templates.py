#!/usr/bin/env python3
"""Build the tailor-cv design templates (Harvard-style, modern German) as one-page A4 PDFs.

Usage (from the repo root, with PyMuPDF installed):
  python3 -I tools/build_templates.py                          # write template.pdf + layout.md for each template
  python3 -I tools/build_templates.py --check                  # exit 1 if a committed file is out of date
  python3 -I tools/build_templates.py --sample germany out.pdf # render sample.json (full-length content)
  python3 -I tools/build_templates.py --previews               # README images (fictional sample: Jane Doe)

Sources per template, in skills/tailor-cv/templates/designs/<name>/:
  template.json  slot -> placeholder text (what the user imports into Canva)
  sample.json    slot -> full-length fictional text (proves real content still fits one page)
Outputs: template.pdf (fixed metadata, no random id) and layout.md (the slot map).

Every person, company, number and address is fictional: phone numbers use the UK drama range
(020 7946 0xxx) and emails use example.com. Both templates are our own layouts built from public
conventions; "Harvard-style" is not affiliated with Harvard.
"""
import argparse
import json
import re
import sys
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:  # PyMuPDF < 1.24
    import fitz

ROOT = Path(__file__).resolve().parent.parent
DESIGNS = ROOT / "skills" / "tailor-cv" / "templates" / "designs"
A4 = (595, 842)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
LINKEDIN_RE = re.compile(r"linkedin\.com/in/[\w-]+")


class Layout:
    """A one-page A4 writer that also records where each slot sits (for layout.md)."""

    def __init__(self, regular, bold, size, lead, margin):
        self.doc = fitz.open()
        self.page = self.doc.new_page(width=A4[0], height=A4[1])
        self.tw = fitz.TextWriter(self.page.rect)
        self.fonts = {False: fitz.Font(regular), True: fitz.Font(bold)}
        self.size, self.lead, self.margin = size, lead, margin
        self.left, self.right = margin, A4[0] - margin
        self.slots = []  # (slot, section, role, max_lines, chars_per_line)
        self.fits = {}   # slot -> (width, max_lines, bold, size): used by max_fill()
        self.links = []
        self.lowest = 0

    def width(self, text, bold=False, size=None):
        return self.fonts[bold].text_length(text, fontsize=size or self.size)

    def put(self, x, y, text, bold=False, size=None):
        self.tw.append((x, y), text, font=self.fonts[bold], fontsize=size or self.size)
        self.lowest = max(self.lowest, y + 3)

    def wrap(self, text, width, bold=False, size=None):
        lines, cur = [], ""
        for word in text.split():
            trial = f"{cur} {word}".strip()
            if not cur or self.width(trial, bold, size) <= width:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        return lines + ([cur] if cur else [])

    def record(self, slot, section, role, width, max_lines=1, bold=False, size=None):
        sample = "the quick brown fox jumps over a lazy dog in Berlin, 2024 "
        avg = self.width(sample, bold, size) / len(sample)
        self.slots.append((slot, section, role, max_lines, int(width / avg)))
        self.fits[slot] = (width, max_lines, bold, size, role)

    def link(self, x, y, line, pattern, prefix, size=None):
        m = pattern.search(line)
        if m:
            x0 = x + self.width(line[:m.start()], size=size)
            x1 = x0 + self.width(m.group(0), size=size)
            target = m.group(0) if prefix == "mailto:" else "www." + m.group(0)
            self.links.append((fitz.Rect(x0, y - (size or self.size), x1, y + 2), prefix + target))

    def save(self, path, title, max_lines_check=True):
        if self.lowest > A4[1] - self.margin:
            raise SystemExit(f"{path}: content ends at {self.lowest:.0f} pt, below the {self.margin} pt margin")
        self.tw.write_text(self.page)
        for rect, uri in self.links:
            self.page.insert_link({"kind": fitz.LINK_URI, "from": rect, "uri": uri})
        self.doc.set_metadata({"title": title, "author": "", "subject": "", "keywords": "",
                               "creator": "tailor-cv tools/build_templates.py", "producer": "",
                               "creationDate": "", "modDate": ""})
        self.doc.save(str(path), garbage=4, deflate=True, no_new_id=True)


def harvard(t, out, title):
    """Harvard-style: one column, centred name and headings, organisation and dates on the right."""
    L = Layout("tiro", "tibo", size=11, lead=12.8, margin=36)
    W = A4[0]
    y = L.margin + 14
    L.put((W - L.width(t["name"], True, 15)) / 2, y, t["name"], True, 15)
    L.record("name", "Header", "name, bold, centred", L.right - L.left, bold=True, size=15)
    y += 7
    L.page.draw_line((L.left, y), (L.right, y), width=0.75)
    y += 4
    for line in L.wrap(t["contact"], L.right - L.left):
        y += L.lead
        cx = (W - L.width(line)) / 2
        L.put(cx, y, line)
        L.link(cx, y, line, EMAIL_RE, "mailto:")
        L.link(cx, y, line, LINKEDIN_RE, "https://")
    L.record("contact", "Header", "contact line, centred, ' • ' between items", L.right - L.left, max_lines=2)

    def heading(slot):
        nonlocal y
        y += 11 + L.size
        L.put((W - L.width(t[slot], True)) / 2, y, t[slot], True)
        L.record(slot, t[slot], "section heading, bold, centred", L.right - L.left, bold=True)
        y += 3

    def two_sided(section, lslot, rslot, role):
        nonlocal y
        if not t.get(lslot):
            return
        y += L.lead
        L.put(L.left, y, t[lslot], True)
        L.put(L.right - L.width(t[rslot]), y, t[rslot])
        L.record(lslot, section, f"{role}, bold, left", (L.right - L.left) * 0.65, bold=True)
        L.record(rslot, section, "right-aligned", (L.right - L.left) * 0.35)

    def bullets(section, slots):
        nonlocal y
        for slot in slots:
            if not t.get(slot):
                continue
            for i, line in enumerate(L.wrap(t[slot], L.right - L.left - 14)):
                y += L.lead
                if i == 0:
                    L.put(L.left + 4, y, "•")
                L.put(L.left + 14, y, line)
            L.record(slot, section, "bullet (marker '•' separate)", L.right - L.left - 14, max_lines=2)

    def labelled(section, slots):
        nonlocal y
        for slot in slots:
            label, _, rest = t[slot].partition(": ")
            label += ":"
            indent = L.width(label + " ", True)
            for i, line in enumerate(L.wrap(rest, L.right - L.left - indent)):
                y += L.lead
                if i == 0:
                    L.put(L.left, y, label, True)
                L.put(L.left + indent, y, line)
            L.record(slot, section, "labelled line ('Label: items', label bold)", L.right - L.left - indent,
                     max_lines=2)

    heading("h.education")
    for n in (1, 2):
        two_sided("Education", f"edu{n}.school", f"edu{n}.place", "school")
        two_sided("Education", f"edu{n}.degree", f"edu{n}.dates", "degree")
        bullets("Education", [f"edu{n}.b1"])
        y += 3
    heading("h.experience")
    for n, count in ((1, 3), (2, 2), (3, 2)):
        two_sided("Experience", f"exp{n}.org", f"exp{n}.place", "organisation")
        two_sided("Experience", f"exp{n}.title", f"exp{n}.dates", "position")
        bullets("Experience", [f"exp{n}.b{i}" for i in range(1, count + 1)])
        y += 3
    if t.get("h.projects"):  # optional section
        heading("h.projects")
        for n in (1, 2):
            two_sided("Projects", f"proj{n}.name", f"proj{n}.dates", "project")
            bullets("Projects", [f"proj{n}.b1"])
            y += 3
    if t.get("h.activities"):  # optional section
        heading("h.activities")
        two_sided("Leadership & Activities", "act1.org", "act1.place", "organisation")
        two_sided("Leadership & Activities", "act1.role", "act1.dates", "role")
        bullets("Leadership & Activities", ["act1.b1"])
    heading("h.skills")
    labelled("Skills & Interests", ["skills.technical", "skills.languages", "skills.certifications",
                                    "skills.interests"])
    L.save(out, title)
    return L


def germany(t, out, title):
    """Modern German (tabellarischer Lebenslauf): dates in the left column, content on the right."""
    L = Layout("helv", "hebo", size=10, lead=12.3, margin=42)
    col = L.left + 112  # content column
    y = L.margin + 18
    L.put(L.left, y, t["name"], True, 20)
    L.record("name", "Header", "name, bold", 380, bold=True, size=20)
    y += 16
    L.put(L.left, y, t["headline"], size=11)
    L.record("headline", "Header", "headline", 380, size=11)
    for slot in ("contact1", "contact2", "birth", "nationality"):
        if t.get(slot):
            y += L.lead
            L.put(L.left, y, t[slot])
            L.link(L.left, y, t[slot], EMAIL_RE, "mailto:")
            L.link(L.left, y, t[slot], LINKEDIN_RE, "https://")
            L.record(slot, "Header", "contact line" if slot.startswith("contact") else "optional personal line", 380)
    if t.get("photo"):
        box = fitz.Rect(L.right - 99, L.margin, L.right, L.margin + 127)  # 3.5 x 4.5 cm
        L.page.draw_rect(box, color=(0.6, 0.6, 0.6), width=0.75)
        L.put(box.x0 + (99 - L.width(t["photo"], size=9)) / 2, box.y0 + 66, t["photo"], size=9)
        L.record("photo", "Header", "optional photo frame (3.5 x 4.5 cm) and its label", 99, size=9)
        y = max(y, box.y1 - 8)

    def heading(slot):
        nonlocal y
        if not t.get(slot):
            return False
        y += 12 + 11
        L.put(L.left, y, t[slot], True, 11)
        L.page.draw_line((L.left, y + 4), (L.right, y + 4), color=(0.55, 0.55, 0.55), width=0.6)
        L.record(slot, t[slot], "section heading, bold, rule below", L.right - L.left, bold=True, size=11)
        y += 4
        return True

    def row(section, left_slot, lines, gap=4):
        """left_slot in the date column; lines = [(slot, bold, role, max_lines, bullet)]."""
        nonlocal y
        y += gap
        first = True
        for slot, bold, role, max_lines, bullet in lines:
            if not t.get(slot):
                continue
            indent = 10 if bullet else 0
            for i, text in enumerate(L.wrap(t[slot], L.right - col - indent, bold)):
                y += L.lead
                if first and left_slot:
                    L.put(L.left, y, t[left_slot], left_slot.endswith(".label"))
                    L.record(left_slot, section, "left column (dates or label)", col - L.left - 6,
                             bold=left_slot.endswith(".label"))
                    first = False
                if bullet and i == 0:
                    L.put(col, y, "•")
                L.put(col + indent, y, text, bold)
            L.record(slot, section, role, L.right - col - indent, max_lines=max_lines, bold=bold)

    if heading("h.profile"):
        y += 4
        for line in L.wrap(t["profile"], L.right - L.left):
            y += L.lead
            L.put(L.left, y, line)
        L.record("profile", t["h.profile"], "paragraph, full width", L.right - L.left, max_lines=3)
    heading("h.experience")
    for n, count in ((1, 3), (2, 2), (3, 1)):
        row(t["h.experience"], f"exp{n}.dates",
            [(f"exp{n}.title", True, "job title, bold", 1, False),
             (f"exp{n}.org", False, "employer, city", 1, False)]
            + [(f"exp{n}.b{i}", False, "bullet (marker '•' separate)", 1, True) for i in range(1, count + 1)])
    heading("h.education")
    for n in (1, 2):
        row(t["h.education"], f"edu{n}.dates",
            [(f"edu{n}.degree", True, "degree, bold", 1, False),
             (f"edu{n}.school", False, "school, city", 1, False),
             (f"edu{n}.note", False, "focus or thesis (optional line)", 1, False)])
    if heading("h.training"):
        for n in (1, 2):
            row(t["h.training"], f"tr{n}.date", [(f"tr{n}.text", False, "certificate, provider", 1, False)], gap=2)
    if heading("h.projects"):
        row(t["h.projects"], "proj1.dates", [("proj1.name", True, "project, bold", 1, False),
                                             ("proj1.b1", False, "bullet (marker '•' separate)", 1, True)])
    heading("h.skills")
    for key in ("it", "lang", "methods"):
        row(t["h.skills"], f"sk.{key}.label", [(f"sk.{key}", False, "skills line", 1, False)], gap=2)
    if heading("h.interests"):
        row(t["h.interests"], None, [("interests", False, "interests line", 1, False)], gap=0)
    if t.get("signature"):
        y += 3 * L.lead
        L.put(L.left, y, t["signature"])
        L.page.draw_line((L.left + 180, y), (L.left + 360, y), color=(0.4, 0.4, 0.4), width=0.6)
        L.record("signature", "Footer", "optional place and date; the line is for the user's own signature",
                 170)
    L.save(out, title)
    return L


LAYOUTS = {"harvard": harvard, "germany": germany}


def load(name, which):
    return json.loads((DESIGNS / name / f"{which}.json").read_text(encoding="utf-8"))


def layout_md(name, layout, texts, settings):
    s = settings["template"]
    rows = [f"| `{slot}` | {section} | {role} | {texts[slot]} | {max_lines} | {cpl} |"
            for slot, section, role, max_lines, cpl in layout.slots]
    return "\n".join([
        f"# Slot map: {s['title']} (generated by tools/build_templates.py, do not edit)",
        "",
        f"Page: A4, one page · font: {s['font']} · margins: {layout.margin} pt · body {layout.size} pt.",
        f"Headings for G10 (read with `--headings-from settings.json`): {' | '.join(s['headings'])}",
        f"Optional sections (delete when empty): {' | '.join(s['optional_sections']) or 'none'}",
        f"Optional slots (off unless the user chose them in setup): {', '.join(s['optional_slots']) or 'none'}",
        "",
        "Find each slot on the imported page by its placeholder text (exact). Bullet markers '•' are",
        "separate text. Chars per line is an estimate at the slot's width; longer text wraps, up to",
        "max lines.",
        "",
        "| Slot | Section | Role | Placeholder text | Max lines | ≈ chars per line |",
        "|---|---|---|---|---|---|",
        *rows,
        "",
    ])


def build(name, which, out):
    settings = load(name, "settings")
    texts = load(name, which)
    layout = LAYOUTS[name](texts, out, settings["template"]["title"])
    return layout, texts, settings


FILL_WORDS = ("Built", "partner", "integration", "tests", "for", "booking", "data", "with", "Java", "and",
              "PostgreSQL", "across", "three", "services")


def max_fill(name, out):
    """Render the sample with every multi-line slot filled to its advertised max lines (proves the
    slot map's budgets fit one page; raises SystemExit on overflow)."""
    texts = load(name, "sample")
    probe = LAYOUTS[name](texts, out, "probe")
    filled = dict(texts)
    for slot, (width, max_lines, bold, size, role) in probe.fits.items():
        if max_lines < 2:
            continue
        prefix = texts[slot].partition(": ")[0] + ": " if role.startswith("labelled") else ""
        body, n = "", 0
        while True:
            trial = f"{body} {FILL_WORDS[n % len(FILL_WORDS)]}".strip()
            if len(probe.wrap(trial, width, bold, size)) > max_lines:
                break
            body, n = trial, n + 1
        filled[slot] = prefix + body
    return LAYOUTS[name](filled, out, "max fill"), filled


PREVIEW_DIR = ROOT / "docs" / "assets"
# README previews: the full sample under the fictional name "Jane Doe", with the optional German
# personal details off (as they are by default)
PREVIEW_NAME = {"harvard": ("Alexandra Example-Longname", "Jane Doe"), "germany": ("Alexandra Example-Langname", "Jane Doe")}
PREVIEW_OFF = ("photo", "birth", "nationality", "signature")


def preview_texts(name):
    texts = load(name, "sample")
    old, new = PREVIEW_NAME[name]
    out = {}
    for slot, value in texts.items():
        value = value.replace(old, new).replace("alexandra.example", "jane.doe").replace("alexandra-example", "jane-doe")
        out[slot] = "" if slot in PREVIEW_OFF else value
    return out


def write_previews():
    """docs/assets/<name>-preview.png: what each template looks like with real-length (fictional) content."""
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    for name in LAYOUTS:
        pdf = PREVIEW_DIR / f"{name}-preview.pdf"
        LAYOUTS[name](preview_texts(name), pdf, f"{name} preview (fictional sample: Jane Doe)")
        with fitz.open(str(pdf)) as doc:
            doc[0].get_pixmap(dpi=96).save(str(PREVIEW_DIR / f"{name}-preview.png"))
        pdf.unlink()
        print(f"wrote docs/assets/{name}-preview.png")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--sample", nargs=2, metavar=("NAME", "OUT_PDF"))
    ap.add_argument("--previews", action="store_true", help="write the README preview images to docs/assets/")
    args = ap.parse_args(argv)
    if args.sample:
        build(args.sample[0], "sample", Path(args.sample[1]))
        print(f"wrote {args.sample[1]}")
        return 0
    if args.previews:
        write_previews()
        return 0
    stale = []
    for name in LAYOUTS:
        folder = DESIGNS / name
        tmp = folder / "template.check.pdf" if args.check else folder / "template.pdf"
        layout, texts, settings = build(name, "template", tmp)
        md = layout_md(name, layout, texts, settings)
        if args.check:
            old = folder / "template.pdf"
            same = old.exists() and pdf_layout(old) == pdf_layout(tmp)
            tmp.unlink()
            if not same:
                stale.append(f"{name}/template.pdf")
            if (folder / "layout.md").read_text(encoding="utf-8") != md:
                stale.append(f"{name}/layout.md")
        else:
            (folder / "layout.md").write_text(md, encoding="utf-8")
            print(f"wrote {name}/template.pdf and {name}/layout.md ({len(layout.slots)} slots)")
    for s in stale:
        print(f"STALE {s}: run python3 -I tools/build_templates.py")
    return 1 if stale else 0


def pdf_text(path):
    with fitz.open(str(path)) as doc:
        return "".join(page.get_text() for page in doc)


def pdf_layout(path):
    """Words with positions (rounded to 0.5 pt) and links: what --check compares, so a moved word or
    a changed link is caught without depending on byte-identical PDF output across PyMuPDF versions."""
    with fitz.open(str(path)) as doc:
        words = [(round(w[0] * 2) / 2, round(w[1] * 2) / 2, w[4]) for page in doc for w in page.get_text("words")]
        links = [(link.get("uri"), tuple(round(v) for v in link["from"])) for page in doc for link in page.get_links()]
    return words, links


if __name__ == "__main__":
    sys.exit(main())
