# 테마 조각을 쓰는 법

스킬 `g7-theme-from-mockup`의 3·4단계에서 실제로 파일을 쓸 때 읽는다. 8절은 1단계의 `apply_body.py`가 무엇을 바꾸는지 확인할 때 읽는다. 절차와 판단 기준은 스킬 문서에 있고, 여기에는 마크업과 설정의 구체적인 모양만 있다.
모두 치과·쇼핑몰·세무 사무소 테마에서 직접 써 보고 화면으로 확인한 모양이다.

## 목차

1. 홈 조각의 뼈대와 표·그림 자리
2. 머리 메뉴의 기본값
3. 상단 안내 띠
4. 히어로 슬라이더의 모양(덮기 CSS)
5. 움직임(스크롤 등장, 카드 떠오름)
6. 템플릿 자체 시험에서 통과하지 않는 것
7. 상품 줄·게시판 글을 새 구역 안에 그리기
8. 서브 화면 본문 짜임(`apply_body.py`)
9. 한국형 꼬리(`apply_header.py`)
10. 캡처하기 전에 개인정보 가리기
11. 창 열기, 목록 거르기, 계산하기, 폼으로 넘기기, 글자 크기 단추
12. 서브 화면 띠의 색

## 1. 홈 조각의 뼈대와 표·그림 자리

홈 조각은 본문 상자(`<container>`) 안에 들어간다. 폭과 좌우 여백은 그 상자가 정하므로 조각의 뿌리에 `max-w-*`, `mx-auto`, 좌우 `px-*`를 다시 주지 않는다. 위아래 여백(`py-10`)만 준다. 좌우 여백은 공통 틀 본문 상자의 것 한 번(휴대폰·태블릿 16px, 데스크톱 32px)이라 조각의 뿌리가 머리 로고·꼬리와 같은 선에서 시작한다. 원본 홈은 그 안의 컨테이너에 좌우 여백을 한 번 더 두는데, `apply_body.py`가 걷는다(8절).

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

한 요소 안에 글자와 자식 태그를 함께 두지 않는다. 레이아웃 JSON 의 노드는 글자(`text`)와 자식(`children`) 가운데 하나만 가질 수 있어서, `<th>넉넉한 상자 <span class="badge">많이 골라요</span></th>`는 굽기가 `mixed_text_and_children`으로 실패한다. 글자를 `<span>`으로 감싸 자식끼리 나란히 둔다(`<th><span>넉넉한 상자</span> <span class="badge">많이 골라요</span></th>`). `<responsive>`, `<class-map>` 같은 구조 태그는 자식으로 세지 않으니 글자 옆에 두어도 된다.

시안의 표와 그림 자리는 다음처럼 옮긴다(치과 테마에서 확인한 모양이다).

- **표**(진료시간, 요금, 일정): `<table>`, `<thead>`, `<tbody>`, `<tr>`, `<th>`, `<td>`를 그대로 쓴다. 줄마다 `border-b border-gray-100 dark:border-gray-700`, 칸마다 `py-3 pr-4`를 주고 `card p-6` 안에 넣는다. 칸의 문구도 하나씩 번역 키로 쓴다. 휴대폰 폭에서는 카드 여백만 줄인다(`<responsive on="mobile" class="card p-4"/>`).
- **그림 자리**(사진, 약도, 인물): 시안에 실제 사진이 있으면 아래 「테마에 넣는 사진」으로 그 사진을 쓴다. 사진이 없는 자리만 색 면과 아이콘으로 잡아 둔다. 빼지 않는다. 주석에 "사진이 준비되면 이 색 면을 이미지로 바꾼다"고 적는다.

```html
<!-- 그림 자리 — 사진이 준비되면 이 색 면을 이미지로 바꾼다 -->
<div class="h-40 bg-blue-100 dark:bg-gray-700 flex items-center justify-center">
  <icon name="fa-couch" class="text-[2.5rem] text-blue-500 dark:text-blue-300"/>
</div>
```

  실제 자료의 사진(게시판 글의 `post.thumbnail` 등)을 그릴 때는 `<img data-if="{{post?.thumbnail}}" src="{{post?.thumbnail}}" …>` 바로 옆에 `<div data-if="{{!post?.thumbnail}}"><icon …/></div>`를 둔다(사진 없는 글은 색 면과 아이콘). 원본 시험 `productThumbnailFallback`이 레이아웃 전체에서 `thumbnail`을 `src`로 쓰는 `<img>`마다 「같은 식에 `!`를 붙인 `data-if` 요소 바로 안의 `<icon>`」을 찾는다. 아이콘을 그 요소로 감싸지 않으면 실패한다.

  본문 바탕이 `bg-gray-50`(어두운 테마 `gray-900`)이라 같은 색의 면은 보이지 않는다. 구역 면과 그림 자리는 포인트 색의 연한 단계(`bg-blue-50`)나 흰 카드(`bg-white`)로 둔다.

  인물은 `w-24 h-24 shrink-0 rounded-xl`, 약도는 `h-64 rounded-xl bg-gray-100 dark:bg-gray-800`처럼 크기만 바꾼다. 아이콘 크기는 원본이 쓰는 `text-[2rem]`, `text-[2.5rem]`, `text-[4rem]` 가운데서 고른다. 다른 대괄호 값도 레이아웃에 글로 온전히 적으면 빌드된다(`g7-template.md` 6절).
- **테마에 넣는 사진**(시안의 실제 사진을 홈 구역에 쓸 때):
  - 파일은 테마의 `public/images/`에 둔다. 빌드가 `dist/`를 `vendor`만 남기고 지운 뒤 `public/`을 `dist/`로 옮기므로, `dist/`에 직접 넣으면 다음 빌드에서 사라진다. 사진의 형식은 jpg, png, webp다. 선 그림이나 도형은 svg 파일로 넣어도 된다.
  - 레이아웃에는 주소를 `src="/api/templates/assets/<식별자>/images/<파일>"`로 적는다. 레이아웃 식은 `G7Core`에 닿지 못해 주소를 만드는 함수를 부를 수 없다. 확장자 없는 자산 주소 모드의 서버와 하위 폴더 설치는 사진 부품(`Img.tsx`)이 맞춘다(`apply_body.py`의 7번).
  - `<img>`에는 `width`·`height`(원본 픽셀), `alt`, `loading="lazy"`, `decoding="async"`, `class="h-full w-full object-cover"`를 준다. `alt`는 꾸밈 사진이면 비우고, 내용을 보여 주는 사진이면 번역 키로 쓴다. 첫 화면에 보이는 사진만 `loading="eager"`로 둔다.
  - `<img>`는 빈 요소라 폭마다 바뀌는 크기는 감싼 칸에 준다. 이 템플릿에는 `figure`·`figcaption` 부품이 없으니 `div`와 `p`로 쓴다.
  - 사진 위에 글을 얹을 때, 넓은 화면에서는 사진을 한쪽에 두고 글 쪽만 짙은 면으로 덮는다. 휴대폰에서는 사진을 위에, 글을 아래 단색 면에 둔다. 사진 전체를 덮지 않는다.
  - 레이아웃이 실제로 쓰는 사진만 넣는다. 히어로 배너 그림의 원본이나 상품 카드 사진(상품 카드는 쇼핑몰 자료를 그린다)은 넣지 않는다. 넣은 사진은 모두 테마와 함께 배포된다.
  - 새로 쓴 클래스(`aspect-4/5`, 그라데이션 위치 `from-45%` 등)는 빌드가 레이아웃을 훑어 CSS에 넣는다(`g7-template.md` 6절). `safelist.txt`에 더하지 않는다. 빠진 것은 `check_theme`의 `class-not-built`가 알린다.
  - 반영한 뒤 사진 주소가 200과 `image/jpeg`로 오는지 확인한다.

```html
<!-- 계절 기획전 — 넓은 화면은 사진을 오른쪽에 두고 글 쪽만 덮는다. 휴대폰은 사진 위, 글 아래 -->
<div class="relative overflow-hidden rounded-3xl bg-blue-900 text-blue-50">
  <div class="absolute inset-y-0 right-0 w-3/5">
    <responsive on="mobile" class="relative h-56 w-full"/>
    <img src="/api/templates/assets/acme-shop/images/season.jpg" width="1024" height="576" alt="" loading="lazy" decoding="async" class="h-full w-full object-cover"/>
  </div>
  <div aria-hidden="true" class="absolute inset-0 bg-gradient-to-r from-blue-900 from-45% via-blue-900/60 via-60% to-transparent to-80%">
    <responsive on="mobile" class="hidden"/>
  </div>
  <div class="relative max-w-xl px-12 py-16">
    <responsive on="mobile" class="relative px-6 pt-6 pb-10"/>
    <h2 class="text-3xl font-bold text-white break-keep">$t:home.season.title</h2>
  </div>
</div>
```
- **전폭 색 띠**: 구역의 뿌리에 `g7-band`와 색 변수를 단다. 바탕만 화면 양 끝까지 칠해지고 글은 본문과 같은 선(머리 로고 선)에 그대로 있다. 색은 `bg-*`가 아니라 `--g7-band`로 정하고, 어두운 테마의 색도 같은 방법으로 적는다. 좌우 여백(`px-*`)은 주지 않는다(글이 로고보다 안쪽으로 밀린다). 폭 구간 class에도 세 클래스를 그대로 다시 적는다.

```html
<div data-ref="roastery_taste" id="taste" class="g7-band [--g7-band:var(--color-blue-700)] dark:[--g7-band:var(--color-blue-800)] grid grid-cols-2 gap-20 py-20 text-blue-50 g7-reveal-group">
  <responsive on="mobile" class="g7-band [--g7-band:var(--color-blue-700)] dark:[--g7-band:var(--color-blue-800)] grid grid-cols-1 gap-8 py-12 text-blue-50 g7-reveal-group"/>
  …
</div>
```

  띠 안에서 반쪽을 채우는 사진은 본문 폭까지만 간다. 사진까지 화면 끝에 붙이지 않는다(시안이 그렇게 했으면 7단계 대조표에 적는다). 색 변수를 빠뜨리면 띠가 칠해지지 않는다. `bg-*`만 단 채로 두면 본문 폭의 색 면이 되고 `b-edge`가 알린다.
- **곡선과 약도**(시안의 인라인 SVG): 조각에는 `<svg>`를 쓸 수 없다(등록되지 않은 태그). 색이 바뀌지 않는 그림은 `public/images/`의 파일로 넣고, 테마 색을 따라야 하는 선 그림은 CSS의 `mask`로 그린다. `main.css`의 `@layer components`에 클래스를 하나 만들고 빈 `<div aria-hidden="true">`에 단다. 가림막 그림의 선은 아무 색이나 되고(보이는 색은 `background`), `#`은 `%23`으로 적는다.

```css
.roast-curve-line {
  position: absolute;
  inset: 0;
  background: var(--color-blue-600);
  mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1000 300' preserveAspectRatio='none'%3E%3Cpath d='M20 60C50 60 60 250 130 250C230 250 960 160 960 44' fill='none' stroke='%23000' stroke-width='3' vector-effect='non-scaling-stroke'/%3E%3C/svg%3E") 0 0 / 100% 100% no-repeat;
}
```
- **인용문과 약력**: 인용문은 왼쪽 선(`border-l-2 border-blue-600 dark:border-blue-400 pl-3`), 약력은 `<ul class="space-y-1 text-sm …">`로 둔다.
- **휴대폰 폭**: 사진 자리와 글을 가로로 놓은 카드(`flex items-start gap-5`)는 휴대폰에서 위아래로 쌓는다(`<responsive on="mobile" class="card p-5 flex flex-col items-start gap-4"/>`). 그대로 두면 글이 좁은 칸에 갇힌다. 표는 휴대폰에서 글자를 한 단계 줄인다(`<responsive on="mobile" class="w-full text-left text-sm"/>`를 `<table>`의 첫 자식으로). 구역을 만든 뒤 375px에서 한 번 본다.
- **높이가 다른 두 칸**: 표와 짧은 카드처럼 높이가 크게 다른 것을 나란히 두면 짧은 쪽 아래가 비어 보인다. 짧은 쪽에 관련 내용을 더 두어 높이를 맞추거나(진료시간표 옆에 예약 상자와 야간·토요일 안내를 함께), 폭 비율을 바꿔 긴 쪽을 넓힌다. 빈 카드를 세로로 늘려 채우지 않는다.
- **누르면 바뀌는 상태**(자주 묻는 질문 펼치고 접기, 요일·탭 단추): 단추 안에 `<on type="click">`과 `<set-state target="local" …/>`을 두고, 그 값을 `_local.<이름>`으로 읽는다. 처음에는 값이 없으니 식에서 기본값을 정한다(`!!_local.faq1`이면 처음은 접힘, `_local.day ?? 1`이면 처음은 첫째 요일). 속성 이름 앞에 `:`를 붙이면 값이 글자가 아니라 숫자·참거짓으로 들어간다(`:day="1"`). `:`는 값이 JSON 리터럴(숫자, `true`·`false`)일 때만 붙인다. 식(`{{…}}`)에는 붙이지 않는다(아래 `faq1="{{!_local.faq1}}"`처럼). `:faq1="{{…}}"`은 굽기가 `invalid_type_literal`로 거부한다. 바뀌는 쪽은 `data-if`로 그린다. 보기와 원본 본보기는 아래에 있다.

