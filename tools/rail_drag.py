"""가로 상품 줄이 PC 에서 마우스로 끌리는지 화면에서 끌어 본다(check_site 가 쓴다).

휴대폰의 손가락 넘기기와 달리 마우스 끌기는 브라우저가 해 주지 않는다. 단추만 있으면 코드로는 멀쩡해 보이므로 직접 끌어 본다.
끌고 놓은 자리의 상품이 열리는지도 함께 본다.
"""

from __future__ import annotations

# 이 폭부터 마우스로 쓰는 화면으로 본다
MOUSE_WIDTH = 1024
# 한 화면에서 끌어 볼 줄의 수(같은 부품이라 몇 개만 봐도 된다)
RAIL_LIMIT = 3
# 끄는 거리(카드 한 장 폭에 대한 비)와, 넘어갔다고 볼 가장 짧은 거리
DRAG_RATIO = 1.1
MOVED_RATIO = 0.5
DRAG_STEPS = 12
# 놓은 뒤 카드 자리에 맞춰 멈추기를 기다린다
SETTLE_MS = 900
SCROLL_SETTLE_MS = 400

RAIL = "[data-product-rail-track]"
# 넘칠 카드가 있는 줄만 끌어 본다. 끌 자리는 두 번째로 보이는 카드의 사진 위(링크 위)로 잡는다
PREPARE_JS = """([selector, index]) => {
  const track = document.querySelectorAll(selector)[index]; const cards = [...track.children];
  if (cards.length < 2) return null;
  track.scrollIntoView({ block: 'center', behavior: 'instant' });
  const view = track.parentElement.getBoundingClientRect(); const last = cards.at(-1).getBoundingClientRect();
  if (!view.width || last.right <= view.right + 1) return null;
  const width = cards[0].getBoundingClientRect().width; const card = cards[1].getBoundingClientRect();
  return { left: cards[0].getBoundingClientRect().left, width, x: card.left + card.width / 2, y: card.top + Math.min(card.height, width) * 0.4,
    title: ([...(track.closest('section')?.querySelectorAll('h2, h3') || [])].find((el) => !track.contains(el))?.textContent || '').trim() };
}"""
LEFT_JS = "([selector, index]) => document.querySelectorAll(selector)[index]?.children[0]?.getBoundingClientRect().left ?? null"


def judge_drag(spot: dict, left_after, opened: bool, order: int) -> list:
    """끌기 전후의 첫 카드 자리로 판정한다. 끈 만큼 왼쪽으로 가야 하고, 다른 화면이 열리면 안 된다."""
    name = f"{order}번째 줄" + (f" 「{spot['title']}」" if spot.get("title") else "")
    if opened or left_after is None:
        return [f"{name} · 끌었더니 상품 화면이 열림"]
    if spot["left"] - left_after < spot["width"] * MOVED_RATIO:
        return [f"{name} · 끌어도 넘어가지 않음"]
    return []


def rail_drag(page, width: int) -> dict:
    """넘칠 카드가 있는 줄을 왼쪽으로 한 장 끌어 본다. 좁은 폭이거나 그런 줄이 없으면 빈 목록이다. 화면이 넘어가면 거기서 멈춘다."""
    if width < MOUSE_WIDTH:
        return {"railStuck": []}
    # 앞선 검사가 창 폭을 바꿔 두었을 수 있다
    page.set_viewport_size({"width": width, "height": page.viewport_size["height"]})
    found: list = []
    address = page.url
    for index in range(min(page.locator(RAIL).count(), RAIL_LIMIT)):
        page.evaluate(PREPARE_JS, [RAIL, index])
        page.wait_for_timeout(SCROLL_SETTLE_MS)
        spot = page.evaluate(PREPARE_JS, [RAIL, index])
        if spot is None:
            continue
        page.mouse.move(spot["x"], spot["y"])
        page.mouse.down()
        page.mouse.move(spot["x"] - spot["width"] * DRAG_RATIO, spot["y"], steps=DRAG_STEPS)
        page.mouse.up()
        page.wait_for_timeout(SETTLE_MS)
        opened = page.url != address
        found += judge_drag(spot, None if opened else page.evaluate(LEFT_JS, [RAIL, index]), opened, index + 1)
        if opened:
            break
    return {"railStuck": found}
