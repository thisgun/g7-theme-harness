"""apply_body 시험 — 기본 템플릿의 표식 문장만 가진 작은 본보기 두 벌(기본, 복제)로 본다."""

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import apply_body as ab  # noqa: E402

CARD = """import React from 'react';

/**
 * rating_avg(0~5)를 0.5 단위로 반올림
 */
const getStarTypes = () => [];

/** 카드 위 둥근 단추 공통 모양 */
const ACTION_BUTTON_CLASS = 'x';

const Actions = () => (
    <Div data-card-actions="" className="absolute top-2 right-2 z-10 flex flex-col gap-2">
    </Div>
);

const ProductCard = ({ product, className = '' }) => {
  const hasDiscount = product.discount_rate && product.discount_rate > 0;
  const cardClassName = `old ${className}`;
  const content = <>old</>;

  // 상세로 가는 카드는 링크 — 끝
  return content;
};
"""

CARD_TEST = """describe('ProductCard', () => {
  describe('별점 (rating_avg / review_count)', () => {
    it('old stars', () => {});
  });

  describe('다중 통화 표시 (선택 통화 환산)', () => {});
});
"""


ERROR_LINE = '<span class="text-sm font-medium {color}">$t:shop.cart.not_on_sale</span>'


def discount_file(expression: str, color: str = "text-red-600 dark:text-red-400") -> str:
    """할인율 줄과, 같은 색을 쓰는 오류 문구 줄이 든 조각."""
    return (
        "<partial>\n"
        f'  <span class="text-lg font-bold {color}">{expression}</span>\n'
        f"  {ERROR_LINE.format(color=color)}\n"
        "</partial>\n"
    )


MYPAGE_TABS = (
    "<partial>\n"
    '  <tab-navigation data-type="composite" data-ref="mypageTabNavigation" hiddenTabIds="{{[]}}">\n'
    '    <prop name="tabs">\n'
    + "".join(f'      <item id="{tab}" href="/mypage/{tab}" label="$t:mypage.tabs.{tab}"/>\n' for tab in (
        "profile", "board", "scrap", "orders", "claims", "mileage", "coupons", "reviews", "activity", "wishlist", "addresses", "notifications", "inquiries"))
    + "    </prop>\n"
    "  </tab-navigation>\n"
    "</partial>\n"
)


def write(folder: Path, relative: Path | str, text: str) -> None:
    target = folder / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def make_template(folder: Path) -> Path:
    write(folder, "template.json", "{}")
    write(folder, ab.CARD_FILE, CARD)
    write(folder, ab.CARD_TEST_FILE, CARD_TEST)
    write(folder, ab.BOARD_LIST_FILE, "<partial>old list</partial>\n")
    write(folder, ab.GALLERY_FILE, "<partial>old gallery</partial>\n")
    write(folder, ab.WEBZINE_FILE, "<partial>old cards</partial>\n")
    for lang in ("ko", "en"):
        write(folder, ab.LANG_FILE.format(lang=lang), json.dumps({"write": "글쓰기"}, ensure_ascii=False))
        write(folder, ab.SHOP_LANG_FILE.format(lang=lang), json.dumps({"cart": {"title": "장바구니"}}, ensure_ascii=False))
        write(folder, ab.MYPAGE_LANG_FILE.format(lang=lang), json.dumps({"tabs": {"profile": "내 정보"}}, ensure_ascii=False))
    write(folder, ab.MYPAGE_TABS_FILE, MYPAGE_TABS)
    files = show_files()
    for relative, expression in ab.DISCOUNT_RATES:
        files[relative] = files.get(relative, "") + discount_file(expression)
    for relative, text in files.items():
        write(folder, relative, text)
    write(folder, ab.STYLE_FILE, "@import 'tailwindcss';\n")
    write(folder, ab.SAFELIST_FILE, "/* safelist */\nw-64 hidden\n")
    for relative, old, _ in ab.TEST_SWAPS:
        write(folder, relative, f"{ab.originals(old)[0]}\n")
    return folder


def show_files() -> dict:
    """글 보기 조각의 본보기 — 바꿀 옛 글을 줄마다 하나씩 담는다."""
    files: dict = {}
    for relative, old, _ in ab.RESTYLES:
        files[relative] = files.get(relative, "<partial>\n") + f"  {ab.originals(old)[0]}\n"
    return {relative: text + "</partial>\n" for relative, text in files.items()}


