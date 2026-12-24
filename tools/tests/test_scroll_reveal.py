"""스크롤 등장 스크립트(assets/motion)를 브라우저에서 돌려 본다. Node(22.13 이상)와 Playwright 가 없으면 건너뛴다."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_site  # noqa: E402

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "motion"
STRIP_TYPES = "process.stdout.write(require('module').stripTypeScriptTypes(require('fs').readFileSync(process.argv[1], 'utf8')))"
VIEW = {"width": 1000, "height": 800}
SETTLE_MS = 200
# 위에서부터: 머리 자리, 빈 칸, 화면보다 긴 구역(제목·격자·끝 단추), 빈 칸, 꼬리
BODY = """
<style>body { margin: 0; } .gap { height: 1500px; } .card { height: 200px; } .grid { display: grid; grid-template-columns: repeat(4, 1fr); }
  h2 { margin: 0; height: 60px; } footer { height: 300px; }</style>
<p class="g7-reveal" id="first" style="margin:0;height:300px">첫 화면</p>
<div class="gap"></div>
<section class="g7-reveal-group" id="section">
  <h2 id="title">구역 제목</h2>
  <div class="grid g7-reveal-group" id="grid">CARDS</div>
  <a href="#x" id="more" style="display:block;height:30px">더 보기</a>
