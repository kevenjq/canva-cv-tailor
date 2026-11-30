"""The refactored checker gives the same output as v0 when no new flag is used.

Golden files in tests/golden/ were produced by the original script on the synthetic CV.
tests/local/ (git-ignored) may hold goldens from a real CV; those tests skip when absent.
"""
import re
from pathlib import Path

import cvgen

HERE = Path(__file__).resolve().parent
GOLDEN = HERE / "golden"
LOCAL = HERE / "local"


def normalise(text):
    # file size depends on the PyMuPDF version that embedded the fonts
    return re.sub(r"(\[\w+\] file size): \d+ KB", r"\1: <n> KB", text).strip()


def test_synthetic_pdf_matches_v0(run_cli, keywords_file, tmp_path):
    cv = cvgen.build_cv(tmp_path / "synthetic_cv.pdf")
    _, _, out = run_cli(cv, "--keywords", keywords_file)
    assert normalise(out) == normalise((GOLDEN / "v0_synthetic_pdf.txt").read_text(encoding="utf-8"))


def test_synthetic_text_matches_v0(run_cli, keywords_file):
    _, _, out = run_cli(HERE / "fixtures" / "synthetic_draft.txt", "--keywords", keywords_file)
    assert normalise(out) == normalise((GOLDEN / "v0_synthetic_text.txt").read_text(encoding="utf-8"))


def test_local_real_cv_matches_v0(run_cli):
    """Optional: tests/local/real_cases.txt lists '<golden> <input> <keywords>' per line."""
    cases = LOCAL / "real_cases.txt"
    if not cases.exists():
        import pytest
        pytest.skip("no local real-CV goldens")
    for line in cases.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        golden, source, keywords = line.split("\t")
        assert Path(source).exists(), f"listed local case is missing: {golden}"
        _, _, out = run_cli(source, "--keywords", keywords)
        assert normalise(out) == normalise((LOCAL / golden).read_text(encoding="utf-8")), golden
