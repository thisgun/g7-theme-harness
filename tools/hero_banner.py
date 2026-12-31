"""히어로 섹션 플러그인에 배너를 등록하고 위치 설정을 바꾼다.

히어로(첫 화면 큰 배너)는 템플릿이 그리지 않고 플러그인이 데이터로 관리한다.
시안의 히어로를 옮길 때는 레이아웃을 고치지 않고 이 도구로 배너 데이터를 넣는다.

사용법(앞에 G7_URL, G7_EMAIL, G7_PASSWORD 환경 변수를 준다):
    python tools/hero_banner.py <명세.json>                      새 배너 등록
    python tools/hero_banner.py <1장.json> <2장.json> <3장.json>  여러 장을 이 순서로 등록(넘어가는 순서가 된다).
                                                                 모든 명세와 그림을 먼저 검사해, 하나라도 틀리면 아무것도 등록하지 않는다
    python tools/hero_banner.py <명세.json> --dry-run            요청 본문만 출력(보내지 않음)
    python tools/hero_banner.py <명세.json> --update <번호>      그 배너의 문구·위치·색을 명세대로 고침(이미지와 영상, 켜짐·꺼짐, 노출 기간은 그대로)
    python tools/hero_banner.py <명세.json> --update <번호> --with-image   이미지도 다시 올려 바꿈
    python tools/hero_banner.py <명세.json> --update <번호> --with-video   명세의 영상을 올려 바꿈(이미지 배너면 영상 배너가 된다)
    python tools/hero_banner.py <명세.json> --update <번호> --no-video     영상을 떼고 이미지 배너로 되돌림(올린 영상 파일은 지워진다)
    python tools/hero_banner.py --off <번호>                     그 배너를 끔(지우지 않음)
    python tools/hero_banner.py --on <번호>                      끈 배너를 다시 켬
    python tools/hero_banner.py --delete <번호>                  그 배너를 지움(되돌릴 수 없음)
    python tools/hero_banner.py --list                           등록된 배너 전부(쪽을 넘겨)의 번호, 위치, 상태, 제목과 위치별 설정
    python tools/hero_banner.py --settings <위치> <키=값>...      그 위치의 설정만 바꿈(배너는 그대로).
                                                                 예: --settings home_hero width=content header_overlay=false

--dry-run 은 어느 명령에 붙여도 로그인하지 않고 할 일만 보여 준다. --update, --off, --on, --delete, --list, --settings 는 한 번에 하나만 준다.
명세의 settings 나 --settings 로 위치 설정을 바꾸면 결과의 settings_before 에 바꾸기 전 값이 나온다.
되돌릴 때는 그 값을 --settings 로 다시 넣는다.

명세의 항목(필수는 position, image, title):
    position         노출 위치. 홈은 "home_hero"
    image            PC 이미지 파일(명세 파일 기준 상대 경로). JPG·PNG·WEBP, 1920×640 기준
    image_mobile     모바일 이미지 파일(선택). 750×1000 기준. 없으면 PC 이미지를 잘라 쓴다
    video            PC 영상 파일(선택). MP4(H.264)·WEBM(VP9), 30MB 이하, 크기는 이미지와 같게. 있으면 영상 배너가 된다.
                     소리 없이 저절로 재생되고, 끝나면 다음 장으로 넘어간다(한 장뿐이면 되풀이한다). image 는 영상이 뜨기 전과
                     움직임 줄이기·데이터 절약을 켠 방문자에게 나오므로 영상의 첫 장면과 같아야 한다(tools/hero_video.py 가 맞춰 만든다)
    video_mobile     휴대폰 영상 파일(선택). 없으면 PC 영상을 잘라 쓴다
    title            {"ko": "...", "en": "..."} — ko 필수
    eyebrow          제목 위 작은 머리글(언어별). 없으면 생략
    description      설명(언어별). 없으면 생략
    button_text      버튼 문구(언어별). 없으면 버튼이 없다
    image_alt        이미지 대체 글(언어별)
    link_url         버튼과 배너가 가는 주소
    tone             "dark"(어두운 이미지, 기본) | "light"(밝은 이미지). 머리 겹침 때 메뉴 글자색도 이 값을 따른다
    overlay          글자 뒤 그늘: "none"(기본) | "dark" | "light"
    title_color, description_color, eyebrow_color
                     "#RRGGBB". 생략하면 tone 이 dark 면 흰색, light 면 짙은 회색
    align            "left"(기본) | "center" | "right"
    text_pc_x, text_pc_y, text_mobile_x, text_mobile_y
                     글자 상자 위치(0~100, x 는 왼쪽→오른쪽, y 는 위→아래). 생략하면 플러그인 기본 위치(x 0, y 100).
                     상자의 한 점이 아니라 남는 자리를 나누는 비율이다: 0 이면 왼쪽(위) 끝, 50 이면 가운데,
                     100 이면 오른쪽(아래) 끝에 상자가 붙는다(글자 상자 폭이 55 면 x 100 은 왼쪽 45% 를 비우고 오른쪽 55% 를 차지한다).
                     왼쪽 정렬 글을 머리 로고와 같은 선에 두려면 x 를 적지 않거나 0 으로 둔다. 7~8 같은 작은 값은 여백이 아니라
                     글을 로고보다 안쪽으로 밀어 줄이 어긋난다(check_site 의 b-hero-position).
                     등록한 뒤 화면에서 실제 위치를 확인한다
    text_width       글자 상자 폭(30~100, 퍼센트). 생략하면 100 이라 긴 설명이 한 줄로 길게 나온다.
                     설명이 한 문장 이상이면 50~60 을 준다. 이 값은 넓은 화면용이다 — 이것만 적으면 도구가
                     휴대폰 폭(text_width_mobile)을 100 으로 채운다(휴대폰에서 절반 폭이면 제목이 좁게 꺾인다)
    text_width_pc, text_width_mobile
                     기기별 글자 상자 폭(30~100). 적으면 그 값을 그대로 쓴다
    문구 길이 상한   title 100, eyebrow 50, description 300, button_text 30 자(언어마다). 넘으면 보내기 전에 멈춘다

단추의 글자색 항목은 없다. 단추 모양은 템플릿의 덮기 CSS 에서 바탕색과 글자색을 함께 정한다.
    settings         위치 설정: {"width": "content"|"full", "header_overlay": true|false}

등록은 실행할 때마다 배너를 한 장 더 만든다. 이미 등록한 배너의 글자 위치나 문구를 조정할 때는
--update 를 쓴다. 같은 위치에 켜져 있는 배너는 모두 슬라이드로 함께 나온다.

로그인 정보는 환경 변수로만 받는다(파일과 명령줄 인자에 쓰지 않는다).
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request
from urllib.parse import urlencode
import uuid
from pathlib import Path

PLUGIN_API = "/api/plugins/sirsoft-hero_section/admin"
# 글자색 기본값 — 이미지의 밝기(tone)에 맞춘다. 밝은 이미지에 흰 글자를 두면 읽히지 않는다.
DEFAULT_TEXT_COLORS = {"dark": "#FFFFFF", "light": "#111827"}
REQUIRED_SPEC_KEYS = ("position", "image", "title")
ALLOWED_TONES = ("dark", "light")
ALLOWED_OVERLAYS = ("none", "dark", "light")
ALLOWED_WIDTHS = ("content", "full")
PRESENTATION_KEYS = ("text_pc_x", "text_pc_y", "text_mobile_x", "text_mobile_y", "text_width", "text_width_pc", "text_width_mobile")
# 글자 상자 폭(퍼센트)의 범위와, 넓은 화면용 폭만 적었을 때 휴대폰에 줄 폭. 휴대폰은 화면이 좁아 절반 폭이면 제목이 좁게 꺾인다
WIDTH_KEYS = ("text_width", "text_width_pc", "text_width_mobile")
TEXT_WIDTH_RANGE = (30, 100)
PHONE_TEXT_WIDTH = 100
# 플러그인이 받는 문구 길이(글자 수) — 넘으면 422 로 거부되므로 보내기 전에 알린다
TEXT_LIMITS = {"title": 100, "eyebrow": 50, "description": 300, "button_text": 30}
SETTING_KEYS = ("autoplay", "interval_seconds", "effect", "width", "header_overlay", "pagination")
ENV_NAMES = ("G7_URL", "G7_EMAIL", "G7_PASSWORD")
REQUEST_TIMEOUT_SECONDS = 30
UPLOAD_TIMEOUT_SECONDS = 300
VIDEO_SUFFIXES = (".mp4", ".webm")
# 플러그인의 기본 상한. 서버의 PHP 올리기 상한이 더 작으면 서버가 거부한다
MAX_VIDEO_BYTES = 30 * 1024 * 1024


class HeroError(Exception):
    """배너를 등록할 수 없을 때 던진다."""


def validate_spec(spec: dict) -> None:
    missing = [key for key in REQUIRED_SPEC_KEYS if not spec.get(key)]
    if missing:
        raise HeroError(f"명세에 빠진 항목: {', '.join(missing)}")
    if not isinstance(spec["title"], dict) or not spec["title"].get("ko"):
        raise HeroError("title 은 언어별 값이어야 하고 ko 가 있어야 합니다")
    if spec.get("tone", "dark") not in ALLOWED_TONES:
        raise HeroError(f"tone 은 {ALLOWED_TONES} 중 하나여야 합니다")
    if spec.get("overlay", "none") not in ALLOWED_OVERLAYS:
        raise HeroError(f"overlay 는 {ALLOWED_OVERLAYS} 중 하나여야 합니다")
    if spec.get("settings", {}).get("width", "content") not in ALLOWED_WIDTHS:
        raise HeroError(f"settings.width 는 {ALLOWED_WIDTHS} 중 하나여야 합니다")
    too_long = [
        f"{field}.{lang} {len(text)}자(최대 {limit})"
        for field, limit in TEXT_LIMITS.items()
        for lang, text in (spec.get(field) or {}).items()
        if isinstance(text, str) and len(text) > limit
    ]
    if too_long:
        raise HeroError(f"문구가 플러그인이 받는 길이보다 깁니다: {', '.join(too_long)}")
    low, high = TEXT_WIDTH_RANGE
    bad_width = [f"{key}={spec[key]}" for key in WIDTH_KEYS if key in spec and not (isinstance(spec[key], int) and low <= spec[key] <= high)]
    if bad_width:
        raise HeroError(f"글자 상자 폭은 {low}~{high} 사이의 정수여야 합니다: {', '.join(bad_width)}")
    if spec.get("video_mobile") and not spec.get("video"):
        raise HeroError("video_mobile 만으로는 영상 배너가 되지 않습니다. PC 영상(video)을 함께 적어야 합니다")


def build_banner_payload(spec: dict, temp_key: str, pc_image_id: int, mobile_image_id: int | None = None) -> dict:
    """배너 등록 요청 본문 — 글자 항목에 방금 올린 이미지의 번호를 더한다."""
    images = {"temp_key": temp_key, "pc_image_id": pc_image_id}
    if mobile_image_id is not None:
        images = {**images, "mobile_image_id": mobile_image_id}
    return {**build_text_payload(spec), **images}


def build_text_payload(spec: dict) -> dict:
    """올린 파일의 번호를 뺀 배너 항목(명세에 없는 값은 플러그인 기본값과 같은 값으로 채운다). 수정 요청은 이것만 보낸다."""
    tone = spec.get("tone", "dark")
    default_color = DEFAULT_TEXT_COLORS[tone]
    presentation = {
        "tone": tone,
        "overlay": spec.get("overlay", "none"),
        **{key: spec[key] for key in PRESENTATION_KEYS if key in spec},
    }
    if "text_width" in spec and "text_width_mobile" not in spec:
        presentation = {**presentation, "text_width_mobile": PHONE_TEXT_WIDTH}
    return {
        "position": spec["position"],
        "media_type": "video" if spec.get("video") else "image",
        "is_active": True,
        "display_period": "always",
        "title": spec["title"],
        "title_visible": True,
        "title_color": spec.get("title_color", default_color),
        "title_align": spec.get("align", "left"),
        "eyebrow": spec.get("eyebrow"),
        "eyebrow_visible": bool(spec.get("eyebrow")),
        "eyebrow_color": spec.get("eyebrow_color", default_color),
        "description": spec.get("description"),
        "description_visible": bool(spec.get("description")),
        "description_color": spec.get("description_color", default_color),
        "description_align": spec.get("align", "left"),
        "button_text": spec.get("button_text"),
        "image_alt": spec.get("image_alt"),
        "link_url": spec.get("link_url"),
        "link_new_window": False,
        "presentation": presentation,
    }


# 켜고 끌 때 지금 값에서 그대로 실어 보내는 항목(글, 색, 정렬, 주소, 모양)
CARRIED_KEYS = (
    "position", "media_type", "display_period", "title", "title_visible", "title_color", "title_align",
    "eyebrow", "eyebrow_visible", "eyebrow_color", "description", "description_visible", "description_color",
    "description_align", "button_text", "image_alt", "link_url", "link_new_window", "presentation",
)


def build_settings_payload(current: dict, wanted: dict) -> dict:
    """위치 설정 요청 본문 — 지금 값에 명세의 값만 덮는다(필수 항목은 지금 값을 그대로 보낸다)."""
    kept = {key: current[key] for key in SETTING_KEYS if key in current}
    return {**kept, **{key: value for key, value in wanted.items() if key in SETTING_KEYS}}


def find_position_settings(positions: list, position: str) -> dict:
    for item in positions:
        if item.get("key") == position:
            return item.get("settings") or {}
    raise HeroError(f"등록되지 않은 위치입니다: {position}")


def encode_multipart(fields: dict, file_field: str, file_path: Path) -> tuple:
    boundary = uuid.uuid4().hex
    content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    text_parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        for name, value in fields.items()
    ]
    file_head = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode()
    body = b"".join(text_parts) + file_head + file_path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


class Client:
    """그누보드7 API 호출(표준 라이브러리만 쓴다)."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = ""

    def request(
        self, method: str, path: str, body: bytes | None = None, content_type: str = "", timeout: int = REQUEST_TIMEOUT_SECONDS
    ) -> dict:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if content_type:
            headers["Content-Type"] = content_type
        request = urllib.request.Request(self.base_url + path, data=body, method=method, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:600]
            raise HeroError(f"{method} {path} 실패({error.code}): {detail}") from error
        except urllib.error.URLError as error:
            raise HeroError(f"{method} {path} 연결 실패: {error.reason}") from error

    def send_json(self, method: str, path: str, payload: dict | None = None) -> dict:
        if payload is None:
            return self.request(method, path)
        return self.request(method, path, json.dumps(payload).encode("utf-8"), "application/json")

    def login(self, email: str, password: str) -> None:
        data = self.send_json("POST", "/api/auth/login", {"email": email, "password": password}).get("data") or {}
        if not data.get("token"):
            raise HeroError("로그인 응답에 토큰이 없습니다(추가 인증이 필요한 계정일 수 있습니다)")
        self.token = data["token"]


