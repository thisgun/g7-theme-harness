"""긴 이름을 넣어 보는 검사의 시험 — 상품 카드와 게시판 줄을 작게 지어, 이름이 길어질 때만 어긋나는 짜임을 찾는지 본다."""

import sys
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_site as cs  # noqa: E402
import long_text as lt  # noqa: E402

SITE = "http://site.test"
CSS = """body { margin: 0; font: 16px/1.5 sans-serif; word-break: keep-all; } a { color: inherit; } h1, h3, p { margin: 0; font-size: 16px; }
.grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; } .card { display: block; }
.row { position: relative; display: flex; gap: 12px; } .row > a { position: absolute; inset: 0; } .row > .title { flex: 1; min-width: 0; }
.date { white-space: nowrap; }"""
TITLE, NICK = lt.WORDS["title"], lt.WORDS["nick"]


def writer(name: str) -> str:
    """원본의 작성자 부품(UserInfo)과 같은 짜임."""
    return f"<div class='relative inline-block'><div><button class='nick' aria-haspopup='menu'>{name}</button></div></div>"


def card(number: int, inner: str = "") -> str:
    return f"<div><a class='card' href='/shop/products/P{number}'><h3>밤 푸딩 {number}호</h3><span class='price'>{number}2,000원</span>{inner}</a></div>"


def row(number: int) -> str:
    title = f"작업실 소식 {number}번째"
    return (f"<div class='row'><a href='/board/notice/{number}' aria-label='{title}'></a><span class='badge'>공지</span><span class='title'>{title}</span>"
            f"{writer('관리자')}<span class='date'>12-2{number}</span></div>")


def cards(inner: str = "") -> str:
    return "<div class='grid'>" + "".join(card(n, inner) for n in (1, 2, 3)) + "</div>"


def rows() -> str:
    return "<div class='list'>" + "".join(row(n) for n in (1, 2, 3)) + "</div>"


@contextmanager
def serve(html: str):
    """어느 주소에나 같은 화면을 주는 서버를 잠깐 켠다."""

    class Page(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("localhost", 0), Page)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://localhost:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


@pytest.fixture
def visit(browser):
    """본문을 그 주소의 화면으로 연다."""
    opened = []

    def open_page(body: str, css: str = "", path: str = "/", width: int = 375, title: str = "가게", outside: str = ""):
        page = browser.new_page(viewport={"width": width, "height": 800})
        opened.append(page)
        html = f"<!doctype html><title>{title}</title><style>{CSS}{css}</style>{outside}<main>{body}</main>"
        page.route("**/*", lambda route: route.fulfill(body=html, content_type="text/html; charset=utf-8"))
        page.goto(SITE + path)
        return page

    yield open_page
    for page in opened:
        page.close()


def swapped(page) -> list:
    return lt.look(page, cs.SURVEY_JS, cs.SURVEY_ARGS)["names"]


def problems(page) -> list:
    return lt.long_text(page, cs.SURVEY_JS, cs.SURVEY_ARGS)["longTexts"]


# --- 이름 찾기 ---------------------------------------------------------------


def test_names_come_from_product_cards_and_post_rows(visit):
    page = visit(cards() + rows())

    assert set(swapped(page)) == {"밤 푸딩 1호", "밤 푸딩 2호", "밤 푸딩 3호", "작업실 소식 1번째", "작업실 소식 2번째", "작업실 소식 3번째", "관리자"}


def test_an_empty_link_over_the_row_finds_the_title_without_its_label(visit):
    page = visit(rows().replace("aria-label", "data-label"))

    assert {"작업실 소식 1번째", "작업실 소식 2번째", "작업실 소식 3번째"} <= set(swapped(page))


def test_the_photo_tells_which_text_is_the_name(visit):
    body = "".join(f"<div><a class='card' href='/shop/products/P{n}'><img alt='밤 푸딩 {n}호'><p>밤 푸딩 {n}호</p><p>아침마다 밤을 삶아 만드는 제품 {n}번</p></a></div>" for n in (1, 2, 3))

    assert swapped(visit(body)) == ["밤 푸딩 1호", "밤 푸딩 2호", "밤 푸딩 3호"]


