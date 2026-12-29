"""히어로 글이 스크롤되거나 잘리는지, 넘김 화살표가 글에 닿는지 화면에서 잰다(check_site 가 쓴다).

세 폭(375, 768, 1440)만 보면 그 사이에서 생기는 문제를 놓친다. 그래서 창 폭을 구간 안에서 바꿔 가며 모든 장을 잰다.
지금 문구로 한 번, 운영자가 넣을 수 있는 가장 긴 문구(제목 100자, 설명 300자)로 한 번 더 잰다.
"""

from __future__ import annotations

from hero_banner import TEXT_LIMITS

# 조사하는 폭마다 함께 볼 창 폭. 작업자들이 (경로, 폭) 짝을 나눠 가지므로 구간으로 나누면 겹치지 않는다
FIT_WIDTHS = {
    375: (320, 375, 480, 640, 767),
    768: (768, 820, 900, 1024, 1180, 1280),
    1440: (1366, 1440, 1920),
}
# 배너의 스크립트는 창 폭이 바뀐 뒤 0.2~0.4초에 화살표를 감추거나 보인다(사파리 계열이 늦다). 그 전에 재면 감춰질 화살표가 글에 닿은 것으로 잡힌다
RESIZE_SETTLE_MS = 700
# 화살표와 글 사이에 있어야 할 가로 간격
ARROW_GAP = 4

FREEZE_JS = """() => {
  document.querySelectorAll('.swiper').forEach((s) => s.swiper && s.swiper.autoplay && s.swiper.autoplay.stop());
  const style = document.createElement('style'); style.textContent = '.hs-slider * { animation: none !important; }';
  document.head.appendChild(style);
}"""
# 프로모션형은 확장이 글 칸과 그림 칸을 나눠 스스로 줄이므로 긴 문구 시험에서 뺀다
FILL_JS = """({ title, description }) => {
  const fill = (el, limit) => { if (el) el.textContent = '가장 긴 문구 시험 '.repeat(limit).slice(0, limit); };
  for (const slide of document.querySelectorAll('.hs-slider__slide:not(.hs-slider__slide--promo)')) {
    fill(slide.querySelector('.hs-slider__title'), title); fill(slide.querySelector('.hs-slider__description'), description);
  }
}"""
# 장은 옆으로 늘어서 있으므로 글의 가로 위치를 배너 안의 자리로 옮겨 화살표와 견준다. 화살표가 감춰진 폭에서는 견줄 것이 없다
MEASURE_JS = """(gap) => [...document.querySelectorAll('.hs-slider__slide')].flatMap((slide, index) => {
  const text = slide.querySelector('.hs-slider__scroll'); const hero = slide.closest('.hs-slider');
  if (!text || !hero || !text.childElementCount) return [];
  const box = hero.getBoundingClientRect(); const overflow = getComputedStyle(text).overflowY;
  if (!box.height) return [];
  const first = text.firstElementChild.getBoundingClientRect(); const last = text.lastElementChild.getBoundingClientRect();
  const shift = box.left - slide.getBoundingClientRect().left;
  const lines = [...text.children].flatMap((el) => { const range = document.createRange(); range.selectNodeContents(el); return [...range.getClientRects()]; });
  const touches = [...hero.querySelectorAll('.hs-slider__arrow')].map((el) => el.getBoundingClientRect()).filter((a) => a.width).flatMap((arrow) =>
    lines.filter((l) => l.width && l.top < arrow.bottom && l.bottom > arrow.top)
      .map((l) => gap + Math.min(arrow.right - l.left - shift, l.right + shift - arrow.left)));
  return [{ slide: index + 1, need: text.scrollHeight, shown: text.clientHeight,
    scrolls: overflow !== 'visible' && text.scrollHeight > text.clientHeight + 1,
    cut: Math.max(0, Math.round(last.bottom - box.bottom), Math.round(box.top - first.top)),
    touch: Math.max(0, ...touches) }];
})"""


def lost_height(item: dict) -> int:
    """글이 가려진 높이. 1px 은 반올림이라 다 보이는 것으로 친다."""
    lost = item["need"] - item["shown"] if item["scrolls"] else item["cut"]
    return lost if lost > 1 else 0


def group_widths(measured: list, amount) -> dict:
    """(창 폭, 장들) 목록을 {장: [(창 폭, 어긋난 양)]} 으로 묶는다. 어느 폭에서나 멀쩡한 장은 빠진다."""
    grouped: dict = {}
    for width, slides in measured:
        for item in slides:
            if amount(item) > 0:
                grouped.setdefault(item["slide"], []).append((width, amount(item)))
    return dict(sorted(grouped.items()))


def width_list(losses: list) -> str:
    return "·".join(str(width) for width, _ in losses) + "px"


def describe_cuts(measured: list) -> list:
    """스크롤되거나 잘린 장을 장마다 한 문장으로 알린다."""
    found = []
    for slide, losses in group_widths(measured, lost_height).items():
        worst_width, worst = max(losses, key=lambda loss: loss[1])
        found.append(f"{slide}장 · 창 폭 {width_list(losses)} 에서 스크롤되거나 잘림(가장 심한 {worst_width}px 에서 {worst}px 가림)")
    return found


def describe_arrows(measured: list) -> list:
    """화살표가 글에 닿은 장을 장마다 한 문장으로 알린다."""
    touched = group_widths(measured, lambda item: item["touch"])
    return [f"{slide}장 · 창 폭 {width_list(losses)}" for slide, losses in touched.items()]


def hero_text_fit(page, width: int) -> dict:
    """창 폭을 바꿔 가며 히어로 글이 다 보이고 화살표와 떨어져 있는지 잰다. 히어로가 없으면 빈 사전이다.

    창 폭과 문구를 바꾸므로 맨 마지막에 부른다.
    """
    if not page.evaluate("() => !!document.querySelector('.hs-slider__scroll')"):
        return {}
    page.evaluate(FREEZE_JS)
    height = page.viewport_size["height"]
    cuts: list = []
    arrows: list = []
    for label in ("", "긴 문구 시험 "):
        if label:
            page.evaluate(FILL_JS, {name: TEXT_LIMITS[name] for name in ("title", "description")})
        measured = []
        for step in FIT_WIDTHS.get(width, (width,)):
            page.set_viewport_size({"width": step, "height": height})
            page.wait_for_timeout(RESIZE_SETTLE_MS)
            measured.append((step, page.evaluate(MEASURE_JS, ARROW_GAP)))
        cuts.extend(label + text for text in describe_cuts(measured))
        arrows.extend(label + text for text in describe_arrows(measured))
    return {"heroCuts": cuts, "heroArrows": arrows}
