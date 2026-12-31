"""clone_template 의 동작 시험."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import clone_template as ct  # noqa: E402


def make_source(root: Path) -> Path:
    src = root / "oldco-basic"
    (src / "layouts").mkdir(parents=True)
    (src / "node_modules" / "pkg").mkdir(parents=True)
    (src / "node_modules" / "pkg" / "index.js").write_text("x", encoding="utf-8")
    manifest = {
        "identifier": "oldco-basic",
        "vendor": "oldco",
        "name": {"ko": "Basic", "en": "Basic"},
        "version": "1.5.0",
        "locales": ["ko", "en"],
        "author": {"name": "oldco", "email": "a@example.com"},
        "github_url": "https://example.com/oldco-basic",
    }
    (src / "template.json").write_text(json.dumps(manifest), encoding="utf-8")
    (src / "package.json").write_text(json.dumps({"name": "oldco-basic", "version": "1.5.0"}), encoding="utf-8")
    (src / "layouts" / "home.g7.html").write_text(
        '<on handler="oldco-basic.run"/> OldcoBasic oldcoBasic oldco_basic OldCoBasic 한글', encoding="utf-8"
    )
    (src / "logo.png").write_bytes(b"\x89PNG\xff\xfe\x00")
    return src


def test_pascal_and_camel_treat_hyphen_and_underscore_as_word_breaks():
    assert ct.to_pascal("acme-dental_clinic") == "AcmeDentalClinic"
    assert ct.to_camel("acme-dental_clinic") == "acmeDentalClinic"


def test_rejects_identifier_without_vendor_prefix():
    with pytest.raises(ct.CloneError):
        ct.validate_identifier("clinic")


def test_clone_renames_every_spelling_of_the_identifier(tmp_path):
    src = make_source(tmp_path)

    result = ct.clone_template(src, tmp_path, "acme-clinic", "Clinic", "acme")

    text = (tmp_path / "acme-clinic" / "layouts" / "home.g7.html").read_text(encoding="utf-8")
    assert text == '<on handler="acme-clinic.run"/> AcmeClinic acmeClinic acme_clinic AcmeClinic 한글'
    assert result["leftovers"] == []


def test_clone_resets_manifest_and_drops_upstream_links(tmp_path):
    src = make_source(tmp_path)

    ct.clone_template(src, tmp_path, "acme-clinic", "Clinic", "acme")

    manifest = json.loads((tmp_path / "acme-clinic" / "template.json").read_text(encoding="utf-8"))
    assert manifest["identifier"] == "acme-clinic"
    assert manifest["vendor"] == "acme"
    assert manifest["name"] == {"ko": "Clinic", "en": "Clinic"}
    assert manifest["version"] == "0.1.0"
    assert manifest["author"] == {"name": "acme"}
    assert "github_url" not in manifest


def test_clone_skips_node_modules_and_copies_binary_files_unchanged(tmp_path):
    src = make_source(tmp_path)

    ct.clone_template(src, tmp_path, "acme-clinic", "Clinic", "acme")

    dst = tmp_path / "acme-clinic"
    assert not (dst / "node_modules").exists()
    assert (dst / "logo.png").read_bytes() == b"\x89PNG\xff\xfe\x00"


def test_clone_leaves_source_untouched_and_refuses_existing_target(tmp_path):
    src = make_source(tmp_path)
    before = (src / "template.json").read_text(encoding="utf-8")

    ct.clone_template(src, tmp_path, "acme-clinic", "Clinic", "acme")

    assert (src / "template.json").read_text(encoding="utf-8") == before
    with pytest.raises(ct.CloneError):
        ct.clone_template(src, tmp_path, "acme-clinic", "Clinic", "acme")


def test_main_returns_error_code_for_missing_manifest(tmp_path, capsys):
    code = ct.main([str(tmp_path / "nowhere"), "acme-clinic", "--name", "Clinic"])

    assert code == 1
    assert "복제 실패" in capsys.readouterr().err


@pytest.mark.parametrize("name", ["template.json", "package.json", "package-lock.json"])
@pytest.mark.parametrize("broken", ["{broken", "[]"])
def test_a_broken_json_makes_no_folder_so_the_clone_can_be_retried(tmp_path, name, broken):
    src = make_source(tmp_path)
    healthy = (src / name).read_text(encoding="utf-8") if (src / name).exists() else "{}"
    (src / name).write_text(broken, encoding="utf-8")

    with pytest.raises(ct.CloneError, match=name):
        ct.clone_template(src, tmp_path, "acme-clinic", "Clinic", "acme")
    assert [path.name for path in tmp_path.iterdir()] == ["oldco-basic"]

    (src / name).write_text(healthy, encoding="utf-8")
    assert ct.clone_template(src, tmp_path, "acme-clinic", "Clinic", "acme")["target"].is_dir()


def test_a_manifest_without_an_identifier_is_refused(tmp_path):
    src = make_source(tmp_path)
    (src / "template.json").write_text("{}", encoding="utf-8")

    with pytest.raises(ct.CloneError, match="identifier"):
        ct.clone_template(src, tmp_path, "acme-clinic", "Clinic", "acme")


def test_a_copy_that_stops_midway_leaves_nothing_behind(tmp_path, monkeypatch):
    src = make_source(tmp_path)
    monkeypatch.setattr(ct, "reset_versions", lambda *_: (_ for _ in ()).throw(OSError("disk full")))

    (src / "logo.png").chmod(0o444)  # Windows 는 읽기 전용 파일이 든 폴더를 지우지 못한다

    with pytest.raises(ct.CloneError, match="disk full"):
        ct.clone_template(src, tmp_path, "acme-clinic", "Clinic", "acme")

    assert [path.name for path in tmp_path.iterdir()] == ["oldco-basic"]