```html
<!-- 질문 — 누르면 답을 펴고 접는다(처음은 접힘) -->
<h3>
  <button type="button" class="flex w-full items-center justify-between gap-4 py-4 text-left font-bold" aria-expanded="{{!!_local.faq1}}">
    <on type="click">
      <set-state target="local" faq1="{{!_local.faq1}}"/>
    </on>
    <span class="break-keep">$t:home.<업종>.faq.q1</span>
    <icon name="{{_local.faq1 ? 'chevron-up' : 'chevron-down'}}" class="shrink-0 text-muted"/>
  </button>
</h3>
<div data-if="{{!!_local.faq1}}" class="pb-5">
  <p class="text-muted break-keep">$t:home.<업종>.faq.a1</p>
</div>

<!-- 요일 단추 — 고른 단추만 짙게, 그날의 내용만 그린다(처음은 월요일) -->
<button type="button" aria-pressed="{{(_local.day ?? 1) === 1}}" class="{{(_local.day ?? 1) === 1 ? 'h-12 rounded-md bg-gray-900 text-white' : 'h-12 rounded-md bg-white text-gray-900'}}">
  <on type="click">
    <set-state target="local" :day="1"/>
  </on>
  <span>$t:home.<업종>.days.mon</span>
</button>
<div data-if="{{(_local.day ?? 1) === 1}}">…월요일 내용…</div>
```

  원본 본보기는 `layouts/partials/board/show/_post_attachments.g7.html`(첨부파일 목록 펼치고 접기, 처음은 펼침이라 `_local.showAttachments !== false`로 읽는다)이다. 탭의 내용은 고를 수 있는 것마다 HTML에 모두 두고 `data-if`로 하나만 그린다(스크립트로 그리지 않는다). 식 안 따옴표 문자열의 클래스도 빌드에 들어간다(`class-not-built`는 따옴표 안을 클래스로 읽는다).
- **골라서 숨기는 구역과 메뉴 링크**: 종류 단추로 고르지 않은 구역을 숨길 때, 메뉴가 가리키는 `id`를 숨는 요소에 달면 숨은 동안 `/#single`이 갈 곳이 없다. `id`는 늘 그려지는 바깥 `<div>`에 달고 `data-if`는 그 안쪽 요소에 단다(`<div id="single"><div data-if="{{(_local.kind ?? 'all') === 'all' || _local.kind === 'single'}}">…</div></div>`).
- **휴대폰 아래에 붙는 상담 바**(시안에 있을 때만): 홈의 맨 마지막 조각으로 둔다. `sticky`라서 본문이 끝나면 멈추고 꼬리를 가리지 않는다(`fixed`로 두면 꼬리의 저작권 줄을 덮는다). 바깥은 `hidden`이고 휴대폰·태블릿 폭에서만 보인다. 전화 단추는 번호가 있을 때만 그린다. 단추의 색 클래스(`btn-cta`)는 2단계에서 만든 의미 클래스다.

```html
<!-- 빠른 상담 바 — 휴대폰·태블릿 홈의 화면 아래에 붙어 있다가 본문이 끝나면 멈춘다 -->
<partial description="빠른 상담 바 - 전화와 신청">
  <div data-ref="<업종>_quick_bar" class="hidden">
    <responsive on="portable" class="sticky bottom-0 z-20 -mx-4 flex gap-2 border-t border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 px-4 py-2.5 shadow-lg"/>
    <a href="tel:{{_global.templateSettings?.footer?.cs_phone}}" data-if="{{!!_global.templateSettings?.footer?.cs_phone}}" class="btn btn-outline w-2/5 py-3 font-bold">$t:home.<업종>.bar.call</a>
    <a href="/#apply" class="btn btn-cta flex-1 py-3 font-bold">$t:home.<업종>.bar.apply</a>
  </div>
</partial>
```
- **조각 나누기**: 구역 하나에 조각 하나를 권한다(`_<업종>_hours`, `_<업종>_tour`처럼). 한 조각이 150줄을 넘으면 나눈다. 편집기에서 구역 단위로 찾기 쉽다.

## 2. 머리 메뉴의 기본값

원본의 기본 메뉴는 커뮤니티·쇼핑몰용이다(홈, 새글, 인기, 쇼핑, 쿠폰존, 게시판). 업종이 다르면 `config/settings/defaults.json`의 `defaults.header.menu`를 시안의 메뉴에 맞게 바꾼다.

```json
"menu": [
    { "id": "home", "kind": "home", "label": {}, "is_active": true, "visibility": "all", "roles": [], "children": [] },
    { "id": "about", "kind": "link", "label": { "ko": "병원 소개", "en": "About" }, "url": "/page/about", "new_tab": false, "is_active": true, "visibility": "all", "roles": [], "children": [] },
    { "id": "boards", "kind": "boards", "label": {}, "is_active": true, "visibility": "all", "roles": [], "children": [] }
]
```

- `kind`는 자동 항목(`home`, `new`, `popular`, `shop`, `coupons`, `boards`)이거나 직접 주소 항목(`link`)이다. `link`의 `url`은 사이트 안 경로(`/…`)나 http(s) 주소만 된다. 페이지 안 위치(`#…`)는 쓰지 않는다. 자동 항목도 `label`은 바꿔도 된다(쇼핑몰의 「쇼핑」을 「카테고리」로). 메뉴 이름이 그 값으로 나온다.
- 주소는 그 사이트에 실제로 있는 것만 쓴다. 문서 주소는 `defaults.documents`의 값(`/page/about`, `/page/faq`, `/page/contact` 등)을 쓰면 안전하다. 문서가 실제로 만들어져 있는지 확인하고, 없으면 보고에 적는다(반영한 뒤에는 `check_site --tour`의 `b-missing-page`가 없는 게시판과 문서를 잡는다). 테마의 `defaults.documents` 값 자체는 바꾸지 않는다(비우면 템플릿 시험 `template-settings-bindings`가 실패한다). 업종에 맞지 않는 꼬리 링크(병원의 환불 정책 등)는 운영자가 관리 화면의 템플릿 설정 「문서」에서 그 주소를 비우도록 보고에 적는다.
- 한 줄 머리(`tools/apply_header.py`를 적용한 템플릿)에서는 상위 항목 하나가 낱말 하나이고, 하위(`children`)가 있는 항목들이 메가 메뉴의 단이 된다. 하위는 한 단계만 된다.

```json
{ "id": "support", "kind": "link", "label": { "ko": "고객 지원", "en": "Support" }, "url": "", "new_tab": false, "is_active": true, "visibility": "all", "roles": [],
  "children": [
    { "id": "faq", "kind": "link", "label": { "ko": "자주 묻는 질문", "en": "FAQ" }, "url": "/page/faq", "new_tab": false, "is_active": true, "visibility": "all", "roles": [], "children": [] }
  ] }
```

- 묶음 이름만 필요한 상위 항목은 `url`을 비운다. 낱말을 눌러도 이동하지 않고 메가 메뉴만 열린다. `url`이 있으면 메가 메뉴의 단 제목이 그 주소로 가는 링크가 된다.
- 한 줄 머리에서 `boards`는 낱말 하나(이름은 `label`, 비우면 "게시판")가 되고 게시판 전체가 그 하위로 들어간다. `shop`은 "쇼핑" 낱말 하나에 상품·리뷰가 하위로 들어간다. `defaults.header.max_boards`는 한 줄 머리에서 쓰이지 않는다.
- 두 줄 머리(도구를 적용하지 않은 템플릿)에서는 `boards`가 게시판을 탭으로 늘어놓는다. 수가 많으면 `defaults.header.max_boards`(1~10)를 줄인다.
- 업종에 필요한 게시판이 하나뿐이면(병원의 공지사항 등) `boards`를 빼고 그 게시판에 `link` 항목을 거는 편이 깔끔하다. 그 게시판 주소가 이 사이트에 실제로 있는지 먼저 확인한다.
- 업종에 필요 없는 자동 항목(병원의 `shop`, `coupons`)은 목록에서 뺀다.
- 상위와 하위를 모두 세어 30개까지다(꺼 둔 항목도 센다). 하위까지 풍부하게 짜면 넘기 쉽다. 넘으면 반영할 때 메뉴 전체가 거부되고 이유는 `defaults.header.menu`의 형식이 틀렸다고만 나온다. 같은 파일의 스키마(`header.menu`)에 있는 `max_items`를 필요한 만큼 올린다. 코어가 받는 최댓값은 100이다. 겹친 `id`, 빈 이름, 두 단계 아래의 하위처럼 코어가 거부하는 다른 것까지 `check_theme`이 `menu-refused`로 하나씩 알린다.
- 이것은 기본값이라 운영자가 템플릿 설정에서 메뉴를 저장한 뒤에는 운영자의 값이 쓰인다.
- 사이트 이름과 로고는 템플릿이 아니라 환경설정의 값이다. 바꾸지 않고 보고에 "환경설정에서 사이트 이름을 정해야 한다"고 적는다.

### 메가 메뉴 판의 문구

`lang/partial/ko/nav.json`(영어는 `en/nav.json`)에 `mega`를 더한다. 열쇠는 메뉴 항목의 `id`다.

```json
"mega": {
  "practice": {
    "description": "사건마다 쟁점과 필요한 절차가 다릅니다. 분야에 맞춰 검토합니다.",
    "aside_title": "어느 분야인지 모르겠다면",
    "aside_body": "상담 예약에 상황을 적어 주시면 맞는 분야를 함께 찾아 드립니다."
  },
  "practice-civil": { "description": "계약 분쟁, 손해배상, 채권 회수" },
  "practice-family": { "description": "이혼, 양육, 상속과 유언" }
}
```

- `description`(상위)은 한두 문장, `aside_title`은 방문자가 망설일 만한 상황, `aside_body`는 그때 할 일이다. 운영자에게 하는 말을 쓰지 않는다.
- 하위의 `description`은 그 화면에서 무엇을 얻는지 명사 위주로 짧게 쓴다.
- 자동 항목도 열쇠가 같다(`boards`, `shop`). 두 항목은 하위를 스스로 가져 판을 열므로 `mega.shop`, `mega.boards`의 `description`·`aside_title`·`aside_body`를 쓴다(없으면 판 왼쪽 소개가 비고 검사 도구가 `mega-copy`로 알린다).

### 홈 구역으로 가는 하위 메뉴

```html
<div data-ref="clinic_hours" id="hours" class="py-10 g7-reveal-group">
```

메뉴 주소는 `/#hours`다. 구역 안의 카드나 줄 하나에 `id`를 달면 하위 메뉴가 그 줄로 바로 간다(`id="practice-civil"`). `id`는 화면 전체에서 하나여야 한다. 등장 연출로 움직이는 요소(`g7-reveal`, `g7-reveal-group`의 자식)에는 달지 않는다. 떠오르기 전에는 제자리보다 아래에 있어, 메뉴로 내려가면 그만큼 지나쳐 제목이 머리에 가린다. 묶음의 뿌리는 움직이지 않으므로 거기에 단다.

### 머리의 신청 단추

시안 머리의 오른쪽에 채운 단추(「상담 신청」, 「예약하기」)가 있으면 `config/settings/defaults.json`의 두 칸에 적는다. 칸은 `apply_header.py`가 만든다. 운영자는 관리 화면의 템플릿 설정 「헤더」에서 바꾼다.

```json
"header": {
    "cta_label": { "ko": "상담 신청", "en": "Book a visit" },
    "cta_href": "/#apply"
}
```

- **나오는 곳:** 데스크톱은 머리의 오른쪽 끝, 휴대폰은 서랍의 메뉴 바로 위다. 휴대폰 머리에는 놓을 폭이 없다. 하단 상담 바와는 따로 움직이므로 둘 다 두어도 된다.
- **글:** 언어마다 스무 자까지 저장되지만 여덟 자 안팎으로 쓴다. 길면 192px에서 … 로 잘린다.
- **주소:** 사이트 안 경로(`/page/contact`), 홈의 구역(`/#apply`), `http(s)://` 주소만 된다. 바깥 주소는 새 탭으로 연다. 이 사이트의 주소는 도메인 없이 `/`로 시작하게 적는다(도메인까지 적으면 서랍에서는 새 탭으로 열린다). `tel:`과 `#apply`(앞에 `/` 없음)는 서버가 저장을 거부하고, 기본값에 적어도 그리지 않는다.
- **비워 두기:** 글과 주소 가운데 하나라도 비면 단추가 없고 머리는 전과 같다.
- **다른 단추와의 관계:** 신청 단추가 있으면 채운 단추는 그것 하나다. 회원가입은 로그인과 같은 글 링크가 된다. 1024~1279px에서는 메뉴 자리를 남기려고 회원가입 링크와 회원 이름을 빼고 아바타만 둔다(가입 링크는 로그인 화면에 있다).
- **메뉴 폭:** 단추 글이 일곱 자(「레벨테스트 신청」)일 때 1024px의 메뉴 칸은 회원 화면에서 약 410px이다. 상위 낱말 다섯 개가 들어간다. 여섯이면 이 폭에서 메뉴를 옆으로 밀어야 할 수 있으니 1024px 화면을 확인한다.

`check_theme.py`는 기본값이 한쪽만 채워졌거나, 쓸 수 없는 주소거나, 없는 구역을 가리키면 `header-cta` 오류로 알린다.

## 3. 상단 안내 띠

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

베이스 레이아웃에 `<include>`와 `<init>`의 동작을 더하는 것은 안전하다. 검사 도구의 `harness-file-edited`는 이것 때문에 나오지 않고, 도구가 쓴 문장(머리와 꼬리의 태그 한 줄)을 바꿨을 때 나온다. 그 경고가 나오면 바꾼 줄을 보고에 적는다. 다음에 `--update`를 돌리면 그 값은 도구의 것으로 돌아간다.

띠 안에 펼치는 목록(언어, 관련 누리집)이 있으면 목록이 머리 뒤로 깔린다. 목록이 열린 동안에만 띠의 층을 머리보다 올린다. 늘 올려 두면 메가 메뉴가 띠 뒤로 깔린다.

띠는 일반 흐름에 있고 머리는 화면 맨 위에 붙는 요소라, 띠를 `sticky`나 `fixed`로 만들지 않는다(머리와 겹친다). 히어로의 머리 겹침과도 그대로 맞물린다. 맨 위에서는 띠 아래에 투명한 머리가 히어로 위로 겹치고, 스크롤하면 띠가 지나간 뒤 머리가 불투명해진다. 스크롤을 20px쯤 내린 동안에는 띠 일부와 불투명한 머리가 함께 보이는데, 이것은 코어의 머리 전환 기준(맨 위에서만 투명)에 따른 것이라 고치지 않는다.

