"""머리 로고 검사 시험 — 어두운 배너 위의 투명 머리를 작게 그려, 로고가 묻히면 잡고 바꿔 끼우면 통과하는지 본다."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import apply_header as ah  # noqa: E402
import check_site as cs  # noqa: E402
import header_logo as hl  # noqa: E402

PAGE_CSS = """
body { margin: 0; height: 4000px; background: #fff; } html.dark body { background: #111; }
.g7-site-header { position: sticky; top: 0; z-index: 2; height: 64px; background: #fff; } html.dark .g7-site-header { background: #111; }
html[data-header-overlay-active] .g7-site-header { background: transparent !important; }
.hero { height: 500px; margin-top: -64px; background: VAR_BANNER; }
.hidden { display: none; } html.dark .dark\\:hidden { display: none; } html.dark .dark\\:block { display: block; }
"""
# 맨 위에서만 겹침 속성을 단다(기본 템플릿의 headerOverlay.ts 와 같은 때)
SCRIPT = """const root = document.documentElement; const tone = 'VAR_TONE';
const update = () => scrollY <= 10 ? root.setAttribute('data-header-overlay-active', tone) : root.removeAttribute('data-header-overlay-active');
addEventListener('scroll', update); update();"""


def svg(color: str) -> str:
    return f"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='32'%3E%3Crect width='120' height='32' fill='%23{color}'/%3E%3C/svg%3E"


BASE_LOGO = f'<img class="{{base}}" src="{svg("3a2418")}">'
DARK_LOGO = f'<img class="{{dark}}" src="{svg("ffffff")}">'
MARKED = (BASE_LOGO + DARK_LOGO).format(base="g7-logo-base dark:hidden", dark="g7-logo-dark hidden dark:block")
UNMARKED = (BASE_LOGO + DARK_LOGO).format(base="dark:hidden", dark="hidden dark:block")
ONLY_BASE = BASE_LOGO.format(base="")


def page_html(logo: str, banner: str, tone: str) -> str:
    style = PAGE_CSS.replace("VAR_BANNER", banner) + ah.load_fragments(ah.ASSET_DIR)["CSS"]
    return f"<style>{style}</style><header class='g7-site-header'><a href='/'>{logo}</a></header><div class='hero'></div><script>{SCRIPT.replace('VAR_TONE', tone)}</script>"


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


def measure(browser, html: str) -> dict:
    page = browser.new_page(viewport={"width": 1024, "height": 800})
    try:
        page.set_content(html)
        return hl.header_logo(page)
    finally:
        page.close()


@pytest.mark.parametrize(("banner", "tone"), [("#241a14", "dark"), ("#f3ece2", "light")])
def test_marked_logos_follow_the_banner_in_both_themes(browser, banner, tone):
    assert measure(browser, page_html(MARKED, banner, tone)) == {"faintLogos": [], "faintLogoImages": []}


@pytest.mark.parametrize(("banner", "tone", "theme"), [("#241a14", "dark", "밝은 화면"), ("#f3ece2", "light", "어두운 화면")])
def test_reports_the_logo_that_follows_the_page_theme_over_the_banner(browser, banner, tone, theme):
    found = measure(browser, page_html(UNMARKED, banner, tone))

    assert found["faintLogoImages"] == []
    assert [text.rsplit(" · ", 1)[0] for text in found["faintLogos"]] == [f"배너 1장 위 · {theme}"]


def test_a_single_logo_lost_on_a_dark_ground_is_left_to_the_operator(browser):
    found = measure(browser, page_html(ONLY_BASE, "#241a14", "dark"))

    assert found["faintLogos"] == []
    assert [text.rsplit(" · ", 1)[0] for text in found["faintLogoImages"]] == [
        "배너 1장 위 · 밝은 화면", "배너 1장 위 · 어두운 화면", "스크롤한 뒤 · 어두운 화면",
    ]


def test_a_pale_logo_with_no_better_spare_is_left_to_the_operator(browser):
    pale = (BASE_LOGO.replace("3a2418", "ffb86b") + DARK_LOGO).format(base="g7-logo-base dark:hidden", dark="g7-logo-dark hidden dark:block")

    found = measure(browser, page_html(pale, "#f3ece2", "light"))

    assert found["faintLogos"] == []
    assert any(text.startswith("스크롤한 뒤 · 밝은 화면") for text in found["faintLogoImages"])


def test_text_logo_is_the_themes_job(browser):
    found = measure(browser, page_html("<span style='color:#3a2418'>이름</span>", "#241a14", "dark"))

    assert found["faintLogos"] and not found["faintLogoImages"]


def test_the_page_is_left_as_it_was_and_a_page_without_a_header_has_nothing(browser):
    page = browser.new_page()
    try:
        page.set_content(page_html(MARKED, "#241a14", "dark"))
        hl.header_logo(page)
        assert page.evaluate("() => [scrollY, document.documentElement.classList.contains('dark')]") == [0, False]
        page.set_content("<p>본문</p>")
        assert hl.header_logo(page) == {"faintLogos": [], "faintLogoImages": []}
    finally:
        page.close()


def test_site_check_counts_theme_faults_as_errors_and_a_missing_logo_as_site_data():
    survey = {"scrollWidth": 768, "innerWidth": 768, "textLength": 800, "faintLogos": ["배너 1장 위 · 밝은 화면 · 대비 1.2"], "faintLogoImages": ["맨 위 · 어두운 화면 · 대비 1.1"]}

    found = cs.judge_page("/", 768, survey, [])

    assert [item.key for item in found] == ["b-logo", "b-logo-image"]
    assert "apply_header.py" in found[0].message and "다크 모드 로고" in found[1].message
    assert [cs.is_site_data(item) for item in found] == [False, True]
