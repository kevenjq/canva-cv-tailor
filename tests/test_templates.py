"""Design templates (Harvard-style, modern German): build, fit, checker and slot-map consistency."""
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DESIGNS = ROOT / "skills" / "tailor-cv" / "templates" / "designs"
spec = importlib.util.spec_from_file_location("build_templates", ROOT / "tools" / "build_templates.py")
bt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bt)
NAMES = ["harvard", "germany"]


def load(name, which):
    return json.loads((DESIGNS / name / f"{which}.json").read_text(encoding="utf-8"))


def flat(text):
    return re.sub(r"\s+", " ", text)


def test_committed_templates_are_up_to_date():
    assert bt.main(["--check"]) == 0


@pytest.mark.parametrize("name", NAMES)
def test_template_and_full_sample_pass_the_checker(name, run_cli, tmp_path):
    settings = DESIGNS / name / "settings.json"
    sample = tmp_path / f"{name}_sample.pdf"
    bt.build(name, "sample", sample)
    for pdf in (DESIGNS / name / "template.pdf", sample):
        code, rows, out = run_cli(pdf, "--settings", settings, "--layout-only")
        assert code == 0 and "WARN" not in out, out
        assert rows["G5 exactly 1 page"][0] == "PASS"


@pytest.mark.parametrize("name", NAMES)
def test_every_slot_filled_to_its_max_lines_still_fits(name, run_cli, tmp_path):
    """The slot map's budgets are real: the sample with every multi-line slot at max lines fits one page."""
    out = tmp_path / f"{name}_max.pdf"
    layout, filled = bt.max_fill(name, out)  # SystemExit if the content runs past the bottom margin
    assert any(len(layout.wrap(v, 400)) > 1 for v in filled.values())
    code, rows, report = run_cli(out, "--settings", DESIGNS / name / "settings.json", "--layout-only")
    for label in ("G5 exactly 1 page", "G5 margins >= 28.0 pt", "G5 no overlapping text"):
        assert rows[label][0] == "PASS", report


@pytest.mark.parametrize("name", NAMES)
def test_sample_respects_the_slot_budgets(name, tmp_path):
    sample = load(name, "sample")
    layout, _, _ = bt.build(name, "sample", tmp_path / "s.pdf")
    for slot, (width, max_lines, bold, size, role) in layout.fits.items():
        text = sample[slot].partition(": ")[2] if role.startswith("labelled") else sample[slot]
        assert len(layout.wrap(text, width, bold, size)) <= max_lines, f"{slot} longer than {max_lines} line(s)"


@pytest.mark.parametrize("name", NAMES)
def test_template_pdf_links_and_no_active_content(name):
    doc = bt.fitz.open(str(DESIGNS / name / "template.pdf"))
    uris = sorted(link["uri"] for link in doc[0].get_links())
    assert uris == ["https://www.linkedin.com/in/alex-example", "mailto:alex.example@example.com"]
    raw = b"".join(doc.xref_object(x).encode() for x in range(1, doc.xref_length()))
    for marker in (b"/JS", b"/JavaScript", b"/OpenAction", b"/AA", b"/EmbeddedFiles", b"/Launch"):
        assert marker not in raw, marker


def test_german_template_with_english_headings_passes_g10(run_cli, tmp_path):
    settings = DESIGNS / "germany" / "settings.json"
    english = load("germany", "settings")["template"]["english"]
    texts = {k: english.get(v, v) for k, v in load("germany", "sample").items()}
    texts = {k: v.replace("heute", "Present") for k, v in texts.items()}
    out = tmp_path / "english.pdf"
    bt.LAYOUTS["germany"](texts, out, "english")
    code, rows, report = run_cli(out, "--same-structure", DESIGNS / "germany" / "template.pdf",
                                 "--headings-from", settings, "--settings", settings, "--cv-language", "en")
    assert rows["G10 headings kept in order"][0] == "PASS", report
    assert rows["G10 heading positions and sizes kept"][0] == "PASS", report


