"""여는 브라우저 고르기 — 고른 엔진만 열고, 사파리 계열에서는 옛 사파리용 대비책이 켜지지 않게 한다."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import browser_engine as be  # noqa: E402


class Engine:
    """Playwright 의 브라우저 하나. 설치돼 있지 않으면 launch 가 예외를 낸다."""

    def __init__(self, installed: bool):
        self.installed, self.opened = installed, 0

    def launch(self):
        self.opened += 1
        if not self.installed:
            raise RuntimeError("Executable doesn't exist")
        return self


def test_the_asked_engine_is_opened_and_never_replaced_by_another():
    # 사파리 계열로 봐 달라고 했는데 크롬으로 열면, 보지 않은 것을 통과로 알리게 된다
    webkit, chromium = Engine(installed=True), Engine(installed=True)
    assert be.open_browser(SimpleNamespace(webkit=webkit, chromium=chromium), "webkit") is webkit

    with pytest.raises(be.EngineMissing, match="playwright install webkit"):
        be.open_browser(SimpleNamespace(webkit=Engine(installed=False), chromium=chromium), "webkit")
    assert chromium.opened == 0


def test_the_fallback_for_old_safari_is_switched_off_and_nothing_else_changes():
    css = "@supports ((-webkit-hyphens:none) and (not (margin-trim:inline))) or (-moz-orient:inline){*{--tw-translate-y:initial}} p{-webkit-hyphens:none}"

    changed = be.without_old_safari_fallback(css)

    assert "(-webkit-hyphens:none) and" not in changed
    assert "(-moz-orient:inline)" in changed and "p{-webkit-hyphens:none}" in changed


@pytest.mark.parametrize("name, routed", [("webkit", True), ("chromium", False), ("firefox", False)])
def test_every_engine_opens_in_korean_and_only_safari_gets_its_styles_rewritten(name, routed):
    # 언어를 정하지 않으면 파이어폭스만 영어 화면을 연다. 그러면 한국어 화면을 보지 않고 통과로 알리게 된다
    routes = []
    context = SimpleNamespace(route=lambda pattern, handler: routes.append(pattern))
    asked = {}
    browser = SimpleNamespace(browser_type=SimpleNamespace(name=name), new_context=lambda **options: asked.update(options) or context)

    assert be.open_context(browser, viewport={"width": 375, "height": 900}) is context

    assert asked == {"viewport": {"width": 375, "height": 900}, "locale": "ko-KR"}
    assert bool(routes) == routed


class Route:
    """받는 도중에 끝나는 스타일 파일 요청. reason 이 그때 Playwright 가 내는 말이다."""

    def __init__(self, reason: str):
        self.reason = reason

    def fetch(self):
        raise RuntimeError(self.reason)


@pytest.mark.parametrize("reason", ["Route.fetch: Request context disposed.", "Route.fetch: Target page, context or browser has been closed"])
def test_a_style_still_loading_when_its_window_closes_is_not_an_error(reason):
    # 여기서 예외를 내면 Playwright 가 다음 화면에서 던져, 멀쩡한 화면을 「열지 못했습니다」로 알린다
    be._rewrite(Route(reason))


def test_a_style_that_could_not_be_fetched_is_still_an_error():
    with pytest.raises(RuntimeError, match="ECONNREFUSED"):
        be._rewrite(Route("Route.fetch: connect ECONNREFUSED"))
