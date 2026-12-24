"""`@layer` 안에 적어 효과가 없는 규칙을 찾는다(check_theme 이 쓴다).

Tailwind 의 유틸리티 클래스는 마지막 층(`utilities`)에 있어, 앞 층(`components`, `base`)의 규칙은 선택자가 아무리 길어도 진다.
부품(상품 카드 등)의 안쪽에는 유틸리티 클래스가 박혀 있으므로, 홈의 카드 모양을 바꾸려고 층 안에 적은 규칙은 빌드도 되고
화면 오류도 없이 무시된다. 부품의 요소를 고르면서 그 요소의 유틸리티와 같은 속성을 정한 규칙만 알린다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

STYLES = Path("src/styles")
COMPONENTS = Path("src/components")
CSS_COMMENT = re.compile(r"/\*.*?\*/", re.S)
CSS_URL = re.compile(r"""url\((?:"[^"]*"|'[^']*'|[^)]*)\)""")  # 그림 자료 안의 ; { } 를 규칙으로 읽지 않는다
# 하네스 도구가 넣은 구간. 도구가 제 부품과 맞춰 둔 규칙이라 묻지 않는다
HARNESS_BLOCK = re.compile(r"/\*\s*g7-harness:([\w-]+):begin.*?g7-harness:\1:end.*?\*/", re.S)
LOSING_LAYER = re.compile(r"@layer\s+(?:base|components)(?:\.[\w-]+)*\s*$")
IMPORTANT = re.compile(r"!\s*important\s*$", re.I)
PSEUDO_ELEMENT = re.compile(r"::|:(?:before|after)\b")
PSEUDO_ARGUMENTS = re.compile(r"(:[\w-]+)\((?:[^()]|\([^()]*\))*\)")
PSEUDO_CLASS = re.compile(r":[\w-]+")
COMBINATOR = re.compile(r"\s*[>+~]\s*|\s+")
CLASS_NAME = re.compile(r"\.([\w-]+)")
ATTRIBUTE = re.compile(r"""\[([\w-]+)(?:\s*=\s*["']?([^"'\]]*)["']?)?""")
TAG_NAME = re.compile(r"^[a-zA-Z][\w-]*")
# 부품 소스를 여는 태그마다 자른다. `useState<Foo>` 같은 형식 인자는 앞이 글자라 빠진다
OPENING_TAG = re.compile(r"(?<![\w.])<(?=[A-Z][\w.]*[\s>/])")
CLASS_VALUE = re.compile(r"""className=(?:"([^"]*)"|\{`([^`]*)`\}|\{(\w+)\})""")
# 단추·링크 부품이 받은 클래스 앞에 스스로 붙이는 클래스
BASE_CLASSES = re.compile(r"\b(?:BASE_CLASSES|baseClasses)\s*=\s*\[?\s*[`\"']([^`\"']*)[`\"']")
BASE_SOURCES = (Path("src/components/basic"), Path("src/support"))
TEMPLATE_HOLE = re.compile(r"\$\{[^{}]*\}")

SIDES = ("top", "right", "bottom", "left")
CORNERS = ("top-left", "top-right", "bottom-right", "bottom-left")


def box(name: str) -> dict:
    """margin·padding 의 유틸리티 한 글자와 그 자리."""
    each = [f"{name}-{side}" for side in SIDES]
    return {"": each, "x": [each[1], each[3]], "y": [each[0], each[2]], "t": [each[0]], "r": [each[1]], "b": [each[2]], "l": [each[3]]}


