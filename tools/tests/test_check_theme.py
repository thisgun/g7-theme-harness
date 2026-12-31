"""check_theme 의 동작 시험 — 가짜 템플릿 두 벌(원본, 복제본)을 만들어 고장을 하나씩 낸다."""

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import apply_hero  # noqa: E402
import check_theme as ck  # noqa: E402

HOME = (
    '<layout name="home" extends="_user_base">\n'
    '  <extension-point name="home_hero" data-ref="home_hero_slot"><default/></extension-point>\n'
    '  <div data-ref="register_extension_fields"/><div data-ref="register_privacy_agreement"/>\n'
    '  <div data-ref="profile_bio_card"/><div data-ref="profile_view_bio_card"/><div data-ref="mypage_tab_content"/>\n'
    '  <p class="text-sm">$t:home.title</p>\n'
    "</layout>\n"
)
CSS = "@theme {\n  --color-blue-600: #1f5a50;\n  --color-gray-500: #5c6763;\n  --color-gray-100: #eef1ed;\n}\n"
KEEP_ALL = "@layer base {\n  body { word-break: keep-all; overflow-wrap: break-word; }\n}\n"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_template(root: Path, identifier: str) -> Path:
    write(root / "template.json", json.dumps({"identifier": identifier, "error_config": {"layouts": {"404": "errors/404"}}}))
    write(root / "routes.json", json.dumps({"routes": [{"path": "/", "layout": "home"}]}))
    write(root / "lang" / "ko.json", json.dumps({"home": {"$partial": "partial/ko/home.json"}}))
    write(root / "lang" / "partial" / "ko" / "home.json", json.dumps({"title": "제목"}))
    write(root / "lang" / "en.json", json.dumps({"home": {"title": "Title"}}))
    write(root / "LICENSE", "MIT")
    write(root / "src" / "styles" / "main.css", CSS + KEEP_ALL)
    for name, text in (("home", HOME), ("errors/404", '<layout name="errors/404" extends="_user_base"/>\n')):
        write(root / "layouts" / f"{name}.g7.html", text)
        write(root / "layouts" / f"{name}.json", "{}")
    write(root / "vite.config.ts", "const sourceDir = 'src/styles/overrides';\n")
    apply_hero.apply_hero(root)
    return root


@pytest.fixture
def pair(tmp_path):
    return make_template(tmp_path / "acme-clinic", "acme-clinic"), make_template(tmp_path / "oldco-basic", "oldco-basic")


def keys(found: list) -> list:
    return [item.key for item in found]


def test_healthy_clone_has_no_findings(pair):
    root, base = pair

    assert ck.run_checks(root, base) == []


def test_reports_removed_layout_extension_point_and_anchor(pair):
    root, base = pair
    write(root / "layouts" / "home.g7.html", '<layout name="home" extends="_user_base"/>\n')
    write(root / "layouts" / "home.json", "{}")
    (root / "layouts" / "errors" / "404.g7.html").unlink()

    found = keys(ck.run_checks(root, base))

    assert "layout-missing" in found
    assert "extension-point-missing" in found
    assert found.count("anchor-missing") == 5
    assert "error-layout-missing" in found


def test_reports_route_pointing_at_another_layout(pair):
    root, base = pair
    write(root / "routes.json", json.dumps({"routes": [{"path": "/", "layout": "landing"}]}))

    assert keys(ck.check_routes_kept(root, base)) == ["route-missing"]


def test_reports_layout_edited_after_baking(pair):
    root, _ = pair
    source = root / "layouts" / "home.g7.html"
    stale = source.stat().st_mtime - 60
    os.utime(root / "layouts" / "home.json", (stale, stale))

    assert keys(ck.check_baked(root)) == ["not-baked"]


def test_layout_newer_than_its_bake_but_compiling_to_the_same_json_is_not_reported(pair):
    root, _ = pair
    source = root / "layouts" / "home.g7.html"
    stale = source.stat().st_mtime - 60
    os.utime(root / "layouts" / "home.json", (stale, stale))
    asked = []

    def same_json(_root, paths):
        asked.extend(paths)
        return []

    assert ck.check_baked(root, confirm=same_json) == []
    assert asked == [source]


def test_stale_layouts_are_not_confirmed_outside_a_g7_install(pair):
    root, _ = pair
    source = root / "layouts" / "home.g7.html"

    assert ck.still_stale(root, [source]) == [source]


def test_reports_tailwind_responsive_prefix_but_not_dark_variant(pair):
    root, _ = pair
    write(root / "layouts" / "home.g7.html", HOME.replace('class="text-sm"', 'class="text-sm dark:text-white md:text-lg"'))

    assert keys(ck.check_responsive_prefix(root)) == ["responsive-prefix"]
    write(root / "layouts" / "home.g7.html", HOME.replace('class="text-sm"', 'class="text-sm dark:text-white"'))
    assert ck.check_responsive_prefix(root) == []


