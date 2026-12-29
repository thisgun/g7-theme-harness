"""apply_header 의 구간 갈아 끼우기 시험(기본 템플릿의 표식 문장만 가진 작은 본보기로 본다)."""

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import apply_header as ah  # noqa: E402

HEADER = """/**
 * Header
 * @see 화면 구성:
 * (옛 그림)
 */
import old from 'old';

// G7Core.t() 번역 함수 참조
const t = (key) => key;

/**
 * 헤더 메뉴 항목 — 옛 설명
 */
export interface HeaderMenuItem { kind: string }

interface HeaderProps {
  menu?: unknown;
  boards?: Board[];
}

const Header = ({
  boards = [],
  maxVisibleBoards = 5,
  availableLocales = [],
  currentLocale = 'ko',
}) => {
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [showMoreBoards, setShowMoreBoards] = useState(false);
  const OLD_STATE = 1;

  // 메뉴 겹침 — 남는 줄
  useHeaderOverlayController();

  // 경로 매칭 헬퍼 함수
  const OLD_MENU_RENDER = 1;

  const handleLogout = async () => {};

  // 언어 메뉴가 열린 뒤 맡겨 둔 항목으로 초점을 옮긴다
  const OLD_LANGUAGE = 1;

  return (
    <HeaderBasic>
            <OldSearchBar />
            {/* 다크모드 전환 — 템플릿 설정에서 끌 수 있다 */}
            <ThemeToggle />
            <Cart />

            {/* 언어 선택 — 옛 자리 */}
            <OldLanguage />
            {/* 사용자 메뉴 — 받는 중 */}
            {userLoading ? (
              <Skeleton />
            ) : user?.uuid ? (
              <Member />
            ) : (
              <Div className="flex items-center gap-1.5 whitespace-nowrap">
                <OldGuest />
              </Div>
            )}
      <OldTabs />
    </HeaderBasic>
  );
};

export default Header;
"""

FOOTER = """import { Span } from '../basic/Span';

interface FooterProps {
  businessInfo?: unknown;
  /** 추가 CSS 클래스 */
  className?: string;
  /** 레이아웃 편집기 식별 속성(data-editor-*) — 시각적 루트에 spread */
  editorAttrs?: Record<string, unknown>;
}

/** 푸터에 싣는 사업자 정보 */
const Footer = ({
  className = '',
  editorAttrs,
}) => {
  return (
""" + "      <Div className={`max-w-7xl mx-auto ${containerPaddingClass(width)} py-12`}>\n" + """        <Div>
          {showPoweredBy && (
            <P className="text-sm text-muted" data-testid="footer-powered-by">
              {t('footer.powered_by')}
            </P>
          )}
        </Div>
  );
};
""" + "".join(f"{old}\n" for old, _ in ah.FOOT_MARKS)

SETTINGS = json.dumps({
    "_meta": {"version": "2.0.0", "categories": ["footer"]},
    "sections": {"footer": {"label": "$t:settings.sections.footer.label"}},
    "defaults": {"footer": {"copyright": {}, "cs_phone": "02-000-0000"}},
    "schema": {"footer": {"copyright": {"type": "multilingual", "label": "$t:settings.footer.copyright.label"}}},
    "frontend_schema": {"footer": {"expose": True}},
}, ensure_ascii=False, indent=4)