## 4. 히어로 슬라이더의 모양(덮기 CSS)

슬라이더의 모양(버튼 색, 줄바꿈)은 덮기 CSS로 바꾼다. 세 곳을 고친다.

1. `src/styles/overrides/sirsoft-hero_section.css`를 만든다. 플러그인의 클래스만 쓴다: `.hs-slider__title`, `.hs-slider__description`, `.hs-slider__eyebrow`, `.hs-slider__button`. 한글 문구에는 `word-break: keep-all; overflow-wrap: break-word;`를 준다. 제목, 설명, 작은 머리글의 글자색은 CSS로 덮지 말고 명세의 `title_color`, `description_color`, `eyebrow_color`로 정한다. 단추는 반대다. 명세에 단추 색 항목이 없으므로 덮기 CSS에서 **바탕색과 글자색을 함께** 정한다. 바탕만 바꾸면 밝은 배너(`tone: light`)에서 플러그인의 짙은 글자색이 남아 대비가 모자란다. 글꼴은 덮지 않는다. 시안의 히어로 제목이 명조여도 Pretendard로 둔다(스킬 2단계의 글꼴 규칙). 글자 크기와 단추 모양도 명세에 없으므로 아래 「확장의 기본 모양」과 시안을 견주어 다른 것만 덮는다.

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

3. `vite.config.ts`에 덮기 파일을 `dist/css/overrides/`로 옮기는 플러그인이 없으면, 그누보드7의 학습용 사용자 템플릿(`templates/_bundled/gnuboard7-hello_user_template/vite.config.ts`)의 `extensionCssOverrides` 함수를 옮겨 `plugins`에 더한다. 함수가 쓰는 가져오기도 함께 더한다(`import fs from 'fs'`, `vite`에서 `type Plugin`).

4. `python tools/apply_hero.py <템플릿 폴더>`를 돌린다. 1번 파일 끝에 `g7-harness:hero-fit` 구간(원본 `assets/hero/hero-fit.css`와 `hero-stack.css`)을 넣고, 2번 선언이 없으면 더한다. 배너 높이가 「그림 비율 높이」와 「글이 다 보이는 높이」 중 큰 쪽이 되어 글 상자에 스크롤이 생기지 않는다. 폭 1024~1303px에서는 넘김 화살표를 좁혀 글과 떼어 놓는다. 구간 안은 손으로 고치지 않는다. `.hs-slider`의 높이, 최대 높이, `overflow`를 구간 밖에서 다시 정하지 않는다(글이 다시 잘린다).

덮기 CSS는 5단계의 빌드와 반영 뒤에 화면에 나타난다.

### 확장의 기본 모양

덮지 않으면 다음 값으로 나온다(1.0 판에서 읽은 값). 시안과 다른 항목만 덮기 CSS의 표식 구간 밖에 적는다. 특히 단추는 흰 알약 모양이라 시안의 각진 단추와 다르게 보인다.

| 요소 | 크기 | 굵기·줄 높이 | 그 밖 |
| --- | --- | --- | --- |
| 제목 `.hs-slider__title` | `clamp(1.25rem, 3.2vw, 2.75rem)` | 700, 1.2 | 글자 그림자 |
| 작은 머리글 `.hs-slider__eyebrow` | `clamp(0.8125rem, 1.4vw, 1.25rem)` | 600 | 글자 그림자 |
| 설명 `.hs-slider__description` | `clamp(0.875rem, 1.6vw, 1.25rem)` | 줄 높이 1.5 | 글자 그림자 |
| 단추 `.hs-slider__button` | 안쪽 여백 `10px 20px` | 600 | 모서리 `9999px`, 바탕 `#fff`, 글자 `#111827` |

```css
.hs-slider__title { font-size: clamp(2rem, 1.1rem + 2.7vw, 3.5rem); line-height: 1.28; font-weight: 800; }
.hs-slider__button { border-radius: 6px; }
```

제목을 키우면 배너 높이는 `apply_hero.py`의 구간이 글에 맞춰 늘린다. 키운 뒤 사이트 검사의 `b-hero-scroll`로 확인한다.

### 바탕색 위에 사진과 도형이 함께 놓인 히어로

시안의 히어로가 꽉 찬 사진도, 도형뿐인 바탕도 아니고 **색 면 위에 제품 사진 한두 장과 도형**이 놓인 모양이면 `hero_image.py`의 HTML 모드를 쓴다. 바탕 HTML에 사진을 `<img>`로 넣으면 함께 찍힌다. 사진 모드(`--color`)로 만들면 사진이 칸에 꽉 차고 도형이 빠져 시안과 달라진다. 장마다 HTML을 하나씩 만들고, 사진은 HTML에서 본 상대 주소로 적는다.

```html
<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><title>바탕 1</title><style>
* { margin: 0; box-sizing: border-box; }
body { position: relative; width: 100vw; height: 100vh; overflow: hidden; background: #dfe6da; }
img, i { position: absolute; display: block; }
img { object-fit: cover; }
i { left: 1150px; top: 50px; width: 370px; height: 370px; border-radius: 50%; background: #f0f3ee; }
.main { left: 930px; top: 107px; width: 334px; height: 418px; }
.sub { left: 1278px; top: 272px; width: 222px; height: 277px; }
@media (max-width: 750px) { i, .sub { display: none; } .main { left: 140px; top: 84px; width: 470px; height: 476px; } }
</style><body><i></i><img class="main" src="photo-1.jpg" alt=""><img class="sub" src="photo-2.jpg" alt=""></body></html>
```

- 명세는 `"overlay": "none"`, `tone`은 바탕색이 밝으면 `light`로 둔다.
- 휴대폰에서는 사진을 한 장만 남기고 도형과 둘째 사진은 뺀다. 좁은 그림에 다 넣으면 글자 뒤로 들어간다.
- 그림은 배너를 꽉 채우며 잘린다. PC 그림(1920×640)에서 늘 보이는 것은 가운데뿐이므로 사진과 도형은 가로 400~1520px 안에 둔다(아래 「배너를 기본보다 높게」처럼 높이를 키우면 1024~1280px 창에서 391~1529px만 보인다). 휴대폰 그림(750×1000)도 배너가 길어지면 좌우가 잘려, 창 폭 320px에서는 170~580px만 보인다. 피사체의 중심을 가운데(375px)에 둔다.
- 다른 높이에서 보이는 폭은 「창 폭 ÷ 배너 높이 × 640」px이고(1920을 넘으면 전부), 그림의 가운데를 기준으로 양쪽이 똑같이 잘린다. 창 1440px에 배너가 800px 높이면 1152px, 곧 384~1536px만 보인다. 도형과 큰 글자로만 된 히어로도 같다.

### 히어로 위에 검색칸이나 로그인 카드

커뮤니티 시안은 히어로 위에 글 검색칸과 로그인 카드를 겹쳐 두는 일이 많다. 배너에는 그런 항목이 없으므로 홈 본문의 **첫 조각**으로 만들고, 넓은 화면에서만 배너 위로 끌어올린다. 배너를 끄거나 창이 좁으면 배너 아래의 보통 구역으로 남는다.

```css
/* main.css 끝, @layer 밖 */
@media (min-width: 1024px) {
  html:has(.hs-slider--full) .home-tools { position: relative; z-index: 5; height: 0; }
  html:has(.hs-slider--full) .home-tools-search { position: absolute; left: 0; bottom: 136px; width: min(41%, 31rem); }
  html:has(.hs-slider--full) .home-tools-login { position: absolute; right: 0; bottom: 64px; width: 19rem; }
}
```

```css
/* 덮기 CSS, 표식 구간 밖 — 글 아래에 검색칸 자리를 비운다 */
@media (min-width: 1024px) {
  html:has(.home-tools) .hs-slider--full:not(.hs-slider--promo) .hs-slider__text { padding-bottom: 240px; }
}
```

- 배너 그림은 카드가 올 자리를 비우고 그린다. 1024px과 1280px에서 카드가 그림의 중심을 가리지 않는지 본다. 가리면 그 폭에서 카드를 좁힌다.
- 배너 그림은 어두운 테마에서도 그대로다. 카드 없이 그림 위에 바로 놓이는 글자(자주 찾는 말)는 테마를 따르지 않는 고정 색으로 적는다.
- 이 조각에는 `g7-reveal-group`을 달지 않는다(첫 화면에 바로 보여야 한다).

### 배너를 기본보다 높게

기본 높이는 그림 비율(3:1)이고, 머리가 겹치는 배너는 적어도 400~480px이다. 시안의 히어로가 이보다 높으면(예: 1440에서 720px) **밑받침 칸(`::before`)의 최소 높이만** 덮기 CSS의 표식 구간 밖에서 키운다. `.hs-slider`의 `height`나 `max-height`는 정하지 않는다(글이 잘린다). 밑받침 칸은 배너를 받는 동안에도 자리를 잡아 주므로 본문이 밀리지 않고, 글이 더 길면 배너가 글을 따라 늘어난다.

```css
@media (min-width: 1024px) {
  .hs-slider--full.hs-slider--header-overlay:not(.hs-slider--promo):not(.hs-slider--mobile)::before { min-height: min(56.25vw, 720px); }
}
```

선택자를 줄이지 않는다. `apply_hero.py`의 구간이 파일 끝에 있어, 앞에 `.hs-slider--full`이 없으면 구간의 값에 진다. 높이를 키우면 글 위아래 여백(`.hs-slider__text`의 `padding-bottom`), 점(`--swiper-pagination-bottom`)과 일시정지 단추(`.hs-slider__controls-layer`의 `bottom`)의 자리를 함께 본다.

### 휴대폰에서 사진 아래에 글

글은 그림 높이의 41% 아래에 놓인다(`apply_hero.py`의 구간이 지킨다. 글이 길면 배너가 길어진다). 시안이 휴대폰에서 사진을 크게 두고 그 아래에 글을 놓으면, 그림의 사진 칸을 키우고 글 상자의 위 여백으로 글을 그 아래로 내린다. 배너는 글에 맞춰 저절로 길어진다.

```css
.hs-slider--mobile.hs-slider--header-overlay:not(.hs-slider--promo) .hs-slider__text { padding-top: 452px; padding-bottom: 84px; }
```

- 위 여백은 창 폭 320, 375, 414, 767px에서 **화면에 보이는 사진의 아래 끝**보다 커야 한다. 그림이 배너 크기에 맞춰 늘거나 줄어 폭마다 다르다. 사진 아래 끝이 그림의 56%(1000 가운데 560)이고 위 여백이 452px이면 배너 높이는 754~781px, 사진 아래 끝은 422~448px이라 네 폭 모두 겹치지 않았다.
- 이 규칙을 적은 뒤 `apply_hero.py`를 다시 돌린다. 도구가 테마의 글 자리를 알아보고 41% 규칙을 뺀다. 둘이 겹치면 배너가 지나치게 길어진다.
- 이 규칙은 그 위치의 모든 배너에 걸린다. 사진 칸의 높이가 다른 배너가 섞이면 글이 사진 위로 올라간다(사이트 검사의 `b-image-contrast`). 장마다 사진 칸의 높이를 같게 만들고, 바꾼 치수를 보고의 운영자 할 일에 적는다.

### 밝은 배너

시안의 히어로가 밝은 사진에 짙은 글자면 `hero_image.py`의 `--color`에 그 밝은 색을 주고(`--color "#ece6da"`) 명세를 다음처럼 쓴다.

```json
{
  "position": "home_hero",
  "image": "roastery-1-pc.jpg",
  "image_mobile": "roastery-1-mobile.jpg",
  "title": {"ko": "화요일과 목요일,\n볶은 다음 날 보내요", "en": "Roasted Tuesday and Thursday,\nshipped the next day"},
  "description": {"ko": "주문을 받고 볶아 200g씩 담아요.", "en": "Roasted to order in 200g bags."},
  "button_text": {"ko": "이번 주 원두 고르기", "en": "See this week's beans"},
  "link_url": "/#beans",
  "tone": "light",
  "overlay": "none",
  "title_color": "#22261F",
  "description_color": "#3B4037",
  "align": "left",
  "text_width": 55,
  "settings": {"width": "full", "header_overlay": true}
}
```

- `title_color`와 `description_color`는 시안의 글자색이다.
- 넘김 화살표와 쪽 표시는 머리가 겹치는 배너(`header_overlay`)에서 저절로 짙어진다(`apply_hero.py`가 넣는 구간이 장마다 바탕 밝기를 따른다). 덮기 CSS로 색을 다시 정하지 않는다. 머리가 겹치지 않는 배너는 확장이 바탕 밝기를 알려 주지 않아 흰색 그대로다.
- 그림이 뜨기 전의 바탕도 같은 구간이 밝게(`gray-100`) 바꾼다. 확장은 그림 뒤에 늘 짙은 남색을 깔아, 느린 회선에서는 짙은 제목이 남색에 묻힌 채 보인다. 구간이 옛것이면 `check_theme`이 `hero-fit`으로 알리니 `apply_hero.py`를 다시 돌린다.
- 확장의 글자 그림자가 짙은 글자를 흐리게 하면 덮기 CSS의 표식 구간 밖에서 `text-shadow: none`을 준다.

## 5. 움직임(스크롤 등장, 카드 떠오름)

`tools/apply_motion.py`를 돌린 템플릿에서 쓴다. 레이아웃에는 클래스만 단다.