@pytest.fixture
def folders(tmp_path: Path) -> tuple:
    base = make_template(tmp_path / ab.BASE_NAME)
    template = make_template(tmp_path / "acme-shop")
    return template, base


def read(folder: Path, relative) -> str:
    return (folder / relative).read_text(encoding="utf-8")


def mypage_tabs(template: Path) -> list:
    return re.findall(r'<item[^>]*\bid="(\w+)"[^>]*\bgroup="\$t:mypage\.groups\.(\w+)"', read(template, ab.MYPAGE_TABS_FILE))


def test_mypage_menu_is_grouped_into_shopping_activity_and_account(folders):
    template, _ = folders
    ab.apply_body(template)

    tabs = mypage_tabs(template)
    ids = [tab for tab, _ in tabs]
    assert tabs == [
        ("orders", "shopping"), ("claims", "shopping"), ("mileage", "shopping"), ("coupons", "shopping"),
        ("wishlist", "shopping"), ("reviews", "shopping"), ("inquiries", "shopping"),
        ("board", "activity"), ("scrap", "activity"), ("activity", "activity"),
        ("profile", "account"), ("addresses", "account"), ("notifications", "account"),
    ]
    assert ids.index("claims") == ids.index("orders") + 1
    assert ids.index("orders") < ids.index("mileage") < ids.index("wishlist")
    assert ids.index("scrap") == ids.index("board") + 1
    assert 'hiddenTabIds="{{[]}}"' in read(template, ab.MYPAGE_TABS_FILE)
    assert json.loads(read(template, ab.MYPAGE_LANG_FILE.format(lang="ko")))["groups"]["account"] == "회원 정보"
    assert "group?: string;" in read(template, ab.TAB_FILE)
    assert ab.apply_body(template) == []


def test_product_rail_draws_no_heading_without_a_title(folders):
    template, _ = folders
    ab.apply_body(template)

    rail = read(template, ab.RAIL_FILE)
    assert "{title ? (" in rail
    assert "justify-end" in rail
    assert ab.apply_body(template) == []


def test_discount_rates_take_the_point_color_but_error_messages_keep_theirs(folders):
    template, _ = folders
    ab.apply_body(template)

    for relative, expression in ab.DISCOUNT_RATES:
        text = read(template, relative)
        assert f'<span class="text-lg font-bold text-sale-600 dark:text-sale-400">{expression}</span>' in text
        assert ERROR_LINE.format(color="text-red-600 dark:text-red-400") in text


def test_discount_rate_recolored_by_the_theme_is_brought_to_the_point_color(folders):
    template, _ = folders
    relative, expression = ab.DISCOUNT_RATES[0]
    write(template, relative, show_files().get(relative, "") + discount_file(expression, color="text-sale-600 dark:text-red-400"))

    ab.apply_body(template)

    text = read(template, relative)
    assert f'<span class="text-lg font-bold text-sale-600 dark:text-sale-400">{expression}</span>' in text
    assert ERROR_LINE.format(color="text-sale-600 dark:text-red-400") in text
    assert ab.apply_body(template) == []


def test_sale_color_falls_back_to_the_point_color_unless_the_theme_sets_it(folders):
    template, _ = folders
    ab.apply_body(template)

    style = read(template, ab.STYLE_FILE)
    default = style[style.index("@theme default {") :]
    default = default[: default.index("}")]
    assert "--color-sale-600: var(--color-blue-600);" in default
    assert "--color-sale-400: var(--color-blue-400);" in default
    assert "text-sale-600 dark:text-sale-400" in read(template, ab.CARD_FILE)


def primary_tokens(style: str) -> dict:
    """브라우저가 쓰는 마지막 값"""
    return dict(re.findall(r"--color-(primary-\d+):\s*([^;]+);", style))


ORIGINAL_PRIMARY = "@theme {\n  --color-primary-50: #eff6ff;\n  --color-primary-600: #2563eb;\n  --color-primary-950: #172554;\n}\n"


