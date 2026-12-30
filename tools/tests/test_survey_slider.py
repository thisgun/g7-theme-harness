"""옆으로 넘기는 칸 시험 — 이름(.swiper)이 아니라 가리는 상자로 보이는 부분만 재는지 실제 화면에서 본다."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_site as cs  # noqa: E402

PAGE = """<meta charset="utf-8"><style>body {{ margin: 0; background: #fff; }} p {{ margin: 0; }}
.row {{ display: flex; width: 900px; }} .photos {{ width: 420px; height: 240px; overflow: {overflow}; }}
.track {{ display: flex; }} .slide {{ flex: 0 0 420px; height: 240px; background: #1f5a50; color: #fff; }} .slide p, .slide a {{ margin: 0 24px; }}
.info {{ width: 420px; }} .panel {{ width: 420px; height: 240px; background: #1f5a50; color: #fff; }}</style>
<main><div class="row"><div class="photos panel"><div class="track">
<div class="slide"><p>첫째 사진을 설명하는 글</p></div><div class="slide"><p>둘째 사진을 설명하는 글</p><a href="#">둘째 사진 크게 보기</a></div></div></div>
<div class="info"><button style="width: 200px; height: 60px">예약 요청하기</button></div></div>{more}</main>"""


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


def survey(browser, overflow: str, more: str = "") -> dict:
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.set_content(PAGE.format(overflow=overflow, more=more))
    found = page.evaluate(cs.SURVEY_JS, [list(cs.KEY_ROOTS), []])
    page.close()
    return found


@pytest.mark.parametrize("overflow", ["hidden", "auto", "clip"])
def test_slides_waiting_outside_their_window_are_not_measured(browser, overflow):
    found = survey(browser, overflow)

    assert (found["edges"], found["overlaps"]) == ([], [])


def test_a_slide_that_really_shows_over_its_neighbour_is_still_reported(browser):
    assert survey(browser, "visible")["overlaps"] == ["둘째 사진 크게 보기 ↔ button", "예약 요청하기 ↔ slide"]


CLASH = """<div style="{box}"><div style="height: {gap}px"></div><div style="{layer}"><button style="display: block; width: 200px; height: 60px">자세히 보기</button>
<div class="clash" style="width: 300px; height: 90px; margin-top: -30px; background: #e4ebe8"></div></div></div>"""


@pytest.mark.parametrize("box, gap, layer", [
    ("height: 300px; overflow-y: auto", 600, ""),
    ("height: 120px; overflow: hidden", 0, "position: absolute; top: 500px"),
], ids=["스크롤해야 보이는 자리", "가리는 상자를 벗어난 층"])
def test_a_clash_inside_one_box_is_reported_wherever_the_box_cuts(browser, box, gap, layer):
    found = survey(browser, "hidden", CLASH.format(box=box, gap=gap, layer=layer))

    assert found["overlaps"] == ["자세히 보기 ↔ clash"]


def test_a_folded_answer_does_not_clash_with_the_button_below_it(browser):
    more = """<div style="height: 0; overflow: hidden"><div class="answer" style="width: 300px; height: 90px; background: #e4ebe8">접힌 답변</div></div>
    <button style="width: 200px; height: 60px">다음 질문 보기</button>"""

    assert survey(browser, "hidden", more)["overlaps"] == []


def test_a_coloured_slide_waiting_outside_is_not_checked_for_padding(browser):
    more = """<div style="width: 420px; overflow: hidden"><div style="display: flex"><div style="flex: 0 0 420px"><p>지금 보이는 장</p></div>
    <div class="waiting" style="flex: 0 0 420px; height: 240px; background: #1f5a50"><p>여백 없이 기다리는 장의 글</p></div></div></div>"""

    assert survey(browser, "hidden", more)["edges"] == []


def test_text_touching_the_edge_of_a_plain_panel_is_still_reported(browser):
    more = '<div class="panel"><p>안쪽 여백이 없어 끝에 붙은 글입니다</p></div>'

    assert survey(browser, "hidden", more)["edges"] == ["panel"]
