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
