"""살아 있는 그누보드7 사이트의 화면을 브라우저로 열어 깨진 곳을 찾는다.

`check_theme.py`는 템플릿 파일만 본다. 이 도구는 반영한 뒤의 실제 화면을 본다.
경로마다 세 폭(375, 768, 1440)으로 열어 다음을 검사한다.

    b-console   콘솔 오류와 스크립트 오류
    b-empty     화면이 비어 있음(레이아웃이 그려지지 않음)
    b-overflow  가로 넘침
    b-squeezed  좁은 칸에 갇혀 한두 글자씩 줄바꿈되는 글
    b-overlap   버튼·링크가 일반 흐름의 옆 요소와 겹침
    b-rawkey    번역 키 원문이 화면에 그대로 보임
    b-hidden    등장 연출을 단 요소가 맨 아래까지 내려도 숨은 채 남음

사용법:
    python tools/check_site.py <사이트 주소> [--path . --path boards --path login ...] [--json]

경로는 앞의 빗금 없이 쓴다(홈은 `.`). Git Bash 가 빗금으로 시작하는 인자를 Windows 경로로 바꾸기 때문이다.
로그인이 필요한 화면은 보지 않는다. 주소는 인자로만 받고 어디에도 저장하지 않는다.
종료 코드: 오류가 있으면 1, 없으면 0, 브라우저를 열 수 없으면 2.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass

WIDTHS = (375, 768, 1440)
VIEW_HEIGHT = 900
LOAD_TIMEOUT_MS = 30000
SETTLE_MS = 2500
# 등장 연출이 끝나기를 기다리는 시간 — 떠오르는 시간(700ms)에 묶음 안의 차례 간격(80ms × 6)을 더한 것보다 넉넉하게
MOTION_SETTLE_MS = 2000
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

SURVEY_JS = """([keyRoots]) => {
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
  const controls = [...document.querySelectorAll('button, a[href]')].filter((el) => shown(el, 8) && !inSlider(el)).slice(0, 300);
  const blocks = [...document.querySelectorAll('body *')].filter((el) => shown(el, 8) && painted(el) && !inSlider(el))
    .map((el) => [el, el.getBoundingClientRect()]);
  const overlaps = [];
  for (const control of controls) {
    const c = control.getBoundingClientRect();
    for (const [el, r] of blocks) {
      if (el === control || el.contains(control) || control.contains(el)) continue;
      const w = Math.min(c.right, r.right) - Math.max(c.left, r.left);
      const h = Math.min(c.bottom, r.bottom) - Math.max(c.top, r.top);
      if (w < 8 || h < 8) continue;
      const root = common(control, el);
      if (!root || !flowUpTo(control, root) || !flowUpTo(el, root)) continue;
      overlaps.push(name(control) + ' ↔ ' + (el.className.toString().split(' ')[0] || el.tagName.toLowerCase()));
      break;
    }
  }
  const text = document.body.innerText || '';
  const keyPattern = new RegExp('(?:\\\\$t:[\\\\w.-]+|\\\\b(?:' + keyRoots.join('|') + ')\\\\.[a-z0-9_]+(?:\\\\.[a-z0-9_]+)+\\\\b)', 'g');
  style.remove();
  return { scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth,
    textLength: text.replace(/\\s+/g, '').length, squeezed: [...new Set(squeezed)], overlaps: [...new Set(overlaps)],
    rawKeys: [...new Set(text.match(keyPattern) || [])].slice(0, 10) };
}"""


# 등장 연출 확인 — 맨 아래까지 내린 뒤에도 숨은 채 남은 요소를 찾는다. 연출이 없는 화면에서는 빈 목록이다.
MOTION_JS = """async (settleMs) => {
  const targets = () => [...document.querySelectorAll('.g7-reveal, .g7-reveal-group > *')];
  if (targets().length === 0) return [];
  window.scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' });
  await new Promise((resolve) => setTimeout(resolve, settleMs));
  const stuck = targets().filter((el) => { const s = getComputedStyle(el);
    return s.display !== 'none' && parseFloat(s.opacity) < 0.99 && el.getBoundingClientRect().height > 0; })
    .map((el) => ((el.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 20) || el.className.toString().split(' ')[0] || el.tagName.toLowerCase()));
  window.scrollTo({ top: 0, behavior: 'instant' });
  await new Promise((resolve) => setTimeout(resolve, 300));
  return [...new Set(stuck)].slice(0, 5);
}"""


@dataclass(frozen=True)
class Finding:
    key: str
    path: str
    width: int
    message: str


def judge_page(path: str, width: int, survey: dict, console_errors: list) -> list:
    """한 화면·한 폭의 조사 결과를 지적 목록으로 바꾼다(브라우저 없이 시험할 수 있게 순수 함수로 둔다)."""
    found = [Finding("b-console", path, width, f"콘솔 오류: {text[:160]}") for text in console_errors]
    if survey.get("textLength", 0) < MIN_TEXT_LENGTH:
        return [*found, Finding("b-empty", path, width, f"화면이 비어 있습니다(글자 {survey.get('textLength', 0)}자)")]
    if survey.get("scrollWidth", 0) > survey.get("innerWidth", 0):
        found.append(
            Finding("b-overflow", path, width, f"가로 넘침: scrollWidth {survey['scrollWidth']} > innerWidth {survey['innerWidth']}")
        )
    found.extend(Finding("b-squeezed", path, width, f"좁은 칸에 찌그러진 글: {text}") for text in survey.get("squeezed", []))
    found.extend(Finding("b-overlap", path, width, f"버튼·링크가 옆 요소와 겹침: {text}") for text in survey.get("overlaps", []))
    found.extend(Finding("b-rawkey", path, width, f"번역 키 원문이 보임: {text}") for text in survey.get("rawKeys", []))
    found.extend(
        Finding("b-hidden", path, width, f"맨 아래까지 내려도 등장하지 않고 숨어 있음: {text}") for text in survey.get("stuckHidden", [])
    )
    return found


def group_findings(found: list) -> list:
    """같은 화면의 같은 지적을 폭끼리 묶어 '… (375·1440px)' 한 줄로 만든다."""
    groups: dict = {}
    for item in found:
        groups.setdefault((item.key, item.path, item.message), []).append(item.width)
    return [
        f"[{key}] {path}: {message} ({'·'.join(str(w) for w in sorted(set(widths)))}px)"
        for (key, path, message), widths in groups.items()
    ]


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


def survey_page(browser, base_url: str, path: str, width: int) -> list:
    context = browser.new_context(viewport={"width": width, "height": VIEW_HEIGHT}, user_agent=BROWSER_USER_AGENT)
    try:
        page = context.new_page()
        errors: list = []
        page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base_url.rstrip("/") + path, wait_until="networkidle", timeout=LOAD_TIMEOUT_MS)
        page.wait_for_timeout(SETTLE_MS)
        stuck_hidden = page.evaluate(MOTION_JS, MOTION_SETTLE_MS)
        survey = page.evaluate(SURVEY_JS, [list(KEY_ROOTS)])
        return judge_page(path, width, {**survey, "stuckHidden": stuck_hidden}, errors)
    finally:
        context.close()


def run(base_url: str, paths: list) -> list:
    from playwright.sync_api import sync_playwright

    found: list = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for path in paths:
                for width in WIDTHS:
                    try:
                        found.extend(survey_page(browser, base_url, path, width))
                    except Exception as error:  # 한 화면이 열리지 않아도 나머지는 계속 본다
                        reason = str(error).splitlines()[0][:160]
                        found.append(Finding("b-console", path, width, f"화면을 열지 못했습니다: {reason}"))
        finally:
            browser.close()
    return found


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
    use_utf8_output()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        paths = [normalize_path(value) for value in (args.path or ["/"])]
    except PathError as error:
        print(str(error), file=sys.stderr)
        return 2
    try:
        found = run(args.url, paths)
    except ImportError:
        print(f"Playwright 가 없어 검사하지 못했습니다. {INSTALL_HINT}", file=sys.stderr)
        return 2
    except Exception as error:
        print(f"브라우저를 열지 못했습니다: {str(error).splitlines()[0][:200]}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps([asdict(item) for item in found], ensure_ascii=False, indent=2))
        return 1 if found else 0
    lines = group_findings(found)
    print(f"검사 대상: 경로 {len(paths)}개 × 폭 {len(WIDTHS)}개({'·'.join(str(w) for w in WIDTHS)}px)")
    for line in lines:
        print(line)
    print(f"오류 {len(lines)}개")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