@pytest.mark.parametrize("name", NAMES)
def test_slots_placeholders_and_layout_map_agree(name):
    template, sample = load(name, "template"), load(name, "sample")
    assert set(template) == set(sample), "sample.json must fill exactly the template's slots"
    values = [v for v in template.values()]
    assert len(values) == len(set(values)), "placeholder texts must be unique so slots can be found in Canva"
    text = flat(bt.pdf_text(DESIGNS / name / "template.pdf"))
    for slot, placeholder in template.items():
        assert flat(placeholder) in text, f"{slot}: placeholder not in template.pdf text"
    layout = (DESIGNS / name / "layout.md").read_text(encoding="utf-8")
    for slot, placeholder in template.items():
        assert f"| `{slot}` |" in layout and placeholder in layout, slot


@pytest.mark.parametrize("name", NAMES)
def test_settings_headings_and_optional_parts(name):
    settings = load(name, "settings")
    tpl = settings["template"]
    texts = set(load(name, "template").values())
    assert set(tpl["headings"]) <= texts
    assert set(tpl["optional_sections"]) <= set(tpl["headings"])
    assert set(tpl["optional_slots"]) <= set(load(name, "template"))
    assert settings["checks"]["date_style"] in ("month-yyyy", "mm/yyyy")


@pytest.mark.parametrize("name", NAMES)
def test_g10_sample_keeps_the_template_structure(name, run_cli, tmp_path):
    settings = load(name, "settings")["template"]
    sample = tmp_path / "sample.pdf"
    bt.build(name, "sample", sample)
    code, rows, out = run_cli(sample, "--same-structure", DESIGNS / name / "template.pdf",
                              "--headings", "|".join(settings["headings"]), "--phone", "required")
    for label in ("G10 page count kept", "G10 headings kept in order", "G10 heading positions and sizes kept",
                  "G10 no new fonts or sizes"):
        assert rows[label][0] == "PASS", out


@pytest.mark.parametrize("name", NAMES)
def test_g10_allows_deleting_optional_sections(name, run_cli, tmp_path):
    settings = load(name, "settings")["template"]
    texts = load(name, "sample")
    drop = settings["optional_sections"][-1]
    slot = next(k for k, v in texts.items() if v == drop)
    texts[slot] = ""
    shorter = tmp_path / "shorter.pdf"
    bt.LAYOUTS[name](texts, shorter, "test")
    headings = "|".join(settings["headings"])
    _, rows, _ = run_cli(shorter, "--same-structure", DESIGNS / name / "template.pdf", "--headings", headings,
                         "--optional-sections", "|".join(settings["optional_sections"]))
    assert rows["G10 headings kept in order"][0] == "PASS"


def test_readme_previews_are_fictional_and_present():
    for name in NAMES:
        texts = bt.preview_texts(name)
        blob = json.dumps(texts, ensure_ascii=False)
        assert texts["name"] == "Jane Doe" and "lexandra" not in blob
        assert not any(texts.get(s) for s in bt.PREVIEW_OFF), "optional personal details stay off in previews"
        for email in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", blob):
            assert email.endswith("@example.com"), email
        assert (ROOT / "docs" / "assets" / f"{name}-preview.png").is_file()


def test_templates_hold_only_fictional_contacts():
    for name in NAMES:
        for which in ("template", "sample"):
            blob = json.dumps(load(name, which), ensure_ascii=False)
            for email in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", blob):
                assert email.endswith("@example.com"), email
            phones = re.findall(r"\+\d[\d ]{9,}\d", blob)
            assert phones, f"{name}/{which}: no phone number"
            for phone in phones:  # UK drama range only (the same one tests/cvgen.py uses)
                assert "2079460" in phone.replace(" ", ""), phone


def test_template_pdf_metadata_is_fixed():
    for name in NAMES:
        with bt.fitz.open(str(DESIGNS / name / "template.pdf")) as doc:
            meta = doc.metadata
        assert meta["title"] and not meta["producer"] and not meta["creationDate"], meta
