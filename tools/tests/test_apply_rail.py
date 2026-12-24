"""apply_rail 시험 — 조각 파일의 원본 글로 작은 템플릿을 지어, 바뀐 자리와 멈추는 조건을 본다."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import apply_rail as ar  # noqa: E402
from apply_header import ApplyError, load_fragments  # noqa: E402

FRAGMENTS = load_fragments(ar.ASSET_DIR)
PACKAGE = {"name": "acme", "dependencies": {"flag-icons": "7.2.3", "yet-another-react-lightbox": "^3.27.0"}, "scripts": {"build": "vite 빌드"}}


def original(prefix: str) -> str:
    """그 파일이 가진 원본 조각을 이어 붙인 글. 조각 사이에 줄을 하나씩 둔다."""
    return "\n".join(text for name, text in FRAGMENTS.items() if name.startswith(prefix) and name.endswith(" OLD"))


@pytest.fixture
def template(tmp_path: Path) -> Path:
    root = tmp_path / "acme-shop"
    files = {relative: original(prefix) for relative, prefix in ar.EDITS.items()}
    files[ar.PACKAGE_FILE] = json.dumps(PACKAGE, ensure_ascii=False, indent=2) + "\n"
    files[Path("template.json")] = "{}"
    for relative, content in files.items():
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(content, encoding="utf-8")
    return root


def read(template: Path, relative: Path) -> str:
    return (template / relative).read_text(encoding="utf-8")


def snapshot(template: Path) -> dict:
    return {path: path.read_bytes() for path in template.rglob("*") if path.is_file()}


def test_rail_hands_scrolling_over_to_swiper(template):
    ar.apply_rail(template)

    rail = read(template, ar.RAIL_FILE)

    assert "useRailSwiper(Boolean(editorAttrs), viewportWidth)" in rail
    assert "g7-rail-track" in rail and "{...viewportHandlers}" in rail
    assert "overflow-x-auto" not in rail and "scrollBy" not in rail


def test_hook_test_and_swiper_licence_are_added(template):
    ar.apply_rail(template)

    assert "new Swiper(" in read(template, Path("src/components/composite/useRailSwiper.ts"))
    assert "vi.mock('swiper'" in read(template, Path("src/components/composite/__tests__/ProductRail.test.tsx"))
    # MIT 는 묶어 배포할 때 저작권 고지를 함께 두라고 한다
    assert "Vladimir Kharlampidi" in read(template, ar.VENDOR_LICENSE)
    assert f"| Swiper | {ar.SWIPER_VERSION} | MIT |" in read(template, Path("LICENSE"))


def test_new_cases_and_effects_match_between_scenario_and_test(template):
    ar.apply_rail(template)

    scenario = read(template, Path("tests/scenarios/shop-product-rail.yaml"))
    tests = read(template, Path("src/components/composite/__tests__/ProductRail.test.tsx"))
    added = set(scenario.split()) - set(original("SCENARIO ").split())

    assert "c17, c18, c19, c20]" in scenario
    assert all(f"@scenario case=c{number}" in tests for number in (17, 18, 19, 20))
    assert [name for name in added if name.startswith("rail_") and name not in tests] == []


def test_dependency_is_pinned_in_order_and_the_rest_of_the_file_is_kept(template):
    ar.apply_rail(template)

    text = read(template, ar.PACKAGE_FILE)
    package = json.loads(text)

    assert list(package["dependencies"].items()) == [
        ("flag-icons", "7.2.3"), ("swiper", ar.SWIPER_VERSION), ("yet-another-react-lightbox", "^3.27.0"),
    ]
    assert text.replace(f'    "swiper": "{ar.SWIPER_VERSION}",\n', "") == json.dumps(PACKAGE, ensure_ascii=False, indent=2) + "\n"


def test_second_run_changes_nothing(template):
    ar.apply_rail(template)
    before = snapshot(template)

    assert ar.apply_rail(template) == []
    assert snapshot(template) == before


def test_an_older_hook_is_brought_up_to_date(template):
    ar.apply_rail(template)
    hook = template / "src/components/composite/useRailSwiper.ts"
    hook.write_text("// 옛 판\n", encoding="utf-8")

    assert ar.apply_rail(template) == ["src/components/composite/useRailSwiper.ts"]
    assert "new Swiper(" in hook.read_text(encoding="utf-8")


def test_a_hand_edited_rail_stops_everything(template):
    rail = template / ar.RAIL_FILE
    rail.write_text(read(template, ar.RAIL_FILE).replace("overflow-x-auto", "overflow-x-scroll"), encoding="utf-8")
    before = snapshot(template)

    with pytest.raises(ApplyError, match="ProductRail.tsx"):
        ar.apply_rail(template)

    assert snapshot(template) == before


def test_dry_run_only_lists_files(template):
    before = snapshot(template)

    assert "src/components/composite/ProductRail.tsx" in ar.apply_rail(template, dry_run=True)
    assert snapshot(template) == before


def test_not_a_template_is_refused(tmp_path):
    assert ar.main([str(tmp_path)]) == 1


def test_theme_check_asks_for_the_tool_and_for_the_licence(template):
    import check_theme as ct

    assert [item.key for item in ct.check_rail(template)] == ["rail-no-drag"]
    ar.apply_rail(template)
    assert ct.check_rail(template) == []
    (template / ar.VENDOR_LICENSE).unlink()
    assert [(item.level, item.key) for item in ct.check_rail(template)] == [(ct.ERROR, "license-missing")]