def test_reports_page_narrower_than_its_section_siblings(pair):
    root, _ = pair
    board = root / "layouts" / "board"
    write(board / "index.g7.html", '<layout name="board/index"><container data-type="layout" class="py-8"/></layout>\n')
    write(board / "show.g7.html", '<layout name="board/show"><container data-type="layout" class="py-8 max-w-4xl mx-auto"/></layout>\n')
    write(root / "layouts" / "auth" / "login.g7.html", '<layout name="auth/login"><container data-type="layout" class="max-w-md mx-auto"/></layout>\n')

    found = ck.check_page_width(root)
    assert keys(found) == ["page-width"]
    assert "board/show.g7.html" in found[0].message and "max-w-4xl" in found[0].message
    write(board / "show.g7.html", '<layout name="board/show"><container data-type="layout" class="py-8 max-w-full"/></layout>\n')
    assert ck.check_page_width(root) == []


def test_reports_hero_markup_and_literal_korean_only_in_new_layouts(pair):
    root, base = pair
    write(root / "layouts" / "partials" / "new.g7.html", '<partial><div class="hs-slider"><p>직접 쓴 문구</p></div></partial>\n')
    write(root / "layouts" / "partials" / "new.json", "{}")

    assert keys(ck.check_hero_not_hardcoded(root)) == ["hero-hardcoded"]
    assert keys(ck.check_new_layout_text(root, base)) == ["literal-text"]


def test_comment_text_is_not_treated_as_literal_text(pair):
    root, base = pair
    write(root / "layouts" / "partials" / "new.g7.html", "<!-- 한글 설명 -->\n<partial><p>$t:home.title</p></partial>\n")
    write(root / "layouts" / "partials" / "new.json", "{}")

    assert ck.check_new_layout_text(root, base) == []


def test_reports_translation_key_missing_in_one_language(pair):
    root, _ = pair
    write(root / "layouts" / "home.g7.html", HOME + "<!-- x --><partial><p>$t:home.subtitle</p><p>$t:other-plugin.label</p></partial>\n")

    found = ck.check_translation_keys(root)

    assert sorted(item.message.split(": ")[1] for item in found) == ["home.subtitle", "home.subtitle"]


def test_reports_low_contrast_pair_and_skips_colors_the_template_did_not_set(pair):
    root, _ = pair

    assert ck.check_contrast(root) == []
    write(root / "src" / "styles" / "main.css", CSS.replace("#5c6763", "#9aa39e"))
    assert [item.key for item in ck.check_contrast(root)] == ["contrast", "contrast"]


def test_reports_default_red_error_text_on_a_tinted_page_and_passes_a_darker_theme_red(pair):
    # 장바구니·주문서의 「판매중지」는 테마가 정하지 않은 Tailwind 기본 red-600(#e7000b). 미색 페이지(#fbf6ee)에서 대비 4.43 이었다
    root, _ = pair
    write(root / "src" / "styles" / "main.css", "@theme {\n  --color-gray-50: #fbf6ee;\n}\n")

    found = ck.check_contrast(root)

    assert keys(found) == ["contrast"]
    assert "red-600" in found[0].message
    write(root / "src" / "styles" / "main.css", "@theme {\n  --color-gray-50: #fbf6ee;\n  --color-red-600: #c10007;\n}\n")
    assert ck.check_contrast(root) == []


def test_reports_accent_text_that_passes_on_the_page_but_not_on_a_gray_100_panel(pair):
    root, _ = pair
    write(root / "src" / "styles" / "main.css", "@theme {\n  --color-blue-600: #b4532a;\n  --color-gray-50: #fbfaf7;\n  --color-gray-100: #f3efe8;\n}\n")

    found = ck.check_contrast(root)

    assert keys(found) == ["contrast"]
    assert "gray-100" in found[0].message


def test_warns_when_watched_color_is_not_six_digit_hex(pair):
    root, _ = pair
    write(root / "src" / "styles" / "main.css", CSS.replace("#5c6763", "oklch(0.5 0.02 160)"))

    found = ck.check_color_format(root)

    assert [(item.level, item.key) for item in found] == [(ck.WARNING, "color-format")]


def test_accent_choice_blocks_outside_theme_are_not_reported(pair):
    root, _ = pair
    write(root / "src" / "styles" / "main.css", CSS + '[data-g7-accent="slate"] {\n  --color-blue-600: var(--color-slate-600);\n}\n')

    assert ck.check_color_format(root) == []


def test_reports_declared_css_override_without_source_file(pair):
    root, _ = pair
    manifest = json.loads((root / "template.json").read_text(encoding="utf-8"))
    override = {"target": "some-plugin", "targetVersion": "^1.0", "path": "css/some-plugin.css"}
    write(root / "template.json", json.dumps({**manifest, "extension_css_overrides": [override]}))

    assert keys(ck.check_css_overrides(root)) == ["override-missing", "override-path"]
    write(root / "src" / "styles" / "overrides" / "some-plugin.css", ".x{}")
    write(root / "template.json", json.dumps({**manifest, "extension_css_overrides": [{**override, "path": "dist/css/x.css"}]}))
    assert ck.check_css_overrides(root) == []