# 기본 템플릿의 휴대폰 머리 로고 세 줄(사이트 로고, 사이트 이름, 다크 로고)
MOBILE_LOGO = (
    "        <div data-if=\"{{_global.settings?.general?.site_logo_url}}\" class=\"min-w-0 {{_global.templateSettings?.branding?.logo_dark_url ? 'dark:hidden' : ''}}\"></div>\n"
    "        <span class=\"truncate {{_global.templateSettings?.branding?.logo_dark_url ? 'dark:hidden' : ''}}\">이름</span>\n"
    '        <div data-ref="mobile_header_logo_dark" data-if="{{!!_global.templateSettings?.branding?.logo_dark_url}}" class="hidden dark:block min-w-0"></div>\n'
)
LAYOUT = (
    "  <!-- 로그인 사용자 — initGlobal 로 _global.currentUser 에 올라간다 -->\n"
    '  <data-source id="current_user"/>\n'
    '    <header data-type="composite" data-ref="desktop_header" boards="{{boards.data ?? []}}" maxVisibleBoards="5"/>\n'
    + '      <a href="/" data-ref="mobile_header_left" class="justify-start flex items-center">\n'
    + MOBILE_LOGO
    + '      </a>\n      <div data-ref="mobile_header_right" class="flex items-center gap-1 shrink-0"></div>\n'
    + ah.DRAWER_MENU_START + " 를 거른 계산값(siteMenu) 순서대로 그린다 -->\n"
    + ah.DRAWER_SHOP_OLD
    + "          <a data-if=\"{{item.kind === 'coupons' &amp;&amp; true}}\" href=\"/shop/coupons\"></a>\n"
    + '    <div data-ref="main_content_area" class="flex-1">\n'
    '      <container data-type="layout" data-ref="page_top" data-slot="page_top" class="g7-page-top w-full"/>\n'
    "    </div>\n"
    '<footer data-ref="footer" documentAvailability="{{pageAvailability?.data?.items ?? null}}">\n</footer>\n'
)
COMPONENTS = '{"components": {"basic": [], "composite": [{"name": "Header", "type": "composite"}, {"name": "Footer", "type": "composite"}]}}'
NESTING = '{"draggable": ["Div"], "containers": {"Div": {"accepts": ["Div", "Footer", "Header", "SlotContainer"]}, "Nav": {"accepts": ["A"]}}}'
INDEX = "export { default as Header } from './Header';\n\nexport const compositeComponents = {\n  Header: () => import('./Header'),\n};\n"
STYLE = ".g7-site-header {\n  transition: none;\n}\n"


@pytest.fixture
def template(tmp_path: Path) -> Path:
    root = tmp_path / "acme-clinic"
    for relative, content in (
        (ah.HEADER_FILE, HEADER),
        (ah.FOOTER_FILE, FOOTER),
        (ah.LAYOUT_FILE, LAYOUT),
        (ah.STYLE_FILE, STYLE),
        (ah.COMPONENTS_FILE, COMPONENTS),
        (ah.COMPOSITE_INDEX, INDEX),
        (ah.NESTING_FILE, NESTING),
        (Path("template.json"), "{}"),
    ):
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(content, encoding="utf-8")
    return root


def read(template: Path, relative: Path) -> str:
    return (template / relative).read_text(encoding="utf-8")


def test_header_drops_old_parts_and_keeps_the_members_block(template):
    ah.apply_one_row_header(template)

    header = read(template, ah.HEADER_FILE)

    for gone in ("OLD_STATE", "OLD_MENU_RENDER", "OLD_LANGUAGE", "OldSearchBar", "OldLanguage", "OldGuest", "OldTabs", "maxVisibleBoards", "(옛 그림)"):
        assert gone not in header
    for kept in ("<ThemeToggle />", "<Cart />", "<Member />", "<Skeleton />", "useHeaderOverlayController();", "const handleLogout = async"):
        assert header.count(kept) == 1
    assert header.count("<HeaderMegaMenu") == 1
    assert header.count("export default Header;") == 1
    assert header.count("return (\n    <HeaderBasic") == 1


def test_header_puts_search_before_theme_and_members_before_guests(template):
    ah.apply_one_row_header(template)

    header = read(template, ah.HEADER_FILE)
    order = [header.index(mark) for mark in ("header-search-toggle", "<ThemeToggle />", "<Member />", "auth.login", "header-search-panel")]

    assert order == sorted(order)


def test_footer_gets_order_lookup_currency_and_language(template):
    ah.apply_one_row_header(template)

    footer = read(template, ah.FOOTER_FILE)

    assert "import LanguageMenu from './LanguageMenu';" in footer
    assert footer.index("loggedIn?: boolean;") < footer.index("/** 추가 CSS 클래스 */")
    assert footer.index("loggedIn = false,") < footer.index("const orderLookupPath")
    assert footer.count('data-testid="footer-powered-by"') == 1
    for added in ("footer-order-lookup", "header_currency_slot_footer", "<LanguageMenu "):
        assert added in footer
    # 통화 목록은 머리용이라 아래로 열린다 — 페이지 맨 아래인 꼬리에서는 위로 열어야 화면 안에 보인다
    css = read(template, ah.STYLE_FILE)
    rule = css[css.index('#header_currency_slot_footer [class~="ecommerce:top-full"]'):]
    assert "bottom: 100%;" in rule[: rule.index("}")]


