---
name: g7-theme-from-mockup
description: "HTML 디자인 시안을 그누보드7 사용자 템플릿(테마)으로 옮긴다. 기본 사용자 템플릿을 새 식별자로 복제하고 색, 홈 구역, 히어로 배너, 히어로 모양을 시안에 맞춘 뒤 검사 도구와 브라우저로 확인한다. '이 시안을 그누보드7 테마로 만들어줘', '그누보드7 템플릿으로 옮겨줘', '테마 색만 다시', '홈 구역 수정', '히어로 배너 다시 등록', '테마 검사 다시' 같은 요청에 사용한다. 그누보드5 테마, 관리자 템플릿, 모듈·플러그인 개발에는 쓰지 않는다."
---

# 시안을 그누보드7 테마로 옮기기

**실행 모드:** 한 에이전트가 순서대로 한다. 단계마다 앞 단계의 결과(빌드, 반영)가 있어야 다음을 확인할 수 있어서 나눠 맡기지 않는다.

먼저 하네스 저장소 뿌리의 `references/g7-template.md`를 읽는다(이 스킬 폴더 안이 아니다). 템플릿 구성, 바꾸면 안 되는 것, 히어로와 편집기 규칙이 거기 있다. 아래 명령의 `tools/…`도 저장소 뿌리 기준이다.

## 0. 시작 전 확인

- `_workspace/local.json`에서 그누보드7 설치 경로(`g7_path`)와 사이트 주소(`site_url`)를 읽는다. 없으면 사용자에게 묻고 그 파일에 적는다. 이 값과 로그인 정보는 저장소 파일에 쓰지 않는다.
- 설치·활성화·반영은 로컬 사이트의 화면과 DB를 바꾼다. 처음 실행할 때 사용자에게 알리고 허락을 받는다.
- 대상 템플릿 폴더가 이미 있으면 새로 복제하지 않고 그 폴더를 고친다. 사용자가 일부만 요청했으면(색만, 홈만, 히어로만) 해당 단계와 5~6단계만 한다.
- 5단계의 반영은 늘 유지 전략(`--force --layout-strategy=keep`)으로 한다. 운영자가 편집기로 고친 화면을 지키면서 새 변경을 합친다. 전략을 빼고 `--force`만 쓰면 덮어쓰기가 되어 운영자 수정본이 지워지므로 쓰지 않는다. 덮어쓰기는 사용자가 "편집기 수정본을 버려도 된다"고 분명히 말했을 때만 쓴다.

## 1. 복제와 설치

```bash
python tools/clone_template.py <g7_path>/templates/_bundled/<기본 템플릿> <새 식별자> --name "<이름>"
cd <g7_path>
php artisan template:install <새 식별자>
php artisan template:activate <새 식별자>
cd templates/_bundled/<새 식별자> && npm install
```

- 식별자는 `vendor-name` 형식으로 사용자에게 받는다. 나중에 바꾸면 비용이 크다.
- 그누보드7 설치 저장소에서는 커밋하지 않는다. 복제본 폴더를 그 저장소의 `.git/info/exclude`에 넣는다.

## 2. 색

시안의 색을 `src/styles/main.css`에 옮긴다. 레이아웃과 컴포넌트의 클래스는 고치지 않는다.

원본 CSS에는 파랑·회색 변수가 없다(Tailwind 기본값을 쓴다). 그래서 기존 `@theme` 블록 두 개 뒤, "다크 모드 지원" 주석(`@layer base`) 바로 앞에 **새 `@theme` 블록을 더해** 값을 덮는다. 원본의 `--color-primary-*` 블록은 그대로 둔다.

```css
@theme {
  --color-blue-50: #……;   /* 50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950 을 모두 적는다 */
  --color-gray-50: #……;   /* 같은 열한 단계 */
  --color-cta-600: #……;
  --color-cta-700: #……;
}
```

| 시안의 색 | 옮길 변수 |
| --- | --- |
| 주 색(버튼, 링크, 강조) | `--color-blue-*`. 시안의 주 색을 600에 두고 나머지 단계를 만든다 |
| 바탕, 선, 본문·보조 글자 | `--color-gray-*` |
| 행동 유도 색(예약, 구매) | `--color-cta-600`, `--color-cta-700` |

