"""레이아웃 원본(.g7.html)의 식을 읽는다(check_theme 이 쓴다).

식은 두 겹 중괄호({{…}})다. 한 겹만 써도 굽기는 경고하지 않고, 표시 조건이 뜻대로 듣지 않는다(견주는 식이면 구역이 영영 숨는다).
"""

from __future__ import annotations

import re
from html import unescape
from html.parser import HTMLParser

COMMENT = re.compile(r"<!--.*?-->", re.S)
ATTRIBUTE = re.compile(r"""([\w:@.-]+)=(?:"([^"]*)"|'([^']*)')""")
TAG = re.compile(r"""<[/a-zA-Z](?:"[^"]*"|'[^']*'|[^"'>])*>""")
# 부품이 채우는 자리 이름({page})과 빈 값({})은 식이 아니다. 표시 조건에서는 이름 하나도 식이다
PLACEHOLDER = re.compile(r"\{[\w-]*\}")
CONDITION_NAMES = frozenset({"if", "data-if"})
# 반복은 `항목 in 식` 꼴이고, 식을 중괄호 없이 써도 된다. 중괄호로 감쌌는데 한 겹인 것만 틀리다
EACH_NAME = "data-each"
EACH_SINGLE = re.compile(r"\sin\s+\{(?!\{)")
SNIPPET_LIMIT = 50

CLASS_EXPRESSION = re.compile(r"\{\{(.*?)\}\}", re.S)
QUOTED = re.compile(r"'([^']*)'")
COMPARISON = ("==", "!=")
# 포함 여부를 묻는 식은 클래스가 아니라 상태 값을 견준다: ['a', 'b'].includes(…), 목록?.includes('…'). 괄호는 두 겹까지 읽는다
NESTED_ARGUMENTS = r"(?:[^()]|\((?:[^()]|\([^()]*\))*\))*"
MEMBERSHIP = re.compile(rf"(?:\[[^\[\]]*\])?(?:\?\.|\.)(?:includes|indexOf|startsWith|endsWith)\({NESTED_ARGUMENTS}\)")

