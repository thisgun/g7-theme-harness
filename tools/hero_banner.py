"""히어로 섹션 플러그인에 배너를 등록하고 위치 설정을 바꾼다.

히어로(첫 화면 큰 배너)는 템플릿이 그리지 않고 플러그인이 데이터로 관리한다.
시안의 히어로를 옮길 때는 레이아웃을 고치지 않고 이 도구로 배너 데이터를 넣는다.

사용법:
    G7_URL=<사이트 주소> G7_EMAIL=<관리자 이메일> G7_PASSWORD=<비밀번호> \
        python tools/hero_banner.py <배너 명세.json> [--dry-run]

명세의 항목(필수는 position, image, title):
    position         노출 위치. 홈은 "home_hero"
    image            PC 이미지 파일(명세 파일 기준 상대 경로). JPG·PNG·WEBP, 1920×640 기준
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
                     글자 상자 위치(0~100, x 는 왼쪽→오른쪽, y 는 위→아래). 생략하면 플러그인 기본 위치.
                     등록한 뒤 화면에서 실제 위치를 확인한다
    text_width       글자 상자 폭(30~100, 퍼센트). 생략하면 100 이라 긴 설명이 한 줄로 길게 나온다.
                     설명이 한 문장 이상이면 50~60 을 준다

단추의 글자색 항목은 없다. 단추 모양은 템플릿의 덮기 CSS 에서 바탕색과 글자색을 함께 정한다.
    settings         위치 설정: {"width": "content"|"full", "header_overlay": true|false}

한 번 실행에 배너 한 장을 새로 등록한다. 고치기와 지우기는 하지 않는다 — 다시 실행하면 배너가 한 장 더 생기므로,
앞서 등록한 배너는 관리 화면의 히어로섹션 목록에서 끄거나 지운다. 모바일 전용 이미지는 받지 않는다.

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
import uuid
from pathlib import Path

PLUGIN_API = "/api/plugins/sirsoft-hero_section/admin"
# 글자색 기본값 — 이미지의 밝기(tone)에 맞춘다. 밝은 이미지에 흰 글자를 두면 읽히지 않는다.
DEFAULT_TEXT_COLORS = {"dark": "#FFFFFF", "light": "#111827"}
REQUIRED_SPEC_KEYS = ("position", "image", "title")
ALLOWED_TONES = ("dark", "light")
ALLOWED_OVERLAYS = ("none", "dark", "light")
ALLOWED_WIDTHS = ("content", "full")
PRESENTATION_KEYS = ("text_pc_x", "text_pc_y", "text_mobile_x", "text_mobile_y", "text_width")
SETTING_KEYS = ("autoplay", "interval_seconds", "effect", "width", "header_overlay", "pagination")
ENV_NAMES = ("G7_URL", "G7_EMAIL", "G7_PASSWORD")
REQUEST_TIMEOUT_SECONDS = 30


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


def build_banner_payload(spec: dict, temp_key: str, pc_image_id: int) -> dict:
    """배너 등록 요청 본문을 만든다(명세에 없는 값은 플러그인 기본값과 같은 값으로 채운다)."""
    tone = spec.get("tone", "dark")
    default_color = DEFAULT_TEXT_COLORS[tone]
    presentation = {
        "tone": tone,
        "overlay": spec.get("overlay", "none"),
        **{key: spec[key] for key in PRESENTATION_KEYS if key in spec},
    }
    return {
        "position": spec["position"],
        "temp_key": temp_key,
        "pc_image_id": pc_image_id,
        "media_type": "image",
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

    def request(self, method: str, path: str, body: bytes | None = None, content_type: str = "") -> dict:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if content_type:
            headers["Content-Type"] = content_type
        request = urllib.request.Request(self.base_url + path, data=body, method=method, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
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


def register(client: Client, spec: dict, image_path: Path) -> dict:
    temp_key = uuid.uuid4().hex
    body, content_type = encode_multipart({"device": "pc", "kind": "image", "temp_key": temp_key}, "file", image_path)
    image = client.request("POST", f"{PLUGIN_API}/banner-images", body, content_type).get("data") or {}
    if "id" not in image:
        raise HeroError("이미지 올리기 응답에 id 가 없습니다")
    banner = client.send_json("POST", f"{PLUGIN_API}/banners", build_banner_payload(spec, temp_key, image["id"]))
    result = {"banner_id": (banner.get("data") or {}).get("id")}
    if not spec.get("settings"):
        return result
    listing = client.send_json("GET", f"{PLUGIN_API}/position-settings").get("data") or {}
    current = find_position_settings(listing.get("positions") or [], spec["position"])
    payload = build_settings_payload(current, spec["settings"])
    client.send_json("PUT", f"{PLUGIN_API}/position-settings/{spec['position']}", payload)
    return {**result, "settings": payload}


def load_spec(path: Path) -> dict:
    try:
        return json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, ValueError) as error:
        raise HeroError(f"명세를 읽을 수 없습니다: {error}") from error


def run(spec_path: Path, dry_run: bool) -> str:
    spec = load_spec(spec_path)
    validate_spec(spec)
    image_path = (spec_path.parent / spec["image"]).resolve()
    if not image_path.is_file():
        raise HeroError(f"이미지 파일이 없습니다: {image_path}")
    if dry_run:
        return json.dumps(build_banner_payload(spec, "<temp_key>", 0), ensure_ascii=False, indent=2)
    missing = [name for name in ENV_NAMES if not os.environ.get(name)]
    if missing:
        raise HeroError(f"환경 변수가 없습니다: {', '.join(missing)}")
    client = Client(os.environ["G7_URL"])
    client.login(os.environ["G7_EMAIL"], os.environ["G7_PASSWORD"])
    return "배너 등록 완료: " + json.dumps(register(client, spec, image_path), ensure_ascii=False)


def use_utf8_output() -> None:
    """Windows 콘솔(cp949)에서도 한글 출력이 깨지지 않게 한다."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="히어로 배너를 등록한다.")
    parser.add_argument("spec", type=Path, help="배너 명세 JSON")
    parser.add_argument("--dry-run", action="store_true", help="요청 본문만 출력하고 보내지 않는다")
    use_utf8_output()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        print(run(args.spec, args.dry_run))
    except HeroError as error:
        print(f"배너 등록 실패: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