def test_footer_marks_groups_links_brand_and_bottom_for_the_korean_layout(template):
    ah.apply_one_row_header(template)

    footer = read(template, ah.FOOTER_FILE)

    for _, new in ah.FOOT_MARKS:
        assert footer.count(new) == 1
    for mark in ("data-footer-group=", "data-footer-link=", "data-footer-brand", "data-footer-bottom", "return [{ key, label, href }];"):
        assert mark in footer
    # 업종 등록번호 한 줄 — 이름표와 번호가 둘 다 있을 때만 그린다
    assert "registration_label?: string | null;" in footer
    assert "key: 'registration', label: text(info.registration_label), value: text(info.registration_label) ? text(info.registration_number) : ''" in footer
    assert "footer:has([data-footer-brand])" in read(template, ah.STYLE_FILE)


def test_footer_box_starts_on_the_same_line_as_the_header_and_body_at_every_width(template, base):
    # 원본 꼬리는 640~1023px 에서 px-6 이라, px-4 인 휴대폰 머리·본문 상자(_user_base 의 main_content)보다 8px 안쪽에서
    # 시작했다(768 에서 로고·본문 16, 꼬리 24). 1024 이상은 데스크톱 머리와 같은 도움 함수(px-8)를 그대로 쓴다
    original = "${containerPaddingClass(width)} py-12"
    aligned = "max-w-7xl mx-auto ${isDesktop ? containerPaddingClass(width) : 'px-4'} py-12"

    ah.apply_one_row_header(template)
    footer = read(template, ah.FOOTER_FILE)

    assert original not in footer
    assert footer.count(aligned) == 1
    (template / ah.FOOTER_FILE).write_text(footer.replace(aligned, "max-w-7xl mx-auto px-6 py-12"), encoding="utf-8")
    assert ah.apply_one_row_header(template, update=True, base=base) == [ah.FOOTER_FILE.as_posix()]
    assert read(template, ah.FOOTER_FILE).count(aligned) == 1


def test_layout_passes_company_info_from_settings_unless_the_shop_draws_its_own(template):
    ah.apply_one_row_header(template)

    layout = read(template, ah.LAYOUT_FILE)
    block = layout[layout.index('<prop name="businessInfo">'):]

    assert layout.count('<prop name="businessInfo">') == 1
    assert block.index("</prop>") < block.index("</footer>")
    for name in ("company_name", "ceo_name", "base_address", "business_number", "phone", "email", "registration_label", "registration_number"):
        assert f'<field name="{name}"' in block
    assert "show_business_footer !== false" in block and "_global.templateSettings?.footer?.corp_number" in block


def test_settings_get_company_fields_and_labels_but_keep_what_the_theme_has(template):
    (template / ah.SETTINGS_FILE).parent.mkdir(parents=True, exist_ok=True)
    (template / ah.SETTINGS_FILE).write_text(SETTINGS, encoding="utf-8")
    ko = template / "lang" / "partial" / "ko" / "settings.json"
    ko.parent.mkdir(parents=True, exist_ok=True)
    ko.write_text(json.dumps({"footer": {"copyright": {"label": "저작권 문구"}}}, ensure_ascii=False), encoding="utf-8")

    ah.apply_one_row_header(template)

    settings = json.loads(read(template, ah.SETTINGS_FILE))
    fields = settings["schema"]["footer"]
    assert list(fields)[0] == "copyright"
    assert {"corp_name", "corp_ceo", "corp_address", "corp_number", "cs_phone", "cs_email", "corp_reg_label", "corp_reg_number"} <= set(fields)
    assert fields["cs_email"]["type"] == "email" and fields["corp_name"]["type"] == "multilingual"
    assert settings["defaults"]["footer"]["cs_phone"] == "02-000-0000"
    labels = json.loads(ko.read_text(encoding="utf-8"))["footer"]
    assert labels["copyright"] == {"label": "저작권 문구"} and labels["business"]["company_name"] == "상호"
    merged = read(template, ah.SETTINGS_FILE)
    assert ah.merge_settings(merged) == merged


def test_original_footer_test_now_checks_the_company_info_is_never_drawn_twice(template):
    test_file = template / ah.SETTINGS_TEST_FILE
    test_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.write_text(f"it('x', () => {{\n{ah.SETTINGS_TEST_OLD}}});\n", encoding="utf-8")

    ah.apply_one_row_header(template)

    text = test_file.read_text(encoding="utf-8")
    assert ah.SETTINGS_TEST_OLD not in text and text.count(ah.SETTINGS_TEST_NEW) == 1
    assert ah.swap_test(text, ah.SETTINGS_TEST_OLD, ah.SETTINGS_TEST_NEW, "") == text


