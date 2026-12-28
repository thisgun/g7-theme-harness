"""머리 메뉴 기본값의 모양 — 코어가 반영(template:update) 때 거절하는 값을 미리 찾는다.

코어는 값이 어긋나면 `defaults.header.menu: type` 이라고만 말하고 반영을 멈춘다. 무엇이 어긋났는지는 나오지 않으므로
같은 규칙을 여기서 항목 이름과 함께 알린다. 규칙은 코어의 `App\\Extension\\Template\\TemplateMenu::structureErrors` 와 같다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

DEFAULT_MAX_ITEMS = 30
MAX_ITEMS_CAP = 100
MAX_DEPTH = 2
LINK = "link"
VISIBILITIES = ("all", "members", "guests", "roles")
ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,40}")


@dataclass
class Tally:
    """메뉴를 한 번 훑으며 모으는 것 — 항목 수와 이미 나온 이름은 상위와 하위를 통틀어 하나다."""

    auto_kinds: list
    max_depth: int
    count: int = 0
    ids: set = field(default_factory=set)
    kinds: set = field(default_factory=set)
    problems: list = field(default_factory=list)


def declared_number(definition: dict, key: str, default: int, cap: int) -> int:
    declared = definition.get(key)
    return max(1, min(cap, declared if type(declared) is int else default))


def has_label(label) -> bool:
    values = label.values() if isinstance(label, dict) else [label]
    return any(isinstance(value, str) and value.strip() for value in values)


def id_problems(item_id, tally: Tally) -> list:
    if not isinstance(item_id, str) or not ID_PATTERN.fullmatch(item_id):
        return ["id 는 영문·숫자·밑줄·붙임표 40자까지입니다"]
    if item_id in tally.ids:
        return ["id 가 겹칩니다(상위와 하위를 통틀어 하나만)"]
    tally.ids.add(item_id)
    return []


def link_problems(item: dict) -> list:
    unnamed = [] if has_label(item.get("label")) else ["이름(label)이 비었습니다"]
    lost = [] if item.get("url") not in (None, "") or has_children(item) else ["하위가 없는 링크에 주소(url)가 없습니다"]
    return unnamed + lost


def automatic_problems(item: dict, tally: Tally) -> list:
    kind = item.get("kind")
    if kind not in tally.auto_kinds:
        return [f"모르는 kind 「{kind}」(쓸 수 있는 값: {', '.join([LINK, *tally.auto_kinds])})"]
    repeated = [f"자동 항목 「{kind}」은 한 번만 넣을 수 있습니다"] if kind in tally.kinds else []
    tally.kinds.add(kind)
    return repeated + ([f"자동 항목 「{kind}」에는 하위를 적을 수 없습니다"] if has_children(item) else [])


def visibility_problems(item: dict) -> list:
    visibility = item.get("visibility")
    if visibility is not None and visibility not in VISIBILITIES:
        return [f"모르는 visibility 「{visibility}」(쓸 수 있는 값: {', '.join(VISIBILITIES)})"]
    if visibility == "roles" and not (isinstance(item.get("roles"), (list, dict)) and item["roles"]):
        return ["visibility 가 roles 이면 역할 목록(roles)이 있어야 합니다"]
    return []


def has_children(item: dict) -> bool:
    return isinstance(item.get("children"), (list, dict)) and bool(item["children"])


def walk_children(item: dict, depth: int, tally: Tally) -> list:
    """하위의 모양을 보고 한 단계 더 들어간다. 허용 깊이를 넘은 하위는 코어처럼 세지 않는다."""
    children = item.get("children")
    if children is None or children in ([], {}):
        return []
    if not isinstance(children, list):
        return ["하위(children)가 목록이 아닙니다"]
    if depth >= tally.max_depth:
        return [f"메뉴는 {tally.max_depth}단계까지만 됩니다(그 아래에 하위가 있음)"]
    walk(children, depth + 1, tally)
    return []


def walk(items: list, depth: int, tally: Tally) -> None:
    for item in items:
        tally.count += 1  # 꺼 둔 항목도 센다
        if not isinstance(item, dict):
            tally.problems.append(f"항목이 객체가 아닙니다: {item!r}")
            continue
        own = link_problems(item) if item.get("kind") == LINK else automatic_problems(item, tally)
        found = [*id_problems(item.get("id"), tally), *own, *visibility_problems(item)]
        tally.problems.extend(f"「{item.get('id')}」: {problem}" for problem in found)
        tally.problems.extend(f"「{item.get('id')}」: {problem}" for problem in walk_children(item, depth, tally))


def menu_problems(menu, definition: dict) -> list:
    """메뉴 값과 칸 정의(schema.header.menu)를 받아, 코어가 거절할 까닭을 문장으로 돌려준다."""
    if not isinstance(menu, list):
        return ["메뉴 값이 목록이 아닙니다"]
    tally = Tally(list(definition.get("auto_items") or {}), declared_number(definition, "max_depth", MAX_DEPTH, MAX_DEPTH))
    walk(menu, 1, tally)
    limit = declared_number(definition, "max_items", DEFAULT_MAX_ITEMS, MAX_ITEMS_CAP)
    if tally.count <= limit:
        return tally.problems
    room = f"config/settings/defaults.json 의 schema.header.menu.max_items 를 늘리거나(최대 {MAX_ITEMS_CAP}) 항목을 줄입니다"
    return [f"상위와 하위를 합쳐 {tally.count}개입니다(상한 {limit}개). {room}", *tally.problems]
