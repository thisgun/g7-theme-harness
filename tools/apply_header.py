"""복제한 그누보드7 사용자 템플릿의 머리를 한 줄로 바꾼다.

기본 템플릿의 머리는 두 줄이다(윗줄에 로고·검색칸·단추들, 아랫줄에 메뉴 탭). 이 도구는 그것을
한 줄(로고, 주메뉴, 검색, 화면 밝기, 알림, 장바구니, 회원)로 바꾸고 2차 메뉴를 메가 메뉴로 편다.
언어 선택, 통화 선택, 주문조회는 꼬리로 옮긴다.

하는 일:
    1. 새 컴포넌트 세 개와 시험 하나를 템플릿에 복사한다(assets/one-row-header/).
    2. Header.tsx 의 탭 줄·언어 목록·검색칸을 걷어 내고 한 줄 배치를 끼운다.
    3. Footer.tsx 에 주문조회·통화·언어를 넣고, 한국형 꼬리 배치를 위해 묶음·문서 링크·아래 줄에 이름 속성을 붙인다.
       꼬리 상자의 좌우 여백을 머리·본문 상자와 같게 맞춘다(1024px 미만 px-4).
    4. 베이스 레이아웃의 꼬리에 필요한 값(언어·쇼핑몰·로그인, 회사 정보)을 넘긴다.
    5. main.css 에 판이 열렸을 때의 머리 바탕 규칙과 한국형 꼬리 배치를 더한다.
    6. 템플릿 설정 「꼬리」에 회사 정보 칸을, 「헤더」에 신청 단추의 글과 주소 칸을 이름표와 함께 더하고, 회사 정보와
       부딪치는 원본 시험 한 줄을 바꿔 넣는다. 신청 단추는 두 칸이 모두 채워졌을 때만 머리와 휴대폰 서랍에 나온다.

기본 템플릿의 코드에서 정해 둔 표식 문장을 찾아 그 사이를 갈아 끼운다. 표식이 없거나 둘 이상이면
아무 파일도 고치지 않고 멈춘다(기본 템플릿이 달라졌다는 뜻이다). 이미 적용한 템플릿은 건드리지 않는다.

사용법:
    python tools/apply_header.py <템플릿 폴더> [--dry-run]
    python tools/apply_header.py <템플릿 폴더> --update --base <기본 템플릿 폴더> [--dry-run]

--update 는 이미 적용한 템플릿을 지금의 자산으로 맞춘다. 머리와 꼬리(Header.tsx, Footer.tsx)를 기본 템플릿의
원본에서 다시 만들어 덮어쓰므로, 그 두 파일을 손으로 고친 내용은 사라진다. 컴포넌트와 시험은 다시 복사하고,
main.css 는 표식으로 감싼 구간만 갈아 끼운다. 달라진 파일만 쓴다.

적용한 뒤에는 굽고(python tools/bake.py <템플릿>) 빌드한다.
종료 코드: 적용했거나 이미 적용돼 있으면 0, 적용할 수 없으면 1.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ASSET_DIR = Path(__file__).resolve().parents[1] / "assets" / "one-row-header"
FRAGMENT_FILE = "fragments.txt"
FRAGMENT_MARK = "@@@@ "
COMPONENT_DIR = Path("src/components/composite")
NEW_COMPONENTS = ("HeaderMegaMenu.tsx", "LanguageMenu.tsx", "headerMenuModel.ts", "SubPageHeader.tsx")
TEST_DIR = COMPONENT_DIR / "__tests__"
# 한 줄 머리에 맞춘 시험 — 같은 이름의 원본 시험(HeaderMenu, HeaderPropRender, HeaderRecentSearch)은 이것으로 바뀐다
# {자산 파일 이름: 템플릿 안에서 놓일 폴더}
NEW_TESTS = {
    "headerMenuModel.test.ts": TEST_DIR,
    "SubPageHeader.test.tsx": TEST_DIR,
    "HeaderMenu.test.tsx": TEST_DIR,
    "HeaderPropRender.test.tsx": TEST_DIR,
    "HeaderIconNames.test.tsx": TEST_DIR,
    "FooterLanguageListbox.test.tsx": TEST_DIR,
    "FooterLanguageFocusAfterSwitch.test.tsx": TEST_DIR,
    "HeaderRecentSearch.test.tsx": Path("__tests__/components"),
}
# 머리의 언어 메뉴를 보던 원본 시험 — 언어 선택을 꼬리로 옮겨 위의 Footer… 시험이 대신한다
REMOVED_TESTS = ("HeaderLanguageListbox.test.tsx", "HeaderLanguageFocusAfterSwitch.test.tsx")
# 도구가 통째로 갈아 끼우는 구간의 표식(CSS 주석)
MARK_BEGIN = "/* g7-harness:{name}:begin — 이 구간은 하네스 도구가 통째로 갈아 끼운다. 손으로 고치지 않는다 */"
MARK_END = "/* g7-harness:{name}:end */"
STYLE_MARK = "one-row-header"
HEADER_FILE = COMPONENT_DIR / "Header.tsx"
FOOTER_FILE = COMPONENT_DIR / "Footer.tsx"
LAYOUT_FILE = Path("layouts/_user_base.g7.html")
STYLE_FILE = Path("src/styles/main.css")
# 서브 비주얼(SubPageHeader) — 레이아웃 태그로 쓰려면 components.json 과 composite/index.ts 에 등록해야 한다
COMPONENTS_FILE = Path("components.json")
COMPOSITE_INDEX = COMPONENT_DIR / "index.ts"
# 편집기·굽기 검사가 보는 부모-자식 허용 목록 — 서브 비주얼은 본문 영역 div 안에 놓이므로 Div 가 받아야 한다
# (없으면 굽기가 nesting_violation 경고를 낸다. 머리·꼬리처럼 Div 의 accepts 에 이름을 더한다)
NESTING_FILE = Path("editor-spec/nesting.json")
SUB_HEADER = "SubPageHeader"
INDEX_EXPORT_AFTER = "export { default as Header } from './Header';\n"
INDEX_LOADER_AFTER = "  Header: () => import('./Header'),\n"
# 본문 영역 상자를 여는 줄 — 서브 비주얼을 그 첫 자식으로 넣는다(본문 자리 앞의 기존 설명 주석과 붙지 않게)
LAYOUT_CONTENT_AREA = '    <div data-ref="main_content_area" class="flex-1">\n'
SUB_HEADER_SIGN = 'data-ref="sub_page_header"'
SUB_HEADER_TAG = (
    "      <!-- 서브 비주얼 — 홈이 아닌 화면의 본문 위 띠. 지금 화면이 속한 머리 메뉴 묶음의 이름·소개·이동 경로와\n"
    "           같은 묶음의 다른 화면으로 가는 탭을 그린다(소개는 메가 메뉴의 nav.mega.<id> 문구). 홈에서는 그리지 않는다 -->\n"
    '      <sub-page-header data-type="composite" data-ref="sub_page_header" menu="{{_computed.siteMenu}}" boards="{{boards.data ?? []}}"'
    " boardEnabled=\"{{_global.activeModules?.includes('sirsoft-board') ?? true}}\""
    " shopEnabled=\"{{_global.activeModules?.includes('sirsoft-ecommerce') ?? true}}\""
    " shopBase=\"{{_global.shopBase ?? '/shop'}}\" currentLocale=\"{{$locale}}\"/>\n"
)
SUB_HEADER_SPEC = {
    "name": SUB_HEADER,
    "type": "composite",
    "description": "서브 비주얼과 메뉴 탭 — 홈이 아닌 화면의 본문 위 띠(머리 메뉴 묶음의 이름, 소개, 이동 경로, 같은 묶음의 탭)",
    "path": "src/components/composite/SubPageHeader.tsx",
    "autoBinding": False,
    "props": {
        "menu": {"type": "array", "required": False, "description": "템플릿 설정 header.menu 를 거른 값(머리와 같은 값)"},
        "boards": {"type": "array", "required": False, "description": "게시판 목록 — 메뉴에 없는 게시판 화면의 탭"},
        "boardEnabled": {"type": "boolean", "required": False, "default": True, "description": "게시판 모듈 사용 여부"},
        "shopEnabled": {"type": "boolean", "required": False, "default": False, "description": "쇼핑몰 모듈 사용 여부"},
        "shopBase": {"type": "string", "required": False, "default": "/shop", "description": "쇼핑몰 주소 앞머리"},
        "currentLocale": {"type": "string", "required": False, "default": "ko", "description": "현재 언어"},
    },
}
APPLIED_SIGN = "HeaderMegaMenu"

# 기본 템플릿 Header.tsx 의 표식 문장 — (걷어 낼 구간의 첫 문장, 구간 바로 뒤에 남길 문장)
HEAD_RETURN = "  return (\n    <HeaderBasic"
HEAD_DOC = (" * @see 화면 구성:", "// G7Core.t() 번역 함수 참조")
HEAD_MENU_TYPES = ("/**\n * 헤더 메뉴 항목", "interface HeaderProps {")
HEAD_STATE = ("  const [showMoreBoards,", "  // 메뉴 겹침 —")
HEAD_MENU_RENDER = ("  // 경로 매칭 헬퍼 함수", "  const handleLogout = async")
HEAD_LANGUAGE = ("  // 언어 메뉴가 열린 뒤", HEAD_RETURN)
HEAD_ACTIONS = ("            {/* 다크모드 전환", "            {/* 언어 선택 —")
HEAD_MEMBER = ("            {/* 사용자 메뉴 —", '            ) : (\n              <Div className="flex items-center gap-1.5 whitespace-nowrap">')
HEAD_DROPPED_ARGS = ("  maxVisibleBoards = 5,\n", "  availableLocales = [],\n")
# 메가 메뉴의 「쇼핑」 단에 펼칠 쇼핑몰 분류 — 게시판 목록(boards) 바로 뒤에 속성과 기본값을 둔다
HEAD_PROPS_AFTER = "  boards?: Board[];\n"
HEAD_PROPS_ADD = "  /** 쇼핑몰 1단계 분류 — 메가 메뉴의 「쇼핑」 단에 펼친다(레이아웃의 menu_categories) */\n  shopCategories?: MenuCategory[];\n"
HEAD_PROPS_CTA = (
    "  /** 신청 단추의 글 — 템플릿 설정 header.cta_label 의 현재 언어 값. 주소와 함께 있을 때만 그린다 */\n  ctaLabel?: string;\n"
    "  /** 신청 단추의 주소 — 템플릿 설정 header.cta_href */\n  ctaHref?: string;\n"
)
HEAD_ARGS_AFTER = "  boards = [],\n"
HEAD_ARGS_ADD = "  shopCategories = [],\n"
HEAD_ARGS_CTA = "  ctaLabel = '',\n  ctaHref = '',\n"

# 베이스 레이아웃의 쇼핑몰 분류 — 데이터 소스(로그인 사용자 앞), 머리 태그의 값, 모바일 서랍의 펼침 묶음
LAYOUT_SOURCE_BEFORE = "  <!-- 로그인 사용자 — initGlobal"
CATEGORY_SOURCE_SIGN = 'id="menu_categories"'
CATEGORY_SOURCE_START = "  <!-- 머리 메뉴의 쇼핑몰 분류"
# 머리 태그의 게시판 값 — 서브 비주얼 태그에도 같은 값이 있어 뒤따르는 maxVisibleBoards 까지 찾고, 게시판 값 바로 뒤에 넣는다
LAYOUT_HEADER_BOARDS_ATTR = 'boards="{{boards.data ?? []}}"'
LAYOUT_HEADER_BOARDS = LAYOUT_HEADER_BOARDS_ATTR + " maxVisibleBoards="
HEADER_CATEGORIES_ATTR = ' shopCategories="{{(menu_categories?.data ?? []).map(c => ({ id: c.id, name: c.name_localized }))}}"'
HEADER_CATEGORIES_PATTERN = re.compile(r' shopCategories="[^"]*"')
# 신청 단추 — 머리 태그의 값(분류 바로 뒤)과 서랍의 단추(메뉴 섹션 바로 앞)
HEADER_CTA_ATTR = (
    " ctaLabel=\"{{$localized(_global.templateSettings?.header?.cta_label ?? {}) ?? ''}}\""
    " ctaHref=\"{{_global.templateSettings?.header?.cta_href ?? ''}}\""
)
HEADER_CTA_PATTERN = re.compile(r' ctaLabel="[^"]*" ctaHref="[^"]*"')
DRAWER_CTA_START = "      <!-- 신청 단추 — 템플릿 설정 header.cta_label"
DRAWER_MENU_START = "      <!-- 메뉴 섹션 — 템플릿 설정 header.menu"
# 서랍의 「쇼핑」 항목 자리 — 그 링크(또는 앞서 넣은 묶음)의 첫 줄부터 「쿠폰」 항목 바로 앞까지
DRAWER_SHOP_START = "          <a data-if=\"{{item.kind === 'shop' &amp;&amp;"
DRAWER_SHOP_END = "          <a data-if=\"{{item.kind === 'coupons'"
# 원본 서랍의 「쇼핑」 링크 — 분류가 있으면 펼침 묶음으로, 없으면 이 링크 그대로 그리게 갈아 끼운다
DRAWER_SHOP_OLD = (
    "          <a data-if=\"{{item.kind === 'shop' &amp;&amp; (_global.activeModules?.includes('sirsoft-ecommerce') ?? true)}}\" href=\"{{_global.shopBase}}/products\" class=\"w-full flex items-center justify-start gap-3 px-3 py-2.5 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg cursor-pointer\">\n"
    '            <on type="click">\n'
    "              <!-- 상품 목록으로 — 앞머리(shopBase)는 이커머스 설정에서 온다. 쇼핑을 루트에 붙이는 설정이면 빈 문자열이라 그냥 /products 가 된다. -->\n"
    "              <sequence>\n"
    '                <set-state target="global" :mobileMenuOpen="false"/>\n'
    '                <navigate path="{{_global.shopBase}}/products"/>\n'
    "              </sequence>\n"
    "            </on>\n"
    '            <icon name="shopping-bag" size="md"/>\n'
    "            <span>{{$localized(item.label) || $t('user.nav.shop')}}</span>\n"
    "          </a>\n"
)

# 휴대폰 머리의 로고 — 배너 위에서 투명한 동안 화면 테마가 아니라 배너 바탕에 맞는 로고를 보이게, CSS 조각이 잡을 표식을 붙인다.
# 데스크톱 머리의 표식은 RENDER_HEAD 조각에 있다. 다크 로고가 없는 옛 레이아웃에는 바꿀 것이 없다
MOBILE_LOGO_SIGN = 'data-ref="mobile_header_logo_dark"'
MOBILE_LOGO_MARKS = (
    ("logo_dark_url ? 'dark:hidden' : ''", "logo_dark_url ? 'g7-logo-base dark:hidden' : ''"),
    ('logo_dark_url}}" class="hidden dark:block', 'logo_dark_url}}" class="g7-logo-dark hidden dark:block'),
)
# 휴대폰 머리의 로고 링크와 오른쪽 단추 묶음 — 마우스를 올렸을 때의 모양(로고는 바탕 없음, 아이콘은 원)을 CSS 조각이 잡을 표식
MOBILE_HOVER_MARKS = (
    ('data-ref="mobile_header_left"', "g7-header-logo"),
    ('data-ref="mobile_header_right"', "g7-header-actions"),
)

FOOT_IMPORT_AFTER = "import { Span } from '../basic/Span';\n"
FOOT_PROPS_BEFORE = "  /** 추가 CSS 클래스 */\n  className?: string;\n  /** 레이아웃 편집기 식별 속성(data-editor-*) — 시각적 루트에 spread */\n  editorAttrs?: Record<string, unknown>;\n}\n\n/** 푸터에 싣는 사업자 정보"
FOOT_ARGS_BEFORE = "  className = '',\n  editorAttrs,\n}) => {\n"
FOOT_POWERED_BY = (
    "          {showPoweredBy && (\n"
    '            <P className="text-sm text-muted" data-testid="footer-powered-by">\n'
    "              {t('footer.powered_by')}\n"
    "            </P>\n"
    "          )}\n"
)
# 꼬리 상자의 좌우 여백 — 원본은 공용 도움 함수(640px 미만 px-4, 640~1023px px-6, 1024px 이상 px-8)를 쓴다. 그런데 1024px 미만의
# 휴대폰 머리와 본문 상자(_user_base 의 main_content)는 px-4 라, 640~1023px 에서 꼬리만 8px 안쪽에서 시작했다(768 에서 로고 16,
# 꼬리 24). 1024px 미만은 px-4 로 맞추고, 그 위는 데스크톱 머리와 같은 도움 함수를 그대로 쓴다(본문 상자도 px-8)
FOOT_BOX = (
    "      <Div className={`max-w-7xl mx-auto ${containerPaddingClass(width)} py-12`}>",
    "      <Div className={`max-w-7xl mx-auto ${isDesktop ? containerPaddingClass(width) : 'px-4'} py-12`}>",
)
LAYOUT_FOOTER_ATTR = 'documentAvailability="{{pageAvailability?.data?.items ?? null}}"'
FOLLOWING_ATTRS = re.compile(r'(?:\s+[\w:.-]+="[^"]*")*')  # 같은 태그 안에서 그 뒤에 이어지는 속성들

# 한국형 꼬리 — 원본 Footer.tsx 의 묶음·문서 링크·사이트 이름 칸·아래 줄에 이름 속성만 붙인다. 배치는 main.css 구간(CSS 조각)이
# 맡는다. 원본은 묶음이 이름 없이 그려지고 게시판 모듈이 꺼지면 순서가 바뀌어, CSS 가 순서로 고르면 깨진다
FOOT_MARKS = (
    ("interface FooterLink {\n  label: string;", "interface FooterLink {\n  key?: string;\n  label: string;"),
    ("interface FooterLinkGroup {\n  title: string;", "interface FooterLinkGroup {\n  key?: string;\n  title: string;"),
    (
        "  const communityGroup: FooterLinkGroup = {\n    title: t('footer.community'),",
        "  const communityGroup: FooterLinkGroup = {\n    key: 'community',\n    title: t('footer.community'),",
    ),
    ("    {\n      title: t('footer.info'),", "    {\n      key: 'info',\n      title: t('footer.info'),"),
    ("    {\n      title: t('footer.policy'),", "    {\n      key: 'policy',\n      title: t('footer.policy'),"),
    ("    return [{ label, href }];", "    return [{ key, label, href }];"),
    (
        "          <Div style={isDesktop ? { gridColumn: 'span 2 / span 2' } : undefined}>",
        "          <Div data-footer-brand=\"\" style={isDesktop ? { gridColumn: 'span 2 / span 2' } : undefined}>",
    ),
    ("            <Div key={index}>", "            <Div key={index} data-footer-group={group.key ?? ''}>"),
    ("                  <Li key={linkIndex}>", "                  <Li key={linkIndex} data-footer-link={link.key ?? ''}>"),
    # 업종 등록번호 한 줄(학원등록번호, 요양기관번호 등) — 이름표와 번호를 운영자가 정하고, 둘 다 있을 때만 그린다
    (
        "  hosting_provider?: string | null;\n}",
        "  hosting_provider?: string | null;\n  registration_label?: string | null;\n  registration_number?: string | null;\n}",
    ),
    (
        "    { key: 'hosting_provider', label: t('footer.business.hosting_provider'), value: text(info.hosting_provider) },\n",
        "    { key: 'hosting_provider', label: t('footer.business.hosting_provider'), value: text(info.hosting_provider) },\n"
        "    { key: 'registration', label: text(info.registration_label), value: text(info.registration_label) ? text(info.registration_number) : '' },\n",
    ),
    (
        '        <Div\n          className="mt-8 pt-8 border-t border-gray-200 dark:border-gray-800 flex justify-between items-center gap-4"',
        '        <Div\n          data-footer-bottom=""\n          className="mt-8 pt-8 border-t border-gray-200 dark:border-gray-800 flex justify-between items-center gap-4"',
    ),
)
# 꼬리에 넘기는 회사 정보 — 템플릿 설정 「꼬리」의 칸에서 오고(BUSINESS_INFO 조각), 쇼핑몰 모듈이 사업자 정보를 그리는 사이트에서는 비운다
BUSINESS_INFO_PATTERN = re.compile(r'      <prop name="businessInfo">\n.*?      </prop>\n', re.S)
FOOTER_CLOSE = "</footer>"
# 회사 정보 칸 — 쇼핑몰이 아닌 사이트는 회사 정보를 넣을 곳이 없어(코어 설정에도 없다) 템플릿 설정에 더한다
SETTINGS_FILE = Path("config/settings/defaults.json")
COMPANY_FIELDS = {
    "corp_name": (
        {"type": "multilingual", "max_length": 100, "label": "$t:settings.footer.business.company_name", "hint": "$t:settings.footer.business.hint"},
        {},
    ),
    "corp_ceo": ({"type": "multilingual", "max_length": 50, "label": "$t:settings.footer.business.ceo_name"}, {}),
    "corp_address": ({"type": "multilingual", "max_length": 200, "label": "$t:settings.footer.business.address"}, {}),
    "corp_number": ({"type": "string", "max_length": 20, "label": "$t:settings.footer.business.business_number"}, ""),
    "cs_phone": ({"type": "string", "max_length": 30, "label": "$t:settings.footer.business.phone"}, ""),
    "cs_email": ({"type": "email", "label": "$t:settings.footer.business.email"}, ""),
    "corp_reg_label": (
        {"type": "multilingual", "max_length": 40, "label": "$t:settings.footer.business.reg_label", "hint": "$t:settings.footer.business.reg_hint"},
        {},
    ),
    "corp_reg_number": ({"type": "string", "max_length": 60, "label": "$t:settings.footer.business.reg_number"}, ""),
}
# 머리의 신청 단추 — 주소는 코어의 link 칸이라 서버가 사이트 안 경로와 http(s) 주소만 받는다(tel: 과 실행 스킴은 거부)
CTA_FIELDS = {
    "cta_label": (
        {"type": "multilingual", "max_length": 20, "label": "$t:settings.header.cta_label.label", "hint": "$t:settings.header.cta_label.hint"},
        {},
    ),
    "cta_href": ({"type": "link", "label": "$t:settings.header.cta_href.label", "hint": "$t:settings.header.cta_href.hint"}, ""),
}
SETTINGS_FIELDS = {"footer": COMPANY_FIELDS, "header": CTA_FIELDS}
# 꼬리 상자의 여백을 재는 원본 시험 — FOOT_BOX 가 1024px 미만을 px-4 로 바꾸므로 시험의 기대값도 함께 바꾼다
WIDTH_TEST_FILE = TEST_DIR / "ResponsiveWidthClasses.test.tsx"
WIDTH_TEST_OLD = (
    "    name: 'Footer 본문 칸 여백',\n"
    "    ui: () => <Footer />,\n"
    "    target: (c) => c.querySelector('footer .max-w-7xl'),\n"
    "    expectAt: padding,\n"
)
WIDTH_TEST_NEW = (
    "    name: 'Footer 본문 칸 여백(1024px 미만은 휴대폰 머리·본문 상자와 같은 px-4)',\n"
    "    ui: () => <Footer />,\n"
    "    target: (c) => c.querySelector('footer .max-w-7xl'),\n"
    "    expectAt: (width) => padding(width >= 1024 ? width : 375),\n"
)
# 원본 시험 — 「푸터는 사업자 정보를 받지 않는다(쇼핑몰이 그린다)」. 뜻(같은 정보를 두 번 그리지 않는다)은 살려, 푸터의 회사 정보가
# 모두 쇼핑몰이 그리는 조건에서 비워지고 쇼핑몰의 기본정보 값을 직접 읽지 않는지로 바꿔 잰다
SETTINGS_TEST_FILE = Path("__tests__/layouts/public-settings-consumed-keys.test.ts")
SETTINGS_TEST_OLD = (
    "    expect(footers[0].node.props ?? {}).not.toHaveProperty('businessInfo');\n"
    "    expect(base).not.toContain('show_business_footer');\n"
)
SETTINGS_TEST_NEW = (
    "    // 한국형 꼬리(apply_header.py) — 푸터는 템플릿 설정의 회사 정보만 받고, 쇼핑몰이 사업자 정보를 그리는 사이트에서는 비운다\n"
    "    const businessValues = Object.values(footers[0].node.props?.businessInfo ?? {}).map(String);\n"
    "    expect(businessValues.length).toBeGreaterThan(0);\n"
    "    expect(businessValues.every((value) => value.includes('show_business_footer !== false') && value.includes(\"? '' :\"))).toBe(true);\n"
    "    expect(businessValues.every((value) => value.includes('_global.templateSettings?.footer?.'))).toBe(true);\n"
    "    expect(businessValues.join(' ')).not.toMatch(/basic_info\\?\\.(ceo_name|base_address|phone|email|mail_order_number)/);\n"
)
SETTINGS_LANG_FILE = "lang/partial/{lang}/settings.json"
SETTINGS_LANG_KEYS = {
    "ko": {"header": {
        "cta_label": {
            "label": "신청 단추의 글",
            "hint": "머리 오른쪽에 두는 단추입니다(예: 상담 신청). 여덟 자 안팎이 알맞습니다. 글과 주소를 함께 넣어야 나옵니다. 휴대폰에서는 메뉴 서랍에 나옵니다.",
        },
        "cta_href": {
            "label": "신청 단추의 주소",
            "hint": "사이트 안 주소(/page/contact)나 홈의 구역(/#apply), 또는 https:// 로 시작하는 바깥 주소입니다. 바깥 주소는 새 탭으로 엽니다.",
        },
    }, "footer": {"business": {
        "hint": "쇼핑몰 모듈의 기본정보(상호나 사업자등록번호)가 채워져 있으면 쇼핑몰이 그 값을 꼬리 아래에 그리고, 여기 값은 쓰지 않습니다.",
        "company_name": "상호", "ceo_name": "대표자", "address": "주소", "business_number": "사업자등록번호",
        "phone": "고객센터 전화", "email": "이메일",
        "reg_label": "등록번호 이름", "reg_number": "등록번호",
        "reg_hint": "학원등록번호, 요양기관번호처럼 업종에 따라 꼬리에 적는 번호의 이름(예: 학원등록번호). 이름과 번호를 함께 넣어야 꼬리에 나옵니다.",
    }}},
    "en": {"header": {
        "cta_label": {
            "label": "Header button text",
            "hint": "A button at the right end of the header (e.g. Book a visit). Keep it short. Both the text and the address are needed for it to appear. On phones it is shown in the menu drawer.",
        },
        "cta_href": {
            "label": "Header button address",
            "hint": "A path on this site (/page/contact), a home section (/#apply), or an external address starting with https://. External addresses open in a new tab.",
        },
    }, "footer": {"business": {
        "hint": "If the shop module's basic info (company name or business number) is filled in, the shop shows it below the footer and these values are not used.",
        "company_name": "Company name", "ceo_name": "Representative", "address": "Address", "business_number": "Business registration number",
        "phone": "Customer service phone", "email": "Email",
        "reg_label": "Registration name", "reg_number": "Registration number",
        "reg_hint": "Name of an industry registration shown in the footer (e.g. academy registration number). Both the name and the number are needed for it to appear.",
    }}},
}


class ApplyError(Exception):
    """적용할 수 없을 때 던진다."""


def load_fragments(asset_dir: Path = ASSET_DIR) -> dict:
    """조각 파일을 {이름: 내용} 으로 읽는다. 첫 구분 줄 앞의 설명은 버린다."""
    fragments: dict = {}
    name = None
    for line in (asset_dir / FRAGMENT_FILE).read_text(encoding="utf-8").splitlines(keepends=True):
        if line.startswith(FRAGMENT_MARK):
            name = line[len(FRAGMENT_MARK):].strip()
            fragments[name] = ""
        elif name is not None:
            fragments[name] += line
    return fragments


def find_once(text: str, marker: str, label: str) -> int:
    """표식 문장의 위치를 돌려준다. 없거나 둘 이상이면 멈춘다."""
    count = text.count(marker)
    if count != 1:
        first_line = marker.strip().splitlines()[0]
        raise ApplyError(f"{label}: 표식 문장이 {count}번 나옵니다(1번이어야 함): {first_line!r}")
    return text.index(marker)


def span(text: str, markers: tuple, label: str) -> tuple:
    """(시작, 끝) 위치 — 첫 표식부터 둘째 표식 바로 앞까지."""
    start = find_once(text, markers[0], label)
    end = find_once(text, markers[1], label)
    if end <= start:
        raise ApplyError(f"{label}: 표식 문장의 순서가 바뀌었습니다")
    return start, end


def replace_span(text: str, markers: tuple, replacement: str, label: str) -> str:
    start, end = span(text, markers, label)
    return text[:start] + replacement + text[end:]


def insert_before(text: str, marker: str, addition: str, label: str) -> str:
    position = find_once(text, marker, label)
    return text[:position] + addition + text[position:]


def insert_after(text: str, marker: str, addition: str, label: str) -> str:
    position = find_once(text, marker, label) + len(marker)
    return text[:position] + addition + text[position:]


def rewrite_header(source: str, fragments: dict) -> str:
    """Header.tsx 를 한 줄 배치로 바꾼 글을 돌려준다."""
    label = "Header.tsx"
    action_start, action_end = span(source, HEAD_ACTIONS, label)
    member_start, member_end = span(source, HEAD_MEMBER, label)
    actions = source[action_start:action_end].rstrip()
    member = source[member_start:member_end].rstrip()

    # 그리는 부분(return 부터 끝까지)은 통째로 새로 쓰고, 그 앞의 준비 부분만 구간별로 갈아 끼운다
    setup = replace_span(source, HEAD_LANGUAGE, "", label)
    setup = setup[: find_once(setup, HEAD_RETURN, label)]
    setup = replace_span(setup, HEAD_MENU_RENDER, fragments["EFFECTS"] + "\n" + fragments["SEARCH_HANDLER"] + "\n", label)
    setup = replace_span(setup, HEAD_STATE, fragments["STATE"] + "\n", label)
    setup = replace_span(setup, HEAD_MENU_TYPES, "", label)
    setup = replace_span(setup, HEAD_DOC, fragments["DIAGRAM"] + "\n", label)
    for argument in HEAD_DROPPED_ARGS:
        find_once(setup, argument, label)
        setup = setup.replace(argument, "")
    setup = insert_after(setup, HEAD_PROPS_AFTER, HEAD_PROPS_ADD + HEAD_PROPS_CTA, label)
    setup = insert_after(setup, HEAD_ARGS_AFTER, HEAD_ARGS_ADD + HEAD_ARGS_CTA, label)

    render = fragments["RENDER_HEAD"] + actions + "\n\n" + member + "\n" + fragments["GUEST"].rstrip("\n") + "\n" + fragments["RENDER_TAIL"]
    return setup + render


def rewrite_footer(source: str, fragments: dict) -> str:
    """Footer.tsx 에 주문조회·통화·언어를 넣은 글을 돌려준다."""
    label = "Footer.tsx"
    position = find_once(source, FOOT_IMPORT_AFTER, label) + len(FOOT_IMPORT_AFTER)
    text = source[:position] + fragments["FOOTER_IMPORTS"] + source[position:]
    text = insert_before(text, FOOT_PROPS_BEFORE, fragments["FOOTER_PROPS"], label)
    position = find_once(text, FOOT_ARGS_BEFORE, label)
    text = text[:position] + fragments["FOOTER_ARGS"] + FOOT_ARGS_BEFORE + fragments["FOOTER_SETUP"] + text[position + len(FOOT_ARGS_BEFORE):]
    position = find_once(text, FOOT_POWERED_BY, label)
    text = text[:position] + fragments["FOOTER_UTILITIES"] + text[position + len(FOOT_POWERED_BY):]
    for old, new in (*FOOT_MARKS, FOOT_BOX):
        find_once(text, old, label)
        text = text.replace(old, new)
    return text


def add_business_info(source: str, fragments: dict) -> str:
    """베이스 레이아웃의 꼬리에 회사 정보 값을 넘긴다. 이미 있으면 지금의 조각으로 갈아 끼운다(꼬리 닫는 줄 바로 앞)."""
    block = fragments["BUSINESS_INFO"]
    if BUSINESS_INFO_PATTERN.search(source):
        return BUSINESS_INFO_PATTERN.sub(lambda _: block, source, count=1)
    position = find_once(source, FOOTER_CLOSE, "_user_base.g7.html")
    line_start = source.rfind("\n", 0, position) + 1
    return source[:line_start] + block + source[line_start:]


def merge_settings(source: str) -> str:
    """템플릿 설정에 회사 정보 칸(「꼬리」)과 신청 단추 칸(「헤더」), 그 기본값을 더한다. 테마가 이미 가진 칸과 값은 그대로 둔다."""
    data = json.loads(source)
    schema = {section: {key: field for key, (field, _) in fields.items()} for section, fields in SETTINGS_FIELDS.items()}
    defaults = {section: {key: value for key, (_, value) in fields.items()} for section, fields in SETTINGS_FIELDS.items()}
    merged = {
        **data,
        "schema": add_missing_fields(data.get("schema") or {}, schema),
        "defaults": add_missing_fields(data.get("defaults") or {}, defaults),
    }
    return source if merged == data else json.dumps(merged, ensure_ascii=False, indent=4) + "\n"


def add_missing_fields(current: dict, sections: dict) -> dict:
    """구획마다 없는 칸만 뒤에 더한 새 사전. 이미 있는 칸은 안쪽까지 그대로 둔다."""
    added = {}
    for name, fields in sections.items():
        have = current.get(name) or {}
        added[name] = {**have, **{key: value for key, value in fields.items() if key not in have}}
    return {**current, **added}


def merge_missing(data: dict, additions: dict) -> dict:
    """없는 키만 더한 새 사전 — 둘 다 사전인 키는 안쪽까지 내려가 더한다."""
    merged = dict(data)
    for key, value in additions.items():
        if key not in merged:
            merged[key] = value
        elif isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = merge_missing(merged[key], value)
    return merged


def swap_test(source: str, old: str, new: str, label: str) -> str:
    """원본 시험의 문장을 도구가 바꾼 동작에 맞는 문장으로 바꾼다. 이미 바꿨으면 그대로."""
    if new in source:
        return source
    find_once(source, old, label)
    return source.replace(old, new)


def plan_original_tests(template: Path) -> dict:
    """도구가 바꾼 동작과 부딪치는 원본 시험의 새 내용. 파일이 있는 것만 고친다."""
    swaps = (
        # 「푸터는 사업자 정보를 받지 않는다」 → 「두 번 그리지 않는다」
        (SETTINGS_TEST_FILE, SETTINGS_TEST_OLD, SETTINGS_TEST_NEW),
        (WIDTH_TEST_FILE, WIDTH_TEST_OLD, WIDTH_TEST_NEW),
    )
    return {
        relative: swap_test(read_required(template, relative), old, new, relative.name)
        for relative, old, new in swaps if (template / relative).is_file()
    }


def plan_settings(template: Path) -> dict:
    """회사 정보와 신청 단추 칸(템플릿 설정)과 그 이름표(번역)의 새 내용. 파일이 있는 것만 고친다."""
    planned = {}
    if (template / SETTINGS_FILE).is_file():
        planned[SETTINGS_FILE] = merge_settings(read_required(template, SETTINGS_FILE))
    for lang, additions in SETTINGS_LANG_KEYS.items():
        relative = Path(SETTINGS_LANG_FILE.format(lang=lang))
        if (template / relative).is_file():
            source = read_required(template, relative)
            data = json.loads(source)
            merged = merge_missing(data, additions)
            planned[relative] = source if merged == data else json.dumps(merged, ensure_ascii=False, indent=2) + "\n"
    return planned


def rewrite_layout(source: str, fragments: dict) -> str:
    """베이스 레이아웃의 꼬리에 언어·쇼핑몰·로그인 값을 넘긴다. 같은 이름의 값이 이미 있으면(손으로 바꾼 테마) 지금의 조각으로 갈아 끼운다."""
    position = find_once(source, LAYOUT_FOOTER_ATTR, "_user_base.g7.html") + len(LAYOUT_FOOTER_ATTR)
    attrs = fragments["LAYOUT_ATTRS"].rstrip("\n")
    following = FOLLOWING_ATTRS.match(source, position).group(0)
    names = "|".join(re.findall(r'(\w+)="', re.sub(r'="[^"]*"', '=""', attrs)))
    kept = re.sub(rf'\s+(?:{names})="[^"]*"', "", following)
    return source[:position] + attrs + kept + source[position + len(following):]


def add_category_menu(source: str, fragments: dict) -> str:
    """베이스 레이아웃에 쇼핑몰 분류를 들인다 — 데이터 소스, 머리 태그의 값, 모바일 서랍의 펼침 묶음.

    이미 들어 있으면 지금의 조각으로 갈아 끼운다(갱신 때 조각을 고친 것이 따라온다). 서랍은 「쇼핑」 항목부터
    「쿠폰」 항목 앞까지를 통째로 바꾸므로, 처음이면 원본 링크가, 갱신이면 앞서 넣은 묶음이 바뀐다.
    """
    label = "_user_base.g7.html"
    text = source
    if CATEGORY_SOURCE_SIGN in text:
        text = replace_span(text, (CATEGORY_SOURCE_START, LAYOUT_SOURCE_BEFORE), fragments["CATEGORY_SOURCE"], label)
    else:
        text = insert_before(text, LAYOUT_SOURCE_BEFORE, fragments["CATEGORY_SOURCE"], label)
    if HEADER_CATEGORIES_PATTERN.search(text):
        text = HEADER_CATEGORIES_PATTERN.sub(lambda _: HEADER_CATEGORIES_ATTR, text, count=1)
    else:
        position = find_once(text, LAYOUT_HEADER_BOARDS, label) + len(LAYOUT_HEADER_BOARDS_ATTR)
        text = text[:position] + HEADER_CATEGORIES_ATTR + text[position:]
    return replace_span(text, (DRAWER_SHOP_START, DRAWER_SHOP_END), fragments["DRAWER_SHOP"], label)


def add_header_button(source: str, fragments: dict) -> str:
    """베이스 레이아웃에 신청 단추의 값(머리 태그)과 서랍의 단추를 넣는다. 이미 있으면 지금의 조각으로 갈아 끼운다.

    머리 태그의 분류 값(add_category_menu 가 넣는다) 바로 뒤에 붙이므로 그 뒤에 부른다.
    """
    label = "_user_base.g7.html"
    if HEADER_CTA_PATTERN.search(source):
        text = HEADER_CTA_PATTERN.sub(lambda _: HEADER_CTA_ATTR, source, count=1)
    else:
        text = insert_after(source, HEADER_CATEGORIES_ATTR, HEADER_CTA_ATTR, label)
    if DRAWER_CTA_START in text:
        return replace_span(text, (DRAWER_CTA_START, DRAWER_MENU_START), fragments["DRAWER_CTA"], label)
    return insert_before(text, DRAWER_MENU_START, fragments["DRAWER_CTA"], label)


def mark_mobile_header(source: str) -> str:
    """베이스 레이아웃의 휴대폰 머리에 로고와 단추 묶음의 표식을 붙인다(이미 있으면 그대로)."""
    text = source
    for sign, name in MOBILE_HOVER_MARKS:
        if sign not in text:
            continue
        old, new = f'{sign} class="', f'{sign} class="{name} '
        if new not in text:
            text = text.replace(old, new)
        if new not in text:
            raise ApplyError(f"_user_base.g7.html: 휴대폰 머리의 문장을 찾지 못했습니다: {old}")
    if MOBILE_LOGO_SIGN not in text:
        return text
    for old, new in MOBILE_LOGO_MARKS:
        text = text.replace(old, new)
        if new not in text:
            raise ApplyError(f"_user_base.g7.html: 휴대폰 머리 로고의 문장을 찾지 못했습니다: {old}")
    return text


def add_sub_header(source: str) -> str:
    """베이스 레이아웃의 본문 자리 바로 앞에 서브 비주얼 태그를 넣는다(이미 있으면 그대로)."""
    if SUB_HEADER_SIGN in source:
        return source
    position = find_once(source, LAYOUT_CONTENT_AREA, "_user_base.g7.html") + len(LAYOUT_CONTENT_AREA)
    return source[:position] + SUB_HEADER_TAG + source[position:]


def register_component(source: str) -> str:
    """components.json 의 composite 목록에 서브 비주얼을 등록한다(이미 있으면 그대로)."""
    data = json.loads(source)
    composites = (data.get("components") or {}).get("composite")
    if not isinstance(composites, list):
        raise ApplyError("components.json: components.composite 목록이 없습니다")
    if any(item.get("name") == SUB_HEADER for item in composites if isinstance(item, dict)):
        return source
    at = next((i + 1 for i, item in enumerate(composites) if isinstance(item, dict) and item.get("name") == "Header"), len(composites))
    composites.insert(at, SUB_HEADER_SPEC)
    return json.dumps(data, ensure_ascii=False, indent=4) + "\n"


def register_export(source: str) -> str:
    """composite/index.ts 에 서브 비주얼의 내보내기와 지연 로딩 항목을 넣는다(이미 있으면 그대로)."""
    if SUB_HEADER in source:
        return source
    label = "composite/index.ts"
    position = find_once(source, INDEX_EXPORT_AFTER, label) + len(INDEX_EXPORT_AFTER)
    text = source[:position] + f"export {{ default as {SUB_HEADER} }} from './{SUB_HEADER}';\n" + source[position:]
    position = find_once(text, INDEX_LOADER_AFTER, label) + len(INDEX_LOADER_AFTER)
    return text[:position] + f"  {SUB_HEADER}: () => import('./{SUB_HEADER}'),\n" + text[position:]


def allow_in_div(source: str) -> str:
    """nesting.json 에서 Div 가 서브 비주얼을 자식으로 받게 한다(머리 바로 뒤에, 이미 있으면 그대로)."""
    data = json.loads(source)
    accepts = ((data.get("containers") or {}).get("Div") or {}).get("accepts")
    if not isinstance(accepts, list):
        raise ApplyError(f"{NESTING_FILE.as_posix()}: containers.Div.accepts 목록이 없습니다")
    if SUB_HEADER in accepts:
        return source
    accepts.insert(accepts.index("Header") + 1 if "Header" in accepts else len(accepts), SUB_HEADER)
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def plan_sub_header(template: Path, layout: str) -> dict:
    """서브 비주얼에 필요한 파일(레이아웃, 등록 두 곳, 편집기의 자식 허용 목록)의 새 내용.

    자식 허용 목록은 그 파일이 있는 템플릿에서만 고친다(옛 템플릿에는 없다).
    """
    planned = {
        LAYOUT_FILE: add_sub_header(layout),
        COMPONENTS_FILE: register_component(read_required(template, COMPONENTS_FILE)),
        COMPOSITE_INDEX: register_export(read_required(template, COMPOSITE_INDEX)),
    }
    if (template / NESTING_FILE).is_file():
        planned[NESTING_FILE] = allow_in_div(read_required(template, NESTING_FILE))
    return planned


def marked(name: str, body: str) -> str:
    """도구가 통째로 갈아 끼우는 구간 — 시작과 끝 표식으로 감싼다."""
    return f"{MARK_BEGIN.format(name=name)}\n{body.rstrip(chr(10))}\n{MARK_END.format(name=name)}\n"


def append_marked(source: str, name: str, body: str) -> str:
    return source.rstrip("\n") + "\n\n" + marked(name, body)


def replace_marked(source: str, name: str, body: str, label: str) -> str:
    """표식으로 감싼 구간을 새 내용으로 바꾼다. 표식이 없으면(표식을 쓰기 전의 적용본) 멈춘다."""
    begin, end = MARK_BEGIN.format(name=name), MARK_END.format(name=name)
    if begin not in source:
        raise ApplyError(f"{label}: 갈아 끼울 구간의 표식이 없습니다({name}). 표식을 쓰기 전에 적용한 템플릿입니다")
    start = find_once(source, begin, label)
    stop = find_once(source, end, label) + len(end)
    rest = source[stop:].lstrip("\n")
    return source[:start] + marked(name, body) + ("\n" + rest if rest else "")


def rewrite_style(source: str, fragments: dict) -> str:
    return append_marked(source, STYLE_MARK, fragments["CSS"])


REWRITES = (
    (HEADER_FILE, rewrite_header),
    (FOOTER_FILE, rewrite_footer),
    (LAYOUT_FILE, rewrite_layout),
    (STYLE_FILE, rewrite_style),
)


def is_applied(template: Path) -> bool:
    header = template / HEADER_FILE
    return header.is_file() and APPLIED_SIGN in header.read_text(encoding="utf-8")


def read_required(folder: Path, relative: Path) -> str:
    target = folder / relative
    if not target.is_file():
        raise ApplyError(f"파일이 없습니다: {target.as_posix()}")
    return target.read_text(encoding="utf-8")


# 서브 비주얼(마이페이지 요약 줄)이 쓰는 문구 — 테마에 이미 있는 키는 건드리지 않는다
LANG_FILE = "lang/partial/{lang}/mypage.json"
LANG_KEYS = {
    "ko": {
        "summary": {
            "label": "내 쇼핑 요약",
            "greeting": "{{name}}님, 반가워요",
            "orders": "진행 중 주문",
            "coupons": "쿠폰",
            "mileage": "적립금",
            "wishlist": "찜",
        }
    },
    "en": {
        "summary": {
            "label": "My shopping summary",
            "greeting": "Hello, {{name}}",
            "orders": "Orders in progress",
            "coupons": "Coupons",
            "mileage": "Points",
            "wishlist": "Wishlist",
        }
    },
}


def merge_lang(source: str, additions: dict) -> str:
    """번역 파일에 없는 키만 더한다. 테마가 이미 옮긴 문구는 그대로 둔다."""
    data = json.loads(source)
    missing = {key: value for key, value in additions.items() if key not in data}
    if not missing:
        return source
    return json.dumps({**data, **missing}, ensure_ascii=False, indent=2) + "\n"


def plan_lang(template: Path) -> dict:
    """번역 파일이 있는 언어만 고친다(옛 템플릿에 en 이 없을 수 있다)."""
    planned = {}
    for lang, additions in LANG_KEYS.items():
        relative = Path(LANG_FILE.format(lang=lang))
        if (template / relative).is_file():
            planned[relative] = merge_lang(read_required(template, relative), additions)
    return planned


def plan(template: Path, fragments: dict) -> dict:
    """처음 적용할 때 고칠 파일의 새 내용을 모두 만든다. 하나라도 만들 수 없으면 아무것도 쓰기 전에 멈춘다."""
    planned = {relative: rewrite(read_required(template, relative), fragments) for relative, rewrite in REWRITES}
    layout = mark_mobile_header(add_business_info(add_header_button(add_category_menu(planned[LAYOUT_FILE], fragments), fragments), fragments))
    return {**planned, **plan_sub_header(template, layout), **plan_lang(template), **plan_settings(template), **plan_original_tests(template)}


def plan_update(template: Path, base: Path, fragments: dict) -> dict:
    """이미 적용한 템플릿을 지금의 자산으로 다시 만든다. 머리와 꼬리는 기본 템플릿의 원본에서 새로 만든다."""
    planned = {
        HEADER_FILE: rewrite_header(read_required(base, HEADER_FILE), fragments),
        FOOTER_FILE: rewrite_footer(read_required(base, FOOTER_FILE), fragments),
        STYLE_FILE: replace_marked(read_required(template, STYLE_FILE), STYLE_MARK, fragments["CSS"], "main.css"),
    }
    layout = read_required(template, LAYOUT_FILE)
    if fragments["LAYOUT_ATTRS"].strip() not in layout:
        layout = rewrite_layout(layout, fragments)
    layout = mark_mobile_header(add_business_info(add_header_button(add_category_menu(layout, fragments), fragments), fragments))
    return {**planned, **plan_sub_header(template, layout), **plan_lang(template), **plan_settings(template), **plan_original_tests(template)}


def differs(target: Path, content: bytes) -> bool:
    """줄 끝(CRLF·LF)만 다른 파일은 같다고 본다 — Windows 에서 저장한 테마를 「손으로 고쳤다」고 알리지 않게."""
    return not target.is_file() or target.read_bytes().replace(b"\r\n", b"\n") != content.replace(b"\r\n", b"\n")


def apply_one_row_header(
    template: Path, asset_dir: Path = ASSET_DIR, dry_run: bool = False, update: bool = False, base: Path | None = None
) -> list:
    """템플릿에 한 줄 머리를 적용하고 바뀐 파일 목록(템플릿 기준 경로)을 돌려준다.

    처음 적용: 이미 적용돼 있으면 빈 목록. 갱신(update): 적용돼 있는 템플릿을 지금의 자산으로 맞추고, 달라진 파일만 쓴다.
    """
    if not (template / "template.json").is_file():
        raise ApplyError(f"템플릿 폴더가 아닙니다(template.json 없음): {template}")
    applied = is_applied(template)
    if update and not applied:
        raise ApplyError("한 줄 머리가 적용되지 않은 템플릿입니다. --update 없이 먼저 적용하세요")
    if update and base is None:
        raise ApplyError("--update 에는 --base <기본 템플릿 폴더> 가 필요합니다(머리와 꼬리를 원본에서 다시 만든다)")
    if applied and not update:
        return []
    fragments = load_fragments(asset_dir)
    planned = plan_update(template, base, fragments) if update else plan(template, fragments)
    writes = {relative: content.encode("utf-8") for relative, content in planned.items()}
    writes.update({COMPONENT_DIR / name: (asset_dir / name).read_bytes() for name in NEW_COMPONENTS})
    writes.update({directory / name: (asset_dir / name).read_bytes() for name, directory in NEW_TESTS.items()})
    writes = {relative: content for relative, content in writes.items() if differs(template / relative, content)}
    removals = [TEST_DIR / name for name in REMOVED_TESTS if (template / TEST_DIR / name).is_file()]
    changed = [relative.as_posix() for relative in writes] + [f"{relative.as_posix()} (삭제)" for relative in removals]
    if dry_run:
        return changed
    for relative, content in writes.items():
        (template / relative).parent.mkdir(parents=True, exist_ok=True)
        (template / relative).write_bytes(content)
    for relative in removals:
        (template / relative).unlink()
    return changed


def use_utf8_output() -> None:
    """Windows 콘솔(cp949)에서도 한글 출력이 깨지지 않게 한다."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="복제한 그누보드7 사용자 템플릿의 머리를 한 줄로 바꾼다.")
    parser.add_argument("template", help="템플릿 폴더")
    parser.add_argument("--dry-run", action="store_true", help="바뀔 파일만 알리고 쓰지 않는다")
    parser.add_argument("--update", action="store_true", help="이미 적용한 템플릿을 지금의 자산으로 맞춘다(--base 필요)")
    parser.add_argument("--base", help="기본 템플릿 폴더 — --update 때 머리와 꼬리를 이 원본에서 다시 만든다")
    use_utf8_output()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        changed = apply_one_row_header(
            Path(args.template), dry_run=args.dry_run, update=args.update, base=Path(args.base) if args.base else None
        )
    except ApplyError as error:
        print(f"적용하지 못했습니다. {error}", file=sys.stderr)
        return 1
    if not changed:
        print("지금의 자산과 같습니다. 바꾼 것이 없습니다." if args.update else "이미 한 줄 머리가 적용돼 있습니다. 바꾼 것이 없습니다.")
        return 0
    print("바뀔 파일:" if args.dry_run else "바꾼 파일:")
    for name in changed:
        print(f"  {name}")
    if not args.dry_run:
        print(f"다음: 굽고(python tools/bake.py {args.template}) 빌드한다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
