"""serif_font 의 동작 시험 — 테마의 글꼴이 명조로 나오는 자리만 찾는다."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_theme as ck  # noqa: E402
import serif_font as sf  # noqa: E402
from test_check_theme import CSS, KEEP_ALL, add_partial, keys, pair, write  # noqa: E402, F401

MAIN = Path("src/styles/main.css")
HERO = Path("src/styles/overrides/sirsoft-hero_section.css")
USES_SERIF = '<h2 class="font-serif text-3xl break-keep">$t:home.title</h2>'


def style(root: Path, extra: str, name: Path = MAIN) -> None:
    write(root / name, CSS + KEEP_ALL + extra)


@pytest.mark.parametrize("extra", [
    '@theme { --font-serif: "AppleMyungjo", "Batang", serif; }',
    "@theme { --font-display: Georgia, serif; }",
    ".price { font-family: 'Nanum Myeongjo'; }",
    ".num { font: 700 2rem/1.2 \"Noto Serif KR\", sans-serif; }",
    ".h { font-family: var(--font-en), 'Nanum Myeongjo', serif; }",
    ".h { font-family: 'MaruBuri'; }",
    "@source './src/*.ts';\n.a { font-family: Georgia, serif; }\n/* 끝 */",
])
def test_reports_serif_family_in_styles(pair, extra):  # noqa: F811
    root, _ = pair
    style(root, extra)

    places = sf.serif_places(root)

    assert len(places) == 1
    assert "src/styles/main.css" in places[0]


def test_reports_serif_in_override_css(pair):  # noqa: F811
    root, _ = pair
    write(root / HERO, ".hs-slider__title { font-family: Georgia, serif; }")

    assert "sirsoft-hero_section.css" in sf.serif_places(root)[0]


@pytest.mark.parametrize("extra", [
    "@theme { --font-serif: var(--font-sans); }",
    '@theme { --font-sans: "Pretendard Variable", Pretendard, ui-sans-serif, sans-serif; }',
    ".t { font-family: var(--font-serif); }\n@theme { --font-serif: var(--font-sans); }",
    ".t { font: 700 1rem/1.3 var(--font-sans), serif; }",
    "/* --font-serif: Georgia, serif; */",
    ".t { font: 700 clamp(1rem, 2vw, 2rem)/1.2 Pretendard, serif; }",
    ".t { font-family: 'Noto Sans Georgian', sans-serif; }",
    ".font-serif { font-family: var(--font-sans); }",
    ".t { font-family: ui-monospace, monospace; font-size: 1rem; }",
])
def test_sans_and_comments_pass(pair, extra):  # noqa: F811
    root, _ = pair
    style(root, extra)

    assert sf.serif_places(root) == []


def test_font_serif_class_without_token_falls_back_to_the_framework_serif(pair):  # noqa: F811
    root, _ = pair
    add_partial(root, "_intro", USES_SERIF)

    places = sf.serif_places(root)

    assert len(places) == 1
    assert "font-serif" in places[0] and "_intro" in places[0]
    style(root, "@theme { --font-serif: var(--font-sans); }")
    assert sf.serif_places(root) == []


def test_class_rule_that_sets_the_font_counts_as_the_token(pair):  # noqa: F811
    root, _ = pair
    style(root, "[class*='font-serif'] { font-family: var(--font-sans); }")
    add_partial(root, "_intro", USES_SERIF)

    assert sf.serif_places(root) == []


def test_token_after_a_glob_string_is_still_read(pair):  # noqa: F811
    root, _ = pair
    style(root, "@source './src/*.ts';\n@theme { --font-serif: var(--font-sans); }\n/* 끝 */")
    add_partial(root, "_intro", USES_SERIF)

    assert sf.serif_places(root) == []


def test_font_serif_in_a_component_is_reported(pair):  # noqa: F811
    root, _ = pair
    write(root / "src" / "components" / "Title.tsx", 'export const Title = () => <h2 className="font-serif">x</h2>;')

    assert "Title.tsx" in sf.serif_places(root)[0]


def test_applied_font_serif_without_token_is_reported(pair):  # noqa: F811
    root, _ = pair
    style(root, ".accent { @apply font-serif italic; }")

    assert len(sf.serif_places(root)) == 1


def test_font_serif_in_layout_comment_or_longer_name_is_ignored(pair):  # noqa: F811
    root, _ = pair
    add_partial(root, "_intro", '<!-- font-serif --><p class="my-font-serif-x break-keep">$t:home.title</p>')

    assert sf.serif_places(root) == []


def test_serif_token_is_reported_once_however_many_places_use_it(pair):  # noqa: F811
    root, _ = pair
    style(root, "@theme { --font-serif: Georgia, serif; }\n.a { font-family: var(--font-serif); }")
    add_partial(root, "_intro", USES_SERIF * 3)

    assert len(sf.serif_places(root)) == 1


def test_theme_check_warns_with_the_place(pair):  # noqa: F811
    root, base = pair
    style(root, "@theme { --font-serif: Georgia, serif; }")

    found = ck.run_checks(root, base)

    assert keys(found) == ["serif-font"]
    assert found[0].level == ck.WARNING
    assert "--font-serif" in found[0].message