INCLUDE = re.compile(r"""(<include\b(?:"[^"]*"|[^">])*?\ssrc="([^"]+)"(?:"[^"]*"|[^">/])*)/>""")
HEADINGS = frozenset({"h1", "h2", "h3"})
ICON_FILE = ".svg"
VOID_TAGS = frozenset({"area", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"})


def strip_comments(text: str) -> str:
    return COMMENT.sub("", text)


def expression_end(text: str, start: int) -> int:
    """start 의 `{{` 와 짝이 되는 `}}` 바로 뒤의 자리. 따옴표 안의 중괄호는 세지 않는다. 짝이 없으면 -1.

    정규식(/'/g)이나 주석의 홑따옴표는 문자열이 아니라 닫히지 않는다. 그때는 처음 나오는 `}}` 에서 끝난 것으로 본다.
    """
    depth, quote, index = 0, "", start
    while index < len(text):
        char = text[index]
        if quote:
            if char == "\\":
                index += 1
            elif char == quote:
                quote = ""
        elif char in "'\"`":
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return index + 1 if text[index - 1] == "}" else -1
        index += 1
    closing = text.find("}}", start) if quote else -1
    return closing + 2 if closing >= 0 else -1


def outside_expressions(text: str) -> str:
    """두 겹 중괄호 식을 걷어 낸 나머지 글. 짝이 맞지 않는 식은 남긴다."""
    kept, index = [], 0
    while index < len(text):
        end = expression_end(text, index) if text.startswith("{{", index) else -1
        if end > 0:
            index = end
            continue
        kept.append(text[index])
        index += 1
    return "".join(kept)


def has_single_brace(text: str, is_condition: bool = False) -> bool:
    rest = outside_expressions(text)
    rest = rest if is_condition else PLACEHOLDER.sub("", rest)
    return "{" in rest and "}" in rest


def is_wrong_attribute(name: str, value: str) -> bool:
    if name.startswith(":"):
        return False  # 이름 앞에 콜론이 붙은 속성의 값은 식이 아니라 JSON 이다(:form="{}")
    if name == EACH_NAME:
        return EACH_SINGLE.search(value) is not None
    if name in CONDITION_NAMES and "{{" not in value:
        return value.lstrip().startswith("{")  # 조건은 중괄호 없이 써도 되고, 그 안의 {} 는 빈 객체다
    return has_single_brace(value, name in CONDITION_NAMES)


def single_braces(markup: str) -> list:
    """두 겹으로 열지 않은 식이 든 속성(`이름="값"`)과 글자를 차례대로 돌려준다."""
    text = strip_comments(markup)
    found = []
    for tag in TAG.findall(text):
        for name, double, single in ATTRIBUTE.findall(tag):
            value = unescape(double or single)
            if is_wrong_attribute(name, value):
                found.append(f'{name}="{value[:SNIPPET_LIMIT]}"')
    found.extend(part.strip()[:SNIPPET_LIMIT] for part in TAG.split(text) if has_single_brace(unescape(part)))
    return found


def is_compared(before: str, after: str) -> bool:
    """따옴표 값이 클래스가 아니라 비교 대상인가. 기본값을 괄호로 묶어 견주는 꼴((x ?? 'all') === …)도 본다."""
    return before.rstrip().endswith(COMPARISON) or after.lstrip().startswith(COMPARISON) or is_compared_default(before) or is_compared_group(after)


def is_compared_group(after: str) -> bool:
    """`(x ?? (a ? 'winter' : 'spring')) === 'spring'` 의 값들처럼, 따옴표를 둘러싼 괄호의 하나가 통째로 견주어지는가."""
    depth = 0
    for index, letter in enumerate(after):
        if letter == "(":
            depth += 1
        elif letter == ")" and depth:
            depth -= 1
        elif letter == ")" and after[index + 1 :].lstrip().startswith(COMPARISON):
            return True
    return False


def is_compared_default(before: str) -> bool:
    """`'single' === (x ?? 'all')` 의 'all' 처럼, 견주는 괄호 안에 있는 기본값인가."""
    opened = before.rfind("(")
    return opened >= 0 and ")" not in before[opened:] and before[:opened].rstrip().endswith(COMPARISON)


def class_words(value: str) -> list:
    """class 값의 클래스 후보. 식({{…}}) 안에서는 따옴표 문자열만 클래스로 읽고, 견주는 상태 값과 연산자는 뺀다."""
    words = CLASS_EXPRESSION.sub(" ", value).split()
    for raw in CLASS_EXPRESSION.findall(value):
        expression = MEMBERSHIP.sub(" ", raw)
        for match in QUOTED.finditer(expression):
            if not is_compared(expression[: match.start()], expression[match.end() :]):
                words.extend(word for word in match.group(1).split() if "$" not in word)
    return words


class LayoutTree(HTMLParser):
    """요소마다 바깥 요소들의 표시 조건을 이어 가며 제목·반복·불러오기의 자리를 모은다."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.open: list = []  # (태그, 요소 번호, 표시 조건)
        self.count = 0
        self.sources: set = set()
        self.headings: list = []  # 제목을 품은 요소 번호들
        self.photos: list = []  # 사진(아이콘 파일은 뺀다)을 품은 요소 번호들
        self.lists: list = []  # (반복 식, 바깥 요소들)
        self.includes: list = []  # (파일, 바깥 요소들)

    def handle_starttag(self, tag: str, attrs: list) -> None:
        self.visit(tag, dict(attrs))
        if tag in VOID_TAGS:
            self.open.pop()

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        self.visit(tag, dict(attrs))
        self.open.pop()

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self.open) - 1, -1, -1):
            if self.open[index][0] == tag:
                del self.open[index:]
                return

    def visit(self, tag: str, attrs: dict) -> None:
        self.count += 1
        self.open.append((tag, self.count, attrs.get("data-if") or ""))
        around = tuple(self.open)
        if tag == "data-source" and attrs.get("id"):
            self.sources.add(attrs["id"])
        if tag in HEADINGS:
            self.headings.append({number for _, number, _ in around})
        if tag == "img" and not (attrs.get("src") or "").lower().endswith(ICON_FILE):
            self.photos.append({number for _, number, _ in around})
        if attrs.get("data-each"):
            self.lists.append((attrs["data-each"], around))
        if tag == "include" and attrs.get("src"):
            self.includes.append((attrs["src"], around))


def parse(markup: str) -> LayoutTree:
    tree = LayoutTree()
    tree.feed(strip_comments(markup).replace("<![", "&lt;!["))  # 표시 구간(<![…)은 파서가 예외를 낸다
    tree.close()
    return tree


def source_ids(markup: str) -> set:
    """레이아웃이 선언한 자료(<data-source>)의 이름들."""
    return parse(markup).sources


def include_guards(markup: str, src: str) -> list:
    """그 조각을 불러오는 자리의 바깥 요소들에 걸린 표시 조건."""
    return [guard for name, around in parse(markup).includes if name == src for _, _, guard in around if guard]


def include_sources(markup: str) -> set:
    """그 글이 불러오는 조각의 파일들."""
    return {name for name, _ in parse(markup).includes}


def expand(markup: str, load, seen: frozenset = frozenset()) -> str:
    """불러오는 조각을 그 자리에 펼친 글. load(파일)은 조각의 글을 준다. 이미 펼친 조각은 다시 펼치지 않는다(서로 부르는 조각)."""

    def replace(match: re.Match) -> str:
        src = match.group(2)
        if src in seen:
            return match.group(0)
        return f"{match.group(1)}>{expand(load(src), load, seen | {src})}</include>"

    return INCLUDE.sub(replace, strip_comments(markup))


def mentions(expression: str, source: str) -> bool:
    return re.search(rf"(?<![\w$.]){re.escape(source)}(?![\w$])", expression) is not None


def unguarded_lists(markup: str, sources: set) -> list:
    """자료를 되풀이해 그리는데, 자료가 없을 때 제목까지 함께 숨기는 조건이 없는 자료 이름들.

    되풀이되는 카드 안의 제목은 자료와 함께 사라지므로 세지 않는다. 바깥 제목이 없는 조각과, 목록 밖에 제 사진이 있는 구역
    (사진 면 옆에 상품을 곁들인 기획전)은 보지 않는다. data-each 없이 부품에 자료를 통째로 넘기는 목록은 알아보지 못한다.
    """
    tree = parse(markup)
    repeated = {around[-1][1] for expression, around in tree.lists if any(mentions(expression, source) for source in sources)}
    if any(not photo & repeated for photo in tree.photos):
        return []
    found = []
    for expression, around in tree.lists:
        own_number = around[-1][1]
        headings = [heading for heading in tree.headings if own_number not in heading]
        if not headings:
            continue
        for source in sorted(source for source in sources if mentions(expression, source)):
            guards = {number for _, number, guard in around if mentions(guard, source)}
            if not any(guards & heading for heading in headings):
                found.append(source)
    return list(dict.fromkeys(found))
