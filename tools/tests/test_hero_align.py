"""히어로 글이 머리 로고와 같은 선에서 시작하는지 재는 검사의 시험 — 확장의 글 상자를 작게 그려 화면에서 잰다."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_site as cs  # noqa: E402
import hero_align as ha  # noqa: E402

# 확장의 자리 규칙 그대로: 남는 폭 × 위치 값만큼 글 상자의 왼쪽을 띄운다
CSS = """
body { margin: 0; } .g7-site-header a { margin-left: 32px; } .g7-site-header.center a { margin-left: 500px; }
.hs-slider { overflow: hidden; } .hs-slider__wrapper { display: flex; } .hs-slider__slide { flex: 0 0 100%; }
.hs-slider__text { --hs-tx: var(--hs-tx-pc, 0); box-sizing: border-box; padding: 0 32px; }
.hs-slider--mobile .hs-slider__text { --hs-tx: var(--hs-tx-mobile, 0); }
.hs-slider__textbox { width: 55%; margin-left: calc((100% - 55%) * var(--hs-tx) / 100); }
"""


def slide(pc: int = 0, mobile: int = 0, align: str = "left", inner: str = "", kind: str = "") -> str:
    return (
        f"<div class='hs-slider__slide {kind}'><div class='hs-slider__text' style='--hs-tx-pc:{pc};--hs-tx-mobile:{mobile}'>"
        f"<div class='hs-slider__textbox'><div class='hs-slider__scroll' style='text-align:{align};{inner}'>"
        "<p class='hs-slider__line hs-slider__title'>제목</p></div></div></div></div>"
    )


def page_html(*slides: str, kind: str = "hs-slider--full", header: str = "") -> str:
    return (
        f"<style>{CSS}</style><header class='g7-site-header {header}'><a href='/'><span>로고</span></a></header>"
        f"<div class='hs-slider {kind}'><div class='hs-slider__wrapper'>{''.join(slides)}</div></div>"
    )


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


def measure(browser, html: str) -> dict:
    page = browser.new_page(viewport={"width": 1000, "height": 700})
    try:
        page.set_content(html)
        return ha.hero_align(page)
    finally:
        page.close()


def test_text_on_the_logo_line_is_fine_on_every_slide(browser):
    assert measure(browser, page_html(slide(), slide())) == {"heroOffLine": [], "heroNudged": []}


def test_a_small_position_value_is_left_to_the_operator_with_the_slide_and_device(browser):
    desktop = measure(browser, page_html(slide(), slide(pc=8, mobile=7)))
    phone = measure(browser, page_html(slide(pc=8, mobile=7), kind="hs-slider--full hs-slider--mobile"))

    assert desktop["heroOffLine"] == [] and phone["heroOffLine"] == []
    assert desktop["heroNudged"] == ["2장 · PC 글 가로 위치 8"]
    assert phone["heroNudged"] == ["1장 · 휴대폰 글 가로 위치 7"]


def test_padding_added_by_the_theme_is_the_themes_job_even_with_a_position_value(browser):
    alone = measure(browser, page_html(slide(inner="padding-left:29px")))
    both = measure(browser, page_html(slide(pc=8, inner="padding-left:29px")))

    assert alone == {"heroOffLine": ["1장 · 로고보다 29px 안쪽"], "heroNudged": []}
    assert both == {"heroOffLine": ["1장 · 로고보다 29px 안쪽"], "heroNudged": ["1장 · PC 글 가로 위치 8"]}


@pytest.mark.parametrize("html", [
    page_html(slide(pc=50)),                                   # 일부러 가운데로 옮긴 글
    page_html(slide(align="center")),                          # 가운데 정렬
    page_html(slide(pc=8), kind=""),                           # 본문 폭 배너는 상자 안쪽 여백이 따로 있다
    page_html(slide(pc=8, kind="hs-slider__slide--promo")),    # 프로모션형은 확장의 배치를 쓴다
    page_html(slide(), header="center"),                       # 로고가 가운데인 머리
    "<p>배너 없는 화면</p>",
])
def test_deliberate_layouts_are_not_reported(browser, html):
    assert measure(browser, html) == {"heroOffLine": [], "heroNudged": []}


def test_site_check_splits_theme_offsets_from_banner_values():
    survey = {"scrollWidth": 768, "innerWidth": 768, "textLength": 800, "heroOffLine": ["1장 · 로고보다 29px 안쪽"], "heroNudged": ["1장 · PC 글 가로 위치 8"]}

    found = cs.judge_page("/", 768, survey, [])

    assert [item.key for item in found] == ["b-hero-align", "b-hero-position"]
    assert "apply_body.py" in found[0].message and "0" in found[1].message
    assert [cs.is_site_data(item) for item in found] == [False, True]
