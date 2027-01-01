"""글 속의 표(assets/body 의 contentTables.ts 와 body.css) 시험 — 도구가 테마에 넣는지, 규칙이 실제 화면에서 낱말을 지키는지 본다.

표에 상자와 표식을 다는 일은 테마에 함께 넣는 contentTables.test.tsx 가 테마의 시험에서 본다.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import apply_body as ab  # noqa: E402
from test_apply_body import folders, read  # noqa: E402, F401

URL = "https://example.com/" + "a" * 90
SENTENCE = "나들목에서 다리까지 십 분이에요. " * 6
# 글 상자의 규칙은 기본 템플릿 HtmlContent 의 wrap-anywhere, 칸 여백은 px-4 py-2 다
PROSE = "body { margin: 0; font: 16px/1.5 sans-serif; } .prose { width: 271px; overflow-wrap: anywhere; } table { width: 100%; border-collapse: collapse; } td, th { padding: 8px 16px; border: 1px solid; }"
MEASURE = """() => ({
  lines: [...document.querySelectorAll('i')].map((word) => word.getClientRects().length),
  page: document.documentElement.scrollWidth - innerWidth,
  slides: document.querySelector('.g7-table-scroll').scrollWidth - document.querySelector('.g7-table-scroll').clientWidth,
})"""


def test_the_tool_puts_the_table_script_and_its_test_into_the_theme_once(folders):  # noqa: F811
    template, _ = folders
    changed = ab.apply_body(template)

    for asset, relative in ab.NEW_FILES:
        assert relative.as_posix() in changed
        assert read(template, relative) == (ab.ASSET_DIR / asset).read_text(encoding="utf-8")
    content = read(template, ab.CONTENT_FILE)
    assert content.count("import { decorateContentTables } from '../../support/contentTables';") == 1
    assert content.count("decorateContentTables(holder);") == 1
    assert ab.apply_body(template) == []


@pytest.fixture(scope="module")
def page():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser.new_page(viewport={"width": 320, "height": 700})
        browser.close()


def measured(page, row: str, style: str = "") -> dict:
    css = (ab.ASSET_DIR / "body.css").read_text(encoding="utf-8")
    page.set_content(f"<style>{PROSE}{css}</style><div class='prose'><div class='g7-table-scroll'><table style='{style}'><tr>{row}</tr></table></div></div>")
    return page.evaluate(MEASURE)


@pytest.mark.parametrize(
    ("row", "slides"),
    [
        (f"<th><i>자가용</i></th><td>{SENTENCE}</td>", False),
        (f"<td><p><i>190,000원</i></p></td><td>{SENTENCE}</td>", False),
        (f"<th><i>누리집</i></th><td data-long-word=''>{URL}</td>", False),
        (f"<th><i>오시는길</i></th><td data-long-word=''>{URL}</td>", False),
        ("<td><i>190,000원</i></td>" * 7, True),
    ],
    ids=["짧은 이름 칸", "문단으로 적은 금액", "긴 주소가 든 표", "네 글자 이름과 긴 주소", "칸이 많은 표"],
)
def test_words_stay_whole_and_only_a_wide_table_slides_inside_its_box(page, row, slides):
    result = measured(page, row)

    assert set(result["lines"]) == {1}
    assert result["page"] <= 0
    assert (result["slides"] > 0) is slides


def test_a_table_with_a_fixed_width_does_not_push_the_page(page):
    assert measured(page, f"<td><i>주차</i></td><td>{SENTENCE}</td>", "width: 900px")["page"] <= 0