```html
<!-- 구역의 뿌리: 작은 머리글, 제목, 설명, 격자가 저마다 화면에 들어올 때 떠오른다 -->
<div data-ref="clinic_services" class="py-10 g7-reveal-group">
  <p class="…">$t:home.clinic.services.kicker</p>
  <h2 class="…">$t:home.clinic.services.title</h2>
  <!-- 카드 격자: 함께 들어온 카드가 차례로 떠오른다. 폭 구간 class 에도 같은 클래스를 적는다 -->
  <div class="grid grid-cols-3 gap-4 g7-reveal-group">
    <responsive on="tablet" class="grid grid-cols-2 gap-4 g7-reveal-group"/>
    <responsive on="mobile" class="grid grid-cols-1 gap-4 g7-reveal-group"/>
    <div class="card p-6 g7-lift">…</div>
    <div class="card p-6 g7-lift">…</div>
  </div>
</div>
```

- 구역의 뿌리와 그 안의 격자에 함께 달아도 된다. 묶음을 한꺼번에 켜지 않고 자식마다 따로 재므로, 화면보다 긴 구역도 제목은 제목이 보일 때, 카드는 그 줄이 보일 때 나온다.
- 스크롤을 내릴 때도 올릴 때도, 화면 밖으로 완전히 나갔다가 다시 들어올 때마다 재생한다. 조금이라도 보이는 동안에는 다시 숨기지 않는다.
- 옆으로 넘기는 줄(가로 스크롤)의 묶음에는 달지 않는다. 옆에 가려진 항목이 숨은 채 남는다. 그 줄을 감싼 요소에 단다.
- 상자가 없는 요소(`class="contents"`)에는 달지 않는다. 화면에 들어왔는지 잴 수 없어 자식이 숨은 채 남는다. 그 바깥이나 안쪽의 상자 있는 요소에 단다.
- 제 애니메이션을 가진 자식(`animate-spin` 같은 `animate-*`)은 등장 연출 없이 그대로 나타난다.
- 차례는 함께 들어온 형제끼리 매긴다. 일곱째까지 차례를 두고, 여덟째부터는 일곱째와 같은 때에 나온다.
- 자료로 그리는 목록(`data-each`)의 부모에 달아도 된다. 숨김과 등장은 "묶음의 자식" 규칙이라 늦게 그려진 자식에도 그대로 적용된다(화면에서 따로 확인하지는 않았다).

동작은 이렇게 나뉜다.

| 맡는 곳 | 하는 일 |
| --- | --- |
| `src/support/scrollReveal.ts` | 준비되면 문서 뿌리에 `data-reveal-ready`를 단다. 화면에 들어온 요소에 `data-revealed`(값은 차례)를 달고, 화면 밖으로 완전히 나가면 뗀다. 켤 때 이미 보이던 요소의 값은 `instant`라 처음에는 재생하지 않는다 |
| `main.css` | `data-reveal-ready`가 있을 때만 아직 등장하지 않은 요소를 숨긴다. `data-revealed`가 붙을 때마다 `g7-reveal-in` 애니메이션을 돌린다 |

스크립트가 돌지 않는 곳에서는 숨김이 적용되지 않아 내용이 처음부터 보인다. 검색 로봇용 정적 화면, 레이아웃 편집기(다른 템플릿의 화면이라 초기화가 건너뛴다), 움직임 줄이기를 켠 기기가 그렇다. 그래서 등장 연출 때문에 내용이 영영 안 보이는 일은 없다.

값은 `main.css`의 변수로 바꾼다.

| 변수 | 기본값 | 뜻 |
| --- | --- | --- |
| `--g7-motion-reveal` | 700ms | 떠오르는 시간 |
| `--g7-motion-shift` | 1.5rem | 아래에서 올라오는 거리. 40px까지만 듣는다(더 크면 화면 끝에서 등장이 되풀이된다) |
| `--g7-motion-step` | 80ms | 함께 들어온 형제 사이의 간격 |
| `--g7-motion-hover` | 240ms | 카드가 떠오르는 시간 |
| `--g7-motion-ease` | cubic-bezier(0.16, 1, 0.3, 1) | 빠르게 나와 천천히 멈추는 곡선 |

세 클래스로 안 되는 연출(숫자가 올라가는 통계, 가로로 흐르는 띠, 스크롤에 따라 움직이는 그림)은 옮기지 않고 보고에 적는다. 새 `@keyframes`를 조각마다 만들지 않는다.

## 6. 템플릿 자체 시험에서 통과하지 않는 것

복제한 테마에서 전체 시험(`npx vitest run --testTimeout=90000`)을 돌리면 통과하지 않는 것이 남는다. 치과 테마에서 원인별로 센 것이다(2026-12-12, 전체 약 4,800건 가운데. 2026-12-23 코어 7.2.2 에서 다시 봄). 여기 없는 실패는 새 결함으로 보고 고친다.

| 원인 | 건수 | 어느 시험 | 할 일 |
| --- | --- | --- | --- |
| 일본어 언어팩이 없음 | 36 | ko·en·ja 세 언어를 함께 보는 시험 11개 파일: `control-accessible-names`, `user-base-mobile-header-a11y`, `AccessibleNameI18n`, `IconOnlyControlNames`, `layout-translation-keys`, `layout-meta-title-i18n`, `fileUploaderSizeHint`, `mypage-board-comments-blinded`, `mypage-inquiries-toggle-name-i18n`, `board-search-placeholder`, `error-default-layout`(이것은 시험 0건에 파일째 실패로 나온다). 메시지는 `lang-packs/_bundled/g7-template-<식별자>-ja` 의 ENOENT 이거나 ja 쪽 키가 비었다는 것 | 없음. 언어팩은 복제 범위 밖이다 |
| 한 줄 머리로 구조가 달라짐 | 10 | `HeaderFooterModuleFlags`(탭의 쇼핑·게시판), `currencySelector`(머리의 통화·언어), `header-menu-coupons-auto-item`과 `hero-extension-points`(`Header.tsx` 안의 문장을 찾음), `shop-reviews-feed`(탭 줄의 리뷰 링크), `NavigationLinks`(탭 메뉴), `LongTextOverflowGuards`(로고·탭의 폭 클래스) | 없음. 같은 동작은 `apply_header.py`가 넣는 시험(`HeaderMenu`, `HeaderPropRender`, `HeaderRecentSearch`, `FooterLanguage…`, `headerMenuModel`)이 본다 |
| 홈 구역과 메뉴 기본값을 바꿈 | 2~4 | `home-page-placements`(맨 위 자리 뒤에 새 조각이 들어감), `template-settings-bindings`(메뉴 기본값 개수). 상품 구역을 시안 순서대로 앞으로 옮겼으면(7절) 원본 순서를 재는 `home-page-placements`의 「본문 섹션 넷의 순서」와 `home-shop-sections`의 「게시판 요약 줄 아래」, 「두 줄 조각을 그대로 include」도 | 없음(의도한 변경) |

- 한 파일의 실패 건수는 테마마다 조금 다르다(메뉴 기본값, 새 조각 수).
- 도구가 바꿔 넣는 원본 시험: `public-settings-consumed-keys`의 「푸터는 사업자 정보를 받지 않는다」는 한국형 꼬리가 템플릿 설정의 회사 정보를 넘기므로 `apply_header.py`가 「쇼핑몰이 그리는 사이트에서는 비우고 쇼핑몰 값을 직접 읽지 않는다」로 바꿔 잰다(같은 정보를 두 번 그리지 않는다는 뜻은 같다). `ResponsiveWidthClasses`의 「Footer 본문 칸 여백」도 도구가 꼬리 여백을 1024px 미만에서 `px-4`로 맞추므로 그 값을 기대하게 바꾼다.
- 시간 제한을 늘리지 않고 돌리면(기본 5초) 느린 시험이 `Test timed out`으로 실패해 새 결함처럼 보인다. `popular-searches-widget`은 파일 하나에 1분쯤 걸린다. `--testTimeout=90000`을 주면 통과한다. 전에 「기본 템플릿에서도 실패」로 적었던 `popular-searches-widget`, `multilingualFieldRender`, `assetOrigin.directAsset`, `ImageGalleryDownloadHeaders`는 코어 7.2.2 에서 모두 통과하므로, 이제 실패하면 새 결함으로 본다. 예외가 하나 있다. 홈에서 최근 글 자료(`boards/posts/recent`)의 `limit`을 5가 아닌 수로 바꾸거나 같은 주소를 다른 수로 하나 더 부르면 `popular-searches-widget`의 「보내는 파라미터 값이 같은 API 를 부르는 레이아웃 선언과 같다」가 실패한다. 편집기 목록의 값과 견주는 시험이라 화면에는 문제가 없다. 이 시험은 `templates/_bundled`에 있는 모든 테마의 레이아웃을 함께 읽으므로, 그 폴더의 다른 테마가 값을 바꿨어도 내 테마의 시험이 실패한다. 메시지에 나온 값이 내 테마에 없으면 다른 테마의 것이다. 새 글을 더 많이 그리려고 일부러 바꾼 것이면 그대로 두고 보고에 적는다.
- 전체 시험과 사이트 검사(`check_site.py`)를 동시에 돌리지 않는다. 둘 다 컴퓨터를 꽉 써서 `popular-searches-widget`이 90초를 넘겨 실패한 적이 있다. 혼자 다시 돌려 통과하면 결함이 아니다.
- 새 조각이 걸리는 시험: `productThumbnailFallback`은 실제 자료의 사진을 그리는 새 조각에 대체 아이콘 짝이 없으면 실패한다. 위 목록의 원인이 아니라 고칠 결함이다(1절의 그림 자리 모양).
- 자료를 받아 그리는 새 조각과 영어 문구가 걸리는 시험도 셋 있다. 모두 고칠 결함이거나 시험에 내 조각을 알리는 일이다.

| 시험 | 걸리는 까닭 | 고치는 법 |
| --- | --- | --- |
| `loadingNegativeState` | 자료를 받는 중에 「없을 때의 띠」가 잠깐 보인다(받는 중의 값은 `undefined`라 `(x?.data ?? []).length === 0`이 참이 된다) | 조건 앞에 `x !== undefined &amp;&amp;`를 붙여 받은 뒤에만 그린다 |
| `list-loading-empty-state` | 자료가 0건일 때 보이는 띠를 새로 만들었는데 시험의 표본 목록(`CASES`)에 없다 | 같은 파일의 `CASES`에 한 줄을 더한다: 조각의 `.json` 경로, 조건 문구의 일부, 자료 이름, 0건일 때와 있을 때의 값. 제외 목록에 넣어 넘기지 않는다 |
| `pluralResidual` | 영어 문구가 `{{count}} products`뿐이라 하나일 때 「1 products」가 된다 | 영어 파일에 같은 키의 `_one`을 더한다(`"status_one": "Showing {{count}} product"`) |

- `apply_body.py`까지 적용한 쇼핑몰 테마에서도 위 원인만 남았다(2026-12-23, 전체 5,067건 가운데 21개 파일 51건). 본문 짜임이 원본 시험과 부딪치는 곳은 도구가 시험을 바꿔 넣으므로(8절) 여기 목록에 더하지 않는다.
- 시험을 돌리려면 그누보드7 뿌리에 `node_modules`가 있어야 한다(React와 시험 도구가 거기 있다). 템플릿 폴더에 `jsdom`을 따로 설치하지 않는다. 뿌리의 것과 버전이 어긋나 시험이 시작도 못 한다.

## 7. 상품 줄·게시판 글을 새 구역 안에 그리기

시안의 상품 구역 머리글을 살리면서 실제 상품을 그리는 모양이다. 머리글은 새 조각이 가지고, 상품 줄(`product-rail`)에는 제목을 주지 않는다(원본 부품은 제목이 없어도 빈 `<h2>`를 그렸는데, `apply_body.py`가 제목이 있을 때만 그리게 고친다. 사이트 검사의 `b-empty-heading`). 홈의 `popularProducts`(많이 팔린 상품)와 `newProducts`(새 상품) 자료를 그대로 쓴다.

```html
<partial description="베스트 - 구역 머리글과 상품 줄">
  <div data-ref="shop_best" data-if="{{popularProducts.data &amp;&amp; popularProducts.data.length > 0}}" class="py-10 g7-reveal-group">
    <div class="flex flex-wrap items-end justify-between gap-3 mb-8">
      <div>
        <p class="text-sm font-bold text-blue-600 dark:text-blue-400 mb-1 break-keep">$t:home.shop_section.best.kicker</p>
        <h2 class="text-3xl font-extrabold text-gray-900 dark:text-white break-keep">$t:home.shop_section.best.title</h2>
      </div>
      <a href="{{_global.shopBase}}/products?sort=sales" class="btn btn-outline">$t:home.shop_section.best.button</a>
    </div>
    <product-rail data-type="composite" class="mb-4" prevLabel="$t:common.prev" nextLabel="$t:common.next" roleDescription="$t:shop.product_rail.roledescription">
      <div data-each="product in {{popularProducts.data ?? []}}">
        <product-card data-type="composite" product="{{product}}" shopBase="{{_global.shopBase ?? '/shop'}}"/>
      </div>
    </product-rail>
  </div>
</partial>
```

- 홈(`layouts/home.g7.html`)에서 원본의 `partials/shop/list/_popular_products.g7.html`과 `_new_products.g7.html` include를 빼고 이 조각을 넣는다. 원본 조각 파일은 상품 목록 화면도 쓰므로 지우거나 고치지 않는다.
- 넣는 자리는 `home_shop_sections` 덩어리 안이다. 그 덩어리가 쇼핑몰 모듈과 `show_shop_sections` 설정을 본다.
- 그 덩어리는 원본에서 홈 맨 아래(게시판 요약 뒤, 인기검색어 앞)에 있다. 시안에서 상품 구역이 앞쪽이면 덩어리째 시안이 정한 자리로 옮긴다(시안 하네스의 쇼핑몰 기준 사례들은 분류 바로가기 바로 뒤, 또는 혜택 띠 한두 개 뒤에 베스트를 둔다). 조건(`data-if`)은 덩어리에 붙어 있으니 함께 옮긴다. 안 옮기면 새 홈 조각이 모두 상품 구역 위에 그려져, 쇼핑몰의 첫 화면에 상품이 맨 끝에 나온다. 7단계 대조에서 구역 순서를 시안과 맞춰 본다.
- 상품 카드(`product-card`)의 모양은 컴포넌트가 정한다. 색과 모서리는 2단계의 값으로 따라온다. 홈에서만 시안의 카드 모양으로 바꾸는 법은 아래 「홈에서 상품 카드의 모양을 바꾸기」에 있다.
- 상품 줄 대신 1위를 크게 두는 격자(1위가 2×2 네 칸, 나머지 한 칸씩, 4단)로 짜면, 칸이 빈틈없이 차는 개수는 4로 나눠 1이 남는 수(5·9·13)뿐이다. 원본 템플릿 설정의 상품 수(`home.product_count`)는 `step: 4`라 4의 배수만 받으므로 그대로 두면 마지막 줄 한 칸이 빈다. 테마의 `config/settings/defaults.json`에서 그 항목을 `step: 1`, 기본값 9로 바꾸고, 격자의 `data-each`는 `(popularProducts.data ?? []).slice(0, n - ((n + 3) % 4))`(n은 받은 개수)로 맞는 개수까지만 그린다. 운영자가 8을 골라도 5개로 빈칸 없이 그린다.

