"""머리 단추의 마우스 올림 모양 시험 — 로고는 바탕이 없고, 메뉴는 네모, 오른쪽 아이콘은 원인지 브라우저로 잰다."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import apply_header as ah  # noqa: E402

CLEAR = "rgba(0, 0, 0, 0)"
# 기본 템플릿이 배너 위의 머리에 거는 규칙(모든 링크·단추에 같은 바탕, !important)을 줄여 옮겼다
BASE_CSS = """
:root { --color-white: #fff; --color-gray-50: #fafafa; --color-gray-200: #ddd; --color-gray-800: #333; --color-gray-900: #111; }
* { box-sizing: border-box; } body { margin: 0; } a, button { display: inline-flex; border: 0; background: transparent; padding: 0; }
.p-2 { padding: 8px; } .rounded-lg { border-radius: 14px; } .icon { width: 14px; height: 16px; } .avatar { width: 90px; height: 32px; }
html[data-header-overlay-active] .g7-site-header { --g7-header-hover: rgba(255, 255, 255, 0.16); }
html[data-header-overlay-active] .g7-site-header :is(a, button):not([class^="bg-"], .btn-primary):not(.g7-site-header :is([class^="bg-"], .btn-primary) *):not(form *):hover {
  background-color: var(--g7-header-hover) !important;
}
"""
BODY = """<header class="g7-site-header VAR_OPEN">
<a href="/" id="logo" class="g7-header-logo">로고</a><button id="menu">메뉴</button>
<div class="g7-header-actions"><button id="search" class="relative p-2"><i class="icon"></i></button>
<div><button id="theme" class="p-2 rounded-lg"><i class="icon"></i></button><div><button id="item" class="px-4">항목</button></div></div>
<a id="cart" class="p-2 rounded-lg"><i class="icon"></i></a><div><button id="user" class="p-2"><i class="avatar"></i></button></div>
<div><a id="login" class="px-2.5 py-2">로그인</a></div></div></header>"""
STATES = {
    "banner": ('data-header-overlay-active="dark"', ""),
    "banner-panel-open": ('data-header-overlay-active="dark"', "g7-header-open"),
    "scrolled": ("", ""),
    "scrolled-dark": ('class="dark"', ""),
}


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


@pytest.fixture(params=STATES)
def header(request, browser):
    html_attrs, opened = STATES[request.param]
    page = browser.new_page()
    css = BASE_CSS + ah.load_fragments(ah.ASSET_DIR)["CSS"]
    page.set_content(f"<!doctype html><html {html_attrs}><style>{css}</style>{BODY.replace('VAR_OPEN', opened)}</html>")
    yield request.param, page
    page.close()


def hovered(page, name: str) -> dict:
    page.hover(f"#{name}")
    page.wait_for_timeout(300)
    return page.eval_on_selector(
        f"#{name}",
        "e => { const s = getComputedStyle(e), r = e.getBoundingClientRect(); return {back: s.backgroundColor, radius: parseFloat(s.borderRadius), w: r.width, h: r.height} }",
    )


def test_logo_never_gets_a_hover_background(header):
    _, page = header
    assert hovered(page, "logo")["back"] == CLEAR


def test_right_icons_get_a_circle_in_every_state(header):
    _, page = header
    for name in ("search", "theme", "cart"):
        box = hovered(page, name)
        assert box["back"] != CLEAR, name
        assert box["w"] == box["h"] == 36, name
        assert box["radius"] >= box["w"] / 2, name


def test_member_button_is_a_pill_and_keeps_its_width(header):
    _, page = header
    box = hovered(page, "user")
    assert box["w"] == 106 and box["radius"] >= box["h"] / 2 and box["back"] != CLEAR


def test_menu_and_text_links_keep_the_square_shape(header):
    state, page = header
    for name in ("menu", "login", "item"):
        box = hovered(page, name)
        assert box["radius"] == 0, name
        assert (box["back"] != CLEAR) == (state == "banner"), name