def image_paths(spec: dict, spec_dir: Path) -> dict:
    """명세의 이미지 경로를 기기별 실제 경로로 푼다. 파일이 없으면 올리기 전에 멈춘다."""
    names = {"pc": spec["image"], **({"mobile": spec["image_mobile"]} if spec.get("image_mobile") else {})}
    paths = {device: (spec_dir / name).resolve() for device, name in names.items()}
    for path in paths.values():
        if not path.is_file():
            raise HeroError(f"이미지 파일이 없습니다: {path}")
    return paths


def video_paths(spec: dict, spec_dir: Path) -> dict:
    """명세의 영상 경로를 기기별 실제 경로로 푼다. 영상이 없으면 빈 값. 올릴 수 없는 파일이면 올리기 전에 멈춘다."""
    names = {device: spec[key] for device, key in (("pc", "video"), ("mobile", "video_mobile")) if spec.get(key)}
    paths = {device: (spec_dir / name).resolve() for device, name in names.items()}
    for path in paths.values():
        if path.suffix.lower() not in VIDEO_SUFFIXES:
            raise HeroError(f"영상은 MP4 나 WEBM 이어야 합니다: {path}")
        if not path.is_file():
            raise HeroError(f"영상 파일이 없습니다: {path}")
        if path.stat().st_size > MAX_VIDEO_BYTES:
            raise HeroError(f"영상이 30MB 를 넘습니다: {path}({path.stat().st_size} 바이트)")
    return paths