def test_original_width_test_now_expects_the_footer_margin_the_tool_writes(template, base):
    test_file = template / ah.WIDTH_TEST_FILE
    test_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.write_text(f"const CASES = [\n  {{\n{ah.WIDTH_TEST_OLD}  }},\n  {{ expectAt: padding }},\n];\n", encoding="utf-8")

    ah.apply_one_row_header(template)

    text = test_file.read_text(encoding="utf-8")
    assert ah.WIDTH_TEST_NEW in text and ah.WIDTH_TEST_OLD not in text
    assert "{ expectAt: padding }" in text
    assert ah.apply_one_row_header(template, update=True, base=base) == []


def test_layout_passes_locale_shop_and_login_to_the_footer(template):
    ah.apply_one_row_header(template)

    layout = read(template, ah.LAYOUT_FILE)

    assert 'documentAvailability="{{pageAvailability?.data?.items ?? null}}" availableLocales="{{$locales}}"' in layout
    assert layout.rstrip().endswith("</footer>")
    assert layout.index('data-ref="sub_page_header"') < layout.index('data-ref="page_top"')
    assert "loggedIn=" in layout


def test_style_and_new_components_are_added(template):
    changed = ah.apply_one_row_header(template)

    assert ".g7-header-open" in read(template, ah.STYLE_FILE)
    for name in ah.NEW_COMPONENTS:
        assert (template / ah.COMPONENT_DIR / name).is_file()
    for name, directory in ah.NEW_TESTS.items():
        assert (template / directory / name).is_file()
    assert len(changed) == 7 + len(ah.NEW_COMPONENTS) + len(ah.NEW_TESTS)


def test_mypage_summary_keys_are_added_but_theme_keys_kept(template):
    ko = template / "lang" / "partial" / "ko" / "mypage.json"
    en = template / "lang" / "partial" / "en" / "mypage.json"
    ko.parent.mkdir(parents=True, exist_ok=True)
    en.parent.mkdir(parents=True, exist_ok=True)
    ko.write_text(json.dumps({"title": "마이페이지"}, ensure_ascii=False), encoding="utf-8")
    en.write_text(json.dumps({"summary": {"greeting": "Hi, {{name}}"}}), encoding="utf-8")

    changed = ah.apply_one_row_header(template)

    assert "lang/partial/ko/mypage.json" in changed and "lang/partial/en/mypage.json" not in changed
    ko_data = json.loads(ko.read_text(encoding="utf-8"))
    assert ko_data["title"] == "마이페이지" and ko_data["summary"]["greeting"] == "{{name}}님, 반가워요"
    assert json.loads(en.read_text(encoding="utf-8"))["summary"] == {"greeting": "Hi, {{name}}"}


def test_second_run_changes_nothing(template):
    ah.apply_one_row_header(template)
    before = read(template, ah.HEADER_FILE)

    assert ah.apply_one_row_header(template) == []
    assert read(template, ah.HEADER_FILE) == before


def test_dry_run_writes_nothing(template):
    changed = ah.apply_one_row_header(template, dry_run=True)

    assert len(changed) == 7 + len(ah.NEW_COMPONENTS) + len(ah.NEW_TESTS)
    assert read(template, ah.HEADER_FILE) == HEADER
    assert not (template / ah.COMPONENT_DIR / "HeaderMegaMenu.tsx").exists()


def test_old_language_tests_are_removed_and_the_style_block_is_marked(template):
    stale = template / ah.TEST_DIR / ah.REMOVED_TESTS[0]
    stale.parent.mkdir(parents=True, exist_ok=True)
    stale.write_text("// 머리의 언어 메뉴를 보던 옛 시험", encoding="utf-8")

    changed = ah.apply_one_row_header(template)

    style = read(template, ah.STYLE_FILE)
    assert not stale.exists()
    assert f"{ah.TEST_DIR.as_posix()}/{ah.REMOVED_TESTS[0]} (삭제)" in changed
    assert style.startswith(STYLE.rstrip("\n"))
    assert style.index("g7-harness:one-row-header:begin") < style.index(".g7-header-open") < style.index("g7-harness:one-row-header:end")


