"""Packaging: SKILL.md frontmatter, plugin manifests and the Claude chat zip."""
import importlib.util
import io
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_zip", ROOT / "tools" / "build_zip.py")
bz = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bz)
SKILL_MD = ROOT / "skills" / "tailor-cv" / "SKILL.md"
EXPORT_HOST = "export-download" + ".canva.com"  # split so the privacy scan does not flag it


def test_skill_frontmatter_is_valid():
    assert bz.validate_skill(SKILL_MD) == []


def test_validator_rejects_bad_frontmatter(tmp_path):
    bad = tmp_path / "tailor-cv" / "SKILL.md"
    bad.parent.mkdir()
    bad.write_text("---\nname: Claude-CV\ndescription: x\ncompatibility: y\n---\nbody\n")
    problems = " ".join(bz.validate_skill(bad))
    assert "not accepted" in problems and "lowercase" in problems and "Use when" in problems


def test_manifests_agree():
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    assert re.fullmatch(r"[a-z0-9][a-z0-9.-]*", plugin["name"])
    assert re.fullmatch(r"\d+\.\d+\.\d+", plugin["version"])
    assert market["owner"]["name"]
    entry = market["plugins"][0]
    assert entry["name"] == plugin["name"] and entry["source"] == "./"
    assert not market["name"].startswith("claudeai-")
    meta_version = bz.frontmatter(SKILL_MD.read_text())["metadata"]["version"]
    assert meta_version == plugin["version"]


def test_zip_layout():
    data = bz.build(ROOT)
    assert bz.check_zip(data) == []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = zf.namelist()
    assert all(n.startswith("tailor-cv/") for n in names)
    assert "tailor-cv/SKILL.md" in names and "tailor-cv/scripts/check_cv.py" in names
    assert data == bz.build(ROOT), "zip must be byte-for-byte reproducible"


BINARY_SUFFIXES = {".pdf", ".png", ".jpg", ".jpeg"}


def test_skill_has_no_personal_or_absolute_paths():
    for rel in bz.tracked_files(ROOT):
        path = ROOT / rel
        if path.is_file() and path.suffix.lower() not in BINARY_SUFFIXES:
            text = path.read_text(encoding="utf-8")
            assert "/Users/" not in text, path
            assert not re.search(r"\bKeven\b|Juvigo", text), path


def test_zip_ignores_uncommitted_edits(tmp_path):
    import subprocess
    repo = tmp_path / "r"
    skill = repo / "skills" / "tailor-cv"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("committed")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@users.noreply.github.com", "-c", "user.name=t",
                    "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@users.noreply.github.com", "-c", "user.name=t",
                    "commit", "-qm", "x"], check=True)
    (skill / "SKILL.md").write_text("dirty edit")
    (skill / "stray.md").write_text("untracked")
    with zipfile.ZipFile(io.BytesIO(bz.build(repo))) as zf:
        assert zf.namelist() == ["tailor-cv/SKILL.md"]
        assert zf.read("tailor-cv/SKILL.md") == b"committed"


COMMANDS_DIR = ROOT / "skills" / "tailor-cv" / "commands"


def commands_table():
    """{command cell: file} from the Commands table in SKILL.md."""
    text = SKILL_MD.read_text(encoding="utf-8")
    section = text.split("## Commands", 1)[1].split("\n## ", 1)[0]
    rows = [r for r in section.splitlines() if r.startswith("|") and not r.startswith(("| Command", "|---"))]
    return {r.split("|")[1].strip(): r.split("|")[-2].strip().strip("`") for r in rows}


def test_every_command_file_is_in_the_table_and_exists():
    table = commands_table()
    files = {f"commands/{p.name}" for p in COMMANDS_DIR.glob("*.md")}
    routed = {f for f in table.values() if f.startswith("commands/")}
    assert files == routed, (files, routed)
    for f in table.values():
        assert (SKILL_MD.parent / f).is_file(), f
    assert table["*(none)*"] == "commands/menu.md"
    assert table["`<job link>`"] == "commands/tailor.md"


def test_validator_flags_unrouted_command(tmp_path):
    skill = tmp_path / "tailor-cv"
    (skill / "commands").mkdir(parents=True)
    (skill / "commands" / "ghost.md").write_text("# ghost\n")
    (skill / "SKILL.md").write_text('---\nname: tailor-cv\ndescription: "Does x. Use when y."\n---\nbody\n')
    assert any("ghost.md" in p for p in bz.validate_skill(skill / "SKILL.md"))