회색 묶음은 단계마다 두 테마에서 쓰임이 다르다. 시안의 글자색을 그대로 900에 넣으면 어두운 테마의 바탕이 그 색이 되므로, 아래 쓰임에 맞춰 값을 잡는다.

| 단계 | 밝은 테마 | 어두운 테마 |
| --- | --- | --- |
| 50, 100 | 페이지 바탕, 옅은 구역 바탕 | 드물게 쓰임(제목은 주로 흰색) |
| 200, 300 | 선, 테두리 | 본문 글자(300) |
| 400 | 흐린 아이콘 | 보조 글자 |
| 500, 600 | 보조 글자 | 테두리(600) |
| 700 | 본문 글자 | 선, 눌린 바탕 |
| 800 | 짙은 글자 | 카드 바탕 |
| 900 | 제목 글자 | 페이지 바탕(800과 구분되게 더 어둡게) |

행동 유도 버튼의 의미 클래스는 원본에 없으므로 `@layer components` 안, `.btn-accent` 뒤에 직접 더한다. 밝은 테마와 어두운 테마에서 같은 색을 쓴다.

```css
.btn-cta { background-color: var(--color-cta-600); @apply text-white; }
.btn-cta:hover { background-color: var(--color-cta-700); }
```

- 색 값은 `#rrggbb` 여섯 자리로 적는다. `oklch()`나 `var()`로 적으면 검사 도구가 대비를 계산하지 못한다.
- 400 단계는 어두운 테마에서 글자색으로 쓰인다. 회색 700·800·900 바탕 위에서 대비 4.5 이상이 되게 잡는다.
- 대비 값은 추정해서 주석에 쓰지 않는다. `tools/check_theme.py`가 통과시킨 값만 쓴다.
- 강조색·무채색 묶음 밖의 색(보라, 청록 등)을 쓰는 기존 구역은 그대로 남는다. 눈에 띄는 것만 해당 조각에서 묶음 안의 색으로 바꾼다.

## 3. 홈 구역

- 시안의 구역을 `layouts/partials/home/`의 조각으로 만들고 `layouts/home.g7.html`의 본문 슬롯에서 `<include src="partials/home/<조각>.g7.html"/>`로 부른다. 넣는 자리는 `home_content_top` 자리(`</extension-point>`) 바로 뒤, 기존 1행(`home_top_row`) 앞이다.
- 구역과 편집할 만한 덩어리마다 `data-ref` 이름을 단다. 주석은 바로 다음 태그의 설명이 된다.
- 문구는 한글을 직접 쓰지 않는다. `$t:home.<묶음>.<키>`로 쓰고 `lang/partial/ko/home.json`과 `en/home.json`에 같은 키로 넣는다.
- 쓸 수 있는 태그는 `components.json`에 등록된 것뿐이다(`template.json`의 목록이 아니다). `<section>`, `<article>`, `<dl>`은 등록돼 있지 않아 굽기가 거부한다. `<div>`, `<ul>`, `<li>`, `<h2>`, `<h3>`, `<p>`, `<span>`, `<a>`, `<img>`, `<icon>`을 쓴다.
- 폭 분기는 `<responsive on="mobile|tablet|desktop">`을 그 요소의 첫 자식으로 넣어서 한다. 구간 class는 그 구간의 전체 클래스를 적는다. 새로 만든 조각에서는 `portable`과 `mobile`/`tablet`을 섞지 않는다.
- 색은 밝은 테마와 어두운 테마를 짝으로 적는다. 카드, 버튼, 보조 글자는 의미 클래스(`card`, `btn`, `text-muted`)를 쓴다.
- 아이콘은 `<icon name="fa-<이름>"/>`으로 Font Awesome 6 무료 아이콘 이름을 쓴다(예: `fa-tooth`, `fa-location-dot`). 원본 조각은 `name="building"`처럼 `fa-` 없이 쓰기도 하는데 둘 다 동작한다.
- 이동하는 단추의 주소와 가드는 아래 표를 따른다. `<a href="…">`만 쓰면 되고 클릭 동작을 따로 달지 않아도 된다.

