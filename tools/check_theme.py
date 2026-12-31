"""복제해 만든 그누보드7 사용자 템플릿이 원본의 약속을 지키는지 검사한다.

원본(복제한 기본 템플릿)과 비교해, 다른 확장과 편집기가 기대는 것(레이아웃 이름, 자리 이름,
노드 이름, 라우트)이 사라지지 않았는지와 하네스 규칙(굽기, 번역 키, 폭 분기, 히어로, 색 대비, 움직임, 표현식의 중괄호, 자료가 없을 때 남는 빈 구역)을 본다.
화면은 보지 않는다. 화면 확인은 브라우저로 따로 한다.

사용법:
    python tools/check_theme.py <템플릿 폴더> --base <원본 템플릿 폴더> [--json]

종료 코드: 오류가 있으면 1, 없으면 0, 폴더가 잘못됐으면 2.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import apply_header
import apply_hero
import apply_rail
import header_button
import layered_rules
import layout_expr
import layout_names
import menu_shape
import serif_font

ERROR = "오류"
WARNING = "주의"
MIN_CONTRAST = 4.5
SHOWN_SCREENS = 3
# 시각만 늦은 레이아웃을 그누보드7 굽기 대조로 다시 물을 때 한 파일에 기다리는 시간
BAKE_CHECK_TIMEOUT_S = 60
ANCHOR_REFS = (
    "register_extension_fields",
    "register_privacy_agreement",
    "profile_bio_card",
    "profile_view_bio_card",
    "mypage_tab_content",
)
# (글자, 바탕, 쓰이는 곳) — 템플릿이 실제로 쓰는 조합만 본다.
CONTRAST_PAIRS = (
    ("blue-600", "#ffffff", "밝은 테마의 링크와 강조 글자"),
    ("#ffffff", "blue-600", "강조 버튼의 흰 글자"),
    ("blue-600", "gray-50", "밝은 바탕 위 강조 글자"),
    ("blue-600", "gray-100", "옅은 회색 면 위 강조 글자(주문서 쿠폰 줄의 쿠폰 수, 회색 면의 작은 제목)"),
    ("gray-500", "#ffffff", "밝은 테마의 보조 글자"),
    ("gray-500", "gray-100", "옅은 회색 바탕의 보조 글자"),
    ("gray-600", "gray-50", "밝은 바탕의 본문 보조 글자"),
    ("blue-400", "gray-800", "어두운 테마 카드 위 강조 글자"),
    ("blue-400", "gray-900", "어두운 테마 바탕 위 강조 글자"),
    ("gray-400", "gray-800", "어두운 테마 카드 위 보조 글자"),
    ("gray-400", "gray-900", "어두운 테마 바탕 위 보조 글자"),
    ("#ffffff", "cta-600", "행동 유도 버튼의 흰 글자"),
    ("red-600", "gray-50", "밝은 바탕의 오류·판매중지 글자(장바구니·주문서)"),
)
# 테마가 정하지 않았으면 Tailwind 4 기본값으로 재는 색. 원본 화면은 오류·판매중지 글자에 red-600 을 쓰는데,
# 테마가 페이지 바탕(gray-50)을 물들이면 기본 빨강이 그 위에서 대비가 모자란다. 짝의 두 색을 모두 테마가 정하지 않았으면 보지 않는다
TAILWIND_DEFAULTS = {"red-600": "#e7000b"}
# 운영자에게 하는 말 — 화면 문구에 들어가면 방문자에게 그대로 보인다
OPERATOR_NOTE = re.compile(r"(?:입력해\s*주세요|입력하세요|교체해\s*주세요|교체하세요|교체해야|바꿔\s*주세요|준비된\s*뒤\s*연결|실제\s*[^\s]+\s*정보로)")
DEFAULT_ACCENT = "blue"
# 머리 메뉴의 풍부함 — 하위가 있는 상위 항목 수와 항목마다의 하위 수. shop·boards 는 하위를 스스로 가진다
MENU_MIN_GROUPS = 2
MENU_MIN_CHILDREN = 3
GROUP_KINDS = ("shop", "boards")
ELEMENT_ID = re.compile(r'(?<![\w-])id="([A-Za-z][\w-]*)"')
# 여는 태그 하나 — 속성값의 식에는 > 가 들어가므로(length > 0) 따옴표 안은 통째로 넘긴다
OPEN_TAG = re.compile(r'''<[A-Za-z](?:[^<>"']|"[^"]*"|'[^']*')*>''')
BLUE_TOKEN = re.compile(r"--color-blue-\d{2,3}:\s*#[0-9a-fA-F]{6}")
# 포인트 색 규칙과 그 본문. 원본이 넣어 둔 규칙은 Tailwind 의 다른 색 이름(var(--color-indigo-600) 등)을 가리킨다
ACCENT_RULE = re.compile(r'\[data-g7-accent="([a-z]+)"\]\s*\{([^{}]*)\}')
BASE_ACCENT_VALUE = re.compile(r"--color-blue-\d{2,3}:\s*var\(--color-[a-z]+-\d{2,3}\)")
CTA_SURFACE = "cta-600"
CTA_TEXT_RULE = re.compile(r"\.btn-cta\s*\{[^}]*?(?<![\w-])color:\s*(#[0-9a-fA-F]{6})\b")
COMMENT = re.compile(r"<!--.*?-->", re.S)
CSS_COMMENT = re.compile(r"/\*.*?\*/", re.S)
CLASS_ATTR = re.compile(r'class="([^"]*)"')
RESPONSIVE_PREFIX = re.compile(r"(?<![\w-])(?:sm|md|lg|xl|2xl):[a-z\[-]")
DATA_REF = re.compile(r'data-ref="([^"]+)"')
TRANSLATION_KEY = re.compile(r"\$t[:(]'?([A-Za-z0-9_\-]+(?:\.[A-Za-z0-9_\-]+)+)")
TEXT_NODE = re.compile(r">([^<>{}]*[가-힣][^<>{}]*)<")
THEME_COLOR = re.compile(r"--color-([a-z]+-\d{2,3}):\s*(#[0-9a-fA-F]{6})\b")
THEME_COLOR_ANY = re.compile(r"--color-([a-z]+-\d{2,3}):\s*([^;]+);")
HEX_COLOR = re.compile(r"#[0-9a-fA-F]{6}")
THEME_OPENING = re.compile(r"@theme\b[^{};]*\{")
ROOT_OPENING = re.compile(r"(?<![^\s};,]):root\s*\{")
CSS_RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
MIN_SURFACE_CONTRAST = 1.08
HERO_CLASS = re.compile(r"\bhs-slider")
# 12칸 분할을 단 여는 태그와 바로 뒤따르는 <responsive …/> 줄들, 그 가운데 태블릿 구간이 12칸 그대로인 것
SPLIT_WITH_VARIANTS = re.compile(r'class="[^"]*(?<![\w:-])grid-cols-12(?![\w-])[^"]*"(?:"[^"]*"|[^>"])*>\s*((?:<responsive\b[^>]*/>\s*)+)')
TABLET_VARIANT = re.compile(r'<responsive\b[^>]*on="tablet"[^>]*class="[^"]*(?<![\w:-])grid-cols-12(?![\w-])')
# 상품 목록이 받는 정렬 값(그 밖의 값은 서버가 422 로 거부한다)과 주소 속의 정렬·분류 값
SHOP_SORTS = frozenset({"latest", "sales", "price_asc", "price_desc", "reviews"})
SORT_PARAM = re.compile(r"/products\?(?:[^\"'\s]*&(?:amp;)?)?sort=([A-Za-z0-9_-]+)")
CATEGORY_PARAM = re.compile(r"/products\?(?:[^\"'\s]*&(?:amp;)?)?category=([A-Za-z0-9_-]+)")
TEXT_CLASS = re.compile(r'<(h[1-3]|p)\b[^>]*\bclass="([^"]*)"')
BODY_KEEP_RULE = re.compile(r"(?<![\w.#-])body(?::[\w-]+(?:\([^)]*\))?)*\s*(?:,[^{]*)?\{[^}]*word-break:\s*keep-all")
HEADING_KEEP_RULE = re.compile(r"h1\s*,\s*h2\s*,\s*h3[^{]*\{[^}]*word-break:\s*keep-all")
CSS_ESCAPE = re.compile(r"[^A-Za-z0-9_-]")
RADIUS_STEPS = ("xs", "sm", "md", "lg", "xl", "2xl", "3xl")
RADIUS_TOKEN = re.compile(r"--radius-([a-z0-9]+):\s*([^;]+);")
LENGTH = re.compile(r"(\d*\.?\d+)(px|rem)?")
ROOT_FONT_PX = 16
HOME_LAYOUT = "layouts/home.g7.html"
HOME_PARTIAL_DIR = "layouts/partials/home/"
MOTION_SCRIPT = Path("src/support/scrollReveal.ts")
MOTION_RULE = ".g7-reveal"
MOTION_CLASS = re.compile(r"(?<![\w-])g7-(?:reveal-group|reveal|lift)(?![\w-])")
REVEAL_CLASS = re.compile(r"(?<![\w-])g7-reveal(?:-group)?(?![\w-])")
# 움직임 클래스를 단 여는 태그와, 바로 뒤따르는 <responsive …/> 줄들
MOTION_WITH_VARIANTS = re.compile(
    r'class="([^"]*(?<![\w-])g7-(?:reveal-group|reveal|lift)(?![\w-])[^"]*)"(?:"[^"]*"|[^>"])*>\s*((?:<responsive\b[^>]*/>\s*)+)'
)
MOTION_ENTRY = Path("src/index.ts")
MOTION_CALL = "startScrollReveal"
PAGE_CONTAINER = re.compile(r'<container\b[^>]*?\bdata-type="layout"[^>]*?\bclass="([^"]*)"')
PAGE_MAX_WIDTH = re.compile(r"(?<![\w:-])max-w-(?!none\b|full\b|screen\b)[\w\[\]./-]+")


@dataclass(frozen=True)
class Finding:
    level: str
    key: str
    message: str


def read(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def read_json(path: Path) -> dict:
    return json.loads(read(path))


def strip_comments(text: str) -> str:
    return COMMENT.sub("", text)


def layout_files(root: Path) -> list:
    return sorted((root / "layouts").rglob("*.g7.html"))


def relative_names(root: Path) -> set:
    return {path.relative_to(root).as_posix() for path in layout_files(root)}


def joined_layouts(root: Path) -> str:
    return "\n".join(strip_comments(read(path)) for path in layout_files(root))


def check_layouts_kept(root: Path, base: Path) -> list:
    missing = sorted(relative_names(base) - relative_names(root))
    return [Finding(ERROR, "layout-missing", f"원본에 있던 레이아웃이 없습니다: {name}") for name in missing]


def check_extension_points_kept(root: Path, base: Path) -> list:
    slots, _ = layout_names.lost_names(root, base)
    return [
        Finding(ERROR, "extension-point-missing", f"확장이 붙는 자리가 사라졌습니다: {name} ({where(screens)})")
        for name, screens in sorted(slots.items())
    ]


def check_anchor_refs(root: Path, base: Path) -> list:
    _, refs = layout_names.lost_names(root, base)
    return [
        Finding(ERROR, "anchor-missing", f"가입·내 정보 화면의 노드 이름이 없습니다: {name} ({where(refs[name])})")
        for name in ANCHOR_REFS
        if name in refs
    ]


def where(screens: list) -> str:
    """원본에서 그 이름이 나오던 화면. 다른 화면으로 옮겼을 때도 무엇이 비었는지 알 수 있게 적는다."""
    more = f" 외 {len(screens) - SHOWN_SCREENS}곳" if len(screens) > SHOWN_SCREENS else ""
    return f"원본의 {', '.join(screens[:SHOWN_SCREENS])}{more}에 있던 것"


def route_pairs(root: Path) -> set:
    routes = read_json(root / "routes.json").get("routes", [])
    return {(str(route.get("path")), str(route.get("layout"))) for route in routes}


def check_routes_kept(root: Path, base: Path) -> list:
    return [
        Finding(ERROR, "route-missing", f"원본의 라우트가 없거나 다른 레이아웃을 가리킵니다: {path} → {layout}")
        for path, layout in sorted(route_pairs(base) - route_pairs(root))
    ]


def check_error_layouts(root: Path) -> list:
    declared = read_json(root / "template.json").get("error_config", {}).get("layouts", {})
    if not declared:
        return [Finding(ERROR, "error-config-missing", "template.json 에 error_config.layouts 가 없습니다")]
    return [
        Finding(ERROR, "error-layout-missing", f"오류 레이아웃 파일이 없습니다: {name}.g7.html (상황 {code})")
        for code, name in sorted(declared.items())
        if not (root / "layouts" / f"{name}.g7.html").is_file()
    ]


def g7_root(root: Path) -> Path | None:
    """테마가 <그누보드7>/templates/_bundled/<식별자> 에 있으면 그누보드7 뿌리. 아니면 None."""
    if root.parent.name == "_bundled" and root.parent.parent.name == "templates":
        candidate = root.parents[2]
        if (candidate / "artisan").is_file():
            return candidate
    return None


def still_stale(root: Path, paths: list) -> list:
    """짝 .json 보다 늦게 고친 원본 가운데 굽기 대조(layout:decompile --check)가 다르다고 하는 것만 돌려준다.

    굽기는 결과가 같으면 짝을 다시 쓰지 않아서, 공백만 바뀐 원본은 시각만 늦고 내용은 최신이다.
    그누보드7 안이 아니거나 php 가 없거나 대조를 못 하면 모두 오래된 것으로 본다(모르면 다시 굽게).
    """
    g7 = g7_root(root)
    if g7 is None or shutil.which("php") is None:
        return list(paths)
    stale = []
    for path in paths:
        try:
            result = subprocess.run(
                ["php", "artisan", "layout:decompile", path.relative_to(g7).as_posix(), "--check"],
                cwd=g7,
                capture_output=True,
                timeout=BAKE_CHECK_TIMEOUT_S,
            )
        except (OSError, subprocess.TimeoutExpired):
            stale.append(path)
            continue
        if result.returncode != 0:
            stale.append(path)
    return stale


def check_baked(root: Path, confirm=still_stale) -> list:
    found = []
    newer = []
    for path in layout_files(root):
        pair = path.with_name(path.name.replace(".g7.html", ".json"))
        if not pair.is_file():
            found.append(Finding(ERROR, "not-baked", f"짝 .json 이 없습니다(python tools/bake.py 로 굽기): {path.relative_to(root).as_posix()}"))
        elif pair.stat().st_mtime < path.stat().st_mtime:
            newer.append(path)
    for path in confirm(root, newer) if newer else []:
        found.append(Finding(ERROR, "not-baked", f"짝 .json 이 원본보다 오래됐습니다(python tools/bake.py 로 굽기): {path.relative_to(root).as_posix()}"))
    return found


def check_responsive_prefix(root: Path) -> list:
    found = []
    for path in layout_files(root):
        classes = " ".join(CLASS_ATTR.findall(strip_comments(read(path))))
        if RESPONSIVE_PREFIX.search(classes):
            name = path.relative_to(root).as_posix()
            found.append(
                Finding(ERROR, "responsive-prefix", f"Tailwind 반응형 접두를 썼습니다(<responsive on> 으로 바꾸기): {name}")
            )
    return found


def check_page_width(root: Path) -> list:
    """같은 구역(layouts/<폴더>)의 화면 가운데 일부만 바깥 칸에 폭 상한을 둔 곳.

    목록은 화면 폭을 다 쓰는데 글 보기·글쓰기만 좁으면, 목록에서 글을 열 때마다 본문 칸이 줄었다 늘었다 한다
    (원본의 게시판 글 보기·글쓰기가 max-w-4xl 이었다). 같은 구역에 폭 전체를 쓰는 화면이 하나도 없으면 묻지 않는다.
    """
    folders: dict = {}
    for path in layout_files(root):
        relative = path.relative_to(root / "layouts")
        if relative.parts[0] == "partials" or len(relative.parts) < 2:
            continue
        match = PAGE_CONTAINER.search(strip_comments(read(path)))
        if match:
            folders.setdefault(relative.parts[0], []).append((relative.as_posix(), PAGE_MAX_WIDTH.search(match.group(1))))
    found = []
    for pages in folders.values():
        full = [name for name, limit in pages if limit is None]
        if not full:
            continue
        for name, limit in pages:
            if limit is not None:
                found.append(
                    Finding(
                        ERROR,
                        "page-width",
                        f"같은 구역의 {full[0]} 은 폭 전체를 쓰는데 {name} 의 바깥 칸만 {limit.group(0)} 입니다"
                        "(화면을 옮길 때 본문 폭이 바뀐다. apply_body.py 가 게시판 글 보기·글쓰기는 맞춘다)",
                    )
                )
    return found


def check_hero_not_hardcoded(root: Path) -> list:
    return [
        Finding(ERROR, "hero-hardcoded", f"레이아웃에 히어로 슬라이더 마크업이 있습니다: {path.relative_to(root).as_posix()}")
        for path in layout_files(root)
        if HERO_CLASS.search(strip_comments(read(path)))
    ]


def check_new_layout_text(root: Path, base: Path) -> list:
    """원본에 없던 레이아웃의 글자 노드에 한글이 직접 적혀 있으면 번역 키로 옮기라고 알린다."""
    found = []
    for name in sorted(relative_names(root) - relative_names(base)):
        match = TEXT_NODE.search(strip_comments(read(root / name)))
        if match:
            found.append(
                Finding(ERROR, "literal-text", f"문구를 $t 키로 옮기세요: {name} — “{match.group(1).strip()[:30]}”")
            )
    return found


def load_lang(path: Path) -> dict:
    def resolve(value):
        if isinstance(value, dict) and list(value.keys()) == ["$partial"]:
            return resolve(read_json(path.parent / value["$partial"]))
        if isinstance(value, dict):
            return {key: resolve(item) for key, item in value.items()}
        return value

    return resolve(read_json(path))


def has_key(tree: dict, dotted: str) -> bool:
    node = tree
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    return True


def check_translation_keys(root: Path) -> list:
    """템플릿이 소유한 번역 키(첫 마디가 템플릿 lang 에 있는 것)가 ko·en 모두에 있는지 본다."""
    langs = {name: load_lang(root / "lang" / f"{name}.json") for name in ("ko", "en")}
    owned = set(langs["ko"]) | set(langs["en"])
    keys = {key for key in TRANSLATION_KEY.findall(joined_layouts(root)) if key.split(".")[0] in owned}
    return [
        Finding(ERROR, "translation-missing", f"번역 키가 lang/{name}.json 에 없습니다: {key}")
        for key in sorted(keys)
        for name, tree in langs.items()
        if not has_key(tree, key)
    ]


def lang_value(tree: dict, dotted: str):
    node = tree
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node if isinstance(node, str) else None


def check_operator_notes(root: Path, base: Path) -> list:
    """새 레이아웃이 화면에 띄우는 문구에 운영자에게 하는 말(「입력해 주세요」, 「교체해 주세요」)이 섞였는지 본다.

    그런 말은 방문자에게 그대로 보인다. 운영자에게 남길 말은 조각의 주석에 쓰고, 화면에는 방문자에게 하는 말을 둔다.
    """
    ko = root / "lang" / "ko.json"
    if not ko.is_file():
        return []
    tree = load_lang(ko)
    used = set()
    for name in relative_names(root) - relative_names(base):
        used.update(TRANSLATION_KEY.findall(strip_comments(read(root / name))))
    notes = sorted(key for key in used if OPERATOR_NOTE.search(lang_value(tree, key) or ""))
    if not notes:
        return []
    shown = ", ".join(notes[:6]) + (" 등" if len(notes) > 6 else "")
    return [
        Finding(
            ERROR,
            "operator-note",
            f"화면 문구 {len(notes)}개가 운영자에게 하는 말입니다(방문자에게 그대로 보임). 방문자에게 하는 말로 바꾸고 안내는 조각의 주석으로 옮기기: {shown}",
        )
    ]


def luminance(color: str) -> float:
    channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4 for value in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first: str, second: str) -> float:
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def css_blocks(css: str, opening: re.Pattern) -> list:
    """여는 줄이 opening 과 맞는 구간의 안쪽. 안에 다른 구간(@keyframes 등)이 있어도 짝이 맞는 중괄호까지 읽는다."""
    blocks = []
    for match in opening.finditer(css):
        depth, end = 1, match.end()
        while depth and end < len(css):
            depth += {"{": 1, "}": -1}.get(css[end], 0)
            end += 1
        blocks.append(css[match.end() : end - 1 if depth == 0 else end])
    return blocks


def theme_colors(root: Path) -> dict:
    """테마가 @theme 과 :root 에 정한 색. 꼬리처럼 한 곳에서만 바꾼 값은 화면 전체의 색이 아니라 읽지 않는다."""
    css = root / "src" / "styles" / "main.css"
    if not css.is_file():
        return {}
    text = CSS_COMMENT.sub("", read(css))
    theme_css = "\n".join(css_blocks(text, THEME_OPENING) + css_blocks(text, ROOT_OPENING))
    return {name: value.lower() for name, value in THEME_COLOR.findall(theme_css)}


def resolve_color(name: str, colors: dict):
    """'#rrggbb' 는 그대로, 테마 이름은 템플릿이 정한 값으로 푼다(정하지 않았으면 None)."""
    return name if name.startswith("#") else colors.get(name)


def cta_text_color(root: Path):
    """.btn-cta 가 글자색을 '#rrggbb' 로 직접 정했으면 그 값(밝은 행동 유도 색에 짙은 글자를 쓰는 시안). 없으면 None — 흰 글자로 본다."""
    css = root / "src" / "styles" / "main.css"
    if not css.is_file():
        return None
    match = CTA_TEXT_RULE.search(CSS_COMMENT.sub("", read(css)))
    return match.group(1).lower() if match else None


def check_contrast(root: Path) -> list:
    colors = theme_colors(root)
    cta_ink = cta_text_color(root)
    found = []
    for text_name, back_name, usage in CONTRAST_PAIRS:
        if back_name == CTA_SURFACE and cta_ink:
            text_name, usage = cta_ink, "행동 유도 버튼의 글자(.btn-cta 의 color)"
        text_color, back_color = resolve_color(text_name, colors), resolve_color(back_name, colors)
        if text_color is None and back_color is None:
            continue  # 템플릿이 두 색을 모두 바꾸지 않았으면 원본 짝이라 보지 않는다
        text_color, back_color = text_color or TAILWIND_DEFAULTS.get(text_name), back_color or TAILWIND_DEFAULTS.get(back_name)
        if text_color is None or back_color is None:
            continue  # 한쪽이 원본 값이고 그 값을 모르면 보지 않는다
        ratio = contrast(text_color, back_color)
        if ratio < MIN_CONTRAST:
            found.append(
                Finding(ERROR, "contrast", f"{usage}: {text_name} × {back_name} 대비 {ratio:.2f} (기준 {MIN_CONTRAST})")
            )
    return found


def check_accent_setting(root: Path) -> list:
    """테마가 강조색 묶음(--color-blue-*)을 정했는데 템플릿 설정의 포인트 색 기본값을 다른 색으로 바꿨는지 본다.

    포인트 색이 blue 가 아니면 그 색이 강조색 묶음을 통째로 덮어, 테마가 고른 색이 화면에 나오지 않는다.
    """
    css = root / "src" / "styles" / "main.css"
    defaults = root / "config" / "settings" / "defaults.json"
    if not css.is_file() or not defaults.is_file():
        return []
    text = CSS_COMMENT.sub("", read(css))
    in_theme = any(BLUE_TOKEN.search(block) for block in css_blocks(text, THEME_OPENING))
    bound = sorted({name for name, body in ACCENT_RULE.findall(text) if BLUE_TOKEN.search(body) and not BASE_ACCENT_VALUE.search(body)})
    if bound and not in_theme:
        return [
            Finding(
                ERROR,
                "accent-bound-palette",
                f"강조색 묶음(--color-blue-*)을 포인트 색 규칙([data-g7-accent=\"{bound[0]}\"]) 안에만 정했습니다. 운영자가 포인트 색을 바꾸면 테마의 색이 사라지므로 @theme 블록으로 옮기고 포인트 색 기본값은 '{DEFAULT_ACCENT}'로 둡니다",
            )
        ]
    if not in_theme:
        return []
    accent = (read_json(defaults).get("defaults", {}).get("branding") or {}).get("accent")
    if accent in (None, "", DEFAULT_ACCENT):
        return []
    return [
        Finding(
            ERROR,
            "accent-override",
            f"템플릿 설정의 포인트 색 기본값이 '{accent}'입니다. 테마가 정한 강조색을 덮으므로 '{DEFAULT_ACCENT}'로 둡니다(config/settings/defaults.json 의 branding.accent)",
        )
    ]


def check_color_format(root: Path) -> list:
    """대비 검사는 '#rrggbb' 값만 읽는다. 다른 표기로 적은 테마 색은 검사에서 빠지므로 알린다."""
    css = root / "src" / "styles" / "main.css"
    if not css.is_file():
        return []
    watched = {name for pair in CONTRAST_PAIRS for name in pair[:2] if not name.startswith("#")}
    found = []
    # @theme 블록만 본다 — 포인트 색 선택 블록([data-g7-accent])은 원래 var() 로 적는 곳이다.
    theme_css = "\n".join(css_blocks(CSS_COMMENT.sub("", read(css)), THEME_OPENING))
    for name, value in THEME_COLOR_ANY.findall(theme_css):
        if name in watched and not HEX_COLOR.fullmatch(value.strip()):
            found.append(
                Finding(WARNING, "color-format", f"--color-{name} 값이 #rrggbb 가 아니라 대비를 계산하지 못했습니다: {value.strip()}")
            )
    return found


def check_css_overrides(root: Path) -> list:
    """template.json 이 선언한 확장 CSS 덮기 파일의 원본이 있는지 본다."""
    declared = read_json(root / "template.json").get("extension_css_overrides", [])
    found = []
    for item in declared:
        source = root / "src" / "styles" / "overrides" / f"{item.get('target')}.css"
        if not source.is_file():
            found.append(
                Finding(ERROR, "override-missing", f"덮기 CSS 원본이 없습니다: {source.relative_to(root).as_posix()}")
            )
        if not str(item.get("path", "")).startswith("dist/"):
            found.append(Finding(ERROR, "override-path", f"덮기 CSS 의 path 는 dist/ 아래여야 합니다: {item.get('path')}"))
    return found


def check_hero_fit(root: Path) -> list:
    """히어로 글 상자에 스크롤이 생기지 않게 하는 덮기 CSS 가 지금의 자산과 같고 화면까지 실리는지 본다."""
    try:
        planned = apply_hero.plan_hero(root)
    except apply_header.ApplyError as error:
        return [Finding(ERROR, "hero-fit", f"히어로 덮기 CSS 의 표식이 어긋났습니다: {error}")]
    if planned:
        names = ", ".join(relative.as_posix() for relative in planned)
        override = root / apply_hero.STYLE_FILE
        is_old = override.is_file() and "g7-harness:hero-fit" in read(override)
        reason = "히어로 덮기 CSS 의 하네스 구간이 지금 도구의 것과 다릅니다(옛 구간이거나 손으로 고침)" if is_old else "히어로 글이 좁은 폭에서 스크롤되거나 잘립니다"
        return [Finding(ERROR, "hero-fit", f"{reason}. tools/apply_hero.py 를 돌리세요: {names}")]
    if not apply_hero.ships_overrides(root):
        return [Finding(ERROR, "hero-fit", "vite.config.ts 가 덮기 CSS 를 dist/ 로 옮기지 않아 화면에 실리지 않습니다(authoring 4절)")]
    return []


def check_dark_surfaces(root: Path) -> list:
    """어두운 테마에서 회색 900 은 페이지 바탕, 800 은 카드 바탕이다. 둘이 거의 같으면 카드가 바탕에 묻힌다."""
    colors = theme_colors(root)
    page, card = colors.get("gray-900"), colors.get("gray-800")
    if page is None or card is None:
        return []
    ratio = contrast(page, card)
    if ratio >= MIN_SURFACE_CONTRAST:
        return []
    message = f"어두운 테마의 바탕(gray-900)과 카드(gray-800)가 거의 같은 색입니다: 대비 {ratio:.2f} (기준 {MIN_SURFACE_CONTRAST})"
    return [Finding(WARNING, "dark-surface", message)]


def check_override_button(root: Path) -> list:
    """덮기 CSS 가 단추 바탕색을 바꾸면 글자색도 함께 정해야 한다(밝은 배너에서는 플러그인 글자색이 짙다)."""
    folder = root / "src" / "styles" / "overrides"
    if not folder.is_dir():
        return []
    found = []
    for path in sorted(folder.glob("*.css")):
        for selector, body in CSS_RULE.findall(CSS_COMMENT.sub("", read(path))):
            sets_background = re.search(r"(?<![\w-])background(?:-color)?\s*:", body)
            sets_color = re.search(r"(?<![\w-])color\s*:", body)
            if "button" in selector and ":hover" not in selector and sets_background and not sets_color:
                name = path.relative_to(root).as_posix()
                found.append(
                    Finding(ERROR, "override-button-color", f"단추 바탕색만 바꾸고 글자색을 정하지 않았습니다: {name} — {selector.strip()}")
                )
    return found


def check_license(root: Path) -> list:
    if (root / "LICENSE").is_file():
        return []
    return [Finding(ERROR, "license-missing", "LICENSE 파일이 없습니다(원 저작권 고지를 유지해야 합니다)")]


def check_identifier(root: Path, base: Path) -> list:
    old_id = read_json(base / "template.json")["identifier"]
    new_id = read_json(root / "template.json")["identifier"]
    if old_id == new_id:
        return [Finding(ERROR, "identifier-same", f"식별자가 원본과 같습니다: {new_id}")]
    names = [path.relative_to(root).as_posix() for path in layout_files(root) if old_id in read(path)]
    return [Finding(WARNING, "identifier-leftover", f"원본 식별자가 남아 있습니다: {name}") for name in names]


def to_pixels(value: str):
    """'4px', '0.5rem', '0' 을 픽셀 수로 바꾼다. 다른 꼴이면 None."""
    match = LENGTH.fullmatch(value.strip())
    if not match:
        return None
    return float(match.group(1)) * (ROOT_FONT_PX if match.group(2) == "rem" else 1)


def check_shape(root: Path) -> list:
    """모서리 값(--radius-*)을 덮었으면 일곱 단계를 모두, 작은 것부터 커지게 적었는지 본다."""
    css = root / "src" / "styles" / "main.css"
    if not css.is_file():
        return []
    given = dict(RADIUS_TOKEN.findall(" ".join(css_blocks(CSS_COMMENT.sub("", read(css)), THEME_OPENING))))
    if not given:
        return []
    missing = [step for step in RADIUS_STEPS if step not in given]
    if missing:
        return [Finding(WARNING, "shape-partial", f"모서리 값을 일부만 덮었습니다(빠진 단계: {', '.join(missing)}). 화면마다 모서리가 섞입니다")]
    sizes = [to_pixels(given[step]) for step in RADIUS_STEPS]
    if None in sizes:
        return [Finding(ERROR, "shape-value", "모서리 값은 px 나 rem 길이로 적습니다(예: 4px, 0.5rem)")]
    if sizes != sorted(sizes):
        return [Finding(ERROR, "shape-order", "모서리 값이 단계 순서대로 커지지 않습니다(xs ≤ sm ≤ md ≤ lg ≤ xl ≤ 2xl ≤ 3xl)")]
    return []


def check_serif_font(root: Path) -> list:
    """제목·가격까지 Pretendard 로 나오는지, 곧 명조를 쓰는 자리가 없는지 본다."""
    places = serif_font.serif_places(root)
    if not places:
        return []
    return [
        Finding(
            WARNING,
            "serif-font",
            f"명조(세리프)로 나오는 자리가 {len(places)}곳 있습니다: {' / '.join(places)}. "
            "시안이 명조여도 Pretendard 로 옮깁니다(--font-serif: var(--font-sans);). 사용자가 명조를 직접 요구했으면 그대로 두고 보고에 적습니다",
        )
    ]


def check_layered_rules(root: Path, base: Path) -> list:
    base_css = base / "src/styles/main.css"
    lost = layered_rules.lost_rules(root, read(base_css) if base_css.is_file() else "")
    if not lost:
        return []
    shown = ", ".join(lost[:3]) + (f" 외 {len(lost) - 3}곳" if len(lost) > 3 else "")
    return [
        Finding(WARNING, "layer-loses", f"@layer 안에 적어 부품의 유틸리티 클래스에 지는 규칙(화면에 듣지 않는다): {shown}. 규칙을 @layer 밖으로 옮긴다(authoring 7절)")
    ]


def check_korean_break(root: Path, base: Path) -> list:
    """main.css 가 body 에 word-break: keep-all 을 걸었는지 본다.

    한국어는 기본 줄바꿈이 글자 사이 어디서나 끊어서, 「살핍니 / 다」처럼 낱말이 갈린다.
    원본 화면(주문서의 결제 수단 칸 등)도 이 규칙에 기대므로, 새 레이아웃에 break-keep 을 다 달아도 body 규칙이 없으면 알린다.
    새 레이아웃의 제목(h1~h3)과 문단(p) 가운데 break-keep 이 없는 수도 함께 센다(h1, h2, h3 규칙이 있으면 문단만).
    """
    css = root / "src" / "styles" / "main.css"
    rules = CSS_COMMENT.sub("", read(css)) if css.is_file() else ""
    if BODY_KEEP_RULE.search(rules):
        return []
    tags = ("p",) if HEADING_KEEP_RULE.search(rules) else ("h1", "h2", "h3", "p")
    loose = 0
    for name in relative_names(root) - relative_names(base):
        for tag, value in TEXT_CLASS.findall(strip_comments(read(root / name))):
            loose += tag in tags and "break-keep" not in value.split()
    also = f", 새 레이아웃의 제목·문단 {loose}개에도 break-keep 이 없습니다" if loose else ""
    return [
        Finding(
            WARNING,
            "korean-break",
            f"main.css 에 body 의 word-break: keep-all 규칙이 없어 원본 화면(주문서 결제 수단 칸 등)의 한국어가 낱말 가운데에서 끊깁니다{also}(main.css 의 @layer base 에 body {{ word-break: keep-all; overflow-wrap: break-word; }} 를 한 번 적는다)",
        )
    ]


def template_settings(root: Path) -> dict:
    defaults = root / "config" / "settings" / "defaults.json"
    return read_json(defaults) if defaults.is_file() else {}


def header_defaults(root: Path) -> dict:
    return template_settings(root).get("defaults", {}).get("header") or {}


def header_menu(root: Path) -> list:
    menu = header_defaults(root).get("menu")
    return [item for item in menu if isinstance(item, dict)] if isinstance(menu, list) else []


def section_ids(root: Path) -> set:
    """화면에 나오는 id — 직접 적은 id, 그리고 id 를 적지 않은 요소의 data-ref(코어가 그 이름을 id 로 낸다)."""
    layouts = joined_layouts(root)
    named = {match.group(1) for tag in OPEN_TAG.findall(layouts) if not ELEMENT_ID.search(tag) and (match := DATA_REF.search(tag))}
    return set(ELEMENT_ID.findall(layouts)) | named


def check_header_button(root: Path) -> list:
    """머리 신청 단추의 기본값이 화면에 나오고 갈 곳이 있는 값인지 본다."""
    problems = header_button.button_problems(header_defaults(root), section_ids(root))
    return [Finding(ERROR, "header-cta", problem) for problem in problems]


def check_menu_shape(root: Path) -> list:
    """코어가 거절할 메뉴 값 — 켜 둔 항목이 하나도 없거나 목록이 아니어도 반영은 막히므로 다른 검사보다 먼저 본다."""
    field = (template_settings(root).get("schema") or {}).get("header", {}).get("menu") or {}
    menu = header_defaults(root).get("menu")
    problems = menu_shape.menu_problems(menu, field) if field and menu is not None else []
    return [Finding(ERROR, "menu-refused", f"코어가 메뉴 기본값을 거절해 반영(template:update)이 멈춥니다: {problem}") for problem in problems]


def check_menu(root: Path) -> list:
    """머리 메뉴 기본값이 충분히 풍부한지, 메가 메뉴 판의 문구가 있는지, 구역 주소(/#구역)가 실제 구역을 가리키는지 본다."""
    found = check_menu_shape(root)
    menu = [item for item in header_menu(root) if item.get("is_active", True) is not False]
    if not menu:
        return found
    groups = [item for item in menu if item.get("kind") in GROUP_KINDS or item.get("children")]
    thin = [str(item.get("id")) for item in menu if item.get("kind") == "link" and 0 < len(item.get("children") or []) < MENU_MIN_CHILDREN]
    if len(groups) < MENU_MIN_GROUPS or thin:
        detail = f"하위가 있는 상위 항목 {len(groups)}개(기준 {MENU_MIN_GROUPS}개 이상)" + (f", 하위가 {MENU_MIN_CHILDREN}개 미만인 항목: {', '.join(thin)}" if thin else "")
        found.append(Finding(WARNING, "menu-thin", f"머리 메뉴가 빈약합니다 — {detail}. 상위 넷에서 여섯, 하위 셋에서 여섯으로 짠다"))
    ko = root / "lang" / "ko.json"
    tree = load_lang(ko) if ko.is_file() else {}
    # 판을 여는 항목 — 하위가 있는 직접 주소 항목과, 하위를 스스로 가지는 자동 항목(쇼핑, 게시판)
    opens_panel = lambda item: item.get("kind") in GROUP_KINDS or (item.get("kind") == "link" and item.get("children"))
    missing = [str(item.get("id")) for item in menu if opens_panel(item) and not lang_value(tree, f"nav.mega.{item.get('id')}.description")]
    if missing:
        found.append(Finding(WARNING, "mega-copy", f"메가 메뉴 판의 소개 문구(nav.mega.<id>.description)가 없는 항목: {', '.join(missing)}"))
    for item in menu:
        kids = [child for child in item.get("children") or [] if isinstance(child, dict)]
        described = [bool(lang_value(tree, f"nav.mega.{child.get('id')}.description")) for child in kids]
        if any(described) and not all(described):
            bare = [str(child.get("id")) for child, has in zip(kids, described) if not has]
            found.append(Finding(WARNING, "mega-copy", f"한 판 안에서 한 줄 설명이 있는 링크와 없는 링크가 섞였습니다({item.get('id')}): 설명 없음 {', '.join(bare)}"))
    ids = section_ids(root)
    links = [child for item in menu for child in [item, *(item.get("children") or [])] if isinstance(child, dict)]
    broken = sorted({str(link.get("url")) for link in links if "#" in str(link.get("url") or "") and str(link.get("url")).split("#", 1)[1] not in ids})
    if broken:
        found.append(Finding(ERROR, "menu-anchor", f"메뉴의 구역 주소가 가리키는 id 가 화면 원본에 없습니다: {', '.join(broken)}"))
    for item in menu:
        urls = [str(child.get("url")) for child in item.get("children") or [] if isinstance(child, dict) and child.get("url")]
        if len(urls) != len(set(urls)):
            found.append(Finding(WARNING, "menu-duplicate", f"하위 메뉴 여럿이 같은 주소로 갑니다: {item.get('id')}"))
    return found


def check_tablet_split(root: Path, base: Path) -> list:
    """새 조각의 12칸 분할이 태블릿 구간에서도 그대로인지 본다(안쪽 칸이 좁아져 글이 한두 글자씩 꺾인다)."""
    found = []
    for name in sorted(relative_names(root) - relative_names(base)):
        text = strip_comments(read(root / name))
        if any(TABLET_VARIANT.search(variants) for variants in SPLIT_WITH_VARIANTS.findall(text)):
            found.append(
                Finding(WARNING, "tablet-split", f"태블릿 구간에서도 12칸 분할을 그대로 씁니다(위아래로 쌓거나 칸 수를 줄이기): {name}")
            )
    return found


def link_sources(root: Path, base: Path) -> dict:
    """새로 쓴 주소가 들어 있는 글 — 새 레이아웃과 메뉴 기본값."""
    sources = {name: strip_comments(read(root / name)) for name in sorted(relative_names(root) - relative_names(base))}
    defaults = root / "config" / "settings" / "defaults.json"
    if defaults.is_file():
        sources["config/settings/defaults.json"] = read(defaults)
    return sources


def check_shop_links(root: Path, base: Path) -> list:
    """상품 목록 주소에 서버가 모르는 정렬 값이나 이름으로 된 분류를 썼는지 본다(지어낸 주소)."""
    found = []
    for name, text in link_sources(root, base).items():
        sorts = sorted(set(SORT_PARAM.findall(text)) - SHOP_SORTS)
        if sorts:
            found.append(
                Finding(ERROR, "shop-sort", f"상품 목록에 없는 정렬 값입니다({', '.join(sorts)}). 쓸 수 있는 값: {', '.join(sorted(SHOP_SORTS))}: {name}")
            )
        categories = sorted(value for value in set(CATEGORY_PARAM.findall(text)) if not value.isdigit())
        if categories:
            found.append(
                Finding(WARNING, "shop-category", f"분류 주소는 그 사이트의 숫자 번호라 이름으로는 걸러지지 않습니다({', '.join(categories)}): {name}")
            )
    return found


def built_css(root: Path) -> str:
    return "".join(read(path) for path in sorted((root / "dist").rglob("*.css"))) if (root / "dist").is_dir() else ""


def is_built(name: str, css: str) -> bool:
    """클래스가 빌드된 CSS 에 선택자로 있는가(Tailwind 는 `:`, `/`, `[`, `.` 같은 글자 앞에 역빗금을 붙인다)."""
    return f".{CSS_ESCAPE.sub(lambda match: chr(92) + match.group(0), name)}" in css


def check_classes_built(root: Path, base: Path) -> list:
    """새 레이아웃이 글로 적은 클래스가 빌드된 CSS 에 들어갔는지 본다. 빌드 전이면(dist 없음) 보지 않는다."""
    css = built_css(root)
    if not css:
        return []
    used = set()
    for name in relative_names(root) - relative_names(base):
        for value in CLASS_ATTR.findall(strip_comments(read(root / name))):
            used.update(layout_expr.class_words(value))
    missing = sorted(name for name in used if not is_built(name, css))
    if not missing:
        return []
    shown = ", ".join(missing[:8]) + (" 등" if len(missing) > 8 else "")
    return [Finding(WARNING, "class-not-built", f"새 레이아웃의 클래스 {len(missing)}개가 빌드된 CSS 에 없습니다(오타이거나 다시 빌드해야 함): {shown}")]


def check_single_braces(root: Path) -> list:
    """식을 한 겹 중괄호로 쓴 곳. 굽기는 경고하지 않고, 표시 조건이면 뜻대로 듣지 않는다(견주는 식이면 구역이 영영 숨는다)."""
    found = []
    for path in layout_files(root):
        name = path.relative_to(root).as_posix()
        found.extend(
            Finding(ERROR, "single-brace", f"식은 두 겹 중괄호로 씁니다({{{{…}}}}): {name} — {snippet}")
            for snippet in dict.fromkeys(layout_expr.single_braces(read(path)))
        )
    return found


def check_empty_sections(root: Path, base: Path) -> list:
    """새 홈 조각이 자료 목록을 그리면서, 자료가 0건일 때 제목까지 함께 숨기지 않는 곳(머리글과 단추만 남는다).

    조각이 부르는 조각은 그 자리에 펼쳐서 읽는다. 다른 새 조각만 부르는 조각은 따로 보지 않는다(바깥 조각의 조건을 모르기 때문).
    """
    home = root / HOME_LAYOUT
    if not home.is_file():
        return []
    layout = read(home)
    sources = layout_expr.source_ids(layout)

    def load(src: str) -> str:
        path = root / "layouts" / src
        return read(path) if path.is_file() else ""

    partials = {name.removeprefix("layouts/"): name for name in new_home_partials(root, base)}
    nested = {src for own in partials for src in layout_expr.include_sources(load(own))} - layout_expr.include_sources(layout)
    found = []
    for src, name in partials.items():
        if src in nested:
            continue
        guards = layout_expr.include_guards(layout, src)
        found.extend(
            Finding(
                ERROR,
                "empty-section",
                f"자료({source})가 0건이면 머리글(과 안내 문장)만 남습니다. 제목까지 품은 바깥 요소에 자료가 있을 때만 보이는 data-if 를 답니다: {name}",
            )
            for source in layout_expr.unguarded_lists(layout_expr.expand(load(src), load, frozenset({src})), sources)
            if not any(layout_expr.mentions(guard, source) for guard in guards)
        )
    return found


def new_home_partials(root: Path, base: Path) -> list:
    return sorted(name for name in relative_names(root) - relative_names(base) if name.startswith(HOME_PARTIAL_DIR))


def motion_installed(root: Path) -> bool:
    css = root / "src" / "styles" / "main.css"
    entry = root / MOTION_ENTRY
    return (
        (root / MOTION_SCRIPT).is_file()
        and css.is_file()
        and MOTION_RULE in CSS_COMMENT.sub("", read(css))
        and entry.is_file()
        and MOTION_CALL in read(entry)
    )


def dropped_in_responsive(text: str) -> bool:
    """움직임 클래스를 단 요소의 폭 구간 class 가 그 클래스를 빠뜨렸는지 본다(구간 class 는 전체를 갈아 끼운다)."""
    for own, variants in MOTION_WITH_VARIANTS.findall(text):
        wanted = set(MOTION_CLASS.findall(own))
        if any(wanted - set(MOTION_CLASS.findall(variant)) for variant in CLASS_ATTR.findall(variants)):
            return True
    return False


def check_motion(root: Path, base: Path) -> list:
    sources = {path.relative_to(root).as_posix(): strip_comments(read(path)) for path in layout_files(root)}
    found = []
    if any(MOTION_CLASS.search(text) for text in sources.values()) and not motion_installed(root):
        found.append(
            Finding(ERROR, "motion-missing", "레이아웃이 움직임 클래스(g7-reveal 등)를 쓰는데 규칙이나 스크립트가 없습니다(apply_motion.py 실행)")
        )
    added = new_home_partials(root, base)
    if added and not any(REVEAL_CLASS.search(sources[name]) for name in added):
        found.append(
            Finding(WARNING, "motion-none", f"새 홈 조각 {len(added)}개에 등장 연출(g7-reveal, g7-reveal-group)이 하나도 없습니다")
        )
    found.extend(
        Finding(WARNING, "motion-responsive", f"폭 구간 class 에 움직임 클래스가 빠졌습니다(그 폭에서 연출이 사라짐): {name}")
        for name, text in sources.items()
        if dropped_in_responsive(text)
    )
    return found


def check_rail(root: Path) -> list:
    """상품 줄을 PC 에서 마우스로 끌 수 있는지, 그때 묶어 넣는 Swiper 의 라이선스가 있는지 본다."""
    if not (root / apply_rail.RAIL_FILE).is_file():
        return []
    if not apply_rail.is_applied(root):
        return [Finding(WARNING, "rail-no-drag", "가로 상품 줄을 PC 에서 마우스로 끌 수 없습니다(apply_rail.py 를 돌리고 npm install)")]
    if not (root / apply_rail.VENDOR_LICENSE).is_file():
        return [Finding(ERROR, "license-missing", f"묶어 넣은 Swiper 의 라이선스 전문이 없습니다: {apply_rail.VENDOR_LICENSE.as_posix()}(apply_rail.py 를 다시 돌린다)")]
    return []


def check_harness_files(root: Path, base: Path) -> list:
    """한 줄 머리 도구(apply_header.py)가 만드는 파일이 지금 도구가 만들 내용과 같은지.

    도구는 머리·꼬리(Header.tsx, Footer.tsx, HeaderMegaMenu.tsx)와 main.css 표식 구간 등을 기본 템플릿과 하네스 자산에서
    다시 만든다. 다르면 손으로 고쳤거나 그 뒤 하네스가 새로워진 것이다. 어느 쪽이든 `--update` 를 돌리면 도구의 내용으로
    바뀌어 손으로 고친 것은 사라지므로 알린다. 도구를 적용하지 않은 템플릿은 비교하지 않는다.
    """
    if not apply_header.is_applied(root):
        return []
    try:
        changed = apply_header.apply_one_row_header(root, dry_run=True, update=True, base=base)
    except apply_header.ApplyError as error:
        return [Finding(WARNING, "harness-file-edited", f"한 줄 머리 도구의 결과와 대조하지 못했습니다: {error}")]
    if not changed:
        return []
    names = ", ".join(changed)
    return [Finding(
        WARNING, "harness-file-edited",
        f"하네스 도구가 만드는 파일이 지금 도구의 결과와 다릅니다({names}). 손으로 고쳤거나 하네스가 새로워졌습니다. "
        "apply_header.py --update 를 돌리면 이 파일들이 도구의 내용으로 바뀌어 손으로 고친 것은 사라집니다. "
        "시안과 다른 머리·꼬리는 손으로 고치지 말고 보고서에 적습니다",
    )]


def run_checks(root: Path, base: Path) -> list:
    return [
        *check_layouts_kept(root, base),
        *check_extension_points_kept(root, base),
        *check_anchor_refs(root, base),
        *check_routes_kept(root, base),
        *check_error_layouts(root),
        *check_baked(root),
        *check_single_braces(root),
        *check_empty_sections(root, base),
        *check_responsive_prefix(root),
        *check_page_width(root),
        *check_hero_not_hardcoded(root),
        *check_new_layout_text(root, base),
        *check_translation_keys(root),
        *check_operator_notes(root, base),
        *check_contrast(root),
        *check_color_format(root),
        *check_accent_setting(root),
        *check_css_overrides(root),
        *check_hero_fit(root),
        *check_dark_surfaces(root),
        *check_override_button(root),
        *check_shape(root),
        *check_menu(root),
        *check_header_button(root),
        *check_tablet_split(root, base),
        *check_korean_break(root, base),
        *check_serif_font(root),
        *check_layered_rules(root, base),
        *check_classes_built(root, base),
        *check_shop_links(root, base),
        *check_motion(root, base),
        *check_rail(root),
        *check_license(root),
        *check_identifier(root, base),
        *check_harness_files(root, base),
    ]


def format_text(root: Path, found: list) -> list:
    errors = sum(1 for item in found if item.level == ERROR)
    lines = [f"검사 대상: {root} (레이아웃 {len(layout_files(root))}개)"]
    lines.extend(f"[{item.level}] {item.key}: {item.message}" for item in found)
    lines.append(f"오류 {errors}개, 주의 {len(found) - errors}개")
    return lines


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="복제해 만든 그누보드7 사용자 템플릿을 검사한다.")
    parser.add_argument("template", type=Path, help="검사할 템플릿 폴더")
    parser.add_argument("--base", type=Path, required=True, help="복제 원본 템플릿 폴더")
    parser.add_argument("--json", action="store_true", help="결과를 JSON 으로 출력한다")
    for stream in (sys.stdout, sys.stderr):  # Windows 콘솔(cp949)에서도 한글 출력(도움말 포함)이 깨지지 않게
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    for folder in (args.template, args.base):
        if not (folder / "template.json").is_file():
            print(f"template.json 이 없습니다: {folder}", file=sys.stderr)
            return 2
    found = run_checks(args.template, args.base)
    if args.json:
        print(json.dumps([asdict(item) for item in found], ensure_ascii=False, indent=2))
    else:
        print("\n".join(format_text(args.template, found)))
    return 1 if any(item.level == ERROR for item in found) else 0


if __name__ == "__main__":
    sys.exit(main())
