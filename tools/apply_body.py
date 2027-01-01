"""복제한 그누보드7 사용자 템플릿의 서브 화면 본문을 한국형 짜임으로 바꾼다.

머리·서브 비주얼(apply_header.py)과 움직임(apply_motion.py)만 바꾸면 본문은 기본 템플릿 그대로라,
색과 모서리만 다른 같은 사이트가 된다. 이 도구는 본문에서 가장 자주 보이는 두 곳을 바꾼다.

하는 일:
    1. 상품 카드(ProductCard.tsx) — 상자를 걷고 사진을 먼저 세운다. 이름 두 줄, 「할인율 + 판매가」, 정가,
       리뷰 수가 있을 때만 별점, 라벨은 사진 밖 아래. 기본 카드의 「할인율 0 이면 숫자 0 이 보이는」 결함도 고친다.
       카드 시험(ProductCard.test.tsx)의 「별 다섯 개」 묶음도 새 카드의 시험으로 바꾼다.
    2. 게시판 일반형 목록(layouts/partials/board/types/basic/index.g7.html) — 굵은 윗선의 표, 건수 줄,
       분류 탭, 목록 아래 가운데 검색(assets/body/board-list.g7.html 을 통째로 복사). 갤러리형 목록
       (types/gallery/index.g7.html)은 같은 자산의 표 자리에 사진 격자(board-gallery-grid.g7.html)를 넣어 만든다 —
       사진 위에 글을 겹치지 않고 아래에 두 줄 제목과 「작성자 · 날짜 · 조회」, 휴대폰 두 칸·넓은 화면 네 칸.
       카드형 목록(types/card/index.g7.html)은 같은 자산에 웹진형 줄 목록(board-card-rows.g7.html)을 넣는다 —
       줄마다 왼쪽 사진, 오른쪽 분류·제목·요약 두 줄·「작성자 · 날짜 · 조회」(LIST_TYPES 표).
    3. 글 보기(types/basic/show, 댓글·답글·아래 목록 조각) — 동작은 두고 겉모양만. 둥근 상자와 그림자를 굵은 윗선의
       평면으로 바꾸고 상자 안쪽 여백을 줄인다(RESTYLES 표). 테마의 지금 파일에서 그 자리만 바꾼다.
    4. 글쓰기 — 둥근 상자를 걷고 폼 위에 굵은 윗선, 넓은 화면에서 「이름표 왼쪽 | 입력칸 오른쪽」 줄, 단추는 가운데.
       필드 칸에 클래스가 없어 main.css 의 표식 구간(g7-harness:korean-body, assets/body/body.css)이 맡는다.
    5. 건수 줄의 번역 키(board.list_total, board.list_page)를 ko/en 에 없을 때만 더한다.
    6. 확장의 색 — 확장(쿠키 안내, 쇼핑몰의 현금영수증·통화 선택·배송지 카드, 주소 찾기…)이 자기 이름의 변수로 따로 든
       파랑·회색을 테마의 같은 단계에 잇는 규칙을 표식 구간 끝에 만든다(EXTENSION_NAMESPACES 에 설치본에서 찾은 것을 더한다).
    7. 사진 부품(Img.tsx) — 테마에 넣은 사진의 주소(`/api/templates/assets/<식별자>/images/…`)를 서버의 자산 주소 모드에
       맞춘다. 확장자 없는 모드에서는 `?file=` 꼴로 바꾼다(authoring 1절의 「테마에 넣는 사진」).
    8. 홈 본문의 좌우 여백(layouts/home.g7.html) — 원본은 본문 상자 여백 안에 컨테이너 좌우 여백을 한 번 더 둬서 본문이 머리
       로고보다 안쪽(데스크톱 32px)에서 시작한다. 컨테이너는 위아래 여백만 두고, 히어로 글 상자 값도 본문 상자 값 한 번으로(RESTYLES 표).
    9. 전폭 색 띠 — 본문 상자 안의 구역 배경을 화면 양 끝까지 칠하는 클래스 `g7-band`(assets/body/body.css, 쓰는 법은 authoring 1절).
   10. 글 속의 표(HtmlContent.tsx) — 게시글·문서·상품 설명의 표에서 낱말이 글자마다 끊기지 않게 하고, 화면보다 넓은 표는 그 표만
       좌우로 민다(assets/body/contentTables.ts 와 그 시험을 src/support/ 에 복사).

상품 카드는 늘 기본 템플릿의 원본에서 다시 만든다(--base, 기본값은 템플릿 폴더 옆의 sirsoft-basic).
그래서 처음 적용과 갱신이 같은 명령이고 몇 번 돌려도 결과가 같다. 두 파일을 손으로 고친 내용은 사라진다.
기본 템플릿에서 표식 문장을 못 찾으면 아무 파일도 고치지 않고 멈춘다(기본 템플릿이 달라졌다는 뜻이다).

사용법:
    python tools/apply_body.py <템플릿 폴더> [--base <기본 템플릿 폴더>] [--dry-run]

적용한 뒤에는 굽고(python tools/bake.py <템플릿>) 빌드한다.
종료 코드: 적용했거나 이미 같으면 0, 적용할 수 없으면 1.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from apply_header import (
    MARK_BEGIN,
    MARK_END,
    ApplyError,
    append_marked,
    find_once,
    merge_lang,
    read_required,
    replace_marked,
    replace_span,
    use_utf8_output,
)

ASSET_DIR = Path(__file__).resolve().parents[1] / "assets" / "body"
FRAGMENT_FILE = "fragments.txt"
FRAGMENT_MARK = "@@@@ "
BASE_NAME = "sirsoft-basic"

CARD_FILE = Path("src/components/composite/ProductCard.tsx")
CARD_SIGN = "g7-product-card"
CARD_DISCOUNT = "  const hasDiscount = product.discount_rate && product.discount_rate > 0;\n"
CARD_ACTIONS = '    <Div data-card-actions="" className="absolute top-2 right-2 z-10 flex flex-col gap-2">\n'
CARD_BODY = ("  const cardClassName =", "  // 상세로 가는 카드는 링크")
CARD_STARS = ("/**\n * rating_avg(0~5)", "/** 카드 위 둥근 단추 공통 모양")

CARD_TEST_FILE = Path("src/components/composite/__tests__/ProductCard.test.tsx")
CARD_TEST_STARS = ("  describe('별점 (rating_avg / review_count)', () => {", "  describe('다중 통화 표시")

BOARD_LIST_FILE = Path("layouts/partials/board/types/basic/index.g7.html")
BOARD_LIST_ASSET = "board-list.g7.html"
GALLERY_FILE = Path("layouts/partials/board/types/gallery/index.g7.html")
WEBZINE_FILE = Path("layouts/partials/board/types/card/index.g7.html")
LIST_TABLE = ("    <!-- 표형 목록 —", "    <!-- 빈 상태 안내")


def list_type_head(mark: str, kind: str, body: str, asset: str, type_name: str) -> str:
    return (
        f"<!-- g7-harness:{mark} — 한국형 {kind} 게시판 목록. 하네스 도구(apply_body.py)가 일반형 목록 자산(board-list)의 "
        f"표 자리에 {body}({asset.removesuffix('.g7.html')})를 넣어 만들고 통째로 갈아 끼우므로, 손으로 고친 내용은 다음 적용 때 사라진다. "
        "머리·분류 탭·건수 줄·아래 검색은 일반형 목록과 같다. -->\n"
        f'<partial description="게시판 {type_name} 인덱스 — 한국형 목록. 헤더 + 분류 탭 + 건수 줄 + {body} + 빈상태 + 글쓰기 + 페이지네이션 + 아래 검색">\n'
    )


# 일반형 목록의 표 자리만 바꿔 만드는 목록 유형 — (만들 파일, 표 자리에 넣을 조각, 머리 두 줄)
LIST_TYPES = (
    (GALLERY_FILE, "board-gallery-grid.g7.html", list_type_head("board-gallery", "사진", "사진 격자", "board-gallery-grid.g7.html", "갤러리형(gallery)")),
    (WEBZINE_FILE, "board-card-rows.g7.html", list_type_head("board-webzine", "웹진형", "사진·요약 줄 목록", "board-card-rows.g7.html", "카드형(card)")),
)

SHOW_FILE = Path("layouts/partials/board/types/basic/show.g7.html")
COMMENT_FILE = Path("layouts/partials/board/show/_comment_section.g7.html")
REPLY_FILE = Path("layouts/partials/board/show/_reply_section.g7.html")
SIBLING_FILE = Path("layouts/partials/board/show/_sibling_list.g7.html")
PRODUCT_PAGE = Path("layouts/shop/show.g7.html")
PRODUCT_INFO_FILE = Path("layouts/partials/shop/detail/_info_summary.g7.html")
PURCHASE_CARD_FILE = Path("layouts/partials/shop/detail/_purchase_card.g7.html")
ORDER_LIST_FILE = Path("layouts/partials/mypage/orders/_list.g7.html")
INQUIRY_LIST_FILE = Path("layouts/partials/mypage/inquiries/_list.g7.html")
NOTIFICATION_LIST_FILE = Path("layouts/partials/mypage/notifications/_list.g7.html")
ORDER_COMPLETE_PAGE = Path("layouts/shop/order_complete.g7.html")
ORDER_COMPLETE_TOP = '      <div class="max-w-2xl mx-auto">\n        <!-- 무통장입금/가상계좌 결제 대기 헤더 -->\n'
BOARD_SHOW_PAGE = Path("layouts/board/show.g7.html")
BOARD_FORM_PAGE = Path("layouts/board/form.g7.html")
CART_LAYOUT = Path("layouts/shop/cart.g7.html")
CHECKOUT_LAYOUT = Path("layouts/shop/checkout.g7.html")
CART_LIST = Path("layouts/partials/shop/_cart_list.g7.html")
# 장바구니 한 줄 — 원본은 체크·사진·정보·소계가 한 줄이라 375px 에서 정보 칸이 94px 로 줄어 「무료 / 배송」처럼 낱말이 끊겼다.
# 휴대폰에서는 줄을 감싸 내려 소계를 정보 아래 한 줄로 보낸다(정보 칸 약 180px)
CART_ITEM_FILE = Path("layouts/partials/shop/_cart_item.g7.html")
SHOP_INDEX_FILE = Path("layouts/shop/index.g7.html")
SHIPPING_ROW = 'applied_shipping_policy}}" class='
# 옛 글은 여는 줄과 그 다음 줄을 함께 잡는다 — 새 글 안에 옛 글이 그대로 들어 있으면 다시 돌릴 때 또 넣는다
CART_ITEM_ROOT = ('  <div data-testid="cart-item" class="flex gap-4 p-4">\n', "    <!-- 체크박스 -->\n")
CART_ITEM_SUBTOTAL = (
    '    <div class="flex flex-col items-end justify-center">\n',
    '      <span class="text-xs text-muted">$t:shop.cart.subtotal</span>\n',
)
CART_ITEM_SWAPS = (
    (
        "".join(CART_ITEM_ROOT),
        CART_ITEM_ROOT[0] + '    <responsive on="mobile" class="flex flex-wrap gap-x-3 gap-y-3 p-4"/>\n' + CART_ITEM_ROOT[1],
    ),
    (
        "".join(CART_ITEM_SUBTOTAL),
        CART_ITEM_SUBTOTAL[0]
        + '      <responsive on="mobile" class="w-full flex flex-wrap items-baseline justify-end gap-x-2 pt-3 border-t border-gray-100 dark:border-gray-700"/>\n'
        + CART_ITEM_SUBTOTAL[1],
    ),
)
ORDER_STEP_TITLES = ("$t:shop.cart.title", "$t:shop.checkout.title", "$t:shop.order_complete.title")
FORM_FILE = Path("layouts/partials/board/types/basic/form.g7.html")
POST_FORM_FILE = Path("layouts/partials/board/form/_post_form.g7.html")
FLAT_TOP = "border-t-2 border-gray-900 dark:border-gray-300"
CARD_BOX = 'class="bg-white dark:bg-gray-800 rounded-lg shadow"'


def order_steps(active: int, indent: str) -> str:
    """주문 단계 표시(01 장바구니 › 02 주문서 작성 › 03 주문 완료) — 지금 단계만 짙게 칠하고 aria-current 로 알린다."""
    items = []
    for number, title in enumerate(ORDER_STEP_TITLES, start=1):
        on = number == active
        tone = "font-bold text-gray-900 dark:text-white" if on else "text-gray-600 dark:text-gray-400"
        dot = (
            "bg-gray-900 text-white dark:bg-white dark:text-gray-900"
            if on
            else "border border-gray-300 text-gray-600 dark:border-gray-600 dark:text-gray-400"
        )
        current = ' aria-current="step"' if on else ""
        if number > 1:
            items.append(f'{indent}  <li aria-hidden="true" class="text-gray-400 dark:text-gray-500"><icon name="chevron-right" size="xs"/></li>')
        items.append(
            f'{indent}  <li{current} class="flex items-center gap-1.5 whitespace-nowrap {tone}">'
            f'<span class="inline-flex items-center justify-center w-6 h-6 rounded-full text-[0.6875rem] font-bold tabular-nums {dot}">0{number}</span>'
            f"<span>{title}</span></li>"
        )
    body = "\n".join(items)
    return f'{indent}<ul aria-label="$t:shop.order_steps.label" class="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">\n{body}\n{indent}</ul>\n'


STEPS_ROW = "flex flex-wrap items-end justify-between gap-x-6 gap-y-3 pb-4 border-b-2 border-gray-900 dark:border-gray-300"
CART_TITLE = (
    '      <h1 class="text-2xl font-bold text-gray-900 dark:text-white mb-6 flex items-center gap-2">\n'
    '        <icon name="shopping-cart" class="text-2xl"/>\n'
    "        <span>$t:shop.cart.title</span>\n"
    "      </h1>\n"
)
CHECKOUT_TITLE = (
    '        <h1 class="text-2xl font-bold text-gray-900 dark:text-white">\n'
    '          <responsive on="portable" class="text-xl font-bold text-gray-900 dark:text-white"/>\n'
    "          $t:shop.checkout.title\n"
    "        </h1>\n"
)
# 마이페이지 메뉴의 묶음 — 탭 조각의 탭 목록을 통째로 갈아 끼우고(순서와 group), 탭 부품은 묶음 이름을 그릴 수 있게 고친다
MYPAGE_TABS_FILE = Path("layouts/partials/mypage/_tab_navigation.g7.html")
MYPAGE_TABS_SPAN = ('    <prop name="tabs">\n', "    </prop>\n")
TAB_FILE = Path("src/components/composite/TabNavigation.tsx")
TAB_SWAPS = (
    (
        "  href?: string;\n}\n\nexport interface TabNavigationProps {",
        "  href?: string;\n"
        "  /** 묶음 이름 — 앞 탭과 다르면 그 탭 앞에 이름을 한 번 그린다(넓은 화면의 세로 메뉴에서만 보인다) */\n"
        "  group?: string;\n}\n\nexport interface TabNavigationProps {",
    ),
    (
        "    const active = activeIndex >= 0 ? (nav?.children[activeIndex] as HTMLElement | undefined) : undefined;",
        "    const tabsOnly = nav ? [...nav.children].filter((child) => !child.hasAttribute('data-tab-group')) : [];\n"
        "    const active = activeIndex >= 0 ? (tabsOnly[activeIndex] as HTMLElement | undefined) : undefined;",
    ),
    (
        "        {visibleTabs.map((tab) => {\n          const tabContent = (",
        "        {visibleTabs.map((tab, index) => {\n"
        "          // 묶음 이름 — 앞 탭과 묶음이 다를 때 그 첫 탭 앞에 한 번. 기본은 숨기고 넓은 화면의 세로 메뉴(main.css)에서만 보인다.\n"
        "          // 탭 목록 안의 글이라 화면 읽기에서는 감춘다(탭 이름만 차례로 읽힌다)\n"
        "          const groupLabel =\n"
        "            tab.group && tab.group !== visibleTabs[index - 1]?.group ? (\n"
        '              <span key={`group-${tab.id}`} data-tab-group="" aria-hidden="true" className="hidden">\n'
        "                {tab.group}\n"
        "              </span>\n"
        "            ) : null;\n"
        "          const tabContent = (",
    ),
    (
        "          if (link && !link.external) {\n            return (\n              <a\n",
        "          if (link && !link.external) {\n            return [\n              groupLabel,\n              <a\n",
    ),
    ("              </a>\n            );\n          }\n", "              </a>,\n            ];\n          }\n"),
    ("          return (\n            <Button\n", "          return [\n            groupLabel,\n            <Button\n"),
    ("            </Button>\n          );\n        })}", "            </Button>,\n          ];\n        })}"),
)
RAIL_FILE = Path("src/components/composite/ProductRail.tsx")
RAIL_HEAD_OLD = (
    '      <Div className="flex justify-between items-center mb-4">\n'
    '        <H2 id={headingId} className="text-lg font-bold text-gray-900 dark:text-white flex items-center gap-2">\n'
    "          {icon ? <Icon name={icon} className={iconClassName} /> : null}\n"
    "          <Span>{title}</Span>\n"
    "        </H2>\n"
)
RAIL_HEAD_NEW = (
    "      <Div className={title ? 'flex justify-between items-center mb-4' : 'flex justify-end items-center mb-4'}>\n"
    "        {title ? (\n"
    '          <H2 id={headingId} className="text-lg font-bold text-gray-900 dark:text-white flex items-center gap-2">\n'
    "            {icon ? <Icon name={icon} className={iconClassName} /> : null}\n"
    "            <Span>{title}</Span>\n"
    "          </H2>\n"
    "        ) : null}\n"
)
IMG_FILE = Path("src/components/basic/Img.tsx")
IMG_SRC_OLD = "  const finalSrc = sited !== undefined && preset ? thumbUrl(sited, preset) : sited;\n"
# 테마에 넣은 사진(public/images → dist/images)의 주소는 레이아웃이 확장자 꼴로 적는다. 서버가 확장자 없는 자산 주소
# 모드면 그 꼴이 404 라, 코어가 확장 번들에 열어 둔 변환기로 `?file=` 꼴로 바꾼다(다른 모드에서는 그대로 돌려준다)
IMG_SRC_NEW = (
    "  // 테마에 넣은 사진(`/api/templates/assets/<식별자>/images/…`)은 서버의 자산 주소 모드를 따른다 — 확장자 없는\n"
    "  // 모드면 `?file=` 꼴로 바꾼다(코어 `G7Core.asset.convertToCurrentMode`, 다른 모드에서는 그대로 돌려준다)\n"
    "  const bundled = sited !== undefined && sited.includes('/api/templates/assets/')\n"
    "    ? ((window as any).G7Core?.asset?.convertToCurrentMode?.(sited) ?? sited)\n"
    "    : sited;\n"
    "  const finalSrc = sited !== undefined && preset ? thumbUrl(sited, preset) : bundled;\n"
)
# 글 속의 표 — 정화가 끝난 본문을 화면에 넣기 전에 표마다 미는 상자를 씌운다(assets/body/contentTables.ts)
CONTENT_FILE = Path("src/components/composite/HtmlContent.tsx")
CONTENT_IMPORTS = (
    "import { decorateContentImages, ZOOM_ATTR } from '../../support/contentImages';\n",
    "import { stripThumb } from '../../support/thumbnail';\n",
)
CONTENT_OUTPUT = ("    });\n\n", "    // 직렬화는 그 그릇에서 한 번만 한다\n")
CONTENT_SWAPS = (
    ("".join(CONTENT_IMPORTS), "import { decorateContentTables } from '../../support/contentTables';\n".join(CONTENT_IMPORTS)),
    (
        "".join(CONTENT_OUTPUT),
        "    // 표는 낱말을 쪼개지 않고, 화면보다 넓으면 표만 좌우로 민다(한국형 본문, apply_body.py)\n    decorateContentTables(holder);\n\n".join(CONTENT_OUTPUT),
    ),
)
# 템플릿에 새로 넣는 파일 — (자산 이름, 템플릿 안의 자리)
NEW_FILES = (
    ("contentTables.ts", Path("src/support/contentTables.ts")),
    ("contentTables.test.tsx", Path("src/support/__tests__/contentTables.test.tsx")),
)
# 홈 본문의 좌우 여백 — 홈은 공통 틀의 본문 상자(main_content: px-4, 데스크톱 max-w-7xl mx-auto px-8) 안에 들어가는데, 원본은
# 그 안의 컨테이너에 좌우 여백(px-4 · 태블릿 px-6 · 데스크톱 px-8)을 한 번 더 둔다. 그래서 본문이 머리 로고보다 데스크톱 32px ·
# 태블릿 24px · 휴대폰 16px 안쪽에서 시작하고 휴대폰 글 칸이 32px 좁아진다. 컨테이너는 위아래 여백만 두고, 두 여백을 더한
# 값으로 맞춰 둔 히어로 글 상자(home_hero 의 contentClass)도 본문 상자 값 한 번으로(쇼핑몰 메인 shop_hero 와 같은 값) 바꾼다.
# 테마가 홈 구역을 새로 짜도 이 세 자리(설명 주석, 히어로 자리 줄, 컨테이너 줄과 그 폭 분기 두 줄)는 원본 그대로 남는다
HOME_FILE = Path("layouts/home.g7.html")
HOME_HERO_OLD = (
    "      홈 본문은 _user_base main_content 여백(px-4, 데스크톱 px-8) 안에 아래 컨테이너 여백(px-4, 태블릿 px-6, 데스크톱 px-8)을 한 번 더 두므로,\n"
    "      히어로가 카드 영역과 같은 폭이 되게 두 여백을 더한 값을 넘긴다(휴대폰 32px · 태블릿 40px · 데스크톱 64px). 폭마다 바뀌는 값은 Tailwind 폭 접두가 아니라\n"
    "      기기별 속성(contentClass 기본 · contentClassTablet 태블릿 · contentClassDesktop 데스크톱)으로 넘기고, 조각이 엔진 responsive 로 고른다 -->\n"
    '    <extension-point name="home_hero" data-ref="home_hero_slot" contentClass="px-8" contentClassTablet="px-10" contentClassDesktop="max-w-7xl mx-auto px-16">\n'
)
HOME_HERO_NEW = (
    "      홈 본문은 _user_base main_content 여백(px-4, 데스크톱 px-8) 한 번만 쓴다 — 아래 컨테이너는 위아래 여백만 두어 본문이 머리 로고·꼬리와\n"
    "      같은 선에서 시작한다(한국형 본문, apply_body.py). 히어로도 본문 상자와 같은 값을 넘겨 글 상자가 같은 선에 선다(휴대폰·태블릿 16px · 데스크톱 32px).\n"
    "      폭마다 바뀌는 값은 Tailwind 폭 접두가 아니라 기기별 속성(contentClass 기본 · contentClassDesktop 데스크톱)으로 넘기고, 조각이 엔진 responsive 로 고른다 -->\n"
    '    <extension-point name="home_hero" data-ref="home_hero_slot" contentClass="px-4" contentClassDesktop="max-w-7xl mx-auto px-8">\n'
)
HOME_CONTAINER_OLD = (
    '    <container data-type="layout" class="py-6 px-4">\n'
    '      <responsive on="tablet" class="py-6 px-6"/>\n'
    '      <responsive on="desktop" class="py-6 px-8"/>\n'
)
HOME_CONTAINER_NEW = '    <container data-type="layout" class="py-6">\n'
# 글 보기의 겉모양만 바꾸는 자리 — (파일, 옛 글, 새 글). 글 보기 조각에는 비밀글·반응·신고 같은 동작이 촘촘해
# 통째로 갈아 끼우지 않고, 상자(둥근 모서리·그림자)를 굵은 윗선의 평면으로 바꾸고 상자 안쪽 여백만 줄인다.
# 테마의 지금 파일에서 바꾸므로 다른 곳을 고친 내용은 남는다. 새 글이 이미 있으면 바꾼 것으로 본다.
RESTYLES = (
    (SHOW_FILE, f"<div {CARD_BOX}>", f'<div data-post-view="korean" class="{FLAT_TOP} border-b border-b-gray-200 dark:border-b-gray-700">'),
    (SHOW_FILE, 'class="p-6 pb-2 border-b border-gray-200 dark:border-gray-700"', 'class="px-1 pt-6 pb-4 border-b border-gray-200 dark:border-gray-700"'),
    (SHOW_FILE, '<div class="p-6">', '<div class="px-1 py-8">'),
    (SHOW_FILE, 'class="mx-6 mt-4 p-4 bg-gray-50', 'class="mx-1 mt-4 p-4 bg-gray-50'),
    (SHOW_FILE, 'gap-2 px-6 py-4 border-t border-gray-200 dark:border-gray-700"', 'gap-2 px-1 py-4 border-t border-gray-200 dark:border-gray-700"'),
    (SHOW_FILE, 'class="mt-6 bg-white dark:bg-gray-800 rounded-lg shadow"', f'class="mt-10 {FLAT_TOP}"'),
    (COMMENT_FILE, f"<div {CARD_BOX}>", f'<div data-comment-section="korean" class="mt-4 {FLAT_TOP}">'),
    (COMMENT_FILE, "justify-between px-6 pt-6 pb-4", "justify-between px-1 pt-5 pb-4"),
    (REPLY_FILE, f"<div {CARD_BOX}>", f'<div class="mt-4 {FLAT_TOP}">'),
    (REPLY_FILE, '<div class="px-6 pt-6 pb-4 border-b', '<div class="px-1 pt-5 pb-4 border-b'),
    (SIBLING_FILE, 'class="mt-6 bg-white dark:bg-gray-800 rounded-lg shadow overflow-hidden"', f'class="mt-10 {FLAT_TOP}"'),
    # 글 보기·글쓰기의 바깥 칸 폭 — 원본은 max-w-4xl 이라 목록(폭 전체)에서 글을 열면 본문 칸이 줄어든다. 목록과 같은 폭으로
    (BOARD_SHOW_PAGE, 'class="py-8 max-w-4xl mx-auto">', 'class="py-8">'),
    (BOARD_FORM_PAGE, 'class="py-8 max-w-4xl mx-auto">', 'class="py-8">'),
    (FORM_FILE, '<div class="bg-white dark:bg-gray-800 rounded-lg shadow p-6">', '<div data-post-form="korean">'),
    (POST_FORM_FILE, 'class="flex justify-end gap-3 pt-4 border-t', 'class="flex justify-center gap-3 pt-6 border-t'),
    # 장바구니·주문서 — 제목 옆에 주문 단계, 그 아래 굵은 선. 상품 목록은 그림자를 걷어 평면으로.
    # 요약 상자는 그대로 둔다 — 원본 시험이 넓은 화면과 휴대폰의 상자 모양(바탕·모서리·그림자)이 같은지 잰다
    (
        CART_LAYOUT,
        CART_TITLE,
        f'      <!-- 제목과 주문 단계 — 한국 쇼핑몰의 주문 흐름 표시. 굵은 아랫선이 아래 목록과 나눈다 -->\n      <div data-order-steps="1" class="{STEPS_ROW} mb-6">\n'
        + CART_TITLE.replace(" mb-6 flex", " flex").replace("\n      ", "\n        ").replace("      <h1", "        <h1", 1)
        + order_steps(1, "        ")
        + "      </div>\n",
    ),
    (
        CHECKOUT_LAYOUT,
        CHECKOUT_TITLE,
        f'        <!-- 제목과 주문 단계 — 한국 쇼핑몰의 주문 흐름 표시 -->\n        <div data-order-steps="2" class="{STEPS_ROW}">\n'
        + CHECKOUT_TITLE.replace("\n        ", "\n          ").replace("        <h1", "          <h1", 1)
        + order_steps(2, "          ")
        + "        </div>\n",
    ),
    (
        ORDER_COMPLETE_PAGE,
        ORDER_COMPLETE_TOP,
        '      <div class="max-w-2xl mx-auto">\n'
        f'        <!-- 주문 단계 — 마지막 단계(03 주문 완료)를 짙게. 장바구니·주문서와 같은 표시 -->\n        <div data-order-steps="3" class="flex justify-center pb-6 mb-8 border-b-2 border-gray-900 dark:border-gray-300">\n'
        + order_steps(3, "          ")
        + "        </div>\n        <!-- 무통장입금/가상계좌 결제 대기 헤더 -->\n",
    ),
    # 상품 상세의 탭 줄 — 이름(data-ref, 화면에서는 id)을 붙여 main.css 표식 구간이 폭 전체를 같은 칸으로 나누고 머리 아래에 붙인다
    (
        PRODUCT_PAGE,
        '<tab-navigation data-type="composite" :tabHrefMergeQuery="true"',
        '<tab-navigation data-type="composite" data-ref="productDetailTabs" :tabHrefMergeQuery="true"',
    ),
    # 상품 상세의 사진·구매 칸 — 표식만 붙이고 모양은 main.css 표식 구간이 맡는다(사진 칸을 넓게, 정보 줄의 이름표 폭을
    # 하나로, 구매 상자를 걷고 굵은 윗선·「이름표 왼쪽, 선택 칸 오른쪽」 줄·큰 총액·높은 단추). 옵션 조각은 휴대폰의
    # 선택 시트도 같이 쓰므로 표식은 넓은 화면의 구매 상자에만 단다
    (PRODUCT_PAGE, '<div class="flex flex-col mb-8">', '<div data-product-detail="korean" class="flex flex-col mb-8">'),
    (PRODUCT_PAGE, '<div class="w-full mb-4 transition-opacity', '<div data-product-gallery="" class="w-full mb-4 transition-opacity'),
    (PRODUCT_PAGE, '<div class="w-full space-y-4">', '<div data-product-summary="" class="w-full space-y-4">'),
    (PRODUCT_INFO_FILE, '<div class="space-y-4">', '<div data-product-info="korean" class="space-y-4">'),
    (
        PURCHASE_CARD_FILE,
        "<div data-if=\"{{product.data?.sales_status === 'on_sale'}}\" class=\"card-plain p-5\">",
        "<div data-purchase-card=\"korean\" data-if=\"{{product.data?.sales_status === 'on_sale'}}\" class=\"card-plain p-5\">",
    ),
    # 주문서의 왼쪽 칸(주문 상품·할인·적립금·주문자·배송지·결제) — 표식만 붙이고 main.css 표식 구간이 구획 상자를 걷어 굵은
    # 윗선으로 나누고, 768px 이상에서 입력칸을 「왼쪽 회색 이름표 칸, 오른쪽 입력칸」 줄로 펼친다
    (CHECKOUT_LAYOUT, '<div class="col-span-2 space-y-6">', '<div data-checkout-form="korean" class="col-span-2 space-y-6">'),
    # 마이페이지 주문내역 — 목록 칸에 표식만 붙이고 main.css 표식 구간이 주문 카드를 걷어 굵은 윗선 아래 「주문일·주문번호 회색 띠 →
    # 상품 줄 → 오른쪽 결제 금액·단추」 묶음으로 펼친다. 위의 단계 요약은 색 원 대신 건수를 큰 숫자로(칸에 원래 있는 data-summary-count)
    (
        ORDER_LIST_FILE,
        '    <div class="space-y-4">\n      <responsive on="portable" class="space-y-3"/>\n      <!-- 주문 카드 반복 -->',
        '    <div data-order-list="korean" class="space-y-4">\n      <responsive on="portable" class="space-y-3"/>\n      <!-- 주문 카드 반복 -->',
    ),
    # 마이페이지 상품 문의 — 문의 카드 목록 칸에 원본 이름이 없어 표식만 붙인다(모양은 body.css). 리뷰 목록은 원본 이름이 있다
    (
        INQUIRY_LIST_FILE,
        '<div data-if="{{myInquiries.data.items &amp;&amp; myInquiries.data.items.length > 0}}" class="space-y-3">',
        '<div data-inquiry-list="korean" data-if="{{myInquiries.data.items &amp;&amp; myInquiries.data.items.length > 0}}" class="space-y-3">',
    ),
    # 마이페이지 알림 — 머리 줄과 알림 줄을 품은 흰 상자에 원본 이름이 없어 표식만 붙인다(모양은 body.css)
    (
        NOTIFICATION_LIST_FILE,
        '<div class="bg-white dark:bg-gray-800 rounded-lg overflow-hidden">',
        '<div data-notification-list="korean" class="bg-white dark:bg-gray-800 rounded-lg overflow-hidden">',
    ),
    (CART_LIST, 'class="bg-gray-100 dark:bg-gray-700 rounded-lg shadow p-4"', 'class="bg-gray-50 dark:bg-gray-800/60 rounded-lg px-4 py-3"'),
    (CART_LIST, 'class="bg-white dark:bg-gray-800 rounded-lg shadow overflow-hidden"', 'class="border-y border-gray-200 dark:border-gray-700 overflow-hidden"'),
    # 상품 줄 — 홈의 새 구역은 머리글을 조각이 가지고 줄에는 제목을 주지 않는다(authoring 7절). 원본은 제목이 없어도
    # 빈 <h2> 를 그려 화면 읽기 프로그램이 빈 제목을 읽으므로, 제목이 있을 때만 그리고 없으면 넘김 단추만 오른쪽에 둔다
    (RAIL_FILE, RAIL_HEAD_OLD, RAIL_HEAD_NEW),
    *((CART_ITEM_FILE, old, new) for old, new in CART_ITEM_SWAPS),
    # 배송 정책 줄(아이콘 · 정책 이름 · / · 배송비) — 정책 이름이 길면 배송비 칸이 42px 로 줄어 「12,500원」이 꺾였다. 넘치면 다음 줄로 감싼다
    *(
        (relative, f'{SHIPPING_ROW}"flex items-center gap-2 mt-1">', f'{SHIPPING_ROW}"flex flex-wrap items-center gap-x-2 gap-y-0.5 mt-1">')
        for relative in (CART_ITEM_FILE, Path("layouts/partials/shop/_checkout_items.g7.html"))
    ),
    *((TAB_FILE, old, new) for old, new in TAB_SWAPS),
    (IMG_FILE, IMG_SRC_OLD, IMG_SRC_NEW),
    *((CONTENT_FILE, old, new) for old, new in CONTENT_SWAPS),
    # 상품 목록의 원본 제목 줄(「쇼핑 / 다양한 상품을 만나보세요」) — 서브 비주얼이 구역 이름과 탭을 보여 주면 같은 말을 한 번 더 한다.
    # 표식만 달고, 서브 비주얼이 있을 때 눈에서만 숨기는 것은 body.css 가 한다(화면 읽기에는 h1 을 남긴다)
    (
        SHOP_INDEX_FILE,
        '<div class="mb-6">\n        <h1 class="text-2xl font-bold text-gray-900 dark:text-white flex items-center gap-2">',
        '<div data-shop-list-title="" class="mb-6">\n        <h1 class="text-2xl font-bold text-gray-900 dark:text-white flex items-center gap-2">',
    ),
    (HOME_FILE, HOME_HERO_OLD, HOME_HERO_NEW),
    (HOME_FILE, HOME_CONTAINER_OLD, HOME_CONTAINER_NEW),
)

SEARCH_TEST_FILE = Path("__tests__/layouts/board-list-search-field.test.tsx")
# 원본 시험이 기본 목록의 구조(검색 줄을 오른쪽으로 미는 ml-auto)를 모집단에 있어야 한다고 본다. 한국형 목록은 검색을
# 목록 아래 가운데로 옮겨 그 자리가 없으므로, 같은 뜻(검색칸의 폭 분기가 모집단에 있다)을 새 자리로 잰다.
THUMB_TEST_FILE = Path("__tests__/layouts/thumbnail-preset-layouts.test.tsx")
# 원본 시험이 홈 컨테이너의 좌우 여백과 그 두 배인 히어로 값을 그대로 잰다. 홈 본문의 여백을 한 번으로 줄였으므로(HOME_FILE)
# 같은 뜻(히어로 글 상자가 아래 본문과 같은 폭)을 「컨테이너는 위아래 여백만, 히어로는 본문 상자 값」으로 잰다
HERO_TEST_FILE = Path("__tests__/layouts/hero-extension-points.test.tsx")
HERO_TEST_OLD = (
    "    // 홈 본문은 공통 틀 본문 상자(px-4 · 데스크톱 max-w-7xl mx-auto px-8) 안에 컨테이너 여백을 한 번 더 둔다 —\n"
    "    // 히어로는 두 여백을 더한 값이라야 아래 카드 줄과 같은 폭이 된다(휴대폰 16+16 · 태블릿 16+24 · 데스크톱 32+32)\n"
    "    const main = mainContent();\n"
    "    expect(main.props.className).toContain('px-4');\n"
    "    expect(main.responsive.desktop.props.className).toContain('max-w-7xl mx-auto px-8');\n"
    "    const container = (home.slots.content as Node[])[0];\n"
    "    expect(container.name).toBe('Container');\n"
    "    expect(container.props.className).toBe('py-6 px-4');\n"
    "    expect(container.responsive.tablet.props.className).toBe('py-6 px-6');\n"
    "    expect(container.responsive.desktop.props.className).toBe('py-6 px-8');\n"
    "    // 폭마다 다른 값은 Tailwind 폭 접두(md:)가 아니라 기기별 속성으로 넘긴다 — 히어로 조각이 엔진 responsive 로 고른다\n"
    "    expect(top[0].props).toEqual({ contentClass: 'px-8', contentClassTablet: 'px-10', contentClassDesktop: 'max-w-7xl mx-auto px-16' });\n"
)
HERO_TEST_NEW = (
    "    // 홈 본문은 공통 틀 본문 상자(px-4 · 데스크톱 max-w-7xl mx-auto px-8)의 여백 한 번만 쓴다 — 컨테이너는 위아래 여백만 두어\n"
    "    // 본문이 머리 로고·꼬리와 같은 선에서 시작하고, 히어로도 본문 상자와 같은 클래스를 넘긴다(한국형 본문, apply_body.py)\n"
    "    const main = mainContent();\n"
    "    expect(main.props.className).toContain('px-4');\n"
    "    expect(main.responsive.desktop.props.className).toContain('max-w-7xl mx-auto px-8');\n"
    "    const container = (home.slots.content as Node[])[0];\n"
    "    expect(container.name).toBe('Container');\n"
    "    expect(container.props.className).toBe('py-6');\n"
    "    expect(container.responsive ?? {}).toEqual({});\n"
    "    // 폭마다 다른 값은 Tailwind 폭 접두(md:)가 아니라 기기별 속성으로 넘긴다 — 히어로 조각이 엔진 responsive 로 고른다\n"
    "    expect(top[0].props).toEqual({ contentClass: 'px-4', contentClassDesktop: 'max-w-7xl mx-auto px-8' });\n"
    "    expect(main.props.className).toContain(top[0].props.contentClass);\n"
    "    expect(main.responsive.desktop.props.className).toContain(top[0].props.contentClassDesktop);\n"
)
TEST_SWAPS = (
    # 마이페이지 메뉴를 쇼핑·활동·회원 정보로 묶어 순서가 바뀌었다. 원본의 다른 순서 규칙(취소는 주문 바로 뒤, 적립금은
    # 주문과 찜 사이, 스크랩은 게시판 바로 뒤)은 새 순서에서도 지킨다
    (
        Path("__tests__/layouts/mypage-tab-navigation.test.tsx"),
        "            'profile', 'board', 'scrap', 'orders', 'claims', 'mileage', 'coupons', 'reviews', 'activity', 'wishlist', 'addresses', 'notifications', 'inquiries',",
        "            'orders', 'claims', 'mileage', 'coupons', 'wishlist', 'reviews', 'inquiries', 'board', 'scrap', 'activity', 'profile', 'addresses', 'notifications',",
    ),
    # 장바구니·주문서의 할인율 칩이 빨강인지 재던 줄 — 테마 포인트 색으로 바꿨으므로 그 색을 잰다
    (
        Path("__tests__/layouts/listPriceDisplay.test.tsx"),
        (
            "    expect(chip!.props?.className).toContain('text-red');",
            "    expect(chip!.props?.className).toContain('text-blue-600');",
        ),
        "    expect(chip!.props?.className).toContain('text-sale-600');",
    ),
    # 카드형 목록의 썸네일 시험이 원본 카드의 높이(h-48)로 썸네일 칸을 찾는다. 웹진형 사진 칸은 비율(aspect-[4/3])로 잡는다.
    # 재는 것(md 규격·지연 불러오기·서명 주소 보존)은 그대로다
    (
        THUMB_TEST_FILE,
        "String(n.props?.className ?? '').includes('h-48') && !!findNode(n, imgReading('post?.thumbnail'))",
        "String(n.props?.className ?? '').includes('aspect-[4/3]') && !!findNode(n, imgReading('post?.thumbnail'))",
    ),
    (
        SEARCH_TEST_FILE,
        "        // 검색 줄을 오른쪽으로 미는 자리가 모집단에 들어 있다.\n        expect(tokens).toContain('ml-auto');",
        "        // 목록 아래 가운데 검색칸의 폭 분기가 모집단에 들어 있다(한국형 목록, apply_body.py).\n        expect(tokens).toContain('w-64');",
    ),
    (HERO_TEST_FILE, HERO_TEST_OLD, HERO_TEST_NEW),
)

# 할인율 색 — 원본은 늘 빨강이라 테마마다 같은 색이다. 테마의 포인트 색(이 템플릿에서 blue 단계가 곧 포인트 색)으로 바꿔
# 상품 카드와 같은 색으로 맞춘다. 카드는 도구가 늘 원본에서 다시 만들므로, 다섯 곳의 할인율 색은 도구가 함께 맡는다.
# 옛 글을 통째로 찾지 않고 할인율 식이 글자 전부인 요소를 찾아 글자색 클래스만 갈아 끼운다 — 테마가 색을 바꿔 둔
# 곳에서도 멈추지 않고, 같은 색을 쓰는 오류 문구(재고 부족·배송 불가)는 건드리지 않는다
# 색은 테마의 세일 색(sale 단계)이다. 테마가 @theme 에 --color-sale-600·400 을 정하지 않으면 main.css 표식 구간의
# @theme default 가 포인트 색(blue 단계)으로 채운다 — 할인·배지를 포인트와 다른 색으로 두는 시안(세일 레드 + 브라운 포인트)을 따르려고
SALE_RATE = "text-sale-600 dark:text-sale-400"
DISCOUNT_RATES = (
    (Path("layouts/partials/shop/detail/_info_summary.g7.html"), "{{product.data?.discount_rate}}%"),
    (Path("layouts/partials/shop/detail/_price_mobile.g7.html"), "{{product.data?.discount_rate}}%"),
    (Path("layouts/partials/shop/_cart_item.g7.html"), "{{item.product_option?.discount_rate}}%"),
    (Path("layouts/partials/shop/_checkout_items.g7.html"), "{{item.product_option?.discount_rate}}%"),
)
# 글자색 클래스 — text-red-600, dark:text-sale-400, text-[#9c4522]. 크기(text-lg)와 정렬(text-center)은 아니다
TEXT_COLOR = re.compile(r"(?:dark:)?text-(?:[a-z]+-\d{2,3}|\[[^\]]+\])")

STYLE_FILE = Path("src/styles/main.css")
STYLE_MARK = "korean-body"
BODY_CSS = "body.css"
SAFELIST_FILE = Path("src/styles/safelist.txt")
# 확장의 색 — 확장은 Tailwind 색을 자기 이름의 변수(--<이름 공간>-color-blue-600)로 따로 들고 있어, 테마가 파랑·회색 단계를
# 바꿔도 확장이 그리는 곳(쿠키 안내, 현금영수증, 통화 선택, 배송지 카드, 주소 찾기…)은 기본 파랑·회색으로 남는다.
# 알려진 이름 공간에 설치본에서 찾은 것을 더한다 — 시안을 만든 사이트에 없는 확장도 테마를 올릴 사이트에는 있을 수 있다.
EXTENSION_NAMESPACES = ("board", "ckeditor", "daumpostcode", "ecommerce", "gdpr", "hs", "marketing", "page")
EXTENSION_MANIFESTS = ("plugins/*/plugin.json", "modules/*/module.json")
PALETTE_STEPS = (50, 100, 200, 300, 400, 500, 600, 700, 800, 900)
# Tailwind v4 기본값 — 확장들이 똑같이 쓰는 원래 색. 테마에 그 단계 변수가 없을 때의 대체값이다
EXTENSION_PALETTE = {
    "blue": ("oklch(97% .014 254.604)", "oklch(93.2% .032 255.585)", "oklch(88.2% .059 254.128)", "oklch(80.9% .105 251.813)",
             "oklch(70.7% .165 254.624)", "oklch(62.3% .214 259.815)", "oklch(54.6% .245 262.881)", "oklch(48.8% .243 264.376)",
             "oklch(42.4% .199 265.638)", "oklch(37.9% .146 265.522)"),
    "gray": ("oklch(98.5% .002 247.839)", "oklch(96.7% .003 264.542)", "oklch(92.8% .006 264.531)", "oklch(87.2% .01 258.338)",
             "oklch(70.7% .022 261.325)", "oklch(55.1% .027 264.364)", "oklch(44.6% .03 256.802)", "oklch(37.3% .034 259.733)",
             "oklch(27.8% .033 256.848)", "oklch(21% .034 264.665)"),
}
# 원본의 primary 색 — 비밀번호 변경·찾기, 오류 화면, 수신 거부, 점검 안내만 쓴다. 원본의 블록이 값을 못박아, 잇지 않으면 그 화면만 파랗게 남는다
PRIMARY_STEP = re.compile(r"--color-primary-(\d+):\s*([^;]+);")
ORIGINAL_PRIMARY = {50: "#eff6ff", 100: "#dbeafe", 200: "#bfdbfe", 300: "#93c5fd", 400: "#60a5fa", 500: "#3b82f6",
                    600: "#2563eb", 700: "#1d4ed8", 800: "#1e40af", 900: "#1e3a8a", 950: "#172554"}
PRIMARY_NOTE = """/* 비밀번호 변경·찾기, 오류 화면, 수신 거부, 점검 안내의 색(apply_body.py 가 만든다) — 원본이 못박은 primary 단계를 테마의 파랑 단계에 잇는다 */
"""
EXTENSION_PALETTE_NOTE = """/* 확장의 색(apply_body.py 가 만든다) — 확장은 Tailwind 색을 자기 이름의 변수로 따로 들고 있어, 테마가 파랑·회색 단계를
   바꿔도 확장이 그리는 곳이 기본 파랑·회색으로 남는다. 확장 CSS 는 고치지 않고 그 변수의 파랑·회색만 테마의 같은 단계에 잇는다.
   사이트가 확장 CSS 를 한 파일로 묶을 때 층(@layer theme)이 벗겨져 층 없는 `:root,:host` 가 테마 CSS 뒤에 불려 오므로,
   같은 `:root` 로는 지고 한 단계 높은 `html:root` 로 고른다. 포인트 색(<html data-g7-accent>)도 html 에서 바뀌어 따라간다.
   괄호 안의 둘째 값은 확장의 원래 색이다(테마에 그 단계가 없을 때). 빨강(오류)처럼 뜻이 있는 색은 잇지 않는다. */
