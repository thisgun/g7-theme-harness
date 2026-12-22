"""메뉴가 여는 화면을 찾고, 없는 화면(404)과 채우지 않은 문서를 알아본다(check_site 가 쓴다).

없는 게시판이나 문서의 주소도 서버는 200 으로 답하고 화면 안에서 404 를 그린다. 그래서 주소의 응답 코드가 아니라 그려진 화면으로 판단한다.
없는 문서는 「404」도 없이 안내 카드만 그리므로, 그 문서를 달라는 요청이 404 로 돌아왔는지를 본다.
"""

from __future__ import annotations

import re
from urllib.parse import unquote, urlsplit

MENU_LIMIT = 15
PANEL_SETTLE_MS = 400

# 메가 메뉴의 하위 링크는 판이 열려 있을 때만 화면에 있다. 머리의 펼침 단추를 하나씩 눌러 가며 링크를 모은다
MENU_LINKS_JS = """async (settleMs) => {
  const wait = () => new Promise((resolve) => setTimeout(resolve, settleMs));
  const links = new Set();
  const collect = () => document.querySelectorAll('a[href]').forEach((a) => {
    try { const url = new URL(a.href, location.href); if (url.origin === location.origin) links.add(url.pathname); } catch (e) { /* 주소가 아닌 값 */ } });
  collect();
  for (const button of [...document.querySelectorAll('.g7-site-header [aria-expanded="false"]')]) {
    if (!button.getBoundingClientRect().width) continue;
    button.click(); await wait(); collect();
    if (button.getAttribute('aria-expanded') === 'true') { button.click(); await wait(); }
  }
  return [...links];
}"""
# 제목 옆에 「404」가 홀로 선 화면(기본 템플릿의 errors/404 짜임). 문구를 바꾼 테마도 잡고, 조회수 404 는 제목의 형제가 아니라 걸리지 않는다
MISSING_JS = """() => [...document.querySelectorAll('h1, h2')].some((heading) => heading.getBoundingClientRect().height > 0
  && [...heading.parentElement.children].some((el) => el.textContent.trim() === '404'))"""

# 메뉴의 화면이 아닌 것: 글·상품 하나(둘러보기가 한 개씩 본다), 관리 화면, API, 파일
NOT_MENU = re.compile(r"^/(?:admin|api|storage)(?:/|$)|^/board/[^/]+/.+|/products/[^/]+$|\.[A-Za-z0-9]{2,5}$")
DOCUMENT_PATH = re.compile(r"^/page/([^/]+)$")
DOCUMENT_API = "/api/modules/sirsoft-page/pages/"
FIRST_PATHS = re.compile(r"^/(?:page|board)/[^/]+$")

# sirsoft-page 의 database/seeders/PageSeeder.php 가 넣는 문서 여섯 개의 표지
UNFILLED = re.compile(r"^\[(?:[^\]]*입력하세요\.[^\]]*|Enter [^\]]*)\]$")
SAMPLE_ABOUT = ("그누보드7에 오신 것을 환영합니다", "Welcome to Gnuboard7")
SAMPLE_FAQ = ("서비스 이용 중 문제가 발생했어요. 어디에 문의하나요?", "I encountered an issue while using the service. Who should I contact?")
DOCUMENT_NEEDLES = ("입력하세요.", "[Enter ", *SAMPLE_ABOUT, *SAMPLE_FAQ)


def menu_links(page) -> list:
    """머리(펼치는 메뉴까지), 본문, 꼬리에서 사이트 안으로 가는 링크 경로를 모은다."""
    return page.evaluate(MENU_LINKS_JS, PANEL_SETTLE_MS)


def menu_paths(links: list, seen: list) -> list:
    """메뉴가 여는 화면 가운데 아직 보지 않는 것을 고른다. 많으면 문서와 게시판부터 본다."""
    fresh = [link for link in dict.fromkeys(links) if link not in seen and link != "/" and not NOT_MENU.search(link)]
    return sorted(fresh, key=lambda link: not FIRST_PATHS.match(link))[:MENU_LIMIT]


def is_missing_screen(page) -> bool:
    return page.evaluate(MISSING_JS)


def is_missing_document(path: str, failed_urls: list) -> bool:
    """문서 화면(/page/<이름>)이 부른 그 문서의 요청이 404 로 돌아온 주소(failed_urls)에 있는지 본다."""
    document = DOCUMENT_PATH.match(urlsplit(path).path)
    if not document:
        return False
    wanted = DOCUMENT_API + unquote(document.group(1))
    return any(unquote(urlsplit(url).path) == wanted for url in failed_urls)


def default_documents(lines: list) -> list:
    """화면 글 줄에서 설치 때 들어간 문서를 알아보고 알릴 문장으로 돌려준다."""
    found = ["문서의 채움 글이 그대로 보임(「[… 입력하세요.]」)"] if any(UNFILLED.match(line) for line in lines) else []
    found += ["소개 문서가 설치 때 들어간 그누보드7 소개 그대로"] if any(line in SAMPLE_ABOUT for line in lines) else []
    found += ["자주 묻는 질문 문서가 설치 때 들어간 예시 그대로"] if any(line in SAMPLE_FAQ for line in lines) else []
    return found