def test_screens_that_use_the_primary_color_follow_the_theme_color(folders):
    # 비밀번호 변경·찾기, 오류 화면, 수신 거부의 단추는 원본의 primary 파랑을 쓴다 — 잇지 않으면 그 화면만 파랗게 남는다
    template, _ = folders
    write(template, ab.STYLE_FILE, ORIGINAL_PRIMARY + read(template, ab.STYLE_FILE))
    ab.apply_body(template)

    tokens = primary_tokens(read(template, ab.STYLE_FILE))
    assert tokens["primary-600"] == "var(--color-blue-600)" and tokens["primary-50"] == "var(--color-blue-50)" and tokens["primary-950"] == "var(--color-blue-950)"
    assert ab.apply_body(template) == []


def test_a_primary_color_the_theme_chose_itself_is_kept(folders):
    template, _ = folders
    write(template, ab.STYLE_FILE, ORIGINAL_PRIMARY + "@theme { --color-primary-600: #7a4b1e; }\n" + read(template, ab.STYLE_FILE))
    ab.apply_body(template)

    tokens = primary_tokens(read(template, ab.STYLE_FILE))
    assert tokens["primary-600"] == "#7a4b1e" and tokens["primary-50"] == "var(--color-blue-50)"  # 정하지 않은 단계만 잇는다


def test_missing_discount_rate_stops_before_any_file_is_written(folders):
    template, _ = folders
    relative, _ = ab.DISCOUNT_RATES[-1]
    write(template, relative, "<partial>할인율 없음</partial>\n")
    card = read(template, ab.CARD_FILE)

    with pytest.raises(ab.ApplyError) as error:
        ab.apply_body(template)

    assert relative.name in str(error.value)
    assert read(template, ab.CARD_FILE) == card


def test_card_is_rebuilt_from_base_with_korean_layout(folders):
    template, _ = folders
    changed = ab.apply_body(template)
    card = read(template, ab.CARD_FILE)
    assert ab.CARD_FILE.as_posix() in changed
    assert ab.CARD_SIGN in card
    assert "getStarTypes" not in card
    assert "(product.discount_rate ?? 0) > 0" in card
    assert "aspect-square z-10 flex items-end justify-end" in card
    assert "// 상세로 가는 카드는 링크" in card


def test_card_draws_an_image_icon_when_the_product_has_no_photo(folders):
    # 원본 카드는 사진 주소가 없어도 <Img> 를 그려 깨진 그림의 대체 글이 보였다
    template, _ = folders
    ab.apply_body(template)
    card = read(template, ab.CARD_FILE)
    test = read(template, ab.CARD_TEST_FILE)

    assert "product.thumbnail_url ? (" in card and "data-product-photo-missing" in card and '<Icon name="image"' in card
    assert "data-product-photo-missing" in test


def test_card_test_swaps_the_star_block(folders):
    template, _ = folders
    ab.apply_body(template)
    test = read(template, ab.CARD_TEST_FILE)
    assert "old stars" not in test
    assert "한국형 카드 — 별점과 할인율" in test
    assert "describe('다중 통화 표시" in test


def test_board_list_is_copied_from_asset(folders):
    template, _ = folders
    ab.apply_body(template)
    board = read(template, ab.BOARD_LIST_FILE)
    assert board == (ab.ASSET_DIR / ab.BOARD_LIST_ASSET).read_text(encoding="utf-8")
    assert "data-board-list=\"korean\"" in board


@pytest.mark.parametrize(
    "relative, mark, type_name, body",
    [
        (ab.GALLERY_FILE, "board-gallery", "갤러리형(gallery)", "data-board-gallery"),
        (ab.WEBZINE_FILE, "board-webzine", "카드형(card)", "data-board-webzine"),
    ],
)
def test_list_types_share_list_head_and_swap_the_table(folders, relative, mark, type_name, body):
    template, _ = folders
    ab.apply_body(template)
    text = read(template, relative)
    board = read(template, ab.BOARD_LIST_FILE)
    assert text.startswith(f"<!-- g7-harness:{mark}")
    assert text.count("<partial ") == 1 and type_name in text
    assert body in text and "data-board-table" not in text
    for shared in ("data-board-categories", "data-board-total", "data-board-search", "_write_button.g7.html"):
        assert shared in text and shared in board


