// e2e:allow Vitest 컴포넌트 렌더 테스트(편집기 속성→실제 Header prop 렌더 검증). 편집기 캔버스 통합은 Chrome MCP 라이브 실측으로 별도 검증.
/**
 * @file HeaderPropRender.test.tsx
 * @description 실제 Header 컴포넌트 prop 렌더링 검증.
 *
 * 기존 Header.test.tsx 는 MockHeader(가짜)로 구조만 본다. 본 스위트는 실제 Header.tsx 를
 * 렌더해 핵심 prop(siteName / logo / boards / menu)이 실제 출력 DOM·동작에 반영됨을 검증한다.
 * 한 줄 머리에 맞춘 판이다 — 게시판 탭 개수(maxVisibleBoards), 언어 선택, 통화 자리는 머리에 없다.
 *
 * 데스크톱 폭으로 useResponsive 를 모킹해 데스크톱 헤더 분기를 렌더한다.
 *
 * @vitest-environment jsdom
 */

import * as fs from 'fs';
import * as path from 'path';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import Header from '../Header';

const navigate = vi.fn();

beforeEach(() => {
  (window as any).G7Core = {
    t: (key: string) => {
      const map: Record<string, string> = {
        'common.search_placeholder': '검색어를 입력하세요...',
        'common.language': '언어',
      };
      return map[key] ?? key;
    },
    // 데스크톱 폭 — 검색바/언어선택기/게시판 탭 데스크톱 분기 렌더
    useResponsive: () => ({ width: 1280, breakpoint: 'desktop' }),
    dispatch: vi.fn((action: any) => {
      if (action?.handler === 'navigate') navigate(action?.params?.path);
    }),
    state: { getLocal: () => ({}), getGlobal: () => ({}) },
    getSlotContext: () => ({
      getSlotComponents: () => [],
      subscribeToSlot: () => () => {},
      isEnabled: true,
    }),
  };
  (window as any).__slotContextValue = (window as any).G7Core.getSlotContext();
});

afterEach(() => {
  vi.clearAllMocks();
  delete (window as any).G7Core;
  delete (window as any).__slotContextValue;
});

const boards = [
  { id: 1, table_id: 'free', subject: '자유게시판', name: '자유게시판' },
  { id: 2, table_id: 'qa', subject: '질문답변', name: '질문답변' },
  { id: 3, table_id: 'notice', subject: '공지사항', name: '공지사항' },
  { id: 4, table_id: 'review', subject: '후기', name: '후기' },
];

