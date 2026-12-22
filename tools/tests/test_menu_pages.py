"""메뉴가 여는 화면 검사 시험 — 링크 고르기, 없는 화면(404) 알아보기, 설치 기본 문서 알아보기."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_site as cs  # noqa: E402
import menu_pages as mp  # noqa: E402

SURVEY = {"scrollWidth": 768, "innerWidth": 768, "textLength": 800}
NOT_FOUND = """<main><div><div>404</div><h1>{title}</h1><p>설명</p><a href="/">홈으로</a></div></main>"""
HEADER = """<header class="g7-site-header"><a href="/">로고</a><nav><button aria-expanded="false" id="open">병원 소개</button>
<a href="/page/faq">질문</a></nav><div id="panel"></div></header>
<main><a href="/board/notice/12">글 하나</a><a href="/#hours">진료시간</a><a href="https://example.com/x">밖</a></main>
<footer><a href="/page/refund">안내</a></footer>
<script>const b = document.getElementById('open'); b.addEventListener('click', () => { const open = b.getAttribute('aria-expanded') !== 'true';
  b.setAttribute('aria-expanded', open); document.getElementById('panel').innerHTML = open ? '<a href="/page/about">병원 안내</a>' : ''; });</script>"""


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


def open_page(browser, html: str):
    page = browser.new_page()
    page.route("http://site.test/**", lambda route: route.fulfill(body=html, content_type="text/html; charset=utf-8"))
    page.goto("http://site.test/")
    return page


def test_menu_links_include_those_inside_closed_panels(browser):
    page = open_page(browser, HEADER)

    links = mp.menu_links(page)
    page.close()

    assert {"/page/about", "/page/faq", "/page/refund"} <= set(links)
    assert not any("example.com" in link for link in links)


def test_menu_paths_leave_out_what_the_tour_sees_and_items_that_are_not_menu_screens():
    links = ["/", "/page/about", "/board/notice", "/board/notice/12", "/shop/products/ABC-1", "/login", "/admin", "/api/x", "/storage/a.pdf", "/page/about", "/boards/popular"]

    assert mp.menu_paths(links, seen=["/", "/login", "/board/notice"]) == ["/page/about", "/boards/popular"]


def test_documents_and_boards_come_first_when_a_menu_is_very_long():
    links = [*[f"/shop/category/c{n}" for n in range(30)], "/page/about", "/board/notice"]

    paths = mp.menu_paths(links, seen=[])

    assert len(paths) == mp.MENU_LIMIT and paths[:2] == ["/page/about", "/board/notice"]


@pytest.mark.parametrize("title", ["페이지를 찾을 수 없습니다", "Page Not Found", "길을 잃었어요"])
def test_knows_the_missing_screen_even_when_the_theme_rewrote_its_words(browser, title):
    page = open_page(browser, NOT_FOUND.format(title=title))

    assert mp.is_missing_screen(page) is True
    page.close()


def test_a_number_404_in_a_list_is_not_the_missing_screen(browser):
    page = open_page(browser, "<main><h1>공지사항</h1><ul><li><a href='/board/notice/1'>휴진 안내</a><span>404</span></li></ul></main>")

    assert mp.is_missing_screen(page) is False
    page.close()


def test_missing_screen_is_one_theme_error_without_the_noise_of_its_failed_request():
    errors = ["Failed to load resource: the server responded with a status of 404 (Not Found)", "TypeError: x"]

    found = cs.judge_page("/board/notice", 768, {**SURVEY, "missing": True}, errors)

    assert [item.key for item in found] == ["b-console", "b-missing-page"]
    assert "TypeError" in found[0].message and not cs.is_site_data(found[1])


def test_unfilled_documents_are_site_data_and_say_it_once():
    lines = ["문의 안내", "[문의 안내 내용을 입력하세요.]", "[연락처 정보를 입력하세요. (이메일, 운영시간, 응답시간 등)]"]

    found = cs.judge_page("/page/contact", 768, {**SURVEY, "siteTexts": {"title": "", "lines": lines}}, [])

    assert [item.key for item in found] == ["b-default-content"]
    assert "입력하세요" in found[0].message and cs.is_site_data(found[0])


@pytest.mark.parametrize("line", [
    "그누보드7에 오신 것을 환영합니다", "Welcome to Gnuboard7", "[Enter contact guidance details.]", "서비스 이용 중 문제가 발생했어요. 어디에 문의하나요?",
])
def test_knows_each_document_the_installer_puts_in(line):
    assert len(cs.default_content({"title": "", "lines": [line]}, in_document=True)) == 1


def test_a_document_may_mention_the_platform_but_the_home_and_the_tab_title_may_not():
    texts = {"title": "병원 안내", "lines": ["이 사이트는 그누보드7 테마를 보여 주는 데모예요."]}

    assert cs.judge_page("/page/about", 768, {**SURVEY, "siteTexts": texts}, []) == []
    assert [item.key for item in cs.judge_page("/", 768, {**SURVEY, "siteTexts": texts}, [])] == ["b-default-content"]
    assert len(cs.default_content({"title": "병원 안내 - 그누보드7", "lines": []}, in_document=True)) == 1


@pytest.mark.parametrize("line", ["검색어를 입력하세요", "제목을 입력하세요.", "[예약] 전화번호를 입력하세요"])
def test_ordinary_prompts_are_not_unfilled_documents(line):
    assert cs.default_content({"title": "", "lines": [line]}) == []


API = "https://example.test/api/modules/sirsoft-page/pages/"


@pytest.mark.parametrize("path, failed, expected", [
    ("/page/about", [API + "about"], True),
    ("/page/%EC%86%8C%EA%B0%9C?lang=ko", [API + "%EC%86%8C%EA%B0%9C?locale=ko"], True),
    ("/page/about", [API + "about-us"], False),
    ("/page/about", ["https://example.test/storage/about"], False),
    ("/board/notice", [API + "notice"], False),
    ("/page/about", [], False),
])
def test_a_document_is_missing_when_its_own_request_came_back_404(path, failed, expected):
    assert mp.is_missing_document(path, failed) is expected