def test_reports_hero_without_the_fit_rules_or_with_rules_that_never_ship(pair):
    root, _ = pair
    override = root / apply_hero.STYLE_FILE
    fitted = override.read_text(encoding="utf-8")

    assert ck.check_hero_fit(root) == []
    write(override, fitted.replace("max-height: none", "max-height: 100%"))
    assert keys(ck.check_hero_fit(root)) == ["hero-fit"]
    assert "지금 도구의 것과 다릅니다" in ck.check_hero_fit(root)[0].message
    override.unlink()
    assert keys(ck.check_hero_fit(root)) == ["hero-fit"]
    assert "잘립니다" in ck.check_hero_fit(root)[0].message
    write(override, fitted)
    write(root / "vite.config.ts", "export default {};\n")
    assert keys(ck.check_hero_fit(root)) == ["hero-fit"]


def test_warns_when_dark_page_and_card_surfaces_are_nearly_the_same(pair):
    root, _ = pair
    write(root / "src" / "styles" / "main.css", "@theme {\n  --color-gray-800: #152036;\n  --color-gray-900: #14223f;\n}\n")

    assert [(item.level, item.key) for item in ck.check_dark_surfaces(root)] == [(ck.WARNING, "dark-surface")]
    write(root / "src" / "styles" / "main.css", "@theme {\n  --color-gray-800: #262d2b;\n  --color-gray-900: #1d2422;\n}\n")
    assert ck.check_dark_surfaces(root) == []


def test_reports_override_button_with_background_but_no_text_color(pair):
    root, _ = pair
    override = root / "src" / "styles" / "overrides" / "some-plugin.css"
    write(override, ".hs-slider__button { background: var(--color-cta-600); }\n.hs-slider__button:hover { background: #000000; }\n")

    assert keys(ck.check_override_button(root)) == ["override-button-color"]
    write(override, ".hs-slider__button { background-color: #1a7a6e; color: #ffffff; }\n.hs-slider__title { word-break: keep-all; }\n")
    assert ck.check_override_button(root) == []


def test_contrast_matches_known_value():
    assert round(ck.contrast("#ffffff", "#1f5a50"), 2) == 7.96


def test_reports_same_identifier_and_missing_license(pair):
    root, base = pair
    (root / "LICENSE").unlink()
    write(root / "template.json", json.dumps({"identifier": "oldco-basic", "error_config": {"layouts": {"404": "errors/404"}}}))

    assert keys(ck.check_license(root)) == ["license-missing"]
    assert keys(ck.check_identifier(root, base)) == ["identifier-same"]


def test_light_cta_is_judged_with_the_text_color_the_button_declares(pair):
    root, _ = pair
    light_cta = CSS + "@theme {\n  --color-cta-600: #f0b429;\n}\n"
    write(root / "src" / "styles" / "main.css", light_cta + ".btn-cta { background-color: var(--color-cta-600); @apply text-white; }\n")

    assert keys(ck.check_contrast(root)) == ["contrast"]
    write(root / "src" / "styles" / "main.css", light_cta + ".btn-cta { background-color: var(--color-cta-600); color: #171b19; }\n")
    assert ck.check_contrast(root) == []


def add_partial(root: Path, name: str, body: str) -> None:
    write(root / "layouts" / "partials" / "home" / f"{name}.g7.html", f"<partial>{body}</partial>\n")
    write(root / "layouts" / "partials" / "home" / f"{name}.json", "{}")


def test_warns_when_a_twelve_column_split_stays_on_tablet(pair):
    root, base = pair
    split = '<div class="grid grid-cols-12 gap-8">\n  <responsive on="tablet" class="grid grid-cols-{n} gap-6"/>\n  <responsive on="mobile" class="grid grid-cols-1"/>\n</div>'
    add_partial(root, "_sale", split.format(n=12))

    assert keys(ck.check_tablet_split(root, base)) == ["tablet-split"]
    add_partial(root, "_sale", split.format(n=1))
    assert ck.check_tablet_split(root, base) == []


def test_reports_invented_sort_values_and_named_categories_in_shop_links(pair):
    root, base = pair
    add_partial(root, "_best", '<a href="{{_global.shopBase}}/products?sort=popular" class="btn">$t:home.title</a><a href="/shop/products?category=skin" class="btn">$t:home.title</a>')

    assert keys(ck.check_shop_links(root, base)) == ["shop-sort", "shop-category"]
    add_partial(root, "_best", '<a href="{{_global.shopBase}}/products?sort=sales" class="btn">$t:home.title</a><a href="/shop/products?category=12&amp;sort=latest" class="btn">$t:home.title</a>')
    assert ck.check_shop_links(root, base) == []


def test_reports_invented_sort_value_in_the_menu_defaults(pair):
    root, base = pair
    write(root / "config" / "settings" / "defaults.json", json.dumps({"defaults": {"header": {"menu": [{"kind": "link", "url": "/shop/products?sort=new"}]}}}))

    found = ck.check_shop_links(root, base)

    assert keys(found) == ["shop-sort"]
    assert "defaults.json" in found[0].message


