"""살아 있는 그누보드7 사이트의 화면을 브라우저로 열어 깨진 곳을 찾는다.

`check_theme.py`는 템플릿 파일만 본다. 이 도구는 반영한 뒤의 실제 화면을 본다.
경로마다 세 폭(375, 768, 1440)으로 열어 다음을 검사한다.

    b-console   콘솔 오류와 스크립트 오류
    b-empty     화면이 비어 있음(레이아웃이 그려지지 않음)
    b-overflow  가로 넘침
    b-squeezed  좁은 칸에 갇혀 한두 글자씩 줄바꿈되는 글
    b-overlap   버튼·링크가 일반 흐름의 옆 요소와 겹침
    b-text-cover  단추나 링크가 제자리의 글을 덮음(카드에 띄운 담기 단추가 가격을 덮는 것). 홈은 세 폭 사이의 창 폭도 잰다(text_cover.py)
    b-long-text  글 제목·상품 이름·작성자 이름이 길어지면 화면이 어긋남(옆으로 밀림, 값이나 날짜가 사라짐, 이름이 옆 글을 덮음).
                 화면의 이름만 브라우저 안에서 긴 글로 바꿔 한 번 더 재고 바로 되돌린다(long_text.py)
    b-rawkey    번역 키 원문이 화면에 그대로 보임
    b-hidden    등장 연출을 단 요소가 화면에 들어와도 숨은 채 남음(한 화면씩 내리며 본다)
    b-reveal-once  등장 연출이 처음 한 번만 재생됨(스크롤을 올리거나 다시 내리면 움직임이 없다). 고치는 도구는 apply_motion.py --update
    b-edge      바탕색이 있는 큰 면 안의 글이 면의 왼쪽이나 오른쪽 끝에 붙음(안쪽 여백 없음)
    b-contrast  화면에 그려진 글자색과 바탕색의 대비가 4.5(큰 글자 3) 미만(그림 위 글자, 머리, 꼬리 밖의 nav 는 빼고 본다. 꼬리는 본다)
    b-empty-heading  읽을 것이 없는 제목(h1~h6). 크기가 0 이어도 화면 읽기 프로그램은 빈 제목으로 읽는다
    b-word-break     keep-all 이 걸린 낱말이 두 줄에 걸쳐 끊김(칸이 낱말보다 좁다. 「무료 / 배송」, 「38,00 / 0원」)
    b-korean-break   keep-all 이 안 걸린 한국어가 낱말 가운데서 끊김(「확인하 / 세요」. main.css 의 body 규칙이 없다)
    b-placeholder    입력칸이 안내 글보다 좁아 안내 글이 잘림(한 줄에 칸이 여럿인 검색 줄이 휴대폰에서 줄 때. 「검색어 입」)
    b-input-zoom     휴대폰 폭에서 글자가 16px 보다 작은 입력칸(아이폰이 누르는 순간 화면을 확대한다. 닫힌 서랍 안의 칸까지 본다. input_zoom.py)
    b-popup-offscreen  꼬리의 펼침 목록(통화·언어 선택 등)이 화면 밖으로 열림. 홈에서만 맨 아래로 내려 단추를 눌러 본다(footer_popups.py)
    b-popup-contrast   그 목록을 펼쳤을 때 새로 보이는 글자의 대비가 4.5 미만(밝은 화면과 어두운 화면). 짙은 꼬리에서 목록만 흰 바탕으로 남을 때
    b-image-contrast   히어로 그림 위 글자(작은 머리글·제목·설명)의 대비가 모자람. 글자를 지우고 찍은 그림으로 잰다
    b-hero-scroll      히어로 글 상자에 스크롤이 생기거나 글·단추가 배너 밖으로 잘림. 홈에서 창 폭을 320~1920 사이로 바꿔 가며 모든 장을
                       지금 문구와 가장 긴 문구로 잰다(hero_text_fit.py). 고치는 도구는 apply_hero.py
    b-hero-arrow       히어로의 넘김 화살표가 글에 닿음(간격 4px 미만). 위와 같은 폭·장·문구로 잰다
    b-logo             머리 로고가 바탕에 묻힘. 홈에서 배너의 장마다, 그리고 스크롤한 뒤에 밝은 화면과 어두운 화면으로 잰다
                       (header_logo.py). 배너 바탕에 맞춰 로고를 바꾸는 규칙은 apply_header.py 가 넣는다
    b-hero-align       전체 폭 배너의 왼쪽 정렬 글이 머리 로고와 다른 선에서 시작함(4px 초과). 배너의 위치 값 탓은 뺀 나머지다(hero_align.py)
    b-rail-drag        가로 상품 줄이 PC 폭(1024 이상)에서 마우스로 끌리지 않거나, 끌면 상품 화면이 열림. 넘칠 카드가 있는 줄을 직접 끌어 본다
                       (rail_drag.py). 고치는 도구는 apply_rail.py
    b-missing-page     없는 화면(404)이 열림. 서버는 200 으로 답하므로 그려진 화면과 문서 요청의 응답으로 본다. --tour 는 메뉴가 여는 화면까지 연다(menu_pages.py)

사이트 자료(오류에 세지 않고 따로 묶어 알린다 — 테마가 아니라 운영자가 관리 화면에서 고칠 것):
    b-default-content  설치 때의 기본값이 남음: 사이트 이름 「그누보드7」(탭 제목·화면 글. 「Powered by」 줄은 뺀다),
                       「[테스트]」 시험 상품, 공지 게시판의 설치 예시 글(「서비스 점검 안내」 등), 채우지 않은 문서(「[… 입력하세요.]」)와
                       설치 때의 소개·자주 묻는 질문 문서
    b-hero-position    배너에 저장된 글 가로 위치 값(1~20) 때문에 글이 로고보다 안쪽에서 시작함. 더 큰 값은 일부러 옮긴 것으로 본다
    b-logo-image       머리 로고 그림이 바탕에 묻히는데 바꿔 끼울 로고가 없음. 대개 템플릿 설정의 「다크 모드 로고」가 비어 있다

확인할 것(오류에 세지 않고 따로 묶어 알린다 — 사용자가 그렇게 정했으면 그대로 두고, 아니면 테마를 고친다):
    b-page-color       밝은 화면의 글이 흰색이 아닌 옅은 색 바탕에 놓임. 글자 수로 센다(page_color.py)

사용법:
    python tools/check_site.py <사이트 주소> [--path . --path boards --path login ...] [--json]
    python tools/check_site.py <사이트 주소> --tour --login --json > 결과.json     첫 결과를 파일로 남긴다
    python tools/check_site.py <사이트 주소> --login --failed-from 결과.json      고친 뒤 지적이 난 경로·폭만 다시 본다
    python tools/check_site.py <사이트 주소> --width 768                         폭을 골라 본다(여러 번 줄 수 있다)
    python tools/check_site.py <사이트 주소> --tour --workers 1                  화면을 하나씩 본다(기본은 브라우저 3개가 나눠 본다)
    python tools/check_site.py <사이트 주소> --tour --engine webkit              사파리 계열로 본다(firefox 도 있다. browser_engine.py)
    G7_EMAIL=<관리자> G7_PASSWORD=<비밀번호> python tools/check_site.py <사이트 주소> --tour --login

--tour 는 서브 화면을 스스로 찾아 둘러본다: 홈, 게시판 모음, 첫 게시판의 목록과 글 하나, 다른 게시판 셋의 목록, 통합검색, 로그인, 가입,
상품 목록과 상품 하나, 장바구니, 그리고 홈의 머리(펼치는 메뉴까지)·본문·꼬리가 여는 나머지 화면. --login 을 함께 주면 글쓰기와 마이페이지(내 정보와 수정, 비밀번호 변경, 주문과 첫 주문의 상세, 취소·교환, 마일리지, 쿠폰, 리뷰, 상품 문의, 배송지, 알림, 활동, 스크랩, 찜, 내 글)도 본다.
내 정보 수정은 로그인한 비밀번호로 확인을 지나 양식까지 본다. 저장하지 않는다.
로그인·가입 화면은 로그인한 채 열면 홈으로 돌아가므로 --login 이어도 손님으로 본다.
로그인한 계정의 장바구니에 상품이 있으면 「주문하기」를 눌러 주문서도 본다(임시 주문이 생기고 결제는 하지 않는다).
들어가지 못하면 「주문서: 보지 못함」으로 알린다.
로그인 정보는 환경 변수로만 받고 어디에도 저장하지 않는다.

경로는 앞의 빗금 없이 쓴다(홈은 `.`). Git Bash 가 빗금으로 시작하는 인자를 Windows 경로로 바꾸기 때문이다.
주소는 인자로만 받고 어디에도 저장하지 않는다.
종료 코드: 오류가 있으면 1, 없으면 0, 브라우저를 열 수 없으면 2. 사이트 자료 지적과 확인할 것만 있으면 0 이다.
--json 결과에는 그 지적도 들어가고, --failed-from 은 그 지적만 난 화면을 다시 열지 않는다(바탕색을 고쳤으면 --path 로 본다).
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
from dataclasses import asdict, dataclass

from browser_engine import DEFAULT_ENGINE, ENGINES, EngineMissing, open_browser, open_context
from footer_popups import footer_popups
from header_logo import header_logo
from hero_align import hero_align
from hero_text_fit import hero_text_fit
from input_zoom import MIN_INPUT_PX, input_zoom
from long_text import long_text
from menu_pages import DOCUMENT_NEEDLES, default_documents, is_missing_document, is_missing_screen, menu_links, menu_paths
from page_color import page_color
from rail_drag import rail_drag
from text_cover import text_cover

WIDTHS = (375, 768, 1440)
WORKERS = 3  # 화면을 동시에 여는 브라우저 수. 화면마다 안정화 대기가 길어 하나씩 보면 둘러보기가 9분 걸린다
VIEW_HEIGHT = 900
LOAD_TIMEOUT_MS = 30000
SETTLE_MS = 2500
# 화면에 들어온 요소의 숨음이 풀리기를 기다리는 가장 긴 시간. 풀리면 바로 다음 화면으로 넘어간다
MOTION_SETTLE_MS = 2000
REVEAL_ONCE_HINT = "등장 연출이 처음 한 번만 재생됨(스크롤을 올려도 다시 나오지 않음): apply_motion.py <템플릿> --update 로 스크립트를 갱신하고 빌드한다"
MIN_TEXT_LENGTH = 40
# 자동화 브라우저의 기본 표식(HeadlessChrome)으로 접속하면 그누보드7 이 검색 로봇용 정적 화면을 준다.
# 그 화면은 폭 분기가 없어 좁은 폭에서 데스크톱 배치가 찌그러져 보이고, 방문자가 보는 화면이 아니다.
# 그래서 일반 브라우저의 표식으로 접속한다.
BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
INSTALL_HINT ="설치하려면: pip install playwright && python -m playwright install chromium"
# 템플릿 lang 의 맨 위 묶음 이름 — 화면에 `home.clinic.title` 꼴이 보이면 번역 키가 풀리지 않은 것이다.
KEY_ROOTS = ("common", "user", "nav", "auth", "home", "board", "shop", "claim", "mypage", "search",
             "policy", "error", "upload", "footer", "userinfo", "settings", "member")

# 사이트 자료의 기본값 — 테마가 아니라 관리 화면에서 운영자가 바꿀 것이라, 오류로 세지 않고 따로 알린다(종료 코드에 들지 않는다).
# 사이트 이름: 그누보드7 설치본 config/settings/defaults.json 의 general.site_name. 꼬리의 「Powered by 그누보드7」 같은
# 플랫폼 표기에는 정당하게 나오므로 그 줄은 뺀다.
# 시험 상품: 결제 플러그인의 시험 상품 만들기 기능(관리 화면의 CBT 시험 상품)이 만드는 상품 이름의 머리말(ko·en).
# 예시 글: sirsoft-board 의 database/seeders/Sample/PostSampleSeeder.php 가 공지 게시판(notice)에 넣는 글 제목 열 개.
SITE_DATA_KEYS = frozenset({"b-default-content", "b-logo-image", "b-hero-position"})
# 테마의 일이지만 사용자가 일부러 정했을 수 있어 오류로 세지 않는 지적
ADVICE_KEYS = frozenset({"b-page-color"})
DEFAULT_SITE_NAME = "그누보드7"
PLATFORM_CREDIT = re.compile(r"powered\s+by", re.I)
TEST_PRODUCT_MARKS = ("[테스트]", "[Test]")
SAMPLE_POST_TITLES = (
    "서비스 점검 안내", "이용약관 개정 공지", "신규 기능 출시 안내", "회원 등급 제도 안내", "커뮤니티 가이드라인",
    "보안 업데이트 완료", "연말 이벤트 안내", "앱 업데이트 안내", "서버 이전 공지", "개인정보 처리방침 변경 안내",
)
SITE_TEXT_NEEDLES = (DEFAULT_SITE_NAME, *TEST_PRODUCT_MARKS, *SAMPLE_POST_TITLES, *DOCUMENT_NEEDLES)
SITE_LINE_LIMIT = 40
LOGO_IMAGE_HINT = (
    "머리 로고 그림이 바탕에 묻히는 자리가 있음: 어두운 배너 위와 어두운 화면에는 템플릿 설정 「브랜딩」의 「다크 모드 로고」(밝은 색 그림)를, "
    "밝은 바탕에는 환경설정의 사이트 로고(짙은 색 그림)를 등록한다"
)

SURVEY_JS = """([keyRoots, needles = [], most = 6]) => {
  const style = document.createElement('style');
  style.textContent = '* { transition: none !important; animation: none !important; }'
    + ' .g7-reveal, .g7-reveal-group > * { opacity: 1 !important; transform: none !important; }';
  document.head.appendChild(style);
  const shown = (el, min) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width >= min && r.height >= min && s.display !== 'none' && s.visibility !== 'hidden'; };
  const squeezed = [...document.querySelectorAll('p, li, h1, h2, h3, h4, dd, dt, td, th, figcaption, blockquote')].filter((el) => {
    const text = (el.innerText || '').trim(); if (text.length < 12 || !shown(el, 1)) return false;
    const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    const size = parseFloat(s.fontSize) || 16; const line = parseFloat(s.lineHeight) || size * 1.5;
    return r.width / size < 6 && r.height / line >= 5;
  }).map((el) => (el.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 24));
  const inSlider = (el) => !!el.closest('.swiper, .hs-slider');
  const flowUpTo = (el, stop) => { for (let n = el; n && n !== stop; n = n.parentElement) {
    const p = getComputedStyle(n).position; if (p === 'absolute' || p === 'fixed' || p === 'sticky') return false; } return true; };
  const common = (a, b) => { for (let n = a.parentElement; n; n = n.parentElement) if (n.contains(b)) return n; return null; };
  const painted = (el) => { const m = getComputedStyle(el).backgroundColor.match(/[\\d.]+/g);
    return !!m && !(m.length >= 4 && parseFloat(m[3]) <= 0.05); };
  const name = (el) => ((el.innerText || el.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ').slice(0, 14)
    || el.className.toString().split(' ')[0] || el.tagName.toLowerCase());
  // 가리는 상자(overflow)가 있으면 그 안에 보이는 부분만 — 옆으로 넘기는 칸의 다음 장은 자리만 옆 글과 겹치고 보이지 않는다
  // 견줄 상대까지 품은 상자로는 자르지 않는다. 그 안에서 스크롤하면 둘이 함께 보이므로 겹침은 그대로 겹침이다
  const visibleRect = (el, other = null) => { let { left, right, top, bottom } = el.getBoundingClientRect();
    for (let n = el.parentElement; n && n !== document.body && n !== document.documentElement && !(other && n.contains(other)); n = n.parentElement) {
      const s = getComputedStyle(n); if (s.overflowX === 'visible' && s.overflowY === 'visible') continue; const box = n.getBoundingClientRect();
      if (s.overflowX !== 'visible') { left = Math.max(left, box.left); right = Math.min(right, box.right); }
      if (s.overflowY !== 'visible') { top = Math.max(top, box.top); bottom = Math.min(bottom, box.bottom); } }
    return { left, right, top, bottom }; };
  const controls = [...document.querySelectorAll('button, a[href]')].filter((el) => shown(el, 8) && !inSlider(el)).slice(0, 300);
  const blocks = [...document.querySelectorAll('body *')].filter((el) => shown(el, 8) && painted(el) && !inSlider(el))
    .map((el) => [el, el.getBoundingClientRect()]);
  const overlaps = [];
  const collide = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) >= 8 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) >= 8;
  for (const control of controls) {
    const c = control.getBoundingClientRect();
    for (const [el, r] of blocks) {
      if (el === control || el.contains(control) || control.contains(el)) continue;
      if (!collide(c, r) || !collide(visibleRect(control, el), visibleRect(el, control))) continue;
      const root = common(control, el);
      if (!root || !flowUpTo(control, root) || !flowUpTo(el, root)) continue;
      overlaps.push(name(control) + ' ↔ ' + (el.className.toString().split(' ')[0] || el.tagName.toLowerCase()));
      break;
    }
  }
  // 어떤 색 표기(oklch 등)든 화면에 칠해 RGB 로 읽는다 — 계산된 색은 표기 그대로 나와 숫자만 떼어 읽으면 틀린다
  const paintCanvas = document.createElement('canvas'); paintCanvas.width = 1; paintCanvas.height = 1;
  const paint = paintCanvas.getContext('2d', { willReadFrequently: true });
  const rgb = (value) => { paint.clearRect(0, 0, 1, 1); paint.fillStyle = '#000'; paint.fillStyle = value; paint.fillRect(0, 0, 1, 1);
    return [...paint.getImageData(0, 0, 1, 1).data.slice(0, 3)]; };
  const alpha = (value) => { paint.clearRect(0, 0, 1, 1); paint.fillStyle = 'rgba(0,0,0,0)'; paint.fillStyle = value; paint.fillRect(0, 0, 1, 1);
    return paint.getImageData(0, 0, 1, 1).data[3] / 255; };
  const pageRgb = rgb(getComputedStyle(document.body).backgroundColor);
  const nearPage = (el) => { const c = rgb(getComputedStyle(el).backgroundColor);
    return c.length === 3 && pageRgb.length === 3 && c.reduce((sum, v, i) => sum + Math.abs(v - pageRgb[i]), 0) < 30; };
  const chrome = (el) => !!el.closest('header, footer, nav, .g7-site-header, [role="dialog"]');
  // 대비는 꼬리도 잰다(단색 바탕이라 잴 수 있고, 짙은 꼬리 위 통화·언어 단추가 묻혀도 통과하던 것). 머리는 히어로 그림 위라,
  // 꼬리 밖의 nav 는 메가 메뉴 판·서랍이라 뺀다
  const contrastSkip = (el) => !!el.closest('header, .g7-site-header, [role="dialog"]') || (!!el.closest('nav') && !el.closest('footer'));
  const leaves = (box) => [...box.querySelectorAll('p, h1, h2, h3, h4, li, dd, dt, span')]
    .filter((t) => t.children.length === 0 && (t.textContent || '').trim().length > 1 && shown(t, 1));
  // 전폭 색 띠(.g7-band)는 그림자로 화면 끝까지 칠한다. 그림자가 없으면(색 변수를 안 정함) 그냥 색 면이라 그대로 본다
  const isBand = (el) => el.matches('.g7-band') && getComputedStyle(el).boxShadow !== 'none';
  // 상자가 아니라 글자가 놓인 자리를 잰다 — 안쪽 여백이 있는 이름표(그림 왼쪽 아래의 낱말표)는 상자만 끝에 닿고 글은 떨어져 있다.
  // 말줄임이나 옆으로 미는 칸에 가려진 글자는 보이지 않으므로 가리는 상자까지만 재고, 통째로 가려진 글은 재지 않는다
  const letters = (el, card) => { const range = document.createRange(); range.selectNodeContents(el); let { left, right } = range.getBoundingClientRect();
    for (let n = el; n && n !== card.parentElement; n = n.parentElement) if (getComputedStyle(n).overflowX !== 'visible') {
      const box = n.getBoundingClientRect(); left = Math.max(left, box.left); right = Math.min(right, box.right); }
    return { left, right }; };
  const edges = blocks.filter(([el, r]) => r.width >= 320 && r.width < window.innerWidth - 2 && r.height >= 120 && !chrome(el) && !isBand(el)
      && !nearPage(el) && !el.querySelector('.hs-slider, .swiper'))
    .filter(([el]) => { const seen = visibleRect(el); return seen.right > seen.left; })
    .filter(([el, r]) => { const inner = leaves(el).map((t) => letters(t, el)).filter((t) => t.right > t.left); if (!inner.length) return false;
      const left = Math.min(...inner.map((t) => t.left)) - r.left; const right = r.right - Math.max(...inner.map((t) => t.right));
      return left < 4 || right < 4; })
    .map(([el]) => el.className.toString().split(' ')[0] || el.tagName.toLowerCase());
  const channel = (v) => { const x = v / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); };
  const luminance = (c) => 0.2126 * channel(c[0]) + 0.7152 * channel(c[1]) + 0.0722 * channel(c[2]);
  // 반투명한 바탕은 불투명한 면까지 거슬러 올라가 아래부터 겹쳐 칠한 색으로 본다. 그림이 깔린 면과,
  // 사진 위에 띄웠을 수 있는 반투명한 이름표(품절 등)는 바탕을 알 수 없어 재지 않는다
  const backdrop = (el) => { const layers = []; for (let n = el; n; n = n.parentElement) { const s = getComputedStyle(n);
      if (s.backgroundImage !== 'none') return null; const a = alpha(s.backgroundColor); layers.unshift(s.backgroundColor); if (a === 1) break;
      if (a > 0.05 && /absolute|fixed/.test(s.position)) return null; }
    paint.clearRect(0, 0, 1, 1); for (const value of ['#fff', ...layers]) { paint.fillStyle = value; paint.fillRect(0, 0, 1, 1); }
    return [...paint.getImageData(0, 0, 1, 1).data.slice(0, 3)]; };
  const faint = [...document.querySelectorAll('p, h1, h2, h3, h4, li, dd, dt, td, th, label, span, a')]
    .filter((t) => t.children.length === 0 && (t.textContent || '').trim().length > 1 && shown(t, 1) && !contrastSkip(t) && !inSlider(t)
      && !t.closest('[aria-hidden="true"], [disabled], .sr-only'))
    .map((t) => { const s = getComputedStyle(t); const fg = rgb(s.color); const bg = backdrop(t);
      if (!bg || alpha(s.color) < 1 || parseFloat(s.opacity) < 1) return null;
      const [hi, lo] = [luminance(fg), luminance(bg)].sort((a, b) => b - a); const ratio = (hi + 0.05) / (lo + 0.05);
      const size = parseFloat(s.fontSize); const large = size >= 24 || (size >= 18.66 && parseInt(s.fontWeight, 10) >= 700);
      return ratio < (large ? 3 : 4.5) ? (t.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 16) + ' ' + ratio.toFixed(2) : null; })
    .filter(Boolean);
  // 읽을 것이 없는 제목 — 크기가 0 이어도 화면 읽기 프로그램은 「빈 제목」으로 읽는다(display:none·aria-hidden 은 뺀다)
  const emptyHeadings = [...document.querySelectorAll('h1, h2, h3, h4, h5, h6, [role="heading"]')]
    .filter((h) => { const s = getComputedStyle(h);
      return s.display !== 'none' && s.visibility !== 'hidden' && !h.closest('[aria-hidden="true"], [hidden]')
        && !(h.textContent || '').trim() && !(h.getAttribute('aria-label') || '').trim()
        && ![...h.querySelectorAll('img[alt]')].some((img) => img.alt.trim()); })
    .map((h) => { const near = h.closest('section, [aria-roledescription], [data-testid], [id]');
      return h.tagName.toLowerCase() + ' · ' + ((near && (near.getAttribute('aria-roledescription') || near.getAttribute('data-testid')
        || (/^_r_|^:r/.test(near.id) ? '' : near.id))) || (h.parentElement?.className.toString().split(' ')[0] ?? '')); });
  // 낱말 하나가 두 줄로 끊긴 곳 — 한국어는 keep-all 이라도 칸이 낱말보다 좁으면 글자 사이에서 꺾인다(「무료 / 배송」).
  // 글 조각마다 낱말(공백으로 나눈 2~20자, 주소·경로 모양은 뺀다)의 글자 상자가 두 줄 이상에 걸치는지 잰다
  // keep-all 이 걸린 글이 끊겼으면 칸이 좁은 것(b-word-break), 안 걸린 글이면 한국어 줄바꿈 규칙이 없는 것(b-korean-break)
  const brokenWords = [];
  const looseWords = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const range = document.createRange();
  const boxesOf = (node, start, end) => { range.setStart(node, start); range.setEnd(node, end);
    return [...range.getClientRects()].filter((r) => r.width > 0); };
  // 여는 괄호 앞과 닫는 괄호 뒤는 칸이 넉넉해도 브라우저가 줄을 바꾸는 자리라 세지 않는다(「결제 금액 / (166,000원)을」)
  const splitsInWord = (node, start, word) => {
    if (new Set(boxesOf(node, start, start + word.length).map((r) => Math.round(r.top))).size < 2) return false;
    let before = null;
    for (let i = 0; i < word.length; i += 1) {
      const box = boxesOf(node, start + i, start + i + 1)[0];
      if (!box) continue;
      const top = Math.round(box.top);
      if (before !== null && top !== before && !/[(\\[{「『《〈（［｛【〔]/.test(word[i]) && !/[)\\]}」』》〉）］｝】〕]/.test(word[i - 1])) return true;
      before = top;
    }
    return false;
  };
  for (let node = walker.nextNode(); node && brokenWords.length + looseWords.length < most * 2; node = walker.nextNode()) {
    const host = node.parentElement;
    if (!host || !shown(host, 1) || chrome(host) || inSlider(host) || host.closest('[aria-hidden="true"], .sr-only, script, style, textarea')) continue;
    const value = node.nodeValue || '';
    for (const match of value.matchAll(/\\S+/g)) {
      const word = match[0];
      if (word.length < 2 || word.length > 20 || /[\\/@:_-]/.test(word)) continue;
      // 중국어·일본어는 띄어쓰기가 없어 문장이 한 낱말로 잡힌다. 글자 사이에서 줄이 바뀌는 것이 정상이다(「壽福康寧」 같은 한자 제목은 한국어로 본다)
      const isChineseOrJapanese = /[\\u3040-\\u30ff]/.test(word) || (/[\\u3400-\\u9fff]/.test(word) && (/[。、，]/.test(word) || host.closest('[lang^="zh"], [lang^="ja"]')));
      if (isChineseOrJapanese && !/[가-힣]/.test(word)) continue;
      if (splitsInWord(node, match.index, word)) {
        const box = host.closest('[data-testid], [id]');
        const where = word + ' (' + ((box && (box.getAttribute('data-testid') || box.id)) || host.tagName.toLowerCase()) + ')';
        (getComputedStyle(host).wordBreak === 'keep-all' ? brokenWords : looseWords).push(where);
        break;
      }
    }
  }
  // 안내 글이 잘린 입력칸 — 값이 비어 안내 글이 보이는 칸마다 안내 글을 그 글꼴로 그린 폭과 칸 안쪽 폭(테두리와 여백 뺀)을 잰다.
  // clientWidth 는 쓰지 않는다 — 새 브라우저는 입력칸의 안쪽 여백을 이미 뺀 값을 주고, 예전 브라우저는 넣은 값을 준다.
  // 한 줄에 여러 칸이 들어간 검색 줄이 휴대폰에서 줄면 「검색어 입」처럼 잘리는데, 글 조각이 아니라 다른 검사는 못 본다
  const clippedPlaceholders = [...document.querySelectorAll('input[placeholder]')]
    .filter((el) => !el.value && !/^(checkbox|radio|hidden|file|range|color|submit|button|image)$/.test(el.type) && shown(el, 8))
    .map((el) => { const s = getComputedStyle(el, '::placeholder'); const box = getComputedStyle(el);
      paint.font = s.font || box.font;
      const need = paint.measureText(el.placeholder.trim()).width;
      const room = el.offsetWidth - [box.borderLeftWidth, box.borderRightWidth, box.paddingLeft, box.paddingRight].reduce((sum, side) => sum + parseFloat(side), 0);
      if (need <= room + 1) return null;
      const near = el.closest('[id]');
      return el.placeholder.trim().slice(0, 16) + ' · ' + Math.round(need) + '/' + Math.round(room) + 'px ('
        + ((el.id || (near && near.id)) || el.className.toString().split(' ')[0] || 'input') + ')'; })
    .filter(Boolean);
  const text = document.body.innerText || '';
  const keyPattern = new RegExp('(?:\\\\$t:[\\\\w.-]+|\\\\b(?:' + keyRoots.join('|') + ')\\\\.[a-z0-9_]+(?:\\\\.[a-z0-9_]+)*\\\\b)', 'g');
  // 사이트 자료의 기본값(사이트 이름, 시험 상품, 설치 예시 글)이 든 화면 글 — 줄·표 칸마다 나눠 짧은 것만. 판정은 파이썬이 한다
  const siteLines = [...new Set(text.split(/[\\n\\t]+/).map((l) => l.trim().replace(/\\s+/g, ' '))
    .filter((l) => l && l.length <= 80 && needles.some((n) => l.includes(n))))].slice(0, 12);
  style.remove();
  return { scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth,
    textLength: text.replace(/\\s+/g, '').length, squeezed: [...new Set(squeezed)], overlaps: [...new Set(overlaps)],
    rawKeys: [...new Set(text.match(keyPattern) || [])].slice(0, 10), edges: [...new Set(edges)].slice(0, most),
    faint: [...new Set(faint)].slice(0, 6), emptyHeadings: [...new Set(emptyHeadings)].slice(0, 6),
    brokenWords: [...new Set(brokenWords)].slice(0, most), looseWords: [...new Set(looseWords)].slice(0, 6),
    clippedPlaceholders: [...new Set(clippedPlaceholders)].slice(0, 6), siteTexts: { title: document.title, lines: siteLines } };
}"""


# 등장 연출 확인 — 한 화면씩 내리며 보이는 자리에 숨은 채 남은 요소(stuck)를 찾고, 맨 아래에서 이미 지나온 요소가 모두 등장한 채로
# 남아 있으면 한 번만 재생하는 옛 스크립트로 본다(once). 떠오르는 시간은 없애고 본다 — 숨음이 풀리는지만 보면 된다.
# 화면 끝에 살짝 걸친 요소는 아직 등장하지 않은 것이 맞으므로 빼되, 문서의 맨 위와 맨 아래에서는 끝까지 본다.
MOTION_JS = """async (settleMs) => {
  const EDGE = 100, STEP_WAIT_MS = 150, MAX_STEPS = 60;
  const root = document.documentElement;
  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const targets = () => [...document.querySelectorAll('.g7-reveal, .g7-reveal-group > *')];
  if (targets().length === 0) return { stuck: [], once: false };
  root.style.setProperty('--g7-motion-reveal', '1ms');
  root.style.setProperty('--g7-motion-step', '0ms');
  const hiddenOnScreen = () => {
    const top = window.scrollY <= 0 ? 0 : EDGE;
    const bottom = window.scrollY + window.innerHeight >= root.scrollHeight - 1 ? window.innerHeight : window.innerHeight - EDGE;
    return targets().filter((el) => { const s = getComputedStyle(el); const r = el.getBoundingClientRect();
      return s.display !== 'none' && parseFloat(s.opacity) < 0.99 && r.height > 0 && r.bottom > top && r.top < bottom; });
  };
  const nameOf = (el) => (el.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 20) || el.className.toString().split(' ')[0] || el.tagName.toLowerCase();
  const stuck = new Set();
  for (let step = 0, y = 0; step < MAX_STEPS; step += 1, y += window.innerHeight - EDGE * 2) {
    window.scrollTo({ top: y, behavior: 'instant' });
    await wait(STEP_WAIT_MS);
    for (let waited = 0; hiddenOnScreen().length > 0 && waited < settleMs; waited += STEP_WAIT_MS) await wait(STEP_WAIT_MS);
    hiddenOnScreen().forEach((el) => stuck.add(nameOf(el)));
    if (y + window.innerHeight >= root.scrollHeight) break;
  }
  const passed = targets().filter((el) => { const r = el.getBoundingClientRect(); return r.height > 0 && r.bottom < -EDGE; });
  const once = root.hasAttribute('data-reveal-ready') && passed.length > 0 && passed.every((el) => parseFloat(getComputedStyle(el).opacity) > 0);
  root.style.removeProperty('--g7-motion-reveal');
  root.style.removeProperty('--g7-motion-step');
  window.scrollTo({ top: 0, behavior: 'instant' });
  await wait(300);
  return { stuck: [...stuck].slice(0, 5), once };
}"""


# 구역 링크 — 홈의 본문에서 같은 화면의 구역(#id, /#id)으로 가는 링크 하나를 눌러, 정해 둔 시간 안에 그 구역이 화면 위쪽에
# 오는지 본다. 코어 라우터는 해시로 내려가지 않아 머리의 해시 감시가 맡는데, 그 감시가 폭에 따라 빠지면 링크가 아무 일도
# 하지 않는다(메가 메뉴 안에 두었을 때 휴대폰 폭에서 그랬다). 머리·꼬리·서랍 안의 링크는 빼고, 화면 아래에 있는 구역만 고른다.
HASH_LINK_JS = """async ({ waitMs, reachRatio }) => {
  const REST_MS = 600;
  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const shown = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const idOf = (a) => { const m = (a.getAttribute('href') || '').match(/^\\/?#([^#\\s]+)$/); return m ? decodeURIComponent(m[1]) : null; };
  const target = (id) => document.getElementById(id);
  window.scrollTo({ top: 0, behavior: 'instant' });
  await wait(200);
  const link = [...document.querySelectorAll('a[href]')].find((a) => {
    const id = idOf(a);
    if (!id || !shown(a) || a.closest('header, footer, nav, dialog, .g7-site-header')) return false;
    const t = target(id);
    return t && shown(t) && t.getBoundingClientRect().top > window.innerHeight;
  });
  if (!link) return [];
  const id = idOf(link);
  link.click();
  const reach = window.innerHeight * reachRatio;
  const started = Date.now();
  let top = NaN;
  while (Date.now() - started < waitMs) {
    await wait(250);
    top = target(id) ? target(id).getBoundingClientRect().top : NaN;
    if (top >= -4 && top <= reach) break;
  }
  const label = (link.innerText.trim() || link.textContent.trim() || link.getAttribute('aria-label') || '').replace(/\\s+/g, ' ').slice(0, 14);
  // 해시 감시는 구역에 두 번 연속 머물 때까지 되풀이해 내린다. 스크롤이 멎은 뒤에 올려야 뒤의 검사가 맨 위를 잰다
  const watched = Date.now();
  for (let still = 0, before = NaN; still < REST_MS && Date.now() - watched < waitMs;) {
    await wait(100);
    still = window.scrollY === before ? still + 100 : 0;
    before = window.scrollY;
  }
  history.replaceState(history.state, '', location.pathname + location.search);
  window.scrollTo({ top: 0, behavior: 'instant' });
  if (top >= -4 && top <= reach) return [];
  return [label + ' → #' + id + ' · ' + Math.round(waitMs / 1000) + '초 뒤 구역 위쪽이 ' + Math.round(top) + 'px'];
}"""
HASH_WAIT_MS = 6000
HASH_REACH_RATIO = 0.35

# 히어로 그림 위 글자의 대비 — SURVEY_JS 의 대비 검사는 바탕이 그림인 글자를 뺀다(색을 읽을 수 없다). 테마마다 히어로 그림을
# 새로 만드니 글자 자리에 밝은 도형이 오면 안 읽힌다(휴대폰에서는 글자가 그림 높이의 40%쯤부터 아래를 덮는다).
# 글자의 줄 상자와 글자색을 읽고 글자만 투명하게 한 뒤 화면을 찍어, 그 그림을 캔버스에 올려 줄 상자 안 픽셀마다 대비를 잰다.
# 줄 상자 면적 가운데 가장 나쁜 10% 의 대비가 기준에 못 미치면 알린다. 그늘(overlay)은 그림과 함께 찍혀 반영된다.
HERO_TEXT = (("hs-slider__eyebrow", "작은 머리글"), ("hs-slider__title", "제목"), ("hs-slider__description", "설명"))
HERO_PREPARE_JS = """(parts) => {
  document.querySelectorAll('.swiper').forEach((s) => s.swiper && s.swiper.autoplay && s.swiper.autoplay.stop());
  window.scrollTo({ top: 0, behavior: 'instant' });
  const canvas = document.createElement('canvas'); canvas.width = 1; canvas.height = 1;
  const paint = canvas.getContext('2d', { willReadFrequently: true });
  const rgb = (value) => { paint.clearRect(0, 0, 1, 1); paint.fillStyle = '#000'; paint.fillStyle = value; paint.fillRect(0, 0, 1, 1);
    return [...paint.getImageData(0, 0, 1, 1).data.slice(0, 3)]; };
  const targets = [];
  for (const [cls, label] of parts) {
    for (const el of document.querySelectorAll('.' + cls)) {
      const box = el.getBoundingClientRect(); const s = getComputedStyle(el);
      if (box.width < 2 || box.height < 2 || box.top < 0 || box.bottom > window.innerHeight || box.left < 0 || box.right > window.innerWidth
        || s.visibility === 'hidden' || s.display === 'none' || !(el.textContent || '').trim()) continue;
      const range = document.createRange(); range.selectNodeContents(el);
      const rects = [...range.getClientRects()].filter((r) => r.width > 2 && r.height > 2)
        .map((r) => [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]);
      const size = parseFloat(s.fontSize);
      targets.push({ label, rects, color: rgb(s.color), large: size >= 24 || (size >= 18.66 && parseInt(s.fontWeight, 10) >= 700) });
    }
  }
  if (targets.length) {
    const style = document.createElement('style'); style.id = 'g7-check-hero-text';
    style.textContent = parts.map(([cls]) => '.' + cls).join(', ') + ' { color: transparent !important; text-shadow: none !important; }';
    document.head.appendChild(style);
  }
  return targets;
}"""
# 히어로가 여러 장이면 장마다 넘겨 잰다 — 처음 보이는 장만 재면 둘째 장부터의 그림 위 글자를 못 본다.
# 슬라이더(Swiper)의 몸체가 .hs-slider__track 이다. 넘긴 뒤 글자가 들어오는 연출(약 0.8초)이 끝나기를 기다린다
HERO_SLIDES_JS = "() => { const s = document.querySelector('.hs-slider__track')?.swiper; return s ? s.slides.length : 1; }"
HERO_GOTO_JS = """(index) => { const s = document.querySelector('.hs-slider__track')?.swiper; if (!s) return;
  if (s.autoplay) s.autoplay.stop(); if (s.params.loop) s.slideToLoop(index, 0); else s.slideTo(index, 0); }"""
HERO_SLIDE_SETTLE_MS = 1200
# 글이 길어지면 사진 위로 올라가는 일은 가장 좁은 휴대폰에서 먼저 난다
NARROW_PHONE_PX = 320
PHONE_LIMIT_PX = 768
NARROW_SETTLE_MS = 500
HERO_CONTRAST_HINT = (
    "글자 자리의 가장 나쁜 10% 대비. 배너는 사이트의 자료라 테마를 바꿔도 그대로다. 켜진 배너가 이 테마의 것인지 "
    "tools/hero_banner.py --list 로 먼저 보고, 맞으면 tools/apply_hero.py 를 돌리거나 그림의 사진 칸과 글 자리를 맞춘다"
)
HERO_MEASURE_JS = """async ({ png, targets }) => {
  document.getElementById('g7-check-hero-text')?.remove();
  const image = new Image(); image.src = 'data:image/png;base64,' + png; await image.decode();
  const canvas = document.createElement('canvas'); canvas.width = image.width; canvas.height = image.height;
  const context = canvas.getContext('2d', { willReadFrequently: true }); context.drawImage(image, 0, 0);
  const channel = (v) => { const x = v / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); };
  const luminance = (c) => 0.2126 * channel(c[0]) + 0.7152 * channel(c[1]) + 0.0722 * channel(c[2]);
  const out = [];
  for (const target of targets) {
    const fg = luminance(target.color); const ratios = [];
    for (const [x, y, w, h] of target.rects) {
      const data = context.getImageData(x, y, Math.max(1, w), Math.max(1, h)).data;
      for (let i = 0; i < data.length; i += 4 * 3) {
        const bg = luminance([data[i], data[i + 1], data[i + 2]]); const [hi, lo] = [fg, bg].sort((a, b) => b - a);
        ratios.push((hi + 0.05) / (lo + 0.05));
      }
    }
    if (!ratios.length) continue;
    ratios.sort((a, b) => a - b);
    const worst = ratios[Math.floor(ratios.length * 0.1)]; const need = target.large ? 3 : 4.5;
    if (worst < need) out.push(target.label + ' · ' + worst.toFixed(2) + '(기준 ' + need + ')');
  }
  return [...new Set(out)];
}"""


# 둘러보기(--tour) — 늘 보는 화면, 로그인했을 때만 보는 화면, 화면에서 찾는 링크의 모양
TOUR_PUBLIC = ("/", "/boards", "/search?q=test", "/login", "/register")
GUEST_PATHS = ("/login", "/register")  # 로그인한 둘러보기에서도 손님으로 본다(로그인한 채면 홈으로 돌아간다)
TOUR_MEMBER = (
    "/mypage/profile", "/mypage/profile/edit", "/mypage/change-password", "/mypage/orders", "/mypage/claims", "/mypage/mileage", "/mypage/coupons", "/mypage/reviews",
    "/mypage/inquiries", "/mypage/addresses", "/mypage/notifications", "/mypage/activity", "/mypage/scrap", "/mypage/wishlist", "/mypage/board",
)
ORDER_LIST = "/mypage/orders"
ORDER_PATH = re.compile(rf"^{ORDER_LIST}/[^/?#]+$")
ORDER_NUMBER = re.compile(rf"({ORDER_LIST}/)[^/?#\s,:()]+")
# 내 정보 수정은 비밀번호를 확인해야 양식이 나온다. 확인만 하고 저장하지 않는다
PASSWORD_GATE = "#verifyPasswordForm"
GATE_TIMEOUT_MS = 10000
GATE_CLOSED = "비밀번호 확인을 지나지 못해 그 뒤의 화면을 보지 못했습니다"
SHOP_BASE = "/shop"
DOCUMENT_BASE = "/page/"
BOARD_LIST_PATH = re.compile(r"^/board/[^/?#]+$")
# 둘러볼 게시판 목록의 수 — 첫 게시판은 목록·글·글쓰기를, 나머지는 목록만. 게시판마다 유형(일반·갤러리·웹진)이 달라
# 첫 게시판 하나만 보면 쇼핑몰이 아닌 사이트의 핵심 게시판(시공 사례 같은 갤러리형)이 빠진다
BOARD_LIST_LIMIT = 4
PRODUCT_PATH = re.compile(r"^(?:/[^/?#]+)*/products/[^/?#]+$")
SIGN_IN_TIMEOUT_MS = 15000
ORDER_BUTTON = "#cart_order_button"  # 장바구니 요약 칸의 「주문하기」(레이아웃의 data-ref)
CHECKOUT_TIMEOUT_MS = 15000
CHECKOUT_UNSEEN = "주문서: 보지 못함(장바구니가 비었거나 「주문하기」가 막혀 있다. 그 계정으로 상품을 하나 담고 다시 돌린다)"
RATE_LIMIT_SIGN = "status of 429"
# 크기를 재는 부품이 한 박자 늦게 답했다는 알림. 보이는 것은 달라지지 않는데 사파리 계열은 화면마다 낸다
RESIZE_LOOP_SIGN = "ResizeObserver loop"
MISSING_REQUEST_SIGN = "status of 404"
MISSING_PAGE_HINT = "없는 화면(404)이 열림: 이 주소로 가는 메뉴·링크를 빼거나, 그 게시판·문서를 만든다"
QUERY_LINK_LIMIT = 8
LINKS_JS = """(withQuery) => [...new Set([...document.querySelectorAll('a[href]')]
  .map((a) => { try { const u = new URL(a.href, location.href);
    return u.origin === location.origin ? u.pathname + (withQuery ? u.search : '') : ''; } catch (e) { return ''; } })
  .filter(Boolean))]"""


# 이름을 긴 글로 바꾸기 전과 뒤를 견줄 때는 목록을 자르지 않는다. 잘리면 원래 있던 문제가 새 문제로 보인다
SURVEY_ARGS = [list(KEY_ROOTS), [], 1000]
PAGE_COLOR_HINT = "밝은 화면의 글이 흰색이 아닌 바탕 {color} 에 놓여 있음(사용자가 바탕색을 직접 정하지 않았으면 #ffffff 로 두고, 색은 띠와 강조색으로 낸다)"
LONG_TEXT_HINT = "격자 칸은 minmax(0, 1fr), flex 자식은 min-w-0 으로 줄어들게 하고, 이름은 줄을 바꾸거나 line-clamp·truncate 로 줄인다"


@dataclass(frozen=True)
class Finding:
    key: str
    path: str
    width: int
    message: str


def judge_console(path: str, width: int, errors: list) -> list:
    return [Finding("b-console", path, width, f"콘솔 오류: {text[:160]}") for text in errors]


def judge_page(path: str, width: int, survey: dict, console_errors: list) -> list:
    """한 화면·한 폭의 조사 결과를 지적 목록으로 바꾼다(브라우저 없이 시험할 수 있게 순수 함수로 둔다)."""
    if survey.get("missing"):
        # 없는 화면이 낸 404 요청 오류는 같은 일이라 따로 세지 않는다
        others = [text for text in console_errors if MISSING_REQUEST_SIGN not in text]
        return [*judge_console(path, width, others), Finding("b-missing-page", path, width, MISSING_PAGE_HINT)]
    found = judge_console(path, width, console_errors)
    if survey.get("textLength", 0) < MIN_TEXT_LENGTH:
        return [*found, Finding("b-empty", path, width, f"화면이 비어 있습니다(글자 {survey.get('textLength', 0)}자)")]
    if survey.get("scrollWidth", 0) > survey.get("innerWidth", 0):
        found.append(
            Finding("b-overflow", path, width, f"가로 넘침: scrollWidth {survey['scrollWidth']} > innerWidth {survey['innerWidth']}")
        )
    found.extend(Finding("b-squeezed", path, width, f"좁은 칸에 찌그러진 글: {text}") for text in survey.get("squeezed", []))
    found.extend(Finding("b-overlap", path, width, f"버튼·링크가 옆 요소와 겹침: {text}") for text in survey.get("overlaps", []))
    found.extend(
        Finding("b-text-cover", path, width, f"단추가 글을 덮어 읽을 수 없음(글 아래나 옆으로 옮긴다): {text}") for text in survey.get("coveredTexts", [])
    )
    found.extend(
        Finding("b-long-text", path, width, f"이름이 길어지면 화면이 어긋남({LONG_TEXT_HINT}): {text}") for text in survey.get("longTexts", [])
    )
    found.extend(Finding("b-rawkey", path, width, f"번역 키 원문이 보임: {text}") for text in survey.get("rawKeys", []))
    found.extend(
        Finding("b-hidden", path, width, f"화면에 들어와도 등장하지 않고 숨어 있음: {text}") for text in survey.get("stuckHidden", [])
    )
    if survey.get("revealOnce"):
        found.append(Finding("b-reveal-once", path, width, REVEAL_ONCE_HINT))
    found.extend(
        Finding("b-edge", path, width, f"색 면 안의 글이 면 가장자리에 붙어 있음(안쪽 여백 없음): {text}") for text in survey.get("edges", [])
    )
    found.extend(
        Finding("b-contrast", path, width, f"글자와 바탕의 대비가 모자람(기준 4.5, 큰 글자 3): {text}") for text in survey.get("faint", [])
    )
    found.extend(
        Finding("b-empty-heading", path, width, f"읽을 것이 없는 제목(화면 읽기 프로그램이 빈 제목으로 읽음): {text}")
        for text in survey.get("emptyHeadings", [])
    )
    found.extend(
        Finding("b-word-break", path, width, f"낱말 하나가 두 줄로 끊김(칸이 낱말보다 좁음): {text}") for text in survey.get("brokenWords", [])
    )
    found.extend(
        Finding("b-korean-break", path, width, f"한국어가 낱말 가운데서 끊김(keep-all 이 안 걸림 — main.css 의 body 규칙): {text}")
        for text in survey.get("looseWords", [])
    )
    found.extend(
        Finding("b-placeholder", path, width, f"입력칸이 안내 글보다 좁아 안내 글이 잘림(안내 글/칸 안쪽 폭): {text}")
        for text in survey.get("clippedPlaceholders", [])
    )
    found.extend(
        Finding("b-input-zoom", path, width, f"아이폰에서 누르면 화면이 확대되는 입력칸(글자가 {MIN_INPUT_PX}px 보다 작음 — 본문 스타일 apply_body.py, 글자 크기 클래스가 없는 칸은 직접 16px): {text}")
        for text in survey.get("zoomingInputs", [])
    )
    found.extend(
        Finding("b-popup-offscreen", path, width, f"꼬리의 펼침 목록이 화면 밖으로 열림(꼬리에서는 위로 열어야 한다): {text}")
        for text in survey.get("offscreenPopups", [])
    )
    found.extend(
        Finding("b-popup-contrast", path, width, f"꼬리의 펼침 목록을 열면 글자가 바탕에 묻힘(대비 4.5 미만): {text}")
        for text in survey.get("faintPopups", [])
    )
    found.extend(
        Finding("b-image-contrast", path, width, f"히어로 그림 위 글자가 잘 안 읽힘({HERO_CONTRAST_HINT}): {text}")
        for text in survey.get("imageContrast", [])
    )
    found.extend(
        Finding("b-hero-scroll", path, width, f"히어로 글이 다 보이지 않음(tools/apply_hero.py 를 돌리고 다시 빌드): {text}")
        for text in survey.get("heroCuts", [])
    )
    found.extend(
        Finding("b-hero-arrow", path, width, f"히어로 넘김 화살표가 글에 닿음(tools/apply_hero.py 를 돌리고 다시 빌드): {text}")
        for text in survey.get("heroArrows", [])
    )
    found.extend(
        Finding("b-logo", path, width, f"머리 로고가 바탕에 묻힘(tools/apply_header.py --update 를 돌리고 다시 빌드): {text}")
        for text in survey.get("faintLogos", [])
    )
    found.extend(
        Finding("b-hero-align", path, width, f"히어로 글이 머리 로고와 다른 선에서 시작함(홈의 겹친 여백은 tools/apply_body.py 가 걷는다): {text}")
        for text in survey.get("heroOffLine", [])
    )
    found.extend(
        Finding("b-hero-position", path, width, f"배너의 위치 값 때문에 글이 로고보다 안쪽에서 시작함(로고 선에 맞추려면 0): {text}")
        for text in survey.get("heroNudged", [])
    )
    found.extend(
        Finding("b-rail-drag", path, width, f"상품 줄을 마우스로 넘길 수 없음(tools/apply_rail.py 를 돌린다): {text}")
        for text in survey.get("railStuck", [])
    )
    if survey.get("faintLogoImages"):
        found.append(Finding("b-logo-image", path, width, LOGO_IMAGE_HINT))
    found.extend(
        Finding("b-hash", path, width, f"구역 링크를 눌러도 그 구역으로 내려가지 않음(머리의 해시 감시 — useHashScroll): {text}")
        for text in survey.get("hashMisses", [])
    )
    if survey.get("tintedGround"):
        found.append(Finding("b-page-color", path, width, PAGE_COLOR_HINT.format(color=survey["tintedGround"])))
    found.extend(Finding("b-default-content", path, width, text) for text in default_content(survey.get("siteTexts") or {}, path.startswith(DOCUMENT_BASE)))
    return found


def default_content(site_texts: dict, in_document: bool = False) -> list:
    """탭 제목과 화면 글 줄에서 설치 때의 기본값(사이트 이름, 시험 상품, 예시 글)을 찾아 알릴 문장으로 돌려준다.

    문서 본문(in_document)은 플랫폼 이름을 말할 수 있어 사이트 이름은 탭 제목으로만 본다(머리·꼬리의 이름은 홈에서 걸린다).
    문장은 화면이 달라도 같게 만든다(예시 글은 줄 전체가 아니라 시더의 제목으로) — 여러 화면의 같은 지적을 한 줄로 묶는다.
    """
    title = site_texts.get("title") or ""
    lines = [line for line in site_texts.get("lines") or [] if isinstance(line, str)]
    name = f"사이트 이름이 설치 기본값 「{DEFAULT_SITE_NAME}」 그대로"
    out = [f"{name}: 탭 제목"] if DEFAULT_SITE_NAME in title else []
    out += [] if in_document else [
        f"{name}: 화면 글 「{line[:SITE_LINE_LIMIT]}」"
        for line in lines if DEFAULT_SITE_NAME in line and not PLATFORM_CREDIT.search(line)
    ]
    out += [
        f"시험 상품이 진열돼 있음: 「{line[:SITE_LINE_LIMIT]}」"
        for line in lines if any(mark in line for mark in TEST_PRODUCT_MARKS)
    ]
    out += [f"설치 때 들어간 예시 글이 남아 있음: 「{post}」" for post in SAMPLE_POST_TITLES if any(post in line for line in lines)]
    return list(dict.fromkeys([*out, *default_documents(lines)]))


def is_site_data(item: Finding) -> bool:
    """사이트 자료 지적인가 — 테마를 고쳐서는 없어지지 않고, 운영자가 관리 화면에서 고친다."""
    return item.key in SITE_DATA_KEYS


def is_error(item: Finding) -> bool:
    """종료 코드와 「오류 N개」에 세는 지적인가."""
    return item.key not in SITE_DATA_KEYS | ADVICE_KEYS


def group_by_message(found: list) -> list:
    """사이트 자료 지적과 확인할 것은 사이트 전체의 일이라 화면·폭을 가리지 않고 문장마다 한 줄로 묶고, 나온 화면을 몇 곳만 붙인다."""
    groups: dict = {}
    for item in found:
        groups.setdefault((item.key, item.message), {})[item.path] = None
    lines = []
    for (key, message), paths in groups.items():
        shown = list(paths)
        more = f" 외 {len(shown) - 5}곳" if len(shown) > 5 else ""
        lines.append(f"[{key}] {message} — 화면 {len(shown)}곳: {', '.join(shown[:5])}{more}")
    return lines


def group_findings(found: list) -> list:
    """같은 화면의 같은 지적을 폭끼리 묶어 '… (375·1440px)' 한 줄로 만든다."""
    groups: dict = {}
    for item in found:
        groups.setdefault((item.key, item.path, item.message), []).append(item.width)
    return [
        f"[{key}] {path}: {message} ({'·'.join(str(w) for w in sorted(set(widths)))}px)"
        for (key, path, message), widths in groups.items()
    ]


class FailedFromError(Exception):
    pass


def load_failed_pairs(file: str) -> list:
    """앞서 --json 으로 남긴 결과에서 지적이 난 (경로, 폭) 짝을 처음 나온 차례대로 돌려준다."""
    try:
        with open(file, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        raise FailedFromError(f"앞 결과를 읽지 못했습니다: {error}") from None
    valid = isinstance(data, list) and all(
        isinstance(item, dict) and isinstance(item.get("path"), str) and isinstance(item.get("width"), int) for item in data
    )
    if not valid:
        raise FailedFromError("앞 결과가 --json 출력(지적 목록)이 아닙니다")
    # 오류가 아닌 지적은 고친 뒤에도 남을 수 있어 그 화면을 다시 열지 않는다
    return list(dict.fromkeys((item["path"], item["width"]) for item in data if item.get("key") not in SITE_DATA_KEYS | ADVICE_KEYS))


class PathError(Exception):
    """경로 인자를 쓸 수 없을 때 던진다."""


def normalize_path(raw: str) -> str:
    """경로 인자를 '/boards' 꼴로 맞춘다. 앞의 빗금은 없어도 되고, 빈 값과 '.'은 홈이다.

    Git Bash 는 '/boards' 같은 인자를 'C:/Program Files/Git/boards'로 바꿔 넘긴다.
    그런 값이 오면 조용히 틀린 주소를 열지 않고 원인을 알린다.
    """
    value = raw.strip()
    if re.match(r"^[A-Za-z]:[/\\]", value):
        raise PathError(
            f"경로가 Windows 경로로 바뀌어 들어왔습니다: {value!r}. 앞의 빗금을 빼고 쓰세요(예: --path boards). 홈은 --path ."
        )
    if value in ("", ".", "/"):
        return "/"
    return "/" + value.lstrip("/")


def hero_text_contrast(page) -> list:
    """히어로 글자 뒤의 그림을 찍어 글자색과의 대비를 잰다. 여러 장이면 장마다 넘겨 잰다. 히어로가 없으면 빈 목록이다."""
    count = page.evaluate(HERO_SLIDES_JS)
    found: list = []
    for index in range(count):
        if count > 1:
            page.evaluate(HERO_GOTO_JS, index)
            page.wait_for_timeout(HERO_SLIDE_SETTLE_MS)
        targets = page.evaluate(HERO_PREPARE_JS, [list(part) for part in HERO_TEXT])
        if not targets:
            continue
        page.wait_for_timeout(100)
        png = base64.b64encode(page.screenshot()).decode("ascii")
        results = page.evaluate(HERO_MEASURE_JS, {"png": png, "targets": targets})
        found += [f"{index + 1}장 {text}" if count > 1 else text for text in results]
    return found


def narrow_hero_contrast(page, width: int, known: list) -> list:
    """휴대폰 폭이면 창을 320px 로 좁혀 다시 재고, 원래 폭에서 이미 나온 것(known)을 뺀 지적만 돌려준다. 창 폭은 되돌린다."""
    if not NARROW_PHONE_PX < width < PHONE_LIMIT_PX:
        return []
    size = page.viewport_size
    page.set_viewport_size({**size, "width": NARROW_PHONE_PX})
    page.wait_for_timeout(NARROW_SETTLE_MS)
    found = hero_text_contrast(page)
    page.set_viewport_size(size)
    page.wait_for_timeout(NARROW_SETTLE_MS)
    seen = {text.split(" · ")[0] for text in known}
    return [f"창 폭 {NARROW_PHONE_PX}px 에서 {text}" for text in found if text.split(" · ")[0] not in seen]


def pass_password_gate(page, password: str) -> str:
    """비밀번호를 물으면 넣고 지나간다. 묻지 않거나 지나갔으면 빈 문자열, 지나지 못했으면 까닭(넣은 값은 적지 않는다)."""
    from playwright.sync_api import Error as PlaywrightError

    gate = page.locator(PASSWORD_GATE)
    if gate.count() == 0:
        return ""
    if not password:
        return GATE_CLOSED
    try:
        gate.locator("input[name=password]").fill(password, timeout=GATE_TIMEOUT_MS)
        gate.locator("[type=submit]").click(timeout=GATE_TIMEOUT_MS)
        gate.wait_for(state="detached", timeout=GATE_TIMEOUT_MS)
    except PlaywrightError as error:
        return f"{GATE_CLOSED}({type(error).__name__})"
    page.wait_for_timeout(SETTLE_MS)
    return ""


def survey_page(browser, base_url: str, path: str, width: int, state=None, password: str = "") -> list:
    context = open_context(
        browser, viewport={"width": width, "height": VIEW_HEIGHT}, user_agent=BROWSER_USER_AGENT, storage_state=state
    )
    try:
        page = context.new_page()
        errors: list = []
        page.on("console", lambda message: errors.append(message.text) if is_page_error(message.type, message.text) else None)
        page.on("pageerror", lambda error: errors.append(str(error)) if is_page_error("error", str(error)) else None)
        not_found = []
        page.on("response", lambda response: not_found.append(response.url) if response.status == 404 else None)
        page.goto(base_url.rstrip("/") + path, wait_until="networkidle", timeout=LOAD_TIMEOUT_MS)
        page.wait_for_timeout(SETTLE_MS)
        gate = pass_password_gate(page, password)
        errors.extend([gate] if gate else [])
        missing = is_missing_screen(page) or is_missing_document(path, not_found)
        motion = page.evaluate(MOTION_JS, MOTION_SETTLE_MS)
        survey = page.evaluate(SURVEY_JS, [list(KEY_ROOTS), list(SITE_TEXT_NEEDLES)])
        ground = page_color(page)
        zoom = input_zoom(page, width)
        names = long_text(page, SURVEY_JS, SURVEY_ARGS)
        # 꼬리는 어느 화면이나 같으므로 홈에서만 눌러 본다
        popups = footer_popups(page) if path == "/" else {}
        image_contrast = hero_text_contrast(page)
        # 구역 링크도 홈의 본문에만 있다. 맨 위에서 눌러 내려가는지 본다(히어로 대비를 잰 뒤에 — 스크롤을 옮긴다)
        hash_misses = page.evaluate(HASH_LINK_JS, {"waitMs": HASH_WAIT_MS, "reachRatio": HASH_REACH_RATIO}) if path == "/" else []
        logo = header_logo(page) if path == "/" else {}
        align = hero_align(page) if path == "/" else {}
        # 창 폭을 바꾸고, 맨 위가 보여야 히어로를 찍는다
        page.evaluate("scrollTo(0, 0)")
        narrow_contrast = narrow_hero_contrast(page, width, image_contrast) if path == "/" else []
        # 홈의 카드는 테마마다 새로 짜므로 세 폭 사이도 본다. 창 폭을 바꾸는 검사들은 뒤에 둔다
        covers = text_cover(page, width, sweep=path == "/")
        # 창 폭과 문구를 바꾸므로 맨 뒤에 잰다
        hero_fit = hero_text_fit(page, width) if path == "/" else {}
        # 잘못된 줄은 끌면 다른 화면으로 넘어가므로 가장 마지막이다
        rails = rail_drag(page, width)
        extra = {
            "stuckHidden": motion["stuck"],
            "revealOnce": motion["once"],
            "imageContrast": [*image_contrast, *narrow_contrast],
            "hashMisses": hash_misses,
            "missing": missing,
            **ground,
            **zoom,
            **names,
            **popups,
            **logo,
            **align,
            **covers,
            **hero_fit,
            **rails,
        }
        return judge_page(path, width, {**survey, **extra}, errors)
    finally:
        context.close()


def is_page_error(kind: str, text: str) -> bool:
    """콘솔 메시지가 화면의 오류인가. 요청 횟수 제한(429)은 이 도구가 화면을 연달아 연 탓이고, 크기 재기 알림은 해가 없어 치지 않는다."""
    return kind == "error" and RATE_LIMIT_SIGN not in text and RESIZE_LOOP_SIGN not in text


def first_match(links: list, pattern: re.Pattern):
    return next((link for link in links if pattern.match(link)), None)


def build_tour(board_index: list, board_list: list, shop_list: list, signed_in: bool, orders: list = ()) -> list:
    """둘러볼 경로를 만든다(브라우저 없이 시험할 수 있게 순수 함수로 둔다).

    인자는 각각 게시판 모음(/boards), 첫 게시판의 목록, 상품 목록 화면에서 모은 링크 경로다. orders 는 주문 내역에서 모은 것으로, 첫 주문의 상세를 본다.
    첫 게시판은 목록·글 하나·글쓰기를, 게시판 모음의 다른 게시판은 목록만 BOARD_LIST_LIMIT 개까지 본다.
    게시판이나 상품이 없으면 그 화면들은 빠진다. 로그인하지 않았으면 회원 화면은 넣지 않는다.
    """
    paths = list(TOUR_PUBLIC)
    board = first_match(board_index, BOARD_LIST_PATH)
    if board:
        paths.append(board)
        post = first_match(board_list, re.compile(rf"^{re.escape(board)}/\d+$"))
        paths.extend([post] if post else [])
        paths.extend([f"{board}/write"] if signed_in else [])
        others = dict.fromkeys(link for link in board_index if BOARD_LIST_PATH.match(link) and link != board)
        paths.extend(list(others)[: BOARD_LIST_LIMIT - 1])
    product = first_match(shop_list, PRODUCT_PATH)
    if product:
        shop_base = product[: product.index("/products/")]
        paths.extend([f"{shop_base}/products", product, f"{shop_base}/cart"])
    paths.extend(TOUR_MEMBER if signed_in else [])
    order = first_match(orders, ORDER_PATH) if signed_in else None
    return [*paths, order] if order else paths


def checkout_path(paths: list):
    """둘러볼 경로에 장바구니가 있으면 같은 상점의 주문서 경로를, 없으면 None 을 돌려준다."""
    cart = next((path for path in paths if path.endswith("/cart")), None)
    return cart[: -len("/cart")] + "/checkout" if cart else None


def enter_checkout(browser, base_url: str, checkout: str, state: dict):
    """같은 상점의 장바구니에서 「주문하기」를 눌러 주문서에 들어가고, 그 뒤의 저장 상태를 돌려준다. 들어가지 못하면 None.

    주문서는 주소만으로는 열리지 않는다. 누르면 서버가 임시 주문을 만들고(결제는 하지 않는다), 그 뒤로는 주소로 열린다.
    장바구니가 비었거나 주문할 수 없는 상품만 있으면 단추가 막혀 있어 들어가지 않는다.
    """
    context = open_context(browser, viewport={"width": 1440, "height": VIEW_HEIGHT}, user_agent=BROWSER_USER_AGENT, storage_state=state)
    try:
        page = context.new_page()
        cart = checkout[: -len("/checkout")] + "/cart"
        page.goto(base_url.rstrip("/") + cart, wait_until="networkidle", timeout=LOAD_TIMEOUT_MS)
        page.wait_for_timeout(SETTLE_MS)
        button = page.locator(ORDER_BUTTON)
        if button.count() == 0 or not button.first.is_enabled():
            return None
        button.first.click()
        page.wait_for_url(lambda url: url.rstrip("/").endswith("/checkout"), timeout=CHECKOUT_TIMEOUT_MS)
        page.wait_for_timeout(SETTLE_MS)
        return context.storage_state()
    except Exception:
        return None
    finally:
        context.close()


def filtered_links(links: list) -> list:
    """조건(?…)이 붙은 주소만, 겹치지 않게, 정해 둔 개수까지 고른다."""
    return list(dict.fromkeys(link for link in links if "?" in link))[:QUERY_LINK_LIMIT]


def page_links(browser, base_url: str, path: str, state=None, with_query: bool = False) -> list:
    """한 화면의 사이트 안 링크 경로를 모은다. 화면이 열리지 않으면 빈 목록. with_query 면 조건(?…)까지 붙여 돌려준다."""
    context = open_context(browser, viewport={"width": 1440, "height": VIEW_HEIGHT}, user_agent=BROWSER_USER_AGENT, storage_state=state)
    try:
        page = context.new_page()
        page.goto(base_url.rstrip("/") + path, wait_until="networkidle", timeout=LOAD_TIMEOUT_MS)
        page.wait_for_timeout(SETTLE_MS)
        return page.evaluate(LINKS_JS, with_query)
    except Exception:
        return []
    finally:
        context.close()


def discover_menu(browser, base_url: str, seen: list, state=None) -> list:
    """홈의 메뉴가 여는 화면 가운데 둘러보기가 아직 보지 않는 것. 넓은 폭에서 펼치는 메뉴까지 연다."""
    context = open_context(browser, viewport={"width": 1440, "height": VIEW_HEIGHT}, user_agent=BROWSER_USER_AGENT, storage_state=state)
    try:
        page = context.new_page()
        page.goto(base_url.rstrip("/") + "/", wait_until="networkidle", timeout=LOAD_TIMEOUT_MS)
        page.wait_for_timeout(SETTLE_MS)
        return menu_paths(menu_links(page), seen)
    except Exception as error:  # 메뉴를 못 읽어도 나머지는 본다. 다만 못 본 것을 숨기지 않는다
        print(f"메뉴가 여는 화면을 찾지 못했습니다: {str(error).splitlines()[0][:160]}", file=sys.stderr)
        return []
    finally:
        context.close()


def discover_tour(browser, base_url: str, state=None) -> list:
    board_index = page_links(browser, base_url, "/boards", state)
    board = first_match(board_index, BOARD_LIST_PATH)
    board_list = page_links(browser, base_url, board, state) if board else []
    shop_list = page_links(browser, base_url, f"{SHOP_BASE}/products", state)
    orders = page_links(browser, base_url, ORDER_LIST, state) if state is not None else []
    tour = build_tour(board_index, board_list, shop_list, signed_in=state is not None, orders=orders)
    # 홈과 머리 메뉴가 거는 조건 붙은 주소(?sort=…, ?category=…)도 연다 — 지어낸 값이면 그 화면에서 서버 오류가 난다
    filtered = filtered_links(page_links(browser, base_url, "/", state, with_query=True))
    return [*tour, *filtered, *discover_menu(browser, base_url, tour, state)]


class SignInError(Exception):
    """로그인하지 못했을 때 던진다."""


def sign_in(browser, base_url: str, email: str, password: str) -> dict:
    """로그인 화면에서 로그인하고, 다른 화면을 열 때 쓸 저장 상태(쿠키와 localStorage)를 돌려준다."""
    context = open_context(browser, viewport={"width": 1440, "height": VIEW_HEIGHT}, user_agent=BROWSER_USER_AGENT)
    try:
        page = context.new_page()
        page.goto(base_url.rstrip("/") + "/login", wait_until="networkidle", timeout=LOAD_TIMEOUT_MS)
        page.fill('input[type="email"], input[name="email"]', email)
        page.fill('input[type="password"]', password)
        page.keyboard.press("Enter")
        try:
            page.wait_for_url(lambda url: "/login" not in url, timeout=SIGN_IN_TIMEOUT_MS)
        except Exception as error:
            raise SignInError("로그인 화면을 벗어나지 못했습니다(이메일·비밀번호 확인)") from error
        page.wait_for_timeout(SETTLE_MS)
        return context.storage_state()
    finally:
        context.close()


def state_for(path: str, state):
    """그 경로를 볼 때의 로그인 상태 — 로그인·가입 화면은 로그인한 채 열면 홈으로 돌아가므로 손님으로 본다."""
    return None if path in GUEST_PATHS else state


def split_checks(checks: list, workers: int) -> list:
    """(경로, 폭) 짝을 작업자 수만큼 번갈아 나눈다. 짝마다 원래 순번을 붙여 결과를 원래 순서로 다시 모을 수 있게 한다."""
    numbered = list(enumerate(checks))
    count = max(1, min(workers, len(numbered)))
    return [numbered[start::count] for start in range(count)] if numbered else []


def survey_chunk(base_url: str, chunk: list, state, engine: str = DEFAULT_ENGINE, password: str = "") -> list:
    """작업자 하나가 자기 몫의 짝을 본다. Playwright 는 스레드 사이에 나눠 쓸 수 없어 작업자마다 브라우저를 따로 띄운다."""
    from playwright.sync_api import sync_playwright

    results = []
    with sync_playwright() as playwright:
        browser = open_browser(playwright, engine)
        try:
            for index, (path, width) in chunk:
                try:
                    found = survey_page(browser, base_url, path, width, state_for(path, state), password)
                except Exception as error:  # 한 화면이 열리지 않아도 나머지는 계속 본다
                    reason = str(error).splitlines()[0][:160]
                    found = [Finding("b-console", path, width, f"화면을 열지 못했습니다: {reason}")]
                results.append((index, found))
        finally:
            browser.close()
    return results


def survey_all(base_url: str, checks: list, state, workers: int = WORKERS, engine: str = DEFAULT_ENGINE, password: str = "") -> list:
    """짝을 작업자 여럿이 나눠 보고, 지적을 하나씩 볼 때와 같은 순서로 돌려준다."""
    from concurrent.futures import ThreadPoolExecutor

    chunks = split_checks(checks, workers)
    with ThreadPoolExecutor(max_workers=max(1, len(chunks))) as pool:
        done = [item for part in pool.map(lambda chunk: survey_chunk(base_url, chunk, state, engine, password), chunks) for item in part]
    return [finding for _, found in sorted(done, key=lambda item: item[0]) for finding in found]


def prepare(base_url: str, paths: list, tour: bool, credentials: tuple | None, widths: tuple, pairs: list | None, engine: str) -> tuple:
    """로그인하고, 둘러볼 경로를 찾고, 주문서에 들어가 (볼 짝, 본 경로, 저장 상태)를 돌려준다. 차례가 있는 일이라 한 브라우저로 한다."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = open_browser(playwright, engine)
        try:
            state = sign_in(browser, base_url, *credentials) if credentials else None
            if tour:
                paths = list(dict.fromkeys([*paths, *discover_tour(browser, base_url, state)]))
                checkout = checkout_path(paths) if state else None
                entered = enter_checkout(browser, base_url, checkout, state) if checkout else None
                if entered:
                    state = entered
                    paths = list(dict.fromkeys([*paths, checkout]))
            checks = pairs or [(path, width) for path in paths for width in widths]
            # 둘러보기 밖에서 주문서를 직접 볼 때도(앞 결과의 실패만 다시 볼 때) 장바구니에서 「주문하기」로 들어간다
            checkout = next((path for path, _ in checks if path.endswith("/checkout")), None)
            if state and checkout and not tour:
                state = enter_checkout(browser, base_url, checkout, state) or state
        finally:
            browser.close()
    return checks, paths, state


def run(
    base_url: str,
    paths: list,
    tour: bool = False,
    credentials: tuple | None = None,
    widths: tuple = WIDTHS,
    pairs: list | None = None,
    workers: int = WORKERS,
    engine: str = DEFAULT_ENGINE,
) -> tuple:
    """검사하고 (지적 목록, 본 경로 목록)을 돌려준다. pairs 를 주면 그 (경로, 폭) 짝만 본다(앞 결과의 실패만 다시 볼 때)."""
    checks, paths, state = prepare(base_url, paths, tour, credentials, widths, pairs, engine)
    return survey_all(base_url, checks, state, workers, engine, credentials[1] if credentials else ""), paths


def tour_lines(paths: list, credentials) -> list:
    """둘러보기에서 본 경로 줄과, 장바구니는 봤는데 주문서에 못 들어갔으면 그 까닭 줄."""
    lines = ["본 경로: " + "  ".join(paths)]
    if checkout_path(paths) and not any(path.endswith("/checkout") for path in paths):
        lines.append(CHECKOUT_UNSEEN if credentials else "주문서: 보지 못함(--login 으로 로그인해야 들어간다)")
    return lines


def hide_order_numbers(line: str) -> str:
    """사람이 읽는 줄에서 주문번호를 가린다. 보고에 그대로 옮겨 적는 줄이다. --json 은 --failed-from 이 다시 열어야 해서 그대로 둔다."""
    return ORDER_NUMBER.sub(r"\1<번호>", line)


def use_utf8_output() -> None:
    """Windows 콘솔(cp949)에서도 한글 출력이 깨지지 않게 한다."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="살아 있는 그누보드7 사이트의 화면을 브라우저로 검사한다.")
    parser.add_argument("url", help="사이트 주소")
    parser.add_argument("--path", action="append", default=None, help="볼 경로. 여러 번 줄 수 있다(기본: /)")
    parser.add_argument("--json", action="store_true", help="결과를 JSON 으로 출력한다")
    parser.add_argument("--tour", action="store_true", help="서브 화면을 스스로 찾아 둘러본다(게시판 목록·글, 상품 목록·상세, 장바구니 등)")
    parser.add_argument(
        "--login", action="store_true", help="환경 변수 G7_EMAIL, G7_PASSWORD 로 로그인해서 본다(--tour 와 쓰면 글쓰기·결제·마이페이지도 본다)"
    )
    parser.add_argument("--width", action="append", type=int, default=None, help="볼 폭(px). 여러 번 줄 수 있다(기본: 375, 768, 1440)")
    parser.add_argument(
        "--failed-from", metavar="앞결과.json",
        help="앞서 --json 으로 남긴 결과에서 지적이 난 경로·폭만 다시 본다(고친 뒤 빠르게 확인하고, 마지막에는 전체를 한 번 더 돌린다)",
    )
    parser.add_argument(
        "--workers", type=int, default=WORKERS, help=f"화면을 동시에 여는 브라우저 수(기본: {WORKERS}. 1 이면 하나씩 본다)"
    )
    parser.add_argument("--engine", choices=ENGINES, default=DEFAULT_ENGINE, help=f"여는 브라우저 엔진(기본: {DEFAULT_ENGINE}. 사파리는 webkit)")
    use_utf8_output()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    if args.workers < 1:
        print("--workers 는 1 이상이어야 합니다.", file=sys.stderr)
        return 2
    if args.failed_from and args.tour:
        print("--failed-from 은 --tour 와 함께 쓰지 않습니다(앞 결과의 경로를 그대로 본다).", file=sys.stderr)
        return 2
    try:
        paths = [normalize_path(value) for value in (args.path or ([] if args.tour else ["/"]))]
    except PathError as error:
        print(str(error), file=sys.stderr)
        return 2
    pairs = None
    if args.failed_from:
        try:
            pairs = load_failed_pairs(args.failed_from)
        except FailedFromError as error:
            print(str(error), file=sys.stderr)
            return 2
        if not pairs:
            print("다시 볼 화면이 없습니다(앞 결과에 오류가 없음).")
            return 0
        paths = list(dict.fromkeys(path for path, _ in pairs))
    widths = tuple(args.width) if args.width else WIDTHS
    credentials = None
    if args.login:
        credentials = (os.environ.get("G7_EMAIL", ""), os.environ.get("G7_PASSWORD", ""))
        if not all(credentials):
            print("--login 에는 환경 변수 G7_EMAIL, G7_PASSWORD 가 필요합니다.", file=sys.stderr)
            return 2
    try:
        found, paths = run(args.url, paths, tour=args.tour, credentials=credentials, widths=widths, pairs=pairs, workers=args.workers, engine=args.engine)
    except ImportError:
        print(f"Playwright 가 없어 검사하지 못했습니다. {INSTALL_HINT}", file=sys.stderr)
        return 2
    except EngineMissing as error:
        print(str(error), file=sys.stderr)
        return 2
    except SignInError as error:
        print(f"로그인하지 못했습니다. {error}", file=sys.stderr)
        return 2
    except Exception as error:
        print(f"브라우저를 열지 못했습니다: {str(error).splitlines()[0][:200]}", file=sys.stderr)
        return 2
    # 종료 코드와 「오류 N개」는 테마의 오류만 센다. 사이트 자료 지적은 테마를 고쳐서는 없어지지 않아, 섞으면 오류 0 까지
    # 고치라는 절차가 끝나지 않거나 사이트 자료를 바꾸게 된다
    theme = [item for item in found if is_error(item)]
    if args.json:
        print(json.dumps([asdict(item) for item in found], ensure_ascii=False, indent=2))
        # 결과 파일(표준 출력)은 지적 목록 그대로 두고, 보고에 적을 본 경로 줄은 오류 출력으로 낸다
        for line in tour_lines(paths, credentials) if args.tour else []:
            print(hide_order_numbers(line), file=sys.stderr)
        return 1 if theme else 0
    lines = group_findings(theme)
    site_lines = group_by_message([item for item in found if is_site_data(item)])
    advice_lines = group_by_message([item for item in found if item.key in ADVICE_KEYS])
    signed = (", 로그인함" if credentials else "") + ("" if args.engine == DEFAULT_ENGINE else f", {args.engine} 으로 봄")
    if pairs:
        print(hide_order_numbers(f"검사 대상: 앞 결과에서 지적이 난 화면 {len(pairs)}개({', '.join(f'{p} {w}px' for p, w in pairs)})") + signed)
    else:
        print(f"검사 대상: 경로 {len(paths)}개 × 폭 {len(widths)}개({'·'.join(str(w) for w in widths)}px)" + signed)
    for line in [*(tour_lines(paths, credentials) if args.tour else []), *lines]:
        print(hide_order_numbers(line))
    if advice_lines:
        print("확인할 것(오류 아님 — 사용자가 그렇게 정했으면 그대로 두고, 아니면 테마를 고친다):")
    for line in advice_lines:
        print(line)
    if site_lines:
        print("사이트 자료(오류 아님 — 테마가 아니라 관리 화면에서 고칠 것. 보고의 운영자 할 일로 옮긴다):")
    for line in site_lines:
        print(line)
    print(f"오류 {len(lines)}개" + (f" · 확인할 것 {len(advice_lines)}개" if advice_lines else "") + (f" · 사이트 자료 {len(site_lines)}개(운영자 할 일)" if site_lines else ""))
    return 1 if theme else 0


if __name__ == "__main__":
    sys.exit(main())