def test_safelist_gets_only_missing_responsive_classes_once(folders):
    template, _ = folders
    ab.apply_body(template)
    safelist = read(template, ab.SAFELIST_FILE)
    begin = ab.MARK_BEGIN.format(name=ab.STYLE_MARK)
    block = safelist.split(begin)[1]
    assert safelist.startswith("/* safelist */\nw-64 hidden\n")
    assert "aspect-[4/3]" in block and "!whitespace-normal" in block
    assert " w-64 " not in f" {block.split('*/', 1)[1]} "
    assert ab.apply_body(template) == []
    assert read(template, ab.SAFELIST_FILE).count(begin) == 1


def test_cart_item_wraps_on_phones_so_the_subtotal_drops_below_the_details(folders):
    template, _ = folders
    ab.apply_body(template)

    item = read(template, ab.CART_ITEM_FILE)
    root = item.index('data-testid="cart-item"')
    assert item.index('<responsive on="mobile" class="flex flex-wrap', root) < item.index("<!-- 체크박스 -->")
    subtotal = item.index('<div class="flex flex-col items-end justify-center">')
    assert item.index('<responsive on="mobile" class="w-full flex', subtotal) < item.index("$t:shop.cart.subtotal")
    block = read(template, ab.SAFELIST_FILE).split(ab.MARK_BEGIN.format(name=ab.STYLE_MARK))[1]
    assert "flex-wrap" in block and "items-baseline" in block
    for relative in (ab.CART_ITEM_FILE, Path("layouts/partials/shop/_checkout_items.g7.html")):
        assert 'applied_shipping_policy}}" class="flex flex-wrap items-center gap-x-2 gap-y-0.5 mt-1">' in read(template, relative)
    assert ab.apply_body(template) == []


def test_search_field_test_measures_the_new_search_spot(folders):
    template, _ = folders
    ab.apply_body(template)
    text = read(template, ab.SEARCH_TEST_FILE)
    assert "toContain('w-64')" in text and "'ml-auto'" not in text
    thumb = read(template, ab.THUMB_TEST_FILE)
    assert "includes('aspect-[4/3]')" in thumb and "includes('h-48')" not in thumb


def test_cart_and_checkout_get_order_steps_with_current_step(folders):
    template, _ = folders
    ab.apply_body(template)
    cart = read(template, ab.CART_LAYOUT)
    checkout = read(template, ab.CHECKOUT_LAYOUT)
    assert 'data-order-steps="1"' in cart and 'data-order-steps="2"' in checkout
    assert cart.index('aria-current="step"') < cart.index(">02<")
    assert checkout.index(">01<") < checkout.index('aria-current="step"') < checkout.index(">03<")
    assert json.loads(read(template, ab.SHOP_LANG_FILE.format(lang="ko")))["order_steps"]["label"] == "주문 단계"
    assert ab.apply_body(template) == []


def test_lang_keys_are_added_but_existing_ones_kept(folders):
    template, _ = folders
    write(template, ab.LANG_FILE.format(lang="en"), json.dumps({"list_total": "Total {{count}}"}))
    ab.apply_body(template)
    ko = json.loads(read(template, ab.LANG_FILE.format(lang="ko")))
    en = json.loads(read(template, ab.LANG_FILE.format(lang="en")))
    assert ko["list_total"] == "전체 {{count}}건" and ko["write"] == "글쓰기"
    assert en["list_total"] == "Total {{count}}"
    assert en["list_page"] == "Page {{current}} of {{last}}"


def test_second_run_changes_nothing(folders):
    template, _ = folders
    assert ab.apply_body(template)
    assert ab.apply_body(template) == []


def test_dry_run_writes_nothing(folders):
    template, _ = folders
    changed = ab.apply_body(template, dry_run=True)
    assert ab.CARD_FILE.as_posix() in changed
    assert read(template, ab.CARD_FILE) == CARD


def test_stops_without_writing_when_base_marker_is_missing(folders):
    template, base = folders
    write(base, ab.CARD_FILE, CARD.replace("  // 상세로 가는 카드는 링크", "  // 바뀐 문장"))
    with pytest.raises(ab.ApplyError, match="표식 문장"):
        ab.apply_body(template)
    assert read(template, ab.CARD_FILE) == CARD
    assert read(template, ab.BOARD_LIST_FILE) == "<partial>old list</partial>\n"


def test_refuses_an_already_converted_base(folders):
    template, base = folders
    ab.apply_body(base, base=template)
    with pytest.raises(ab.ApplyError, match="이미 바꾼 카드"):
        ab.apply_body(template, base=base)