def test_warns_about_new_layout_classes_missing_from_the_built_css(pair):
    root, base = pair
    add_partial(root, "_cards", '<div class="card mt-0.5 dark:bg-gray-800 text-[2rem] gird-cols-3 {{wide}}">$t:home.title</div>')

    assert ck.check_classes_built(root, base) == []
    write(root / "dist" / "css" / "components.css", r".card{}.mt-0\.5{}.dark\:bg-gray-800{}.text-\[2rem\]{}")
    found = ck.check_classes_built(root, base)

    assert keys(found) == ["class-not-built"]
    assert "gird-cols-3" in found[0].message and "mt-0.5" not in found[0].message


def test_classes_inside_an_expression_are_read_from_its_quoted_strings(pair):
    root, base = pair
    add_partial(
        root,
        "_days",
        """<button class="{{(_local.day ?? 1) === 1 ? 'h-12 dark:bg-gray-800' : 'h-10 border'}}">a</button>"""
        """<div class="card {{_local.tab === 'open' ? 'block' : 'hidden'}}">b</div>""",
    )
    write(root / "dist" / "css" / "components.css", r".h-12{}.h-10{}.border{}.dark\:bg-gray-800{}.card{}.block{}.hidden{}")

    assert ck.check_classes_built(root, base) == []


def test_unbuilt_class_inside_an_expression_is_still_reported(pair):
    root, base = pair
    add_partial(root, "_days", """<button class="{{_local.on ? 'h-12 gird-cols-3' : 'h-10'}}">a</button>""")
    write(root / "dist" / "css" / "components.css", r".h-12{}.h-10{}")

    found = ck.check_classes_built(root, base)

    assert keys(found) == ["class-not-built"]
    assert "gird-cols-3" in found[0].message
    assert "'" not in found[0].message and "?" not in found[0].message


def test_reports_accent_setting_that_would_hide_the_theme_colors(pair):
    root, _ = pair
    settings = root / "config" / "settings" / "defaults.json"
    write(settings, json.dumps({"defaults": {"branding": {"accent": "slate"}}}))

    found = ck.check_accent_setting(root)

    assert keys(found) == ["accent-override"]
    assert "slate" in found[0].message
    write(settings, json.dumps({"defaults": {"branding": {"accent": "blue"}}}))
    assert ck.check_accent_setting(root) == []


def test_reports_palette_defined_only_inside_an_accent_rule(pair):
    root, _ = pair
    base_rule = '[data-g7-accent="indigo"] {\n  --color-blue-600: var(--color-indigo-600);\n}\n'
    bound_rule = '[data-g7-accent="green"] {\n  --color-blue-600: #45673b;\n}\n'
    write(root / "src" / "styles" / "main.css", "@theme {\n  --color-gray-500: #5c6763;\n}\n" + base_rule + bound_rule)
    write(root / "config" / "settings" / "defaults.json", json.dumps({"defaults": {"branding": {"accent": "green"}}}))

    assert keys(ck.check_accent_setting(root)) == ["accent-bound-palette"]
    write(root / "src" / "styles" / "main.css", "@theme {\n  --color-blue-600: #45673b;\n}\n" + base_rule)
    write(root / "config" / "settings" / "defaults.json", json.dumps({"defaults": {"branding": {"accent": "blue"}}}))
    assert ck.check_accent_setting(root) == []


def test_accent_setting_is_free_when_the_theme_keeps_the_default_blue(pair):
    root, _ = pair
    write(root / "src" / "styles" / "main.css", "@theme {\n  --color-gray-500: #5c6763;\n}\n")
    write(root / "config" / "settings" / "defaults.json", json.dumps({"defaults": {"branding": {"accent": "green"}}}))

    assert ck.check_accent_setting(root) == []


def test_warns_when_main_css_lacks_the_body_keep_all_rule_even_without_new_layouts(pair):
    root, base = pair
    write(root / "src" / "styles" / "main.css", CSS)

    found = ck.check_korean_break(root, base)

    assert keys(found) == ["korean-break"]
    assert "원본 화면" in found[0].message
    assert "break-keep 이 없습니다" not in found[0].message


@pytest.mark.parametrize("selector", ["body", "body:not(.body-break)", "html, body", "body, h1"])
def test_body_keep_all_rule_is_found_in_any_selector_that_targets_body(pair, selector):
    root, base = pair
    write(root / "src" / "styles" / "main.css", CSS + "@layer base {\n  " + selector + " { word-break: keep-all; }\n}\n")

    assert ck.check_korean_break(root, base) == []


def test_keep_all_on_elements_inside_body_is_not_the_body_rule(pair):
    root, base = pair
    write(root / "src" / "styles" / "main.css", CSS + "body p { word-break: keep-all; }\n.body { word-break: keep-all; }\n")

    assert keys(ck.check_korean_break(root, base)) == ["korean-break"]


def test_counts_new_headings_and_paragraphs_that_break_inside_korean_words(pair):
    root, base = pair
    write(root / "src" / "styles" / "main.css", CSS)
    add_partial(root, "_intro", '<h2 class="text-3xl font-bold">$t:home.title</h2><h3 class="text-xl break-keep">$t:home.title</h3><p class="text-sm">$t:home.title</p>')

    found = ck.check_korean_break(root, base)

    assert keys(found) == ["korean-break"]
    assert "2개" in found[0].message
    write(root / "src" / "styles" / "main.css", CSS + "@layer base {\n  h1, h2, h3 { word-break: keep-all; }\n}\n")
    assert "1개" in ck.check_korean_break(root, base)[0].message
    write(root / "src" / "styles" / "main.css", CSS + KEEP_ALL)
    assert ck.check_korean_break(root, base) == []


