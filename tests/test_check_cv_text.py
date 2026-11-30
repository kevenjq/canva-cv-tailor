"""Content checks on plain draft text (no PyMuPDF needed)."""
import json

import cvgen


def check(checker, text, kw=None):
    rows = checker.check_content([t for t in text.splitlines() if t.strip()], kw or cvgen.KEYWORDS, [])
    return {label: (status, detail) for status, label, detail in rows}


def test_good_draft_passes(checker):
    rows = check(checker, cvgen.DRAFT_TEXT)
    assert all(status == "PASS" for status, _ in rows.values()), rows


def test_low_coverage_fails(checker):
    rows = check(checker, "Built Java services\nMaintained Java code")
    assert rows["G2 must-have coverage"][0] == "FAIL"


def test_top_keyword_in_one_line_fails(checker):
    rows = check(checker, "Java and React with PostgreSQL, REST APIs and Docker\nJava services")
    assert rows["G2 top keywords in >= 2 places"] == ("FAIL", "React (in 1 line)")


def test_stuffing_warns(checker):
    rows = check(checker, cvgen.DRAFT_TEXT + "\n".join(["Java"] * 6))
    assert rows["G2 keyword stuffing (> 5 lines)"][0] == "WARN"


def test_dates(checker):
    assert check(checker, cvgen.DRAFT_TEXT + "\nSeptember 2023")["G7 date format (Mon YYYY only)"][0] == "FAIL"
    assert check(checker, cvgen.DRAFT_TEXT + "\n01.09.2023")["G7 date format (Mon YYYY only)"][0] == "FAIL"
    assert check(checker, cvgen.DRAFT_TEXT + "\nSep 2023 - Present")["G7 date range style"][0] == "WARN"
    assert check(checker, cvgen.DRAFT_TEXT + "\nSep 2023 – Current")["G7 date range style"][0] == "WARN"


def test_language_rules(checker):
    assert "contractions" in check(checker, cvgen.DRAFT_TEXT + "\nDidn't stop")["G4 banned language"][1]
    assert "first person" in check(checker, cvgen.DRAFT_TEXT + "\nI built my app")["G4 banned language"][1]
    assert check(checker, cvgen.DRAFT_TEXT + "\nShipped fast!")["G4 banned language"][0] == "FAIL"
    assert check(checker, cvgen.DRAFT_TEXT + "\nSynced dynamic pricing data")["G4 banned language"][0] == "PASS"
    assert check(checker, cvgen.DRAFT_TEXT + "\nBuilt a dynamic team")["G4 banned language"][0] == "FAIL"


def test_phone_finder(checker):
    assert checker.find_phone("+44 20 7946 0958")
    assert checker.find_phone("020 7946 0958")
    assert checker.find_phone("(555) 555-0142")
    assert checker.find_phone("415-555-0100") and checker.find_phone("1-415-555-0100") and checker.find_phone("415.555.0100")
    assert checker.find_phone("Sep 2021 – Jun 2024 · 2021 - 2024") is None
    assert checker.find_phone("B.Sc. 2023") is None


def test_headings(checker):
    assert checker.heading_of("EDUCATION & TRAINING")[0] == "education"
    assert checker.heading_of("Employment History:")[0] == "experience"
    assert checker.heading_of("Volunteering") == ("other", None)
    assert checker.heading_of("Built Java services") is None


def test_text_cli(run_cli, tmp_path, keywords_file):
    draft = tmp_path / "draft.txt"
    draft.write_text(cvgen.DRAFT_TEXT, encoding="utf-8")
    code, rows, out = run_cli(draft, "--keywords", keywords_file)
    assert code == 0 and "RESULT: PASS" in out


def test_keywords_required(run_cli, tmp_path):
    draft = tmp_path / "draft.txt"
    draft.write_text("x", encoding="utf-8")
    import pytest
    with pytest.raises(SystemExit) as exc:
        run_cli(draft)
    assert exc.value.code == 3


def test_bad_order_rejected(checker):
    import pytest
    with pytest.raises(SystemExit) as exc:
        checker.parse_order("summary,hobbies")
    assert exc.value.code == 3
    assert checker.parse_order(["summary", ["education", "languages"]]) == {"summary": 0, "education": 1, "languages": 1}
    json.dumps(checker.DEFAULT_RANKS)


def test_usage_errors_exit_3(run_cli, tmp_path, keywords_file):
    import pytest
    for argv in (["missing.pdf", "--keywords", keywords_file], [keywords_file, "--keywords", keywords_file, "--bogus"],
                 [keywords_file, "--keywords", keywords_file, "--phone", "maybe"]):
        with pytest.raises(SystemExit) as exc:
            run_cli(*argv)
        assert exc.value.code == 3, argv


def test_email_regex_is_linear(checker):
    import time
    start = time.time()
    checker.EMAIL_RE.search("a" * 200000)
    assert time.time() - start < 2