def test_a_longer_excerpt_under_the_title_is_not_the_name(visit):
    body = "".join(f"<div class='card'><a href='/board/notice/{n}'><p style='font-weight:500'>작업실 소식 {n}번째</p><p>본문에서 가져온 긴 발췌 글이 제목 아래에 {n}줄로 이어집니다</p></a></div>" for n in (1, 2, 3))

    assert swapped(visit(body)) == ["작업실 소식 1번째", "작업실 소식 2번째", "작업실 소식 3번째"]


def test_text_repeated_on_every_card_is_not_a_name(visit):
    page = visit(cards("<strong>오늘 구운 디저트 모두 무료 배송</strong>"))

    assert set(swapped(page)) == {"밤 푸딩 1호", "밤 푸딩 2호", "밤 푸딩 3호"}


def test_posts_sharing_a_title_do_not_hand_the_name_to_the_time(visit):
    same = rows().replace("작업실 소식 1번째", "문의드립니다").replace("작업실 소식 2번째", "문의드립니다").replace("12-2", "3시간 전 / 2")
    page = visit(same)

    assert sorted(swapped(page)) == ["관리자"] * 3 + ["문의드립니다"] * 2 + ["작업실 소식 3번째"]


@pytest.mark.parametrize("ago", ["{}시간 전", "{}일 전", "{} hours ago"])
def test_a_repeated_title_without_a_label_skips_the_row(visit, ago):
    page = visit("".join(f"<div><a href='/board/qna/{n}'><p>문의드립니다</p><small>발췌한 본문 {n}번입니다</small><i>{ago.format(n)}</i></a></div>" for n in (1, 2)))

    assert lt.look(page, cs.SURVEY_JS, cs.SURVEY_ARGS) is None


def test_a_title_link_painted_like_the_page_is_not_a_button(visit):
    page = visit("<a href='/board/notice/3' style='display:block;background:#fff'>작업실 소식</a>")

    assert swapped(page) == ["작업실 소식"]


def test_the_first_heading_is_the_name_when_the_window_title_differs(visit):
    page = visit("<h1>밤 푸딩 1호</h1><h2>상품 정보</h2>", path="/shop/products/P1", title="겨울 디저트 추천")

    assert swapped(page) == ["밤 푸딩 1호"]


def test_a_subheading_inside_the_title_is_left_alone(visit):
    page = visit("<h1>댓글 쓰는 법</h1><h2>댓글</h2>", path="/board/notice/7", title="댓글 쓰는 법 - 가게")

    assert swapped(page) == ["댓글 쓰는 법"]


def test_a_short_link_beside_the_card_is_not_a_second_name(visit):
    page = visit(cards() + "<p><a href='/shop/products/P1'>보러 가기</a></p>")

    assert "보러 가기" not in swapped(page)


def test_a_name_split_by_the_searched_word_is_one_name(visit):
    split = "".join(f"<div><a class='card' href='/shop/products/P{n}'><h3>밤 <mark>푸딩</mark> {n}호</h3><p>아침마다 밤을 삶아 만드는 <mark>푸딩</mark> {n}번 제품입니다</p>"
                    "<b>12,000원</b></a></div>" for n in (1, 2, 3))
    page = visit(f"<div class='grid'>{split}</div>")

    assert swapped(page) == ["밤 푸딩 1호", "밤 푸딩 2호", "밤 푸딩 3호"]
    assert problems(page) == []


@pytest.mark.parametrize("place", [
    "<header>{}</header>", "<footer>{}</footer>", "<nav>{}</nav>", "<div class='hs-slider'>{}</div>", "<div role='dialog'>{}</div>",
])
def test_links_the_theme_writes_itself_are_left_alone(visit, place):
    page = visit("", outside=place.format("<a href='/shop/products/P9'>겨울 선물 보러 가기</a>"))

    assert lt.look(page, cs.SURVEY_JS, cs.SURVEY_ARGS) is None