| 갈 곳 | `href` | `data-if` 가드 |
| --- | --- | --- |
| 문의·예약 문서 | `{{_global.templateSettings?.documents?.contact ?? '/page/contact'}}` | `{{(_global.activeModules?.includes('sirsoft-page') ?? true) &amp;&amp; !!(_global.templateSettings?.documents?.contact ?? '/page/contact')}}` |
| 쇼핑몰 상품 목록 | `{{_global.shopBase}}/products` | `{{_global.activeModules?.includes('sirsoft-ecommerce') ?? true}}` |
| 게시판 | 원본 조각 `partials/home/_recent_posts.g7.html`의 주소 식을 따른다 | `{{_global.activeModules?.includes('sirsoft-board') ?? true}}` |

- 시안의 예약 폼, 쿠폰 받기, 장바구니 담기처럼 서버 기능이 필요한 구역은 그대로 옮기지 않는다. 위 주소로 가는 단추로 바꾸고 보고에 적는다.
- 시안의 상품 목록처럼 그누보드7에 데이터 화면이 이미 있는 구역은 새로 만들지 않고 기존 홈 구역(인기 상품, 신상품, 최근 글)에 맡긴다.
- 기존 홈 구역과 자리(`home_hero`, `home_content_top`, `home_content_bottom`)는 지우지 않는다. 숨길 구역은 `config/settings/defaults.json`의 `defaults.home`(`show_welcome`, `show_stats`, `show_feature_row`, `show_board_summaries`, `show_shop_sections`)을 `false`로 바꾼다. `show_feature_row`는 최근 글, 인기 게시판과 함께 쇼핑몰 홍보 카드와 커뮤니티 안내 카드까지 한 줄로 켜고 끈다. 업종과 맞지 않으면 이 줄도 끈다. 이 값은 기본값이라, 운영자가 템플릿 설정을 이미 저장한 사이트에서도 적용되는지는 확인되지 않았다.
- 문의 단추의 가드는 페이지 모듈이 켜져 있는지만 본다. 문의 문서가 실제로 만들어져 있는지는 보지 않으므로, 보고에 "문의 문서(`/page/contact`)가 있어야 단추가 동작한다"고 적는다.

조각의 뼈대는 다음과 같다. 더 복잡한 모양은 원본의 `layouts/partials/home/` 조각을 본보기로 삼는다.

```html
<!-- 이 구역이 무엇을 보여 주는지 한두 문장 — 이 주석은 바로 아래 partial 의 설명이 된다 -->
<partial description="구역 이름 - 한 줄 설명">
  <div data-ref="intro_services" class="py-10">
    <h2 class="text-3xl font-bold text-gray-900 dark:text-white mb-8 break-keep">$t:home.intro.services.title</h2>
    <div class="grid grid-cols-3 gap-4">
      <responsive on="tablet" class="grid grid-cols-2 gap-4"/>
      <responsive on="mobile" class="grid grid-cols-1 gap-4"/>
      <div class="card p-6">
        <h3 class="text-lg font-semibold text-gray-900 dark:text-white flex items-center gap-2 mb-2">
          <icon name="fa-heart-pulse" class="text-lg text-blue-600 dark:text-blue-400"/>
          <span>$t:home.intro.services.item_1_title</span>
        </h3>
        <p class="text-sm text-gray-600 dark:text-gray-400 break-keep">$t:home.intro.services.item_1_body</p>
      </div>
    </div>
  </div>
</partial>
```

시안의 표와 그림 자리는 다음처럼 옮긴다(치과 테마에서 확인한 모양이다).

- **표**(진료시간, 요금, 일정): `<table>`, `<thead>`, `<tbody>`, `<tr>`, `<th>`, `<td>`를 그대로 쓴다. 줄마다 `border-b border-gray-100 dark:border-gray-700`, 칸마다 `py-3 pr-4`를 주고 `card p-6` 안에 넣는다. 칸의 문구도 하나씩 번역 키로 쓴다. 휴대폰 폭에서는 카드 여백만 줄인다(`<responsive on="mobile" class="card p-4"/>`).
- **그림 자리**(사진, 약도, 인물): 사진이 없다고 빼지 않는다. 색 면과 아이콘으로 자리를 잡아 둔다. 주석에 "사진이 준비되면 이 색 면을 이미지로 바꾼다"고 적는다.