def upload_media(client: Client, images: dict, videos: dict) -> dict:
    """이미지와 영상을 한 temp_key 로 올리고 배너 요청에 넣을 항목(temp_key 와 파일 번호)을 돌려준다. 올릴 것이 없으면 빈 값."""
    files = [("image", device, path) for device, path in images.items()] + [("video", device, path) for device, path in videos.items()]
    if not files:
        return {}
    temp_key = uuid.uuid4().hex
    fields = {"temp_key": temp_key}
    for kind, device, path in files:
        body, content_type = encode_multipart({"device": device, "kind": kind, "temp_key": temp_key}, "file", path)
        saved = client.request("POST", f"{PLUGIN_API}/banner-images", body, content_type, timeout=UPLOAD_TIMEOUT_SECONDS).get("data") or {}
        if "id" not in saved:
            raise HeroError(f"파일 올리기 응답에 id 가 없습니다({kind}, {device})")
        fields = {**fields, f"{device}_{kind}_id": saved["id"]}
    return fields


def list_positions(client: Client) -> list:
    return (client.send_json("GET", f"{PLUGIN_API}/position-settings").get("data") or {}).get("positions") or []


def change_settings(client: Client, position: str, wanted: dict) -> dict:
    """그 위치의 설정을 바꾸고, 바꾼 항목의 이전 값과 보낸 값을 돌려준다(이전 값은 되돌릴 때 쓴다)."""
    current = find_position_settings(list_positions(client), position)
    payload = build_settings_payload(current, wanted)
    client.send_json("PUT", f"{PLUGIN_API}/position-settings/{position}", payload)
    before = {key: current.get(key) for key in wanted if key in SETTING_KEYS}
    return {"settings_before": before, "settings": payload}


