/**
 * 머리 메뉴의 자료 모양 — 템플릿 설정 `header.menu` 를 「한 줄 메뉴 + 메가 메뉴」가 그릴 수 있는 목록으로 바꾼다.
 *
 * 상위 항목(MenuEntry) 하나는 머리 한 줄의 낱말 하나이고, 그 `children` 이 메가 메뉴의 한 단이다.
 * 자동 항목은 여기서 링크로 풀린다: 「쇼핑」은 전체 상품·1단계 분류·리뷰를, 「게시판」은 게시판 전체를 하위로 가진다.
 * 화면을 그리지 않는 순수 함수라 브라우저 없이 시험한다.
 */

/** 머리 메뉴 항목 — 템플릿 설정 `header.menu`. 레이아웃 계산값 `siteMenu` 가 보이기 조건·꺼진 항목을 이미 걸러서 넘긴다 */
export interface HeaderMenuItem {
  id?: string;
  /** `link` 면 운영자가 적은 주소, 그 밖(`home`·`new`·`popular`·`shop`·`coupons`·`boards`)은 자동 항목 */
  kind: string;
  /** 이름 — 언어별 맵(`{ko, en}`) 또는 문자열. 자동 항목은 비우면 기본 이름 */
  label?: string | Record<string, string>;
  /** 사이트 안 경로(`/…`) 또는 http(s) 주소 — 서버가 검증한 값 */
  url?: string;
  /** 새 창으로 열기 */
  new_tab?: boolean;
  /** 하위 메뉴 (1단) */
  children?: HeaderMenuItem[];
}

/** 메뉴 값이 없을 때(편집기 미리보기 등) — 템플릿 설정 기본값과 같은 순서 */
export const DEFAULT_HEADER_MENU: HeaderMenuItem[] = [
  { id: 'home', kind: 'home' },
  { id: 'popular', kind: 'popular' },
  { id: 'shop', kind: 'shop' },
  { id: 'boards', kind: 'boards' },
];

export interface MenuBoard {
  id: number;
  name: string;
  slug: string;
  icon?: string;
}

/** 링크 하나 — 한 줄 메뉴의 낱말이거나 메가 메뉴 안의 줄 */
export interface MenuLeaf {
  key: string;
  label: string;
  /** 빈 문자열이면 눌러도 가지 않는 묶음 이름 */
  href: string;
  newTab: boolean;
  /** 사이트 안 경로인가 — 아니면 일반 링크로 연다 */
  internal: boolean;
  /** 현재 화면 판정에 쓰는 경로 머리들. 비면 `href` 로 판정한다 */
  activePrefixes: string[];
  /** 주소가 정확히 같을 때만 현재 화면으로 본다(홈) */
  exact: boolean;
  icon?: string;
  testId: string;
}

/** 한 줄 메뉴의 상위 항목 — `children` 이 있으면 메가 메뉴의 한 단을 가진다 */
export interface MenuEntry extends MenuLeaf {
  children: MenuLeaf[];
}

/** 쇼핑몰 1단계 분류 — 레이아웃이 분류 응답의 id·이름(현재 언어)만 골라 넘긴다 */
export interface MenuCategory {
  id: number | string;
  name: string;
}

export interface MenuContext {
  locale: string;
  boards: MenuBoard[];
  /** 「쇼핑」 단에 전체 상품과 리뷰 사이로 펼칠 분류. 없으면 전체 상품과 리뷰만 */
  categories?: MenuCategory[];
  boardEnabled: boolean;
  shopEnabled: boolean;
  /** 쇼핑몰 기본 경로 (예: "/shop", "/") */
  shopBase: string;
  t: (key: string) => string;
}

/**
 * 언어별 이름에서 현재 언어 값을 고른다 — 비었으면 다른 언어의 첫 값.
 *
 * @param label 이름
 * @param locale 현재 언어
 * @returns 표시할 이름
 */
export const pickLocalizedLabel = (label: HeaderMenuItem['label'], locale: string): string => {
  if (typeof label === 'string') {
    return label;
  }

  if (!label || typeof label !== 'object') {
    return '';
  }

  return label[locale] || Object.values(label).find((value) => typeof value === 'string' && value !== '') || '';
};

const isInternalPath = (url: string): boolean => url.startsWith('/') && !url.startsWith('//');

const leaf = (key: string, label: string, href: string, testId: string, extra: Partial<MenuLeaf> = {}): MenuLeaf => ({
  key,
  label,
  href,
  newTab: false,
  internal: isInternalPath(href),
  activePrefixes: [],
  exact: false,
  testId,
  ...extra,
});

const shopPath = (ctx: MenuContext, tail: string): string => `${ctx.shopBase === '/' ? '' : ctx.shopBase}/${tail}`;

const productsLeaf = (key: string, label: string, ctx: MenuContext): MenuLeaf =>
  leaf(key, label, shopPath(ctx, 'products'), 'nav-shop', {
    activePrefixes: ['products', 'cart', 'checkout', 'category'].map((tail) => shopPath(ctx, tail)),
  });

const reviewsLeaf = (key: string, ctx: MenuContext): MenuLeaf =>
  leaf(key, ctx.t('nav.reviews'), shopPath(ctx, 'reviews'), 'nav-reviews');

// 분류 링크는 주소에 분류 번호가 붙어 경로만으로는 현재 화면이 되지 않는다(상품 목록에서는 「전체 상품」이 현재다)
const categoryLeaves = (key: string, ctx: MenuContext): MenuLeaf[] =>
  (ctx.categories ?? [])
    .filter((category) => String(category?.name ?? '').trim() !== '')
    .map((category) =>
      leaf(`${key}-category-${category.id}`, category.name, `${shopPath(ctx, 'products')}?category=${encodeURIComponent(String(category.id))}`, 'nav-shop-category'),
    );