def test_reports_operator_notes_shown_to_visitors(pair):
    root, base = pair
    write(root / "lang" / "partial" / "ko" / "home.json", json.dumps({"title": "제목", "note": "실제 매장 주소를 입력해 주세요"}))
    add_partial(root, "_visit", '<p class="text-sm break-keep">$t:home.note</p>')

    found = ck.check_operator_notes(root, base)

    assert keys(found) == ["operator-note"]
    assert "home.note" in found[0].message
    write(root / "lang" / "partial" / "ko" / "home.json", json.dumps({"title": "제목", "note": "방문 상담은 예약 후 진행합니다."}))
    assert ck.check_operator_notes(root, base) == []

def menu_item(item_id: str, url: str = "", children: list | None = None, kind: str = "link") -> dict:
    return {"id": item_id, "kind": kind, "label": {"ko": item_id}, "url": url, "children": children or []}


def write_menu(root: Path, menu: list) -> None:
    write(root / "config" / "settings" / "defaults.json", json.dumps({"defaults": {"header": {"menu": menu}}}))


def test_reports_a_thin_menu_and_missing_mega_copy(pair):
    root, _ = pair
    write_menu(root, [menu_item("home", kind="home"), menu_item("about", "/page/about"), menu_item("care", "", [menu_item("a", "/a"), menu_item("b", "/b")])])

    assert keys(ck.check_menu(root)) == ["menu-thin", "mega-copy"]


def test_rich_menu_with_copy_and_real_anchors_passes(pair):
    root, _ = pair
    kids = lambda prefix: [menu_item(f"{prefix}{n}", f"/page/{prefix}{n}") for n in range(3)]
    write_menu(root, [menu_item("home", kind="home"), menu_item("care", "", kids("c")), menu_item("visit", "", [menu_item("hours", "/#hours"), *kids("v")[:2]]), {"id": "boards", "kind": "boards"}])
    write(root / "lang" / "partial" / "ko" / "home.json", json.dumps({"title": "제목"}))
    mega = {"care": {"description": "진료"}, "visit": {"description": "방문"}, "boards": {"description": "소식"}}
    write(root / "lang" / "ko.json", json.dumps({"home": {"$partial": "partial/ko/home.json"}, "nav": {"mega": mega}}))
    add_partial(root, "_hours", '<div id="hours" class="py-10">$t:home.title</div>')

    assert ck.check_menu(root) == []
    write(root / "lang" / "ko.json", json.dumps({"home": {"$partial": "partial/ko/home.json"}, "nav": {"mega": {**mega, "c0": {"description": "첫 링크"}}}}))
    found = ck.check_menu(root)
    assert keys(found) == ["mega-copy"] and "c1" in found[0].message


def test_reports_missing_mega_copy_for_automatic_shop_and_board_groups(pair):
    root, _ = pair
    write_menu(root, [menu_item("home", kind="home"), {"id": "shop", "kind": "shop"}, {"id": "boards", "kind": "boards"}])
    write(root / "lang" / "ko.json", json.dumps({"nav": {"mega": {"boards": {"description": "소식"}}}}))

    found = ck.check_menu(root)

    assert keys(found) == ["mega-copy"]
    assert "shop" in found[0].message and "boards" not in found[0].message


def test_reports_anchor_without_a_section_and_children_sharing_a_url(pair):
    root, _ = pair
    write_menu(root, [menu_item("care", "", [menu_item("a", "/#nowhere"), menu_item("b", "/page/x"), menu_item("c", "/page/x")]), {"id": "boards", "kind": "boards"}])
    write(root / "lang" / "ko.json", json.dumps({"nav": {"mega": {"care": {"description": "진료"}, "boards": {"description": "소식"}}}}))

    assert keys(ck.check_menu(root)) == ["menu-anchor", "menu-duplicate"]


def test_reports_a_menu_the_core_would_refuse_and_reads_the_declared_limit(pair):
    root, _ = pair
    kids = lambda prefix: [menu_item(f"{prefix}{n}", f"/page/{prefix}{n}") for n in range(6)]
    menu = [menu_item(name, "", kids(name)) for name in "abcdef"]
    mega = {name: {"description": "소개"} for name in "abcdef"}
    write(root / "lang" / "ko.json", json.dumps({"nav": {"mega": mega}}))
    settings = lambda field: json.dumps({"schema": {"header": {"menu": {"type": "menu", **field}}}, "defaults": {"header": {"menu": menu}}})
    write(root / "config" / "settings" / "defaults.json", settings({}))

    found = ck.check_menu(root)

    assert keys(found) == ["menu-refused"] and found[0].level == ck.ERROR
    write(root / "config" / "settings" / "defaults.json", settings({"max_items": 60}))
    assert ck.check_menu(root) == []