```html
<!-- 그림 자리 — 사진이 준비되면 이 색 면을 이미지로 바꾼다 -->
<div class="h-40 bg-blue-100 dark:bg-gray-700 flex items-center justify-center">
  <icon name="fa-couch" class="text-[2.5rem] text-blue-500 dark:text-blue-300"/>
</div>
```

  인물은 `w-24 h-24 shrink-0 rounded-xl`, 약도는 `h-64 rounded-xl bg-gray-100 dark:bg-gray-800`처럼 크기만 바꾼다. 아이콘 크기의 대괄호 값은 `text-[2rem]`, `text-[2.5rem]`, `text-[4rem]`만 쓸 수 있다(원본 CSS가 이 셋만 등록해 둔다).
- **인용문과 약력**: 인용문은 왼쪽 선(`border-l-2 border-blue-600 dark:border-blue-400 pl-3`), 약력은 `<ul class="space-y-1 text-sm …">`로 둔다.
- **휴대폰 폭**: 사진 자리와 글을 가로로 놓은 카드(`flex items-start gap-5`)는 휴대폰에서 위아래로 쌓는다(`<responsive on="mobile" class="card p-5 flex flex-col items-start gap-4"/>`). 그대로 두면 글이 좁은 칸에 갇힌다. 표는 휴대폰에서 글자를 한 단계 줄인다(`<responsive on="mobile" class="w-full text-left text-sm"/>`를 `<table>`의 첫 자식으로). 구역을 만든 뒤 375px에서 한 번 본다.
- **조각 나누기**: 구역 하나에 조각 하나를 권한다(`_<업종>_hours`, `_<업종>_tour`처럼). 한 조각이 150줄을 넘으면 나눈다. 편집기에서 구역 단위로 찾기 쉽다.

고친 `.g7.html`마다 굽는다. 실패는 모두 고치고, 경고는 내가 쓴 줄에서 난 것만 고친다. 원본 `home.g7.html`은 손대지 않아도 `responsive_breakpoint_mix` 경고가 1건 나는데, 이것은 원본에서 온 것이라 그대로 둔다.

```bash
php artisan layout:decompile templates/_bundled/<식별자>/layouts/<경로>.g7.html --sync
```

### 머리 메뉴의 기본값

원본의 기본 메뉴는 커뮤니티·쇼핑몰용이다(홈, 새글, 인기, 쇼핑, 쿠폰존, 게시판). 업종이 다르면 `config/settings/defaults.json`의 `defaults.header.menu`를 시안의 메뉴에 맞게 바꾼다. 머리 컴포넌트는 고치지 않는다.

```json
"menu": [
    { "id": "home", "kind": "home", "label": {}, "is_active": true, "visibility": "all", "roles": [], "children": [] },
    { "id": "about", "kind": "link", "label": { "ko": "병원 소개", "en": "About" }, "url": "/page/about", "new_tab": false, "is_active": true, "visibility": "all", "roles": [], "children": [] },
    { "id": "boards", "kind": "boards", "label": {}, "is_active": true, "visibility": "all", "roles": [], "children": [] }
]
```

- `kind`는 자동 항목(`home`, `new`, `popular`, `shop`, `coupons`, `boards`)이거나 직접 주소 항목(`link`)이다. `link`의 `url`은 사이트 안 경로(`/…`)나 http(s) 주소만 된다. 페이지 안 위치(`#…`)는 쓰지 않는다.
- 주소는 그 사이트에 실제로 있는 것만 쓴다. 문서 주소는 `defaults.documents`의 값(`/page/about`, `/page/faq`, `/page/contact` 등)을 쓰면 안전하다. 문서가 실제로 만들어져 있는지 확인하고, 없으면 보고에 적는다.
- `boards`는 게시판을 자동으로 늘어놓는다. 수가 많으면 `defaults.header.max_boards`(1~10)를 줄인다.
- 업종에 필요 없는 자동 항목(병원의 `shop`, `coupons`)은 목록에서 뺀다.
- 이것은 기본값이라 운영자가 템플릿 설정에서 메뉴를 저장한 뒤에는 운영자의 값이 쓰인다.
- 사이트 이름과 로고는 템플릿이 아니라 환경설정의 값이다. 바꾸지 않고 보고에 "환경설정에서 사이트 이름을 정해야 한다"고 적는다.

### 상단 안내 띠(시안에 있을 때만)

시안의 머리 위에 한 줄 안내 띠(영업 시간, 배송 안내 등)가 있으면 머리 컴포넌트를 고치지 않고 베이스 레이아웃의 조각으로 넣는다.

1. `layouts/partials/_top_notice.g7.html`을 만든다.

