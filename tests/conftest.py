import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills" / "tailor-cv" / "scripts" / "check_cv.py"
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cvgen  # noqa: E402


def _load_checker():
    spec = importlib.util.spec_from_file_location("check_cv", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="session")
def checker():
    return _load_checker()


@pytest.fixture
def keywords_file(tmp_path):
    path = tmp_path / "keywords.json"
    path.write_text(json.dumps(cvgen.KEYWORDS), encoding="utf-8")
    return path


@pytest.fixture
def run_cli(checker, capsys):
    """Run check_cv.main(argv); return (exit_code, {label: (status, detail)}, raw_output)."""
    def _run(*argv):
        code = checker.main([str(a) for a in argv])
        out = capsys.readouterr().out
        rows = {}
        for line in out.splitlines():
            if line.startswith("[") and "] " in line:
                status, rest = line[1:].split("] ", 1)
                label, _, detail = rest.partition(": ")
                rows[label] = (status, detail)
        return code, rows, out
    return _run


@pytest.fixture
def make_cv(tmp_path):
    counter = {"n": 0}

    def _make(**kwargs):
        counter["n"] += 1
        return cvgen.build_cv(tmp_path / f"cv{counter['n']}.pdf", **kwargs)
    return _make
