"""사진 한 장이나 움직이는 HTML 한 장으로 히어로 배너 영상 두 개(PC 1920×640, 휴대폰 750×1000)를 만든다.

사진을 두고 천천히 다가가는 카메라, 지나가는 빛, 업종에 맞는 효과 하나를 계산으로 그린다. 사진에 없던 물건이나 사람은 생기지 않는다.
짜임과 덮개는 hero_image.py 와 같고, 첫 장면이 그 도구가 만든 배너 그림과 같다(그림에서 영상으로 바뀔 때 튀지 않는다).
효과는 사진 칸 안, 덮개 아래에만 그려서 글이 놓이는 자리는 처음부터 끝까지 한 색이다. 소리는 없다.

시안의 히어로가 스스로 움직이는 그림(흐르는 관, 도는 톱니, 떠다니는 도형)이면 배너 그림을 뽑은 그 HTML 을 그대로 준다.
CSS 나 SVG(animate)로 끝없이 되풀이하는 움직임을 장면마다 세워 찍는다. 첫 장면이 hero_image.py 의 그림과 같다.
--seconds 를 되풀이 한 바퀴의 길이(여러 개면 모두가 제자리로 오는 길이)로 준다. 사진용 옵션은 쓰지 않는다.

사용법(그림을 먼저 만들고, 사진·색·초점·글 쪽을 같은 값으로 준다):
    python tools/hero_image.py <사진> <출력 앞이름> --color "#2c1012" [--focus 0.7,0.5] [--text-side left|right]
    python tools/hero_video.py <사진> <출력 앞이름> --color "#2c1012" [--focus 0.7,0.5] [--text-side left|right]
                               [--effect light|steam|powder|none] [--subject 0.7,0.6] [--seconds 7] [--zoom 0.06] [--loop]
    python tools/hero_image.py <바탕.html> <출력 앞이름>
    python tools/hero_video.py <바탕.html> <출력 앞이름> --seconds 6.5
        <출력 앞이름>-pc.mp4 와 <출력 앞이름>-mobile.mp4 를 쓴다. 배너 명세의 video, video_mobile 에 그 이름을 적는다.
        --effect     light   떠다니는 빛 알갱이와 넓은 빛(기본. 병원·운동·미용·숙소처럼 밝고 차분한 곳)
                     steam   피사체에서 오르는 김(찻집·커피·식당·온천)
                     powder  내려앉는 고운 가루(제과점·디저트)
                     none    카메라만 움직인다
                     김과 가루는 희어서 어두운 사진에서 보이고, 밝은 사진에서는 거의 보이지 않는다
        --subject    원본 사진에서 피사체의 자리(가로,세로 0~1). 카메라가 다가가는 곳이고 김이 오르는 곳이다. 기본 0.5,0.5.
                     김이면 그릇의 가운데가 아니라 김이 나오는 윗면을 준다
        --seconds    길이(3~15). 기본 7
        --zoom       끝까지 다가가는 정도(0~0.15). 기본 0.06
        --loop       끝을 처음과 같게 만든다. 배너가 한 장뿐이면 영상이 되풀이되므로 준다. 여러 장이면 끝난 뒤 다음 장으로 넘어가서 필요 없다

필요한 것: pip install pillow numpy av (HTML 이면 playwright 도)
종료 코드: 만들었으면 0, 값이나 파일이 틀리면 1.
"""

from __future__ import annotations

import argparse
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from importlib.util import find_spec
from io import BytesIO
from itertools import chain
from multiprocessing import get_context
from pathlib import Path

from PIL import Image

import hero_image as hi
from apply_header import use_utf8_output

try:
    import av
    import numpy as np
except ImportError:
    av = np = None