def test_anchor_may_point_at_a_data_ref_only_when_the_element_has_no_id_of_its_own(pair):
    root, _ = pair
    write_menu(root, [menu_item("care", "", [menu_item("a", "/#intro_one"), menu_item("b", "/#intro_two"), menu_item("c", "/page/x")]), {"id": "boards", "kind": "boards"}])
    write(root / "lang" / "ko.json", json.dumps({"nav": {"mega": {"care": {"description": "진료"}, "boards": {"description": "소식"}}}}))
    add_partial(root, "_intro", '<div><div data-ref="intro_one" class="py-10">$t:home.title</div><div id="two" data-ref="intro_two">$t:home.title</div></div>')

    found = ck.check_menu(root)

    assert keys(found) == ["menu-anchor"]
    assert "intro_two" in found[0].message and "intro_one" not in found[0].message


def test_menu_reports_a_header_button_that_would_not_show_or_goes_nowhere(pair):
    root, _ = pair
    write(root / "config" / "settings" / "defaults.json", json.dumps({"defaults": {"header": {"cta_label": {"ko": "신청"}, "cta_href": "/#nowhere"}}}))

    assert keys(ck.check_header_button(root)) == ["header-cta"]


def radius_block(values: str) -> str:
    steps = "".join(f"  --radius-{step}: {value};\n" for step, value in zip(ck.RADIUS_STEPS, values.split()))
    return CSS + "@theme {\n" + steps + "}\n"


def test_shape_accepts_a_full_rising_radius_scale_and_an_untouched_theme(pair):
    root, _ = pair

    assert ck.check_shape(root) == []
    write(root / "src" / "styles" / "main.css", radius_block("1px 2px 3px 4px 6px 0.5rem 0.75rem"))
    assert ck.check_shape(root) == []


def test_shape_reports_partial_unordered_and_malformed_radius_scales(pair):
    root, _ = pair
    write(root / "src" / "styles" / "main.css", radius_block("1px 2px 3px"))
    assert keys(ck.check_shape(root)) == ["shape-partial"]
    write(root / "src" / "styles" / "main.css", radius_block("1px 2px 8px 4px 6px 8px 10px"))
    assert keys(ck.check_shape(root)) == ["shape-order"]
    write(root / "src" / "styles" / "main.css", radius_block("1px 2px 3px 4px 6px 8px var(--big)"))
    assert keys(ck.check_shape(root)) == ["shape-value"]


def add_home_partial(root: Path, body: str) -> None:
    write(root / "layouts" / "partials" / "home" / "_intro.g7.html", f"<partial>{body}</partial>\n")
    write(root / "layouts" / "partials" / "home" / "_intro.json", "{}")


def install_motion(root: Path) -> None:
    write(root / "src" / "support" / "scrollReveal.ts", "export function startScrollReveal() {}\n")
    write(root / "src" / "index.ts", "startScrollReveal();\n")
    write(root / "src" / "styles" / "main.css", CSS + ".g7-reveal { opacity: 1; }\n")


def test_warns_when_new_home_partials_have_no_reveal(pair):
    root, base = pair
    install_motion(root)
    add_home_partial(root, '<div class="card g7-lift"><p class="text-sm">$t:home.title</p></div>')

    assert keys(ck.check_motion(root, base)) == ["motion-none"]
    add_home_partial(root, '<div class="py-10 g7-reveal-group"><p class="text-sm">$t:home.title</p></div>')
    assert ck.check_motion(root, base) == []


def test_reports_motion_class_used_without_rules_or_script(pair):
    root, base = pair
    add_home_partial(root, '<div class="g7-reveal"><p class="text-sm">$t:home.title</p></div>')

    assert keys(ck.check_motion(root, base)) == ["motion-missing"]
    install_motion(root)
    assert ck.check_motion(root, base) == []


def test_warns_when_a_width_variant_drops_the_motion_class(pair):
    root, base = pair
    install_motion(root)
    add_home_partial(
        root,
        '<div class="grid grid-cols-3 g7-reveal-group" data-if="{{a > b}}">\n  <responsive on="mobile" class="grid grid-cols-1"/>\n  <p class="text-sm">$t:home.title</p></div>',
    )

    assert keys(ck.check_motion(root, base)) == ["motion-responsive"]
    add_home_partial(
        root,
        '<div class="grid grid-cols-3 g7-reveal-group">\n  <responsive on="mobile" class="grid grid-cols-1 g7-reveal-group"/>\n  <p class="text-sm">$t:home.title</p></div>',
    )
    assert ck.check_motion(root, base) == []


def test_untouched_clone_has_no_motion_findings(pair):
    root, base = pair

    assert ck.check_motion(root, base) == []


def test_main_exit_codes(pair, capsys):
    root, base = pair

    assert ck.main([str(root), "--base", str(base)]) == 0
    assert "오류 0개" in capsys.readouterr().out
    (root / "LICENSE").unlink()
    assert ck.main([str(root), "--base", str(base), "--json"]) == 1
    assert ck.main([str(root / "nowhere"), "--base", str(base)]) == 2


# 하네스가 만드는 파일 — 한 줄 머리 도구 시험의 본보기(적용 전 템플릿과 기본 템플릿)를 그대로 쓴다
from test_apply_header import base, template  # noqa: E402,F401
import apply_header as ah  # noqa: E402


