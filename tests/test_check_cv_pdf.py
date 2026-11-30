"""PDF checks on synthetic CVs: each defect fails or warns as designed."""
import json

import cvgen

ALT_SECTIONS = [s for s in cvgen.SECTIONS if s[0] == "SUMMARY"] + \
    [s for s in cvgen.SECTIONS if s[0] == "WORK EXPERIENCE"] + \
    [s for s in cvgen.SECTIONS if s[0] not in ("SUMMARY", "WORK EXPERIENCE")]


def test_good_cv_passes(make_cv, keywords_file, run_cli):
    code, rows, out = run_cli(make_cv(), "--keywords", keywords_file)
    assert code == 0, out
    assert "RESULT: PASS (0 fail, 0 warn)" in out


def test_two_pages_fail(make_cv, keywords_file, run_cli):
    code, rows, _ = run_cli(make_cv(pages=2), "--keywords", keywords_file)
    assert code == 1 and rows["G5 exactly 1 page"][0] == "FAIL"


def test_small_font_fails(make_cv, keywords_file, run_cli):
    code, rows, _ = run_cli(make_cv(small_font=True), "--keywords", keywords_file)
    assert code == 1 and rows["G5 smallest text >= 9.0 pt"][0] == "FAIL"


def test_min_font_flag(make_cv, keywords_file, run_cli):
    _, rows, _ = run_cli(make_cv(small_font=True), "--keywords", keywords_file, "--min-font", "7")
    assert rows["G5 smallest text >= 7.0 pt"][0] == "PASS"


def test_overlap_fails(make_cv, keywords_file, run_cli):
    code, rows, _ = run_cli(make_cv(overlap=True), "--keywords", keywords_file)
    assert code == 1 and rows["G5 no overlapping text"][0] == "FAIL"


def test_three_font_families_warn(make_cv, keywords_file, run_cli):
    _, rows, _ = run_cli(make_cv(three_fonts=True), "--keywords", keywords_file)
    assert rows["G5 font families <= 2"][0] == "WARN"


def test_banned_words_fail(make_cv, keywords_file, run_cli):
    code, rows, _ = run_cli(make_cv(banned=True), "--keywords", keywords_file)
    assert code == 1 and rows["G4 banned language"][0] == "FAIL"
    assert "passionate" in rows["G4 banned language"][1]


def test_gap_term_fails(make_cv, keywords_file, run_cli):
    code, rows, _ = run_cli(make_cv(gap_term="Kubernetes"), "--keywords", keywords_file)
    assert code == 1 and rows["G1 unsupported claims (GAP terms present)"][0] == "FAIL"


def test_scrambled_stream_warns_but_visual_passes(make_cv, keywords_file, run_cli):
    _, rows, _ = run_cli(make_cv(scrambled=True), "--keywords", keywords_file)
    assert rows["G6 heading order (visual)"][0] == "PASS"
    assert rows["G6 heading order (raw text stream)"][0] == "WARN"


def test_missing_email_fails(make_cv, keywords_file, run_cli):
    code, rows, _ = run_cli(make_cv(email=False), "--keywords", keywords_file)
    assert code == 1 and rows["G6 email and phone as plain text"][0] == "FAIL"


def test_national_phone_passes(make_cv, keywords_file, run_cli):
    _, rows, _ = run_cli(make_cv(phone=cvgen.PHONE_NATIONAL), "--keywords", keywords_file)
    assert rows["G6 email and phone as plain text"] == ("PASS", "email ok, phone ok")


def test_us_phone_passes(make_cv, keywords_file, run_cli):
    _, rows, _ = run_cli(make_cv(phone="(555) 555-0142"), "--keywords", keywords_file)
    assert rows["G6 email and phone as plain text"][0] == "PASS"