EFFECTS = ("light", "steam", "powder", "none")
FPS = 30
SECONDS_RANGE = (3, 15)
ZOOM_RANGE = (0, 0.15)
SUPERSAMPLE = 2  # 사진을 두 배로 뽑아 두고 줄여 써야 느리게 다가갈 때 떨리지 않는다
FADE_SECONDS = 1.2  # 효과가 나타나는(되풀이면 사라지는 데도) 시간
SEED = 7
GLOW_STRENGTH = {"light": 0.45, "steam": 0.12, "powder": 0.16}
GLOW_TINT = (1.15, 1.0, 0.8)
PARTICLE_COLOR = {"light": (255, 244, 220), "powder": (255, 250, 240)}
STEAM_COLOR = (255, 252, 247)
STEAM_CELL = 4  # 김은 흐릿하므로 1/4 크기로 그려 늘린다
STEAM_STRANDS = 5
STEAM_OPACITY = 0.6
MATCH_LIMIT = 3.0  # 첫 장면과 배너 그림의 평균 차이(0~255)가 이보다 크면 다른 그림으로 본다
# 끝 장면과 첫 장면에서 색이 24 넘게 다른 칸이 1만 칸에 둘을 넘으면 되풀이할 때 튄다. 평균으로 재면 작은 점만 움직이는 그림을 놓친다
LOOP_STEP, LOOP_SHARE = 24, 0.0002
HEAVY_BYTES = 3 * 1024 * 1024
ENCODER = {
    "crf": "20", "preset": "slow", "profile": "high",
    # 색 규격을 적지 않으면 브라우저가 다른 규격으로 읽어 그림과 색이 어긋난다
    "x264-params": "colorprim=bt709:transfer=bt709:colormatrix=bt709:range=tv",
}


@dataclass(frozen=True)
class Options:
    color: tuple
    focus: tuple = (0.5, 0.5)
    text_side: str = "left"
    effect: str = "light"
    subject: tuple = (0.5, 0.5)
    seconds: float = 7
    zoom: float = 0.06
    loop: bool = False


def smooth(value):
    value = np.clip(value, 0, 1)
    return value * value * (3 - 2 * value)


def cloud(rng, height: int, width: int, softness: float):
    """위아래와 양옆이 이어지는 구름무늬(0~1). softness 가 클수록 잔결이 적다."""
    fy, fx = np.fft.fftfreq(height)[:, None] * height, np.fft.rfftfreq(width)[None] * width
    distance = np.hypot(fy, fx)
    distance[0, 0] = 1
    spectrum = np.fft.rfft2(rng.standard_normal((height, width))) / distance**softness
    spectrum[0, 0] = 0
    field = np.fft.irfft2(spectrum, s=(height, width))
    return np.clip(field / (field.std() * 4) + 0.5, 0, 1).astype(np.float32)


def sample(field, y, x):
    """이어지는 무늬를 소수 자리에서 읽는다."""
    height, width = field.shape
    fy, fx = y - np.floor(y), x - np.floor(x)
    y0, x0 = np.floor(y).astype(np.int32), np.floor(x).astype(np.int32)
    top = field[y0 % height, x0 % width] * (1 - fx) + field[y0 % height, (x0 + 1) % width] * fx
    low = field[(y0 + 1) % height, x0 % width] * (1 - fx) + field[(y0 + 1) % height, (x0 + 1) % width] * fx
    return top * (1 - fy) + low * fy


class Particles:
    """가루(내려앉음)와 빛 알갱이(천천히 떠오름)."""

    def __init__(self, effect: str, width: int, height: int, rng) -> None:
        self.width, self.height, unit = width, height, height / 640
        falling = effect == "powder"
        count = int((260 if falling else 46) * width / 1382)
        depth = rng.random(count) ** 1.6
        self.x, self.y = rng.random(count) * width, rng.random(count) * height
        self.phase, self.pace = rng.random(count) * math.tau, 0.5 + 0.9 * rng.random(count)
        self.sway = (6 + 14 * rng.random(count)) * unit
        self.speed = (26 + 60 * depth) * unit if falling else -(5 + 13 * depth) * unit
        self.radius = ((0.7 + 1.7 * depth) if falling else (1.6 + 7 * depth)) * max(unit, 0.75)
        self.opacity = 0.35 + 0.5 * rng.random(count) if falling else (0.5 - 0.3 * depth) * (0.6 + 0.4 * rng.random(count))
        self.twinkle = 0.0 if falling else 0.45
        if falling:  # 몇 알은 카메라 가까이에서 흐리게 지나간다
            near = rng.random(count) < 0.07
            self.radius[near] *= 3.2
            self.opacity[near] *= 0.28
        self.margin = float(self.radius.max()) * 3 + 2

    def density(self, t: float):
        plate = np.zeros((self.height, self.width), np.float32)
        margin = self.margin
        ys = (self.y + self.speed * t) % (self.height + 2 * margin) - margin
        xs = (self.x + self.sway * np.sin(self.pace * t + self.phase) + margin) % (self.width + 2 * margin) - margin
        opacity = self.opacity * (1 - self.twinkle * (0.5 + 0.5 * np.sin(1.3 * self.pace * t + 2 * self.phase)))
        for x, y, radius, alpha in zip(xs, ys, self.radius, opacity):
            reach = int(radius * 3 + 2)
            left, right = max(int(x) - reach, 0), min(int(x) + reach + 1, self.width)
            top, bottom = max(int(y) - reach, 0), min(int(y) + reach + 1, self.height)
            if left >= right or top >= bottom:
                continue
            across = np.exp(-((np.arange(left, right) - x) ** 2) / (2 * radius * radius))
            down = np.exp(-((np.arange(top, bottom) - y) ** 2) / (2 * radius * radius))
            plate[top:bottom, left:right] += alpha * np.outer(down, across)
        return np.clip(plate, 0, 0.9)


