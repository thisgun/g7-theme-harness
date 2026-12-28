"""레이아웃 식 읽기 시험 — 한 겹 중괄호, class 식의 클래스 낱말, 자료가 없을 때 머리글만 남는 구역."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import layout_expr as le  # noqa: E402

REVIEWS = "{{(home_reviews?.data?.data ?? []).slice(0, 3)}}"
GUARD = "{{(home_reviews?.data?.data ?? []).length > 0}}"


@pytest.mark.parametrize(
    "markup",
    [
        '<div data-if="{(home_reviews?.data ?? []).length > 0}">',
        '<div data-if="{isOpen}">',
        '<a href="/shop/{product.id}/view">',
        "<div class=\"card {_local.on ? 'block' : 'hidden'}\">",
        "<div data-if='{_local.on === \"a\"}'>",
        "<p>{review.author_name}</p>",
        '<li data-each="post in {posts.data ?? []}">',
        '<div data-if="{{_local.on}">',
    ],
)
def test_finds_expressions_that_do_not_open_with_two_braces(markup):
    assert len(le.single_braces(markup)) == 1


@pytest.mark.parametrize(
    "markup",
    [
        '<set-state target="local" :form="{}"/>',
        "<set-state target=\"local\" :form='{\"a\": 1}'/>",
        '<call body="{{_local?.form ?? {}}}"/>',
        '<call errors="{{error.errors ?? {message: error.message}}}"/>',
        '<call x="{{Object.assign({}, a || {}, {[b?.id]: c ?? {}})}}"/>',
        '<pagination pageHref="/boards/new?page={page}"/>',
        "<p>{{a ? '}' : '{'}}</p>",
        "<!-- data-if=\"{a.b}\" -->",
        '<p>{{review.author_name}}님</p>',
        '<div data-if="{{a.length > 0}}">글</div>',
        '<li data-each="message in Object.entries(_local.errors ?? {}).flat()">글</li>',
        '<input value="{}"/>',
        "<code>{</code>",
        '<div data-if="Object.keys(_local.errors ?? {}).length > 0">',
        '<div data-if="(_local.filter ?? {}).color">',
        "<p>{{v.replace(/'/g, '')}}</p>",
        "<p>{{a // it's\n}}</p>",
    ],
)
def test_leaves_objects_placeholders_and_two_brace_expressions_alone(markup):
    assert le.single_braces(markup) == []


@pytest.mark.parametrize(
    "value, words",
    [
        ("card {{_local.tab === 'open' ? 'block' : 'hidden'}}", ["card", "block", "hidden"]),
        ("{{(_local.kind ?? 'all') === 'single' ? 'h-12 px-4' : 'h-10'}}", ["h-12", "px-4", "h-10"]),
        ("{{'single' === (_local.kind ?? 'all') ? 'h-12' : 'h-10'}}", ["h-12", "h-10"]),
        ("{{_global.activeModules?.includes('sirsoft-board') ? 'grid' : ''}}", ["grid"]),
        ("{{['a', 'b'].includes(_local.kind ?? 'all') ? 'grid' : 'flex'}}", ["grid", "flex"]),
        ("{{_local.size ?? 'h-12'}}", ["h-12"]),
        ("{{['a', 'b'].includes((x ?? 'all')) ? 'grid' : ''}}", ["grid"]),
        ("{{x?.startsWith('ab') || list.indexOf(String(x ?? 'cd')) > 0 ? 'grid' : ''}}", ["grid"]),
        ("{{(_local.season ?? (day &lt; 59 ? 'winter' : (day &lt; 151 ? 'spring' : 'fall'))) === 'spring' ? 'grid' : 'flex'}}", ["grid", "flex"]),
        ("{{(_local.wide ? 'grid' : 'flex') + (_local.tab === 'open' ? ' h-12' : ' h-10')}}", ["grid", "flex", "h-12", "h-10"]),
    ],
)
def test_reads_classes_but_not_compared_values(value, words):
    assert le.class_words(value) == words


def section(root_if: str = "", list_if: str = "") -> str:
    def guard(value):
        return f' data-if="{value}"' if value else ""

    return (
        f'<partial description="후기"><div{guard(root_if)}><responsive on="mobile" class="p-4"/><br>'
        f'<h2>후기</h2><div class="grid"{guard(list_if)}><div data-each="review, i in {REVIEWS}"><p>글</p></div></div></div></partial>'
    )


def test_a_section_that_keeps_its_heading_without_data_is_reported():
    assert le.unguarded_lists(section(), {"home_reviews"}) == ["home_reviews"]
    assert le.unguarded_lists(section(list_if=GUARD), {"home_reviews"}) == ["home_reviews"]


def test_a_section_hidden_with_its_heading_is_fine():
    assert le.unguarded_lists(section(root_if=GUARD), {"home_reviews"}) == []


def test_a_list_guarded_by_another_source_is_reported():
    assert le.unguarded_lists(section(root_if="{{home_reviews_count > 0}}"), {"home_reviews"}) == ["home_reviews"]


def test_lists_that_need_no_guard_are_left_alone():
    fixed = '<div><h2>요일</h2><p data-each="n in {{[1, 2, 3]}}">글</p></div>'
    no_heading = f'<div><p data-each="review in {REVIEWS}">글</p></div>'

    assert le.unguarded_lists(fixed, {"home_reviews"}) == []
    assert le.unguarded_lists(no_heading, {"home_reviews"}) == []


def test_a_section_with_its_own_photo_is_not_empty_without_data():
    own = section(list_if=GUARD).replace("<br>", '<img src="/a.jpg">')
    in_list = section(list_if=GUARD).replace("<p>글</p>", '<img src="{{review.photo}}">')

    assert le.unguarded_lists(own, {"home_reviews"}) == []
    assert le.unguarded_lists(in_list, {"home_reviews"}) == ["home_reviews"]


def test_headings_inside_the_repeated_cards_do_not_count():
    """카드 제목은 자료와 함께 사라진다. 바깥 제목이 남는지만 본다."""
    cards = section(list_if=GUARD).replace("<p>글</p>", "<h3>{{review.title}}</h3>")
    guarded_card = section().replace('<div data-each=', f'<div data-if="{GUARD}" data-each=').replace("<p>글</p>", "<h3>글</h3>")
    only_cards = f'<div data-each="review in {REVIEWS}"><h3>글</h3></div>'

    assert le.unguarded_lists(cards, {"home_reviews"}) == ["home_reviews"]
    assert le.unguarded_lists(guarded_card, {"home_reviews"}) == ["home_reviews"]
    assert le.unguarded_lists(only_cards, {"home_reviews"}) == []


def test_an_icon_is_not_a_photo_that_fills_the_section():
    icon = section(list_if=GUARD).replace("<br>", '<img src="/images/arrow.svg">')

    assert le.unguarded_lists(icon, {"home_reviews"}) == ["home_reviews"]


def test_included_partials_are_read_in_place_and_cycles_end():
    files = {"a": f'<div data-if="{GUARD}"><include src="b"/></div>', "b": f'<h2>후기</h2><p data-each="r in {REVIEWS}">글</p><include src="a"/>'}
    outer = '<div><h2>후기</h2><include src="list"/></div>'

    assert le.unguarded_lists(le.expand(files["a"], lambda src: files.get(src, "")), {"home_reviews"}) == []
    assert le.unguarded_lists(le.expand(outer, lambda _: f'<p data-each="r in {REVIEWS}">글</p>'), {"home_reviews"}) == ["home_reviews"]


def test_broken_markup_does_not_stop_the_check():
    assert le.unguarded_lists("<![ foo <p>", {"a"}) == []
    assert le.unguarded_lists("<![x[ y ]]><div", {"a"}) == []


def test_guards_around_the_include_count():
    home = f'<layout><data-source id="home_reviews" type="api"/><div data-if="{GUARD}"><include src="partials/home/_reviews.g7.html"/></div><include src="partials/home/_b.g7.html"/></layout>'

    assert le.source_ids(home) == {"home_reviews"}
    assert le.include_guards(home, "partials/home/_reviews.g7.html") == [GUARD]
    assert le.include_guards(home, "partials/home/_b.g7.html") == []
