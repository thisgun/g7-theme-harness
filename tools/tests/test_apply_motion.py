"""apply_motion 시험(기본 템플릿 index.ts 의 표식 문장만 가진 작은 본보기로 본다)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import apply_motion as am  # noqa: E402
from apply_header import ApplyError  # noqa: E402

ENTRY = """// Styles
import './styles/main.css';

export function initTemplate(): void {
  if (!isPageTemplate(TEMPLATE_IDENTIFIER)) {
    return;
  }

  // ActionDispatcher가 로드될 때까지 대기 후 핸들러 등록
  registerHandlers();
}

initTemplate();
"""
STYLE = ".btn {\n  color: red;\n}\n"


@pytest.fixture
def template(tmp_path: Path) -> Path:
    root = tmp_path / "acme-clinic"
    for relative, content in ((am.ENTRY_FILE, ENTRY), (am.STYLE_FILE, STYLE), (Path("template.json"), "{}")):
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(content, encoding="utf-8")
    return root


def read(template: Path, relative: Path) -> str:
    return (template / relative).read_text(encoding="utf-8")


def test_entry_starts_reveal_after_the_page_guard_and_before_handlers(template):
    am.apply_motion(template)

    entry = read(template, am.ENTRY_FILE)
    order = [entry.index(mark) for mark in ("import './styles/main.css';", "import { startScrollReveal }", "isPageTemplate(", "  startScrollReveal();", "registerHandlers();")]

    assert order == sorted(order)
    assert entry.count("startScrollReveal();") == 1


def test_style_keeps_existing_rules_and_gains_the_three_classes(template):
    am.apply_motion(template)

    style = read(template, am.STYLE_FILE)

    assert style.startswith(STYLE.rstrip("\n"))
    for rule in (".g7-reveal:not([data-revealed])", ".g7-reveal-group > :not([data-revealed])", ":not([class*='animate-'])", ".g7-lift:hover", "prefers-reduced-motion"):
        assert rule in style


def test_script_is_copied_and_hides_only_after_it_marks_the_page_ready(template):
    changed = am.apply_motion(template)

    script = read(template, am.SCRIPT_FILE)

    assert changed == ["src/index.ts", "src/styles/main.css", "src/support/scrollReveal.ts"]
    assert "data-reveal-ready" in script
    assert "html[data-reveal-ready] .g7-reveal:not([data-revealed])" in read(template, am.STYLE_FILE)


def test_second_run_changes_nothing(template):
    am.apply_motion(template)
    before = read(template, am.STYLE_FILE)

    assert am.apply_motion(template) == []
    assert read(template, am.STYLE_FILE) == before


def test_half_applied_template_gets_only_the_missing_parts(template):
    am.apply_motion(template)
    (template / am.SCRIPT_FILE).unlink()
    (template / am.STYLE_FILE).write_text(STYLE, encoding="utf-8")

    changed = am.apply_motion(template)

    assert changed == ["src/styles/main.css", "src/support/scrollReveal.ts"]
    assert read(template, am.ENTRY_FILE).count("startScrollReveal();") == 1
    assert (template / am.SCRIPT_FILE).is_file()


def test_missing_asset_stops_before_any_file_is_written(template, tmp_path):
    with pytest.raises(ApplyError):
        am.apply_motion(template, asset_dir=tmp_path / "no-assets")

    assert read(template, am.ENTRY_FILE) == ENTRY


def test_update_refreshes_the_script_and_only_the_marked_rules(template):
    am.apply_motion(template)
    style = read(template, am.STYLE_FILE)
    (template / am.STYLE_FILE).write_text(
        style.replace("--g7-motion-reveal: 700ms", "--g7-motion-reveal: 1ms") + "\n:root { --g7-motion-shift: 3rem; }\n", encoding="utf-8"
    )
    (template / am.SCRIPT_FILE).write_text("// 옛 판", encoding="utf-8")

    assert am.apply_motion(template) == []
    changed = am.apply_motion(template, update=True)

    updated = read(template, am.STYLE_FILE)
    assert changed == ["src/styles/main.css", "src/support/scrollReveal.ts"]
    assert "--g7-motion-reveal: 700ms" in updated and "--g7-motion-reveal: 1ms" not in updated
    assert updated.rstrip().endswith(":root { --g7-motion-shift: 3rem; }")
    assert "data-reveal-ready" in read(template, am.SCRIPT_FILE)
    assert am.apply_motion(template, update=True) == []


def test_dry_run_writes_nothing(template):
    changed = am.apply_motion(template, dry_run=True)

    assert len(changed) == 3
    assert read(template, am.ENTRY_FILE) == ENTRY
    assert not (template / am.SCRIPT_FILE).exists()


def test_missing_marker_stops_before_any_file_is_written(template):
    (template / am.ENTRY_FILE).write_text(ENTRY.replace("대기 후 핸들러 등록", "대기"), encoding="utf-8")

    with pytest.raises(ApplyError) as error:
        am.apply_motion(template)

    assert "index.ts" in str(error.value)
    assert read(template, am.STYLE_FILE) == STYLE
    assert not (template / am.SCRIPT_FILE).exists()


def test_main_reports_failure_with_exit_code_one(tmp_path, capsys):
    assert am.main([str(tmp_path)]) == 1
    assert "template.json" in capsys.readouterr().err


def test_files_saved_with_windows_line_endings_are_not_rewritten_on_update(template):
    am.apply_motion(template)
    for path in template.rglob("*"):
        if path.is_file() and path.suffix in {".css", ".json", ".tsx", ".ts", ".html"}:
            path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))

    assert am.apply_motion(template, update=True, dry_run=True) == []
