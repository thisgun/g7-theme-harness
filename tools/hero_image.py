"""사진 한 장이나 HTML 한 장으로 히어로 배너 그림 두 장(PC 1920×640, 휴대폰 750×1000)을 만든다.

시안의 히어로가 사진이면 사진을 준다. 덮개는 글 쪽에만 깔고 사진은 밝게 둔다.
    PC      바탕을 그 장의 짙은 색으로 채우고 사진을 글 반대쪽 72% 칸에 꽉 채운다. 덮개는 같은 색으로 글 쪽 30%까지
            꽉 차고, 42%에서 74% 농도로 옅어져 66%에서 사라진다. 위 150px 에는 투명 머리 아래 메뉴가 읽히게
            같은 색 띠(74% → 0)를 깐다. 그 밖에는 덮지 않는다.
    휴대폰  사진을 위 420px 칸에 넣고 330px 에서 410px 사이에 바탕색으로 채운다. 글 묶음이 높이 41%(410px)부터
            덮으므로 글은 단색 위에 놓인다. 위 띠는 PC 와 같다.
사진은 칸에 꽉 차게 자른다(CSS object-fit: cover). 어느 쪽을 남길지는 --focus 로 정한다.

히어로에 사진이 없고 모눈·도형·큰 글자로만 되어 있으면 그 바탕만 그린 HTML 을 준다(글과 단추는 배너가 얹으므로 넣지 않는다).
    창을 1920×640 과 750×1000 으로 열어 찍는다. 휴대폰의 배치는 @media (max-width: 750px) 로 나눈다.
    가는 선이 흐려지지 않게 두 배 크기(3840×1280, 1500×2000)로 쓴다. 되풀이하는 움직임이 있으면 0초의 모습을 찍는다
    (같은 HTML 을 hero_video.py 에 주면 그 움직임이 영상이 된다).

사용법:
    python tools/hero_image.py <바탕.html> <출력 앞이름>
    python tools/hero_image.py <사진> <출력 앞이름> --color "#2c1012" [--focus 0.7,0.5] [--text-side left|right]
        <출력 앞이름>-pc.jpg 와 <출력 앞이름>-mobile.jpg 를 쓴다. 명세의 image, image_mobile 에 그 이름을 적는다.
        --color      (사진일 때 꼭) 덮개·바탕 색. 시안 히어로의 짙은 색(그 장의 tint)
        --focus      사진에서 남길 자리(가로,세로 0~1). 기본 0.5,0.5. 피사체가 오른쪽이면 0.7,0.5
        --text-side  배너 글자가 놓이는 쪽(명세의 align). 기본 left. right 면 PC 짜임을 좌우로 뒤집는다

종료 코드: 만들었으면 0, 값이나 파일이 틀리면 1.
"""

from __future__ import annotations

import argparse
import re
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from apply_header import use_utf8_output

PAGE_SUFFIXES = (".html", ".htm")
PAGE_SCALE = 2
PAGE_SETTLE_MS = 400
# 움직이는 바탕을 한 시각에 세운다. 되풀이하는 것만 그 시각으로 옮기고, 한 번 나타나는 연출은 끝난 모습으로 둔다.
# SVG 는 그림마다 시계가 하나라 따로 옮길 수 없으므로, 한 번 나타나는 것이 모두 끝난 시각을 0 으로 삼는다.
# 돌려주는 값은 되풀이하는 것의 수(CSS·WAAPI, SVG 의 animate)
SEEK_JS = """(ms) => {
  const endless = document.getAnimations().filter((a) => {
    if (a.effect.getComputedTiming().endTime === Infinity) return true;
    a.finish();
    return false;
  });
  endless.forEach((a) => { a.pause(); a.currentTime = ms; });
  const isEndless = (a) => a.getAttribute('repeatCount') === 'indefinite' || a.getAttribute('repeatDur') === 'indefinite';
  const known = (read) => { try { return read(); } catch { return 0; } };
  const settled = (a) => known(() => a.getStartTime()) + (isEndless(a) ? 0 : known(() => a.getSimpleDuration()) * (parseFloat(a.getAttribute('repeatCount')) || 1));
  const drawings = [...document.querySelectorAll('svg')].filter((svg) => !svg.ownerSVGElement)
    .map((svg) => [svg, [...svg.querySelectorAll('animate, animateTransform, animateMotion, set')]]).filter(([, parts]) => parts.length);
  drawings.forEach(([svg, parts]) => { svg.settledAt ??= Math.max(...parts.map(settled)); svg.pauseAnimations(); svg.setCurrentTime(svg.settledAt + ms / 1000); });
  return endless.length + drawings.filter(([, parts]) => parts.some(isEndless)).length;
}"""
PC_W, PC_H = 1920, 640
MOB_W, MOB_H = 750, 1000
PHOTO_SHARE = 0.72
SIDE_STOPS = ((0.0, 1.0), (0.30, 1.0), (0.42, 0.74), (0.66, 0.0), (1.0, 0.0))
TOP_BAND = 150
TOP_SHADE = 0.74
MOB_PHOTO_H = 420
MOB_FADE_TOP = 330
MOB_TEXT_TOP = 410
QUALITY = 86
MAX_BYTES = 2 * 1024 * 1024
TEXT_SIDES = ("left", "right")
HEX_COLOR = re.compile(r"^#([0-9a-fA-F]{6})$")