describe('Header prop 렌더링 — 편집기 속성이 사용자 화면에 반영', () => {
  // @scenario prop=site_name
  // @effects header_prop_renders_in_dom
  it('siteName prop 이 로고 영역 텍스트로 렌더된다 (logo 없을 때)', () => {
    render(<Header siteName="우리 사이트" availableLocales={['ko', 'en']} currentLocale="ko" />);
    expect(screen.getByText('우리 사이트')).toBeInTheDocument();
  });

  // @scenario prop=logo
  // @effects header_prop_renders_in_dom
  it('logo prop 이 있으면 img 의 src/alt 로 렌더된다', () => {
    render(
      <Header siteName="우리 사이트" logo="/custom-logo.png" availableLocales={['ko', 'en']} currentLocale="ko" />,
    );
    const img = screen.getByAltText('우리 사이트') as HTMLImageElement;
    expect(img).toBeInTheDocument();
    expect(img.getAttribute('src')).toBe('/custom-logo.png');
  });

  // 투명 머리글에서 배너 바탕에 맞는 로고를 고르는 규칙(main.css)이 잡는 표식
  it('다크 로고가 있을 때만 두 로고에 표식이 붙는다', () => {
    const { container, rerender } = render(<Header siteName="S" logo="/logo.png" logoDark="/logo-dark.png" currentLocale="ko" />);
    const base = () => container.querySelector('img[src="/logo.png"]')!;
    expect(base().className).toContain('g7-logo-base dark:hidden');
    expect(screen.getByTestId('header-logo-dark').className).toContain('g7-logo-dark hidden dark:block');

    rerender(<Header siteName="S" logo="/logo.png" currentLocale="ko" />);
    expect(base().className).not.toContain('g7-logo-base');
    expect(screen.queryByTestId('header-logo-dark')).toBeNull();
  });

  // 한 줄 머리: 게시판은 탭으로 늘어놓지 않고 낱말 하나로 묶는다
  it('게시판은 낱말 하나로 묶이고, 판을 열면 전부 나온다', () => {
    const { container } = render(<Header siteName="S" boards={boards as any} menu={[{ id: 'boards', kind: 'boards' }]} currentLocale="ko" />);
    const nav = container.querySelector('nav');
    expect(nav!.textContent ?? '').not.toContain('자유게시판');

    fireEvent.click(screen.getByTestId('nav-menu-parent'));
    const mega = screen.getByTestId('header-mega').textContent ?? '';
    expect(['자유게시판', '질문답변', '공지사항', '후기'].every((name) => mega.includes(name))).toBe(true);
  });

  // 한 줄 머리: 언어 선택은 꼬리로 옮겼다(FooterLanguageListbox.test.tsx 가 본다)
  it('언어가 여럿이어도 머리에는 언어 선택이 없다', () => {
    const { container } = render(<Header siteName="S" currentLocale="en" />);
    expect(container.querySelector('[aria-label="언어"]')).toBeNull();
  });

  // @scenario prop=available_locales
  // @effects language_selector_shown_only_for_multiple_locales
  it('availableLocales 가 1개 이하이면 언어 선택기가 렌더되지 않는다', () => {
    const { container } = render(<Header siteName="S" availableLocales={['ko']} currentLocale="ko" />);
    // globe 아이콘(언어 트리거)이 없어야 함
    const langTrigger = container.querySelector('[aria-label="언어"]');
    expect(langTrigger).toBeNull();
  });
});

