"""꼬리 펼침 목록 검사 시험 — 펼친 뒤의 자리와 글자 대비를 밝은 화면과 어두운 화면으로 잰다."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_site as cs  # noqa: E402
import footer_popups as fp  # noqa: E402

# 짙은 꼬리. 언어 목록은 위로, 통화 목록은 흐름 안에서 열린다. 고른 줄(.on)의 바탕과 글자색을 시험마다 바꾼다
PAGE = """<style>body {{ margin: 0; background: #fff; }} footer {{ background: #1b1c16; color: #f3f0e3; margin-top: 1200px; padding: 40px; }}
button {{ color: inherit; background: none; border: 0; }} .wrap {{ position: relative; }}
.up {{ position: absolute; bottom: 100%; background: #2a2c23; padding: 8px; }} .down {{ position: absolute; top: 100%; background: #2a2c23; height: 200px; }}
.on {{ background: {light}; }} html.dark .on {{ background: {dark}; }}</style>
<footer><div class="wrap"><button aria-expanded="false" aria-label="언어">한국어</button><div class="{place}" hidden><p class="on">한국어</p><p>English</p><p class="on">🇰🇷</p></div></div></footer>
<script>const b = document.querySelector('button'); b.addEventListener('click', () => {{ const open = b.getAttribute('aria-expanded') !== 'true';
  b.setAttribute('aria-expanded', open); b.nextElementSibling.hidden = !open; }});</script>"""
READABLE, WHITE = "#34362c", "#ffffff"


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


def measure(browser, light=READABLE, dark=READABLE, place="up") -> dict:
    page = browser.new_page()
    page.set_content(PAGE.format(light=light, dark=dark, place=place))
    result = fp.footer_popups(page)
    result["left_dark"] = page.evaluate("document.documentElement.classList.contains('dark')")
    result["left_open"] = page.evaluate("document.querySelector('button').getAttribute('aria-expanded')")
    page.close()
    return result


def test_a_readable_list_that_opens_upward_passes_and_the_page_is_put_back(browser):
    assert measure(browser) == {"offscreenPopups": [], "faintPopups": [], "left_dark": False, "left_open": "false"}


def test_reports_text_that_sinks_into_the_opened_list(browser):
    result = measure(browser, light=WHITE)

    assert len(result["faintPopups"]) == 1
    assert "언어" in result["faintPopups"][0] and "한국어" in result["faintPopups"][0] and "밝은 화면" in result["faintPopups"][0]


def test_reports_text_that_sinks_only_in_the_dark_theme(browser):
    result = measure(browser, dark=WHITE)

    assert len(result["faintPopups"]) == 1 and "어두운 화면" in result["faintPopups"][0]


def test_a_translucent_row_is_judged_by_the_color_it_shows_over_the_panel(browser):
    """고른 줄의 바탕은 흔히 옅은 덮개다. 덮개 색을 그대로 바탕으로 읽으면 멀쩡한 목록이 오류가 된다."""
    assert measure(browser, light="rgba(255, 255, 255, .08)", dark="rgba(255, 255, 255, .08)")["faintPopups"] == []
    assert len(measure(browser, light="rgba(255, 255, 255, .9)")["faintPopups"]) == 1


def test_reads_a_list_hidden_by_opacity_and_text_written_beside_an_icon(browser):
    page = browser.new_page()
    page.set_content("""<style>footer { margin-top: 1200px; padding: 40px; background: #fff; } .list { opacity: 0; color: #eee; } .open .list { opacity: 1; }</style>
<footer><button aria-expanded="false" aria-label="언어" onclick="this.parentElement.classList.toggle('open')">한국어</button>
<div class="list"><p>English</p><p><span>*</span> Deutsch</p></div></footer>""")
    faint = " ".join(fp.footer_popups(page)["faintPopups"])
    page.close()

    assert "English" in faint and "Deutsch" in faint


def test_reports_a_list_that_opens_below_the_page(browser):
    assert "언어 · 아래로" in measure(browser, place="down")["offscreenPopups"][0]


def test_site_check_turns_faint_popup_text_into_an_error():
    found = cs.judge_page("/", 1440, {"scrollWidth": 1440, "innerWidth": 1440, "textLength": 800, "faintPopups": ["통화 · KRW 1.55(밝은 화면)"]}, [])

    assert [item.key for item in found] == ["b-popup-contrast"]
    assert "1.55" in found[0].message and "b-popup-contrast" not in cs.SITE_DATA_KEYS