@pytest.mark.parametrize("face", ["background:#222;color:#fff", "border:1px solid #999"])
def test_a_button_to_one_product_is_not_a_name(visit, face):
    page = visit(f"<a href='/shop/products/P9' style='display:inline-block;padding:12px;{face}'>몽블랑 예약하기</a>")

    assert lt.look(page, cs.SURVEY_JS, cs.SURVEY_ARGS) is None


def test_tabs_that_return_to_the_same_product_are_not_names(visit):
    page = visit("<h1>밤 푸딩 1호</h1><a href='/shop/products/P1?tab=qna'>상품 문의</a>", path="/shop/products/P1", title="밤 푸딩 1호 - 가게")

    assert swapped(page) == ["밤 푸딩 1호"]


def test_the_title_of_the_page_is_swapped_wherever_it_is_written(visit):
    body = "<nav><a href='/board/notice'>공지사항</a> <span>작업실 소식</span></nav><h2>공지사항</h2><h1>작업실 소식</h1>"
    page = visit(body, path="/board/notice/7", title="공지사항 - 작업실 소식 - 가게")

    assert swapped(page) == ["작업실 소식", "작업실 소식"]


def test_the_board_name_above_the_title_is_left_alone(visit):
    page = visit("<h1><a href='/board/notice'>공지사항</a></h1><h2>작업실 소식</h2>", path="/board/notice/7", title="공지사항 - 작업실 소식 - 가게")

    assert swapped(page) == ["작업실 소식"]


def test_masked_and_private_writers_are_names_too(visit):
    page = visit("<div><b>관*자</b><span data-testid='userinfo-name-private'>숨은이</span>" + writer("손님") + "</div>"
                 "<div class='relative inline-block'><button aria-haspopup='menu'>최신순</button></div><footer>" + writer("화면 모드") + "</footer>")

    assert set(swapped(page)) == {"관*자", "숨은이", "손님"}


def test_cards_waiting_for_their_entrance_are_measured(visit):
    css = ".g7-reveal { opacity: 0; transform: translateY(20px); } .grid { grid-template-columns: repeat(2, 1fr); } h3 { white-space: nowrap; }"
    page = visit(f"<div class='g7-reveal'>{cards()}</div>", css=css)

    assert any("옆으로 밀림" in text for text in problems(page))


def test_a_page_without_names_is_skipped(visit):
    page = visit("<p>소개 글입니다.</p>")

    assert problems(page) == []


# --- 어긋난 짜임 --------------------------------------------------------------


@pytest.mark.parametrize("css", ["", "h3, .title { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }",
                                 "h3 { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }"], ids=["wrap", "ellipsis", "clamp"])
def test_a_layout_that_holds_long_names_passes(visit, css):
    page = visit(cards() + rows(), css=".nick { max-width: 128px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }" + css, width=768)

    assert problems(page) == []


def test_a_grid_that_grows_with_the_name_pushes_the_page(visit):
    page = visit(cards(), css=".grid { grid-template-columns: repeat(2, 1fr); } h3 { white-space: nowrap; }")

    assert any("화면이 옆으로 밀림" in text for text in problems(page))


def test_a_price_pushed_out_of_a_clipped_card_is_found(visit):
    page = visit(cards(), css=".card { height: 60px; overflow: hidden; }")

    assert any("글이 사라짐" in text and "12,000원" in text for text in problems(page))


def test_a_name_running_over_the_date_is_found(visit):
    page = visit(rows(), css=".row > .title { white-space: nowrap; } main { overflow: hidden; }")

    assert any("이름이 옆의 글을 덮음" in text and "12-21" in text for text in problems(page))


TABLE = "<div style='overflow-x:auto'><table style='width:{width}'>{rows}</table></div>"
TABLE_ROWS = "".join(f"<tr><td style='white-space:nowrap'><a href='/board/notice/{n}'>작업실 소식 {n}번째</a></td><td class='date'>12-2{n}</td></tr>" for n in (1, 2, 3))


