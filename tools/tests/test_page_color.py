"""밝은 화면의 바탕색 검사(page_color.py, b-page-color) 시험."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_site as cs  # noqa: E402
import page_color as pc  # noqa: E402

CREAM, WHITE, DARK = [251, 246, 236], [255, 255, 255], [16, 25, 22]
LONG = "바탕에 놓인 글입니다 " * 12
SEEN = f"<main><p>{LONG}</p></main>"


def painted(page: list, *texts: tuple) -> dict:
    return {"page": page, "texts": [{"color": color, "count": count} for color, count in texts]}


def test_text_on_a_cream_page_is_found():
    assert pc.tinted_ground(painted(CREAM, (CREAM, 60), (WHITE, 30), (DARK, 10))) == "#fbf6ec"


def test_the_page_color_is_named_even_when_a_band_holds_more_text():
    assert pc.tinted_ground(painted(CREAM, ([253, 242, 244], 60), (CREAM, 40), (WHITE, 10))) == "#fbf6ec"


def test_a_white_page_covered_by_a_tinted_wrapper_is_found_even_beside_dark_sections():
    assert pc.tinted_ground(painted(WHITE, (DARK, 100), (CREAM, 90), (WHITE, 30))) == "#fbf6ec"


@pytest.mark.parametrize(
    "colors",
    [
        painted(WHITE, ([242, 244, 236], 48), (WHITE, 40)),
        painted([245, 247, 242], (WHITE, 40), ([245, 247, 242], 29)),
        painted(DARK, (DARK, 80), (WHITE, 20)),
        painted(CREAM),
        None,
    ],
    ids=["흰 바탕의 색 띠", "회색 바탕의 흰 상자", "어두운 바탕", "빈 화면", "어두운 화면 설정"],
)
def test_pages_whose_text_sits_on_white_pass(colors):
    assert pc.tinted_ground(colors) == ""


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        opened = p.chromium.launch()
        yield opened
        opened.close()


def ground(browser, css: str, body: str = SEEN, root: str = "") -> str:
    page = browser.new_page()
    try:
        page.set_content(f"<!doctype html><html class='{root}'><style>{css}</style><body>{body}</body></html>")
        return pc.page_color(page)["tintedGround"]
    finally:
        page.close()


@pytest.mark.parametrize(
    "css",
    [
        "body { background: #fbf6ec; }",
        "body { background: linear-gradient(#fbf6ec, #f6efe0); }",
        "body { background: #fbf6ec url(data:image/gif;base64,R0lGODlhAQABAAAAACw=); }",
        "main { background: rgb(160 110 30 / 0.08); }",
        ".min-h-screen { background: oklch(97% 0.02 85); }",
        "html { background: #fbf6ec; } body { background-image: url(data:image/gif;base64,R0lGODlhAQABAAAAACw=); }",
        "body { background: #fbf6ec; } .min-h-screen { background-image: linear-gradient(rgb(0 0 0 / 0.02), transparent); }",
    ],
    ids=["단색", "그라데이션", "무늬 그림", "반투명", "공통 틀", "색 위의 무늬", "색 위의 옅은 그늘"],
)
def test_a_browser_reads_the_color_behind_the_text(browser, css):
    assert ground(browser, css, f"<div class='min-h-screen'>{SEEN}</div>")


@pytest.mark.parametrize(
    ("css", "body", "root"),
    [
        ("body { background: #fbf6ec; }", SEEN, "dark"),
        ("body { background: #fbf6ec; } main { background: #fff; }", SEEN, ""),
        ("nav { position: fixed; left: -400px; width: 300px; background: #fbf6ec; }", f"<nav>{LONG * 3}</nav>{SEEN}", ""),
        ("footer { background: #f5f8f6; }", f"<main><p>로그인</p></main><footer>{LONG}</footer>", ""),
        ("[data-testid] { background: #fbf6ec; }", f"<main><div data-testid='sub-page-header'>{LONG}</div><p>글이 없습니다</p></main>", ""),
        ("dialog { background: #fbf6ec; }", f"<dialog>{LONG * 3}</dialog>{SEEN}", ""),
    ],
    ids=["어두운 화면", "흰 본문", "치워 둔 메뉴", "글이 적은 화면의 회색 꼬리", "글이 적은 화면의 서브 비주얼", "닫힌 대화상자"],
)
def test_a_browser_passes_white_pages_and_unseen_text(browser, css, body, root):
    assert ground(browser, css, body, root) == ""


def test_the_finding_names_the_color_and_is_not_counted_as_an_error():
    found = cs.judge_page("/", 1440, {"textLength": 500, "tintedGround": "#fbf6ec"}, [])

    assert [item.key for item in found] == ["b-page-color"] and "#fbf6ec" in found[0].message
    assert not cs.is_error(found[0]) and not cs.is_site_data(found[0])


def test_advice_is_listed_once_for_all_screens_and_does_not_fail_the_run(monkeypatch, capsys):
    message = cs.PAGE_COLOR_HINT.format(color="#fbf6ec")
    found = [cs.Finding("b-page-color", path, width, message) for path in ("/", "/boards") for width in (375, 1440)]
    monkeypatch.setattr(cs, "run", lambda *args, **kwargs: (found, ["/", "/boards"]))

    assert cs.main(["http://example.test"]) == 0

    out = capsys.readouterr().out.strip().splitlines()
    assert out[-1] == "오류 0개 · 확인할 것 1개"
    assert [line for line in out if line.startswith("[b-page-color]")] == [f"[b-page-color] {message} — 화면 2곳: /, /boards"]


def test_a_screen_with_only_advice_is_not_opened_again(tmp_path):
    result = tmp_path / "result.json"
    result.write_text(
        '[{"key": "b-page-color", "path": "/", "width": 375, "message": "색"}, {"key": "b-overflow", "path": "/boards", "width": 375, "message": "넘침"}]',
        encoding="utf-8",
    )

    assert cs.load_failed_pairs(str(result)) == [("/boards", 375)]