### 홈에서 상품 카드의 모양을 바꾸기

시안의 카드가 한국형 카드(정사각 사진, 작은 이름)와 다르면(세로 사진, 큰 이름, 글자로 된 담기 단추) 부품 파일을 고치지 않고 `main.css`에서 덮는다. 카드를 감싼 내 칸에 클래스를 하나 주고 그 아래의 이름표만 고른다. 다른 화면의 카드는 그대로 남는다.

| 이름표 | 자리 |
| --- | --- |
| `.g7-product-card` | 카드 전체(링크) |
| `.g7-product-card-media` | 사진 칸 |
| `.g7-product-card-body`, 그 안의 `h3` | 글 칸, 상품 이름 |
| `[data-card-actions]` | 사진 위에 얹은 단추 칸(사진과 같은 정사각이라, 사진 비율을 바꾸면 함께 바꾼다) |
| `[data-card-action='wishlist']`, `[data-card-action='cart']` | 찜, 담기 단추 |

```css
/* @layer 밖에 적는다 */
.shop-item .g7-product-card-media { aspect-ratio: 4 / 5; }
.shop-item .g7-product-card-body h3 { font-size: 1.0625rem; font-weight: 700; }
.shop-item [data-card-actions] { aspect-ratio: auto; align-items: flex-start; }
```

- **`@layer components` 안에 적지 않는다.** 카드 안쪽에는 유틸리티 클래스(`aspect-square`, `text-sm`)가 박혀 있고, 유틸리티 층은 앞 층을 늘 이긴다. 층 안의 규칙은 빌드도 되고 오류도 없이 무시된다. `check_theme`이 `layer-loses`로 알린다. 내가 만든 칸 자체의 모양(`.shop-item`)은 층 안에 두어도 된다.
- 담기 단추를 카드 밖에 따로 그리면(가격 옆의 글자 단추) 카드의 담기를 `display: none`으로 숨기고, 단추에 같은 처리기를 단다: `<action handler="<식별자>.quickAddToCart" product="{{product}}"/>`. 옵션이 있는 상품은 이 처리기가 고르는 창을 연다. 살 수 없는 상품에는 그리지 않는다(`data-if="{{product.sales_status === 'on_sale' &amp;&amp; product.options_count !== 0}}"`).
- 단추를 가격 줄 옆에 띄우면(`position: absolute`) 할인율이 붙은 긴 가격과 겹친다. 칸이 200px보다 좁은 폭(태블릿의 네 칸, 휴대폰의 두 칸)에서는 `position: static`으로 가격 아래에 둔다. 사이트 검사가 `b-text-cover`로 알리고, 홈은 320~1920px 사이의 여러 창 폭에서 잰다. 다만 지금 진열된 상품의 가격으로만 재므로, 할인 상품이 없는 사이트에서는 긴 가격(「30% 129,000원」)이 들어갈 자리를 눈으로 본다.
- 이름은 지금 진열된 것보다 길어질 수 있다(상품 이름은 100자, 글 제목은 기본 설정에서 200자까지 들어간다). 격자 칸은 `minmax(0, 1fr)`(Tailwind의 `grid-cols-*`는 이미 그렇다)로, flex 줄의 이름 칸은 `min-w-0`으로 줄어들게 한다. 이름은 줄을 바꾸거나 `line-clamp-2`·`truncate`로 줄이고, 날짜와 가격처럼 짧은 칸에는 `shrink-0 whitespace-nowrap`을 준다. 카드 높이를 고정하면 이름이 두 줄이 될 때 가격이 잘린다. 사이트 검사가 이름을 긴 글로 바꿔 보고 `b-long-text`로 알린다.
- 카드 자체를 `display: flex`로 바꿀 때(1위 카드의 사진을 남는 높이만큼 키우는 등)는 `align-items: stretch; justify-content: flex-start`를 함께 적는다. 카드는 링크 부품이라 가운데 정렬 클래스(`items-center justify-center`)를 이미 달고 있어, 그대로 두면 사진 칸의 폭이 0이 되어 사진이 사라진다.

### 시안에는 있고 사이트에는 없는 상품

시안의 세트, 선물, 한정 상품처럼 사이트에 등록되지 않은 상품을 소개하는 구역은 구역째 빼지 않되 살 수 있는 것처럼 보이게 하지 않는다.

- **가격, 할인율, 남은 수량, 별점, 후기 수는 옮기지 않는다.** 실제 판매가로 읽힌다. 용량, 구성, 만드는 법처럼 파는 조건이 아닌 설명만 남긴다. 그 설명도 시안의 예시이므로 조각 주석과 보고의 운영자 할 일에 「실제 값으로 바꾼다」를 적는다.
- **담기와 바로 구매 단추는 두지 않는다.** 「상품 보러 가기」로 바꾸고 상품 목록(`{{_global.shopBase}}/products`)으로 보낸다.
- 보고의 운영자 할 일에 「상품을 등록한 뒤 이 구역의 단추를 그 상품 주소로 잇는다」를 적는다.
- 같은 구역을 실제 상품으로 채울 수 있으면(인기 상품, 새 상품) 그쪽이 먼저다.

### 게시판 글을 새 구역 안에 그리기

쇼핑몰이 아닌 사이트(시공 사례, 포트폴리오, 소식)에서 시안의 사례·공지 구역을 실제 글로 그리는 모양이다(인테리어 테마에서 확인). 원본 홈에는 게시판 하나의 최근 글을 받는 자료가 없으므로 `layouts/home.g7.html`에 자료를 더한다. 게시판 슬러그는 사이트에 있는 것만 쓴다(게시판 모음 `/boards` 화면이나 `/api/modules/sirsoft-board/boards`로 확인).

```html
<!-- 시공 사례 — 갤러리 게시판(슬러그 gallery)의 최근 글. 홈의 사례 구역이 쓴다 -->
<data-source id="case_posts" type="api" endpoint="/api/modules/sirsoft-board/boards/gallery/posts?per_page=12" method="GET" :auto_fetch="true" auth_mode="optional" loading_strategy="progressive" if="{{_global.activeModules?.includes('sirsoft-board') ?? true}}">
  <fallback>
    <field name="data" :value="[]"/>
  </fallback>
  <error-handling>
    <on-code code="404">
      <suppress/>
    </on-code>
  </error-handling>
</data-source>
```

- 글 목록은 `case_posts?.data?.data`다. 글마다 `id`, `title`, `thumbnail`, `created_at_formatted`, `is_notice`가 있다. 사례·사진 구역은 공지 글을 빼고(`.filter((p) => !p.is_notice)`), 공지 구역은 그대로 쓴다.
- 글 주소는 `/board/<슬러그>/{{post.id}}`, 모두 보기는 `/board/<슬러그>`다. 조각의 뿌리에 `data-if`로 게시판 모듈과 글이 있는지(`… .length > 0`)를 함께 건다. 글이 없으면 구역째 그리지 않는다.
- 홈에 바로 쓸 수 있는 게시판 자료는 다음과 같다. 「없는 자료」라고 판단하기 전에 여기서 찾는다.

| 시안의 구역 | 주소(`/api/modules/sirsoft-board` 뒤) | 목록의 자리 |
| --- | --- | --- |
| 모든 게시판의 새 글 | `/boards/posts/recent?limit=20` | `x?.data` |
| 모든 게시판의 최근 댓글 | `/boards/new?view=comments&per_page=5` | `x?.data?.data`(글 주소는 `url`, 댓글은 `content_preview`) |
| 인기 글 | `/boards/popular?limit=5&period=week`(`month`는 한 달, `year`는 최근 1년) | `x?.data` |
| 게시판 하나의 글 | `/boards/<슬러그>/posts?per_page=12` | `x?.data?.data` |
| 로그인한 회원의 글·댓글·반응 수 | `/me/activity-stats`(`:auth_required="true"`) | `x?.data?.total_posts`, `total_comments`, `total_reactions` |

  레이아웃 속성 안에서는 `&`를 `&amp;`로 적는다. 모든 게시판을 모으는 목록에는 1:1 문의와 비밀글이 섞이므로 `.filter((p) => p.board_slug !== 'inquiry' && !p.is_secret)`로 뺀다(문의 게시판의 슬러그는 사이트마다 확인한다). 인기 글이 이번 주에 몇 건 안 되면 `month`나 `year`로 늘리고 머리글도 그 기간으로 적는다. `period=all`도 실제로는 최근 1년이니 「전체 기간」이라고 적지 않는다.
- 글 미리보기(`content_preview`)는 서버가 줄바꿈을 지워 「닫아요.하루에」처럼 문장이 붙는다. 사이트 검사가 `b-word-break`로 알린다. 문장 끝 글자를 문구 파일에 두고(`home.preview.end_da`는 「다.」, `end_yo`는 「요.」) 식에서 나눠 다시 잇는다: `{{(post.content_preview ?? '').split($t('home.preview.end_yo')).join($t('home.preview.end_yo') + ' ')}}`. 레이아웃에 한글을 바로 적으면 번역 시험이 실패한다.
- 시안의 게시판이 사이트에 없으면(나눔·교환 등) 그 구역은 이용 방법처럼 늘 맞는 안내로 바꾸고, 만들어야 할 게시판의 슬러그를 보고의 운영자 할 일에 적는다.
- 투표 결과, 「해결됨」 표시처럼 저장하는 기능이 없는 것은 숫자를 지어내지 않는다. 고르면 도움말이 바뀌는 식으로 바꾸거나 뺀다.
- 사진은 1절의 그림 자리처럼 `post.thumbnail`이 없을 때의 아이콘을 짝으로 둔다(`productThumbnailFallback`).
- 목록을 `<ul>`·`<li>`로 짤 때 `<li>`에는 제목 태그(`<h3>`)를 넣을 수 없다(`li`가 받는 것은 `span`·`a`·`img`·`icon`·`p`·`div`·`button`). 글 제목은 `<p>`나 `<div>`로 쓴다. 굽기가 `nesting_violation`으로 알린다.

### 홈에 로그인 폼 두기

폼을 새로 짜지 않고 로그인 화면의 조각(`partials/auth/_login_form.g7.html`)을 불러 쓴다. 2단계 인증과 비밀번호 변경까지 그 조각이 맡는다.

1. `layouts/auth/login.g7.html`의 `<action name="applyLoginResult">` 전체와, `<init>`에서 `twoFactor`·`passwordChange`를 비우는 `<set-state>` 한 줄을 `home.g7.html`에 옮긴다. 조각이 이 이름의 액션을 부르므로 없으면 로그인에 성공해도 화면이 그대로다.
2. 폼을 감싼 요소의 조건은 `data-if="{{_global.currentUser !== undefined &amp;&amp; !_global.currentUser?.uuid}}"`로 쓴다. 로그인 화면의 조건에 있는 `|| _local.isLoginAction`은 뺀다. 로그인 화면은 다른 화면으로 떠나지만 홈은 그대로 남아, 이 값이 참으로 남은 채 로그인한 뒤에도 폼이 보인다.
3. 회원에게는 같은 자리에 인사와 바로가기를 보인다(`data-if="{{!!_global.currentUser?.uuid}}"`). 회원 자료를 그리면 `applyLoginResult` 안, 마지막 `<navigate>` 앞에 그 자료를 다시 받는 `<refetch-data-source if="{{!response.two_factor_required &amp;&amp; !response.password_change_required}}" dataSourceId="…"/>`를 넣는다.
4. 홈에서 실제로 로그인해 폼이 회원 자리로 바뀌는지 본다. 2단계 인증이나 비밀번호 변경으로 끝나는 로그인은 조각 안에서 끝나고 `applyLoginResult`를 거치지 않으므로, 3의 회원 자료는 새로 고친 뒤에 나올 수 있다(그런 계정이 있으면 따로 본다).

### 가게 첫 화면을 따로 만들기

홈은 커뮤니티이고 가게의 첫 화면이 따로 있는 시안이면 `layouts/shop/index.g7.html`(`/shop/products`)을 둘로 나눈다. 조건 없이 들어오면 가게 첫 화면, 분류·검색·정렬·쪽을 고르면 원본 목록이다. 새 주소와 레이아웃은 만들지 않는다.

```html
<computed name="shopFront">{{!query?.category &amp;&amp; !query?.keyword &amp;&amp; !query?.sort &amp;&amp; !query?.exclude_sold_out &amp;&amp; !(Number(query?.page ?? 1) > 1)}}</computed>
```

