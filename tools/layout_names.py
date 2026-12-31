"""레이아웃에서 다른 확장이 찾는 이름(확장 자리, 노드 이름)이 어느 화면에 나오는지 읽는다.

이름이 템플릿 어딘가에 있기만 해서는 모자란다. 홈의 히어로 자리를 404 화면으로 옮기면 이름은 남지만 배너는 홈에 나오지 않는다.
그래서 화면마다, 그 화면이 불러오는 조각과 물려받는 바탕 레이아웃까지 따라가며 이름을 모은다. 같은 화면 안에서 조각으로 나누거나 합친 것은 옮긴 것으로 치지 않는다.
"""

from __future__ import annotations

import re
from pathlib import Path

LAYOUTS = "layouts"
PARTS = "partials"
SUFFIX = ".g7.html"
COMMENT = re.compile(r"<!--.*?-->", re.S)
# 여는 태그 하나 — 속성값의 식에는 > 가 들어가므로(length > 0) 따옴표 안은 통째로 넘긴다
OPEN_TAG = re.compile(r'''<([A-Za-z][\w.-]*)(?![\w.-])((?:[^<>"']|"[^"]*"|'[^']*')*)>''')
# 코어는 속성의 차례를 가리지 않고, 등호 앞뒤의 공백과 두 가지 따옴표를 모두 받는다
ATTRIBUTE = re.compile(r'''([^\s"'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'))?''')


def tags(text: str) -> list:
    """(태그 이름, 속성 사전) 목록. 주석 안의 태그는 뺀다."""
    return [
        (tag.lower(), {name: double or single for name, double, single in ATTRIBUTE.findall(raw)})
        for tag, raw in OPEN_TAG.findall(COMMENT.sub("", text))
    ]


def called_parts(name: str, found_tags: list, known: dict) -> list:
    """이 파일이 불러오는 조각(<include src>, <modal src>)과 물려받는 레이아웃(<layout extends>). 조각의 경로는 부르는 파일이나 layouts 폴더를 기준으로 적는다."""
    called = []
    for tag, attrs in found_tags:
        if tag == "layout" and attrs.get("extends"):
            called.append(attrs["extends"] + SUFFIX)
        src = attrs.get("src", "")
        if not src.endswith(SUFFIX):
            continue
        beside = _join(name.rpartition("/")[0], src)
        called.append(beside if beside in known else _join("", src))
    return [part for part in called if part in known]


def _join(folder: str, src: str) -> str:
    steps = folder.split("/") if folder else []
    for step in src.split("/"):
        if step == ".." and steps:
            steps.pop()
        elif step not in ("", ".", ".."):
            steps.append(step)
    return "/".join(steps)


def reach(start: str, calls: dict) -> set:
    """start 와, 거기서 불러오거나 물려받는 것을 끝까지 따라간 파일들."""
    seen, waiting = set(), [start]
    while waiting:
        name = waiting.pop()
        if name not in seen:
            seen.add(name)
            waiting.extend(calls.get(name, ()))
    return seen


def names_by_screen(root: Path, screens: set | None = None) -> dict:
    """화면 파일마다 (확장 자리 이름, data-ref 이름). 아무 화면도 부르지 않는 조각은 그 파일을 화면처럼 센다.

    screens 를 주면 그 파일들을 화면으로 본다 — 원본과 견줄 때 두 템플릿을 같은 기준으로 나누기 위해서다.
    """
    folder = root / LAYOUTS
    parsed = {path.relative_to(folder).as_posix(): tags(path.read_text(encoding="utf-8")) for path in folder.rglob(f"*{SUFFIX}")}
    calls = {name: called_parts(name, found, parsed) for name, found in parsed.items()}
    if screens is None:
        whole = {name for name in parsed if not name.startswith(f"{PARTS}/")}
        used = set().union(*(reach(name, calls) for name in whole))
        screens = whole | (set(parsed) - used)
    result = {}
    for screen in screens:
        found = [tag for name in reach(screen, calls) for tag in parsed.get(name, ())]
        slots = {attrs["name"] for tag, attrs in found if tag == "extension-point" and attrs.get("name")}
        refs = {attrs["data-ref"] for _, attrs in found if attrs.get("data-ref")}
        result[screen] = (slots, refs)
    return result


def lost_names(root: Path, base: Path) -> tuple:
    """원본의 화면에는 있는데 새 템플릿의 같은 화면에는 없는 이름. ({확장 자리: [화면]}, {data-ref: [화면]})"""
    before = names_by_screen(base)
    after = names_by_screen(root, set(before))
    lost = ({}, {})
    for screen in sorted(before):
        for kind in (0, 1):
            for name in sorted(before[screen][kind] - after[screen][kind]):
                lost[kind].setdefault(name, []).append(screen)
    return lost