class Steam:
    """피사체 자리에서 나와 구불거리며 오르는 김 가닥들. 위로 갈수록 넓게 퍼지고 옅어진다."""

    def __init__(self, width: int, height: int, source: tuple, rng) -> None:
        self.size = (width, height)
        rows, cols = height // STEAM_CELL, width // STEAM_CELL
        self.y, self.x = np.mgrid[0:rows, 0:cols].astype(np.float32) * (160 / rows)
        self.source_x, source_y = (place / STEAM_CELL * 160 / rows for place in source)
        self.up = np.clip((source_y - self.y) / 160, 0, 1)  # 피사체에서 올라온 높이(1 은 사진 높이만큼)
        self.fade = smooth((source_y - self.y) / 160 / 0.14) * (1 - smooth(self.up / 0.8))
        self.mist = cloud(rng, 256, 256, 1.9)
        spread = np.linspace(-1, 1, STEAM_STRANDS)
        self.strands = [
            # (퍼지는 쪽, 흔들림의 위상 둘, 무늬를 읽을 자리, 짙은 가장자리의 방향)
            (float(side), *(float(value) for value in rng.random(2) * math.tau), float(rng.random() * 256), 1 if number % 2 else -1)
            for number, side in enumerate(spread)
        ]

    def strand(self, t: float, side: float, phase: float, second: float, place: float, edge: int):
        up = self.up
        sway = (2 + 26 * up) * np.sin(9 * up - 1.5 * t + phase) + (1 + 9 * up) * np.sin(21 * up - 2.6 * t + second)
        ragged = (sample(self.mist, self.y * 0.9 + 24 * t, self.x * 0.9 + place) - 0.5) * (3 + 34 * up)
        away = (self.x - self.source_x - side * (13 + 24 * up) - sway - ragged) * edge
        # 한쪽은 또렷하고 다른 쪽은 길게 번진다 — 얇은 막이 접힌 것처럼 보인다
        width = (2.2 + 9 * up) * np.where(away > 0, 2.6, 0.8)
        puffs = 0.35 + 0.65 * smooth(sample(self.mist, self.y * 0.5 + 17 * t, place) * 2 - 0.5)
        return np.exp(-((away / width) ** 2)) * puffs

    def density(self, t: float):
        clear = np.ones_like(self.up)
        for strand in self.strands:
            clear = clear * (1 - 0.5 * self.strand(t, *strand))
        plate = Image.fromarray(((1 - clear) * self.fade).astype(np.float32))
        return np.clip(np.asarray(plate.resize(self.size, Image.BICUBIC)) * STEAM_OPACITY, 0, 0.8)


