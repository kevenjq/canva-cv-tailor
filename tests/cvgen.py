"""Build synthetic one-page CV PDFs for the checker tests.

Every person, company, number and address here is fictional. Phone numbers use
reserved fictional ranges (UK 020 7946 0xxx, US 555-01xx) so the privacy scan
can allow-list them.
"""
from __future__ import annotations

try:
    import pymupdf as fitz
except ImportError:  # PyMuPDF < 1.24
    import fitz

A4 = (595, 842)
LEFT = 48
BODY = 10

PHONE_INTL = "+44 20 7946 0958"
PHONE_NATIONAL = "020 7946 0958"
EMAIL = "alex.example@example.com"

SECTIONS = [
    ("SUMMARY", [
        "Junior full-stack developer building React and Java features on PostgreSQL since Sep 2024,",
        "with REST API integrations for booking partners and Docker-based local environments.",
    ]),
    ("TECHNICAL SKILLS", [
        "Languages: Java, TypeScript, JavaScript, SQL",
        "Frontend: React, HTML/CSS, Tailwind CSS",
        "Backend and Data: REST APIs, PostgreSQL, API integrations",
        "Tools and Practices: Docker, CI, Git, Jira, code review",
    ]),
    ("WORK EXPERIENCE", [
        "Junior Full Stack Developer, Example Systems Ltd",
        "Sep 2024 – Present",
        "• Build React components and Java REST API endpoints backed by PostgreSQL",
        "• Maintain partner API integrations that sync availability and pricing data",
        "• Run services locally in Docker and ship changes through CI and code review",
    ]),
    ("PROJECTS", [
        "Portfolio Website",
        "Jan 2024 – Present",
        "• Built a personal site with React and TypeScript, deployed with continuous integration",
    ]),
    ("EDUCATION", [
        "B.Sc. Computer Science, Example University, London",
        "Sep 2021 – Jun 2024",
    ]),
    ("CERTIFICATIONS", ["Cloud Foundations, Example Academy · Feb 2024"]),
    ("LANGUAGES", ["English (Native) · Spanish (B2)"]),
]

KEYWORDS = {
    "must_have": ["Java", ["React", "React.js"], "PostgreSQL", ["REST API", "REST APIs"], "Docker"],
    "nice_to_have": ["Jira"],
    "top": ["Java", "React"],
    "gaps": ["Kubernetes"],
}


def build_cv(path, *, pages=1, small_font=False, overlap=False, three_fonts=False,
             banned=False, gap_term=None, scrambled=False, email=True, phone=PHONE_INTL,
             links=("mailto", "linkedin", "github"), sections=None, title="Alex Example CV",
             section_gap=10, heading_size=12, heading_x=0, gaps=None):
    """Write a synthetic CV PDF to `path` and return the path.

    Lines starting with '**' in `sections` are written bold (entry titles for G10 --entries).
    `gaps` overrides `section_gap` per section index (uneven spacing).
    """
    doc = fitz.open()
    page = doc.new_page(width=A4[0], height=A4[1])
    regular, bold = fitz.Font("helv"), fitz.Font("hebo")
    serif, mono = fitz.Font("tiro"), fitz.Font("cour")
    tw = fitz.TextWriter(page.rect)

    y = 70
    tw.append((LEFT, y), "Alex Example", font=bold, fontsize=20)
    y += 20
    tw.append((LEFT, y), "Junior Full-Stack Developer · Java · React · PostgreSQL", font=regular, fontsize=11)
    y += 16
    contact = [p for p in (phone, EMAIL if email else None, "London, United Kingdom") if p]
    tw.append((LEFT, y), " · ".join(contact), font=regular, fontsize=BODY)
    y += 14
    link_line = "linkedin.com/in/alex-example · github.com/alex-example"
    tw.append((LEFT, y), link_line, font=regular, fontsize=BODY)
    link_y = y
    y += 26

    blocks = []
    for n, (heading, lines) in enumerate(sections or SECTIONS):
        if banned and heading == "SUMMARY":
            lines = lines + ["Passionate and results-driven team player."]
        if gap_term and heading == "TECHNICAL SKILLS":
            lines = lines + [f"Platforms: {gap_term}"]
        blocks.append((y, heading, lines))
        y += 16 + 13 * len(lines) + (gaps[n] if gaps else section_gap)

    order = list(blocks)
    if scrambled:  # write EDUCATION into the content stream first, keep its position low
        order.sort(key=lambda b: b[1] != "EDUCATION")
    for by, heading, lines in order:
        tw.append((LEFT + heading_x, by), heading, font=bold, fontsize=heading_size)
        ly = by + 16
        for i, line in enumerate(lines):
            font = regular
            if line.startswith("**"):
                font, line = bold, line[2:]
            if three_fonts and heading == "PROJECTS":
                font = serif if i == 0 else mono
            tw.append((LEFT, ly), line, font=font, fontsize=BODY)
            ly += 13

    if small_font:
        tw.append((LEFT, y), "Interests: chess, running", font=regular, fontsize=7)
    if overlap:
        tw.append((LEFT + 2, 160), "Overlapping text placed on top of the summary", font=regular, fontsize=BODY)
    tw.write_text(page)

    uris = {
        "mailto": f"mailto:{EMAIL}",
        "linkedin": "https://www.linkedin.com/in/alex-example",
        "github": "https://github.com/alex-example",
    }
    for i, key in enumerate(links):
        rect = fitz.Rect(LEFT + 150 * i, link_y - 10, LEFT + 150 * i + 140, link_y + 2)
        page.insert_link({"kind": fitz.LINK_URI, "from": rect, "uri": uris[key]})

    for _ in range(pages - 1):
        extra = doc.new_page(width=A4[0], height=A4[1])
        extra.insert_text((LEFT, 80), "Second page with more experience details", fontname="helv", fontsize=BODY)

    doc.set_metadata({"title": title} if title else {})
    doc.save(str(path))
    return path


DRAFT_TEXT = """Alex Example
Junior Full-Stack Developer · Java · React · PostgreSQL
+44 20 7946 0958 · alex.example@example.com · London, United Kingdom
Summary
Junior full-stack developer building React and Java features on PostgreSQL since Sep 2024
Technical Skills
Languages: Java, TypeScript, JavaScript, SQL
Backend and Data: REST APIs, PostgreSQL, API integrations
Tools and Practices: Docker, CI, Git, Jira
Work Experience
Junior Full Stack Developer, Example Systems Ltd
Sep 2024 – Present
Build React components and Java REST API endpoints backed by PostgreSQL
Run services locally in Docker and ship changes through CI and code review
Education
B.Sc. Computer Science, Example University · Sep 2021 – Jun 2024
"""


if __name__ == "__main__":
    import sys
    build_cv(sys.argv[1] if len(sys.argv) > 1 else "synthetic_cv.pdf")