"""
# 확장이 변수 없이 Tailwind 색을 바로 적은 글자 — 위의 잇기가 닿지 않는다. 테마의 회색 바탕 위에 그려져 대비가 모자랐던 것만
# 적는다(클래스, 밝은 테마 회색 단계, 어두운 테마 회색 단계). 나머지는 확장 자기 바탕 위에 그려져 사이트 검사의 b-contrast 가 잡는다.
EXTENSION_LITERAL_TEXT = (("gdpr-text-muted", 500, 400),)  # 마이페이지 개인정보 탭의 보조 글자


def extension_literal_text_css() -> str:
    """변수 없이 색을 적은 확장 글자를 테마의 회색 단계로 덮는다. 어두운 테마는 확장의 규칙(명시도 0,2,0)보다 높게 고른다."""
    gray = dict(zip(PALETTE_STEPS, EXTENSION_PALETTE["gray"]))
    rules = []
    for name, light, dark in EXTENSION_LITERAL_TEXT:
        rules.append(f"html .{name} {{ color: var(--color-gray-{light}, {gray[light]}); }}")
        rules.append(f"html[data-g7-color-scheme=dark] .{name}, html.dark .{name} {{ color: var(--color-gray-{dark}, {gray[dark]}); }}")
    return "\n".join(rules) + "\n"


RESPONSIVE_CLASS = re.compile(r'<responsive\b[^>]*?\bclass(?:-merge)?="([^"]*)"')

MYPAGE_LANG_FILE = "lang/partial/{lang}/mypage.json"
MYPAGE_LANG_KEYS = {
    "ko": {"groups": {"shopping": "쇼핑", "activity": "활동", "account": "회원 정보"}},
    "en": {"groups": {"shopping": "Shopping", "activity": "Activity", "account": "Account"}},
}
LANG_FILE = "lang/partial/{lang}/board.json"
SHOP_LANG_FILE = "lang/partial/{lang}/shop.json"
SHOP_LANG_KEYS = {"ko": {"order_steps": {"label": "주문 단계"}}, "en": {"order_steps": {"label": "Order steps"}}}
LANG_KEYS = {
    "ko": {"list_total": "전체 {{count}}건", "list_page": "{{current}} / {{last}} 쪽"},
    "en": {"list_total": "{{count}} posts", "list_total_one": "{{count}} post", "list_page": "Page {{current}} of {{last}}"},
}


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


def rewrite_card(source: str, fragments: dict) -> str:
    """기본 템플릿의 ProductCard.tsx 를 한국형 카드로 바꾼 글을 돌려준다."""
    label = "ProductCard.tsx"
    if CARD_SIGN in source:
        raise ApplyError(f"{label}: 이미 바꾼 카드입니다. --base 에는 기본 템플릿 폴더를 주세요")
    for line in (CARD_DISCOUNT, CARD_ACTIONS):
        find_once(source, line, label)
    text = source.replace(CARD_DISCOUNT, fragments["CARD_DISCOUNT"]).replace(CARD_ACTIONS, fragments["CARD_ACTIONS"])
    text = replace_span(text, CARD_BODY, fragments["CARD_BODY"], label)
    return replace_span(text, CARD_STARS, "", label)


def compose_list_type(board_list: str, head: str, body: str) -> str:
    """일반형 목록의 머리 두 줄과 표 자리를 다른 유형 것으로 바꾼다 — 머리·탭·건수·검색을 한 곳에서만 고치게 한다."""
    head_end = board_list.index("\n", board_list.index("<partial ")) + 1
    return head + replace_span(board_list[head_end:], LIST_TABLE, body, BOARD_LIST_ASSET)


def rewrite_card_test(source: str, fragments: dict) -> str:
    """기본 템플릿 카드 시험의 「별 다섯 개」 묶음을 한국형 카드의 시험으로 바꾼다."""
    return replace_span(source, CARD_TEST_STARS, fragments["CARD_TEST"], "ProductCard.test.tsx")


def originals(old) -> tuple:
    """옛 글 — 원본의 글 하나이거나, (원본의 글, 예전 도구가 넣었던 글…) 묶음이다."""
    return old if isinstance(old, tuple) else (old,)


def restyle(source: str, swaps: list, label: str) -> str:
    """겉모양 자리를 바꾼다. 옛 글이 있으면 모두 바꾸고, 새 글만 있으면 이미 바꾼 것이다. 둘 다 없으면 멈춘다.

    옛 글에 예전 도구가 넣었던 글을 함께 적어 두면, 그 판으로 적용한 테마도 다시 돌릴 때 지금의 글로 맞춰진다.
    """
    text = source
    for old, new in swaps:
        found = [candidate for candidate in originals(old) if candidate in text]
        for candidate in found:
            text = text.replace(candidate, new)
        if not found and new not in text:
            raise ApplyError(f"{label}: 바꿀 자리를 찾지 못했습니다(기본 템플릿이 달라졌거나 테마가 그 자리를 고쳤습니다): {originals(old)[0]!r}")
    return text


def responsive_tokens(layouts: list) -> list:
    """자산 레이아웃의 폭 분기(<responsive>) 클래스 — 식({{…}})이 든 것은 빼고, 나온 순서대로 한 번씩."""
    tokens: dict = {}
    for text in layouts:
        for value in RESPONSIVE_CLASS.findall(text):
            if "{{" not in value:
                tokens.update(dict.fromkeys(value.split()))
    return list(tokens)


def rewrite_safelist(source: str, tokens: list) -> str:
    """폭 분기 클래스 가운데 safelist 에 없는 것만 표식 구간에 적는다(이 템플릿은 폭 분기 클래스를 safelist 로 약속한다)."""
    begin = MARK_BEGIN.format(name=STYLE_MARK)
    outside = source.split(begin)[0] if begin in source else source
    known = set(outside.split())
    missing = [token for token in tokens if token not in known]
    body = " ".join(missing)
    if begin in source:
        return replace_marked(source, STYLE_MARK, body, SAFELIST_FILE.name)
    return append_marked(source, STYLE_MARK, body) if missing else source


def accent_classes(classes: str) -> str:
    """글자색 클래스를 포인트 색으로 갈아 끼운다(첫 글자색 자리에, 나머지 클래스는 그대로)."""
    kept, placed = [], False
    for token in classes.split():
        if not TEXT_COLOR.fullmatch(token):
            kept.append(token)
        elif not placed:
            kept.extend(SALE_RATE.split())
            placed = True
    return " ".join(kept if placed else [*kept, *SALE_RATE.split()])


def recolor_discount(source: str, expression: str, label: str) -> str:
    """할인율 식이 글자 전부인 요소의 글자색을 포인트 색으로. 그런 요소가 없으면 멈춘다."""
    element = re.compile(r'(<(\w+)\b[^>]*?\bclass=")([^"]*)("[^>]*>)' + re.escape(expression) + r"(</\2>)")
    if not element.search(source):
        raise ApplyError(f"{label}: 할인율 자리({expression})를 찾지 못했습니다(기본 템플릿이 달라졌습니다)")
    return element.sub(lambda m: m[1] + accent_classes(m[3]) + m[4] + expression + m[5], source)


def plan_restyles(template: Path) -> dict:
    files: dict = {}
    for relative, old, new in (*RESTYLES, *TEST_SWAPS):
        files.setdefault(relative, []).append((old, new))
    planned = {relative: restyle(read_required(template, relative), swaps, relative.name) for relative, swaps in files.items()}
    for relative, expression in DISCOUNT_RATES:
        source = planned.get(relative) or read_required(template, relative)
        planned[relative] = recolor_discount(source, expression, relative.name)
    return planned


def extension_namespaces(template: Path) -> list:
    """색을 자기 이름의 변수로 드는 확장의 이름 공간 — 알려진 것과, 템플릿이 그누보드7 설치본 안에 있으면 거기서 찾은 것."""
    names = set(EXTENSION_NAMESPACES)
    here = template.resolve()
    if here.parent.name != "_bundled" or here.parent.parent.name != "templates":
        return sorted(names)
    install = here.parents[2]
    for manifest in (path for pattern in EXTENSION_MANIFESTS for path in install.glob(pattern)):
        try:
            name = ((json.loads(manifest.read_text(encoding="utf-8")).get("assets") or {}).get("css") or {}).get("namespace")
        except (OSError, ValueError):
            continue
        if name and any(f"--{name}-color-blue-" in css.read_text(encoding="utf-8", errors="ignore") for css in manifest.parent.glob("dist/css/*.css")):
            names.add(name)
    return sorted(names)


def extension_palette_css(names: list) -> str:
    """확장 이름 공간마다 파랑·회색 단계를 테마의 같은 단계에 잇는 규칙."""
    lines = [
        f"  --{name}-color-{family}-{step}: var(--color-{family}-{step}, {value});"
        for name in names
        for family, values in EXTENSION_PALETTE.items()
        for step, value in zip(PALETTE_STEPS, values)
    ]
    return EXTENSION_PALETTE_NOTE + "html:root {\n" + "\n".join(lines) + "\n}\n" + extension_literal_text_css()


def primary_palette_css(source: str) -> str:
    """원본 값 그대로인 primary 단계를 테마의 파랑 단계에 잇는 블록. 테마가 스스로 정한 단계는 두고, 이을 것이 없으면 빈 문자열."""
    before, _, rest = source.partition(MARK_BEGIN.format(name=STYLE_MARK))
    own = before + rest.partition(MARK_END.format(name=STYLE_MARK))[2]  # 전에 이 도구가 이은 것은 테마가 정한 것이 아니다
    values = {int(step): value.strip().lower() for step, value in PRIMARY_STEP.findall(own)}
    lines = [f"  --color-primary-{step}: var(--color-blue-{step});" for step, original in ORIGINAL_PRIMARY.items() if values.get(step) == original]
    if not lines:
        return ""
    return PRIMARY_NOTE + "@theme {\n" + "\n".join(lines) + "\n}\n\n"


def rewrite_style(source: str, css: str) -> str:
    """main.css 의 표식 구간에 본문 규칙을 넣는다. 구간이 있으면 통째로 갈아 끼운다."""
    if MARK_BEGIN.format(name=STYLE_MARK) in source:
        return replace_marked(source, STYLE_MARK, css, STYLE_FILE.name)
    return append_marked(source, STYLE_MARK, css)


def resolve_base(template: Path, base: Path | None) -> Path:
    folder = base if base is not None else template.parent / BASE_NAME
    if not (folder / CARD_FILE).is_file():
        raise ApplyError(f"기본 템플릿의 상품 카드가 없습니다: {(folder / CARD_FILE).as_posix()} (--base 로 기본 템플릿 폴더를 주세요)")
    if folder.resolve() == template.resolve():
        raise ApplyError("템플릿 폴더와 기본 템플릿 폴더가 같습니다")
    return folder


def plan(template: Path, base: Path, asset_dir: Path = ASSET_DIR) -> dict:
    """고칠 파일의 새 내용을 모두 만든다. 하나라도 만들 수 없으면 아무것도 쓰기 전에 멈춘다."""
    for relative in (CARD_FILE, CARD_TEST_FILE, BOARD_LIST_FILE, *(relative for relative, _, _ in LIST_TYPES)):
        read_required(template, relative)
    fragments = load_fragments(asset_dir)
    board_list = (asset_dir / BOARD_LIST_ASSET).read_text(encoding="utf-8")
    style = read_required(template, STYLE_FILE)
    planned = {
        **{
            relative: compose_list_type(board_list, head, (asset_dir / asset).read_text(encoding="utf-8"))
            for relative, asset, head in LIST_TYPES
        },
        CARD_FILE: rewrite_card(read_required(base, CARD_FILE), fragments),
        CARD_TEST_FILE: rewrite_card_test(read_required(base, CARD_TEST_FILE), fragments),
        BOARD_LIST_FILE: board_list,
        **plan_restyles(template),
        STYLE_FILE: rewrite_style(
            style,
            (asset_dir / BODY_CSS).read_text(encoding="utf-8") + "\n" + primary_palette_css(style) + extension_palette_css(extension_namespaces(template)),
        ),
    }
    layouts = [planned[BOARD_LIST_FILE], *(planned[relative] for relative, _, _ in LIST_TYPES), planned[CART_ITEM_FILE]]
    planned[SAFELIST_FILE] = rewrite_safelist(read_required(template, SAFELIST_FILE), responsive_tokens(layouts))
    planned[MYPAGE_TABS_FILE] = replace_span(read_required(template, MYPAGE_TABS_FILE), MYPAGE_TABS_SPAN, fragments["MYPAGE_TABS"], MYPAGE_TABS_FILE.name)
    for pattern, keys in ((LANG_FILE, LANG_KEYS), (SHOP_LANG_FILE, SHOP_LANG_KEYS), (MYPAGE_LANG_FILE, MYPAGE_LANG_KEYS)):
        for lang, additions in keys.items():
            relative = Path(pattern.format(lang=lang))
            planned[relative] = merge_lang(read_required(template, relative), additions)
    for asset, relative in NEW_FILES:
        planned[relative] = (asset_dir / asset).read_text(encoding="utf-8")
    return planned


def differs(path: Path, content: str) -> bool:
    """파일이 없거나 내용이 다른지. 줄 끝(CRLF·LF)만 다르면 같다고 본다 — Windows 에서 저장한 테마를 다시 쓰지 않게."""
    return not path.is_file() or path.read_bytes().replace(b"\r\n", b"\n") != content.encode("utf-8").replace(b"\r\n", b"\n")


def apply_body(template: Path, base: Path | None = None, asset_dir: Path = ASSET_DIR, dry_run: bool = False) -> list:
    """템플릿에 한국형 본문을 적용하고 바뀐 파일 목록(템플릿 기준 경로)을 돌려준다. 같으면 빈 목록."""
    if not (template / "template.json").is_file():
        raise ApplyError(f"템플릿 폴더가 아닙니다(template.json 없음): {template}")
    planned = plan(template, resolve_base(template, base), asset_dir)
    writes = {
        relative: content.encode("utf-8")
        for relative, content in planned.items()
        if differs(template / relative, content)
    }
    if not dry_run:
        for relative, content in writes.items():
            (template / relative).parent.mkdir(parents=True, exist_ok=True)
            (template / relative).write_bytes(content)
    return [relative.as_posix() for relative in writes]


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="복제한 그누보드7 사용자 템플릿의 상품 카드와 게시판 목록을 한국형 짜임으로 바꾼다.")
    parser.add_argument("template", help="템플릿 폴더")
    parser.add_argument("--base", help=f"기본 템플릿 폴더 — 상품 카드를 이 원본에서 만든다(기본값: 템플릿 폴더 옆의 {BASE_NAME})")
    parser.add_argument("--dry-run", action="store_true", help="바뀔 파일만 알리고 쓰지 않는다")
    use_utf8_output()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        changed = apply_body(Path(args.template), base=Path(args.base) if args.base else None, dry_run=args.dry_run)
    except ApplyError as error:
        print(f"적용하지 못했습니다. {error}", file=sys.stderr)
        return 1
    if not changed:
        print("지금의 자산과 같습니다. 바꾼 것이 없습니다.")
        return 0
    print("바뀔 파일:" if args.dry_run else "바꾼 파일:")
    for name in changed:
        print(f"  {name}")
    layouts = [name for name in changed if name.endswith(".g7.html")]
    if not args.dry_run and layouts:
        print(f"다음: 굽고(python tools/bake.py {args.template}) 빌드한다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