```html
<!-- 상단 안내 띠 — 모든 화면의 머리 위에 한 줄 안내를 보인다. 스크롤하면 지나가고 머리만 화면 맨 위에 붙는다 -->
<partial description="상단 안내 띠 - 머리 위 한 줄 안내">
  <div data-ref="top_notice" class="bg-blue-800 text-blue-50 text-sm">
    <div data-ref="top_notice_inner" class="max-w-7xl mx-auto px-4 py-2 flex items-center justify-center gap-2 text-center">
      <span class="break-keep">$t:user.top_notice.text</span>
      <!-- 덧붙이는 안내 — 휴대폰 폭에서는 숨긴다 -->
      <span data-ref="top_notice_more" class="break-keep text-blue-200">
        <responsive on="mobile" class="hidden"/>
        $t:user.top_notice.more
      </span>
    </div>
  </div>
</partial>
```

2. `layouts/_user_base.g7.html`에서 뿌리 노드(`data-ref="user_layout_root"`) 안, "모바일 헤더" 주석 바로 앞에 `<include src="partials/_top_notice.g7.html"/>`를 넣는다. 머리보다 앞이어야 한다.
3. 문구를 `lang/partial/ko/user.json`과 `en/user.json`의 `top_notice` 아래에 넣는다(`text`, `more`).
4. 두 파일을 굽는다.

띠는 일반 흐름에 있고 머리는 화면 맨 위에 붙는 요소라, 띠를 `sticky`나 `fixed`로 만들지 않는다(머리와 겹친다). 히어로의 머리 겹침과도 그대로 맞물린다. 맨 위에서는 띠 아래에 투명한 머리가 히어로 위로 겹치고, 스크롤하면 띠가 지나간 뒤 머리가 불투명해진다. 스크롤을 20px쯤 내린 동안에는 띠 일부와 불투명한 머리가 함께 보이는데, 이것은 코어의 머리 전환 기준(맨 위에서만 투명)에 따른 것이라 고치지 않는다.

## 4. 히어로

히어로는 레이아웃에 그리지 않는다. 배너 데이터와 위치 설정으로 넣는다.

1. 시안의 히어로에서 제목, 설명, 작은 머리글, 버튼 문구, 버튼 주소, 바탕 이미지를 뽑아 `_workspace/hero/<이름>.json`으로 쓴다. 항목 전체는 `tools/hero_banner.py` 맨 위 설명에 있다. 밝은 이미지면 `"tone": "light"`를 넣는다(글자가 짙은 색이 된다). 설명이 한 문장 이상이면 `"text_width": 55`쯤을 넣는다(안 넣으면 한 줄로 길게 나온다). 시안의 히어로가 여러 장이어도 첫 장만 옮긴다. 히어로 안의 숫자 표, 둘째 단추, 아래 안내 띠처럼 배너 항목에 없는 요소는 옮기지 않고 보고에 적는다.
2. 이미지는 PC 1920×640 기준, 2MB 이하로 준비한다. 시안의 바탕이 색 번짐이면 같은 색으로 이미지를 만든다. 레퍼런스의 사진은 쓰지 않는다. 그림에 도형이나 피사체가 있으면 모바일용 750×1000 이미지를 따로 만들어 `image_mobile`에 넣는다(없으면 PC 이미지를 잘라 써서 그림이 잘린다).
3. 시안의 머리가 히어로 위에 투명하게 겹치면 `settings`에 `"width": "full", "header_overlay": true`를 넣는다. 스크롤 전환 스크립트는 쓰지 않는다.
4. 등록한다. 로그인 정보는 사용자에게 받아 환경 변수로만 넘긴다.

```bash
G7_URL=<site_url> G7_EMAIL=<관리자> G7_PASSWORD=<비밀번호> python tools/hero_banner.py _workspace/hero/<이름>.json
```

등록 전에 `python tools/hero_banner.py --list`로 같은 위치에 켜져 있는(`active`) 배너가 있는지 본다. 있으면 함께 슬라이드로 나오므로 사용자에게 알리고, 끄거나 지울지 묻는다. 다른 사람이 등록한 배너를 묻지 않고 지우지 않는다.

등록한 뒤 화면에서 글자 위치나 폭이 어긋나면 명세를 고쳐 `--update <번호>`로 고친다(다시 등록하면 배너가 한 장 더 생긴다). 이미지를 바꿀 때만 `--with-image`를 붙인다. 내가 이번 작업에서 잘못 등록한 배너는 `--delete <번호>`로 지운다. 삭제는 되돌릴 수 없다.