- 히어로 자리(`shop_hero`)에는 `data-if="{{_computed.shopFront}}"`를 달아 목록에서는 배너를 그리지 않는다. 배너는 `"position": "shop_hero"`로 등록하고 위치 설정도 이 자리의 것을 바꾼다.
- 조각은 `layouts/partials/shop/front/`에 두고, 원본의 제목·분류 줄·목록은 `data-if="{{!_computed.shopFront}}"`로 감싼다. 첫 화면에도 `<h1 class="sr-only">`를 하나 둔다. 첫 화면만 쓰는 자료의 `<data-source>`에도 같은 조건을 `if`로 적는다(목록 화면에서 받지 않게).
- 「전체 상품」 링크는 `/products?sort=latest`처럼 조건을 하나 붙인다. 조건이 없으면 첫 화면으로 되돌아온다. 원본의 「전체」 단추도 같다.
- 머리의 「쇼핑」 판에 있는 「전체 상품」은 부품이 만드는 링크라 가게 첫 화면으로 간다. 보고에 적는다.
- 커뮤니티와 가게를 오가는 단추는 상단 안내 띠에 둔다(3절). 머리의 로고 옆에는 넣을 자리가 없다.
- `<computed>` 바로 앞에는 주석을 달 수 없다(굽기가 `comment_not_attachable`로 멈춘다). 설명은 다음에 오는 요소 앞에 적는다.

## 8. 서브 화면 본문 짜임(`apply_body.py`)

머리(`apply_header.py`)와 서브 비주얼만 바꾸면 본문은 기본 템플릿 그대로라 색만 다른 같은 사이트가 된다. `apply_body.py`는 서브 화면 본문을 한국 쇼핑몰·게시판의 관행대로 바꾼다. 테마마다 다르게 보이는 것은 2단계의 색과 모양(모서리) 값이 맡는다.

### 화면별로 바뀌는 것

바꾸는 방식은 세 가지다. **원본에서 다시 만듦**은 기본 템플릿의 파일에서 매번 새로 만들어 덮어쓴다. **통째로 복사**는 하네스 자산을 그대로 쓴다. **자리만 바꿈**은 테마의 지금 파일에서 정해 둔 글자만 바꾸므로 다른 곳을 고친 내용이 남는다. **CSS 구간**은 `main.css`의 `g7-harness:korean-body` 표식 구간(`assets/body/body.css`)이다. 앞의 두 방식과 CSS 구간은 손으로 고치지 않는다.

| 화면 | 바뀌는 것 | 방식 |
| --- | --- | --- |
| 상품 카드(목록·신상품·인기·최근 본·관련·찜·검색·홈 상품 줄) | 상자를 걷고 사진을 먼저. 브랜드, 두 줄 이름, 「할인율 + 판매가」(할인율은 테마의 포인트 색, 내림한 정수), 줄 그은 정가, 리뷰가 있을 때만 「★ 평균 · 리뷰 수」, 라벨. 찜·담기는 사진 오른쪽 아래. 할인율 0 일 때 가격 옆에 숫자 0 이 찍히던 원본 결함도 고친다. 사진 주소가 없는 상품은 깨진 그림의 대체 글 대신 그림 아이콘 자리(`data-product-photo-missing`)를 그린다 | 원본에서 다시 만듦(`ProductCard.tsx`, `--base` 기본값은 옆 폴더의 `sirsoft-basic`) |
| 게시판 일반형 목록 | 굵은 윗선의 표, 「전체 N건 · 쪽」 줄, 분류 탭(분류가 있는 게시판만), 목록 아래 가운데 검색 | 통째로 복사(`board-list.g7.html`) |
| 게시판 갤러리형 목록 | 일반형과 같은 머리·탭·건수·검색에 사진 격자. 글은 사진 아래(두 줄 제목, 「작성자 · 날짜 · 조회」). 휴대폰 두 칸, 태블릿 세 칸, 넓은 화면 네 칸 | 통째로 복사(일반형 자산의 표 자리에 `board-gallery-grid.g7.html`) |
| 게시판 카드형 목록 | 웹진형 줄. 줄마다 왼쪽 사진, 오른쪽 분류·제목·요약 두 줄(640px 이상)·「작성자 · 날짜 · 조회」 | 통째로 복사(일반형 자산의 표 자리에 `board-card-rows.g7.html`) |
| 글 보기(본문, 원글 인용, 댓글, 답글, 아래 목록) | 둥근 상자와 그림자를 굵은 윗선의 평면으로, 상자 안 여백을 줄임. 바깥 칸 폭을 목록과 같게(원본은 `max-w-4xl`) | 자리만 바꿈(`RESTYLES` 표) |
| 글쓰기 | 상자를 걷고 폼 위에 굵은 윗선. 768px 이상에서 「이름표는 왼쪽 회색 칸, 입력칸은 오른쪽」 줄, 단추는 가운데. 바깥 칸 폭을 목록과 같게 | 자리만 바꿈 + CSS 구간(필드 칸에 클래스가 없어 줄 모양은 CSS가 맡는다) |
| 상품 상세 | 탭 줄(상품 정보·리뷰·문의)을 폭 전체의 같은 칸으로, 위에 굵은 선, 지금 탭 굵게. 스크롤해도 머리 바로 아래에 붙는다. 1024px 미만은 탭 부품이 펼침 목록이라 붙는 높이만 맞춘다. 사진·구매 칸: 1024px 이상에서 사진 칸을 55%로 넓히고 제목·가격을 키운다. 정보 줄(옵션 값·브랜드·배송)의 이름표 폭을 하나로 맞추고 「배송 정보」 머리글은 화면 읽기 프로그램에만 남긴다. 구매 상자는 상자를 걷어 굵은 윗선 아래에 펼치고, 768px 이상에서 옵션을 「이름표 왼쪽, 선택 칸 오른쪽」 줄로, 총액은 크게, 두 단추는 높게(56px) 둔다. 휴대폰의 선택 시트는 같은 옵션 조각을 쓰지만 표식이 없어 그대로다 | 자리만 바꿈(탭 노드에 `data-ref="productDetailTabs"`, 두 칸 틀·사진 칸·정보 칸·구매 상자에 `data-product-detail`·`data-product-gallery`·`data-product-summary`·`data-product-info`·`data-purchase-card`) + CSS 구간 |
| 할인율 색(상품 상세·휴대폰 가격·장바구니·주문서) | 원본의 빨강을 테마의 세일 색(`text-sale-600`, 어두운 테마 `sale-400`)으로. 상품 카드와 같은 색이 된다. 세일 색은 테마가 2단계의 `@theme`에 `--color-sale-600`·`400`을 정하면 그 색이고, 정하지 않으면 `main.css` 표식 구간의 `@theme default`가 포인트 색(blue 단계)으로 채운다. 재고 부족·배송 불가 같은 오류 문구의 색은 그대로. 할인율 색은 다섯 곳 모두 도구가 맡는다: 테마가 그 자리의 클래스를 손으로 바꿔 두었어도 다시 돌리면 세일 색으로 맞춘다. 색을 바꾸려면 클래스가 아니라 `--color-sale-*` 값을 바꾼다 | 글자색만 바꿈(할인율 식이 글자 전부인 요소를 찾아 그 글자색 클래스만) |
| 상품 줄(`ProductRail.tsx`) | 제목이 없으면 빈 `<h2>`를 그리지 않고 넘김 단추만 오른쪽에 둔다(홈의 새 구역처럼 머리글을 바깥 조각이 가질 때). 제목이 있으면 원본 그대로. 넘기는 방식은 이 도구가 아니라 `tools/apply_rail.py`가 바꾼다(PC에서도 마우스로 끌림) | 자리만 바꿈 |
| 홈 본문의 좌우 여백(`layouts/home.g7.html`) | 원본은 공통 틀 본문 상자(`main_content`: `px-4`, 데스크톱 `max-w-7xl mx-auto px-8`) 안의 컨테이너에 좌우 여백(`px-4`, 태블릿 `px-6`, 데스크톱 `px-8`)을 한 번 더 둬서, 본문이 머리 로고보다 데스크톱 32px·태블릿 24px·휴대폰 16px 안쪽에서 시작했다(휴대폰 글 칸은 양쪽 합쳐 32px 좁았다). 컨테이너는 위아래 여백(`py-6`)만 두고, 두 여백을 더한 값이던 히어로 글 상자 값(`home_hero`의 `contentClass="px-8"`, `contentClassTablet="px-10"`, `contentClassDesktop="max-w-7xl mx-auto px-16"`)을 본문 상자 값 한 번(`contentClass="px-4"`, `contentClassDesktop="max-w-7xl mx-auto px-8"`, 쇼핑몰 메인의 `shop_hero`와 같은 값)으로 바꾼다. 그 위 설명 주석도 맞춘다. 테마가 홈 구역을 새로 짜도 이 자리는 원본 그대로 남는다. 다른 화면의 히어로 자리(`shop_hero` 등)는 원래 여백이 한 번이라 그대로 | 자리만 바꿈 |
| 글 속의 표(게시글·문서·상품 설명, `HtmlContent.tsx`) | 원본의 글 상자는 긴 주소가 넘치지 않게 아무 데서나 줄을 바꿔서, 휴대폰에서 「주차」·「190,000원」 같은 짧은 칸이 글자마다 끊긴다. 표 안에서는 낱말을 쪼개지 않고, 그래도 화면보다 넓은 표는 그 표만 상자 안에서 좌우로 민다. 띄어쓰기 없이 20자를 넘는 글(주소, 파일 이름)이 든 칸만 어디서나 끊는다. 저장된 글은 그대로다. 레이아웃에 직접 쓴 표는 이 처리를 거치지 않는다 | 자리만 바꿈 + `src/support/contentTables.ts`와 시험을 통째로 복사 + CSS 구간 |
| 사진 부품(`Img.tsx`) | 테마에 넣은 사진의 주소(`/api/templates/assets/<식별자>/images/…`)를 서버의 자산 주소 모드에 맞춘다. 확장자 없는 모드면 `?file=` 꼴로 바꾸고, 다른 주소와 썸네일은 그대로다(1절 「테마에 넣는 사진」) | 자리만 바꿈 |
| 장바구니·주문서·주문 완료 | 주문 단계(01 장바구니 › 02 주문서 작성 › 03 주문 완료, 지금 단계만 짙게·`aria-current`)와 굵은 선. 장바구니 상품 목록의 그림자를 걷음. 휴대폰 폭에서는 장바구니 한 줄을 감싸 내려 소계를 정보 아래 한 줄로 보냄(원본은 체크·사진·정보·소계가 한 줄이라 375px 에서 정보 칸이 94px 로 줄어 「무료 / 배송」처럼 낱말이 끊겼다). 장바구니·주문서의 배송 정책 줄(정책 이름 · / · 배송비)은 넘치면 다음 줄로 감쌈. 요약 상자는 원본 그대로(원본 시험이 넓은 화면과 휴대폰의 상자 모양이 같은지 잰다). 주문서 왼쪽 칸(주문 상품·할인·적립금·주문자·배송지·결제)은 구획 상자를 걷어 굵은 윗선으로 나누고, 768px 이상에서 입력칸을 「왼쪽 회색 이름표 칸(9rem), 오른쪽 입력칸」 줄로 펼친다. 나란히 놓인 이름·연락처도 한 줄씩 쌓고, 주소 줄 안의 상세 주소처럼 칸 안의 칸은 작은 이름표로 둔다. 휴대폰은 상자만 걷히고 이름표는 위에 쌓인다 | 자리만 바꿈(주문서 왼쪽 칸에 `data-checkout-form="korean"`) + CSS 구간 |
| 마이페이지(탭이 있는 열세 화면) | 위 서브 비주얼 띠에 회원 요약 줄(인사, 진행 중 주문·쿠폰·적립금·찜 숫자 — `apply_header.py`의 `SubPageHeader`가 그린다). 1024px 이상에서 「왼쪽 메뉴(제목과 세로 탭, 지금 메뉴는 왼쪽 선과 바탕), 오른쪽 본문」. 메뉴 열세 개를 쇼핑(주문내역·취소·반품·교환·적립금·쿠폰·찜·리뷰·상품 문의)·활동(게시판 활동·스크랩·활동기록)·회원 정보(내 정보·배송지·알림)로 묶고, 세로 메뉴에서만 묶음 이름을 작게 보인다(가로 탭 줄과 휴대폰 펼침 목록은 같은 순서로 이름 없이). 기능이 꺼져 탭이 모두 숨은 묶음은 이름도 없다. 시안의 마이페이지가 탭 대여섯 개여도 그누보드7은 화면이 열세 개라 메뉴를 줄이지 않고 이 세 묶음으로 둔다(7단계 대조에서 결함으로 보지 않는다). 탭 줄이 없는 상세 화면(주문 상세, 정보 수정 등)은 그대로 | CSS 구간(열여섯 레이아웃이 모두 「제목 → 탭 줄 `#mypageTabNavigation` → 본문」이라 파일을 고치지 않는다) + 탭 조각의 탭 목록을 통째로 바꿈(`_tab_navigation.g7.html`) + 탭 부품(`TabNavigation.tsx`)에 묶음 이름(`group`) |