def apply_settings(client: Client, spec: dict) -> dict:
    """명세에 settings 가 있으면 그 위치의 설정을 바꾼다. 없으면 빈 값."""
    if not spec.get("settings"):
        return {}
    return change_settings(client, spec["position"], spec["settings"])


def read_setting_value(raw: str):
    if raw in ("true", "false"):
        return raw == "true"
    return int(raw) if raw.isdigit() else raw


def parse_setting_pairs(pairs: list) -> dict:
    """명령줄의 「키=값」들을 위치 설정 값으로 읽는다(true/false 와 숫자는 그 형으로)."""
    if not pairs:
        raise HeroError("바꿀 설정이 없습니다(예: width=content header_overlay=false)")
    wanted = {}
    for pair in pairs:
        key, sep, raw = pair.partition("=")
        if not sep or key not in SETTING_KEYS:
            raise HeroError(f"알 수 없는 설정입니다: {pair}(쓸 수 있는 것: {', '.join(SETTING_KEYS)})")
        wanted = {**wanted, key: read_setting_value(raw)}
    if wanted.get("width", "content") not in ALLOWED_WIDTHS:
        raise HeroError(f"width 는 {ALLOWED_WIDTHS} 중 하나여야 합니다")
    return wanted


def show_setting(value) -> str:
    return str(value).lower() if isinstance(value, bool) else str(value)


