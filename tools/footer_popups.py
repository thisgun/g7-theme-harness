"""꼬리의 펼침 목록을 하나씩 눌러 보고 자리와 글자 대비를 잰다(check_site 가 쓴다).

꼬리는 페이지 맨 아래라, 아래로 열리는 목록(머리에서 옮겨 온 통화 선택 등)은 화면 밖으로 나간다.
목록은 누르기 전에는 없으므로, 펼친 화면을 그린 채로 재는 다른 검사는 그 안의 글자를 보지 못한다.
꼬리를 짙게 한 테마에서 목록의 바탕만 흰색으로 남아 글자가 묻히는 일이 잦다.
"""

from __future__ import annotations

SETTLE_MS = 500
IS_DARK_JS = "() => document.documentElement.classList.contains('dark')"
THEME_JS = "(dark) => document.documentElement.classList.toggle('dark', dark)"
THEMES = ((False, "밝은 화면"), (True, "어두운 화면"))

# 맨 아래까지 내린 채 단추를 누르고, 새로 뜬 떠 있는 요소(absolute·fixed)가 화면 위아래 밖으로 나가는지와 새로 보인 글자의
# 대비를 잰다. 쿠키 안내 같은 덮개가 단추를 가려도 눌리게 요소에 직접 클릭을 보내고, 잰 뒤 다시 눌러 닫는다.
MEASURE_JS = """async (settleMs) => {
  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const shown = (el, min = 8) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > min && r.height > min && s.display !== 'none' && s.visibility !== 'hidden' && el.checkVisibility({ opacityProperty: true }); };
  const floating = (el) => ['absolute', 'fixed'].includes(getComputedStyle(el).position) && shown(el);
  const squash = (text) => (text || '').trim().replace(/\\s+/g, ' ');
  const ownText = (el) => squash([...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE).map((n) => n.data).join(' '));
  // 국기 그림문자나 기호만 든 칸은 글자색으로 읽지 않으므로 뺀다
  const texts = (scope) => [...scope.querySelectorAll('*')].filter((el) => /[\\p{L}\\p{N}]/u.test(ownText(el)) && shown(el, 1));
  // 어떤 색 표기(oklch 등)든 화면에 칠해 읽는다. 반투명한 바탕은 불투명한 면까지 거슬러 올라가 아래부터 겹쳐 칠하고, 그림이 깔린 면은 재지 않는다
  const canvas = document.createElement('canvas'); canvas.width = 1; canvas.height = 1;
  const paint = canvas.getContext('2d', { willReadFrequently: true });
  const rgba = (...layers) => { paint.clearRect(0, 0, 1, 1); for (const value of layers) { paint.fillStyle = value; paint.fillRect(0, 0, 1, 1); }
    return [...paint.getImageData(0, 0, 1, 1).data]; };
  const backdrop = (el) => { const layers = []; for (let n = el; n; n = n.parentElement) { const s = getComputedStyle(n);
      if (s.backgroundImage !== 'none') return null; layers.unshift(s.backgroundColor); if (rgba(s.backgroundColor)[3] === 255) break; }
    return rgba('#fff', ...layers); };
  const channel = (v) => { const x = v / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); };
  const luminance = (c) => 0.2126 * channel(c[0]) + 0.7152 * channel(c[1]) + 0.0722 * channel(c[2]);
  const ratioOf = (el) => { const back = backdrop(el); const ink = rgba(getComputedStyle(el).color); if (!back || ink[3] < 250) return null;
    const [hi, lo] = [luminance(ink), luminance(back)].sort((a, b) => b - a); return (hi + 0.05) / (lo + 0.05); };
  const buttons = [...document.querySelectorAll('footer [aria-haspopup], footer [aria-expanded]')].filter((el) => shown(el)).slice(0, 6);
  const offscreen = []; const faint = [];
  for (const button of buttons) {
    window.scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' });
    await wait(200);
    const scope = button.closest('footer');
    const before = new Set([...scope.querySelectorAll('*')].filter(floating));
    const read = new Set(texts(scope));
    button.click();
    await wait(settleMs);
    const label = squash(button.getAttribute('aria-label') || button.innerText).slice(0, 14);
    for (const el of [...scope.querySelectorAll('*')].filter((n) => floating(n) && !before.has(n) && !n.contains(button))) {
      const r = el.getBoundingClientRect();
      if (r.bottom > window.innerHeight + 1) { offscreen.push(label + ' · 아래로 ' + Math.round(r.bottom - window.innerHeight) + 'px'); break; }
      if (r.top < -1) { offscreen.push(label + ' · 위로 ' + Math.round(-r.top) + 'px'); break; }
    }
    for (const el of texts(scope).filter((n) => !read.has(n))) {
      const ratio = ratioOf(el);
      if (ratio !== null && ratio < 4.5) faint.push(label + ' · ' + ownText(el).slice(0, 14) + ' ' + ratio.toFixed(2));
    }
    button.click();
    await wait(200);
  }
  window.scrollTo({ top: 0, behavior: 'instant' });
  return { offscreen: [...new Set(offscreen)], faint: [...new Set(faint)].slice(0, 4) };
}"""


def footer_popups(page) -> dict:
    """화면 밖으로 열리는 목록(offscreenPopups)과 펼친 뒤 읽기 어려운 글자(faintPopups). 화면 밝기는 보던 대로 돌려놓는다."""
    was_dark = page.evaluate(IS_DARK_JS)
    offscreen: list = []
    faint: list = []
    for dark, theme in THEMES:
        page.evaluate(THEME_JS, dark)
        measured = page.evaluate(MEASURE_JS, SETTLE_MS)
        offscreen.extend(measured["offscreen"])
        faint.extend(f"{text}({theme})" for text in measured["faint"])
    page.evaluate(THEME_JS, was_dark)
    return {"offscreenPopups": list(dict.fromkeys(offscreen)), "faintPopups": faint}