describe('머리의 신청 단추 — 템플릿 설정의 글과 주소', () => {
  const guest = { siteName: 'S', currentLocale: 'ko', registrationEnabled: true } as const;

  afterEach(() => window.history.replaceState(null, '', '/'));

  it('글과 주소가 둘 다 있을 때만 그린다', () => {
    const { rerender } = render(<Header {...guest} ctaLabel="레벨테스트 신청" ctaHref="/#test" />);
    const button = screen.getByTestId('header-cta');
    expect(button.textContent).toBe('레벨테스트 신청');
    expect(button.getAttribute('href')).toBe('/#test');

    for (const half of [{}, { ctaLabel: '레벨테스트 신청' }, { ctaHref: '/#test' }, { ctaLabel: '  ', ctaHref: '/#test' }]) {
      rerender(<Header {...guest} {...half} />);
      expect(screen.queryByTestId('header-cta')).toBeNull();
    }
  });

  // 휴대폰 서랍의 단추는 레이아웃 표현식이 판정한다 — 머리와 다르면 한쪽 기기에만 단추가 나온다
  it('같은 주소를 머리와 휴대폰 서랍이 똑같이 그리거나 똑같이 뺀다', () => {
    const layout = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../../../../layouts/_user_base.json'), 'utf-8'));
    const find = (node: any): any => {
      if (!node || typeof node !== 'object') return null;
      if (node.id === 'mobile_drawer_cta') return node;
      return Object.values(node).reduce((found: any, child) => found ?? find(child), null);
    };
    const drawer = find(layout);
    const drawn = (expression: string, label: string, href: string): boolean =>
      new Function('_global', '$localized', `return (${expression.replace(/^\{\{|\}\}$/g, '')});`)(
        { templateSettings: { header: { cta_label: { ko: label }, cta_href: href } } },
        (value: Record<string, string>) => value.ko ?? '',
      );
    const { rerender } = render(<Header {...guest} />);
    const cases: Array<[string, boolean]> = [
      ['/#test', true], ['/page/contact', true], ['https://example.com/a', true], ['HTTPS://example.com/a', true], ['http://example.com', true],
      ['', false], ['#test', false], ['//example.com', false], ['/\\example.com', false], ['javascript:alert(1)', false], ['tel:02-000-0000', false],
    ];
    for (const [href, expected] of cases) {
      rerender(<Header {...guest} ctaLabel="신청" ctaHref={href} />);
      expect(screen.queryByTestId('header-cta') !== null, `머리 ${href}`).toBe(expected);
      expect(drawn(drawer.if, '신청', href), `서랍 ${href}`).toBe(expected);
      // 안쪽 두 링크 가운데 하나만 그린다
      if (expected) expect(drawer.children.filter((link: any) => drawn(link.if, '신청', href)), href).toHaveLength(1);
    }
    expect(drawn(drawer.if, '  ', '/#test')).toBe(false);
  });

  it('휴대폰 폭의 머리에는 그리지 않는다 — 서랍에 있다', () => {
    (window as any).G7Core.useResponsive = () => ({ width: 375, breakpoint: 'mobile' });
    render(<Header {...guest} ctaLabel="신청" ctaHref="/#test" />);
    expect(screen.queryByTestId('header-cta')).toBeNull();
  });

  it('링크가 될 수 없는 주소면 그리지 않는다', () => {
    const { rerender } = render(<Header {...guest} />);
    for (const href of ['javascript:alert(1)', 'data:text/html,x', '#', 'tel:02-000-0000']) {
      rerender(<Header {...guest} ctaLabel="신청" ctaHref={href} />);
      expect(screen.queryByTestId('header-cta')).toBeNull();
    }
  });

  it('다른 화면에서 홈의 구역으로 보낼 때 라우터에는 경로만 넘긴다', () => {
    window.history.replaceState(null, '', '/board/notice');
    render(<Header {...guest} ctaLabel="신청" ctaHref="/#test" />);
    fireEvent.click(screen.getByTestId('header-cta'));
    expect(navigate).toHaveBeenCalledWith('/');
  });

  it('바깥 주소는 새 탭으로 연다', () => {
    render(<Header {...guest} ctaLabel="예약" ctaHref="https://example.com/booking" />);
    const button = screen.getByTestId('header-cta');
    expect(button.getAttribute('target')).toBe('_blank');
    expect(button.getAttribute('rel')).toContain('noopener');
  });

  it('신청 단추가 있으면 회원가입은 강조색을 내려놓는다 — 한 줄에 채운 단추는 하나다', () => {
    const { rerender } = render(<Header {...guest} />);
    const register = () => screen.getByText('auth.register_link').closest('a')!;
    expect(register().className).toContain('bg-blue-600');

    rerender(<Header {...guest} ctaLabel="신청" ctaHref="/#test" />);
    expect(register().className).not.toContain('bg-blue-600');
    expect(screen.getByTestId('header-cta').className).toContain('bg-blue-600');
  });

  // 1024px 에서 메뉴 다섯이 잘렸다(실측 27px) — 가입은 로그인 화면에서도 할 수 있다
  it('1280px 미만에서는 신청 단추가 있을 때 회원가입을 빼 메뉴 자리를 남긴다', () => {
    (window as any).G7Core.useResponsive = () => ({ width: 1024, breakpoint: 'desktop' });
    const { rerender } = render(<Header {...guest} ctaLabel="신청" ctaHref="/#test" />);
    expect(screen.queryByText('auth.register_link')).toBeNull();
    expect(screen.getByText('auth.login')).toBeInTheDocument();

    rerender(<Header {...guest} />);
    expect(screen.getByText('auth.register_link')).toBeInTheDocument();
  });
});
