"""apply_hero 시험 — 덮기 CSS 구간과 선언을 넣고, 여러 번 돌려도 같은지 본다."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import apply_hero as ah  # noqa: E402
from apply_header import ApplyError  # noqa: E402

BUTTON = ".hs-slider__button { background: #1a7a6e; color: #ffffff; }\n"


@pytest.fixture
def template(tmp_path):
    (tmp_path / "template.json").write_text('{"identifier": "acme-clinic", "name": "치과"}', encoding="utf-8")
    (tmp_path / "vite.config.ts").write_text("const sourceDir = 'src/styles/overrides';\n", encoding="utf-8")
    return tmp_path


def style(template: Path) -> str:
    return (template / ah.STYLE_FILE).read_text(encoding="utf-8")


def test_creates_the_override_file_and_its_declaration(template):
    changed = ah.apply_hero(template)

    assert changed == [ah.STYLE_FILE.as_posix(), "template.json"]
    assert ".hs-slider__scroll { overflow: visible; }" in style(template)
    manifest = json.loads((template / "template.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "치과"
    assert manifest["extension_css_overrides"] == [ah.DECLARATION]


def test_keeps_the_themes_own_rules_and_changes_nothing_the_second_time(template):
    path = template / ah.STYLE_FILE
    path.parent.mkdir(parents=True)
    path.write_text(BUTTON, encoding="utf-8")

    ah.apply_hero(template)

    assert style(template).startswith(BUTTON)
    assert ah.apply_hero(template) == []


def test_replaces_an_old_block_and_leaves_rules_around_it(template):
    ah.apply_hero(template)
    path = template / ah.STYLE_FILE
    path.write_text(BUTTON + style(template).replace("overflow: visible", "overflow: auto") + "\n.after { color: red; }\n", encoding="utf-8")

    assert ah.apply_hero(template) == [ah.STYLE_FILE.as_posix()]

    text = style(template)
    assert "overflow: auto" not in text and text.startswith(BUTTON) and ".after { color: red; }" in text


def test_does_not_add_a_second_declaration_for_the_same_extension(template):
    declared = {**ah.DECLARATION, "targetVersion": "^2.0"}
    (template / "template.json").write_text(json.dumps({"extension_css_overrides": [declared]}), encoding="utf-8")

    assert ah.apply_hero(template) == [ah.STYLE_FILE.as_posix()]


def test_dry_run_writes_nothing(template):
    assert ah.apply_hero(template, dry_run=True)
    assert not (template / ah.STYLE_FILE).exists()


def test_refuses_a_folder_that_is_not_a_template(tmp_path):
    with pytest.raises(ApplyError):
        ah.apply_hero(tmp_path)


def test_command_warns_when_the_build_does_not_ship_overrides(template, capsys):
    (template / "vite.config.ts").write_text("export default {};\n", encoding="utf-8")

    assert ah.main([str(template)]) == 0
    assert "vite.config.ts" in capsys.readouterr().out


def test_light_banner_waits_for_its_photo_on_a_light_ground(template):
    ah.apply_hero(template)

    rules = [line for line in style(template).splitlines() if "data-header-overlay='light'" in line and "background: var(--color-gray-100" in line]
    assert len(rules) == 1
    assert ":not(.hs-slider--skeleton)" in rules[0]


def test_text_stays_below_the_photo_on_phones_unless_the_theme_places_it_itself(template):
    ah.apply_hero(template)
    assert "41fr" in style(template)

    path = template / ah.STYLE_FILE
    own = ".hs-slider--mobile.hs-slider--header-overlay:not(.hs-slider--promo) .hs-slider__text { padding-top: 452px; }\n"
    path.write_text(own + style(template), encoding="utf-8")

    assert ah.apply_hero(template) == [ah.STYLE_FILE.as_posix()]
    assert "41fr" not in style(template) and style(template).startswith(own)
    assert ah.apply_hero(template) == []


@pytest.mark.parametrize(
    ("rule", "places"),
    [
        (".hs-slider__text { padding-bottom: 300px; }", True),
        (".hs-slider__text { padding: 40px 20px !important; }", True),
        ("html:has(.tools) .hs-slider--full.hs-slider--mobile:not(.hs-slider--promo)::before { max-height: 11rem; }", True),
        ("@media (max-width: 767px) { .hs-slider__text { padding-top: 30px; } }", True),
        ("@media (min-width: 640px) { .hs-slider__text { padding-top: 30px; } }", True),
        ("@media (min-width: 1024px) { .hs-slider--full .hs-slider__text { padding-bottom: 290px; } }", False),
        ("@media (width >= 48rem) { .hs-slider__text { padding-bottom: 290px; } }", False),
        (".hs-slider--full:not(.hs-slider--mobile) .hs-slider__text { padding-bottom: 240px; }", False),
        (".hs-slider--full:not(.hs-slider--promo):not(.hs-slider--mobile)::before { min-height: 612px; }", False),
        (".hs-slider--mobile :is(.hs-slider__text) { padding-top: 452px; }", True),
        (".hs-slider__text { padding-block-start: 452px; }", True),
        ("@media not all and (min-width: 768px) { .hs-slider__text { padding-top: 452px; } }", True),
        ("@media (min-width: 1024px), (max-width: 767px) { .hs-slider__text { padding-top: 452px; } }", True),
        (".hs-slider:not(.hs-slider--promo) .hs-slider__text { padding-top: 452px; }", True),
        ("@media (768px <= width) { .hs-slider__text { padding-top: 40px; } }", False),
        (".hs-slider__text { @variant lg { padding-bottom: 240px; } }", False),
        (".hs-slider__textbox { padding: 12px; }", False),
        (".hs-slider--promo .hs-slider__text { padding-top: 20px; }", False),
        (".hs-slider--skeleton .hs-slider__text { padding-bottom: 20px; }", False),
        (".hs-slider__text { padding-inline: 20px; }", False),
        (".hs-slider__eyebrow::before { content: ''; height: 2px; }", False),
        (".hs-slider__title { font-size: 2rem; padding-bottom: 8px; }", False),
    ],
)
def test_knows_which_theme_rules_place_the_text_on_phones(template, rule, places):
    path = template / "src" / "styles" / "main.css"
    path.parent.mkdir(parents=True)
    path.write_text(rule + "\n", encoding="utf-8")

    assert ah.places_mobile_text(template) is places


def test_command_says_when_the_phone_rule_is_left_out(template, capsys):
    path = template / ah.STYLE_FILE
    path.parent.mkdir(parents=True)
    path.write_text(".hs-slider__text { padding-bottom: 300px; }\n", encoding="utf-8")

    assert ah.main([str(template)]) == 0
    assert "휴대폰" in capsys.readouterr().out
