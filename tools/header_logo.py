"""홈의 머리 로고가 배너와 페이지 바탕에서 잘 보이는지 화면에서 잰다(check_site 가 쓴다).

머리는 맨 위 배너 위에서 투명해지므로 로고가 읽히는지는 화면 테마가 아니라 배너 그림이 정한다. 그래서 배너의 모든 장과
스크롤한 뒤를, 밝은 화면과 어두운 화면에서 한 번씩 본다. 로고를 지운 화면과 견줘 달라진 픽셀이 로고이고, 그 자리의 대비를 잰다.
"""

from __future__ import annotations

import base64

# 그림 요소의 대비 기준(WCAG 1.4.11). 로고 픽셀 가운데 뚜렷한 쪽 1/4 도 이 값에 못 미치면 바탕에 묻힌 것으로 본다
LOGO_CONTRAST = 3.0
SLIDE_SETTLE_MS = 700
THEME_SETTLE_MS = 250
SCROLL_DISTANCE = 1200

THEMES = ((False, "밝은 화면"), (True, "어두운 화면"))

SLIDES_JS = "() => { const s = document.querySelector('.hs-slider__track')?.swiper; return s ? s.slides.length : 1; }"
GOTO_JS = """(index) => { window.scrollTo({ top: 0, behavior: 'instant' });
  const s = document.querySelector('.hs-slider__track')?.swiper; if (!s) return;
  if (s.autoplay) s.autoplay.stop(); if (s.params.loop) s.slideToLoop(index, 0); else s.slideTo(index, 0); }"""
IS_DARK_JS = "() => document.documentElement.classList.contains('dark')"
THEME_JS = "(dark) => document.documentElement.classList.toggle('dark', dark)"
SCROLL_JS = "(top) => window.scrollTo({ top, behavior: 'instant' })"
# 보이는 머리의 로고 링크 — 보이는 것이 그림인지, 감춰 둔 다른 로고가 있는지도 함께 돌려준다
LOCATE_JS = """() => {
  const shown = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 2 && r.height > 2 && s.visibility !== 'hidden'; };
  const link = [...document.querySelectorAll('.g7-site-header a[href="/"]')].find((el) => shown(el) && el.querySelector('img, span'));
  if (!link) return null;
  const box = link.getBoundingClientRect(); 
  link.dataset.g7CheckLogo = '';
  return { image: [...link.querySelectorAll('img')].some(shown), spare: [...link.children].some((el) => getComputedStyle(el).display === 'none'),
    clip: { x: Math.max(0, box.left), y: Math.max(0, box.top), width: Math.min(box.width, innerWidth - Math.max(0, box.left)), height: box.height } };
}"""
HIDE_JS = "(on) => document.querySelectorAll('[data-g7-check-logo]').forEach((el) => { el.style.opacity = on ? '0' : ''; })"
# 보이는 로고와 감춘 로고를 맞바꾼다. 다시 부르면 되돌린다
SWAP_JS = """(on) => document.querySelectorAll('[data-g7-check-logo] > *').forEach((el) => {
  el.style.display = on ? (getComputedStyle(el).display === 'none' ? 'block' : 'none') : ''; })"""
MEASURE_JS = """async ([withLogo, without]) => {
  const pixels = async (png) => { const image = new Image(); image.src = 'data:image/png;base64,' + png; await image.decode();
    const canvas = document.createElement('canvas'); canvas.width = image.width; canvas.height = image.height;
    const context = canvas.getContext('2d', { willReadFrequently: true }); context.drawImage(image, 0, 0);
    return context.getImageData(0, 0, canvas.width, canvas.height).data; };
  const [a, b] = [await pixels(withLogo), await pixels(without)];
  const channel = (v) => { const x = v / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); };
  const luminance = (d, i) => 0.2126 * channel(d[i]) + 0.7152 * channel(d[i + 1]) + 0.0722 * channel(d[i + 2]);
  const ratios = [];
  for (let i = 0; i < Math.min(a.length, b.length); i += 4) {
    if (Math.max(Math.abs(a[i] - b[i]), Math.abs(a[i + 1] - b[i + 1]), Math.abs(a[i + 2] - b[i + 2])) < 8) continue;
    const [hi, lo] = [luminance(a, i), luminance(b, i)].sort((x, y) => y - x); ratios.push((hi + 0.05) / (lo + 0.05));
  }
  ratios.sort((x, y) => x - y);
  return ratios.length ? ratios[Math.floor(ratios.length * 0.75)] : 1;
}"""