def test_refuses_missing_base(tmp_path):
    template = make_template(tmp_path / "lonely")
    with pytest.raises(ab.ApplyError, match="기본 템플릿의 상품 카드가 없습니다"):
        ab.apply_body(template)


def test_post_view_boxes_become_flat_and_other_edits_stay(folders):
    template, _ = folders
    show = template / ab.SHOW_FILE
    show.write_text(show.read_text(encoding="utf-8") + "  <p>테마가 고친 줄</p>\n", encoding="utf-8")
    changed = ab.apply_body(template)
    text = read(template, ab.SHOW_FILE)
    assert ab.SHOW_FILE.as_posix() in changed
    assert 'data-post-view="korean"' in text
    assert "rounded-lg shadow" not in text
    assert "테마가 고친 줄" in text
    assert ab.FLAT_TOP in read(template, ab.COMMENT_FILE)
    assert ab.FLAT_TOP in read(template, ab.SIBLING_FILE)


def test_a_spot_an_earlier_tool_already_swapped_is_brought_to_the_current_text(folders):
    template, _ = folders
    relative, olds, new = next(swap for swap in ab.TEST_SWAPS if isinstance(swap[1], tuple))
    write(template, relative, f"{olds[-1]}\n")

    ab.apply_body(template)

    assert read(template, relative) == f"{new}\n"


def test_bundled_photo_src_follows_the_asset_url_mode(folders):
    template, _ = folders
    changed = ab.apply_body(template)
    text = read(template, ab.IMG_FILE)
    assert ab.IMG_FILE.as_posix() in changed
    assert "G7Core?.asset?.convertToCurrentMode?.(sited)" in text
    assert "'/api/templates/assets/'" in text
    assert "thumbUrl(sited, preset) : bundled;" in text


def test_post_view_stops_when_a_spot_is_gone(folders):
    template, _ = folders
    write(template, ab.REPLY_FILE, "<partial>달라진 답글 조각</partial>\n")
    with pytest.raises(ab.ApplyError, match="바꿀 자리를 찾지 못했습니다"):
        ab.apply_body(template)
    assert read(template, ab.CARD_FILE) == CARD


def test_write_form_gets_marked_css_once_and_centered_buttons(folders):
    template, _ = folders
    ab.apply_body(template)
    css = read(template, ab.STYLE_FILE)
    begin = ab.MARK_BEGIN.format(name=ab.STYLE_MARK)
    assert css.startswith("@import 'tailwindcss';")
    assert css.count(begin) == 1 and '[data-post-form="korean"]' in css
    assert "div:has(> #mypageTabNavigation)" in css
    assert 'data-post-form="korean"' in read(template, ab.FORM_FILE)
    assert "justify-center gap-3 pt-6" in read(template, ab.POST_FORM_FILE)
    assert ab.apply_body(template) == []
    assert read(template, ab.STYLE_FILE).count(begin) == 1


def test_product_detail_photo_summary_and_purchase_box_get_korean_markers(folders):
    template, _ = folders
    ab.apply_body(template)
    page = read(template, ab.PRODUCT_PAGE)
    assert 'data-product-detail="korean"' in page
    assert "data-product-gallery" in page and "data-product-summary" in page
    assert 'data-product-info="korean"' in read(template, ab.PRODUCT_INFO_FILE)
    assert 'data-purchase-card="korean"' in read(template, ab.PURCHASE_CARD_FILE)
    css = read(template, ab.STYLE_FILE)
    assert '[data-purchase-card="korean"]' in css and "[data-product-gallery]" in css
    assert ab.apply_body(template) == []


def test_checkout_form_column_gets_the_korean_table_marker(folders):
    template, _ = folders
    ab.apply_body(template)
    assert 'data-checkout-form="korean"' in read(template, ab.CHECKOUT_LAYOUT)
    css = read(template, ab.STYLE_FILE)
    assert '[data-checkout-form="korean"] > .card-plain' in css
    assert ab.apply_body(template) == []


