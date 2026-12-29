"""아이폰은 16px 보다 작은 입력 칸을 누르면 화면을 확대한다 — 그런 칸을 찾고, 본문 스타일이 그것을 막는지 본다."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from input_zoom import input_zoom  # noqa: E402

BODY_CSS = (Path(__file__).resolve().parents[2] / "assets/body/body.css").read_text(encoding="utf-8")
# 원본 화면이 쓰는 글자 크기 클래스는 레이어 안에 있다
UTILITIES = "@layer utilities {.text-sm {font-size: 14px} .text-xs {font-size: 12px} .text-lg {font-size: 18px} .hidden {display: none}}"
FORM = """<div class="hidden"><input name="q" class="text-sm" placeholder="검색어를 입력하세요"></div>
<input id="quantity" type="number" class="text-sm" value="1"><textarea name="body" class="text-xs"></textarea>
<input name="title" class="text-lg"><input name="locked" class="text-sm" disabled><input name="agree" type="checkbox" class="text-sm"><input type="submit" class="text-sm" value="보내기">
<select name="sort" class="text-sm"><option>최신순</option></select>"""


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


def look(browser, html, width=375):
    page = browser.new_page(viewport={"width": width, "height": 800})
    try:
        page.set_content(html)
        return input_zoom(page, width).get("zoomingInputs", [])
    finally:
        page.close()


def test_small_inputs_are_found_even_while_the_drawer_is_closed(browser):
    found = " / ".join(look(browser, f"<style>{UTILITIES}</style>{FORM}"))

    assert "q 14px" in found and "quantity 14px" in found and "body 12px" in found and "sort 14px" in found
    assert "title" not in found and "agree" not in found and "locked" not in found and "보내기" not in found


def test_a_wide_screen_is_not_a_phone(browser):
    assert look(browser, f"<style>{UTILITIES}</style>{FORM}", width=768) == []


def test_the_body_style_keeps_phones_from_zooming_and_leaves_larger_text_alone(browser):
    html = f"<style>{UTILITIES}{BODY_CSS}</style>{FORM}"

    assert look(browser, html) == []

    page = browser.new_page(viewport={"width": 375, "height": 800})
    page.set_content(html)
    size = "(name) => getComputedStyle(document.querySelector(`[name=${name}]`)).fontSize"
    assert page.evaluate(size, "title") == "18px"
    page.set_viewport_size({"width": 768, "height": 800})
    assert page.evaluate(size, "sort") == "14px"
    page.close()