@pytest.fixture
def base(tmp_path: Path) -> Path:
    root = tmp_path / "oldco-basic"
    for relative, content in ((ah.HEADER_FILE, HEADER), (ah.FOOTER_FILE, FOOTER)):
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(content, encoding="utf-8")
    return root


def test_update_restores_hand_broken_files_from_the_base_and_current_assets(template, base):
    ah.apply_one_row_header(template)
    fresh_header, fresh_style = read(template, ah.HEADER_FILE), read(template, ah.STYLE_FILE)
    (template / ah.HEADER_FILE).write_text(fresh_header.replace("<HeaderMegaMenu", "<HeaderMegaMenu data-old"), encoding="utf-8")
    (template / ah.STYLE_FILE).write_text(fresh_style.replace(".g7-header-open", ".g7-header-open-old") + "\n.mine { color: red; }\n", encoding="utf-8")
    (template / ah.COMPONENT_DIR / "HeaderMegaMenu.tsx").write_text("// 옛 판", encoding="utf-8")

    changed = ah.apply_one_row_header(template, update=True, base=base)

    assert sorted(changed) == ["src/components/composite/Header.tsx", "src/components/composite/HeaderMegaMenu.tsx", "src/styles/main.css"]
    assert read(template, ah.HEADER_FILE) == fresh_header
    style = read(template, ah.STYLE_FILE)
    assert ".g7-header-open-old" not in style
    assert style.rstrip().endswith(".mine { color: red; }")
    assert ah.apply_one_row_header(template, update=True, base=base) == []


def test_update_replaces_edited_footer_values_instead_of_adding_a_second_set(template, base):
    # 꼬리 태그의 쇼핑몰 값을 손으로 바꾼 테마에 --update 를 돌리면 옛 값이 남은 채 네 속성이 한 벌 더 들어갔다
    ah.apply_one_row_header(template)
    clean = read(template, ah.LAYOUT_FILE)
    edited = clean.replace('loggedIn="', 'loggedIn="{{false}}" data-shop="mine" data-old="', 1)
    assert edited != clean
    (template / ah.LAYOUT_FILE).write_text(edited, encoding="utf-8")

    ah.apply_one_row_header(template, update=True, base=base)

    footer = re.search(r"<footer[^\n]*", read(template, ah.LAYOUT_FILE)).group(0)
    for name in ("availableLocales", "currentLocale", "shopEnabled", "loggedIn"):
        assert footer.count(f' {name}="') == 1, name
    assert 'loggedIn="{{false}}"' not in footer
    assert 'data-shop="mine"' in footer


def test_update_needs_an_applied_template_a_base_and_the_style_markers(template, base):
    with pytest.raises(ah.ApplyError):
        ah.apply_one_row_header(template, update=True, base=base)
    ah.apply_one_row_header(template)
    with pytest.raises(ah.ApplyError):
        ah.apply_one_row_header(template, update=True)
    style = read(template, ah.STYLE_FILE)
    (template / ah.STYLE_FILE).write_text(style.replace("g7-harness:one-row-header:begin", "legacy"), encoding="utf-8")
    header = read(template, ah.HEADER_FILE)

    with pytest.raises(ah.ApplyError) as error:
        ah.apply_one_row_header(template, update=True, base=base)

    assert "표식" in str(error.value)
    assert read(template, ah.HEADER_FILE) == header


def test_sub_page_header_is_registered_once_for_layout_tags(template, base):
    ah.apply_one_row_header(template)

    components = json.loads(read(template, ah.COMPONENTS_FILE))
    names = [item["name"] for item in components["components"]["composite"]]
    index = read(template, ah.COMPOSITE_INDEX)
    assert names == ["Header", "SubPageHeader", "Footer"]
    assert "export { default as SubPageHeader } from './SubPageHeader';" in index
    assert "  SubPageHeader: () => import('./SubPageHeader')," in index
    assert (template / ah.COMPONENT_DIR / "SubPageHeader.tsx").is_file()

    ah.apply_one_row_header(template, update=True, base=base)
    assert read(template, ah.LAYOUT_FILE).count('data-ref="sub_page_header"') == 1
    assert [item["name"] for item in json.loads(read(template, ah.COMPONENTS_FILE))["components"]["composite"]].count("SubPageHeader") == 1
    assert read(template, ah.COMPOSITE_INDEX).count("SubPageHeader: () =>") == 1