# 여러 속성을 한 번에 정하는 속성(줄임 속성)을 낱개로 푼다
SHORTHANDS = {
    "margin": box("margin")[""], "margin-inline": box("margin")["x"], "margin-block": box("margin")["y"],
    "padding": box("padding")[""], "padding-inline": box("padding")["x"], "padding-block": box("padding")["y"],
    "inset": list(SIDES), "border-radius": [f"border-{corner}-radius" for corner in CORNERS],
    "background": ["background-color"], "font": ["font-size", "font-weight", "line-height"], "gap": ["row-gap", "column-gap"],
    "overflow": ["overflow-x", "overflow-y"],
    "border": ["border-width", "border-style", "border-color"],
}
SIZE_WORD = r"(?:xs|sm|base|lg|\d*xl|\[[\d.]+(?:px|rem|em)\])"
COLOR_WORD = r"(?:[a-z]+-\d{2,3}|white|black|transparent)(?:/\S+)?"
# 유틸리티 클래스가 정하는 속성. 테마의 부품이 쓰는 것만 둔다(모르는 클래스는 묻지 않는다)
UTILITIES = [
    *((re.compile(rf"-?m{key}-\S+"), props) for key, props in box("margin").items()),
    *((re.compile(rf"p{key}-\S+"), props) for key, props in box("padding").items()),
    (re.compile(rf"text-{SIZE_WORD}(?:/\S+)?"), ["font-size"]),
    (re.compile(rf"text-{COLOR_WORD}"), ["color"]),
    (re.compile(r"text-(?:left|center|right|start|end)"), ["text-align"]),
    (re.compile(r"font-(?:thin|light|normal|medium|semibold|bold|extrabold|black)"), ["font-weight"]),
    (re.compile(r"leading-\S+"), ["line-height"]),
    (re.compile(r"tracking-\S+"), ["letter-spacing"]),
    (re.compile(r"aspect-\S+"), ["aspect-ratio"]),
    (re.compile(r"(?:block|inline|inline-block|flex|inline-flex|grid|inline-grid|hidden|contents)"), ["display"]),
    (re.compile(r"(?:static|relative|absolute|fixed|sticky)"), ["position"]),
    *((re.compile(rf"-?{side}-\S+"), [side]) for side in SIDES),
    (re.compile(r"-?inset-(?![xy]-)\S+"), list(SIDES)),
    (re.compile(r"flex-(?:row|col)(?:-reverse)?"), ["flex-direction"]),
    (re.compile(r"flex-(?:wrap|nowrap)"), ["flex-wrap"]),
    (re.compile(r"items-\S+"), ["align-items"]),
    (re.compile(r"justify-(?!items|self)\S+"), ["justify-content"]),
    (re.compile(r"gap-(?![xy]-)\S+"), ["row-gap", "column-gap"]),
    (re.compile(r"w-\S+"), ["width"]),
    (re.compile(r"h-\S+"), ["height"]),
    (re.compile(r"size-\S+"), ["width", "height"]),
    *((re.compile(rf"{edge}-{key}-\S+"), [f"{edge}-{name}"]) for edge in ("min", "max") for key, name in (("w", "width"), ("h", "height"))),
    (re.compile(r"rounded(?:-(?:none|xs|sm|md|lg|\d*xl|full|\[\S+\]))?"), SHORTHANDS["border-radius"]),
    (re.compile(rf"bg-{COLOR_WORD}"), ["background-color"]),
    (re.compile(r"overflow-(?:hidden|auto|visible|scroll|clip)"), SHORTHANDS["overflow"]),
    (re.compile(r"object-(?:cover|contain|fill|none)"), ["object-fit"]),
    (re.compile(r"opacity-\S+"), ["opacity"]),
    (re.compile(r"border(?:-\d+)?"), ["border-width"]),
    (re.compile(rf"border-{COLOR_WORD}"), ["border-color"]),
    (re.compile(r"shadow(?:-(?:2xs|xs|sm|md|lg|xl|2xl|none))?"), ["box-shadow"]),
    (re.compile(r"line-clamp-\S+"), [*SHORTHANDS["overflow"], "display", "-webkit-line-clamp"]),
    (re.compile(r"truncate"), [*SHORTHANDS["overflow"], "text-overflow", "white-space"]),
    (re.compile(r"whitespace-\S+"), ["white-space"]),
    (re.compile(r"grid-cols-\S+"), ["grid-template-columns"]),
    (re.compile(r"z-\S+"), ["z-index"]),
]


@dataclass(frozen=True)
class Element:
    tag: str
    classes: frozenset
    source: str  # 여는 태그부터 다음 태그 앞까지(속성 이름을 찾는다)


