"""G11: scripts/check_report.py (whats-missing report traceability)."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check_report", ROOT / "skills" / "tailor-cv" / "scripts" / "check_report.py")
cr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cr)

PROFILE = """# Alex Example: master profile

## 1. Identity and logistics

| Field | Value | Status |
|---|---|---|
| Name | Alex Example | ✅ |

## 2. Work experience

| ID | Role | Fact | Keywords |
|---|---|---|---|
| W1-1 | Developer | Built partner API integrations | API ✅ |
| W1-2 | Developer | Cut page load time ❓ | performance ✅ |
| W1-3 | Developer | ✅ Set up new partner APIs (count ❓ not given) | API |

## 3. Projects

| ID | Project | Type · Dates | Facts | Tools |
|---|---|---|---|---|
| P1 | Portfolio | Solo · Jan 2024 | Personal site | React |

## 4. Skills

- **Tier A, used in a job**: Java, React
- **Tier C, only listed somewhere (ask the level before use)**: Kubernetes, C# (old CV)
- **Not claimed**: microservices, TDD

## 6. Languages

| Language | CV label | Status |
|---|---|---|
| English | Native | ✅ |
| Mandarin | C1 | ❓ |
"""

GOOD = """# What's missing

| # | Suggestion | Profile ID | Before → after |
|---|---|---|---|
| 1 | Lead with the integrations | W1-1 | "Worked on APIs" → "Built partner API integrations" |
| 2 | Add the portfolio project | P1 | not on the CV → "Portfolio site in React" |
| 3 | Show contact basics | §1 | add LinkedIn |
| 4 | Do you have a number for the load-time work? | W1-2 | Only with your number? |
| 5 | Is "team lead" on the CV confirmed? | — | Confirm or remove? |
"""


def run(tmp_path, report, profile=PROFILE, capsys=None):
    r, p = tmp_path / "report.md", tmp_path / "profile.md"
    r.write_text(report, encoding="utf-8")
    p.write_text(profile, encoding="utf-8")
    return cr.main([str(r), str(p)])


def test_valid_report_passes(tmp_path, capsys):
    assert run(tmp_path, GOOD) == 0
    assert "5 row(s)" in capsys.readouterr().out


def test_unknown_id_fails(tmp_path, capsys):
    assert run(tmp_path, GOOD + "| 6 | Mention Kubernetes | W9-9 | add it |\n") == 1
    assert "unknown profile ID W9-9" in capsys.readouterr().out


def test_row_without_id_must_be_a_question(tmp_path, capsys):
    assert run(tmp_path, GOOD + "| 6 | Say you led the team | | add it |\n") == 1
    assert "no profile ID and not a question" in capsys.readouterr().out


def test_unconfirmed_id_only_in_a_question(tmp_path, capsys):
    assert run(tmp_path, GOOD + "| 6 | Claim faster pages | W1-2 | add 40% faster |\n") == 1
    assert "❓ in the profile" in capsys.readouterr().out


def test_report_without_profile_id_table_fails(tmp_path, capsys):
    assert run(tmp_path, "# Report\n\n| A | B |\n|---|---|\n| x | y |\n") == 1
    assert "no table with a 'Profile ID' column" in capsys.readouterr().out


def test_confirmed_row_with_one_open_detail_is_usable(tmp_path):
    assert run(tmp_path, GOOD + "| 6 | Lead with the new partner APIs | W1-3 | move it up |\n") == 0


def test_multiple_ids_in_one_cell(tmp_path):
    assert run(tmp_path, GOOD.replace("| W1-1 |", "| W1-1 + P1 |")) == 0


def test_keyword_cell_tick_does_not_confirm_a_fact(tmp_path, capsys):
    """W1-2's fact is ❓; the ✅ sits in the Keywords column, which does not count."""
    assert run(tmp_path, GOOD + "| 6 | Claim faster pages | W1-2 | add it |\n") == 1


def test_section_id_cannot_carry_an_unconfirmed_item(tmp_path, capsys):
    for row, term in (("| 6 | Add Mandarin (C1) | §6 | add it |", "Mandarin"),
                      ("| 6 | Add Kubernetes to skills | §4 | add it |", "Kubernetes"),
                      ("| 6 | Mention TDD | §4 | add it |", "TDD"),
                      ("| 6 | List C# | §4 | add it |", "C#")):
        assert run(tmp_path, GOOD + row + "\n") == 1, row
        assert term in capsys.readouterr().out
    assert run(tmp_path, GOOD + "| 6 | Is your Mandarin really C1? | §6 | Can you confirm the level? |\n") == 0


def test_field_labels_block_only_rows_citing_their_section(tmp_path, capsys):
    profile = PROFILE.replace("| Name | Alex Example | ✅ |", "| Name | Alex Example | ✅ |\n| Availability | not given | ❓ |")
    r, p = tmp_path / "report.md", tmp_path / "profile.md"
    p.write_text(profile, encoding="utf-8")
    r.write_text(GOOD + "| 6 | Add an availability line | §1 | add \"Available immediately\" |\n", encoding="utf-8")
    assert cr.main([str(r), str(p)]) == 1 and "Availability" in capsys.readouterr().out
    r.write_text(GOOD + "| 6 | Integrations that pull live availability | W1-1 | keep |\n", encoding="utf-8")
    assert cr.main([str(r), str(p)]) == 0


def test_gap_terms_from_the_posting(tmp_path, capsys):
    kw = tmp_path / "keywords.json"
    kw.write_text('{"gaps": ["Terraform", ["GCP", "Google Cloud"]]}', encoding="utf-8")
    r, p = tmp_path / "report.md", tmp_path / "profile.md"
    r.write_text(GOOD + "| 6 | Add Google Cloud | W1-1 | add it |\n", encoding="utf-8")
    p.write_text(PROFILE, encoding="utf-8")
    assert cr.main([str(r), str(p), "--keywords", str(kw)]) == 1
    assert "Google Cloud" in capsys.readouterr().out
    assert cr.main([str(r), str(p)]) == 0, "without --keywords the posting's gaps are unknown"


def test_every_table_needs_a_profile_id_column_and_no_loose_lists(tmp_path, capsys):
    assert run(tmp_path, GOOD + "\n| Top | Change |\n|---|---|\n| 1 | Led a team of 12 |\n") == 1
    assert "table without a 'Profile ID' column" in capsys.readouterr().out
    assert run(tmp_path, GOOD + "\n- Kubernetes expert, 10 years\n") == 1
    assert "list item outside a table" in capsys.readouterr().out
    assert run(tmp_path, GOOD.replace("| Profile ID |", "| Profile IDs |")) == 0


def test_usage_error(tmp_path):
    assert cr.main([str(tmp_path / "missing.md")]) == 3