| 마이페이지 주문내역 | 위의 단계 요약을 회색 원·빨간 배지 대신 흰 상자 안의 큰 숫자(「6 › 14 › 9 …」, 건수 0 은 흐리게)로. 목록은 주문 카드를 걷어 굵은 윗선 아래에 「주문일·주문번호 회색 띠(상태는 오른쪽) → 상품 줄 → 오른쪽 결제 금액·단추」 묶음으로 쌓고 주문 사이를 선으로 나눈다. 본문 바탕이 `gray-50`이라 요약 상자는 흰 바탕, 머리 띠는 `gray-100`이다 | 자리만 바꿈(목록 칸에 `data-order-list="korean"`) + CSS 구간(단계 칸에 원래 있는 `data-summary-count`를 숫자로 그린다) |
| 마이페이지 쿠폰 | 쿠폰 카드를 걷어 굵은 윗선 아래 줄로 쌓고 혜택(할인 금액)을 세일 색으로 크게. 휴대폰에서는 혜택을 이름 아래로 내린다(원본은 혜택 칸이 폭을 차지해 375px 에서 이름 칸이 110px 남짓으로 줄었다). 쿠폰 이름의 `break-all`을 낱말 단위 줄바꿈(`keep-all`, 긴 낱말만 `overflow-wrap: anywhere`)으로 바꾼다(원본은 「할 / 인」처럼 끊겼다) | CSS 구간만(목록·카드에 원본의 이름 `coupon_card_list`·`coupon_card_N`이 있다) |
| 마이페이지 검색 줄(스크랩, 게시판 활동의 글·댓글·반응·신고) | 휴대폰 폭에서 「검색 대상 선택 + 검색칸 + 검색 + 초기화」 한 줄을 감싸 내리고 검색칸을 맨 위 한 줄로(원본은 검색칸이 80px 남짓으로 줄어 안내 글이 「검색어 입」으로 잘렸다) | CSS 구간만(선택 칸의 원본 이름 `…_search_field_select`로 그 줄을 고른다) |
| 마이페이지 리뷰 | 리뷰 카드를 걷어 굵은 윗선 아래 줄로(주문내역·쿠폰과 같은 짜임). 판매자 답글은 회색 면에 왼쪽 세로선, 별은 한국형 상품 카드와 같은 색, 「삭제」는 회색 작은 단추(누르면 원본의 확인 창) | CSS 구간만(목록·카드·답글·삭제 단추에 원본 이름 `review_card_list`, `review_card_N`, `review_reply_N`, `review_delete_button_N`이 있다) |
| 마이페이지 상품 문의 | 문의 카드를 걷어 굵은 윗선 아래 줄로. 펼친 질문·답변 칸은 흰 면(카드를 걷으면 페이지 바탕과 안쪽 회색 상자가 같은 색이 된다) | 문의 목록 칸에 표식(`data-inquiry-list`) + CSS 구간 |
| 마이페이지 배송지 | 배송지 카드를 걷어 굵은 윗선 아래 줄로. 기본 배송지 표시와 수정·삭제 단추는 그대로 | CSS 구간만(카드에 원본 이름 `data-testid="address-card"`가 있고, 목록 칸은 카드를 품은 칸으로 고른다) |
| 마이페이지 알림 | 흰 둥근 상자를 걷어 굵은 윗선 아래 줄로, 머리 줄(안 읽은 수, 모두 읽음·삭제)은 회색 띠, 알림 사이에 선(원본은 알림마다 칸을 따로 만들어 선이 없다). 회색 띠 위에서 원본의 빨강(안 읽은 수)은 대비가 모자라 한 단계 짙게 | 알림 상자에 표식(`data-notification-list`) + CSS 구간 |
| 확장이 그리는 곳(쿠키 안내·마이페이지 개인정보 탭, 쇼핑몰의 현금영수증·통화 선택·배송지·적립금 카드·꼬리 사업자 정보, 주소 찾기, 마케팅 수신 동의) | 파랑(단추·링크)과 회색(바탕·선·글자)을 테마의 강조색·회색 단계로. 원본은 확장이 색을 자기 이름의 변수(`--gdpr-color-*`, `--ecommerce-color-*` 등)로 들고 있어 테마와 상관없이 기본 파랑·회색이었다. 포인트 색을 바꾸면 따라가고, 빨강 같은 뜻이 있는 색은 그대로 | CSS 구간 끝에 도구가 만든다(`html:root`에서 그 변수의 파랑·회색을 `--color-blue-*`·`--color-gray-*`에 잇는다). 이름 공간은 도구에 적힌 것에 설치본의 확장(`plugins/*/plugin.json`·`modules/*/module.json`의 `assets.css.namespace`)에서 찾은 것을 더한다. 사이트가 묶은 확장 CSS는 층 없는 `:root`로 테마 뒤에 불려 오므로 `:root`로는 진다. 확장이 변수 없이 색을 바로 적은 글자는 이 잇기가 닿지 않는다. 테마의 회색 바탕 위에서 대비가 모자랐던 것(개인정보 동의의 `.gdpr-text-muted`)은 도구가 회색 단계로 덮는다(`EXTENSION_LITERAL_TEXT`). 사이트 검사 `b-contrast`가 다른 것을 잡으면 그 표에 더한다 |

아직 기본 템플릿 그대로인 곳: 마이페이지의 주문내역·쿠폰 말고 다른 화면(적립금, 찜, 내 글 등)의 본문 안쪽. 적립금은 이 하네스를 시험한 사이트에서 기능이 꺼져 있어 화면을 보지 못했다.

### 함께 바뀌는 파일

- 번역 키: `board.list_total`, `board.list_page`(ko·en, 영어는 `_one` 단수형도), `shop.order_steps.label`. 테마에 이미 있는 키는 건드리지 않는다.
- `src/styles/safelist.txt`: 이 템플릿은 폭 분기(`<responsive>`) 클래스를 safelist 에 적기로 약속한다. 자산의 폭 분기 클래스 가운데 빠진 것을 표식 구간에 넣는다.
- 원본 시험 여섯 곳: 기본 구조로 자리를 찾던 줄을 새 자리로 바꾼다. 재는 내용은 그대로다.

| 시험 | 원본이 찾던 자리 | 바꾼 자리 |
| --- | --- | --- |
| `ProductCard.test.tsx` | 별 다섯 개 줄 | 리뷰가 있을 때만 보이는 별점, 내림한 할인율, 할인율 0 결함 |
| `board-list-search-field.test.tsx` | 검색을 오른쪽으로 미는 `ml-auto` | 아래 가운데 검색칸의 폭 분기 `w-64` |
| `listPriceDisplay.test.tsx` | 장바구니·주문서 할인율 칩의 빨강 `text-red`(예전 도구가 넣은 `text-blue-600`도) | 세일 색 `text-sale-600` |
| `mypage-tab-navigation.test.tsx` | 마이페이지 탭 열세 개의 원본 순서 | 묶음 순서(쇼핑 → 활동 → 회원 정보). 다른 시험의 순서 규칙 셋(취소는 주문 바로 뒤, 적립금은 주문과 찜 사이, 스크랩은 게시판 바로 뒤)은 그대로 지킨다 |
| `thumbnail-preset-layouts.test.tsx` | 카드형 썸네일 칸의 높이 `h-48` | 웹진형 사진 칸의 비율 `aspect-[4/3]` |
| `hero-extension-points.test.tsx` | 홈 컨테이너의 좌우 여백과 그 두 배인 `home_hero` 값 | 컨테이너는 `py-6`만, `home_hero`는 본문 상자 값(본문 상자 클래스에 그 값이 들어 있는지도 잰다). 이 파일의 다른 묶음(`Header.tsx` 문장)은 한 줄 머리 때문에 6절의 목록에 그대로 있다 |

### 돌린 뒤

1. 굽기 도구로 굽는다: `python tools/bake.py <테마>`. 도구가 바꾼 `.g7.html`을 저절로 찾아 굽고, 마지막 줄이 「실패 0개」여야 한다.
2. 빌드하고 반영한다(스킬 5단계).
3. 이름이 맞는 시험만 돌리지 말고 전체 시험(`npx vitest run`)을 한 번 돌려 6절의 목록과 맞춘다. 웹진형을 처음 넣을 때 `board`로 시작하는 시험만 돌려 썸네일 시험의 실패를 놓친 적이 있다.
4. `check_theme.py`의 `page-width`가 같은 구역 안에서 폭이 다른 화면을 잡는다. 오류면 도구를 다시 돌렸는지 본다.

도구는 몇 번 돌려도 결과가 같다(이미 바꾼 자리는 알아보고 넘어간다). 기본 템플릿이 달라져 바꿀 자리를 못 찾으면 아무 파일도 쓰지 않고 멈춘다. 그때는 그대로 보고하고 본문 짜임 없이 진행한다.

## 9. 한국형 꼬리(`apply_header.py`)

꼬리는 맨 위 문서 링크 한 줄, 사이트 이름과 회사 정보 줄, 저작권 줄이다. 배치는 도구가 맡고, 이름과 값은 아래처럼 바꾼다. 꼬리 상자의 좌우 여백도 도구가 머리 로고·본문 상자와 같은 선에 맞춘다(1024px 미만 16px, 그 위는 데스크톱 머리와 같은 32px. 원본 꼬리는 640~1023px 에서만 24px 이었다).

- **링크 이름:** 꼬리의 문서 링크 이름은 테마의 번역 파일 `lang/partial/<언어>/footer.json`에서 온다(`about` 회사소개, `faq`, `contact`, `terms`, `privacy`, `refund` 취소/반품/교환 정책). 쇼핑몰이 아닌 업종이면 이 값을 업종에 맞게 바꾼다(학원이면 `about`을 「학원 소개」, `refund`를 「환불 규정」). 링크가 가는 주소는 템플릿 설정 「문서」의 값이다. 쓰지 않는 문서는 그 주소를 비우면 링크가 사라진다(운영자가 관리 화면에서).
- **회사 정보 줄의 이름표:** 같은 파일의 `business.*`(`company_name` 상호, `ceo_name` 대표자, `address` 사업장 주소, `phone` 전화, `email` 전자우편, `business_number` 사업자등록번호)다. 업종에 맞게 바꿔도 된다(「전화」를 「상담 전화」로).
- **회사 정보의 값:** 운영자가 관리 화면의 템플릿 설정 「꼬리」에 넣는다(`corp_name`, `corp_ceo`, `corp_address`, `corp_number`, `cs_phone`, `cs_email`, `corp_reg_label`, `corp_reg_number`). 테마를 만들 때 지어낸 값을 넣지 않는다. 비어 있으면 그 줄을 그리지 않는다.
- **쇼핑몰이 그릴 때:** 쇼핑몰 모듈이 켜져 있고 쇼핑몰 설정 「기본정보」의 상호나 사업자등록번호가 채워져 있으면, 쇼핑몰이 사업자 정보를 꼬리 바로 아래에 그리고 위 칸은 쓰지 않는다. 어느 쪽인지는 관리 화면의 쇼핑몰 설정 「기본정보」를 보면 된다.
- **홈 조각에서 같은 값을 쓸 때:** 상담 구역에 고객센터 전화를 보이려면 `{{_global.templateSettings?.footer?.cs_phone}}`를 쓰고, 값이 있을 때만 그린다(`data-if="{{!!_global.templateSettings?.footer?.cs_phone}}"`). 주소(`corp_address`)는 언어별 값(`{"ko": "…", "en": "…"}`)이라 그대로 쓰면 글로 나오지 않는다. 꼬리와 원본 레이아웃이 다국어 설정을 읽는 것처럼 `$localized()`로 지금 언어의 글을 꺼낸다. 값이 없으면 빈 글이다.

```html
<p data-if="{{!!$localized(_global.templateSettings?.footer?.corp_address)}}" class="text-muted break-keep">{{$localized(_global.templateSettings?.footer?.corp_address)}}</p>
```

- **맨 아래 줄의 펼침 목록:** 주문조회·통화 선택·언어 선택은 한 줄 머리를 만들 때 머리에서 꼬리 맨 아래 줄로 옮긴 것이다. 꼬리는 페이지 끝이라 펼침 목록은 위로 열려야 한다. 언어 선택은 `placement="up"`으로, 통화 선택(쇼핑몰 모듈이 그리는 머리용 목록, 단추 바로 아래로 열림)은 도구가 넣는 CSS(`#header_currency_slot_footer` 안의 `ecommerce:top-full` 목록을 단추 위로)로 위로 연다. 1024px 미만에서는 통화가 흐름 안의 접이식 칸이라 해당하지 않는다. 꼬리에 펼침 단추를 새로 더하면 위로 열리게 하고, 사이트 검사의 `b-popup-offscreen`으로 확인한다. 맨 아래 줄 단추의 글자는 꼬리의 글자색을 따른다(도구가 넣는 CSS). 펼친 목록 안의 글자와 바탕은 따르지 않으므로, 꼬리를 짙게 하면 아래 「짙은 꼬리」대로 한다.
- **짙은 꼬리:** 시안의 꼬리가 짙은 바탕이면 `assets/one-row-header/dark-footer.css`를 `src/styles/main.css`의 표식 구간 밖에 옮겨 적고, 위의 두 묶음에 있는 `--foot-*` 값만 시안의 색으로 바꾼다(`:root`의 아홉 개와, 어두운 화면의 꼬리 바탕인 `html.dark`의 `--foot-bg`). 손으로 옮긴 것이라 도구의 `--update`가 고치지 않는다. 꼬리의 바탕색만 바꾸지 않는다. 링크와 가름선은 회색 단계를, 통화 선택과 쇼핑몰의 사업자 정보는 모듈의 색 변수(`--ecommerce-color-*`)를, 통화 목록의 판은 직접 적힌 흰색을 써서, 바탕만 바꾸면 군데군데 묻힌다. 빌드한 뒤 사이트 검사의 `b-contrast`(닫힌 꼬리)와 `b-popup-contrast`(통화·언어 목록을 펼친 글자, 밝은·어두운 화면 모두)로 확인한다.
- **업종 등록번호:** 학원등록번호, 요양기관번호처럼 업종에만 있는 번호는 「등록번호 이름」(`corp_reg_label`, 예: 학원등록번호)과 「등록번호」(`corp_reg_number`) 한 쌍으로 넣는다. 둘 다 있어야 회사 정보 줄 끝에 「학원등록번호: 제0000호」로 나온다. 한 쌍뿐이라 둘째 번호(교습과목 등)는 넣을 칸이 없다. 7단계 대조표에 「옮기지 않음(칸 없음)」으로 적는다.

## 10. 캡처하기 전에 개인정보 가리기

주문서와 마이페이지를 캡처하기 전에 페이지에서 한 번 돌린다. 입력칸의 값은 자리만 남기고 투명하게, 글로 나온 메일과 전화번호는 `•••`로 바뀐다. 화면에서만 바뀌고 저장된 값은 그대로다.

```js
() => {
  const style = document.createElement('style');
  style.textContent = 'input, textarea { -webkit-text-fill-color: transparent !important; }';
  document.head.append(style);
  const secret = /[\w.+-]+@[\w-]+\.[\w.-]+|\b0\d{1,2}[- ]?\d{3,4}[- ]?\d{4}\b/g;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) walker.currentNode.nodeValue = walker.currentNode.nodeValue.replace(secret, '•••');
}
```