def longhands(prop: str) -> set:
    return set(SHORTHANDS.get(prop, [prop]))


def utility_properties(names) -> set:
    """유틸리티 클래스 이름들이 정하는 속성. `dark:`·`hover:` 처럼 조건이 붙은 것은 늘 이기지는 않으므로 뺀다."""
    return {prop for name in names if ":" not in name for pattern, props in UTILITIES if pattern.fullmatch(name) for prop in props}


def clean(css: str) -> str:
    return CSS_URL.sub("url()", CSS_COMMENT.sub("", css))


def split_selectors(prelude: str) -> list:
    """쉼표로 나눈 선택자들. 의사 클래스의 괄호 속(`:is(a, b)`)은 판정에 쓰지 않으므로 지운다."""
    return [part for part in (" ".join(piece.split()) for piece in PSEUDO_ARGUMENTS.sub(r"\1", prelude).split(",")) if part]


def nest(parents: list, prelude: str) -> list:
    """중첩 CSS 의 선택자를 바깥 선택자와 이어 편다."""
    children = split_selectors(prelude)
    if not parents:
        return children
    return [child.replace("&", parent) if "&" in child else f"{parent} {child}" for parent in parents for child in children]


def css_blocks(css: str):
    """규칙을 (바깥 @ 머리말들, 펼친 선택자들, 그 규칙이 직접 가진 선언들)로 하나씩 돌려준다."""
    frames = [((), [], [])]  # (@ 머리말들, 선택자들, 모은 선언들)
    start = 0
    for index, char in enumerate(css):
        if char not in "{}":
            continue
        own, _, prelude = css[start:index].rpartition(";") if char == "{" else (css[start:index], "", "")
        outer, selectors, declarations = frames[-1]
        declarations.append(own)
        start = index + 1
        if char == "{":
            at_rule = prelude.strip().startswith("@")
            frames.append(((*outer, prelude.strip()), selectors, []) if at_rule else (outer, nest(selectors, prelude), []))
        elif len(frames) > 1:
            body = ";".join(filter(str.strip, declarations))
            if selectors and body:
                yield outer, selectors, body
            frames.pop()


def declared_properties(body: str) -> dict:
    """규칙이 정하는 속성을 {적은 이름: 낱개 속성들} 로. `!important` 는 층의 차례를 뒤집어 이기므로 뺀다."""
    found: dict = {}
    for line in filter(None, (part.strip() for part in body.split(";"))):
        if line.startswith("@apply"):
            found.update({prop: {prop} for prop in sorted(utility_properties(line.split()[1:]))})
            continue
        prop, _, value = line.partition(":")
        if value and not prop.startswith("--") and not IMPORTANT.search(value):
            found[prop.strip()] = longhands(prop.strip())
    return found


def class_names(chunk: str, source: str) -> frozenset:
    match = CLASS_VALUE.search(chunk)
    if not match:
        return frozenset()
    value = match.group(1) or match.group(2)
    if match.group(3):
        named = re.search(rf"\b{match.group(3)}\s*=\s*[`\"']([^`\"']*)[`\"']", source)
        value = named.group(1) if named else ""
    return frozenset(TEMPLATE_HOLE.sub(" ", value or "").split())


def base_classes(root: Path) -> dict:
    """부품이 스스로 붙이는 클래스를 {태그 이름: 클래스들} 로. 쓰는 쪽의 소스에는 보이지 않는다."""
    found = {path.stem.lower(): BASE_CLASSES.search(path.read_bytes().decode("utf-8")) for folder in BASE_SOURCES for path in sorted((root / folder).glob("*.tsx"))}
    return {tag: frozenset(match.group(1).split()) for tag, match in found.items() if match}


def read_element(chunk: str, source: str, base: dict) -> Element:
    tag = re.match(r"[\w.]+", chunk).group(0).lower()
    return Element(tag, class_names(chunk, source) | base.get(tag, frozenset()), chunk)