def test_harness_files_untouched_after_the_header_tool_are_not_reported(template, base):
    ah.apply_one_row_header(template)

    assert ck.check_harness_files(template, base) == []


def test_reports_harness_file_edited_by_hand_and_says_update_would_undo_it(template, base):
    ah.apply_one_row_header(template)
    footer = template / ah.FOOTER_FILE
    footer.write_text(footer.read_text(encoding="utf-8") + "\n// 시안 꼬리 3열\n", encoding="utf-8")

    found = ck.check_harness_files(template, base)

    assert [f.key for f in found] == ["harness-file-edited"] and found[0].level == ck.WARNING
    assert "Footer.tsx" in found[0].message and "--update" in found[0].message
    assert "Header.tsx" not in found[0].message


def test_template_without_the_header_tool_is_not_compared(template, base):
    assert ck.check_harness_files(template, base) == []


def test_reports_a_single_brace_expression_with_its_file(pair):
    root, base = pair
    add_partial(root, "_reviews", '<div data-if="{(_local.items ?? []).length > 0}">$t:home.title</div>')

    found = ck.check_single_braces(root)

    assert keys(found) == ["single-brace"] and found[0].level == ck.ERROR
    assert "_reviews.g7.html" in found[0].message and "data-if" in found[0].message
    assert ck.check_single_braces(base) == []


def test_reports_a_home_section_that_keeps_only_its_heading_without_data(pair):
    root, base = pair
    write(root / "layouts" / "home.g7.html", HOME.replace("</layout>", '<data-source id="posts" type="api"/><include src="partials/home/_news.g7.html"/></layout>'))
    news = '<div{guard}><h2>$t:home.title</h2><p data-each="post in {{{{posts?.data ?? []}}}}">$t:home.title</p></div>'
    add_partial(root, "_news", news.format(guard=""))

    found = ck.check_empty_sections(root, base)

    assert keys(found) == ["empty-section"] and "_news.g7.html" in found[0].message and "posts" in found[0].message
    add_partial(root, "_news", news.format(guard=' data-if="{{(posts?.data ?? []).length > 0}}"'))
    assert ck.check_empty_sections(root, base) == []


def test_reads_a_partial_inside_another_partial_where_it_is_shown(pair):
    root, base = pair
    write(root / "layouts" / "home.g7.html", HOME.replace("</layout>", '<data-source id="posts" type="api"/><include src="partials/home/_outer.g7.html"/></layout>'))
    add_partial(root, "_inner", '<h2>$t:home.title</h2><p data-each="post in {{posts?.data ?? []}}">$t:home.title</p>')
    outer = '<div{guard}><include src="partials/home/_inner.g7.html"/></div>'

    add_partial(root, "_outer", outer.format(guard=' data-if="{{(posts?.data ?? []).length > 0}}"'))
    assert ck.check_empty_sections(root, base) == []

    add_partial(root, "_outer", outer.format(guard=""))
    assert [("_outer" in item.message, item.key) for item in ck.check_empty_sections(root, base)] == [(True, "empty-section")]


def test_colors_changed_only_inside_the_footer_do_not_count_as_theme_colors(pair):
    """짙은 꼬리는 꼬리 안에서만 회색 단계를 뒤집는다. 그 값을 화면 전체의 색으로 읽으면 멀쩡한 테마가 대비 오류가 된다."""
    root, _ = pair
    css = root / "src" / "styles" / "main.css"
    write(css, CSS + "\nfooter {\n  --color-gray-50: #1b1c16;\n  --color-gray-500: #b9b7a8;\n  --color-gray-600: #b9b7a8;\n}\n")

    assert ck.check_contrast(root) == []


@pytest.mark.parametrize("css", [
    "@theme inline {\n  --color-blue-600: #123456;\n}",
    "@theme {\n  @keyframes fade { from { opacity: 0; } to { opacity: 1; } }\n  --color-blue-600: #123456;\n}",
    ":root {\n  --color-blue-600: #123456;\n}",
])
def test_reads_theme_colors_in_every_place_that_sets_them_for_the_whole_page(pair, css):
    root, _ = pair
    write(root / "src" / "styles" / "main.css", css)

    assert ck.theme_colors(root) == {"blue-600": "#123456"}


@pytest.mark.parametrize("menu", [{"a": 1}, [{**menu_item("a", "/b"), "is_active": False, "visibility": "everyone"}]])
def test_reports_a_refused_menu_even_when_no_item_is_shown(pair, menu):
    root, _ = pair
    settings = {"schema": {"header": {"menu": {"type": "menu"}}}, "defaults": {"header": {"menu": menu}}}
    write(root / "config" / "settings" / "defaults.json", json.dumps(settings))

    assert keys(ck.check_menu(root)) == ["menu-refused"]


def test_reads_section_names_from_tags_whose_values_hold_an_angle_bracket(pair):
    root, _ = pair
    add_partial(root, "_news", """<div><div data-if="{{news?.data?.length > 0}}" data-ref="news_list">$t:home.title</div>
<div data-ref="shown_by_id" data-if="{{a > 0}}" id="own_name">$t:home.title</div></div>""")

    ids = ck.section_ids(root)

    assert {"news_list", "own_name"} <= ids and "shown_by_id" not in ids


