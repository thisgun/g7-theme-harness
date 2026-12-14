import { describe, expect, it } from 'vitest';

import { buildHeaderMenu, isEntryActive, isLeafActive, type MenuContext } from '../headerMenuModel';

const ctx = (overrides: Partial<MenuContext> = {}): MenuContext => ({
  locale: 'ko',
  boards: [
    { id: 1, name: '공지사항', slug: 'notice' },
    { id: 2, name: '치료 후기', slug: 'review' },
  ],
  boardEnabled: true,
  shopEnabled: true,
  shopBase: '/shop',
  t: (key) => key,
  ...overrides,
});

describe('buildHeaderMenu', () => {
  it('메뉴 값이 없으면 기본 메뉴(홈·인기글·쇼핑·게시판)를 만든다', () => {
    const entries = buildHeaderMenu(null, ctx());

    expect(entries.map((entry) => entry.testId)).toEqual(['nav-home', 'nav-popular', 'nav-shop', 'nav-boards']);
  });

  it('게시판 항목은 한 낱말이 되고 게시판 전체를 하위로 가진다', () => {
    const [boards] = buildHeaderMenu([{ id: 'boards', kind: 'boards', label: { ko: '병원 소식' } }], ctx());

    expect(boards.label).toBe('병원 소식');
    expect(boards.children.map((child) => child.href)).toEqual(['/board/notice', '/board/review']);
  });

  it('쇼핑 항목은 상품과 리뷰를 하위로 가진다', () => {
    const [shop] = buildHeaderMenu([{ kind: 'shop' }], ctx());

    expect(shop.href).toBe('/shop/products');
    expect(shop.children.map((child) => child.href)).toEqual(['/shop/products', '/shop/reviews']);
  });

  it('쇼핑몰 분류가 있으면 전체 상품과 리뷰 사이에 1단계 분류를 차례대로 펼친다', () => {
    const categories = [
      { id: 3, name: '주방' },
      { id: 7, name: '청소·세탁' },
    ];
    const [shop] = buildHeaderMenu([{ kind: 'shop' }], ctx({ categories }));

    expect(shop.children.map((child) => [child.label, child.href])).toEqual([
      ['shop.all_products', '/shop/products'],
      ['주방', '/shop/products?category=3'],
      ['청소·세탁', '/shop/products?category=7'],
      ['nav.reviews', '/shop/reviews'],
    ]);
    expect(isLeafActive(shop.children[1], '/shop/products')).toBe(false);
  });

  it('이름이 빈 분류는 빼고, 분류가 없으면 전체 상품과 리뷰만 둔다', () => {
    const [shop] = buildHeaderMenu([{ kind: 'shop' }], ctx({ categories: [{ id: 1, name: '' }] }));

    expect(shop.children.map((child) => child.href)).toEqual(['/shop/products', '/shop/reviews']);
  });

  it('쇼핑몰 기본 경로가 뿌리면 주소 앞에 빗금이 겹치지 않는다', () => {
    const [shop] = buildHeaderMenu([{ kind: 'shop' }], ctx({ shopBase: '/' }));

    expect(shop.href).toBe('/products');
  });

  it('꺼진 모듈의 자동 항목은 상위에서도 하위에서도 빠진다', () => {
    const entries = buildHeaderMenu(
      [
        { kind: 'shop' },
        { kind: 'popular' },
        { id: 'more', kind: 'link', label: '더보기', url: '', children: [{ kind: 'coupons' }, { kind: 'link', label: '소개', url: '/page/about' }] },
      ],
      ctx({ shopEnabled: false, boardEnabled: false }),
    );

    expect(entries.map((entry) => entry.key)).toEqual(['more']);
    expect(entries[0].children.map((child) => child.label)).toEqual(['소개']);
  });

  it('하위를 가진 링크는 주소가 없어도 묶음 이름으로 남는다', () => {
    const [support] = buildHeaderMenu(
      [{ id: 'support', kind: 'link', label: { ko: '고객 지원' }, url: '', children: [{ id: 'faq', kind: 'link', label: 'FAQ', url: '/page/faq' }] }],
      ctx(),
    );

    expect(support.href).toBe('');
    expect(support.children).toHaveLength(1);
  });

  it('주소도 하위도 없는 링크는 그리지 않는다', () => {
    expect(buildHeaderMenu([{ kind: 'link', label: '빈 항목', url: '' }], ctx())).toEqual([]);
  });

  it('바깥 주소와 새 창 표시를 구분한다', () => {
    const [external] = buildHeaderMenu([{ kind: 'link', label: '블로그', url: 'https://example.test', new_tab: true }], ctx());

    expect(external.internal).toBe(false);
    expect(external.newTab).toBe(true);
  });
});

describe('현재 화면 판정', () => {
  it('홈은 주소가 정확히 같을 때만 현재 화면이다', () => {
    const [home] = buildHeaderMenu([{ kind: 'home' }], ctx());

    expect(isLeafActive(home, '/')).toBe(true);
    expect(isLeafActive(home, '/boards')).toBe(false);
  });

  it('쇼핑은 장바구니·결제 화면에서도 현재 화면이다', () => {
    const [shop] = buildHeaderMenu([{ kind: 'shop' }], ctx());

    expect(isEntryActive(shop, '/shop/cart')).toBe(true);
    expect(isEntryActive(shop, '/shop/reviews')).toBe(true);
    expect(isEntryActive(shop, '/mypage')).toBe(false);
  });

  it('상위 항목은 하위 가운데 하나가 현재 화면이면 현재로 본다', () => {
    const [support] = buildHeaderMenu(
      [{ kind: 'link', label: '고객 지원', url: '', children: [{ kind: 'link', label: 'FAQ', url: '/page/faq' }] }],
      ctx(),
    );

    expect(isEntryActive(support, '/page/faq')).toBe(true);
    expect(isEntryActive(support, '/page/about')).toBe(false);
  });

  it('게시판 묶음은 게시판 글 화면에서만 현재이고 인기글 화면에서는 아니다', () => {
    const [boards] = buildHeaderMenu([{ kind: 'boards' }], ctx());

    expect(isEntryActive(boards, '/board/notice/12')).toBe(true);
    expect(isEntryActive(boards, '/boards/popular')).toBe(false);
  });
});
