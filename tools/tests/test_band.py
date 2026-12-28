"""전폭 색 띠(.g7-band) 시험 — 본문 상자 안의 구역이 가로 넘침 없이 화면 양 끝까지 칠해지는지 실제 화면에서 본다."""

import re
import sys
from io import BytesIO
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_site as cs  # noqa: E402

BODY_CSS = (Path(__file__).resolve().parents[2] / "assets" / "body" / "body.css").read_text(encoding="utf-8")
BAND = (31, 90, 80)
PAGE = """<meta charset="utf-8"><style>body {{ margin: 0; background: #fff; }} main {{ max-width: 1216px; margin: 0 auto; padding: 0 16px; }}
section {{ padding: 60px 0; }} p {{ margin: 0; }} .paint {{ background: #1f5a50; color: #fff; }} {css}</style>
<main><p>띠 위의 글은 흰 바탕에 그대로 있어야 합니다</p>
<section class="{cls}" style="{style}"><h2>전폭 색 띠</h2><p>본문과 같은 선에서 시작하는 글입니다. 충분히 긴 문장으로 적습니다.</p></section>
<p>띠 아래의 글도 흰 바탕에 그대로 있어야 합니다</p></main>"""


def band_rule() -> str:
    match = re.search(r"\.g7-band\s*\{[^}]*\}", BODY_CSS)
    assert match, "body.css 에 .g7-band 규칙이 없습니다"
    return f"@layer components {{ {match.group(0)} }}"  # 자산과 같은 층 — 구역에 함께 단 색 클래스가 이긴다


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


def open_band(browser, width: int, cls: str = "g7-band", style: str = "--g7-band: #1f5a50; color: #fff"):
    page = browser.new_page(viewport={"width": width, "height": 900})
    page.set_content(PAGE.format(css=band_rule(), cls=cls, style=style))
    return page


@pytest.mark.parametrize("width", [375, 768, 1440, 1920])
def test_band_paints_to_both_edges_without_sideways_scroll_or_spilling_up_and_down(browser, width):
    image = pytest.importorskip("PIL.Image")
    page = open_band(browser, width)
    box = page.evaluate("() => { const r = document.querySelector('section').getBoundingClientRect(); return [r.top, r.bottom]; }")
    shot = image.open(BytesIO(page.screenshot())).convert("RGB")
    overflow = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    page.close()

    middle = int((box[0] + box[1]) / 2)
    assert [shot.getpixel((x, middle)) for x in (0, width - 1)] == [BAND, BAND]
    assert [shot.getpixel((0, y)) for y in (int(box[0]) - 3, int(box[1]) + 3)] == [(255, 255, 255)] * 2
    assert overflow == 0


def survey_edges(page) -> list:
    return page.evaluate(cs.SURVEY_JS, [list(cs.KEY_ROOTS), []])["edges"]


def test_survey_does_not_call_band_text_stuck_to_the_edge(browser):
    page = open_band(browser, 1440)
    edges = survey_edges(page)
    page.close()

    assert edges == []


@pytest.mark.parametrize("cls", ["paint", "g7-band paint"])
def test_survey_still_reports_a_colour_box_that_does_not_reach_the_screen_edge(browser, cls):
    page = open_band(browser, 1440, cls=cls, style="")
    edges = survey_edges(page)
    page.close()

    assert len(edges) == 1


LABEL = """<meta charset="utf-8"><style>body { margin: 0; background: #fff; } p { margin: 0; } figure { position: relative; width: 600px; height: 300px; margin: 40px; background: #1f5a50; color: #fff; }
.tag { position: absolute; left: 0; bottom: 0; background: #111; } .in { padding: 6px 12px; }</style>"""


@pytest.mark.parametrize(("cls", "count"), [("tag in", 0), ("tag", 1)])
def test_survey_measures_the_letters_not_the_box_of_a_label_on_a_picture(browser, cls, count):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.set_content(LABEL + f'<figure><p class="{cls}">그림 이름표</p></figure>')
    edges = survey_edges(page)
    page.close()

    assert len(edges) == count


@pytest.mark.parametrize(
    "text",
    [
        '<p style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{}</p>',
        '<div style="overflow-x:auto"><p style="width:max-content">{}</p></div>',
    ],
)
@pytest.mark.parametrize(("padding", "count"), [(24, 0), (0, 1)])
def test_survey_measures_only_the_letters_that_are_shown(browser, text, padding, count):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.set_content(LABEL + f'<div style="margin:40px;width:400px;height:200px;background:#1f5a50;color:#fff;box-sizing:border-box;padding:{padding}px">{text.format("긴 제목입니다 " * 40)}</div>')
    edges = survey_edges(page)
    page.close()

    assert len(edges) == count
