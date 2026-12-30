"""휴대폰에서 히어로 글이 사진 위로 올라가지 않는지 — 하네스 그림(사진이 높이 41% 에서 끝남)과 같은 배너를 그려 잰다."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import apply_hero as ah  # noqa: E402
import check_site as cs  # noqa: E402

# 확장의 규칙을 줄여 옮긴 본보기. 사진 칸은 밝고 글 자리는 어두워, 흰 글이 사진 위로 올라가면 읽을 수 없다
PLUGIN_CSS = """
body { margin: 0; } * { box-sizing: border-box; }
.hs-slider { position: relative; overflow: hidden; aspect-ratio: 750 / 1000; max-height: 640px; }
.hs-slider__track, .hs-slider__wrapper, .swiper-slide, .hs-slider__slide, .hs-slider__picture { width: 100%; height: 100%; }
.hs-slider__wrapper { display: flex; } .swiper-slide { flex-shrink: 0; } .hs-slider__slide { position: relative; }
.hs-slider__picture { background: linear-gradient(#eee 0 41%, #111 41%); }
.hs-slider__text { --hs-ty: var(--hs-ty-mobile, 100); position: absolute; left: 0; right: 0; top: calc(var(--hs-ty) * 1%);
  transform: translateY(calc(var(--hs-ty) * -1%)); display: flex; flex-direction: column; padding: 72px 16px 76px; color: #fff; }
.hs-slider__title { margin: 0; font-size: 34px; line-height: 1.2; } .hs-slider__description { margin: 0; font-size: 17px; }
.hs-slider__eyebrow { margin: 0; font-size: 13px; } .button { height: 56px; margin: 0; }
"""
FIT = ah.ASSET_FILE.read_text(encoding="utf-8")
STACK = ah.STACK_FILE.read_text(encoding="utf-8")
TOP_JS = """() => { const box = document.querySelector('.hs-slider').getBoundingClientRect();
  const top = document.querySelector('.hs-slider__eyebrow').getBoundingClientRect().top; return { height: box.height, share: (top - box.top) / box.height }; }"""


def page_html(css: str, mobile_y: int = 100, shade: str = "", title: str = "큰 제목이 두 줄로 꺾이는 배너") -> str:
    return (
        f"<style>{PLUGIN_CSS}{css}</style><section class='hs-slider hs-slider--full hs-slider--mobile'><div class='hs-slider__track'>"
        "<div class='hs-slider__wrapper'><div class='swiper-slide'><div class='hs-slider__slide'><picture class='hs-slider__picture'></picture>"
        f"<div class='hs-slider__text {shade}' style='--hs-ty-mobile: {mobile_y};'><div class='hs-slider__scroll'>"
        f"<p class='hs-slider__eyebrow'>작은 머리글</p><h2 class='hs-slider__title'>{title}</h2>"
        "<p class='hs-slider__description'>설명은 휴대폰에서 두세 줄이 되는 길이로 적는다. 좁은 창에서는 더 길어진다.</p><p class='button'>단추</p>"
        "</div></div></div></div></div></div></section>"
    )


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


@pytest.fixture
def page(browser):
    opened = browser.new_page(viewport={"width": 375, "height": 900})
    yield opened
    opened.close()


@pytest.mark.parametrize("width", [320, 375, 430, 767])
def test_long_text_makes_the_banner_taller_instead_of_covering_the_photo(page, width):
    page.set_viewport_size({"width": width, "height": 900})
    page.set_content(page_html(FIT + STACK))

    assert page.evaluate(TOP_JS)["share"] >= 0.41 - 0.001  # 화면 점 하나보다 작은 반올림
    assert cs.hero_text_contrast(page) == []


def test_without_the_rule_the_text_covers_the_photo(page):
    page.set_viewport_size({"width": 320, "height": 900})
    page.set_content(page_html(FIT))

    assert page.evaluate(TOP_JS)["share"] < 0.41


def test_short_text_keeps_the_banner_as_it_was(page):
    page.set_content(page_html(FIT, title="짧다"))
    before = page.evaluate(TOP_JS)
    page.set_content(page_html(FIT + STACK, title="짧다"))

    assert page.evaluate(TOP_JS) == pytest.approx(before)


def test_text_that_the_operator_moved_stays_where_it_was_put(page):
    page.set_content(page_html(FIT, mobile_y=0))
    before = page.evaluate(TOP_JS)
    page.set_content(page_html(FIT + STACK, mobile_y=0))

    assert page.evaluate(TOP_JS) == pytest.approx(before)


@pytest.mark.parametrize("shade", ["hs-slider__text--dark", "hs-slider__text--light"])
def test_banner_that_shades_its_photo_behind_the_text_is_left_alone(page, shade):
    page.set_content(page_html(FIT, shade=shade))
    before = page.evaluate(TOP_JS)
    page.set_content(page_html(FIT + STACK, shade=shade))

    assert page.evaluate(TOP_JS) == pytest.approx(before)


def test_narrow_phone_reports_only_what_the_standard_width_did_not(page):
    page.set_content(page_html(FIT))
    wide = cs.hero_text_contrast(page)

    narrow = cs.narrow_hero_contrast(page, 375, wide)

    assert narrow and all(text.startswith("창 폭 320px 에서 ") for text in narrow)
    assert page.viewport_size["width"] == 375
    assert cs.narrow_hero_contrast(page, 1440, []) == []
    assert cs.narrow_hero_contrast(page, 375, [text.removeprefix("창 폭 320px 에서 ") for text in narrow]) == []
