"""v0.2.0 checker additions: German and Harvard-style headings, date styles, CV language, G10."""
import json

import cvgen

HEADS = "SUMMARY|TECHNICAL SKILLS|WORK EXPERIENCE|PROJECTS|EDUCATION|CERTIFICATIONS|LANGUAGES"


def draft(tmp_path, text, name="draft.txt"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


# ---------- headings ----------

def test_new_heading_names_are_off_by_default(checker):
    assert checker.heading_of("Berufserfahrung") is None
    assert checker.heading_of("Skills & Interests") is None
    assert checker.heading_of("Leadership") is None
    assert not checker.extended_names(checker.DEFAULT_RANKS, "mon-yyyy", "en")
    assert checker.extended_names(checker.DEFAULT_RANKS, "mon-yyyy", "de")
    assert checker.extended_names(checker.DEFAULT_RANKS, "month-yyyy", "en")


def test_german_and_harvard_headings(checker):
    import functools
    h = functools.partial(checker.heading_of, extended=True)
    assert h("Berufserfahrung", checker.DEFAULT_RANKS) == ("experience", 2)
    assert h("IT-Kenntnisse:")[0] == "skills"
    assert h("Sprachkenntnisse")[0] == "languages"
    assert h("Kurzprofil")[0] == "summary" and h("Profil")[0] == "summary"
    assert h("Ausbildung")[0] == "education" and h("Weiterbildung")[0] == "certifications"
    assert h("Persönliche Daten") == ("other", None)
    assert h("Persönliche Daten") == ("other", None), "decomposed umlaut must match (NFC)"
    assert h("PERSÖNLICHE DATEN") == ("other", None)
    assert h("Skills & Interests")[0] == "skills"
    assert h("Leadership & Activities") == ("activities", None), "unranked unless an order names it"
    ranks = checker.parse_order("education,experience,activities,skills")
    assert h("Leadership & Activities", ranks) == ("activities", 2)


def test_default_output_unchanged_for_new_heading_words(run_cli, make_cv):
    """v0.1.0 behaviour without new settings: 'Skills & Interests' is no heading, a wrapped 'leadership' is an orphan."""
    sections = [s for s in cvgen.SECTIONS if s[0] not in ("TECHNICAL SKILLS",)] + \
               [("SKILLS & INTERESTS", ["Technical: Java, React, PostgreSQL, Docker"])]
    _, rows, out = run_cli(make_cv(sections=sections), "--layout-only")
    assert rows["G6 heading order (visual)"][0] == "PASS", out
    orphan = [s if s[0] != "PROJECTS" else ("PROJECTS", s[1] + ["leadership"]) for s in cvgen.SECTIONS]
    _, rows, _ = run_cli(make_cv(sections=orphan), "--layout-only")
    assert rows["G5 single-word last lines"][0] == "WARN"
    _, rows, _ = run_cli(make_cv(sections=orphan), "--layout-only", "--date-style", "month-yyyy")
    assert rows["G5 single-word last lines"][0] == "WARN", "a non-bold heading word is still an orphan"


def test_order_rejects_other_and_lists_activities(checker, capsys):
    import pytest
    with pytest.raises(SystemExit):
        checker.parse_order("summary,other")
    assert "activities" in capsys.readouterr().err


# ---------- date styles ----------

GERMAN_TEXT = """Berufserfahrung
Softwareentwickler, Beispiel GmbH, Berlin
01/2024 – heute
Ausbildung
B.Sc. Informatik, Beispiel-Hochschule
10/2020 – 09/2023
Geburtsdatum: 12.05.1999
"""


def test_mm_yyyy_style_passes_german_dates(run_cli, tmp_path, keywords_file):
    code, rows, _ = run_cli(draft(tmp_path, GERMAN_TEXT), "--keywords", keywords_file, "--date-style", "mm/yyyy")
    assert rows["G7 date format (MM/YYYY only)"][0] == "PASS"
    assert rows["G7 date range style"][0] == "PASS"


def test_mm_yyyy_style_flags_mixed_styles(run_cli, tmp_path, keywords_file):
    text = GERMAN_TEXT + "Praktikum\nJan 2023 – Mar 2023\n3/2022 – 05/2022\n"
    _, rows, _ = run_cli(draft(tmp_path, text), "--keywords", keywords_file, "--date-style", "mm/yyyy")
    status, detail = rows["G7 date format (MM/YYYY only)"]
    assert status == "FAIL" and "month name" in detail and "m/yyyy" in detail


def test_mm_yyyy_hyphen_range_warns(run_cli, tmp_path, keywords_file):
    for text in ("01/2024 - heute\n", "01/2024 - Heute\n", "01/2024 - present\n"):
        _, rows, _ = run_cli(draft(tmp_path, text), "--keywords", keywords_file, "--date-style", "mm/yyyy")
        assert rows["G7 date range style"][0] == "WARN", text


def test_more_wrong_date_styles(run_cli, tmp_path, keywords_file):
    for style, text, found in (("mm/yyyy", "15/03/2024 – heute\n", "dd/mm/yyyy"),
                               ("mm/yyyy", "Jänner 2024 – heute\n", "month name"),
                               ("month-yyyy", "März 2024 – Present\n", "German month name")):
        _, rows, _ = run_cli(draft(tmp_path, text), "--keywords", keywords_file, "--date-style", style)
        label = next(k for k in rows if k.startswith("G7 date format"))
        assert rows[label][0] == "FAIL" and found in rows[label][1], (style, text)


def test_default_style_still_rejects_mm_yyyy(run_cli, tmp_path, keywords_file):
    _, rows, _ = run_cli(draft(tmp_path, GERMAN_TEXT), "--keywords", keywords_file)
    assert rows["G7 date format (Mon YYYY only)"][0] == "FAIL"


def test_month_yyyy_style(run_cli, tmp_path, keywords_file):
    ok = "September 2021 – May 2024\nJune 2024 – Present\n"
    _, rows, _ = run_cli(draft(tmp_path, ok), "--keywords", keywords_file, "--date-style", "month-yyyy")
    assert rows["G7 date format (Month YYYY only)"][0] == "PASS"
    _, rows, _ = run_cli(draft(tmp_path, ok + "Sep 2020 – Jan 2021\n", "b.txt"), "--keywords", keywords_file,
                         "--date-style", "month-yyyy")
    assert rows["G7 date format (Month YYYY only)"] == ("FAIL", "found: abbreviated month")


def test_bad_date_style_is_usage_error(run_cli, tmp_path, keywords_file):
    import pytest
    with pytest.raises(SystemExit) as exc:
        run_cli(draft(tmp_path, "x\n"), "--keywords", keywords_file, "--date-style", "yyyy")
    assert exc.value.code == 3


# ---------- CV language ----------

def test_german_first_person_only_when_language_is_de(run_cli, tmp_path, keywords_file):
    text = draft(tmp_path, "Ich entwickle Java-Dienste für meine Kunden\n")
    _, rows, _ = run_cli(text, "--keywords", keywords_file)
    assert rows["G4 banned language"][0] == "PASS"
    _, rows, _ = run_cli(text, "--keywords", keywords_file, "--cv-language", "de")
    status, detail = rows["G4 banned language"]
    assert status == "FAIL" and "Ich" in detail and "meine" in detail


def test_settings_top_level_language_and_date_style(run_cli, tmp_path, keywords_file):
    settings = tmp_path / "cv-tailor.json"
    settings.write_text(json.dumps({"cv_language": "de", "checks": {"date_style": "mm/yyyy"}}), encoding="utf-8")
    text = draft(tmp_path, GERMAN_TEXT + "Ich arbeite gern im Team\n")
    _, rows, _ = run_cli(text, "--keywords", keywords_file, "--settings", settings)
    assert rows["G7 date format (MM/YYYY only)"][0] == "PASS"
    assert rows["G4 banned language"][0] == "FAIL"


# ---------- template-like PDFs ----------

HARVARD = [
    ("EDUCATION", ["**Example University", "B.Sc. Computer Science, September 2021 – June 2024"]),
    ("EXPERIENCE", ["**Example Systems Ltd", "Junior Developer, September 2024 – Present",
                    "• Build React components and Java REST API endpoints backed by PostgreSQL"]),
    ("LEADERSHIP & ACTIVITIES", ["**Example Coding Club", "Organiser, January 2022 – June 2024"]),
    ("SKILLS & INTERESTS", ["Technical: Java, React, PostgreSQL, Docker", "Languages: English (Native)"]),
]
GERMAN = [
    ("KURZPROFIL", ["Softwareentwickler mit Java, React und PostgreSQL seit 01/2024."]),
    ("BERUFSERFAHRUNG", ["01/2024 – heute  Softwareentwickler, Beispiel GmbH, Berlin",
                         "• Java-REST-Schnittstellen und React-Komponenten entwickelt"]),
    ("AUSBILDUNG", ["10/2020 – 09/2023  B.Sc. Informatik, Beispiel-Hochschule"]),
    ("KENNTNISSE", ["IT: Java, React, PostgreSQL, Docker"]),
    ("SPRACHEN", ["Deutsch – Muttersprache · Englisch – fließend (C1)"]),
]


def test_harvard_order_without_summary(run_cli, make_cv):
    cv = make_cv(sections=HARVARD)
    code, rows, out = run_cli(cv, "--layout-only", "--order", "education,experience,activities,skills")
    assert rows["G6 heading order (visual)"] == ("PASS", "education > experience > activities > skills")
    assert "standard heading 'summary'" not in out
    assert code == 0, out


def test_german_order_and_dates(run_cli, make_cv):
    cv = make_cv(sections=GERMAN)
    code, rows, out = run_cli(cv, "--layout-only", "--order", "summary,experience,education,skills,languages",
                              "--cv-language", "de")
    assert rows["G6 heading order (visual)"][0] == "PASS", out
    assert code == 0, out


# ---------- G10 structure kept ----------

def g10(run_cli, new, ref, *extra):
    return run_cli(new, "--same-structure", ref, *extra)


def test_g10_identical_passes(run_cli, make_cv):
    ref, new = make_cv(), make_cv()
    code, rows, out = g10(run_cli, new, ref, "--headings", HEADS)
    for label in ("G10 page count kept", "G10 headings kept in order", "G10 heading positions and sizes kept",
                  "G10 no new fonts or sizes", "G10 even gaps before headings"):
        assert rows[label][0] == "PASS", out
    assert code == 0, out


def test_g10_spacing_only_change_passes(run_cli, make_cv):
    code, rows, out = g10(run_cli, make_cv(section_gap=14), make_cv(), "--headings", HEADS.lower())
    assert code == 0 and rows["G10 headings kept in order"][0] == "PASS", out


def test_g10_without_headings_fails(run_cli, make_cv):
    code, rows, _ = g10(run_cli, make_cv(), make_cv())
    assert code == 1 and rows["G10 structure kept"][0] == "FAIL"
    assert "cannot identify structure" in rows["G10 structure kept"][1]


def test_g10_headings_not_in_reference_fails(run_cli, make_cv):
    code, rows, _ = g10(run_cli, make_cv(), make_cv(), "--headings", "Profile|Employment")
    assert code == 1 and "0 of the listed headings" in rows["G10 structure kept"][1]


def test_g10_reordered_sections_fail(run_cli, make_cv):
    swapped = list(cvgen.SECTIONS)
    swapped[2], swapped[3] = swapped[3], swapped[2]
    code, rows, _ = g10(run_cli, make_cv(sections=swapped), make_cv(), "--headings", HEADS)
    assert code == 1 and rows["G10 headings kept in order"][0] == "FAIL"


def test_g10_heading_size_and_position_fail(run_cli, make_cv):
    ref = make_cv()
    _, rows, _ = g10(run_cli, make_cv(heading_size=13), ref, "--headings", HEADS)
    assert rows["G10 heading positions and sizes kept"][0] == "FAIL"
    assert rows["G10 no new fonts or sizes"] == ("FAIL", "new size: 13 pt")
    _, rows, _ = g10(run_cli, make_cv(heading_x=10), ref, "--headings", HEADS)
    assert rows["G10 heading positions and sizes kept"][0] == "FAIL"


def test_g10_new_font_fails(run_cli, make_cv):
    _, rows, _ = g10(run_cli, make_cv(three_fonts=True), make_cv(), "--headings", HEADS)
    status, detail = rows["G10 no new fonts or sizes"]
    assert status == "FAIL" and "new font" in detail


def test_g10_entries(run_cli, make_cv):
    two = [s if s[0] != "WORK EXPERIENCE" else
           ("WORK EXPERIENCE", ["**Junior Developer, Example Systems Ltd", "Sep 2024 – Present",
                                "**Intern, Example Labs", "Jun 2023 – Aug 2023"])
           for s in cvgen.SECTIONS]
    one = [s if s[0] != "WORK EXPERIENCE" else ("WORK EXPERIENCE", s[1][:2]) for s in two]
    ref = make_cv(sections=two)
    _, rows, _ = g10(run_cli, make_cv(sections=two), ref, "--headings", HEADS, "--entries")
    assert rows["G10 entries per section kept (bold lines)"][0] == "PASS"
    _, rows, _ = g10(run_cli, make_cv(sections=one), ref, "--headings", HEADS, "--entries")
    assert rows["G10 entries per section kept (bold lines)"] == ("FAIL", "WORK EXPERIENCE 2 -> 1")


def test_g10_optional_section_may_be_removed(run_cli, make_cv):
    ref = make_cv()
    fewer = make_cv(sections=[s for s in cvgen.SECTIONS if s[0] != "CERTIFICATIONS"])
    _, rows, _ = g10(run_cli, fewer, ref, "--headings", HEADS, "--optional-sections", "Certifications")
    assert rows["G10 headings kept in order"][0] == "PASS"
    _, rows, _ = g10(run_cli, fewer, ref, "--headings", HEADS)
    status, detail = rows["G10 headings kept in order"]
    assert status == "FAIL" and "missing: CERTIFICATIONS" in detail


def test_g10_uneven_gaps_warn(run_cli, make_cv):
    _, rows, _ = g10(run_cli, make_cv(gaps=[10, 10, 30, 10, 10, 10, 10]), make_cv(), "--headings", HEADS)
    assert rows["G10 even gaps before headings"][0] == "WARN"


def row_layout_cv(path, edu_entries):
    """Full-width sections, then Education | Certifications | Languages side by side in one row."""
    doc = cvgen.fitz.open()
    page = doc.new_page(width=595, height=842)
    reg, bold = cvgen.fitz.Font("helv"), cvgen.fitz.Font("hebo")
    tw = cvgen.fitz.TextWriter(page.rect)
    tw.append((48, 70), "Alex Example", font=bold, fontsize=20)
    tw.append((48, 90), "alex.example@example.com · +44 20 7946 0958", font=reg, fontsize=10)
    tw.append((48, 114), "Work Experience", font=bold, fontsize=12)
    tw.append((48, 136), "Junior Developer, Example Systems Ltd", font=bold, fontsize=10)
    tw.append((48, 149), "• Built Java REST API endpoints and React components on PostgreSQL", font=reg, fontsize=10)
    tw.append((48, 162), "• Short last line", font=reg, fontsize=10)
    for x, head in ((48, "Education"), (230, "Certifications"), (410, "Languages")):
        tw.append((x, 186), head, font=bold, fontsize=12)
    y = 202
    for n in range(edu_entries):
        tw.append((48, y), f"Example University {n + 1}", font=bold, fontsize=10)
        y += 13
    tw.append((230, 202), "Cloud Foundations · Feb 2024", font=reg, fontsize=10)
    tw.append((410, 202), "English (Native)", font=reg, fontsize=10)
    tw.append((48, 260), "Filler text so the page has enough extractable characters for the checker. " * 3,
              font=reg, fontsize=10)
    tw.write_text(page)
    doc.save(str(path))
    return path


def test_g10_side_by_side_headings(run_cli, tmp_path):
    heads = "Work Experience|Education|Certifications|Languages"
    ref = row_layout_cv(tmp_path / "ref.pdf", 2)
    _, rows, out = g10(run_cli, row_layout_cv(tmp_path / "same.pdf", 2), ref, "--headings", heads, "--entries")
    assert rows.get("G10 even gaps before headings", ("PASS",))[0] == "PASS", out
    assert rows["G10 headings kept in order"] == ("PASS", "Work Experience > Education | Certifications | Languages")
    assert rows["G10 entries per section kept (bold lines)"][0] == "PASS", out
    _, rows, _ = g10(run_cli, row_layout_cv(tmp_path / "less.pdf", 1), ref, "--headings", heads, "--entries")
    assert rows["G10 entries per section kept (bold lines)"] == ("FAIL", "Education 2 -> 1")


def test_g10_entries_and_bullets_never_pass_on_nothing(run_cli, make_cv):
    """cvgen entry titles are not bold: entries are 'not identifiable' (WARN), and a dropped bullet FAILs."""
    ref = make_cv()
    fewer = [(h, [l for l in lines if not (h in ("PROJECTS", "WORK EXPERIENCE") and l.startswith("• Built")
                                            or l.startswith("• Run"))]) for h, lines in cvgen.SECTIONS]
    code, rows, out = g10(run_cli, make_cv(sections=fewer), ref, "--headings", HEADS, "--entries")
    assert rows["G10 entries per section kept (bold lines)"][0] == "WARN"
    assert "not identifiable" in rows["G10 entries per section kept (bold lines)"][1]
    status, detail = rows["G10 bullets per section kept (lines starting with a list marker)"]
    assert status == "FAIL" and "PROJECTS 1 -> 0" in detail and "WORK EXPERIENCE 3 -> 2" in detail, out
    assert code == 1


def sidebar_cv(path, shift=0, main_bullets=2):
    """Sidebar (Skills, Languages) at x 36-150; main column (Experience, Education) at x 200."""
    doc = cvgen.fitz.open()
    page = doc.new_page(width=595, height=842)
    reg, bold = cvgen.fitz.Font("helv"), cvgen.fitz.Font("hebo")
    tw = cvgen.fitz.TextWriter(page.rect)
    tw.append((36, 70), "Alex Example", font=bold, fontsize=20)
    tw.append((36, 92), "alex.example@example.com · +44 20 7946 0958", font=reg, fontsize=10)
    for y, head, items in ((150, "Skills", ["Java", "React", "PostgreSQL"]), (400, "Languages", ["English (Native)"])):
        tw.append((36, y), head, font=bold, fontsize=12)
        for n, item in enumerate(items):
            tw.append((36, y + 16 + 13 * n), item, font=reg, fontsize=10)
    for y, head in ((150 + shift, "Experience"), (400 + shift, "Education")):
        tw.append((200, y), head, font=bold, fontsize=12)
        tw.append((200, y + 16), f"{head} entry, Example Ltd", font=bold, fontsize=10)
        for n in range(main_bullets):
            tw.append((200, y + 29 + 13 * n), f"• Example {head.lower()} bullet number {n + 1} with some words",
                      font=reg, fontsize=10)
    tw.append((200, 700), "Filler text so the page has enough extractable characters for the checker. " * 2,
              font=reg, fontsize=10)
    tw.write_text(page)
    doc.save(str(path))
    return path


def test_g10_sidebar_spacing_change_is_not_a_structure_change(run_cli, tmp_path):
    heads = "Skills|Languages|Experience|Education"
    ref = sidebar_cv(tmp_path / "ref.pdf")
    for shift in (20, -60):
        _, rows, out = g10(run_cli, sidebar_cv(tmp_path / f"s{shift}.pdf", shift), ref, "--headings", heads, "--entries")
        assert rows["G10 headings kept in order"][0] == "PASS", out
        assert rows["G10 entries per section kept (bold lines)"][0] == "PASS", out
        assert rows["G10 bullets per section kept (lines starting with a list marker)"][0] == "PASS", out
    assert rows.get("G10 even gaps before headings", ("PASS",))[0] == "PASS", "columns are spaced separately"
    _, rows, _ = g10(run_cli, sidebar_cv(tmp_path / "less.pdf", 0, 1), ref, "--headings", heads, "--entries")
    assert rows["G10 bullets per section kept (lines starting with a list marker)"][0] == "FAIL"


def test_g10_headings_from_canva_layout_with_apostrophe(run_cli, make_cv, tmp_path):
    """Design heading text is read from a file, never pasted into a shell command."""
    sections = [s if s[0] != "PROJECTS" else ("PROJECTS I'VE BUILT", s[1]) for s in cvgen.SECTIONS]
    layout = tmp_path / "canva-layout.md"
    layout.write_text("# Canva layout map\n\n## Structure (for `stay-true` and gate G10)\n\n"
                      "- Headings (exact text, top to bottom): SUMMARY | TECHNICAL SKILLS | WORK EXPERIENCE | "
                      "PROJECTS I'VE BUILT | EDUCATION | CERTIFICATIONS | LANGUAGES\n"
                      "- Optional sections (may be missing on a new page): CERTIFICATIONS\n\n## Layout budget\n",
                      encoding="utf-8")
    ref = make_cv(sections=sections)
    fewer = make_cv(sections=[s for s in sections if s[0] != "CERTIFICATIONS"])
    code, rows, out = g10(run_cli, fewer, ref, "--headings-from", layout)
    assert rows["G10 headings kept in order"][0] == "PASS" and "PROJECTS I'VE BUILT" in out, out
    import pytest
    with pytest.raises(SystemExit) as exc:
        g10(run_cli, fewer, ref, "--headings-from", layout, "--headings", "SUMMARY|EDUCATION")
    assert exc.value.code == 3


def test_g10_usage_errors(run_cli, make_cv, tmp_path):
    import pytest
    ref = make_cv()
    for argv in ((ref, "--headings", HEADS),
                 (ref, "--same-structure", ref, "--headings", "SUMMARY|EDUCATION", "--optional-sections", "PROJECTS"),
                 (draft(tmp_path, "x\n"), "--same-structure", ref, "--headings", HEADS)):
        with pytest.raises(SystemExit) as exc:
            run_cli(*argv)
        assert exc.value.code == 3, argv