글로 나온 이름과 주소는 이 스크립트가 알아보지 못한다. 그런 칸이 보이면 그 칸을 빼고 찍는다. 입력칸 값의 대비나 잘림을 볼 때는 가리기 전에 재고, 그 화면은 저장하지 않는다.

## 11. 창 열기, 목록 거르기, 계산하기, 폼으로 넘기기, 글자 크기 단추

시안에 눌러서 뜨는 창, 매장이나 부서를 찾는 칸, 값을 넣으면 금액이 나오는 계산기가 있으면 이 절대로 만든다. 창, 거르기, 계산은 스크립트 없이 상태(`_local`, `_global`)와 `<computed>`로 끝난다. 모든 화면에 남는 글자 크기와 초점 옮기기만 작은 핸들러를 쓴다.

### 창(모달)

창은 홈 파일의 `<data-sources>`·`<computed>` 옆에 `<modal src="partials/home/_modal_<업종>_dish.g7.html"/>`로 한 번만 적고, 조각 안의 `data-ref`를 단추가 연다. 여러 항목이 창 하나를 함께 쓰면 무엇을 눌렀는지 먼저 `_global`에 적고 연다. 창은 홈 본문의 바깥에 그려져 `_local`을 읽지 못한다.

```html
<button type="button" class="…">
  <on type="click">
    <sequence>
      <set-state target="global" dish="noodle"/>
      <open-modal target="dish_modal"/>
    </sequence>
  </on>
  $t:home.<업종>.more
</button>
```

```html
<partial description="메뉴 정보 창">
  <modal data-type="composite" data-ref="dish_modal" title="{{$t('home.<업종>.dish.' + (_global.dish ?? 'basic') + '.name')}}" width="480px">
    <p>{{$t('home.<업종>.dish.' + (_global.dish ?? 'basic') + '.desc')}}</p>
  </modal>
</partial>
```

- 창 안의 링크가 같은 화면의 다른 구역으로 가면 `<on type="click"><close-modal/></on>`을 단다. 없으면 창이 구역을 가린 채 남는다.
- Esc로 닫히는 것과, 닫은 뒤 초점이 누른 단추로 돌아오는 것을 브라우저에서 확인한다.

### 거르는 목록

- 자료가 길고 상품·게시판이 아니면 `public/data/<이름>.json`에 두고 `<data-source … endpoint="/api/templates/assets/<식별자>/data/<이름>.json" method="GET" :auto_fetch="true" loading_strategy="progressive">`로 읽는다. 파일은 `{"data": { "stores": [ … ] }}`처럼 `data`로 감싸고, 식에서는 `stores_data?.data`(데이터 소스 `id`가 `stores_data`일 때)로 쓴다. 운영자가 고칠 파일이므로 보고에 적는다.
- `public/`의 파일은 운영 서버에서 브라우저가 1년 동안 갖고 있다. 주소가 같으면 자료를 고쳐도 다녀간 사람에게는 옛 값이 보인다. 값이 바뀌는 자료(요금, 예약, 매장)는 주소 끝에 `?v={{Math.floor(Date.now() / 60000)}}`를 붙여 1분마다 새로 받게 하고, 거의 바뀌지 않는 자료는 `?v=1`을 붙인 뒤 고칠 때마다 수를 올린다.
- 고른 조건은 `_local`의 묶음 하나에 두고, `<computed>` 하나가 지금 조건(`q`)과 거른 결과를 함께 낸다. 처음에는 `_local`이 비어 있으므로 기본값을 여기서 채운다.

```html
<computed name="finder">{{((data, picked, place) =&gt; { const q = picked ?? { word: place, open: false, limit: 6 }; const found = (data?.stores ?? []).filter((s) =&gt; (!q.word || (s.name + s.address).includes(q.word)) &amp;&amp; (!q.open || s.isOpen)); return { q: q, total: found.length, shown: found.slice(0, q.limit) }; })(stores_data?.data, _local.finder, query?.place ?? '')}}</computed>
```

- 칸마다 `change`에서 그 묶음을 새로 만든다: `<set-state target="local" finder="{{({ ..._computed.finder.q, word: $event.target.value, limit: 6 })}}"/>`. 체크 상자는 `$event.target.checked`를 넣는다. 조건을 바꾸면 더 보기의 개수(`limit`)를 처음으로 되돌린다.
- 상태에 묶인 입력칸, 선택 목록, 체크 상자에는 `:autoBinding="false"`를 단다. 없으면 `name`과 같은 이름의 상태에 저절로 저장되어 두 값이 어긋난다.
- 결과가 없을 때의 안내와 「조건 지우기」를 함께 만든다. 결과 수는 `aria-live="polite"`인 자리에 둔다.
- 검색 로봇에게 주는 화면은 서버의 간단한 계산기가 그린다. 이 계산기는 위 보기처럼 그 자리에서 부르는 함수(`((…) => { … })(…)`)를 읽지 못해 `_computed.finder`가 비고, 목록이 통째로 빠진다(매장 60곳을 이 방법으로 그린 테마의 로봇 화면에 매장이 하나도 없었다). 두 가지를 함께 한다. 그 테마에서 이렇게 하니 60곳이 모두 나왔다.
  1. `home.g7.html`의 `<seo>` 안 `<data-sources>`에 `<item>stores_data</item>`을 더한다. 여기 없는 자료는 로봇 화면에서 받지 않는다.
  2. 목록은 거른 결과가 없을 때 원래 자료를 쓰게 한다: `data-each="store in {{_computed.finder?.shown ?? stores_data?.data?.stores ?? []}}"`.
- 로봇 화면의 식에서 `Math.min(...배열)`, `split(',')[0]`처럼 함수 결과에 바로 붙인 `[0]`, 괄호로 묶은 식의 `.length`도 빈 값이 된다. `map`, `filter`, `find`, `sort((a, b) => a - b)`, `reduce`, `slice`는 읽는다. 최솟값은 `reduce`로 구한다. 반영한 뒤 `curl -A "Mozilla/5.0 (compatible; Googlebot/2.1)" <사이트 주소>`로 이름과 금액이 들어 있는지 본다.
- 다른 구역이나 메뉴에서 조건을 걸고 들어오게 하려면 주소의 쿼리(`/?place=…#stores`)를 `query?.place`로 읽어 처음 값으로 쓴다.

### 계산하기

```html
<computed name="calc">{{((guests, spend) =&gt; { if (!(guests &gt; 0 &amp;&amp; spend &gt; 0)) { return null; } return { sales: Math.round(guests * spend * 26 / 10000).toLocaleString('ko-KR') }; })(Number(_local.guests), Number(_local.spend))}}</computed>
```

- 값이 모자라거나 0 이하이면 `null`을 내고, 화면은 `data-if="{{!!_computed.calc}}"`로 결과를, `data-if="{{!_computed.calc}}"`로 「값을 넣으면 나와요」를 그린다. 0원이나 `NaN`이 보이면 안 된다.
- 값을 넣고, 하나를 지우고, 음수를 넣어 본다. 금액 하나는 손으로 계산해 맞춰 본다.
- 달력에서 날짜를 고르고 방마다 총액을 내는 것처럼 계산이 여러 구역에 걸치면 식 하나로 버티지 않는다. 계산은 화면을 모르는 순수 함수로 `src/support/<이름>/`에 두고 단위 시험을 붙이고, 그리는 일은 새 React 컴포넌트가 맡는다. 등록할 파일은 `references/g7-template.md` 5절에 있다. 금액은 화면과 따로 짠 계산으로 수십 건을 견준다.
- 예상 수익처럼 약속으로 읽힐 숫자는 계산에 쓴 가정(영업일, 비율)을 결과 옆에 적는다.

### 적은 내용을 다른 화면의 폼으로 넘기기

홈에서 고른 것(방, 날짜, 총액)을 문의 글쓰기에 미리 채울 때 쓴다. 원본의 글쓰기 화면을 그대로 두고 값만 넣으려 하면 채운 글이 지워진다.

1. 홈의 단추가 내용을 `sessionStorage`에 담고 `/board/<게시판>/write?from=<이름>`으로 옮긴다. 쿠키 동의 플러그인(`sirsoft-gdpr`)이 켜져 있으면, 동의하지 않은 방문자의 저장은 누른 뒤 0.5초 안에만 되고 화면을 새로 불러오면 지워진다. 그래서 누른 자리에서 바로 담고, 화면은 새로고침 없이 옮긴다.
2. `layouts/board/form.g7.html`의 `form_data`에서 `initLocal="form"`을 뗀다. 남겨 두면 화면이 붙은 뒤 받은 값으로 폼을 한 번 더 덮는다. 폼은 바로 아래 `<success>`의 `set-state`가 넣는다.
3. 그 `set-state` 다음에 `<action handler="<식별자>.<핸들러>" form="{{response.data.data}}"/>`를 두고, 돌려받은 값을 `{{$prev.form}}`으로 넣는다. `<success>` 안의 식은 `response`만 안다. 주소와 회원 여부는 핸들러가 본다. 글 편집기 플러그인이 켜져 있으면 줄바꿈이 사라지므로 본문을 HTML로 넣는다.
4. 핸들러는 주소가 `/write`로 끝나고 `from`이 맞을 때만 채운다. 그냥 연 글쓰기와 수정 화면이 그대로인지 본다. 등록이 끝나면 담아 둔 값을 지운다.

### 모든 화면의 글자 크기 단추

공공기관이나 병원 시안의 「글자 크기」 단추는 홈 조각만으로 끝나지 않는다. 다른 화면으로 옮겨도 남아야 하므로 작은 핸들러 하나를 더한다.

1. `src/support/textSize.ts`: 고른 크기를 `<html data-text-size>`에 적고, 이 브라우저의 `localStorage`에 저장하고 읽는다. 저장소가 막힌 브라우저에서도 멈추지 않게 읽기와 쓰기를 `try`로 감싼다.
2. `src/index.ts`: 등장 연출을 시작하는 줄 옆에서 `applyTextSize(readTextSize())`를 부른다. 화면이 그려지기 전에 적용되어 크기가 바뀌는 순간이 보이지 않는다.
3. `src/handlers/index.ts`: `<식별자>.setTextSize`와, 단추의 눌림 상태를 되살리는 `<식별자>.initTextSize`를 등록한다. 뒤의 것은 `_user_base.g7.html`의 `<init>`에서 `initTheme` 다음에 부른다.
4. `main.css`: `html[data-text-size="l"] { font-size: 115%; }`처럼 뿌리 글자 크기를 바꾼다. 원본의 글자와 간격은 대부분 `rem`이라 함께 커진다. 머리는 함께 커지면 한 줄에 들어가지 않으므로 `.g7-site-header`의 `--spacing`과 `--text-*`를 px로 다시 적어 덜 키운다.
5. 단추는 상단 띠(3절)에 두고 `aria-pressed="{{_global.<이름> === 'l'}}"`로 고른 크기를 알린다.

- 조각에 적은 `<action handler="…" target="l"/>`의 값은 핸들러에 `action.params.target`으로 들어온다. `action.target`으로 읽으면 단위 시험은 그 모양대로 통과해도 화면에서는 아무 일도 일어나지 않는다. 브라우저에서 눌러 본다.
- 가장 큰 크기로 놓고 로그인, 게시판, 문서, 검색 화면을 휴대폰 폭에서 열어 가로로 넘치지 않는지 본다.

### 누른 단추가 사라질 때의 초점

안내 띠를 닫으면 누른 단추가 함께 사라져 키보드 초점을 잃는다. 이어받을 단추(닫으면 「다시 보기」, 열면 「닫기」)로 옮긴다. 정해 둔 시간(예: 60ms) 뒤에 옮기면 그때까지 단추가 그려지지 않은 브라우저에서 초점이 사라진다. 단추가 나타날 때까지 기다렸다가 옮긴다. 아래 함수를 `src/handlers/`의 파일 하나에 두고, 상태를 바꾼 뒤 이것을 부르는 핸들러(`<식별자>.toggleAlert`)를 글자 크기와 같은 방법으로 등록해 두 단추의 `click`에서 부른다.

```ts
const FOCUS_TRIES = 60;

function focusWhenReady(id: string, tries = FOCUS_TRIES): void {
  const element = document.getElementById(id);
  element?.focus();
  if (element && document.activeElement === element) return;
  if (tries > 0) requestAnimationFrame(() => focusWhenReady(id, tries - 1));
}
```

닫고 열기를 서너 번 되풀이하며 `document.activeElement`가 매번 이어받은 단추인지 확인한다.

## 12. 서브 화면 띠의 색

띠(`.g7-sub-header`)의 기본 바탕은 밝은 테마 `blue-50`, 어두운 테마 `gray-900`이다. 다른 색은 `main.css`의 표식 구간 밖, `@layer` 밖에 적는다. 이 자리의 규칙은 어두운 테마의 유틸리티 클래스까지 이기므로 두 테마의 값을 따로 적는다.

```css
.g7-sub-header { background-color: var(--color-blue-800); }
.g7-sub-header:is(.dark *) { background-color: var(--color-gray-800); }
/* 짙은 띠일 때만 — 이동 경로, 제목, 소개, 탭의 글자 */
.g7-sub-header :is([data-testid="sub-page-crumbs"], [data-testid="sub-page-crumbs"] span, [data-testid="sub-page-title"], [data-testid="sub-page-title"] + p, [data-testid="sub-page-tab"]) { color: #ffffff; }
.g7-sub-header [data-testid="sub-page-tab"][aria-current="page"] { border-color: currentColor; font-weight: 700; }
```

글자 선택자를 `p`나 `a`로 넓히지 않는다. 마이페이지의 회원 요약 상자는 밝은 바탕이라 그 안의 글까지 밝아지면 묻힌다.