class Scene:
    """배너 하나의 장면들. frame(t) 는 t 초의 장면이고 frame(0) 은 배너 그림과 같다."""

    def __init__(self, photo: Image.Image, kind: str, options: Options) -> None:
        self.options, wide = options, kind == "pc"
        self.width, self.height = (hi.PC_W, hi.PC_H) if wide else (hi.MOB_W, hi.MOB_H)
        self.slot = (round(hi.PC_W * hi.PHOTO_SHARE), hi.PC_H) if wide else (hi.MOB_W, hi.MOB_PHOTO_H)
        slot_w, slot_h = self.slot
        self.left = self.width - slot_w if options.text_side == "left" else 0
        self.area = np.s_[:slot_h, self.left:self.left + slot_w]  # 화면에서 사진 칸. 그 밖은 늘 바탕색이다
        self.photo = hi.cover(photo, slot_w * SUPERSAMPLE, slot_h * SUPERSAMPLE, options.focus)
        self.subject_at = self.locate_subject(photo)
        self.keep, self.shade = self.shading(wide)
        self.y, self.x = np.mgrid[0:slot_h, 0:slot_w].astype(np.float32)
        rng = np.random.default_rng(SEED)
        self.effect, self.tint = None, STEAM_COLOR
        if options.effect == "steam":
            self.effect = Steam(slot_w, slot_h, self.subject_at, rng)
        elif options.effect in PARTICLE_COLOR:
            self.effect, self.tint = Particles(options.effect, slot_w, slot_h, rng), PARTICLE_COLOR[options.effect]

    def locate_subject(self, photo: Image.Image) -> tuple:
        """원본 사진의 자리를 잘라 넣은 칸 안의 자리(픽셀)로 옮긴다. 잘려 나간 자리면 가장 가까운 끝."""
        scale = max(size / full for size, full in zip(self.slot, photo.size))
        places = []
        for size, full, focus, place in zip(self.slot, photo.size, self.options.focus, self.options.subject):
            cropped = (full * scale - size) * focus
            places.append(min(max(place * full * scale - cropped, 0), size))
        return tuple(places)

    def shading(self, wide: bool) -> tuple:
        """배너 그림의 두 덮개를 한 번에 곱하고 더할 값으로 바꾼다."""
        size, color = (self.width, self.height), self.options.color
        if wide:
            alphas = [hi.ramp(x / self.width, hi.SIDE_STOPS) for x in range(self.width)]
            cover = hi.layer(color, size, alphas if self.options.text_side == "left" else alphas[::-1], horizontal=True)
        else:
            span = hi.MOB_TEXT_TOP - hi.MOB_FADE_TOP
            alphas = [min(1.0, max(0.0, (y - hi.MOB_FADE_TOP) / span)) for y in range(self.height)]
            cover = hi.layer(color, size, alphas, horizontal=False)
        keep = np.ones((self.height, self.width), np.float32)
        for plate in (cover, hi.top_band(color, size)):
            keep = keep * (1 - np.asarray(plate.getchannel("A"), np.float32) / 255)
        keep = keep[self.area]
        return keep, [value * (1 - keep) for value in color]

    def approach(self, t: float) -> float:
        """카메라가 다가간 정도(0~1). 되풀이하는 영상은 갔다가 돌아온다."""
        part = t / self.options.seconds
        if self.options.loop:
            return 0.5 - 0.5 * math.cos(math.tau * part)
        return 0.85 * part + 0.15 * float(smooth(part))

    def presence(self, t: float) -> float:
        """효과의 짙기(0~1). 첫 장면에는 없다."""
        rising = min(1.0, t / FADE_SECONDS)
        return min(rising, max(0.0, (self.options.seconds - t) / FADE_SECONDS)) if self.options.loop else rising

    def camera(self, t: float):
        scale = 1 + self.options.zoom * self.approach(t)
        step = SUPERSAMPLE / scale
        shift_x, shift_y = (SUPERSAMPLE * (place - place / scale) for place in self.subject_at)
        moved = self.photo.transform(self.slot, Image.AFFINE, (step, 0, shift_x, 0, step, shift_y), Image.BILINEAR)
        return [np.asarray(channel, np.float32) for channel in moved.split()]

    def glow(self, t: float):
        """왼쪽에서 오른쪽으로 지나가는 넓은 빛."""
        slot_w = self.slot[0]
        place = (self.x - self.y * 0.35) / slot_w - (-0.35 + 1.6 * t / self.options.seconds)
        return np.exp(-((place / 0.28) ** 2))

    def frame(self, t: float):
        channels, presence = self.camera(t), self.presence(t)
        if self.effect is not None and presence > 0:
            glow = self.glow(t) * (GLOW_STRENGTH[self.options.effect] * presence)
            density = (self.effect.density(t) * presence).astype(np.float32)
            channels = [
                # 밝은 곳일수록 덜 더한다 — 흰 천이나 벽이 하얗게 날아가 결이 사라지지 않게
                channel * (1 + glow * warmth * (1 - channel / 255)) * (1 - density) + density * tint
                for channel, warmth, tint in zip(channels, GLOW_TINT, self.tint)
            ]
        # 반 단계 안의 잡음 — 짙은 그늘이 띠로 갈라져 보이지 않게 한다
        noise = np.random.default_rng((SEED, round(t * FPS))).random(self.keep.shape, np.float32)
        canvas = np.empty((self.height, self.width, 3), np.uint8)
        canvas[:] = self.options.color
        for index, (channel, shade) in enumerate(zip(channels, self.shade)):
            canvas[(*self.area, index)] = np.clip(channel * self.keep + shade + noise, 0, 255)
        return canvas