</section>
<div class="gap"></div><footer>꼬리</footer>
""".replace("CARDS", "".join(f'<div class="card" id="c{n}">카드 {n}</div>' for n in range(1, 25)))


@pytest.fixture(scope="module")
def script() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node 가 없습니다")
    done = subprocess.run([node, "--no-warnings", "-e", STRIP_TYPES, str(ASSETS / "scrollReveal.ts")], capture_output=True, encoding="utf-8")
    if "stripTypeScriptTypes is not a function" in done.stderr:
        pytest.skip("Node 22.13 이상이 필요합니다")
    assert done.returncode == 0, done.stderr
    return done.stdout.replace("export ", "")


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture
def open_page(browser, script):
    """본보기 화면을 열어 등장 연출을 켠다. 시작한 등장은 요소 id 로 window.played 에 쌓인다."""
    contexts = []

    def _open(body: str = BODY, **options):
        context = browser.new_context(viewport=VIEW, **options)
        contexts.append(context)
        page = context.new_page()
        css = (ASSETS / "motion.css").read_text(encoding="utf-8")
        page.set_content(f"<!DOCTYPE html><html><head><style>{css}</style></head><body>{body}</body></html>")
        page.evaluate("""() => { window.played = []; document.addEventListener('animationstart', (event) => {
          if (event.animationName === 'g7-reveal-in') window.played.push(event.target.id); }); }""")
        page.add_script_tag(content=script + "\nstartScrollReveal();")
        page.wait_for_timeout(SETTLE_MS)
        return page

    yield _open
    for context in contexts:
        context.close()


def scroll_to(page, top: float, settle: int = SETTLE_MS) -> None:
    page.evaluate("(top) => window.scrollTo({ top, behavior: 'instant' })", top)
    page.wait_for_timeout(settle)


def top_of(page, name: str) -> float:
    return page.evaluate("(id) => document.getElementById(id).getBoundingClientRect().top + window.scrollY", name)


def played(page) -> list:
    """지금까지 시작한 등장을 돌려주고 비운다."""
    return page.evaluate("() => window.played.splice(0)")


def opacity(page, name: str) -> float:
    return page.evaluate("(id) => parseFloat(getComputedStyle(document.getElementById(id)).opacity)", name)


def test_reveal_replays_every_time_the_element_comes_back_from_either_side(open_page):
    page = open_page()
    beside = top_of(page, "title") - 400

    for start in (0, 99999, 0, 99999):
        scroll_to(page, start)
        played(page)
        scroll_to(page, beside)
        assert "title" in played(page)


def test_title_of_a_tall_section_plays_when_it_comes_into_view_not_when_the_section_does(open_page):
    page = open_page()
    scroll_to(page, 99999)
    played(page)

    scroll_to(page, top_of(page, "more") - 400)
    near_the_end = played(page)
    scroll_to(page, top_of(page, "title") - 400)

    assert "more" in near_the_end and "title" not in near_the_end
    assert "title" in played(page)


def test_what_is_on_screen_at_start_is_not_hidden_but_plays_when_it_returns(open_page):
    page = open_page()
    assert "first" not in played(page) and opacity(page, "first") == 1

    scroll_to(page, 1200)
    scroll_to(page, 0)

    assert "first" in played(page)


def test_partly_visible_element_is_never_hidden_or_replayed(open_page):
    page = open_page()
    top = top_of(page, "title")
    scroll_to(page, top - 400, settle=1200)
    played(page)

    for offset in (50, 59, 20, 55, 10):
        scroll_to(page, top + offset)
        assert opacity(page, "title") == 1

    assert "title" not in played(page)


@pytest.mark.parametrize("start", [0, 99999])
def test_resting_anywhere_does_not_make_an_element_flicker(open_page, start):
    page = open_page()
    top = top_of(page, "title")

    for offset in (-801, -790, -765, -755, -740, 0, 30, 45, 61, 80):
        scroll_to(page, start, settle=60)
        played(page)
        scroll_to(page, top + offset, settle=300)
        assert played(page).count("title") <= 1


def test_longer_shift_chosen_by_a_theme_does_not_replay_forever(open_page):
    page = open_page("<style>:root { --g7-motion-shift: 6rem; }</style>" + BODY)

    scroll_to(page, top_of(page, "title") - 755, settle=900)  # 윗변이 켜는 선을 5px 넘은 자리

    assert played(page).count("title") == 1


def test_jumping_leaves_nothing_hidden_on_screen(open_page):
    page = open_page()
    middle = top_of(page, "c13") - 300

    for place in (99999, 0, middle, 99999, middle):
        scroll_to(page, place, settle=1600)
        hidden = page.evaluate("""() => [...document.querySelectorAll('.g7-reveal, .g7-reveal-group > *')].filter((el) => {
          const r = el.getBoundingClientRect(); return r.top < innerHeight - 40 && r.bottom > 56 && getComputedStyle(el).opacity !== '1'; }).map((el) => el.id)""")
        assert hidden == []


def test_cards_of_one_row_follow_each_other(open_page):
    page = open_page()
    scroll_to(page, top_of(page, "c1") - 700)

    delays = page.evaluate("() => ['c1', 'c2', 'c3', 'c4'].map((id) => getComputedStyle(document.getElementById(id)).animationDelay)")

    assert delays == ["0s", "0.08s", "0.16s", "0.24s"]


def test_elements_too_close_to_the_page_ends_still_show(open_page):
    body = '<p class="g7-reveal" id="top" style="margin:0;height:20px">위</p><div style="height:3000px"></div><p class="g7-reveal" id="end" style="margin:0;height:20px">끝</p>'
    page = open_page(body)

    scroll_to(page, 99999, settle=1200)
    assert opacity(page, "end") == 1
    scroll_to(page, 0, settle=1200)
    assert opacity(page, "top") == 1


def test_children_drawn_later_are_watched_too(open_page):
    page = open_page()
    page.evaluate("() => { const card = document.createElement('div'); card.id = 'late'; card.className = 'card'; document.getElementById('grid').append(card); }")
    page.wait_for_timeout(SETTLE_MS)

    for start in (0, 99999):
        scroll_to(page, start)
        played(page)
        scroll_to(page, top_of(page, "late") - 400, settle=700)  # 앞 줄의 카드와 함께 들어와 차례의 끝에서 시작한다
        assert "late" in played(page)


def test_focused_element_shows_even_at_the_edge(open_page):
    page = open_page()
    scroll_to(page, top_of(page, "more") - 795)
    assert opacity(page, "more") == 0

    page.evaluate("() => document.getElementById('more').focus({ preventScroll: true })")

    assert opacity(page, "more") == 1


def test_reduced_motion_shows_everything_without_playing(open_page):
    page = open_page(reduced_motion="reduce")

    assert opacity(page, "title") == 1
    scroll_to(page, 99999)
    scroll_to(page, 0)
    assert played(page) == []


def test_site_check_accepts_a_page_whose_reveal_replays(open_page):
    page = open_page()

    result = page.evaluate(check_site.MOTION_JS, check_site.MOTION_SETTLE_MS)

    assert result == {"stuck": [], "once": False}


def test_site_check_finds_an_element_that_never_shows(open_page):
    page = open_page()
    page.add_style_tag(content="#c13 { opacity: 0 !important; animation: none !important; }")

    result = page.evaluate(check_site.MOTION_JS, check_site.MOTION_SETTLE_MS)

    assert result["stuck"] == ["카드 13"]


def test_site_check_finds_a_reveal_that_plays_only_once(open_page):
    page = open_page()
    # 한 번 나타난 요소에서 표시를 떼지 못하게 막아, 되풀이하지 않는 옛 스크립트처럼 만든다
    page.evaluate("() => { Element.prototype.removeAttribute = () => {}; }")

    result = page.evaluate(check_site.MOTION_JS, check_site.MOTION_SETTLE_MS)

    assert result["once"] is True