def test_logos_are_marked_once_so_the_banner_decides_which_one_shows(template, base):
    ah.apply_one_row_header(template)

    header, layout, style = (read(template, path) for path in (ah.HEADER_FILE, ah.LAYOUT_FILE, ah.STYLE_FILE))
    for text in (header, layout):
        assert text.count("'g7-logo-base dark:hidden'") == 2
        assert text.count("g7-logo-dark hidden dark:block") == 1
    assert 'html[data-header-overlay-active="dark"] .g7-site-header:not(.g7-header-open) .g7-logo-dark' in style
    assert ah.apply_one_row_header(template, update=True, base=base) == []


def test_update_marks_the_mobile_logos_of_a_theme_made_before_the_rule(template, base):
    ah.apply_one_row_header(template)
    current = read(template, ah.LAYOUT_FILE)
    (template / ah.LAYOUT_FILE).write_text(current.replace("g7-logo-base ", "").replace("g7-logo-dark ", ""), encoding="utf-8")

    assert ah.apply_one_row_header(template, update=True, base=base) == [ah.LAYOUT_FILE.as_posix()]
    assert read(template, ah.LAYOUT_FILE) == current


def test_layout_without_a_dark_logo_is_kept_but_a_changed_logo_line_stops():
    assert ah.mark_mobile_header("<header></header>") == "<header></header>"

    with pytest.raises(ah.ApplyError):
        ah.mark_mobile_header(MOBILE_LOGO.replace("hidden dark:block min-w-0", "hidden dark:flex"))


def test_logo_link_and_right_buttons_are_marked_for_their_hover_shape(template, base):
    ah.apply_one_row_header(template)

    current = read(template, ah.LAYOUT_FILE)
    for text in (read(template, ah.HEADER_FILE), current):
        assert text.count('"g7-header-logo ') == 1
        assert text.count('"g7-header-actions ') == 1

    # 표식이 생기기 전에 만든 테마도 갱신하면 같은 레이아웃이 된다
    older = current.replace("g7-header-logo ", "").replace("g7-header-actions ", "")
    (template / ah.LAYOUT_FILE).write_text(older, encoding="utf-8")
    assert ah.apply_one_row_header(template, update=True, base=base) == [ah.LAYOUT_FILE.as_posix()]
    assert read(template, ah.LAYOUT_FILE) == current


def test_a_changed_mobile_header_stops_instead_of_losing_the_hover_marks():
    with pytest.raises(ah.ApplyError):
        ah.mark_mobile_header('<div data-ref="mobile_header_right" id="x" class="flex"></div>')


def test_header_passes_shop_categories_to_the_menu(template):
    ah.apply_one_row_header(template)

    header = read(template, ah.HEADER_FILE)
    assert "  shopCategories?: MenuCategory[];\n" in header
    assert "  boards = [],\n  shopCategories = [],\n" in header
    assert "categories: shopCategories," in header
    assert "type MenuCategory" in header


def test_layout_loads_shop_categories_once_and_the_drawer_unfolds_them(template, base):
    ah.apply_one_row_header(template)

    layout = read(template, ah.LAYOUT_FILE)
    assert layout.index('id="menu_categories"') < layout.index('<data-source id="current_user"/>')
    assert 'boards="{{boards.data ?? []}}" shopCategories="' in layout
    assert 'data-ref="mobile_drawer_shop_group_{{itemIndex}}"' in layout
    assert ah.DRAWER_SHOP_OLD not in layout

    ah.apply_one_row_header(template, update=True, base=base)
    again = read(template, ah.LAYOUT_FILE)
    assert again.count('id="menu_categories"') == 1
    assert again.count("shopCategories=") == 1
    assert again.count("mobile_drawer_shop_group_") == 1
    assert again == layout


def test_update_brings_an_older_category_menu_up_to_the_current_fragments(template, base):
    ah.apply_one_row_header(template)
    current = read(template, ah.LAYOUT_FILE)
    older = (
        current.replace("!((menu_categories?.data ?? []).length &gt; 0)", "(menu_categories?.data ?? []).length === 0")
        .replace('label_key="$t:editor.data_source.categories"', 'label_key="old"')
        .replace("name: c.name_localized", "name: c.name")
    )
    (template / ah.LAYOUT_FILE).write_text(older, encoding="utf-8")

    ah.apply_one_row_header(template, update=True, base=base)

    assert read(template, ah.LAYOUT_FILE) == current