def format_position_settings(positions: list) -> list:
    lines = ["위치 설정"]
    for item in positions:
        settings = item.get("settings") or {}
        shown = " ".join(f"{key}={show_setting(settings[key])}" for key in SETTING_KEYS if key in settings)
        lines.append(f"{item.get('key')}\t{shown}")
    return lines


def register(client: Client, spec: dict, spec_dir: Path) -> dict:
    media = upload_media(client, image_paths(spec, spec_dir), video_paths(spec, spec_dir))
    banner = client.send_json("POST", f"{PLUGIN_API}/banners", {**build_text_payload(spec), **media})
    return {"banner_id": (banner.get("data") or {}).get("id"), **apply_settings(client, spec)}


def fetch_banner(client: Client, banner_id: int) -> dict:
    current = client.send_json("GET", f"{PLUGIN_API}/banners/{banner_id}").get("data") or {}
    if "position" not in current:
        raise HeroError(f"배너를 찾을 수 없습니다: {banner_id}")
    return current


def period_of(current: dict) -> dict:
    """지금 노출 기간을 요청에 실을 항목으로 바꾼다. 플러그인은 사이트 시간대의 값을 *_local 로 주고 starts_at, ends_at 으로 받는다."""
    if current.get("display_period") != "range":
        return {}
    return {"display_period": "range", "starts_at": current["starts_at_local"], "ends_at": current["ends_at_local"]}


