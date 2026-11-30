"""The privacy scan catches planted personal data and lets fictional examples through.

Planted values are built by concatenation so this file itself never contains them.
"""
import importlib.util
import subprocess
from pathlib import Path

import cvgen

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("privacy_scan", ROOT / "tools" / "privacy_scan.py")
scan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan)

REAL_PHONE = "+49 170 " + "1234567"
REAL_EMAIL = "jane.doe" + "@" + "gmail.com"
STREET = "Hauptstra" + "ße 12"
DESIGN_ID = "DA" + "FxYz12AbC"
PAGE_ID = "PB" + "aBcDeFgHiJkLmN"


def kinds(text, deny=()):
    return {kind for _, kind, _ in scan.scan_text(text, list(deny))}


def test_planted_values_are_caught():
    assert "phone number" in kinds(f"Call {REAL_PHONE}")
    assert "email" in kinds(f"Mail {REAL_EMAIL}")
    assert "street address" in kinds(f"Lives at {STREET}")
    assert "Canva design id" in kinds(f"design {DESIGN_ID}")
    assert "Canva page id" in kinds(f"page {PAGE_ID}")
    assert "Canva edit link" in kinds("https://www.canva.com/d/" + "abcDEF123")
    assert "signed export URL" in kinds("https://export-download" + ".canva.com/x?X-Amz-" + "Signature=1")
    assert "absolute home path" in kinds("/Users/" + "someone/cv.pdf")


def test_fictional_examples_pass():
    text = "\n".join([cvgen.PHONE_INTL, cvgen.PHONE_NATIONAL, "(555) 555-0142", cvgen.EMAIL,
                      "76405171+someone@users.noreply.github.com", "Sep 2021 – Jun 2024",
                      "DATABASE_URL", "~/.claude/skills/tailor-cv", "https://mcp.canva.com/mcp"])
    assert kinds(text) == set()


def test_deny_list_matches_without_echoing_value():
    secret_digits = "0151 " + "2345 6789"
    found = scan.scan_text("reach me on 0151" + "23456789", [secret_digits, "Musterweg"])
    assert [(k, v) for _, k, v in found if k.startswith("deny")] == [("deny-list entry #1", "…")]
    assert any(k == "deny-list entry #2" for _, k, _ in scan.scan_text("near musterweg 3", [secret_digits, "Musterweg"]))


def _repo(tmp_path, email="1+someone@users.noreply.github.com"):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "config", "user.email", email], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "config", "user.name", "Test"], check=True)
    return tmp_path


def _commit(repo, rel, content):
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else content.encode())
    subprocess.run(["git", "-C", str(repo), "add", "-f", rel], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "add " + rel], check=True)


def test_clean_repo_passes(tmp_path):
    repo = _repo(tmp_path)
    _commit(repo, "README.md", "Contact: " + cvgen.EMAIL)
    report = scan.scan_repo(repo, [], all_history=True)
    assert report["findings"] == []


def test_history_and_author_email_are_scanned(tmp_path):
    repo = _repo(tmp_path, email=REAL_EMAIL)
    _commit(repo, "notes.md", "phone " + REAL_PHONE)
    (repo / "notes.md").write_text("clean now")
    subprocess.run(["git", "-C", str(repo), "commit", "-qam", "clean"], check=True)
    head_only = scan.scan_repo(repo, [], all_history=False)["findings"]
    full = scan.scan_repo(repo, [], all_history=True)["findings"]
    assert head_only == []
    assert any("phone number" in f for f in full)
    assert any("not a noreply address" in f for f in full)


def test_private_workspace_files_are_flagged(tmp_path):
    repo = _repo(tmp_path)
    _commit(repo, "profile.md", "# my profile")
    _commit(repo, "skills/tailor-cv/templates/profile.template.md", "# template")
    findings = scan.scan_repo(repo, [])["findings"]
    assert findings == ["profile.md: private workspace file is tracked"]


def test_pdf_metadata_and_links_are_scanned(tmp_path):
    repo = _repo(tmp_path)
    pdf = cvgen.build_cv(tmp_path / "cv.pdf", title="CV " + DESIGN_ID)
    _commit(repo, "examples/cv.pdf", pdf.read_bytes())
    findings = scan.scan_repo(repo, [])["findings"]
    assert any("metadata" in f and "Canva design id" in f for f in findings)


def test_pre_push_hook_is_configured():
    hooks = subprocess.run(["git", "-C", str(ROOT), "config", "core.hooksPath"], capture_output=True, text=True)
    if hooks.returncode != 0:
        import pytest
        pytest.skip("not a configured clone (CI)")
    assert hooks.stdout.strip() == ".githooks"
    assert (ROOT / ".githooks" / "pre-push").stat().st_mode & 0o111


def test_binary_files_are_not_silently_skipped(tmp_path):
    repo = _repo(tmp_path)
    _commit(repo, "notes.txt", ("Tel " + REAL_PHONE).encode("latin-1") + b"\xe9\xff")
    _commit(repo, "cv.docx", b"PK\x03\x04" + b"\x00\xff" * 20)
    report = scan.scan_repo(repo, [])
    assert any("notes.txt" in u for u in report["unverified"])
    assert any("cv.docx" in u for u in report["unverified"])
    assert scan.main(["--root", str(repo)]) == 2


