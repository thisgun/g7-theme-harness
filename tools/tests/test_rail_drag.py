"""상품 줄 끌기 검사의 시험 — 끌리는 줄, 단추만 있는 줄, 끌면 상품이 열리는 줄을 작게 지어 끌어 본다."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_site as cs  # noqa: E402
import rail_drag as rd  # noqa: E402

CSS = """body { margin: 0; } .view { width: 800px; overflow: hidden; } .track { display: grid; grid-auto-flow: column;
grid-auto-columns: 200px; gap: 16px; } .native { overflow-x: auto; } .card { height: 260px; background: #ddd; user-select: none; }"""
# 끄는 동안 줄을 옮긴다. guard 면 놓은 자리의 누름을 막는다
DRAG_JS = """(guard) => { const track = document.querySelector('.track'); let from = null; let moved = false; let at = 0;
document.addEventListener('pointerdown', (e) => { from = e.clientX; moved = false; });
document.addEventListener('pointermove', (e) => { if (from === null) return; moved = true; track.style.transform = `translateX(${at + e.clientX - from}px)`; });
document.addEventListener('pointerup', (e) => { if (from !== null) at += e.clientX - from; from = null; });
document.addEventListener('dragstart', (e) => e.preventDefault());
document.addEventListener('click', (e) => { if (guard && moved) { e.preventDefault(); return; } if (e.target.closest('.track')) location.hash = 'opened'; }); }"""


def rail_html(cards: int = 8, native: bool = False, title: str = "신상품") -> str:
    items = "".join(f"<div class='card'>상품 {number}</div>" for number in range(cards))
    kind = "track native" if native else "track"
    return f"<style>{CSS}</style><section><h2>{title}</h2><div class='view'><div class='{kind}' data-product-rail-track>{items}</div></div></section>"


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


def drag(browser, html: str, width: int = 1440, script=None) -> list:
    page = browser.new_page(viewport={"width": width, "height": 700})
    try:
        page.set_content(html)
        if script is not None:
            page.evaluate(DRAG_JS, script)
        return rd.rail_drag(page, width)["railStuck"]
    finally:
        page.close()


def test_a_rail_that_follows_the_mouse_is_fine(browser):
    assert drag(browser, rail_html(), script=True) == []


def test_a_rail_with_only_native_scrolling_does_not_follow_the_mouse(browser):
    assert drag(browser, rail_html(native=True)) == ["1번째 줄 「신상품」 · 끌어도 넘어가지 않음"]


def test_a_product_name_is_not_taken_for_the_rail_title(browser):
    html = rail_html(native=True, title="").replace("<h2></h2>", "").replace("상품 0", "<h3>칠면조 저키</h3>")

    assert drag(browser, html) == ["1번째 줄 · 끌어도 넘어가지 않음"]


def test_dragging_must_not_open_the_product_under_the_mouse(browser):
    # 줄이 마우스를 따라가므로 누른 카드와 놓은 카드가 같아 누름이 생긴다
    assert drag(browser, rail_html(title=""), script=False) == ["1번째 줄 · 끌었더니 상품 화면이 열림"]


def test_a_rail_whose_cards_all_fit_and_narrow_screens_are_skipped(browser):
    assert drag(browser, rail_html(cards=3)) == []
    assert drag(browser, rail_html(native=True), width=768) == []


def test_the_rail_is_dragged_at_the_width_being_checked(browser):
    # 앞선 히어로 검사가 창을 좁혀 두면 줄이 화면 밖으로 나가 끌리지 않는다
    page = browser.new_page(viewport={"width": 320, "height": 700})
    page.set_content(rail_html())
    page.evaluate(DRAG_JS, True)

    assert rd.rail_drag(page, 1440) == {"railStuck": []}
    assert page.viewport_size["width"] == 1440
    page.close()


def test_site_check_reports_the_rail_with_the_tool_that_fixes_it():
    survey = {"scrollWidth": 1440, "innerWidth": 1440, "textLength": 800, "squeezed": [], "overlaps": [], "rawKeys": [], "railStuck": ["1번째 줄 · 끌어도 넘어가지 않음"]}

    found = cs.judge_page("/", 1440, survey, [])

    assert [item.key for item in found] == ["b-rail-drag"]
    assert "1번째 줄" in found[0].message and "apply_rail.py" in found[0].message
