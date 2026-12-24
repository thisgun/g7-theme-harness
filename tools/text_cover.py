"""단추나 링크가 옆 글을 덮는지 화면에서 잰다(check_site 가 쓴다).

check_site 의 b-overlap 은 일반 흐름에 있는 단추와 「바탕색이 있는 상자」의 겹침만 본다. 카드 오른쪽 아래에 띄운 담기 단추가
바탕 없는 가격 글을 덮는 것은 거기서 빠진다. 여기서는 글자가 실제로 그려진 줄 상자와 단추가 눈에 보이는 자리를 견준다.
"""

from __future__ import annotations

from hero_text_fit import FIT_WIDTHS

RESIZE_SETTLE_MS = 300
FOUND_LIMIT = 6

# 글은 제자리(일반 흐름)에 있는 것만 본다. 사진 위에 얹은 배지·순위처럼 글이 떠 있으면 일부러 겹친 것이다.
# 단추는 눈에 보이는 자리로 잰다: 칠이나 테두리가 있으면 상자(줄이 바뀐 링크는 줄마다), 없으면 그 안의 글과 그림. 그래서 카드 전체를 덮는 투명 링크는
# 걸리지 않는다. 화면에 붙박인 것(fixed, sticky)은 스크롤하면 비켜나고, 배너의 화살표는 hero_text_fit 이 본다.
# 겹친 자리를 화면에 놓고 맨 위부터 훑어, 둘 가운데 아래 것이 다른 면에 가려져 있으면 겹쳐 보이지 않으므로 뺀다.
# 글자 상자에는 위아래 빈 자리가 있어, 세로로는 글자 높이의 30% 넘게 겹쳐야 덮은 것으로 친다
MEASURE_JS = """() => {
  const MIN_X = 3, MIN_Y_RATIO = 0.3, MAX_CONTROL_HEIGHT = 96, SKIP = '.hs-slider, [role="dialog"], dialog, script, style, noscript, textarea, select';
  const freeze = document.createElement('style');
  freeze.textContent = '* { transition: none !important; animation: none !important; } .g7-reveal, .g7-reveal-group > * { opacity: 1 !important; transform: none !important; }';
  document.head.appendChild(freeze);
  const visible = (el) => el.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  const position = (el) => getComputedStyle(el).position;
  const ancestors = (el) => { const out = []; for (let n = el; n && n !== document.body; n = n.parentElement) out.push(n); return out; };
  const pinned = (el) => ancestors(el).some((n) => ['fixed', 'sticky'].includes(position(n)));
  const inFlow = (el, control) => ancestors(el).filter((n) => !n.contains(control)).every((n) => ['static', 'relative'].includes(position(n)));
  const clip = (rect, el) => ancestors(el).filter((n) => getComputedStyle(n).overflow !== 'visible').reduce((r, n) => {
    const b = n.getBoundingClientRect();
    return { left: Math.max(r.left, b.left), top: Math.max(r.top, b.top), right: Math.min(r.right, b.right), bottom: Math.min(r.bottom, b.bottom) };
  }, { left: Math.max(rect.left, 0), top: rect.top, right: Math.min(rect.right, innerWidth), bottom: rect.bottom });
  const lines = (node) => { const range = document.createRange(); range.selectNodeContents(node);
    return [...range.getClientRects()].map((r) => clip(r, node.parentElement)).filter((r) => r.right - r.left > MIN_X && r.bottom - r.top > MIN_X); };
  const textNodes = (root) => { const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); const out = [];
    for (let n = walker.nextNode(); n; n = walker.nextNode()) if (n.nodeValue.trim() && !n.parentElement.closest(SKIP) && visible(n.parentElement)) out.push(n);
    return out; };
  const solid = (color) => { const m = color.match(/[\\d.]+/g); return !!m && !(color.includes('/') || m.length >= 4 ? parseFloat(m.at(-1)) <= 0.05 : false); };
  const boxed = (el) => { const s = getComputedStyle(el);
    return solid(s.backgroundColor) || s.backgroundImage !== 'none' || (parseFloat(s.borderBottomWidth) > 0 && s.borderBottomStyle !== 'none' && solid(s.borderBottomColor)); };
  const faces = (el) => { const icons = [...el.querySelectorAll('svg, i, img')].filter(visible);
    return (boxed(el) ? [...el.getClientRects()].map((r) => clip(r, el)) : [...textNodes(el).flatMap(lines), ...icons.map((icon) => clip(icon.getBoundingClientRect(), icon))])
      .filter((r) => r.right > r.left && r.bottom > r.top && r.bottom - r.top <= MAX_CONTROL_HEIGHT); };
  const short = (text) => text.trim().replace(/\\s+/g, ' ').slice(0, 20);
  const controls = [...document.querySelectorAll('button, a[href], [role="button"]')].filter((el) => !el.closest(SKIP) && visible(el) && !pinned(el))
    .map((el) => ({ el, faces: faces(el), name: short(el.innerText || el.getAttribute('aria-label') || '') || el.tagName.toLowerCase() })).filter((c) => c.faces.length);
  const start = scrollY;
  const seenTogether = (control, host, c, t) => {
    const x = (Math.max(c.left, t.left) + Math.min(c.right, t.right)) / 2; const y = (Math.max(c.top, t.top) + Math.min(c.bottom, t.bottom)) / 2;
    const before = scrollY; window.scrollTo({ top: before + y - innerHeight / 2, behavior: 'instant' });
    const stack = document.elementsFromPoint(x, y - (scrollY - before));
    window.scrollTo({ top: before, behavior: 'instant' });
    const at = [stack.findIndex((n) => control.contains(n)), stack.findIndex((n) => n === host)];
    if (at.includes(-1)) return true;  // 누름을 받지 않는 요소는 훑어지지 않는다
    return !stack.slice(0, Math.max(...at)).some((n) => !control.contains(n) && boxed(n));
  };
  const found = new Set();
  for (const node of textNodes(document.body)) {
    const host = node.parentElement; const rects = lines(node);
    if (!rects.length || pinned(host)) continue;
    for (const control of controls) {
      if (control.el.contains(host)) continue;
      const touching = rects.flatMap((t) => control.faces.filter((c) => Math.min(c.right, t.right) - Math.max(c.left, t.left) >= MIN_X
        && Math.min(c.bottom, t.bottom) - Math.max(c.top, t.top) >= (t.bottom - t.top) * MIN_Y_RATIO).map((c) => [c, t]));
      if (touching.length && inFlow(host, control.el) && touching.some(([c, t]) => seenTogether(control.el, host, c, t))) found.add('「' + control.name + '」 단추가 「' + short(node.nodeValue) + '」 글을 덮음');
    }
  }
  window.scrollTo({ top: start, behavior: 'instant' });
  freeze.remove();
  return [...found];
}"""


def describe(measured: list, swept: bool) -> list:
    """(창 폭, 덮인 글들) 목록을 문장마다 한 줄로 묶는다. 여러 폭을 쟀으면 어느 폭인지 붙인다."""
    grouped: dict = {}
    for width, texts in measured:
        for text in texts:
            grouped.setdefault(text, []).append(width)
    return [f"{text} · 창 폭 {'·'.join(map(str, widths))}px" if swept else text for text, widths in grouped.items()][:FOUND_LIMIT]


def text_cover(page, width: int, sweep: bool = False) -> dict:
    """단추가 덮은 글을 찾는다. sweep 이면 조사하는 폭 사이의 창 폭도 잰다(카드 칸은 구간 경계 바로 옆에서 가장 좁다)."""
    widths = FIT_WIDTHS.get(width, (width,)) if sweep else (width,)
    height = page.viewport_size["height"]
    measured = []
    for size in widths:
        if size != page.viewport_size["width"]:
            page.set_viewport_size({"width": size, "height": height})
            page.wait_for_timeout(RESIZE_SETTLE_MS)
        measured.append((size, page.evaluate(MEASURE_JS)))
    page.set_viewport_size({"width": width, "height": height})
    return {"coveredTexts": describe(measured, sweep)}