class HeroImageError(Exception):
    pass


def parse_color(value: str) -> tuple:
    match = HEX_COLOR.match(value)
    if not match:
        raise HeroImageError(f"--color 는 #RRGGBB 꼴이어야 합니다: {value!r}")
    code = match.group(1)
    return tuple(int(code[i:i + 2], 16) for i in (0, 2, 4))


def parse_focus(value: str, name: str = "--focus") -> tuple:
    try:
        x, y = (float(part) for part in value.split(","))
    except ValueError:
        raise HeroImageError(f"{name} 는 가로,세로 두 수(0~1)여야 합니다: {value!r}") from None
    if not (0 <= x <= 1 and 0 <= y <= 1):
        raise HeroImageError(f"{name} 의 두 수는 0~1 이어야 합니다: {value!r}")
    return x, y


def cover(photo: Image.Image, width: int, height: int, focus: tuple) -> Image.Image:
    """사진을 칸에 꽉 채워 자른다(object-fit: cover, object-position: focus)."""
    scale = max(width / photo.width, height / photo.height)
    resized = photo.resize((round(photo.width * scale), round(photo.height * scale)), Image.LANCZOS)
    left = round((resized.width - width) * focus[0])
    top = round((resized.height - height) * focus[1])
    return resized.crop((left, top, left + width, top + height))


def ramp(position: float, stops: tuple) -> float:
    """구간마다 곧게 잇는 농도 — stops 는 (위치 0~1, 농도 0~1)."""
    for (x0, a0), (x1, a1) in zip(stops, stops[1:]):
        if x0 <= position <= x1:
            return a0 if x1 == x0 else a0 + (a1 - a0) * (position - x0) / (x1 - x0)
    return stops[-1][1]


def layer(color: tuple, size: tuple, alphas: list, horizontal: bool) -> Image.Image:
    """한 줄의 농도(alphas)를 가로(또는 세로)로 펼친 color 판."""
    strip = Image.new("L", (len(alphas), 1) if horizontal else (1, len(alphas)))
    strip.putdata([round(255 * a) for a in alphas])
    plate = Image.new("RGBA", size, (*color, 255))
    plate.putalpha(strip.resize(size, Image.NEAREST))
    return plate


def top_band(color: tuple, size: tuple) -> Image.Image:
    return layer(color, size, [TOP_SHADE * max(0.0, 1 - y / TOP_BAND) for y in range(size[1])], horizontal=False)


def wide(photo: Image.Image, color: tuple, focus: tuple) -> Image.Image:
    """글이 왼쪽인 PC 그림. 글이 오른쪽이면 호출하는 쪽이 사진과 결과를 뒤집는다."""
    canvas = Image.new("RGBA", (PC_W, PC_H), (*color, 255))
    left = PC_W - round(PC_W * PHOTO_SHARE)
    canvas.paste(cover(photo, PC_W - left, PC_H, focus).convert("RGBA"), (left, 0))
    side = layer(color, (PC_W, PC_H), [ramp(x / PC_W, SIDE_STOPS) for x in range(PC_W)], horizontal=True)
    return Image.alpha_composite(Image.alpha_composite(canvas, side), top_band(color, (PC_W, PC_H)))


def phone(photo: Image.Image, color: tuple, focus: tuple) -> Image.Image:
    canvas = Image.new("RGBA", (MOB_W, MOB_H), (*color, 255))
    canvas.paste(cover(photo, MOB_W, MOB_PHOTO_H, focus).convert("RGBA"), (0, 0))
    span = MOB_TEXT_TOP - MOB_FADE_TOP
    fade = layer(color, (MOB_W, MOB_H), [min(1.0, max(0.0, (y - MOB_FADE_TOP) / span)) for y in range(MOB_H)], horizontal=False)
    return Image.alpha_composite(Image.alpha_composite(canvas, fade), top_band(color, (MOB_W, MOB_H)))