def update(
    client: Client, banner_id: int, spec: dict, spec_dir: Path,
    with_image: bool = False, with_video: bool = False, no_video: bool = False,
) -> dict:
    """배너를 명세대로 고친다. 켜짐·꺼짐과 노출 기간은 지금대로 두고, 따로 시키지 않으면 이미지 배너인지 영상 배너인지도 지금대로 둔다."""
    current = fetch_banner(client, banner_id)
    media_type = "video" if with_video else "image" if no_video else current["media_type"]
    kept = {"media_type": media_type, "is_active": current["is_active"]}
    # 플러그인은 보내지 않은 파일을 그대로 두고 null 이면 뗀다. 영상을 바꾸면 전의 휴대폰 영상이 남아 다른 장면이 나오지 않게 뗀다
    detached = {"pc_video_id": None, "mobile_video_id": None} if with_video or no_video else {}
    media = upload_media(
        client, image_paths(spec, spec_dir) if with_image else {}, video_paths(spec, spec_dir) if with_video else {}
    )
    payload = {**build_text_payload(spec), **period_of(current), **kept, **detached, **media}
    client.send_json("PUT", f"{PLUGIN_API}/banners/{banner_id}", payload)
    replaced = {"image_replaced": with_image, "video_replaced": with_video}
    return {"banner_id": banner_id, **kept, **replaced, **apply_settings(client, spec)}


def carry_over(current: dict, is_active: bool) -> dict:
    """배너의 지금 값에서 수정 요청에 실을 항목만 골라 켜짐 여부만 바꾼다(플러그인은 부분 수정을 받지 않는다)."""
    return {**{key: current[key] for key in CARRIED_KEYS if key in current}, **period_of(current), "is_active": is_active}


def set_active(client: Client, banner_id: int, is_active: bool) -> dict:
    """배너를 끄거나 켠다. 글과 이미지는 그대로 둔다."""
    current = fetch_banner(client, banner_id)
    client.send_json("PUT", f"{PLUGIN_API}/banners/{banner_id}", carry_over(current, is_active))
    return {"banner_id": banner_id, "is_active": is_active}


def delete(client: Client, banner_id: int) -> dict:
    client.send_json("DELETE", f"{PLUGIN_API}/banners/{banner_id}")
    return {"deleted_banner_id": banner_id}


def list_banners(client: Client, positions: list) -> list:
    """위치마다의 배너 전부 — API 는 위치를 주지 않으면 홈의 것만 돌려주므로 하나씩 묻는다."""
    return [row for item in positions for query in placement_queries(client, item) for row in read_pages(client, "banners", query)]


def placement_queries(client: Client, position: dict) -> list:
    """한 위치를 모두 읽을 조회 조건 — 게시판·분류·상품 위치는 대상을 주지 않으면 공통 배너만 돌려주므로 대상마다 하나를 더한다."""
    key = position["key"]
    targets = read_pages(client, f"positions/{key}/placements", {}) if position.get("dynamic") else []
    return [{"position": key}, *({"position": key, "target_key": target["key"]} for target in targets if target.get("total"))]


