"""히어로 글이 머리 로고와 같은 선에서 시작하는지 화면에서 잰다(check_site 가 쓴다).

어긋나는 까닭은 두 가지고 고치는 곳이 다르다. 배너에 저장된 「글 가로 위치」 값은 글 상자의 왼쪽 바깥 여백으로만 나타나므로,
그 여백을 뺀 나머지가 테마가 만든 어긋남이다. 앞은 배너를 고칠 운영자의 일, 뒤는 테마의 일이다.
"""

from __future__ import annotations

# 이보다 덜 어긋나면 같은 선으로 본다
LINE_TOLERANCE = 4
# 이 값까지는 로고 선을 노리다 살짝 밀린 것으로, 넘으면 글을 일부러 가운데나 오른쪽에 둔 것으로 본다
NUDGE_LIMIT = 20
# 로고가 화면 왼쪽 1/4 안에 없으면(가운데 로고) 맞출 선이 없다
LOGO_SIDE = 0.25

# 전체 폭 배너의 왼쪽 정렬 글만 잰다. 본문 폭 배너는 상자 안쪽 여백이, 프로모션형은 확장의 배치가 글 자리를 정한다.
# 장은 옆으로 늘어서 있으므로 장의 왼쪽 끝에서 잰 거리를 배너의 왼쪽 끝에 더한다
MEASURE_JS = """(logoSide) => {
  const box = (el) => el.getBoundingClientRect();
  const logo = [...document.querySelectorAll('.g7-site-header a[href="/"]')].filter((el) => el.querySelector('img, span') && box(el).width > 2)
    .map((el) => box(el).left)[0];
  if (logo === undefined || logo > innerWidth * logoSide) return [];
  const freeze = document.createElement('style'); freeze.textContent = '.hs-slider * { animation: none !important; }'; document.head.appendChild(freeze);
  const measured = [...document.querySelectorAll('.hs-slider--full .hs-slider__slide')].flatMap((slide, index) => {
    const area = slide.querySelector('.hs-slider__textbox'); const text = slide.querySelector('.hs-slider__scroll');
    if (!area || !text || slide.matches('.hs-slider__slide--promo') || slide.closest('.hs-slider--promo')) return [];
    const lines = [...text.children].filter((el) => ['left', 'start'].includes(getComputedStyle(el).textAlign)).flatMap((el) => {
      const range = document.createRange(); range.selectNodeContents(el); return [...range.getClientRects()].filter((r) => r.width); });
    if (!lines.length) return [];
    const hero = slide.closest('.hs-slider'); const style = getComputedStyle(area);
    const shift = parseFloat(style.marginLeft) || 0;
    return [{ slide: index + 1, phone: hero.matches('.hs-slider--mobile'), value: Number(style.getPropertyValue('--hs-tx')) || 0, shift,
      rest: Math.min(...lines.map((r) => r.left)) - box(slide).left + box(hero).left - shift - logo }];
  });
  freeze.remove();
  return measured;
}"""


def judge_align(measured: list) -> dict:
    """잰 장들을 테마가 고칠 것(heroOffLine)과 배너 값을 고칠 것(heroNudged)으로 나눈다. 일부러 옮긴 글은 둘 다 아니다."""
    placed = [item for item in measured if item["value"] <= NUDGE_LIMIT]
    return {
        "heroOffLine": [
            f"{item['slide']}장 · 로고보다 {abs(round(item['rest']))}px {'안쪽' if item['rest'] > 0 else '바깥쪽'}"
            for item in placed if abs(item["rest"]) > LINE_TOLERANCE
        ],
        "heroNudged": [
            f"{item['slide']}장 · {'휴대폰' if item['phone'] else 'PC'} 글 가로 위치 {item['value']:g}"
            for item in placed if item["shift"] > LINE_TOLERANCE
        ],
    }


def hero_align(page) -> dict:
    """배너의 모든 장에서 글이 시작하는 선을 머리 로고와 견준다. 배너나 왼쪽 로고가 없으면 빈 목록이다."""
    return judge_align(page.evaluate(MEASURE_JS, LOGO_SIDE))