def component_files(root: Path) -> list:
    """부품 파일마다 그 안의 요소 목록."""
    base = base_classes(root)
    paths = [path for path in sorted((root / COMPONENTS).rglob("*.tsx")) if "__tests__" not in path.parts]
    sources = [path.read_bytes().decode("utf-8") for path in paths]
    return [[read_element(chunk, source, base) for chunk in OPENING_TAG.split(source)[1:]] for source in sources]


def has_attribute(element: Element, name: str, value: str) -> bool:
    """속성이 있고, 선택자가 값을 정했으면 그 값이거나 그릴 때 정해지는 값({…})인가."""
    found = re.search(rf"""(?<![\w-]){re.escape(name)}(?![\w-])(?:=(?:"([^"]*)"|(\{{)))?""", element.source)
    return bool(found) and (not value or bool(found.group(2)) or found.group(1) == value)


def fits(compound: str, element: Element) -> bool:
    """선택자의 한 마디(`h3.name[data-x]`)가 이 요소를 고르는가."""
    tag = TAG_NAME.match(compound)
    return (
        (not tag or tag.group(0).lower() == element.tag)
        and set(CLASS_NAME.findall(compound)) <= element.classes
        and all(has_attribute(element, name, value) for name, value in ATTRIBUTE.findall(compound))
    )


def is_component_mark(compound: str, elements: list, own: set) -> bool:
    """이 마디가 부품만의 이름(테마 CSS 가 스스로 모양을 정한 `.card`, `.btn` 이 아닌 것)으로 부품 안을 가리키는가."""
    names = CLASS_NAME.findall(compound)
    marked = [name for name in names if name not in own and not utility_properties([name])] or ATTRIBUTE.findall(compound)
    return bool(marked) and any(fits(compound, element) for element in elements)


def own_classes(css: str) -> set:
    """원본과 하네스의 스타일시트가 선택자 하나로 모양을 정한 클래스(`.card`, `.btn`). 유틸리티에 양보하도록 만든 이름이다."""
    return {name for _, selectors, _ in css_blocks(css) for part in selectors for name in re.findall(r"^\.([\w-]+)", part)
            if len(COMBINATOR.split(part)) == 1}


def beaten_properties(selector: str, declared: dict, files: list, own: set) -> list:
    """선택자 하나가 고르는 부품 요소에서, 유틸리티 클래스가 이미 정해 이 규칙이 지는 속성들."""
    if PSEUDO_ELEMENT.search(selector):
        return []
    compounds = [PSEUDO_CLASS.sub("", part) or "*" for part in COMBINATOR.split(selector) if part]
    if not compounds or compounds[-1] == "*":  # 어느 요소인지 알 수 없다
        return []
    beaten: set = set()
    for elements in files:
        if any(is_component_mark(part, elements, own) for part in compounds):
            taken = {prop for element in elements if fits(compounds[-1], element) for prop in utility_properties(element.classes)}
            beaten |= {name for name, props in declared.items() if props & taken}
    return sorted(beaten)


def lost_rules(root: Path, base_css: str) -> list:
    """부품의 유틸리티 클래스에 져서 듣지 않는 규칙의 설명 목록. 원본 템플릿과 하네스 도구에서 온 규칙은 뺀다."""
    raw = {path: path.read_bytes().decode("utf-8") for path in sorted((root / STYLES).rglob("*.css"))}
    supplied = clean("\n".join([base_css, *(block.group(0) for text in raw.values() for block in HARNESS_BLOCK.finditer(text))]))
    from_base = {(tuple(selectors), " ".join(body.split())) for _, selectors, body in css_blocks(supplied)}
    layered = [
        (path, selectors, declared_properties(body))
        for path, text in raw.items() for outer, selectors, body in css_blocks(clean(text))
        if any(LOSING_LAYER.search(prelude) for prelude in outer) and (tuple(selectors), " ".join(body.split())) not in from_base
    ]
    if not layered:
        return []
    files = component_files(root)
    own = own_classes(supplied)
    lost = [(path, selector, beaten_properties(selector, declared, files, own)) for path, selectors, declared in layered for selector in selectors]
    return [f"{path.relative_to(root).as_posix()} 의 {selector} ({', '.join(props)})" for path, selector, props in lost if props]
