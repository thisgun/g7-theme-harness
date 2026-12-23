"""히어로 글 넘침 검사 시험 — 확장과 같은 구조의 작은 배너를 그려, 덮기 CSS 가 없을 때 잡고 있을 때 통과하는지 본다."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import apply_hero as ah  # noqa: E402
import check_site as cs  # noqa: E402
import hero_text_fit as hf  # noqa: E402

# 확장의 높이 규칙만 줄여 옮긴 본보기 — 그림 비율로 높이를 정하고 넘치는 글은 상자 안에서 스크롤한다
PLUGIN_CSS = """
body { margin: 0; } * { box-sizing: border-box; }
.hs-slider { position: relative; overflow: hidden; aspect-ratio: 1920 / 640; }
.hs-slider--full { max-height: 640px; }
.hs-slider__track, .hs-slider__wrapper, .swiper-slide, .hs-slider__slide, .hs-slider__picture { width: 100%; height: 100%; }
.hs-slider__wrapper { display: flex; } .swiper-slide { flex-shrink: 0; } .hs-slider__slide { position: relative; }
.hs-slider__text { position: absolute; left: 0; right: 0; top: 100%; transform: translateY(-100%); max-height: 100%;
  display: flex; flex-direction: column; padding: 110px 32px 76px; }
.hs-slider__scroll { min-height: 0; overflow-y: auto; width: 100%; max-width: 1216px; margin: 0 auto; }
.hs-slider__title { margin: 0; font-size: 36px; } .hs-slider__description { margin: 0; font-size: 18px; }
.hs-slider__arrow { position: absolute; top: 50%; width: 32px; height: 32px; margin-top: -16px; }
.hs-slider__prev { left: 4px; } .hs-slider__next { right: 4px; }
@media (max-width: 1023px) { .hs-slider__arrow { display: none; } }
"""
SLIDE = """<div class="swiper-slide"><div class="hs-slider__slide"><picture class="hs-slider__picture"></picture>
<div class="hs-slider__text"><div class="hs-slider__scroll"><h2 class="hs-slider__title">{title}</h2>
<p class="hs-slider__description">설명</p><div><a>단추</a></div></div></div></div></div>"""


def page_html(extra_css: str) -> str:
    slides = SLIDE.format(title="짧은 제목") + SLIDE.format(title="둘째 장<br>제목은<br>세 줄이다")
    return (
        f"<style>{PLUGIN_CSS}{extra_css}</style><section class='hs-slider hs-slider--full'>"
        f"<div class='hs-slider__track'><div class='hs-slider__wrapper'>{slides}</div></div>"
        "<button class='hs-slider__arrow hs-slider__prev'></button><button class='hs-slider__arrow hs-slider__next'></button></section>"
    )


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


def measure(browser, html: str, width: int) -> dict:
    page = browser.new_page(viewport={"width": width, "height": 900})
    try:
        page.set_content(html)
        return hf.hero_text_fit(page, width)
    finally:
        page.close()


def test_reports_every_slide_whose_text_scrolls_between_the_standard_widths(browser):
    found = measure(browser, page_html(""), 768)["heroCuts"]

    assert [text.split(" ·")[0] for text in found] == ["1장", "2장", "긴 문구 시험 1장", "긴 문구 시험 2장"]
    assert "768·820" in found[0] and "768·820·900·1024px" in found[1]


@pytest.mark.parametrize("width", hf.FIT_WIDTHS)
def test_fit_rules_show_all_text_away_from_the_arrows_even_at_the_length_limit(browser, width):
    rules = ah.ASSET_FILE.read_text(encoding="utf-8")

    assert measure(browser, page_html(rules), width) == {"heroCuts": [], "heroArrows": []}


def test_reports_arrows_that_touch_the_text_only_where_arrows_are_shown(browser):
    found = measure(browser, page_html(""), 768)["heroArrows"]

    assert any(text.startswith("2장 · 창 폭 1024·1180·1280px") for text in found)
    assert not any("768" in text for text in found)


def test_hiding_the_scrollbar_without_making_room_is_still_reported(browser):
    found = measure(browser, page_html(".hs-slider__scroll { overflow: visible !important; }"), 768)["heroCuts"]

    assert found


def test_page_without_a_hero_has_nothing_to_report(browser):
    assert measure(browser, "<p>본문</p>", 768) == {}


def test_site_check_turns_cut_text_and_touching_arrows_into_errors():
    survey = {"scrollWidth": 768, "innerWidth": 768, "textLength": 800, "heroCuts": ["1장 · 창 폭 1180px 에서 스크롤되거나 잘림"], "heroArrows": ["1장 · 창 폭 1024px"]}

    found = cs.judge_page("/", 768, survey, [])

    assert [item.key for item in found] == ["b-hero-scroll", "b-hero-arrow"]
    assert "1180px" in found[0].message and "apply_hero.py" in found[0].message


# 확장은 화살표와 점의 색을 .hs-slider 의 변수로 정한다(흰색). 머리가 겹치는 배너는 문서 뿌리에 지금 장의 바탕 밝기를 적는다
CONTROLS = """<html data-header-overlay="{tone}"><style>.hs-slider {{ --swiper-navigation-color: #ffffff; --swiper-pagination-color: #ffffff; --swiper-pagination-bullet-inactive-color: #ffffff; }}
.hs-slider__arrow {{ color: var(--swiper-navigation-color); }} .hs-slider__bullet {{ background: var(--swiper-pagination-bullet-inactive-color); }}
.hs-slider__bullet--active {{ background: var(--swiper-pagination-color); }} {css}</style>
<section class="hs-slider hs-slider--full hs-slider--header-overlay"><button class="hs-slider__arrow">다음</button><button class="hs-slider__bullet">1</button>
<button class="hs-slider__bullet hs-slider__bullet--active">2</button></section></html>"""
CONTROL_COLORS_JS = """() => [getComputedStyle(document.querySelector('.hs-slider__arrow')).color,
  ...[...document.querySelectorAll('.hs-slider__bullet')].map((el) => getComputedStyle(el).backgroundColor)]"""


@pytest.mark.parametrize("tone, color", [("light", "rgb(17, 24, 39)"), ("dark", "rgb(255, 255, 255)")])
def test_arrows_and_dots_turn_dark_only_on_a_bright_banner(browser, tone, color):
    page = browser.new_page()
    page.set_content(CONTROLS.format(tone=tone, css=ah.ASSET_FILE.read_text(encoding="utf-8")))
    colors = page.evaluate(CONTROL_COLORS_JS)
    page.close()

    assert colors == [color] * 3