슬라이더의 모양(버튼 색, 줄바꿈)은 덮기 CSS로 바꾼다. 세 곳을 고친다.

1. `src/styles/overrides/sirsoft-hero_section.css`를 만든다. 플러그인의 클래스만 쓴다: `.hs-slider__title`, `.hs-slider__description`, `.hs-slider__eyebrow`, `.hs-slider__button`. 한글 문구에는 `word-break: keep-all; overflow-wrap: break-word;`를 준다. 제목, 설명, 작은 머리글의 글자색은 CSS로 덮지 말고 명세의 `title_color`, `description_color`, `eyebrow_color`로 정한다. 단추는 반대다. 명세에 단추 색 항목이 없으므로 덮기 CSS에서 **바탕색과 글자색을 함께** 정한다. 바탕만 바꾸면 밝은 배너(`tone: light`)에서 플러그인의 짙은 글자색이 남아 대비가 모자란다.

```css
.hs-slider__title, .hs-slider__description, .hs-slider__eyebrow { word-break: keep-all; overflow-wrap: break-word; }
.hs-slider__button { background: var(--color-cta-600); color: #ffffff; }
.hs-slider__button:hover { background: var(--color-cta-700); }
```
2. `template.json`의 `"externals"` 앞에 선언을 더한다.

```json
"extension_css_overrides": [
    { "target": "sirsoft-hero_section", "targetVersion": "^1.0", "path": "dist/css/overrides/sirsoft-hero_section.css" }
],
```

3. `vite.config.ts`에 덮기 파일을 `dist/css/overrides/`로 옮기는 플러그인이 없으면, 그누보드7의 학습용 사용자 템플릿(`templates/_bundled/gnuboard7-hello_user_template/vite.config.ts`)의 `extensionCssOverrides` 함수를 옮겨 `plugins`에 더한다.

덮기 CSS는 5단계의 빌드와 반영 뒤에 화면에 나타난다.

## 5. 빌드, 반영, 검사

```bash
cd <g7_path>
php artisan template:build <식별자> --production
php artisan template:update <식별자> --force --layout-strategy=keep
python <하네스>/tools/check_theme.py templates/_bundled/<식별자> --base templates/_bundled/<기본 템플릿>
```

반영 출력의 끝을 읽는다. 운영자가 고친 화면이 있으면 「레이아웃 처리 결과 (수정 유지)」 표가 나온다.

| 표의 결과 | 뜻 | 할 일 |
| --- | --- | --- |
| 표가 없음 | 운영자가 고친 화면이 없다. 새 변경이 모두 반영됐다 | 없음 |
| 새 버전 변경 일부 반영 (겹침 0) | 운영자 수정과 새 변경이 서로 다른 곳이라 둘 다 살았다 | 없음 |
| 겹쳐서 운영자 것 유지 (겹침 1 이상) | 같은 곳을 양쪽이 고쳐서 운영자 값이 남았다. 그 자리에는 이번 변경이 반영되지 않았다 | 화면 이름과 겹침 수를 사용자에게 알리고, 새 판으로 덮을지 묻는다. 묻지 않고 덮지 않는다 |

`template:refresh-layout`은 쓰지 않는다. 이 명령은 `_bundled`가 아니라 이미 설치된 활성 폴더의 파일을 기준으로 삼아서, `_bundled`에서 고친 내용을 반영하지 못한다.

검사 도구의 오류가 0이 될 때까지 고치고, 주의도 읽고 판단한다. 도구는 원본의 레이아웃·자리·노드 이름·라우트가 남아 있는지, 굽지 않은 파일, 반응형 접두, 레이아웃에 직접 쓴 히어로와 한글 문구, 번역 키 누락, 색 대비, 어두운 테마의 바탕과 카드 색 구분, 덮기 CSS의 단추 글자색을 본다.

## 6. 브라우저 확인(도구가 못 보는 것)