def test_a_table_that_starts_to_scroll_sideways_is_found(visit):
    found = problems(visit(TABLE.format(width="100%", rows=TABLE_ROWS)))

    assert found == ["목록이 옆으로 밀려 끝이 보이지 않음: 「작업실 소식 1번째」 (a)"]


def test_a_table_that_always_scrolled_is_fine(visit):
    assert problems(visit(TABLE.format(width="900px", rows=TABLE_ROWS))) == []


def test_a_card_with_a_fixed_height_lets_the_text_out(visit):
    page = visit(cards(), css=".grid > div { height: 60px; }")

    assert any("카드 밖으로 나감" in text for text in problems(page))


def test_a_name_folded_letter_by_letter_is_found(visit):
    page = visit(rows(), css=".row > .title { flex: 0 0 60px; overflow-wrap: anywhere; }", width=768)

    assert any("이름이 좁은 칸에 찌그러짐" in text and "작업실 소식 1번째" in text for text in problems(page))


def test_a_button_that_the_long_name_slides_under_is_found(visit):
    body = "<div class='grid'>" + "".join(
        f"<div style='position:relative;height:120px'><a class='card' href='/shop/products/P{n}'><h3>밤 푸딩 {n}호</h3></a>"
        "<button style='position:absolute;left:0;top:30px;height:44px;border:1px solid #999'>담기</button></div>" for n in (1, 2, 3)) + "</div>"

    assert problems(visit(body)) == ["단추가 글을 덮음: 「담기」 단추가 「긴 이름」 글을 덮음"]


def test_only_problems_the_long_name_brings_are_told(visit):
    """짧을 때부터 있던 문제는 다른 항목이 알린다."""
    page = visit("<div style='width:900px'>넓은 표</div>" + cards(), css=".card { height: 20px; overflow: hidden; }")

    assert problems(page) == []


@pytest.mark.parametrize("css", [".grid > div { height: 20px; }", ".card { display: grid; } .card > * { grid-area: 1 / 1; }"], ids=["outside", "overlapped"])
def test_text_already_out_of_place_is_not_blamed_on_the_name(visit, css):
    page = visit("<div class='grid'>" + card(1) + "</div>", css=".price { display: block; padding-top: 4px; } .grid { margin-bottom: 200px; }" + css)

    assert not any("12,000원" in text for text in problems(page))


def test_the_site_check_reports_it(browser):
    """사이트 검사의 화면 하나를 통째로 돌려, 긴 이름의 지적이 결과에 실리는지 본다."""
    body = f"<main>{cards()}<p>{'시험 화면을 채우는 글입니다. ' * 20}</p></main>"
    css = CSS + ".grid { grid-template-columns: repeat(2, 1fr); } h3 { white-space: nowrap; }"
    html = f"<!doctype html><html lang='ko'><title>가게</title><style>{css}</style>{body}</html>"

    with serve(html) as address:
        found = cs.survey_page(browser, address, "/boards", 375)

    assert [item.key for item in found if item.key in ("b-long-text", "b-overflow")] == ["b-long-text"]


# --- 되돌리기 -----------------------------------------------------------------


def test_the_page_is_put_back(visit):
    page = visit(cards() + rows())
    before = page.evaluate("document.documentElement.outerHTML")

    problems(page)

    assert page.evaluate("document.documentElement.outerHTML") == before


def test_the_page_is_put_back_even_when_measuring_fails(visit):
    page = visit(cards())
    before = page.evaluate("document.documentElement.outerHTML")

    with pytest.raises(Exception, match="boom"):
        lt.long_text(page, "() => { if (document.body.innerText.includes('LongModelName')) throw new Error('boom'); return {}; }", [])

    assert page.evaluate("document.documentElement.outerHTML") == before


def test_other_scripts_never_see_the_long_name(visit):
    page = visit(cards())
    page.evaluate("""() => { window.seen = []; new MutationObserver(() => window.seen.push(document.body.innerText.includes('LongModelName')))
      .observe(document.body, { subtree: true, characterData: true }); }""")

    problems(page)
    page.wait_for_timeout(50)

    seen_by_script = page.evaluate("window.seen")
    assert seen_by_script and not any(seen_by_script)


