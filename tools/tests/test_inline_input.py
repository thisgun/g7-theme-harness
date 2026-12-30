"""단추 옆에서 늘어나는 입력 칸이 단추를 화면 밖으로 밀지 않는지 본다.

폭을 정하지 않은 입력 칸은 브라우저마다 기본 폭이 다르다. 파이어폭스가 가장 넓게 그려, 주문서의 할인 코드 줄이 그 브라우저에서만 넘쳤다.
"""
from pathlib import Path

import pytest

BODY_CSS = (Path(__file__).resolve().parents[2] / "assets" / "body" / "body.css").read_text(encoding="utf-8")
START = "/* 줄 안에서 늘어나는 입력 칸"
UTILITIES = "@layer base, utilities; @layer utilities { .flex {display: flex} .flex-col {flex-direction: column} .flex-1 {flex: 1 1 0%} .gap-2 {gap: 8px} .min-w-24 {min-width: 96px} }"


def rule() -> str:
    start = BODY_CSS.index(START)
    return BODY_CSS[start : BODY_CSS.index("\n}\n", start) + 3]


@pytest.fixture(scope="module")
def page():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        opened = browser.new_page(viewport={"width": 375, "height": 600})
        yield opened
        browser.close()


def show(page, body: str) -> None:
    # size 를 크게 줘 파이어폭스처럼 기본 폭이 넓은 입력 칸을 흉내 낸다
    page.set_content(f"<!doctype html><style>{UTILITIES} * {{box-sizing: border-box}} body {{margin: 16px}} button {{flex: none; width: 64px}} {rule()}</style>{body}")


def test_the_button_beside_a_growing_input_stays_on_the_screen(page):
    show(page, '<div class="flex"><div class="flex-1 flex gap-2"><input class="flex-1" size="60"><button>적용</button></div></div>')

    assert page.evaluate("document.documentElement.scrollWidth") == 375
    assert page.evaluate("document.querySelector('input').offsetWidth") == 343 - 64 - 8


def test_a_width_the_class_sets_and_a_checkbox_are_left_alone(page):
    show(page, '<div class="flex" style="width: 60px"><input class="flex-1 min-w-24" id="least"></div><div class="flex"><input type="checkbox" class="flex-1" id="agree"></div>')

    least, agree = page.evaluate("[document.getElementById('least').offsetWidth, getComputedStyle(document.getElementById('agree')).minWidth]")
    assert least == 96 and agree == "auto"
