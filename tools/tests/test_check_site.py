"""check_site 의 판정과 인자 처리 시험(브라우저를 열지 않는다)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_site as cs  # noqa: E402

CLEAN = {"scrollWidth": 375, "innerWidth": 375, "textLength": 800, "squeezed": [], "overlaps": [], "rawKeys": []}


def keys(found: list) -> list:
    return [item.key for item in found]


def test_clean_page_has_no_findings():
    assert cs.judge_page("/", 375, CLEAN, []) == []


def test_reports_overflow_squeezed_overlap_and_raw_keys():
    survey = {**CLEAN, "scrollWidth": 410, "squeezed": ["좁은 글"], "overlaps": ["담기 ↔ bar"], "rawKeys": ["home.clinic.title"]}

    found = cs.judge_page("/board/notice", 375, survey, ["TypeError: x is not a function"])

    assert keys(found) == ["b-console", "b-overflow", "b-squeezed", "b-overlap", "b-rawkey"]
    assert "410 > innerWidth 375" in found[1].message


def test_reports_a_reveal_that_plays_only_once_with_the_fix():
    found = cs.judge_page("/", 1440, {**CLEAN, "revealOnce": True}, [])

    assert keys(found) == ["b-reveal-once"]
    assert "apply_motion.py" in found[0].message


def test_reports_elements_still_hidden_after_scrolling_to_the_bottom():
    survey = {**CLEAN, "stuckHidden": ["진료 과목", "card"]}

    found = cs.judge_page("/", 1440, survey, [])

    assert keys(found) == ["b-hidden", "b-hidden"]
    assert "진료 과목" in found[0].message


BOARDS = ["/", "/boards", "/board/notice", "/board/free", "/login"]
NOTICE = ["/board/notice", "/board/notice/12", "/board/free/3", "/board/notice/write"]
SHOP = ["/shop/products", "/shop/products/ABC-1", "/shop/cart"]


def test_tour_for_a_guest_covers_board_and_shop_pages_but_no_member_pages():
    paths = cs.build_tour(BOARDS, NOTICE, SHOP, signed_in=False)

    assert paths == [*cs.TOUR_PUBLIC, "/board/notice", "/board/notice/12", "/board/free", "/shop/products", "/shop/products/ABC-1", "/shop/cart"]


def test_tour_opens_the_lists_of_a_few_more_boards_because_their_types_differ():
    index = ["/boards", *[f"/board/b{n}" for n in range(8)], "/board/b1"]

    paths = cs.build_tour(index, [], [], signed_in=False)

    boards = [path for path in paths if path.startswith("/board/")]
    assert boards == [f"/board/b{n}" for n in range(cs.BOARD_LIST_LIMIT)]


def test_tour_for_a_member_adds_the_write_form_and_mypage():
    paths = cs.build_tour(BOARDS, NOTICE, SHOP, signed_in=True)

    assert "/board/notice/write" in paths
    assert paths[-len(cs.TOUR_MEMBER):] == list(cs.TOUR_MEMBER)


def test_member_tour_opens_the_first_order_and_the_screens_no_menu_links_to():
    orders = ["/mypage/orders", "/mypage/orders/20260507-115", "/mypage/orders/20260507-116"]

    paths = cs.build_tour(BOARDS, NOTICE, SHOP, signed_in=True, orders=orders)

    assert paths[-1] == "/mypage/orders/20260507-115" and "/mypage/orders/20260507-116" not in paths
    for path in ("/mypage/profile/edit", "/mypage/change-password", "/mypage/claims", "/mypage/mileage", "/mypage/activity", "/mypage/scrap"):
        assert path in cs.TOUR_MEMBER


GATE = """<form id="verifyPasswordForm"><input type="password" name="password"><button type="submit" disabled>확인</button></form><script>
const form = document.forms[0], field = form.elements[0], button = form.elements[1]
field.oninput = () => { button.disabled = !field.value }
form.onsubmit = event => { event.preventDefault(); if (field.value === 'pw') setTimeout(() => { document.body.innerHTML = '<h1>내 정보 수정</h1>' }, 100) }
</script>"""


@pytest.mark.parametrize("password, passed", [("pw", True), ("wrong", False), ("", False)])
def test_the_profile_form_is_seen_behind_its_password(password, passed, monkeypatch):
    sync_api = pytest.importorskip("playwright.sync_api")
    monkeypatch.setattr(cs, "GATE_TIMEOUT_MS", 1000)
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(GATE)
        problem = cs.pass_password_gate(page, password)
        opened = page.locator("h1").count() == 1
        page.set_content("<h1>다른 화면</h1>")
        nothing = cs.pass_password_gate(page, password)
        browser.close()

    assert opened is passed and (problem == "") is passed and nothing == ""
    assert "wrong" not in problem


def test_order_numbers_are_hidden_in_what_people_read_but_kept_in_json(monkeypatch, capsys):
    order = "/mypage/orders/ORD-20260102-0001"
    monkeypatch.setattr(cs, "run", lambda *args, **options: ([cs.Finding("b-overflow", order, "넘칩니다", 375)], ["/mypage/orders", order]))
    monkeypatch.setattr(cs, "load_failed_pairs", lambda path: [(order, 375)])

    cs.main(["http://example.test", "--tour"])
    cs.main(["http://example.test", "--failed-from", "before.json"])
    read = capsys.readouterr().out
    assert "ORD-" not in read and read.count("/mypage/orders/<번호>") == 4

    cs.main(["http://example.test", "--tour", "--json"])
    kept = capsys.readouterr()
    assert json.loads(kept.out)[0]["path"] == order and "ORD-" not in kept.err


def test_tour_skips_what_the_site_does_not_have_and_follows_a_shop_at_the_root():
    assert cs.build_tour([], [], [], signed_in=False) == list(cs.TOUR_PUBLIC)
    rooted = cs.build_tour([], [], ["/products/ABC-1"], signed_in=False)
    assert rooted[-3:] == ["/products", "/products/ABC-1", "/cart"]


def test_login_and_register_are_seen_as_a_guest_even_in_a_signed_in_tour():
    # 로그인한 채 열면 두 화면은 홈으로 돌아가, 홈을 세 번 보고 홈의 오류도 세 번 센다
    state = {"cookies": [1]}

    assert cs.state_for("/login", state) is None
    assert cs.state_for("/register", state) is None
    assert cs.state_for("/mypage/orders", state) is state


def test_member_tour_includes_the_mypage_lists_the_harness_restyles():
    # 쿠폰 화면의 휴대폰 결함은 둘러보기 밖에 숨어 있었다 — 한국형으로 바꾼 목록은 모두 둘러본다
    for path in ("/mypage/orders", "/mypage/coupons", "/mypage/reviews", "/mypage/inquiries", "/mypage/addresses", "/mypage/notifications"):
        assert path in cs.TOUR_MEMBER


def test_checkout_is_the_order_form_of_the_shop_whose_cart_is_toured():
    assert cs.checkout_path(cs.build_tour(BOARDS, NOTICE, SHOP, signed_in=True)) == "/shop/checkout"
    assert cs.checkout_path(cs.build_tour([], [], ["/products/ABC-1"], signed_in=True)) == "/checkout"
    assert cs.checkout_path(cs.build_tour(BOARDS, NOTICE, [], signed_in=True)) is None


def test_only_links_with_conditions_are_added_from_the_home_and_only_a_few():
    links = ["/", "/shop/products", "/shop/products?sort=sales", "/shop/products?sort=sales", *[f"/shop/products?category={n}" for n in range(20)]]

    picked = cs.filtered_links(links)

    assert picked[0] == "/shop/products?sort=sales"
    assert len(picked) == cs.QUERY_LINK_LIMIT
    assert all("?" in link for link in picked)


def test_rate_limit_noise_from_the_tool_itself_is_not_a_page_error():
    assert cs.is_page_error("error", "Failed to load resource: the server responded with a status of 404 (Not Found)")
    assert not cs.is_page_error("error", "Failed to load resource: the server responded with a status of 429 (Too Many Requests)")
    assert not cs.is_page_error("warning", "deprecated")
    # 크기를 재는 부품이 한 박자 늦게 답했다는 알림. 사파리 계열은 화면마다 내지만 보이는 것은 달라지지 않는다
    assert not cs.is_page_error("error", "ResizeObserver loop completed with undelivered notifications.")


def test_reports_text_touching_panel_edges_and_faint_text():
    survey = {**CLEAN, "edges": ["law-people"], "faint": ["OUR PEOPLE 2.69"]}

    found = cs.judge_page("/", 1440, survey, [])

    assert keys(found) == ["b-edge", "b-contrast"]
    assert "2.69" in found[1].message


def test_reports_words_split_across_lines_in_a_narrow_column():
    survey = {**CLEAN, "brokenWords": ["무료배송 (cart-item)", "38,000원 (cart-item)"]}

    found = cs.judge_page("/shop/cart", 375, survey, [])

    assert keys(found) == ["b-word-break", "b-word-break"]
    assert "무료배송" in found[0].message


def test_korean_split_inside_a_word_without_keep_all_is_its_own_finding():
    survey = {**CLEAN, "looseWords": ["확인하세요 (main_content)"]}

    found = cs.judge_page("/board/notice", 375, survey, [])

    assert keys(found) == ["b-korean-break"]
    assert "keep-all" in found[0].message


def test_reports_inputs_that_make_a_phone_zoom_in():
    found = cs.judge_page("/boards", 375, {**CLEAN, "zoomingInputs": ["search 14px"]}, [])

    assert keys(found) == ["b-input-zoom"]
    assert "search 14px" in found[0].message and "16px" in found[0].message


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


@pytest.mark.parametrize("width, cut", [(200, False), (150, True)])
def test_a_placeholder_is_measured_against_the_room_inside_the_padding(browser, width, cut):
    # 새 브라우저의 clientWidth 는 입력칸의 안쪽 여백을 이미 뺀 값이라, 거기서 여백을 또 빼면 멀쩡한 칸이 걸린다. 글 100px, 여백 80px
    page = browser.new_page(viewport={"width": 375, "height": 800})
    page.set_content(f"<input placeholder='{'가' * 5}' style='box-sizing: border-box; width: {width}px; padding: 8px 40px; border: 2px solid; font: 20px sans-serif'>")
    found = page.evaluate(cs.SURVEY_JS, [list(cs.KEY_ROOTS), []])["clippedPlaceholders"]
    page.close()

    assert bool(found) == cut


def test_the_page_rests_at_the_top_after_the_section_link_was_tried(browser):
    # 머리의 해시 감시는 구역에 두 번 연속 머물 때까지 되풀이해 내린다. 도착하자마자 올려 두면 다시 내려가, 뒤의 로고 검사가 엉뚱한 자리를 잰다
    script = """document.querySelector('a').onclick = (event) => { event.preventDefault(); let rested = 0;
        const attempt = () => { const top = document.getElementById('hours').getBoundingClientRect().top;
          if (Math.abs(top) <= 48) { rested += 1; if (rested >= 2) return; } else { rested = 0; scrollBy({ top, behavior: 'smooth' }); }
          setTimeout(attempt, 150); }; attempt(); };"""
    page = browser.new_page(viewport={"width": 768, "height": 900})
    html = f"<meta charset='utf-8'><main><a href='#hours'>진료 시간</a><div style='height: 4000px'></div><section id='hours' style='height: 2000px'>시간표</section></main><script>{script}</script>"
    page.route("http://site.test/", lambda route: route.fulfill(content_type="text/html", body=html))
    page.goto("http://site.test/")

    missed = page.evaluate(cs.HASH_LINK_JS, {"waitMs": cs.HASH_WAIT_MS, "reachRatio": cs.HASH_REACH_RATIO})
    page.wait_for_timeout(700)
    rested = page.evaluate("() => window.scrollY")
    page.close()

    assert (missed, rested) == ([], 0)


def test_the_engine_reaches_every_browser_the_check_opens(monkeypatch):
    asked = []
    monkeypatch.setattr(cs, "prepare", lambda *args: asked.append(args[-1]) or ([("/", 375)], ["/"], None))
    monkeypatch.setattr(cs, "survey_chunk", lambda base_url, chunk, state, engine, password: asked.append(engine) or [])

    assert cs.main(["http://example.test", "--engine", "webkit"]) == 0
    assert asked == ["webkit", "webkit"]


def test_a_missing_engine_ends_with_the_way_to_install_it(monkeypatch, capsys):
    def missing(*args):
        raise cs.EngineMissing("webkit 을 열지 못했습니다. 설치하려면: python -m playwright install webkit")

    monkeypatch.setattr(cs, "prepare", missing)

    assert cs.main(["http://example.test", "--engine", "webkit"]) == 2
    assert "playwright install webkit" in capsys.readouterr().err


def test_reports_input_placeholders_cut_off_by_a_narrow_box():
    survey = {**CLEAN, "clippedPlaceholders": ["검색어 입력 · 96/78px (scrap_search_input)"]}

    found = cs.judge_page("/mypage/scrap", 375, survey, [])

    assert keys(found) == ["b-placeholder"]
    assert "96/78px" in found[0].message


def test_reports_footer_popups_that_open_off_the_screen():
    survey = {**CLEAN, "offscreenPopups": ["통화 · 아래로 174px"]}

    found = cs.judge_page("/", 1440, survey, [])

    assert keys(found) == ["b-popup-offscreen"]
    assert "통화" in found[0].message and "174px" in found[0].message


def test_reports_section_links_that_do_not_scroll_to_their_section():
    survey = {**CLEAN, "hashMisses": ["이 상자로 신청하기 → #apply · 6초 뒤 구역 위쪽이 7006px"]}

    found = cs.judge_page("/", 375, survey, [])

    assert keys(found) == ["b-hash"]
    assert "#apply" in found[0].message and "7006px" in found[0].message


def test_reports_hero_text_that_is_hard_to_read_over_its_picture():
    survey = {**CLEAN, "imageContrast": ["설명 · 1.62(기준 4.5)"]}

    found = cs.judge_page("/", 375, survey, [])

    assert keys(found) == ["b-image-contrast"]
    assert "설명" in found[0].message and "1.62" in found[0].message
    assert "hero_banner.py --list" in found[0].message


def test_reports_headings_with_nothing_to_read():
    survey = {**CLEAN, "emptyHeadings": ["h2 · 상품 줄"]}

    found = cs.judge_page("/", 1440, survey, [])

    assert keys(found) == ["b-empty-heading"]
    assert "h2 · 상품 줄" in found[0].message


# 사이트 자료의 기본값 — 두 재현 시험과 실제 사이트가 사이트 이름 「그누보드7」, 「[테스트]」 상품, 설치 예시 공지를 그대로 두었는데
# 테마 검사가 모두 통과해서 아무도 몰랐다. 테마를 고쳐서는 없어지지 않으므로 오류와 따로 운영자 할 일로 알린다
DEFAULT_SITE = {
    "title": "인기 상품 - 그누보드7",
    "lines": ["그누보드7", "Powered by 그누보드7", "[테스트] CBT 일본 결제", "[공지] 서비스 점검 안내", "서버 이전 공지"],
}


def test_reports_default_site_name_test_products_and_sample_posts_as_site_data():
    found = cs.judge_page("/", 1440, {**CLEAN, "siteTexts": DEFAULT_SITE}, [])

    assert set(keys(found)) == {"b-default-content"}
    messages = " / ".join(item.message for item in found)
    assert "탭 제목" in messages and "「그누보드7」" in messages
    assert "[테스트] CBT 일본 결제" in messages
    assert "서비스 점검 안내" in messages and "서버 이전 공지" in messages
    assert all(item.key in cs.SITE_DATA_KEYS for item in found)


def test_platform_credit_in_the_footer_is_not_the_site_name():
    survey = {**CLEAN, "siteTexts": {"title": "보늬제과", "lines": ["Powered by 그누보드7"]}}

    assert cs.judge_page("/", 1440, survey, []) == []


def test_renamed_site_without_samples_has_no_site_data_findings():
    survey = {**CLEAN, "siteTexts": {"title": "보늬제과", "lines": ["보늬제과", "딸기 생크림 케이크"]}}

    assert cs.judge_page("/", 375, survey, []) == []


def test_sample_post_titles_come_from_the_board_seeder_notice_list():
    # 근거: modules/_bundled/sirsoft-board/database/seeders/Sample/PostSampleSeeder.php 의 BOARD_CONTENT_TEMPLATES['notice']
    for title in ("서비스 점검 안내", "서버 이전 공지", "앱 업데이트 안내", "개인정보 처리방침 변경 안내"):
        assert title in cs.SAMPLE_POST_TITLES
    assert len(cs.SAMPLE_POST_TITLES) == 10


def site_data(path: str, message: str) -> cs.Finding:
    return cs.Finding("b-default-content", path, 1440, message)


def test_site_data_is_listed_apart_and_does_not_fail_the_run(monkeypatch, capsys):
    capture_run(monkeypatch, [
        site_data("/", "사이트 이름이 설치 기본값 「그누보드7」 그대로: 탭 제목"),
        site_data("/boards", "사이트 이름이 설치 기본값 「그누보드7」 그대로: 탭 제목"),
        cs.Finding("b-default-content", "/", 375, "사이트 이름이 설치 기본값 「그누보드7」 그대로: 탭 제목"),
    ])

    assert cs.main(["http://example.test"]) == 0

    out = capsys.readouterr().out.strip().splitlines()
    assert out[-1].startswith("오류 0개") and "사이트 자료 1개" in out[-1]
    listed = [line for line in out if line.startswith("[b-default-content]")]
    assert listed == ["[b-default-content] 사이트 이름이 설치 기본값 「그누보드7」 그대로: 탭 제목 — 화면 2곳: /, /boards"]
    assert any("운영자 할 일" in line for line in out)


def test_theme_errors_still_fail_when_site_data_is_also_found(monkeypatch, capsys):
    capture_run(monkeypatch, [site_data("/", "예시 글"), cs.Finding("b-overflow", "/", 375, "가로 넘침")])

    assert cs.main(["http://example.test"]) == 1
    assert capsys.readouterr().out.strip().splitlines()[-1].startswith("오류 1개")


def test_json_keeps_site_data_but_only_theme_errors_set_the_exit_code(monkeypatch, capsys):
    capture_run(monkeypatch, [site_data("/", "예시 글")])

    assert cs.main(["http://example.test", "--json"]) == 0
    assert [item["key"] for item in json.loads(capsys.readouterr().out)] == ["b-default-content"]


def test_failed_from_does_not_reopen_pages_that_only_had_site_data(tmp_path, monkeypatch, capsys):
    calls = capture_run(monkeypatch)
    before = previous_result(tmp_path, [
        {"key": "b-default-content", "path": "/", "width": 1440, "message": "예시 글"},
        {"key": "b-edge", "path": "/shop/cart", "width": 375, "message": "표"},
    ])

    assert cs.main(["http://example.test", "--failed-from", before]) == 0
    assert calls["pairs"] == [("/shop/cart", 375)]


SITE_DATA_PAGE = """<!doctype html><html><head><title>쇼핑 - 그누보드7</title></head><body style="background:#fff;margin:0">
<header><a href="/"><span>그누보드7</span></a></header>
<main><ul><li>[테스트] CBT 일본 결제</li><li>딸기 생크림 케이크</li></ul>
<table><tr><td>1</td><td>[공지] 서비스 점검 안내</td><td>관리자</td></tr></table>
<p style="display:none">서버 이전 공지</p></main>
<footer><p data-testid="footer-powered-by">Powered by 그누보드7</p></footer>
</body></html>"""


def test_survey_collects_the_tab_title_and_visible_lines_with_default_content(browser):
    page = browser.new_page(viewport={"width": 1200, "height": 800})
    page.set_content(SITE_DATA_PAGE)
    survey = page.evaluate(cs.SURVEY_JS, [list(cs.KEY_ROOTS), list(cs.SITE_TEXT_NEEDLES)])
    page.close()

    messages = " / ".join(item.message for item in cs.judge_page("/shop", 1200, {**CLEAN, **survey, "textLength": 800}, []))
    assert "탭 제목" in messages and "화면 글 「그누보드7」" in messages
    assert "[테스트] CBT 일본 결제" in messages and "서비스 점검 안내" in messages
    assert "서버 이전 공지" not in messages  # 숨은 글은 방문자가 보지 못한다
    assert "Powered by" not in messages


def test_empty_page_is_reported_alone_because_other_measurements_mean_nothing():
    survey = {**CLEAN, "textLength": 3, "scrollWidth": 999}

    assert keys(cs.judge_page("/", 1440, survey, [])) == ["b-empty"]


def test_same_finding_at_several_widths_becomes_one_line():
    found = [cs.Finding("b-overflow", "/", width, "가로 넘침") for width in (1440, 375)]

    assert cs.group_findings(found) == ["[b-overflow] /: 가로 넘침 (375·1440px)"]


@pytest.mark.parametrize("raw, expected", [(".", "/"), ("", "/"), ("/", "/"), ("boards", "/boards"), ("/board/notice", "/board/notice")])
def test_paths_work_with_or_without_leading_slash(raw, expected):
    assert cs.normalize_path(raw) == expected


def test_path_rewritten_by_the_shell_is_rejected_with_a_hint():
    with pytest.raises(cs.PathError) as error:
        cs.normalize_path("C:/Program Files/Git/boards")

    assert "--path boards" in str(error.value)


def test_main_stops_before_opening_a_browser_when_a_path_is_mangled(capsys):
    code = cs.main(["http://example.test", "--path", "C:/Program Files/Git/boards"])

    assert code == 2
    assert "Windows 경로" in capsys.readouterr().err


def test_uses_an_ordinary_browser_user_agent():
    assert "Headless" not in cs.BROWSER_USER_AGENT
    assert "Chrome/" in cs.BROWSER_USER_AGENT


FAINT_PAGE = """<!doctype html><html><body style="background:#fff;margin:0">
<header style="background:#2a1d15"><span style="color:#3f2c1f;font-size:14px">머리 글자 흐림</span></header>
<main><p style="color:#eeeeee;font-size:14px">본문 글자 흐림</p></main>
<footer style="background:#2a1d15;padding:20px"><div data-footer-bottom><button type="button" style="background:transparent;border:0"><span style="color:#3f2c1f;font-size:14px">KRW 통화</span></button></div>
<nav><a href="/terms" style="color:#3a2a20;font-size:14px">이용약관 링크</a></nav></footer>
</body></html>"""


def test_contrast_survey_measures_footer_text_but_not_the_header(browser):
    # 짙은 꼬리 위 통화·언어 단추가 1.2 대비로 묻혀도 통과하던 것 — 꼬리는 단색 바탕이라 잴 수 있다. 머리는 히어로 그림 위라 뺀다
    page = browser.new_page(viewport={"width": 1200, "height": 800})
    page.set_content(FAINT_PAGE)
    faint = " ".join(page.evaluate(cs.SURVEY_JS, [list(cs.KEY_ROOTS)])["faint"])
    page.close()

    assert "본문 글자" in faint and "KRW 통화" in faint and "이용약관 링크" in faint
    assert "머리 글자" not in faint


TRANSLUCENT_PAGE = """<!doctype html><html><body style="background:#fff;margin:0"><main style="background:rgb(44,35,28)">
<div style="background:oklab(0.396 0.127 0.061 / 0.2)"><p style="color:oklch(0.704 0.191 22.216);font-size:12px">옅은 붉은 상자의 안내</p></div>
<div style="background:rgba(255,255,255,.9)"><p style="color:#eeeeee;font-size:12px">거의 흰 상자의 흐린 글</p></div>
<div style="position:relative;background:#fff"><img alt="" style="width:200px;height:200px"><span style="position:absolute;top:8px;left:8px;background:rgba(0,0,0,.5);color:#fff;font-size:12px">사진 위 품절</span></div>
</main></body></html>"""


def test_contrast_survey_sees_through_a_translucent_background(browser):
    # 사진 위에 띄운 반투명 이름표는 바탕이 사진이라 재지 않는다.
    # 투명도 20%의 붉은 바탕을 짙은 붉은색으로 보고, 대비가 5를 넘는 안내 글을 3.46 이라고 알렸다
    page = browser.new_page(viewport={"width": 1200, "height": 800})
    page.set_content(TRANSLUCENT_PAGE)
    faint = page.evaluate(cs.SURVEY_JS, [list(cs.KEY_ROOTS)])["faint"]
    page.close()

    assert len(faint) == 1 and faint[0].startswith("거의 흰 상자의")


# 고친 뒤 다시 돌릴 때 — 앞 결과(--json)에서 지적이 난 경로·폭만 다시 본다(둘러보기 한 번이 8분 넘게 걸려서)
def capture_run(monkeypatch, found=()):
    calls = {}

    def fake_run(base_url, paths, tour=False, credentials=None, widths=cs.WIDTHS, pairs=None, workers=cs.WORKERS, engine="chromium"):
        calls.update(paths=paths, tour=tour, widths=widths, pairs=pairs, workers=workers, engine=engine)
        return list(found), paths

    monkeypatch.setattr(cs, "run", fake_run)
    return calls


def previous_result(tmp_path, findings) -> str:
    path = tmp_path / "before.json"
    path.write_text(json.dumps(findings, ensure_ascii=False), encoding="utf-8")
    return str(path)


def test_failed_from_rechecks_only_the_path_and_width_pairs_that_failed(tmp_path, monkeypatch, capsys):
    calls = capture_run(monkeypatch)
    before = previous_result(tmp_path, [
        {"key": "b-contrast", "path": "/", "width": 1440, "message": "KRW 1.24"},
        {"key": "b-contrast", "path": "/", "width": 1440, "message": "한국어 1.76"},
        {"key": "b-edge", "path": "/shop/cart", "width": 375, "message": "표"},
    ])

    code = cs.main(["http://example.test", "--failed-from", before])

    assert code == 0
    assert calls["pairs"] == [("/", 1440), ("/shop/cart", 375)] and calls["tour"] is False
    assert "앞 결과에서 지적이 난 화면 2개" in capsys.readouterr().out


def test_failed_from_with_nothing_failed_opens_no_browser(tmp_path, monkeypatch, capsys):
    calls = capture_run(monkeypatch)

    code = cs.main(["http://example.test", "--failed-from", previous_result(tmp_path, [])])

    assert code == 0 and calls == {}
    assert "다시 볼 화면이 없습니다" in capsys.readouterr().out


@pytest.mark.parametrize("content", ["not json", '{"key": "b-edge"}', '[{"path": "/"}]'])
def test_failed_from_rejects_a_file_that_is_not_a_previous_json_result(tmp_path, monkeypatch, content, capsys):
    calls = capture_run(monkeypatch)
    before = tmp_path / "before.json"
    before.write_text(content, encoding="utf-8")

    assert cs.main(["http://example.test", "--failed-from", str(before)]) == 2 and calls == {}


def test_failed_from_and_tour_are_not_used_together(tmp_path, monkeypatch):
    calls = capture_run(monkeypatch)

    assert cs.main(["http://example.test", "--tour", "--failed-from", previous_result(tmp_path, [])]) == 2 and calls == {}


def test_width_option_limits_the_widths(monkeypatch, capsys):
    calls = capture_run(monkeypatch)

    assert cs.main(["http://example.test", "--width", "768"]) == 0
    assert calls["widths"] == (768,) and calls["pairs"] is None
    assert "폭 1개(768px)" in capsys.readouterr().out


# 둘러보기 한 번이 9분 걸려서 — (경로, 폭) 짝을 작업자 여럿이 나눠 본다. 결과는 하나씩 볼 때와 같아야 한다
def test_split_checks_gives_every_pair_to_exactly_one_worker_with_its_original_order():
    checks = [("/", 375), ("/", 768), ("/", 1440), ("/boards", 375), ("/boards", 768)]

    chunks = cs.split_checks(checks, 3)

    assert len(chunks) == 3
    assert sorted(item for chunk in chunks for item in chunk) == list(enumerate(checks))


def test_split_checks_never_starts_more_workers_than_pairs():
    assert len(cs.split_checks([("/", 375)], 3)) == 1
    assert cs.split_checks([], 3) == []


def test_workers_option_is_passed_on_and_must_be_at_least_one(monkeypatch):
    calls = capture_run(monkeypatch)

    assert cs.main(["http://example.test", "--workers", "1"]) == 0
    assert calls["workers"] == 1
    assert cs.main(["http://example.test", "--workers", "0"]) == 2


SITE_PAGES = {
    "/plain": "<p>" + "가지런한 본문 글입니다. " * 8 + "</p>",
    "/brackets": "<p>" + "가지런한 본문 글입니다. " * 8 + "</p><p style='width:90px'>「가게」에서 만나요</p><p style='width:240px'>주문하신 상품의 결제 금액(166,000원)을 확인했어요</p><p style='width:120px'>결제하실 금액（166,000원）을</p>",
    "/narrow": "<p>" + "가지런한 본문 글입니다. " * 8 + "</p><p style='width:40px;overflow-wrap:break-word'>무료배송</p><p style='width:60px;overflow-wrap:break-word'>금액(166,000원)을</p><p style='width:40px;overflow-wrap:break-word'>壽福康寧</p>",
    "/chinese": "<p>" + "가지런한 본문 글입니다. " * 8 + "</p><p lang='zh' style='width:120px;word-break:normal'>综合服务窗口提供电话翻译。</p><p lang='zh' style='width:120px;overflow-wrap:break-word'>综合服务窗口提供电话翻译</p><p style='width:120px;overflow-wrap:break-word'>窓口で通訳をご利用いただけます</p>",
    "/wide": "<p>" + "넓은 상자가 화면 밖으로 나갑니다. " * 6 + "</p><div style='width:2000px;height:10px'></div>",
}


@pytest.fixture
def tiny_site():
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = SITE_PAGES.get(self.path)
            self.send_response(200 if body else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(f"<!doctype html><html><body style='margin:0;background:#fff;color:#111;word-break:keep-all'>{body or ''}</body></html>".encode("utf-8"))

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("localhost", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://localhost:{server.server_address[1]}"
    finally:
        server.shutdown()


def test_parallel_survey_reports_the_same_findings_in_the_same_order_as_one_by_one(tiny_site, monkeypatch):
    pytest.importorskip("playwright.sync_api")
    monkeypatch.setattr(cs, "SETTLE_MS", 100)
    monkeypatch.setattr(cs, "MOTION_SETTLE_MS", 100)
    checks = [(path, width) for path in ("/plain", "/wide") for width in (375, 1024)]

    one_by_one = cs.survey_all(tiny_site, checks, None, workers=1)
    parallel = cs.survey_all(tiny_site, checks, None, workers=3)

    assert parallel == one_by_one
    assert [(item.key, item.path, item.width) for item in parallel] == [("b-overflow", "/wide", 375), ("b-overflow", "/wide", 1024)]


def broken_paths(site, paths, monkeypatch):
    pytest.importorskip("playwright.sync_api")
    monkeypatch.setattr(cs, "SETTLE_MS", 100)
    monkeypatch.setattr(cs, "MOTION_SETTLE_MS", 100)
    found = cs.survey_all(site, [(path, 1024) for path in paths], None, workers=1)
    return [(item.path, item.message) for item in found if item.key in ("b-word-break", "b-korean-break")]


def test_line_breaks_beside_brackets_are_not_reported_as_a_narrow_column(tiny_site, monkeypatch):
    # 여는 괄호 앞과 닫는 괄호 뒤는 칸이 넉넉해도 브라우저가 줄을 바꾸는 자리다. 낱말 안에서 끊긴 것만 칸이 좁은 것이다
    broken = broken_paths(tiny_site, ["/brackets", "/narrow"], monkeypatch)

    assert [path for path, _ in broken] == ["/narrow"] * 3
    assert "무료배송" in broken[0][1] and "166,000원" in broken[1][1] and "壽福康寧" in broken[2][1]


def test_chinese_and_japanese_sentences_are_not_judged_by_the_korean_line_break_rule(tiny_site, monkeypatch):
    # 중국어와 일본어는 띄어쓰기가 없어 문장 하나가 낱말 하나로 보인다. 글자 사이에서 줄이 바뀌는 것이 정상이다
    assert broken_paths(tiny_site, ["/chinese"], monkeypatch) == []


def test_json_tour_keeps_stdout_a_plain_list_and_prints_the_seen_paths_to_stderr(monkeypatch, capsys):
    # 스킬은 첫 결과를 --json 으로 남기고 보고에 「본 경로」 줄을 적으라 하는데, --json 출력에 그 줄이 없어 검사를 두 번 돌렸다
    capture_run(monkeypatch)

    assert cs.main(["http://example.test", "--tour", "--path", ".", "--path", "shop/cart", "--json"]) == 0

    out, err = capsys.readouterr()
    assert json.loads(out) == []
    assert "본 경로: /  /shop/cart" in err