| 화면 | 확인할 것 |
| --- | --- |
| 홈, 데스크톱 1440 | 새 구역이 보인다. 번역 키 원문(`home.…`)이 화면에 없다. 가로 넘침과 콘솔 오류·경고가 없다 |
| 홈 맨 위와 스크롤 뒤 | 히어로가 보이고 머리가 맨 위에서 투명, 스크롤 뒤 불투명이다(머리 겹침을 켠 경우) |
| 홈, 휴대폰 폭 | 카드가 한 줄로 쌓이고 가로 넘침이 없다 |
| 홈, 어두운 테마 | 글자가 바탕에 묻히지 않는다. 실제 대비를 계산해 4.5 미만인 글자가 없는지 본다 |
| 레이아웃 편집기의 홈 | 새 구역이 캔버스에 그려지고 요소를 누르면 선택된다. 저장은 누르지 않는다 |
| 게시판 목록, 로그인 | 색이 바뀌었고 깨진 곳이 없다 |

- 확인하는 탭을 앞으로 가져온 뒤에 본다(`select_page`의 `bringToFront`). 다른 탭이 앞에 있으면 스크롤과 타이머가 멈춰 "스크롤해도 머리가 그대로"처럼 틀린 결과가 나오고 캡처가 시간 초과된다.
- 스크롤 뒤 상태를 볼 때는 `window.scrollTo({top: 700, behavior: 'instant'})`처럼 즉시 이동을 쓴다(이 템플릿은 부드러운 스크롤이 기본이라 그냥 `scrollTo`는 도착 전에 값을 읽게 된다).
- 안내 띠를 넣었으면 맨 위에서 띠 → 머리 → 히어로 순서로 위치를 재고(띠 아래에서 머리와 히어로가 같은 높이에서 시작해야 한다), 스크롤 뒤 머리가 화면 맨 위(0px)에 붙는지 본다.
- 새 구역 찾기: `data-ref` 이름은 화면의 DOM에 속성으로 나오지 않는다. 스크립트로 구역을 찾을 때는 제목 문구로 찾는다.
- 히어로: 글자 상자의 위치와 폭, 단추 글자의 대비를 캡처로 본다. 휴대폰 폭에서 그림의 중요한 부분이 잘리는지 본다(잘리면 `image_mobile`을 넣어 `--update <번호> --with-image`). 어두운 테마에서도 배너 이미지는 그대로다.
- 휴대폰 폭: 브라우저 창은 500px 아래로 줄지 않는 경우가 많다. 기기 에뮬레이션 도구가 있으면 375px로 보고, 없으면 실제로 본 폭을 보고에 적는다.
- 어두운 테마: `document.documentElement.classList.add('dark')`로 켠다. 대비를 스크립트로 계산할 때 `oklch()` 색과 이미지 바탕 위 글자는 계산되지 않으므로 화면 캡처를 눈으로 함께 본다. 쿠키 안내 띠 같은 코어 화면은 템플릿 범위가 아니다.
- 확인하지 못한 화면은 보고에 "확인하지 못함"으로 적는다.

## 7. 시안과 나란히 비교

검사 도구와 6단계는 "깨지지 않았는가"만 본다. 테마가 시안만큼 좋아 보이는지는 여기서 본다. 이 단계를 건너뛰고 완료라고 보고하지 않는다.

1. 시안 HTML과 테마의 홈을 같은 폭(1440)에서 전체 화면으로 캡처해 둘 다 눈으로 본다. 시안에 스크롤 등장 연출이 있으면 캡처 전에 숨은 요소를 보이게 한다.
2. 시안의 구역을 위에서부터 하나씩 적고, 구역마다 테마에서 어떻게 됐는지 표로 만든다.

| 시안의 구역 | 테마 | 빠진 요소 |
| --- | --- | --- |
| (예) 진료시간표 | 옮김 / 일부만 옮김 / 다른 것으로 바꿈 / 옮기지 않음 | (예) 오늘 요일 강조 |

3. 다음에 해당하면 3단계로 돌아가 더 옮긴다.
   - 시안의 본문 구역 가운데 "옮기지 않음"이 절반을 넘는다.
   - 시안에서 그 업종의 핵심인 구역(병원의 진료시간, 쇼핑몰의 기획전, 사무소의 업무 분야와 연락 방법)이 빠졌다.
   - 시안의 그림 자리가 테마에서 전부 글자만 남았다(그림 자리는 색 면과 아이콘으로라도 둔다).
   - 업종과 무관한 기본 구역(통계, 최근 글, 상품 줄)이 켜진 채 남아 있다.
   - 머리 메뉴에 업종과 무관한 항목(병원의 쇼핑·쿠폰존)이 남아 있다.