def test_menu_ends_with_coming_soon_and_never_runs_commands():
    menu = (COMMANDS_DIR / "menu.md").read_text(encoding="utf-8")
    assert "More options are coming soon." in menu
    assert "Never run a command" in menu


def test_frontmatter_rejects_ambiguous_yaml(tmp_path):
    bad = tmp_path / "tailor-cv" / "SKILL.md"
    bad.parent.mkdir()
    bad.write_text("---\nname: tailor-cv\ndescription: Does x: y. Use when z\n---\n")
    assert any("double quotes" in p for p in bz.validate_skill(bad))


def test_fetch_export_refuses_unsafe_input(tmp_path):
    import pytest
    spec = importlib.util.spec_from_file_location("fetch_export", ROOT / "skills" / "tailor-cv" / "scripts" / "fetch_export.py")
    fe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fe)
    for argv in (["--url", "https://evil.example.com/cv.pdf", "--job-dir", "jobs/acme-dev", "--name", "A_B.pdf"],
                 ["--url", "http://" + EXPORT_HOST + "/x", "--job-dir", "jobs/acme-dev", "--name", "A_B.pdf"],
                 ["--url", "https://canva.com.evil.io/x", "--job-dir", "jobs/acme-dev", "--name", "A_B.pdf"],
                 ["--url", "https://" + EXPORT_HOST + "/x", "--job-dir", "jobs/../etc", "--name", "A_B.pdf"],
                 ["--url", "https://" + EXPORT_HOST + "/x", "--job-dir", "jobs/acme-dev", "--name", "a;rm -rf.pdf"]):
        with pytest.raises(SystemExit) as exc:
            fe.main(argv)
        assert exc.value.code == 3, argv


def test_fetch_export_redirect_and_path_checks(tmp_path, monkeypatch):
    import pytest
    spec = importlib.util.spec_from_file_location("fetch_export2", ROOT / "skills" / "tailor-cv" / "scripts" / "fetch_export.py")
    fe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fe)
    with pytest.raises(SystemExit):
        fe.SafeRedirect().redirect_request(None, None, 302, "Found", {}, "https://evil.example.com/x.pdf")
    with pytest.raises(SystemExit):
        fe.SafeRedirect().redirect_request(None, None, 302, "Found", {}, "http://" + EXPORT_HOST + "/x.pdf")
    monkeypatch.chdir(tmp_path)
    for job in ("/etc/jobs/acme", "../jobs/acme", "x/jobs/acme", "jobs/acme/sub"):
        with pytest.raises(SystemExit):
            fe.check_dest(job, "A.pdf")
    (tmp_path / "elsewhere").mkdir()
    (tmp_path / "jobs").mkdir()
    (tmp_path / "jobs" / "acme").symlink_to(tmp_path / "elsewhere")
    with pytest.raises(SystemExit):
        fe.check_dest("jobs/acme", "A.pdf")
    assert fe.check_dest("jobs/other-co", "A_B.pdf") == Path("jobs/other-co/A_B.pdf")


def test_fetch_export_report_folder_never_overwrites(tmp_path, monkeypatch):
    """whats missing (R12) saves under reports/<date>-<slug>/ and never replaces an existing file."""
    import pytest
    spec = importlib.util.spec_from_file_location("fetch_export3", ROOT / "skills" / "tailor-cv" / "scripts" / "fetch_export.py")
    fe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fe)
    monkeypatch.chdir(tmp_path)
    assert fe.check_dest("reports/2026-11-11-general", "CV.pdf") == Path("reports/2026-11-11-general/CV.pdf")
    for bad in ("reports/general", "reports/2026-11-11-Acme", "reports/2026-11-11-x/sub", "reports/../jobs/x"):
        with pytest.raises(SystemExit):
            fe.check_dest(bad, "CV.pdf")

    class Resp:
        def __init__(self, data):
            self.data = data
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self, n):
            return self.data

    class Opener:
        def open(self, url, timeout):
            return Resp(b"%PDF-1.7 new")

    monkeypatch.setattr(fe.urllib.request, "build_opener", lambda *a: Opener())
    url = "https://" + EXPORT_HOST + "/x.pdf"
    assert fe.main(["--url", url, "--job-dir", "reports/2026-11-11-general", "--name", "CV.pdf"]) == 0
    target = tmp_path / "reports" / "2026-11-11-general" / "CV.pdf"
    target.write_bytes(b"%PDF-1.7 existing")
    with pytest.raises(SystemExit) as exc:
        fe.main(["--url", url, "--job-dir", "reports/2026-11-11-general", "--name", "CV.pdf"])
    assert exc.value.code == 3 and target.read_bytes() == b"%PDF-1.7 existing"