def test_non_ascii_pdf_name_in_history_is_parsed(tmp_path):
    repo = _repo(tmp_path)
    pdf = cvgen.build_cv(tmp_path / "x.pdf", title="CV " + DESIGN_ID)
    _commit(repo, "Lebenslauf_Müller.pdf", pdf.read_bytes())
    subprocess.run(["git", "-C", str(repo), "rm", "-q", "Lebenslauf_Müller.pdf"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "remove"], check=True)
    findings = scan.scan_repo(repo, [], all_history=True)["findings"]
    assert any("Müller.pdf" in f and "Canva design id" in f for f in findings)


def test_file_names_messages_and_tags_are_scanned(tmp_path):
    repo = _repo(tmp_path)
    _commit(repo, f"cv_{DESIGN_ID}.md", "clean")
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "--allow-empty", "-m", "call " + REAL_PHONE], check=True)
    subprocess.run(["git", "-C", str(repo), "tag", "-a", "v1", "-m", "mail " + REAL_EMAIL], check=True)
    findings = scan.scan_repo(repo, [], all_history=True)["findings"]
    assert any(f.startswith("file name") for f in findings)
    assert any("commit/tag message" in f and "phone number" in f for f in findings)
    assert any("commit/tag message" in f and "email" in f for f in findings)


def test_lookalike_domain_is_not_allowed():
    assert "email" in kinds("someone@" + "notexample.com")
    assert kinds("someone@mail.example.com") == set()


def test_incremental_pdf_is_flagged(tmp_path):
    repo = _repo(tmp_path)
    pdf = cvgen.build_cv(tmp_path / "x.pdf")
    _commit(repo, "examples/x.pdf", pdf.read_bytes() + b"\n%%EOF\n")
    assert any("incremental" in f for f in scan.scan_repo(repo, [])["findings"])


def test_missing_explicit_deny_list_is_an_error(tmp_path):
    import pytest
    with pytest.raises(SystemExit):
        scan.load_deny(tmp_path / "nope.txt")


def test_hidden_pdf_places_are_scanned(tmp_path):
    import pymupdf as fitz
    secret = "jane.doe" + "@" + "gmail.com"
    doc = fitz.open(cvgen.build_cv(tmp_path / "a.pdf"))
    page = doc[0]
    page.add_text_annot((100, 100), "note " + secret)
    doc.set_toc([[1, "contact " + secret, 1]])
    page.insert_text((700, 900), "off page " + secret, fontname="helv", fontsize=9)  # outside the MediaBox
    out = tmp_path / "hidden.pdf"
    doc.save(out, garbage=4)
    repo = _repo(tmp_path / "r")
    _commit(repo, "examples/hidden.pdf", out.read_bytes())
    findings = " ".join(scan.scan_repo(repo, [])["findings"])
    assert "annotation" in findings and "bookmarks" in findings and "page 1 text" in findings


def test_embedded_file_is_not_verified(tmp_path):
    import pymupdf as fitz
    doc = fitz.open(cvgen.build_cv(tmp_path / "a.pdf"))
    doc.embfile_add("x.txt", b"hidden")
    out = tmp_path / "emb.pdf"
    doc.save(out, garbage=4)
    repo = _repo(tmp_path / "r")
    _commit(repo, "examples/emb.pdf", out.read_bytes())
    assert any("embedded files" in u for u in scan.scan_repo(repo, [])["unverified"])


def test_image_metadata_blocks(tmp_path):
    import struct
    import zlib
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    ihdr = chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
    idat = chunk(b"IDAT", zlib.compress(b"\x00\x00"))
    text = chunk(b"tEXt", b"Author\x00" + ("jane" + "@" + "gmail.com").encode())
    png = b"\x89PNG\r\n\x1a\n" + ihdr + text + idat + chunk(b"IEND", b"")
    clean = b"\x89PNG\r\n\x1a\n" + ihdr + idat + chunk(b"IEND", b"")
    repo = _repo(tmp_path)
    _commit(repo, "examples/a.png", png)
    _commit(repo, "examples/b.png", clean)
    report = scan.scan_repo(repo, [])
    assert any("a.png" in u and "tEXt" in u for u in report["unverified"])
    assert any("a.png" in f and "email" in f for f in report["findings"])
    assert not any("b.png" in x for x in report["unverified"] + report["findings"])


def test_deny_list_is_unicode_normalised():
    import unicodedata
    entry = "Müllerweg"
    decomposed = unicodedata.normalize("NFD", "near Müllerweg 3")
    assert any(k.startswith("deny") for _, k, _ in scan.scan_text(decomposed, [entry]))


def test_design_id_next_to_underscore():
    assert "Canva design id" in kinds(DESIGN_ID + "_page9")


def test_long_runs_are_fast():
    import time
    start = time.time()
    scan.scan_text("a" * 200000, [])
    assert time.time() - start < 2
