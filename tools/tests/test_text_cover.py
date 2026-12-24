"""단추가 글을 덮는지 재는 검사의 시험 — 겹친 카드, 멀쩡한 카드, 일부러 얹은 모양을 작게 지어 잰다."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_site as cs  # noqa: E402
import text_cover as tc  # noqa: E402

CSS = """body { margin: 0; font: 16px/1.5 sans-serif; } .card { position: relative; width: 170px; }
.photo { display: block; height: 120px; background: #ddd; } .price { white-space: nowrap; }
.add { position: absolute; right: 0; bottom: 0; height: 44px; padding: 0 16px; border: 1px solid #999; border-radius: 99px; background: none; }"""
PRICE = "<p class='price'>30% 129,000원 특가</p>"
ADD = "<button class='add'>담기</button>"


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


def covered(browser, body: str, width: int = 1440, css: str = "", sweep: bool = False) -> list:
    page = browser.new_page(viewport={"width": width, "height": 700})
    try:
        page.set_content(f"<style>{CSS}{css}</style><main>{body}</main>")
        return tc.text_cover(page, width, sweep)["coveredTexts"]
    finally:
        page.close()


def test_a_floating_button_on_top_of_the_price_is_found(browser):
    found = covered(browser, f"<div class='card'><i class='photo'></i>{PRICE}{ADD}</div>")

    assert found == ["「담기」 단추가 「30% 129,000원 특가」 글을 덮음"]


def test_a_button_under_the_price_is_fine(browser):
    css = ".add { position: static; }"

    assert covered(browser, f"<div class='card'>{PRICE}{ADD}</div>", css=css) == []


def test_a_button_beside_a_short_price_is_fine(browser):
    assert covered(browser, f"<div class='card'><p class='price'>9,000원</p>{ADD}</div>") == []


def test_an_icon_button_without_a_fill_is_measured_by_its_icon(browser):
    icon = "<button aria-label='찜' style='position:absolute;left:0;bottom:0;padding:0;border:0;background:none'><svg width='24' height='24'></svg></button>"

    assert covered(browser, f"<div class='card'>{PRICE}{icon}</div>") == ["「찜」 단추가 「30% 129,000원 특가」 글을 덮음"]


@pytest.mark.parametrize("face", ["<img width='44' height='44' alt=''>", ""], ids=["picture", "gradient"])
def test_picture_and_gradient_buttons_are_measured_too(browser, face):
    fill = "none" if face else "linear-gradient(red, red)"
    button = f"<button aria-label='담기' style='position:absolute;right:0;bottom:0;width:44px;height:44px;padding:0;border:0;background:{fill}'>{face}</button>"

    assert covered(browser, f"<div class='card'>{PRICE}{button}</div>") == ["「담기」 단추가 「30% 129,000원 특가」 글을 덮음"]


def test_a_card_far_down_the_page_is_measured_and_the_scroll_is_put_back(browser):
    page = browser.new_page(viewport={"width": 1440, "height": 700})
    page.set_content(f"<style>{CSS}</style><div style='height:3000px'></div><div class='card'>{PRICE}{ADD}</div>")

    assert len(tc.text_cover(page, 1440)["coveredTexts"]) == 1
    assert page.evaluate("scrollY") == 0
    page.close()


@pytest.mark.parametrize(
    "body",
    [
        # 카드 전체를 덮는 투명 링크
        f"<div class='card'>{PRICE}<a href='#' aria-label='상품' style='position:absolute;inset:0'></a></div>",
        # 사진 링크 위에 얹은 배지
        "<div class='card'><a href='#' class='photo'>사진</a><b style='position:absolute;left:0;top:0'>신상품</b></div>",
        # 마우스를 올려야 보이는 단추
        f"<div class='card'>{PRICE}<button class='add' style='opacity:0'>담기</button></div>",
        # 화면에 붙박인 상담 바는 스크롤로 비켜난다
        f"<div class='card'>{PRICE}<div style='position:fixed;left:0;top:0'><button>상담 신청</button></div></div>",
        # 줄 밖으로 잘린 카드
        f"<div style='width:10px;height:200px;overflow:hidden'><div class='card' style='left:40px'>{PRICE}{ADD}</div></div>",
        # 화면 낭독기에만 읽히는 글
        f"<div class='card'><i class='photo'></i><p style='position:absolute;width:1px;height:1px;overflow:hidden;bottom:9px;right:30px'>장바구니</p>{ADD}</div>",
        # 문장 속 링크
        "<p style='width:120px;line-height:1.1'>자세한 내용은 <a href='#'>이용 안내</a>에서 확인하고 문의해 주세요</p>",
        # 줄이 바뀐 링크의 밑줄 테두리 — 링크를 감싼 큰 사각형이 아니라 줄마다의 상자로 잰다
        "<p style='width:200px'>배송 안내는 <a href='#' style='border-bottom:1px solid'>고객센터 이용 안내 페이지</a>에서 확인해 주세요</p>",
        # 불투명한 면 뒤에 가려진 단추
        "<div style='position:relative'><button style='position:absolute;left:0;top:0'>이전</button>"
        "<div style='position:relative;z-index:1;background:#fff;height:60px'><p>위에 그려진 안내 글입니다</p></div></div>",
    ],
    ids=["stretched-link", "badge", "hover-only", "fixed-bar", "clipped", "sr-only", "inline-link", "wrapped-link", "behind-a-panel"],
)
def test_overlays_made_on_purpose_are_left_alone(browser, body):
    assert covered(browser, body) == []


def test_elements_waiting_for_the_reveal_are_measured_too(browser):
    css = ".g7-reveal-group > * { opacity: 0; }"

    assert len(covered(browser, f"<div class='g7-reveal-group'><div class='card'>{PRICE}{ADD}</div></div>", css=css)) == 1


def test_the_home_is_measured_between_the_three_widths_as_well(browser):
    # 1024 에서만 카드가 좁아진다
    css = ".card { width: 400px; } @media (min-width: 1000px) and (max-width: 1100px) { .card { width: 170px; } }"
    body = f"<div class='card'>{PRICE}{ADD}</div>"

    assert covered(browser, body, width=768, css=css) == []
    assert covered(browser, body, width=768, css=css, sweep=True) == ["「담기」 단추가 「30% 129,000원 특가」 글을 덮음 · 창 폭 1024px"]


def test_the_window_width_is_put_back(browser):
    page = browser.new_page(viewport={"width": 768, "height": 700})
    page.set_content("<p>글</p>")

    tc.text_cover(page, 768, True)

    assert page.viewport_size == {"width": 768, "height": 700}
    page.close()


def test_site_check_reports_the_covered_text():
    survey = {"scrollWidth": 768, "innerWidth": 768, "textLength": 800, "coveredTexts": ["「담기」 단추가 「12,000원」 글을 덮음"]}

    found = cs.judge_page("/", 768, survey, [])

    assert [item.key for item in found] == ["b-text-cover"]
    assert "담기" in found[0].message