def capture(page, clip: dict) -> str:
    return base64.b64encode(page.screenshot(clip=clip)).decode("ascii")


def contrast_of(page, clip: dict) -> float:
    shown = capture(page, clip)
    page.evaluate(HIDE_JS, True)
    hidden = capture(page, clip)
    page.evaluate(HIDE_JS, False)
    return page.evaluate(MEASURE_JS, [shown, hidden])


def measure_logo(page) -> dict | None:
    """지금 보이는 로고의 대비. 묻혔고 감춰 둔 로고가 있으면 그것의 대비(spareContrast)도 잰다. 로고 링크가 없으면 None 이다."""
    logo = page.evaluate(LOCATE_JS)
    if not logo:
        return None
    contrast = contrast_of(page, logo["clip"])
    spare_contrast = 0.0
    if contrast < LOGO_CONTRAST and logo["spare"]:
        page.evaluate(SWAP_JS, True)
        spare_contrast = contrast_of(page, page.evaluate(LOCATE_JS)["clip"])
        page.evaluate(SWAP_JS, False)
    return {"image": logo["image"], "contrast": contrast, "spareContrast": spare_contrast}


def judge_logo(measured: list) -> dict:
    """(자리, 화면, 잰 값) 목록에서 묻힌 로고를 골라 테마가 고칠 것과 운영자가 등록할 것으로 나눈다.

    감춰 둔 로고가 더 잘 보이면 로고를 잘못 고른 것이고, 글자 로고는 색을 테마가 정하므로 테마의 일이다. 그 밖의 로고 그림은
    바꿔 끼울 것이 없으므로 운영자가 그 바탕에 맞는 그림을 등록해야 한다.
    """
    found: dict = {"faintLogos": [], "faintLogoImages": []}
    for place, theme, item in measured:
        if item["contrast"] >= LOGO_CONTRAST:
            continue
        is_theme_fault = not item["image"] or item["spareContrast"] > item["contrast"]
        found["faintLogos" if is_theme_fault else "faintLogoImages"].append(f"{place} · {theme} · 대비 {item['contrast']:.1f}")
    return found


def header_logo(page) -> dict:
    """배너의 장마다, 그리고 스크롤한 뒤에 두 화면 테마로 머리 로고의 대비를 잰다. 끝나면 테마와 스크롤을 되돌린다."""
    was_dark = page.evaluate(IS_DARK_JS)
    count = page.evaluate(SLIDES_JS)
    measured: list = []

    def look(place: str) -> None:
        for dark, theme in THEMES:
            page.evaluate(THEME_JS, dark)
            page.wait_for_timeout(THEME_SETTLE_MS)
            item = measure_logo(page)
            if item:
                measured.append((place, theme, item))

    for index in range(count):
        page.evaluate(GOTO_JS, index)
        page.wait_for_timeout(SLIDE_SETTLE_MS)
        look(f"배너 {index + 1}장 위" if page.evaluate("() => document.documentElement.hasAttribute('data-header-overlay-active')") else "맨 위")
    page.evaluate(SCROLL_JS, SCROLL_DISTANCE)
    page.wait_for_timeout(SLIDE_SETTLE_MS)
    look("스크롤한 뒤")
    page.evaluate(SCROLL_JS, 0)
    page.evaluate(THEME_JS, was_dark)
    return judge_logo(measured)