4. 시안 쪽에서 깨진 곳(좁은 칸에 찌그러진 글, 겹친 요소)을 발견하면 그대로 옮기지 않는다. 의도한 모양으로 옮기고 보고에 적는다.

## 8. 보고

- 7단계의 구역 대조표를 그대로 싣는다.
- 옮긴 것과 옮기지 않은 것(서버 기능이 필요한 구역, 머리·꼬리 구조)을 나눠 적는다.
- 로컬 사이트에서 바뀐 것(활성 템플릿, 등록한 배너 번호)과 되돌리는 방법을 적는다.
- 검사 도구의 마지막 줄과 브라우저에서 확인한 화면을 적는다.

## 범위 밖

머리(`Header.tsx`)와 꼬리(`Footer.tsx`)는 React 컴포넌트다. 색은 2단계의 변수로 따라오고 머리 위 안내 띠는 3단계의 조각으로 넣지만, 컴포넌트 안의 구조(머리 안의 전화 단추, 메뉴 배치, 꼬리의 단 구성)는 이 스킬이 바꾸지 않는다. 사용자가 요청하면 컴포넌트 수정으로 따로 진행한다.

머리의 메뉴 항목은 3단계의 「머리 메뉴의 기본값」으로 맞춘다. 사이트 이름·로고, 꼬리의 저작권 문구와 사회 관계망 주소는 관리 화면의 설정이라 이 스킬이 바꾸지 않는다.

## 오류 처리

- 굽기 실패: 메시지의 행과 규칙 이름대로 고친다. 같은 실패가 두 번 나면 그누보드7의 `docs/frontend/layout-markup.md`에서 해당 규칙을 찾는다.
- 빌드 실패: `node_modules`가 없으면 템플릿 폴더에서 `npm install`을 한다.
- 배너 등록 실패: 오류 본문을 그대로 사용자에게 알린다. 401·403(로그인, 권한)은 다시 시도하지 않는다.
- 브라우저 도구를 쓸 수 없으면 6단계를 "확인하지 못함"으로 보고한다. 확인 없이 통과라고 쓰지 않는다.

## 테스트 시나리오

- **재현 확인(2026-12-11)**: 이 대화의 맥락이 없는 새 에이전트가 이 문서만 보고 뷰티 쇼핑몰 시안을 15분에 옮겼다. 검사 도구 오류 0, 홈 1440에서 가로 넘침과 콘솔 오류 0, 머리 투명 전환 동작. 그때 보고된 빈틈 18건을 이 문서에 반영했다.
- **재확인(2026-12-11, 반영 뒤)**: 또 다른 새 에이전트가 세무 사무소 시안을 15분에 옮겼다. 문서 밖의 파일을 읽어야 해서 막힌 순간이 없었고, 굽기 4개가 첫 시도에 통과했으며, 375px 폭에서 가로 넘침이 없었다. 이때 나온 문제(밝은 배너의 단추 글자 대비, 회색 900의 두 쓰임 등 12건)도 반영했고, 그 뒤로는 다시 돌려 보지 않았다.
- **운영자 수정본 유지(2026-12-11 확인)**: 편집기 저장 API로 홈의 한 줄 여백을 바꿔 둔 뒤 소스의 다른 곳을 고쳐 유지 전략으로 반영 → 운영자 값과 새 변경이 모두 남고 표에 "새 버전 변경 일부 반영, 겹침 0". 소스에서 같은 줄을 다르게 고쳐 반영 → 운영자 값이 남고 "겹쳐서 운영자 것 유지, 겹침 1". 수정본이 없을 때는 표 없이 새 변경이 모두 반영됨.
- **정상**: 치과 시안 → 복제·설치 → 색 변수 교체 → 홈 조각 추가와 굽기 → 배너 등록 → 빌드·반영 → 검사 도구 오류 0 → 브라우저에서 히어로와 투명 머리, 새 구역, 휴대폰 폭, 어두운 테마, 편집기 선택 확인.
- **오류**: 조각에 `<section>`을 쓰거나 폭 분기를 섞음 → 굽기가 실패 또는 경고 → 고친 뒤 다시 굽기. 어두운 테마에서 강조 글자 대비 미달 → 400 단계 값을 올리고 검사 도구로 재확인.
