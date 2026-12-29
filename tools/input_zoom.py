"""휴대폰에서 누르면 화면이 확대되는 입력 칸 찾기 — check_site.py 가 쓴다.

아이폰은 글자가 16px 보다 작은 입력 칸을 누르면 화면을 확대하고, 다 쓴 뒤에도 되돌리지 않는다. 화면을 누르기 전에는 티가 나지 않아 크기로 찾는다.
닫힌 서랍의 검색 칸처럼 아직 보이지 않는 칸도 열면 같으므로 함께 본다. 본문 스타일(apply_body.py)이 글자 크기 클래스(text-sm, text-xs)가 붙은 칸을
휴대폰 폭에서 16px 로 올린다. 부모에게서 작은 크기를 물려받은 칸은 그 칸에 직접 정한다. 누를 수 없는(disabled) 칸은 뺀다.
"""

from __future__ import annotations

PHONE_MAX_WIDTH = 767
MIN_INPUT_PX = 16
FOUND_LIMIT = 8

MEASURE_JS = """([minPx, limit]) => {
  const NOT_TYPED = /^(checkbox|radio|hidden|file|range|color|submit|button|reset|image)$/;
  const nameOf = (el) => el.id || el.name || el.getAttribute('aria-label') || el.placeholder || el.className.toString().split(' ')[0] || el.type;
  return [...new Set([...document.querySelectorAll('input, select, textarea')]
    .filter((el) => !el.disabled && !NOT_TYPED.test(el.type) && parseFloat(getComputedStyle(el).fontSize) < minPx)
    .map((el) => nameOf(el).trim().slice(0, 30) + ' ' + Math.round(parseFloat(getComputedStyle(el).fontSize)) + 'px'))].slice(0, limit);
}"""


def input_zoom(page, width: int) -> dict:
    """휴대폰 폭에서만 잰다. 태블릿과 PC 는 입력 칸을 눌러도 확대하지 않는다."""
    return {"zoomingInputs": page.evaluate(MEASURE_JS, [MIN_INPUT_PX, FOUND_LIMIT])} if width <= PHONE_MAX_WIDTH else {}