def div_accepts(template: Path) -> list:
    return json.loads(read(template, ah.NESTING_FILE))["containers"]["Div"]["accepts"]


def test_sub_page_header_may_sit_in_a_div_so_baking_does_not_warn(template, base):
    ah.apply_one_row_header(template)

    assert div_accepts(template) == ["Div", "Footer", "Header", "SubPageHeader", "SlotContainer"]
    assert json.loads(read(template, ah.NESTING_FILE))["containers"]["Nav"]["accepts"] == ["A"]

    ah.apply_one_row_header(template, update=True, base=base)
    assert div_accepts(template).count("SubPageHeader") == 1


def test_template_without_editor_nesting_rules_is_left_alone(template):
    (template / ah.NESTING_FILE).unlink()

    changed = ah.apply_one_row_header(template)

    assert ah.NESTING_FILE.as_posix() not in changed
    assert not (template / ah.NESTING_FILE).exists()


def test_missing_marker_stops_before_any_file_is_written(template):
    (template / ah.FOOTER_FILE).write_text(FOOTER.replace("footer.powered_by", "footer.renamed"), encoding="utf-8")

    with pytest.raises(ah.ApplyError) as error:
        ah.apply_one_row_header(template)

    assert "Footer.tsx" in str(error.value)
    assert read(template, ah.HEADER_FILE) == HEADER
    assert read(template, ah.STYLE_FILE) == STYLE


def test_folder_without_manifest_is_rejected(tmp_path):
    with pytest.raises(ah.ApplyError):
        ah.apply_one_row_header(tmp_path)


def test_main_reports_failure_with_exit_code_one(template, capsys):
    (template / ah.LAYOUT_FILE).write_text("<footer></footer>", encoding="utf-8")

    assert ah.main([str(template)]) == 1
    assert "_user_base.g7.html" in capsys.readouterr().err


def test_every_fragment_the_tool_reads_exists():
    fragments = ah.load_fragments()

    for name in ("DIAGRAM", "STATE", "EFFECTS", "SEARCH_HANDLER", "RENDER_HEAD", "RENDER_TAIL", "GUEST",
                 "FOOTER_IMPORTS", "FOOTER_PROPS", "FOOTER_ARGS", "FOOTER_SETUP", "FOOTER_UTILITIES", "CSS", "LAYOUT_ATTRS"):
        assert fragments[name].strip()


def test_footer_bottom_controls_follow_the_footer_text_color(template):
    # 머리에서 꼬리 맨 아래 줄로 옮긴 통화·언어 단추는 자기 회색 글자를 가져서, 테마가 꼬리를 짙게 하면 묻혔다(대비 1.2)
    ah.apply_one_row_header(template)
    style = read(template, ah.STYLE_FILE)
    block = style[style.index("g7-harness:one-row-header:begin"):style.index("g7-harness:one-row-header:end")]

    assert re.search(r"footer \[data-footer-bottom\] button\s*\{[^}]*color:\s*inherit", block)
    assert re.search(r"footer \[data-footer-bottom\] button:hover\s*\{[^}]*currentColor", block)


def test_header_off_the_banner_takes_the_page_background_not_white(template):
    # 머리가 흰색으로 고정돼 미색 페이지 위에서 흰 띠로 떠 보였다. 휴대폰 머리(기본 레이아웃 것)도 같은 클래스라 함께 따른다
    ah.apply_one_row_header(template)
    style = read(template, ah.STYLE_FILE)
    block = style[style.index("g7-harness:one-row-header:begin"):style.index("g7-harness:one-row-header:end")]

    assert re.search(r"html:not\(\[data-header-overlay-active\]\) \.g7-site-header\s*\{[^}]*var\(--color-gray-50\)", block)
    assert re.search(r"html\.dark:not\(\[data-header-overlay-active\]\) \.g7-site-header\s*\{[^}]*var\(--color-gray-900\)", block)


def to_crlf(folder: Path) -> None:
    for path in folder.rglob("*"):
        if path.is_file() and path.suffix in {".css", ".json", ".tsx", ".ts", ".html"}:
            path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))


def test_files_saved_with_windows_line_endings_are_not_reported_as_edited(template, base):
    # 다른 에이전트가 Windows 에서 CRLF 로 저장한 테마를 검사가 「손으로 고쳤다」고 알려, --update 를 꺼리게 했다
    ah.apply_one_row_header(template)
    to_crlf(template)

    assert ah.apply_one_row_header(template, update=True, base=base, dry_run=True) == []