def read_pages(client: Client, path: str, query: dict) -> list:
    """API 는 한 쪽에 정해진 수만 주므로 pagination.last_page 까지 넘겨 받는다."""
    rows: list = []
    page, last_page = 1, 1
    while page <= last_page:
        data = client.send_json("GET", f"{PLUGIN_API}/{path}?{urlencode({**query, 'page': page})}").get("data") or {}
        rows.extend(data.get("data") or [])
        last_page = int((data.get("pagination") or {}).get("last_page") or 1)
        page += 1
    return rows


def placement_name(row: dict) -> str:
    return f"{row.get('position')}/{row['target_key']}" if row.get("target_key") else str(row.get("position"))


def format_rows(rows: list) -> list:
    if not rows:
        return ["등록된 배너가 없습니다"]
    return [
        f"{row.get('id')}\t{placement_name(row)}\t{row.get('status')}\t{' '.join(str(row.get('title_localized') or '').split())}" for row in rows
    ]


def load_spec(path: Path) -> dict:
    try:
        return json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, ValueError) as error:
        raise HeroError(f"명세를 읽을 수 없습니다: {error}") from error


def connect() -> Client:
    missing = [name for name in ENV_NAMES if not os.environ.get(name)]
    if missing:
        raise HeroError(f"환경 변수가 없습니다: {', '.join(missing)}")
    client = Client(os.environ["G7_URL"])
    client.login(os.environ["G7_EMAIL"], os.environ["G7_PASSWORD"])
    return client


def check_video_flags(args: argparse.Namespace, specs: list) -> None:
    if not (args.with_video or args.no_video):
        return
    if args.update is None:
        raise HeroError("--with-video 와 --no-video 는 --update <번호> 와 함께 씁니다(새 배너는 명세의 video 만으로 영상 배너가 된다)")
    if args.with_video and args.no_video:
        raise HeroError("--with-video 와 --no-video 를 함께 쓸 수 없습니다")
    if args.with_video and not specs[0][0].get("video"):
        raise HeroError("--with-video 로 올릴 영상이 명세에 없습니다(video 항목)")


def describe_command(args: argparse.Namespace) -> str | None:
    """명세 없이 돌리는 명령이 할 일. 명세로 등록하거나 고치는 것이면 None."""
    if args.list:
        return "배너와 위치 설정 조회"
    if args.settings:
        position, *pairs = args.settings
        return f"위치 설정 변경: {position} {json.dumps(parse_setting_pairs(pairs), ensure_ascii=False)}"
    if args.delete is not None:
        return f"배너 삭제: {args.delete}번(되돌릴 수 없음)"
    if args.off is not None:
        return f"배너 끄기: {args.off}번"
    if args.on is not None:
        return f"배너 켜기: {args.on}번"
    return None


def run(args: argparse.Namespace) -> str:
    # 미리 보기가 먼저다 — 어떤 명령과 함께 줘도 로그인하지 않고 아무것도 보내지 않는다
    if described := describe_command(args):
        if args.spec:
            raise HeroError("명세 파일은 등록과 --update 에만 씁니다. 다른 명령과 따로 돌리세요")
        if args.with_image or args.with_video or args.no_video:
            raise HeroError("--with-image, --with-video, --no-video 는 --update 와 함께 씁니다")
        return f"[미리 보기] {described}. 보내지 않았습니다" if args.dry_run else run_command(args)
    return run_spec(args)


def run_command(args: argparse.Namespace) -> str:
    if args.list:
        client = connect()
        positions = list_positions(client)
        return "\n".join([*format_rows(list_banners(client, positions)), "", *format_position_settings(positions)])
    if args.settings:
        position, *pairs = args.settings
        wanted = parse_setting_pairs(pairs)
        return "위치 설정 변경 완료: " + json.dumps(change_settings(connect(), position, wanted), ensure_ascii=False)
    if args.delete is not None:
        return "배너 삭제 완료: " + json.dumps(delete(connect(), args.delete), ensure_ascii=False)
    banner_id, is_active = (args.on, True) if args.on is not None else (args.off, False)
    return ("배너를 켰습니다: " if is_active else "배너를 껐습니다: ") + json.dumps(set_active(connect(), banner_id, is_active), ensure_ascii=False)