def test_order_history_list_gets_the_korean_marker_and_css(folders):
    template, _ = folders
    ab.apply_body(template)
    assert 'data-order-list="korean"' in read(template, ab.ORDER_LIST_FILE)
    css = read(template, ab.STYLE_FILE)
    assert '[data-order-list="korean"]' in css and "[data-summary-count]::before" in css
    assert "#coupon_card_list" in css and "word-break: keep-all" in css[css.index("#coupon_card_list"):]
    assert '[id$="_search_field_select"]' in css  # 마이페이지 검색 줄 — 휴대폰에서 검색칸을 맨 위 한 줄로
    assert ab.apply_body(template) == []


def test_unread_count_stays_readable_on_the_gray_band_in_both_themes():
    # 밝은 띠에 맞춘 짙은 빨강이 어두운 화면에도 남아 짙은 회색 띠에 묻혔다. 두 테마의 띠 위에서 실제로 그려진 색을 잰다
    sync_api = pytest.importorskip("playwright.sync_api")
    css = (ab.ASSET_DIR / "body.css").read_text(encoding="utf-8")
    colors = {"gray-100": "#f3f4f6", "gray-800": "#1e2939", "red-400": "#ff6467", "red-600": "#e7000b", "red-700": "#c10007"}
    root = ":root{" + "".join(f"--color-{name}:{value};" for name, value in colors.items()) + "}"
    utilities = ".text-red-600{color:var(--color-red-600)} .dark .dark-red{color:var(--color-red-400)}"
    band = "<div data-notification-list='korean'><div><span class='text-red-600 dark-red'>안 읽음 3</span></div></div>"
    with sync_api.sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.set_content(f"<style>{root}{utilities}{css}</style>{band}")
        color = "() => getComputedStyle(document.querySelector('.text-red-600')).color"
        light = page.evaluate(color)
        page.evaluate("() => document.documentElement.classList.add('dark')")
        dark = page.evaluate(color)
        browser.close()

    assert light == "rgb(193, 0, 7)"
    assert dark == "rgb(255, 100, 103)"


def test_review_and_inquiry_lists_get_the_korean_rows(folders):
    template, _ = folders
    ab.apply_body(template)
    # 문의 목록에는 원본 이름이 없어 표식을 붙이고, 리뷰 목록은 원본 이름(review_card_list)으로 고른다
    assert 'data-inquiry-list="korean"' in read(template, ab.INQUIRY_LIST_FILE)
    css = read(template, ab.STYLE_FILE)
    assert "#review_card_list > [id^=\"review_card_\"]" in css
    assert '[data-inquiry-list="korean"]' in css
    assert ab.apply_body(template) == []


def test_address_and_notification_lists_get_the_korean_rows(folders):
    template, _ = folders
    ab.apply_body(template)
    # 알림 상자에는 원본 이름이 없어 표식을 붙이고, 배송지 카드는 원본 이름(data-testid)으로 고른다
    assert 'data-notification-list="korean"' in read(template, ab.NOTIFICATION_LIST_FILE)
    css = read(template, ab.STYLE_FILE)
    assert '[data-testid="address-card"]' in css
    assert '[data-notification-list="korean"]' in css
    assert ab.apply_body(template) == []


def test_extension_blue_and_gray_follow_the_theme_palette(folders):
    template, _ = folders
    ab.apply_body(template)
    css = read(template, ab.STYLE_FILE)
    # 사이트가 묶은 확장 CSS 는 층 없는 `:root` 로 테마 뒤에 불려 오므로, 한 단계 높은 선택자여야 이긴다
    assert "html:root {" in css
    # 쿠키 안내, 현금영수증·통화 선택·배송지 카드, 주소 찾기, 마케팅 동의 — 방문자 화면에서 확장 이름의 색을 쓰는 곳
    for name in ("gdpr", "ecommerce", "daumpostcode", "marketing"):
        for family in ("blue", "gray"):
            for step in (50, 100, 200, 300, 400, 500, 600, 700, 800, 900):
                assert f"--{name}-color-{family}-{step}: var(--color-{family}-{step}, oklch(" in css
    assert not re.search(r"--[a-z]+-color-red-\d+:", css)  # 오류 빨강처럼 뜻이 있는 색은 확장의 것 그대로(잇는 선언이 없다)
    assert ab.apply_body(template) == []