def test_currency_label_and_value_in_the_footer_do_not_stick_together(template):
    """1024px 미만에서 모듈은 「통화」와 「KRW」를 폭 전체 줄의 양 끝에 둔다. 꼬리에서는 줄이 글 폭뿐이라 둘이 붙는다."""
    ah.main([str(template)])
    css = (template / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    rule = css.index('#header_currency_slot_footer [data-testid="currency-switcher"]')

    assert "gap: 0.5rem" in css[rule : css.index("}", rule)]
    # 데스크톱의 단추는 모듈의 간격 그대로 둔다
    assert css[:rule].rstrip().endswith("@media (max-width: 1023.98px) {")


def test_header_draws_a_button_only_from_the_two_settings_and_hands_it_to_the_layout(template):
    ah.apply_one_row_header(template)

    header, layout = read(template, ah.HEADER_FILE), read(template, ah.LAYOUT_FILE)
    assert "  ctaLabel?: string;\n" in header and "  ctaHref?: string;\n" in header
    assert header.count('data-testid="header-cta"') == 1
    assert "ctaLabel=\"{{$localized(_global.templateSettings?.header?.cta_label ?? {}) ?? ''}}\"" in layout
    assert "ctaHref=\"{{_global.templateSettings?.header?.cta_href ?? ''}}\"" in layout


def test_drawer_gets_the_button_once_above_the_menu_and_update_repairs_it(template, base):
    ah.apply_one_row_header(template)
    current = read(template, ah.LAYOUT_FILE)
    assert current.count('data-ref="mobile_drawer_cta"') == 1
    assert current.index('data-ref="mobile_drawer_cta"') < current.index(ah.DRAWER_MENU_START)

    # 단추가 생기기 전에 만든 테마와, 옛 조각이 든 테마가 모두 지금의 조각으로 맞춰진다
    start, end = current.index(ah.DRAWER_CTA_START), current.index(ah.DRAWER_MENU_START)
    without = ah.HEADER_CTA_PATTERN.sub("", current[:start] + current[end:])
    assert "cta" not in without
    for older in (without, current.replace('data-ref="mobile_drawer_cta"', 'data-ref="mobile_drawer_cta" data-old=""')):
        (template / ah.LAYOUT_FILE).write_text(older, encoding="utf-8")
        ah.apply_one_row_header(template, update=True, base=base)
        assert read(template, ah.LAYOUT_FILE) == current


def test_settings_get_the_button_fields_empty_and_keep_what_the_theme_wrote(template):
    settings = json.loads(SETTINGS)
    settings["schema"]["header"] = {"menu": {"type": "menu"}}
    settings["defaults"]["header"] = {"menu": [], "cta_href": "/#apply"}

    merged = json.loads(ah.merge_settings(json.dumps(settings, ensure_ascii=False)))

    fields, defaults = merged["schema"]["header"], merged["defaults"]["header"]
    assert list(fields) == ["menu", "cta_label", "cta_href"]
    # link 칸은 사이트 안 경로와 http(s) 주소만 서버가 받는다(실행 스킴은 저장되지 않는다)
    assert fields["cta_label"]["type"] == "multilingual" and fields["cta_href"]["type"] == "link"
    assert defaults == {"menu": [], "cta_href": "/#apply", "cta_label": {}}
    for lang in ("ko", "en"):
        assert {"label", "hint"} <= set(ah.SETTINGS_LANG_KEYS[lang]["header"]["cta_label"])
        assert {"label", "hint"} <= set(ah.SETTINGS_LANG_KEYS[lang]["header"]["cta_href"])


def test_member_name_gives_way_to_the_button_on_narrow_desktops_but_stays_for_screen_readers(template):
    """1024px 에서 회원 이름까지 두면 메뉴 다섯이 잘렸다(실측 66px). 아바타만 남기고 이름은 낭독기에만 준다."""
    ah.apply_one_row_header(template)
    css = read(template, ah.STYLE_FILE)
    rule = css.index('.g7-site-header:has([data-testid="header-cta"]) [data-testid="header-user-name"]')

    assert "clip-path: inset(50%)" in css[rule : css.index("}", rule)]
    assert css[:rule].rstrip().endswith("@media (max-width: 1279.98px) {")
