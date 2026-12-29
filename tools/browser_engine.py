"""여는 브라우저 고르기 — check_site.py 가 쓴다.

webkit 은 사파리(아이폰의 모든 브라우저)와 같은 엔진이다. 다만 Playwright 의 webkit 은 요즘 사파리에 있는 `margin-trim` 이 꺼져 있어,
Tailwind 4 가 옛 사파리(16.4 미만)를 위해 넣은 대비책이 켜진다. 그러면 `-translate-y-1/2` 같은 값이 0 이 되어 아이콘이 내려앉아 보이는데
실제 사파리에서는 생기지 않는 일이다. 그래서 webkit 으로 볼 때만 스타일 파일에서 그 대비책의 조건을 꺼 둔다.
"""

from __future__ import annotations

import re

ENGINES = ("chromium", "webkit", "firefox")
DEFAULT_ENGINE = ENGINES[0]
# 정하지 않으면 엔진마다 다른 언어로 연다(파이어폭스는 영어). 여러 언어를 쓰는 사이트에서 엔진끼리 같은 화면을 견주게 한다
LOCALE = "ko-KR"
STYLE_URL = re.compile(r"\.css(\?|$)")
OLD_SAFARI_SIGN = "(-webkit-hyphens:none)"
NEVER_TRUE = "(-webkit-hyphens:not-old-safari)"
WINDOW_CLOSED = re.compile(r"disposed|has been closed")


class EngineMissing(Exception):
    """고른 브라우저를 열 수 없을 때 던진다."""


def open_browser(playwright, engine: str = DEFAULT_ENGINE):
    """고른 엔진만 연다. 없다고 다른 것으로 바꿔 열면 보지 않은 것을 본 것처럼 알리게 된다."""
    try:
        return getattr(playwright, engine).launch()
    except Exception as error:
        reason = str(error).splitlines()[0][:160]
        raise EngineMissing(f"{engine} 을 열지 못했습니다. 설치하려면: python -m playwright install {engine} ({reason})") from error


def without_old_safari_fallback(css: str) -> str:
    return css.replace(OLD_SAFARI_SIGN, NEVER_TRUE)


def _rewrite(route) -> None:
    """스타일 파일을 받아 고쳐 건넨다. 받는 도중에 창이 닫힌 것은 넘긴다 — 여기서 던지면 다음에 여는 화면의 실패로 알려진다."""
    try:
        response = route.fetch()
        route.fulfill(response=response, body=without_old_safari_fallback(response.text()))
    except Exception as error:
        if not WINDOW_CLOSED.search(str(error)):
            raise


def open_context(browser, **options):
    """새 창 묶음을 한국어로 연다. webkit 이면 스타일 파일이 옛 사파리용 대비책을 켜지 않게 한다."""
    context = browser.new_context(**{"locale": LOCALE, **options})
    if browser.browser_type.name == "webkit":
        context.route(STYLE_URL, _rewrite)
    return context