def test_phone_modes(make_cv, keywords_file, run_cli):
    cv = make_cv(phone=None)
    assert run_cli(cv, "--keywords", keywords_file)[1]["G6 email and phone as plain text"][0] == "FAIL"
    assert run_cli(cv, "--keywords", keywords_file, "--phone", "optional")[1][
        "G6 email and phone as plain text"] == ("PASS", "email ok, phone not shown (optional)")
    assert run_cli(cv, "--keywords", keywords_file, "--phone", "off")[1]["G6 email as plain text"][0] == "PASS"


def test_links_flag(make_cv, keywords_file, run_cli):
    cv = make_cv(links=("mailto", "linkedin"))
    assert run_cli(cv, "--keywords", keywords_file)[1]["G6 live links"] == ("WARN", "missing link: GitHub")
    assert run_cli(cv, "--keywords", keywords_file, "--links", "mailto:,linkedin.com")[1]["G6 live links"][0] == "PASS"


def test_custom_order(make_cv, keywords_file, run_cli):
    cv = make_cv(sections=ALT_SECTIONS)
    assert run_cli(cv, "--keywords", keywords_file)[1]["G6 heading order (visual)"][0] == "FAIL"
    order = "summary,experience,skills,projects,education|certifications|languages"
    assert run_cli(cv, "--keywords", keywords_file, "--order", order)[1]["G6 heading order (visual)"][0] == "PASS"


def test_settings_file(make_cv, keywords_file, run_cli, tmp_path):
    settings = tmp_path / "cv-tailor.json"
    settings.write_text(json.dumps({"checks": {
        "links": ["mailto:", "linkedin.com"], "phone": "off",
        "section_order": ["summary", "experience", "skills", "projects", ["education", "certifications", "languages"]],
    }}), encoding="utf-8")
    cv = make_cv(sections=ALT_SECTIONS, phone=None, links=("mailto", "linkedin"))
    code, rows, out = run_cli(cv, "--keywords", keywords_file, "--settings", settings)
    assert code == 0, out
    assert rows["G6 live links"][0] == "PASS"
    # a CLI flag overrides the settings file
    assert run_cli(cv, "--keywords", keywords_file, "--settings", settings, "--phone", "required")[0] == 1


def test_layout_only_skips_content(make_cv, run_cli):
    code, rows, _ = run_cli(make_cv(banned=True), "--layout-only")
    assert code == 0
    assert "G4 banned language" not in rows and "G5 exactly 1 page" in rows


def test_dump_text(make_cv, run_cli):
    code, _, out = run_cli(make_cv(), "--dump-text")
    assert code == 0 and "Alex Example" in out and "WORK EXPERIENCE" in out


def test_missing_pymupdf_is_not_verified(make_cv, keywords_file, run_cli, checker, monkeypatch):
    monkeypatch.setattr(checker, "load_pdf_lib", lambda: None)
    code, _, out = run_cli(make_cv(), "--keywords", keywords_file)
    assert code == 2 and "NOT VERIFIED" in out and "PASS" not in out


def test_shipped_settings_template_runs(make_cv, keywords_file, run_cli):
    """The template settings must not be stricter than the default order for the bottom row."""
    from conftest import ROOT
    template = ROOT / "skills" / "tailor-cv" / "templates" / "cv-tailor.json"
    swapped = [s for s in cvgen.SECTIONS if s[0] != "CERTIFICATIONS"] + [s for s in cvgen.SECTIONS if s[0] == "CERTIFICATIONS"]
    code, rows, out = run_cli(make_cv(sections=swapped, links=("mailto", "linkedin")), "--keywords", keywords_file,
                              "--settings", template)
    assert code == 0, out
    assert rows["G6 heading order (visual)"][0] == "PASS"


def test_settings_with_null_checks(make_cv, keywords_file, run_cli, tmp_path):
    settings = tmp_path / "s.json"
    settings.write_text('{"checks": null}', encoding="utf-8")
    assert run_cli(make_cv(), "--keywords", keywords_file, "--settings", settings)[0] == 0