def open_photo(path: Path) -> Image.Image:
    try:
        with Image.open(path) as image:
            return image.convert("RGB")
    except FileNotFoundError:
        raise HeroImageError(f"사진 파일이 없습니다: {path}") from None
    except UnidentifiedImageError:
        raise HeroImageError(f"사진 파일을 그림으로 읽지 못했습니다: {path}") from None


def save(image: Image.Image, path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(path, quality=QUALITY, optimize=True)
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise HeroImageError(f"{path.name} 이 2MB 를 넘습니다({size} 바이트). 사진이면 줄이고, HTML 이면 무늬를 단순하게 해서 다시 만든다")
    return size


def compose(photo: Image.Image, color: tuple, focus: tuple, text_side: str) -> dict:
    """배너 그림 두 장. 영상의 첫 장면도 이 그림과 같아야 한다(hero_video)."""
    if text_side == "right":
        pc = ImageOps.mirror(wide(ImageOps.mirror(photo), color, (1 - focus[0], focus[1])))
    else:
        pc = wide(photo, color, focus)
    return {"pc": pc, "mobile": phone(photo, color, focus)}


def make(photo_path: Path, prefix: Path, color: tuple, focus: tuple, text_side: str) -> list:
    photo = open_photo(photo_path)
    lines = []
    for suffix, image in compose(photo, color, focus, text_side).items():
        path = prefix.with_name(f"{prefix.name}-{suffix}.jpg")
        lines.append(f"{path} {image.width}×{image.height} {save(image, path)} 바이트")
    slot = round(PC_W * PHOTO_SHARE)
    if photo.width < slot or photo.height < PC_H:
        lines.append(f"참고: 사진({photo.width}×{photo.height})이 PC 사진 칸({slot}×{PC_H})보다 작아 늘려 썼다")
    return lines


def draw(page_path: Path, prefix: Path) -> list:
    """HTML 로 그린 바탕을 두 크기로 찍는다."""
    if not page_path.is_file():
        raise HeroImageError(f"HTML 파일이 없습니다: {page_path}")
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        raise HeroImageError("HTML 을 찍으려면 Playwright 가 필요합니다(pip install playwright, playwright install chromium)") from None
    lines = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for suffix, width, height in (("pc", PC_W, PC_H), ("mobile", MOB_W, MOB_H)):
                page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=PAGE_SCALE)
                page.goto(page_path.resolve().as_uri())
                page.wait_for_timeout(PAGE_SETTLE_MS)
                page.evaluate(SEEK_JS, 0)
                image = Image.open(BytesIO(page.screenshot()))
                path = prefix.with_name(f"{prefix.name}-{suffix}.jpg")
                lines.append(f"{path} {image.width}×{image.height} {save(image, path)} 바이트")
            browser.close()
    except Error as error:
        raise HeroImageError(f"HTML 을 찍지 못했습니다: {error}") from None
    return lines


def main(argv: list | None = None) -> int:
    use_utf8_output()
    parser = argparse.ArgumentParser(description="사진이나 HTML 한 장으로 히어로 배너 그림(PC·휴대폰)을 만든다")
    parser.add_argument("photo", type=Path, help="사진 파일, 또는 바탕을 그린 .html 파일")
    parser.add_argument("prefix", type=Path, help="출력 앞이름(<앞이름>-pc.jpg, <앞이름>-mobile.jpg)")
    parser.add_argument("--color", help="덮개·바탕 색 #RRGGBB(사진일 때 꼭 준다)")
    parser.add_argument("--focus", default="0.5,0.5", help="사진에서 남길 자리 가로,세로(0~1)")
    parser.add_argument("--text-side", default="left", help="배너 글자가 놓이는 쪽: left | right")
    args = parser.parse_args(argv)
    try:
        if args.photo.suffix.lower() in PAGE_SUFFIXES:
            print("\n".join(draw(args.photo, args.prefix)))
            return 0
        if not args.color:
            raise HeroImageError("사진으로 만들 때는 --color 가 필요합니다(시안 히어로에서 글 뒤에 깔린 색)")
        color = parse_color(args.color)
        focus = parse_focus(args.focus)
        if args.text_side not in TEXT_SIDES:
            raise HeroImageError(f"--text-side 는 {TEXT_SIDES} 중 하나여야 합니다: {args.text_side!r}")
        for line in make(args.photo, args.prefix, color, focus, args.text_side):
            print(line)
    except HeroImageError as error:
        print(f"오류: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