SLOT = '  <extension-point name="home_hero" data-ref="home_hero_slot"><default/></extension-point>\n'


def rewrite(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    write(path, text.replace(old, new))


def kept_problems(root: Path, base: Path) -> list:
    return [*ck.check_extension_points_kept(root, base), *ck.check_anchor_refs(root, base)]


def test_reports_a_slot_moved_to_another_screen(pair):
    root, base = pair
    rewrite(root / "layouts" / "home.g7.html", SLOT, "")
    write(root / "layouts" / "errors" / "404.g7.html", f'<layout name="errors/404" extends="_user_base">\n{SLOT}</layout>\n')

    found = kept_problems(root, base)

    assert keys(found) == ["extension-point-missing"]
    assert "home_hero" in found[0].message and "home.g7.html" in found[0].message


def test_reports_an_anchor_moved_to_another_screen(pair):
    root, base = pair
    anchor = '<div data-ref="profile_bio_card"/>'
    rewrite(root / "layouts" / "home.g7.html", anchor, "")
    write(root / "layouts" / "errors" / "404.g7.html", f'<layout name="errors/404" extends="_user_base">{anchor}</layout>\n')

    assert keys(kept_problems(root, base)) == ["anchor-missing"]


@pytest.mark.parametrize("call, part", [
    ('  <include src="partials/home/_top.g7.html"/>\n', "partials/home/_top.g7.html"),
    ('  <include class="a" src = \'partials/home/_top.g7.html\'/>\n', "partials/home/_top.g7.html"),
    ('  <modal src="partials/home/_top.g7.html"/>\n', "partials/home/_top.g7.html"),
])
def test_a_slot_moved_into_a_part_of_the_same_screen_is_kept(pair, call, part):
    root, base = pair
    rewrite(root / "layouts" / "home.g7.html", SLOT, call)
    write(root / "layouts" / part, SLOT)

    assert kept_problems(root, base) == []


def test_parts_calling_parts_by_a_relative_path_are_followed_even_in_a_circle(pair):
    root, base = pair
    rewrite(root / "layouts" / "home.g7.html", SLOT, '  <include src="partials/home/_top.g7.html"/>\n')
    write(root / "layouts/partials/home/_top.g7.html", '<include src="../common/_slot.g7.html"/>')
    write(root / "layouts/partials/common/_slot.g7.html", SLOT + '<include src="../home/_top.g7.html"/>')

    assert kept_problems(root, base) == []


def test_the_slots_of_the_parent_layout_belong_to_the_screen(pair):
    root, base = pair
    parent = '<layout name="_user_base"><extension-point name="overlay"/></layout>\n'
    for template in pair:
        write(template / "layouts/_user_base.g7.html", parent)
    assert kept_problems(root, base) == []

    rewrite(root / "layouts/home.g7.html", ' extends="_user_base"', "")
    assert ["overlay" in item.message for item in kept_problems(root, base)] == [True]

    rewrite(root / "layouts/home.g7.html", '<layout name="home"', '<layout name="home" extends="_user_base"')
    rewrite(root / "layouts/home.g7.html", SLOT, "")
    write(root / "layouts/_user_base.g7.html", parent.replace("</layout>", SLOT + "</layout>"))
    assert kept_problems(root, base) == []


def test_a_slot_moved_into_a_part_nobody_calls_is_reported(pair):
    root, base = pair
    rewrite(root / "layouts" / "home.g7.html", SLOT, '  <!-- <include src="partials/home/_top.g7.html"/> -->\n')
    write(root / "layouts/partials/home/_top.g7.html", SLOT)

    assert keys(kept_problems(root, base)) == ["extension-point-missing"]


def test_a_part_no_screen_calls_in_the_original_is_compared_by_its_own_file(pair):
    root, base = pair
    for template in pair:
        write(template / "layouts/partials/_loose.g7.html", '<extension-point name="loose_slot"/>')
    assert kept_problems(root, base) == []

    write(root / "layouts/partials/_loose.g7.html", "<p/>")
    assert keys(kept_problems(root, base)) == ["extension-point-missing"]


@pytest.mark.parametrize("tag", [
    '<extension-point data-ref="home_hero_slot" name="home_hero">',
    '<extension-point name = "home_hero" data-ref="home_hero_slot">',
    "<extension-point name='home_hero' data-ref='home_hero_slot'>",
    '<extension-point\n    if="{{ items.length > 0 }}"\n    name="home_hero">',
])
def test_a_slot_is_found_however_its_attributes_are_written(pair, tag):
    root, base = pair
    rewrite(root / "layouts" / "home.g7.html", '<extension-point name="home_hero" data-ref="home_hero_slot">', tag)

    assert kept_problems(root, base) == []


def test_a_name_inside_another_value_is_not_the_name_of_the_slot(pair):
    root, base = pair
    rewrite(root / "layouts" / "home.g7.html", 'name="home_hero" data-ref', "title=\"name='home_hero'\" data-name=\"home_hero\" name=\"other\" data-ref")

    assert keys(kept_problems(root, base)) == ["extension-point-missing"]
