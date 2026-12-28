"""머리 메뉴 기본값의 모양 시험 — 코어가 반영(template:update) 때 거절하는 값을 미리 잡는다."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import menu_shape as ms  # noqa: E402

FIELD = {"type": "menu", "max_depth": 2, "auto_items": {"home": {}, "shop": {}, "boards": {}}}


def link(item_id: str, url: str = "/page/x", children: list | None = None) -> dict:
    return {"id": item_id, "kind": "link", "label": {"ko": item_id}, "url": url, "children": children or []}


def groups(count: int, size: int) -> list:
    return [link(f"g{n}", "", [link(f"g{n}c{k}", f"/page/{n}-{k}") for k in range(size)]) for n in range(count)]


def test_counts_parents_and_children_against_the_default_limit():
    assert ms.menu_problems(groups(5, 5), FIELD) == []

    found = ms.menu_problems(groups(6, 6), FIELD)

    assert len(found) == 1
    assert "42개" in found[0] and "30개" in found[0] and "max_items" in found[0]


def test_uses_the_limit_the_template_declares_but_never_more_than_the_core_cap():
    assert ms.menu_problems(groups(6, 6), {**FIELD, "max_items": 60}) == []
    assert "100개" in ms.menu_problems(groups(20, 5), {**FIELD, "max_items": 500})[0]


def test_counts_items_that_are_turned_off_like_the_core_does():
    menu = groups(6, 4) + [{**link("off"), "is_active": False}]

    assert "31개" in ms.menu_problems(menu, FIELD)[0]


@pytest.mark.parametrize(
    ("menu", "word"),
    [
        ([link("a"), link("a", "/b")], "겹칩니다"),
        ([link("한글")], "id"),
        ([link("a", "")], "주소"),
        ([{**link("a"), "label": {"ko": " "}}], "이름"),
        ([{"id": "x", "kind": "blog"}], "kind"),
        ([{"id": "s1", "kind": "shop"}, {"id": "s2", "kind": "shop"}], "한 번"),
        ([{"id": "s", "kind": "shop", "children": [link("a")]}], "하위"),
        ([link("a", "", [link("b", "", [link("c")])])], "2단계"),
        ([{**link("a"), "visibility": "everyone"}], "visibility"),
        ([{**link("a"), "visibility": "roles"}], "roles"),
        ([{**link("a"), "visibility": "roles", "roles": []}], "roles"),
        ([{**link("a"), "children": "x"}], "목록"),
        ([{**link("a"), "children": {"a": 1}}], "목록"),
        ([{"id": "x", "kind": ["shop"]}], "kind"),
    ],
)
def test_names_each_value_the_core_refuses(menu, word):
    found = ms.menu_problems(menu, FIELD)

    assert len(found) == 1 and word in found[0]


def test_a_menu_that_is_not_a_list_is_one_problem():
    assert len(ms.menu_problems({"a": 1}, FIELD)) == 1


def test_follows_the_depth_the_template_declares():
    menu = [link("a", "", [link("b")])]

    assert ms.menu_problems(menu, FIELD) == []
    assert "1단계" in ms.menu_problems(menu, {**FIELD, "max_depth": 1})[0]


def test_accepts_values_the_core_reads_as_not_set():
    menu = [{**link("a"), "children": None, "visibility": None}, {**link("b"), "visibility": "roles", "roles": ["editor"]}]

    assert ms.menu_problems(menu, FIELD) == []