def write_video(frames, path: Path) -> int:
    """장면(높이×너비×RGB)을 차례로 받아 소리 없는 MP4 로 쓴다. 도중에 멈춰도 잘린 영상이 그 이름으로 남지 않는다."""
    path.parent.mkdir(parents=True, exist_ok=True)
    unfinished = path.with_name(f"{path.stem}.part{path.suffix}")
    try:
        encode(iter(frames), unfinished)
        unfinished.replace(path)
    finally:
        unfinished.unlink(missing_ok=True)
    return path.stat().st_size


def encode(frames, path: Path) -> None:
    first = next(frames)
    with av.open(str(path), "w", options={"movflags": "+faststart"}) as container:
        stream = container.add_stream("libx264", rate=FPS)
        stream.height, stream.width, stream.pix_fmt = *first.shape[:2], "yuv420p"
        stream.options = ENCODER
        for scene in chain([first], frames):
            picture = av.VideoFrame.from_ndarray(scene, format="rgb24")
            container.mux(stream.encode(picture.reformat(format="yuv420p", dst_colorspace="ITU709")))
        container.mux(stream.encode())


def compare_with_image(first, image_path: Path) -> str:
    """영상보다 먼저 뜨는 배너 그림이 첫 장면과 다르면 알릴 말. 같으면 빈 말."""
    if not image_path.is_file():
        return f"참고: {image_path.name} 이 없습니다. 영상 배너에도 그림이 필요하니 같은 값으로 hero_image.py 를 돌린다"
    image = hi.open_photo(image_path).resize((first.shape[1], first.shape[0]))
    if float(np.abs(np.asarray(image, np.float32) - first).mean()) <= MATCH_LIMIT:
        return ""
    return f"주의: {image_path.name} 이 영상의 첫 장면과 다릅니다. 그림에서 영상으로 바뀔 때 튀니 hero_image.py 와 같은 값을 준다"


def report(path: Path, first, seconds: float, size: int, advice: str) -> list:
    lines = [f"{path} {first.shape[1]}×{first.shape[0]} {seconds:g}초 {size} 바이트"]
    if size > HEAVY_BYTES:
        lines.append(f"참고: {path.name} 이 3MB 를 넘습니다. 첫 화면이 늦어지니 {advice}")
    note = compare_with_image(first, path.with_suffix(".jpg"))
    return [*lines, note] if note else lines


def make_one(photo_path: Path, prefix: Path, kind: str, options: Options) -> list:
    scene = Scene(hi.open_photo(photo_path), kind, options)
    path = prefix.with_name(f"{prefix.name}-{kind}.mp4")
    size = write_video((scene.frame(number / FPS) for number in range(round(FPS * options.seconds))), path)
    return report(path, scene.frame(0), options.seconds, size, "--seconds 를 줄이거나 결이 덜 거친 사진을 쓴다")


KIND_NAMES = {"pc": "넓은 화면", "mobile": "휴대폰"}


def film_page(page_path: Path, prefix: Path, kind: str, seconds: float) -> list:
    """HTML 로 그린 바탕의 되풀이하는 움직임을 장면마다 세워 찍는다."""
    from playwright.sync_api import Error, sync_playwright

    width, height = {"pc": (hi.PC_W, hi.PC_H), "mobile": (hi.MOB_W, hi.MOB_H)}[kind]
    path = prefix.with_name(f"{prefix.name}-{kind}.mp4")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": width, "height": height})
            page.goto(page_path.resolve().as_uri())
            page.wait_for_timeout(hi.PAGE_SETTLE_MS)

            def at(moment: float):
                moving = page.evaluate(hi.SEEK_JS, moment * 1000)
                if not moving:
                    raise hi.HeroImageError(f"{page_path.name} 을 {width}px 폭({KIND_NAMES[kind]})으로 열면 끝없이 되풀이하는 움직임이 없습니다. 그 폭에도 움직임을 두거나 영상 없이 그림 배너로 둔다")
                return np.asarray(Image.open(BytesIO(page.screenshot())).convert("RGB"))

            first, last = at(0), at(seconds)
            size = write_video((at(number / FPS) for number in range(round(FPS * seconds))), path)
            browser.close()
    except Error as error:
        raise hi.HeroImageError(f"HTML 을 찍지 못했습니다: {error}") from None
    lines = report(path, first, seconds, size, "--seconds 를 줄이거나 움직이는 면을 줄인다")
    changed = np.abs(last.astype(np.int16) - first).max(axis=2) > LOOP_STEP
    if float(changed.mean()) > LOOP_SHARE:
        lines.append(f"주의: {path.name} 의 끝이 처음과 달라 되풀이할 때 튑니다. --seconds 를 움직임 한 바퀴의 길이로 준다")
    return lines


