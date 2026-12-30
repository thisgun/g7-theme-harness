"""체크박스와 라디오가 브라우저의 파란색이 아니라 테마의 색으로 켜지는지 본다."""
from pathlib import Path

import pytest

BODY_CSS = (Path(__file__).resolve().parents[2] / "assets" / "body" / "body.css").read_text(encoding="utf-8")
START = "/* 체크박스와 라디오의 색"
THEME = "@layer base, utilities; :root {--color-blue-600: rgb(120, 60, 20); --color-blue-400: rgb(220, 160, 120)} @layer utilities { .accent-gray-900 {accent-color: rgb(17, 24, 39)} }"
BODY = '<input type="checkbox" checked id="agree"><input type="radio" checked id="pay"><input type="checkbox" checked class="accent-gray-900" id="own">'


def rule() -> str:
    start = BODY_CSS.index(START)
    return BODY_CSS[start : BODY_CSS.index("\n}\n", start) + 3]


@pytest.fixture(scope="module")
def page():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        opened = browser.new_page()
        yield opened
        browser.close()


@pytest.mark.parametrize("mode, color", [("", "rgb(120, 60, 20)"), ("dark", "rgb(220, 160, 120)")])
def test_checked_boxes_use_the_theme_color_unless_a_class_sets_one(page, mode, color):
    page.set_content(f'<!doctype html><html class="{mode}"><style>{THEME} {rule()}</style>{BODY}</html>')

    colors = page.evaluate("['agree', 'pay', 'own'].map(id => getComputedStyle(document.getElementById(id)).accentColor)")
    assert colors == [color, color, "rgb(17, 24, 39)"]
