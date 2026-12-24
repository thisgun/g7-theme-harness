"""테마의 글자가 명조(세리프)로 나오는 자리를 찾는다(check_theme 이 쓴다).

원본 템플릿은 Pretendard 를 함께 싣고 있다. 명조는 글꼴 파일이 없어 기기의 글꼴로 나오므로, 같은 화면이 기기마다 달라진다.
레이아웃의 style 속성과 임의 값 클래스(font-[Georgia])는 보지 않는다.
"""

from __future__ import annotations

import re
from pathlib import Path

STYLES = Path("src/styles")
SOURCES = Path("src")
LAYOUTS = Path("layouts")
# 문자열을 함께 읽어, './src/*.ts' 의 /* 를 주석의 시작으로 보지 않는다
CSS_COMMENT = re.compile(r"""("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|/\*.*?\*/""", re.S)
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
# 글꼴을 정하는 선언: font-family, font, 그리고 글꼴 토큰(--font-serif 등). font-size 같은 이웃 속성은 이름이 달라 걸리지 않는다
FONT_DECLARATION = re.compile(r"(?<![\w-])(--font-[\w-]+|font-family|font)\s*:\s*([^;{}]+)")
TOKEN_NAME = re.compile(r"--[\w-]+")
SERIF_FAMILY = re.compile(
    r"(?<!sans)(?<!sans[\s-])serif(?!\w)|my[eu]o?ngjo|batang|gungsuh|georgia(?!n)|\btimes\b|garamond|playfair|bodoni|didot"
    r"|baskerville|palatino|hahmlet|maru\s?buri|song\s?myung|명조|바탕|궁서|마루\s?부리|송명",
    re.IGNORECASE,
)
GENERIC_SERIF = re.compile(r"(?<![\w\"'-])(?:ui-)?serif\s*(?:!\s*important\s*)?$", re.IGNORECASE)
OUTER_COMMA = re.compile(r",(?![^()]*\))")  # clamp()·var() 안의 쉼표는 나누지 않는다
SERIF_TOKEN = "--font-serif"
SERIF_CLASS = re.compile(r"(?<![\w-])font-serif(?![\w-])")
APPLIED_CLASS = re.compile(r"@apply\b[^;{}]*(?<![\w-])font-serif(?![\w-])")
# 클래스가 쓸 글꼴을 스스로 정한 규칙: .font-serif { font-family: … }
CLASS_RULE = re.compile(r"(?<![\w-])font-serif(?![\w-])[^;{}]*\{[^{}]*(?<![\w-])font-family\s*:")
SHOWN_VALUE = 50


def read(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def strip_css_comments(text: str) -> str:
    return CSS_COMMENT.sub(lambda match: match.group(1) or "", text)


def is_serif_list(value: str) -> bool:
    """글꼴 목록의 글자가 명조로 나오는가. 앞에서부터 보아 Pretendard 를 먼저 만나면 뒤의 명조는 화면에 나오지 않는다.

    토큰(var) 뒤의 `serif` 키워드는 대체 글꼴로 보고 넘기지만, 이름으로 적은 명조는 토큰이 영문 글꼴일 때 한글에 쓰이므로 센다.
    """
    after_token = False
    for family in OUTER_COMMA.split(TOKEN_NAME.sub("", value)):  # var(--font-serif) 의 이름은 글꼴이 아니다
        if "pretendard" in family.lower():
            return False
        if SERIF_FAMILY.search(family) and not (after_token and GENERIC_SERIF.search(family)):
            return True
        after_token = after_token or "var(" in family
    return False


def shorten(value: str) -> str:
    return value if len(value) <= SHOWN_VALUE else f"{value[:SHOWN_VALUE]}…"


def class_users(root: Path, styles: dict) -> list:
    """font-serif 클래스를 쓰는 파일(스타일의 @apply, 레이아웃, 부품)."""
    applied = [path for path, text in styles.items() if APPLIED_CLASS.search(text)]
    layouts = [path for path in sorted((root / LAYOUTS).rglob("*.g7.html")) if SERIF_CLASS.search(HTML_COMMENT.sub("", read(path)))]
    components = [path for path in sorted((root / SOURCES).rglob("*.tsx")) if SERIF_CLASS.search(strip_css_comments(read(path)))]
    return [path.relative_to(root).as_posix() for path in (*applied, *layouts, *components)]


def serif_places(root: Path) -> list:
    """명조로 나오는 자리의 설명 목록. 토큰으로 정한 명조는 쓰는 곳이 몇이든 토큰 한 곳만 적는다."""
    styles = {path: strip_css_comments(read(path)) for path in sorted((root / STYLES).rglob("*.css"))}
    declared = [(path, name, value.strip()) for path, text in styles.items() for name, value in FONT_DECLARATION.findall(text)]
    places = [f"{path.relative_to(root).as_posix()} 의 {name}: {shorten(value)}" for path, name, value in declared if is_serif_list(value)]
    is_class_set = any(name == SERIF_TOKEN for _, name, _ in declared) or any(CLASS_RULE.search(text) for text in styles.values())
    users = [] if is_class_set else class_users(root, styles)
    if not users:
        return places
    return [*places, f"font-serif 클래스를 쓰는 파일 {len(users)}개({users[0]} 등): {SERIF_TOKEN} 를 정하지 않아 프레임워크의 기본 명조가 나온다"]