def both(work, *values) -> list:
    """PC 와 휴대폰을 함께 만든다. 리눅스 기본값(fork)은 브라우저나 인코더의 스레드까지 베껴 멈추므로 새 프로세스로 시작한다."""
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as pool:
        jobs = [pool.submit(work, *values[:2], kind, *values[2:]) for kind in ("pc", "mobile")]
        return [line for job in jobs for line in job.result()]


def make(photo_path: Path, prefix: Path, options: Options) -> list:
    hi.open_photo(photo_path)  # 사진이 틀리면 두 작업을 띄우기 전에 멈춘다
    return both(make_one, photo_path, prefix, options)


def make_from_page(page_path: Path, prefix: Path, seconds: float) -> list:
    if not page_path.is_file():
        raise hi.HeroImageError(f"HTML 파일이 없습니다: {page_path}")
    if find_spec("playwright") is None:
        raise hi.HeroImageError("HTML 을 찍으려면 Playwright 가 필요합니다(pip install playwright, playwright install chromium)")
    check_range("--seconds", seconds, SECONDS_RANGE)
    return both(film_page, page_path, prefix, seconds)


def check_range(name: str, value: float, limits: tuple) -> None:
    if not limits[0] <= value <= limits[1]:
        raise hi.HeroImageError(f"{name} 는 {limits[0]}~{limits[1]} 여야 합니다: {value:g}")


def read_options(args: argparse.Namespace) -> Options:
    if not args.color:
        raise hi.HeroImageError("사진으로 만들 때는 --color 가 필요합니다(hero_image.py 에 준 값)")
    if args.effect not in EFFECTS:
        raise hi.HeroImageError(f"--effect 는 {EFFECTS} 중 하나여야 합니다: {args.effect!r}")
    if args.text_side not in hi.TEXT_SIDES:
        raise hi.HeroImageError(f"--text-side 는 {hi.TEXT_SIDES} 중 하나여야 합니다: {args.text_side!r}")
    check_range("--seconds", args.seconds, SECONDS_RANGE)
    check_range("--zoom", args.zoom, ZOOM_RANGE)
    return Options(
        color=hi.parse_color(args.color), focus=hi.parse_focus(args.focus), text_side=args.text_side, effect=args.effect,
        subject=hi.parse_focus(args.subject, "--subject"), seconds=args.seconds, zoom=args.zoom, loop=args.loop,
    )


def main(argv: list | None = None) -> int:
    use_utf8_output()
    parser = argparse.ArgumentParser(description="사진이나 움직이는 HTML 한 장으로 히어로 배너 영상(PC, 휴대폰)을 만든다")
    parser.add_argument("photo", type=Path, help="사진 파일, 또는 움직이는 바탕을 그린 .html 파일(배너 그림을 만든 그 파일)")
    parser.add_argument("prefix", type=Path, help="출력 앞이름(<앞이름>-pc.mp4, <앞이름>-mobile.mp4)")
    parser.add_argument("--color", help="덮개·바탕 색 #RRGGBB(사진일 때 꼭. hero_image.py 에 준 값)")
    parser.add_argument("--focus", default="0.5,0.5", help="사진에서 남길 자리 가로,세로(hero_image.py 에 준 값)")
    parser.add_argument("--text-side", default="left", help="배너 글자가 놓이는 쪽: left | right")
    parser.add_argument("--effect", default="light", help=" | ".join(EFFECTS))
    parser.add_argument("--subject", default="0.5,0.5", help="원본 사진에서 피사체의 자리 가로,세로(0~1)")
    parser.add_argument("--seconds", type=float, default=7, help="길이(3~15초)")
    parser.add_argument("--zoom", type=float, default=0.06, help="다가가는 정도(0~0.15)")
    parser.add_argument("--loop", action="store_true", help="끝을 처음과 같게 만든다(배너가 한 장뿐일 때)")
    args = parser.parse_args(argv)
    try:
        if av is None:
            raise hi.HeroImageError("영상을 만들려면 numpy 와 av 가 필요합니다(pip install numpy av)")
        is_page = args.photo.suffix.lower() in hi.PAGE_SUFFIXES
        lines = make_from_page(args.photo, args.prefix, args.seconds) if is_page else make(args.photo, args.prefix, read_options(args))
        print("\n".join(lines))
    except hi.HeroImageError as error:
        print(f"오류: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