def run_spec(args: argparse.Namespace) -> str:
    if not args.spec:
        raise HeroError("명세 파일이 필요합니다(등록과 --update)")
    # 여러 장이면 모두 먼저 검사한다 — 중간 장이 틀려 앞 장만 등록된 채 멈추지 않게
    specs = [(load_spec(path), path.parent) for path in args.spec]
    for spec, _ in specs:
        validate_spec(spec)
    check_video_flags(args, specs)
    if args.dry_run:
        for spec, spec_dir in specs:
            image_paths(spec, spec_dir)
            video_paths(spec, spec_dir)
        payloads = [build_banner_payload(spec, "<temp_key>", 0) for spec, _ in specs]
        return json.dumps(payloads[0] if len(payloads) == 1 else payloads, ensure_ascii=False, indent=2)
    if args.update is not None:
        if len(specs) != 1:
            raise HeroError("--update 는 명세 하나만 받습니다(고칠 배너 번호가 하나다)")
        spec, spec_dir = specs[0]
        # 틀린 파일이면 로그인하기 전에 멈춘다
        if args.with_image:
            image_paths(spec, spec_dir)
        if args.with_video:
            video_paths(spec, spec_dir)
        result = update(connect(), args.update, spec, spec_dir, args.with_image, args.with_video, args.no_video)
        return "배너 수정 완료: " + json.dumps(result, ensure_ascii=False)
    for spec, spec_dir in specs:
        image_paths(spec, spec_dir)
        video_paths(spec, spec_dir)
    client = connect()
    results = [register(client, spec, spec_dir) for spec, spec_dir in specs]
    if len(results) == 1:
        return "배너 등록 완료: " + json.dumps(results[0], ensure_ascii=False)
    return f"배너 {len(results)}장 등록 완료(준 순서대로 넘어간다): " + json.dumps(results, ensure_ascii=False)


def use_utf8_output() -> None:
    """Windows 콘솔(cp949)에서도 한글 출력이 깨지지 않게 한다."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="히어로 배너를 등록, 수정, 삭제, 조회한다.")
    parser.add_argument("spec", type=Path, nargs="*", help="배너 명세 JSON(등록과 --update 에 필요). 여러 개면 준 순서대로 등록한다")
    parser.add_argument("--dry-run", action="store_true", help="보낼 것만 출력하고 보내지 않는다. 모든 명령에 붙일 수 있다")
    # 한 번에 하나만 받는다. 둘을 주면 앞의 것만 하고 뒤의 것은 말없이 버리게 된다
    commands = parser.add_mutually_exclusive_group()
    commands.add_argument("--update", type=int, metavar="번호", help="이 번호의 배너를 명세대로 고친다")
    parser.add_argument("--with-image", action="store_true", help="--update 때 이미지도 다시 올린다")
    parser.add_argument("--with-video", action="store_true", help="--update 때 명세의 영상을 올려 영상 배너로 바꾼다")
    parser.add_argument("--no-video", action="store_true", help="--update 때 영상을 떼고 이미지 배너로 되돌린다")
    commands.add_argument("--delete", type=int, metavar="번호", help="이 번호의 배너를 지운다")
    commands.add_argument("--off", type=int, metavar="번호", help="이 번호의 배너를 끈다(지우지 않는다. --on 으로 다시 켠다)")
    commands.add_argument("--on", type=int, metavar="번호", help="이 번호의 배너를 켠다")
    commands.add_argument("--list", action="store_true", help="등록된 배너와 위치별 설정을 나열한다")
    commands.add_argument(
        "--settings", nargs="+", metavar=("위치", "키=값"),
        help="그 위치의 설정만 바꾼다(배너는 그대로). 예: --settings home_hero width=content header_overlay=false",
    )
    use_utf8_output()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        print(run(args))
    except HeroError as error:
        print(f"배너 도구 실패: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