# --- 견주기와 판정(브라우저 없이) ------------------------------------------------


def seen(before: dict, after: dict, **cards_found) -> dict:
    base = {"scrollWidth": 375, "innerWidth": 375, "squeezed": [], "overlaps": [], "edges": [], "brokenWords": [], "coveredTexts": []}
    return {"names": ["밤 푸딩"], "before": {**base, **before}, "after": {**base, **after}, "cards": {"gone": [], "met": [], "out": [], "thin": [], **cards_found}}


def test_the_same_problem_under_a_new_name_is_not_new():
    was = {"overlaps": ["밤 푸딩 1호 ↔ badge"], "squeezed": ["밤 푸딩 1호 아주 긴 옛 이름"], "coveredTexts": ["「담기」 단추가 「밤 푸딩 1호」 글을 덮음"]}
    now = {"overlaps": [f"{TITLE[:14]} ↔ badge"], "squeezed": [TITLE[:24]], "coveredTexts": [f"「담기」 단추가 「{TITLE[:20]}」 글을 덮음"]}

    assert lt.new_problems(seen(was, now)) == []


def test_a_second_problem_in_the_same_place_is_new():
    was = {"overlaps": ["밤 푸딩 1호 ↔ badge"]}
    now = {"overlaps": [f"{TITLE[:14]} ↔ badge", "담기 ↔ badge"]}

    assert len(lt.new_problems(seen(was, now))) == 1


def test_a_broken_word_of_the_long_name_itself_is_fine():
    """이름 끝의 모델명은 일부러 넣은 긴 낱말이다. 옆 글의 낱말이 끊긴 것만 알린다."""
    now = {"brokenWords": ["LongModelName (list)", "12,000원 (list)"]}

    assert lt.new_problems(seen({}, now)) == ["옆의 낱말이 끊김: 12,000원 (list)"]


def test_a_page_already_too_wide_is_told_only_when_it_grows():
    assert lt.new_problems(seen({"scrollWidth": 420}, {"scrollWidth": 420})) == []
    assert lt.new_problems(seen({"scrollWidth": 420}, {"scrollWidth": 600})) == ["화면이 옆으로 밀림(600 > 375px)"]


def test_the_long_name_is_not_spelled_out_in_the_report():
    found = lt.new_problems(seen({}, {"squeezed": [TITLE[:24]], "overlaps": [f"{TITLE[:14]} ↔ badge"]}))

    assert found == ["좁은 칸에 찌그러짐: 긴 이름", "단추·링크가 옆 요소와 겹침: 긴 이름 ↔ badge"]


def test_many_places_are_cut_to_a_few_with_the_rest_counted():
    found = lt.new_problems(seen({}, {}, gone=[f"「{n}원」 (list{n})" for n in range(20)]))

    assert len(found) == lt.FOUND_LIMIT + 1
    assert found[-1] == f"그 밖에 {20 - lt.FOUND_LIMIT}곳"


def test_cards_in_the_same_place_are_told_once():
    found = lt.new_problems(seen({}, {}, out=["「밤 푸딩」 (list)", "「유자 타르트」 (list)", "「몽블랑」 (rail)"]))

    assert found == ["카드 밖으로 나감: 「밤 푸딩」 (list) 외 1곳", "카드 밖으로 나감: 「몽블랑」 (rail)"]


def test_the_finding_names_the_cause_and_the_place():
    found = cs.judge_page("/", 375, {"textLength": 500, "longTexts": ["화면이 옆으로 밀림(600 > 375px)"]}, [])

    assert [(item.key, item.width) for item in found] == [("b-long-text", 375)]
    assert "600 > 375px" in found[0].message


def test_the_words_hold_a_long_title_and_a_word_that_does_not_break():
    assert len(TITLE) >= 40
    assert len(NICK) >= 12
    assert len(TITLE.split(" ")[-1]) >= 12