const boardLeaves = (key: string, ctx: MenuContext): MenuLeaf[] =>
  ctx.boardEnabled
    ? ctx.boards.map((board) => leaf(`${key}-${board.id}`, board.name, `/board/${board.slug}`, 'nav-board', { icon: board.icon }))
    : [];

/**
 * 항목 하나를 링크 목록으로 푼다 — 메가 메뉴의 한 단 안에서 쓴다. 꺼진 모듈의 자동 항목과 주소 없는 링크는 빠진다.
 */
const toLeaves = (item: HeaderMenuItem, key: string, ctx: MenuContext): MenuLeaf[] => {
  const named = (fallbackKey: string) => pickLocalizedLabel(item.label, ctx.locale) || ctx.t(fallbackKey);

  switch (item.kind) {
    case 'link': {
      const url = String(item.url ?? '');

      return url ? [leaf(key, pickLocalizedLabel(item.label, ctx.locale), url, 'nav-menu-link', { newTab: item.new_tab === true })] : [];
    }
    case 'home':
      return [leaf(key, named('nav.home'), '/', 'nav-home', { exact: true })];
    case 'new':
      return ctx.boardEnabled ? [leaf(key, named('nav.new'), '/boards/new', 'nav-new')] : [];
    case 'popular':
      return ctx.boardEnabled ? [leaf(key, named('nav.popular'), '/boards/popular', 'nav-popular')] : [];
    case 'coupons':
      return ctx.shopEnabled ? [leaf(key, named('nav.coupons'), shopPath(ctx, 'coupons'), 'nav-coupons')] : [];
    case 'shop':
      return ctx.shopEnabled ? [productsLeaf(key, named('nav.shop'), ctx), reviewsLeaf(`${key}-reviews`, ctx)] : [];
    case 'boards':
      return boardLeaves(key, ctx);
    default:
      return [];
  }
};

/**
 * 상위 항목 하나를 만든다 — 「쇼핑」과 「게시판」은 하위를 스스로 가지고, 하위를 가진 운영자 링크는 그 하위를 푼다.
 */
const toEntry = (item: HeaderMenuItem, key: string, ctx: MenuContext): MenuEntry | null => {
  const children = (item.children ?? []).filter(Boolean);

  if (item.kind === 'shop') {
    if (!ctx.shopEnabled) return null;
    const label = pickLocalizedLabel(item.label, ctx.locale) || ctx.t('nav.shop');

    return {
      ...productsLeaf(key, label, ctx),
      children: [productsLeaf(`${key}-products`, ctx.t('shop.all_products'), ctx), ...categoryLeaves(key, ctx), reviewsLeaf(`${key}-reviews`, ctx)],
    };
  }

  if (item.kind === 'boards') {
    if (!ctx.boardEnabled) return null;
    const label = pickLocalizedLabel(item.label, ctx.locale) || ctx.t('nav.boards');

    // 새글·인기글(/boards/…)은 제 항목이 따로 있어, 게시판 묶음은 게시판 글 화면(/board/…)에서만 현재로 본다
    return { ...leaf(key, label, '/boards', 'nav-boards', { activePrefixes: ['/board'] }), children: boardLeaves(key, ctx) };
  }

  if (item.kind === 'link' && children.length > 0) {
    const url = String(item.url ?? '');
    const kids = children.flatMap((child, index) => toLeaves(child, child.id ?? `${key}-${index}`, ctx));

    return { ...leaf(key, pickLocalizedLabel(item.label, ctx.locale), url, 'nav-menu-parent', { newTab: item.new_tab === true }), children: kids };
  }

  const [single] = toLeaves(item, key, ctx);

  return single ? { ...single, children: [] } : null;
};

/**
 * 템플릿 설정의 메뉴를 한 줄 메뉴의 상위 항목 목록으로 바꾼다.
 *
 * @param menu 템플릿 설정 `header.menu` (없으면 기본 메뉴)
 * @param ctx 언어, 게시판 목록, 모듈 상태
 * @returns 상위 항목 목록 — 그릴 것이 없는 항목은 빠진다
 */
export const buildHeaderMenu = (menu: HeaderMenuItem[] | null | undefined, ctx: MenuContext): MenuEntry[] =>
  (Array.isArray(menu) ? menu : DEFAULT_HEADER_MENU)
    .map((item, index) => toEntry(item, item.id ?? `menu-${index}`, ctx))
    .filter((entry): entry is MenuEntry => entry !== null && entry.label !== '');

/**
 * 링크가 지금 화면을 가리키는가.
 *
 * @param item 링크
 * @param currentPath 현재 경로
 */
export const isLeafActive = (item: MenuLeaf, currentPath: string): boolean => {
  if (!item.internal) return false;
  if (item.exact) return currentPath === item.href;
  const prefixes = item.activePrefixes.length > 0 ? item.activePrefixes : [item.href];

  return prefixes.some((prefix) => currentPath === prefix || currentPath.startsWith(`${prefix}/`));
};

/**
 * 상위 항목이 지금 화면을 품는가 — 자기 주소이거나 하위 가운데 하나가 현재 화면이면 참.
 */
export const isEntryActive = (entry: MenuEntry, currentPath: string): boolean =>
  isLeafActive(entry, currentPath) || entry.children.some((child) => isLeafActive(child, currentPath));