def test_extension_text_that_writes_its_gray_without_a_variable_also_follows_the_theme(folders):
    # 개인정보 동의 확장의 보조 글자는 회색 500 을 변수 없이 적는다 — 테마가 회색 바탕을 데우면 대비가 4.5 아래로 떨어졌다
    template, _ = folders
    ab.apply_body(template)
    css = read(template, ab.STYLE_FILE)
    assert "html .gdpr-text-muted { color: var(--color-gray-500, oklch(55.1% .027 264.364)); }" in css
    # 확장의 어두운 테마 규칙(명시도 0,2,0)보다 높아야 이긴다
    assert ("html[data-g7-color-scheme=dark] .gdpr-text-muted, html.dark .gdpr-text-muted "
            "{ color: var(--color-gray-400, oklch(70.7% .022 261.325)); }") in css
    assert ab.apply_body(template) == []


def test_extension_found_in_the_install_also_follows_the_theme_palette(tmp_path):
    bundled = tmp_path / "templates" / "_bundled"
    make_template(bundled / ab.BASE_NAME)
    template = make_template(bundled / "acme-shop")
    plugin = tmp_path / "plugins" / "acme-badge"
    (plugin / "dist" / "css").mkdir(parents=True)
    (plugin / "plugin.json").write_text(json.dumps({"assets": {"css": {"namespace": "acmebadge"}}}), encoding="utf-8")
    (plugin / "dist" / "css" / "plugin.css").write_text(":root,:host{--acmebadge-color-blue-600:oklch(54.6% .245 262.881)}", encoding="utf-8")

    ab.apply_body(template)

    assert "--acmebadge-color-blue-600: var(--color-blue-600, oklch(" in read(template, ab.STYLE_FILE)


def test_main_reports_failure_with_exit_code(tmp_path, capsys):
    assert ab.main([str(tmp_path / "nope")]) == 1
    assert "template.json" in capsys.readouterr().err


def test_files_saved_with_windows_line_endings_are_not_rewritten(folders):
    template, _ = folders
    ab.apply_body(template)
    for path in template.rglob("*"):
        if path.is_file() and path.suffix in {".css", ".json", ".tsx", ".ts", ".html"}:
            path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))

    assert ab.apply_body(template, dry_run=True) == []


def test_home_body_and_hero_text_start_on_the_header_line_with_one_gutter(folders):
    # 홈 본문이 공통 틀 본문 상자의 좌우 여백 안에 컨테이너 좌우 여백을 한 번 더 두어 머리 로고·꼬리보다 (데스크톱) 32px 안쪽에서
    # 시작했고(휴대폰에서는 글 칸이 좁아져 줄이 늘었다), 히어로 글 상자도 그 두 여백을 더한 값으로 맞춰져 있었다
    template, _ = folders
    home = template / ab.HOME_FILE
    home.write_text(home.read_text(encoding="utf-8") + '  <include src="partials/home/_acme_best.g7.html"/>\n', encoding="utf-8")

    changed = ab.apply_body(template)

    text = read(template, ab.HOME_FILE)
    assert ab.HOME_FILE.as_posix() in changed
    assert '<container data-type="layout" class="py-6">\n' in text
    assert 'class="py-6 px-' not in text
    assert 'contentClass="px-4" contentClassDesktop="max-w-7xl mx-auto px-8">' in text
    assert "contentClassTablet" not in text and "px-16" not in text
    assert "_acme_best.g7.html" in text
    hero_test = read(template, ab.HERO_TEST_FILE)
    assert "toEqual({ contentClass: 'px-4', contentClassDesktop: 'max-w-7xl mx-auto px-8' })" in hero_test
    assert "toBe('py-6')" in hero_test
    assert ab.apply_body(template) == []


def test_shop_list_title_is_hidden_from_sight_only_when_the_sub_visual_names_the_page(folders):
    # 상품 목록에서 서브 비주얼(「디저트」, 「전체 상품」 탭) 아래에 원본 제목 줄 「쇼핑 / 다양한 상품을 만나보세요」가 또 나왔다
    template, _ = folders

    ab.apply_body(template)

    assert 'data-shop-list-title=""' in read(template, ab.SHOP_INDEX_FILE)
    style = read(template, ab.STYLE_FILE)
    assert re.search(r'body:has\(\[data-testid="sub-page-header"\]\) \[data-shop-list-title\]\s*\{[^}]*clip-path:\s*inset\(50%\)', style)
