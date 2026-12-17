// e2e:allow Vitest 컴포넌트 렌더 테스트(메뉴 props → 실제 Header 렌더). 사용자 화면 반영은 브라우저 실측으로 별도 검증.
/**
 * Header — 템플릿 설정 `header.menu` 렌더 (한 줄 머리)
 *
 * - 상위 항목을 한 줄에 낱말로 그린다. 「쇼핑」과 「게시판」은 낱말 하나가 되고 하위를 스스로 가진다. 모듈이 꺼져 있으면 그리지 않는다.
 * - 하위가 있는 항목은 단추 — 누르면 머리 아래에 메가 메뉴 판이 열리고(aria-expanded) Esc 로 닫힌다. 상위 주소가 있으면 판의 제목이 링크다.
 * - 판은 연 항목 하나의 것이다(소개, 하위 링크, 안내 상자). 소개와 안내 문구는 문구 파일의 nav.mega.<id> 에서 읽고, 없으면 그리지 않는다.
 */

import { fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import Header, { DEFAULT_HEADER_MENU, HeaderMenuItem } from '../Header';

const navigate = vi.fn();

beforeEach(() => {
  (window as any).G7Core = {
    t: (key: string) => key,
    useResponsive: () => ({ width: 1280, breakpoint: 'desktop' }),
    dispatch: vi.fn((action: any) => {
      if (action?.handler === 'navigate') navigate(action?.params?.path);
    }),
    state: { getLocal: () => ({}), getGlobal: () => ({}) },
    getSlotContext: () => ({ getSlotComponents: () => [], subscribeToSlot: () => () => {}, isEnabled: true }),
  };
  (window as any).__slotContextValue = (window as any).G7Core.getSlotContext();
});

afterEach(() => {
  vi.clearAllMocks();
});

const boards = Array.from({ length: 7 }, (_, i) => ({ id: i + 1, name: `게시판${i + 1}`, slug: `b${i + 1}` }));
const link = (id: string, extra: Partial<HeaderMenuItem> = {}): HeaderMenuItem => ({ id, kind: 'link', label: { ko: id }, url: `/${id}`, ...extra });
const topTexts = () => Array.from(screen.getByTestId('header-menu-nav').querySelectorAll('a, button')).map((el) => el.textContent?.trim());

describe('Header 메뉴 (한 줄)', () => {
  it('메뉴가 없으면 기본 메뉴 순서(홈 → 인기글 → 쇼핑 → 게시판) — 쇼핑과 게시판은 낱말 하나씩이다', () => {
    render(<Header siteName="사이트" boards={boards} />);

    expect(topTexts()).toEqual(['nav.home', 'nav.popular', 'nav.shop', 'nav.boards']);
    expect(screen.queryByText('게시판1')).toBeNull();
    expect(DEFAULT_HEADER_MENU.map((item) => item.kind)).toEqual(['home', 'popular', 'shop', 'boards']);
  });

  it('운영자가 정한 순서와 자동 항목 이름 바꾸기를 따른다', () => {
    render(
      <Header
        siteName="사이트"
        currentLocale="ko"
        boards={boards.slice(0, 2)}
        menu={[link('notice'), { id: 'boards', kind: 'boards', label: { ko: '소식' } }, { id: 'home', kind: 'home', label: { ko: '처음' } }]}
      />,
    );

    expect(topTexts()).toEqual(['notice', '소식', '처음']);
  });

  it('모듈이 꺼지면 그 자동 항목을 그리지 않는다', () => {
    render(<Header siteName="사이트" boards={boards} boardEnabled={false} shopEnabled={false} menu={DEFAULT_HEADER_MENU} />);

    expect(screen.queryByTestId('nav-popular')).toBeNull();
    expect(screen.queryByTestId('nav-menu-parent')).toBeNull();
    expect(screen.getByTestId('nav-home')).toBeTruthy();
  });

  it('하위가 있는 링크는 단추 — 누르면 메가 메뉴가 열리고 Esc 로 닫힌다. 상위 주소가 있으면 단의 제목이 링크다', () => {
    render(
      <Header
        siteName="사이트"
        currentLocale="ko"
        menu={[link('community', { url: '/community', children: [link('free'), link('qna', { url: 'https://qna.example.com', new_tab: true })] })]}
      />,
    );

    const parent = screen.getByTestId('nav-menu-parent');
    expect(parent.getAttribute('aria-expanded')).toBe('false');
    expect(screen.queryByTestId('header-mega')).toBeNull();

    fireEvent.click(parent);
    expect(parent.getAttribute('aria-expanded')).toBe('true');

    const mega = screen.getByTestId('header-mega');
    expect(parent.getAttribute('aria-controls')).toBe(mega.id);
    const links = Array.from(mega.querySelectorAll('a'));
    expect(links.map((a) => a.textContent?.trim())).toEqual(['community', 'free', 'qna']);
    expect(links[2].getAttribute('target')).toBe('_blank');
    expect(links[2].getAttribute('rel')).toBe('noopener noreferrer');

    fireEvent.keyDown(document, { key: 'Escape' });
    expect(screen.queryByTestId('header-mega')).toBeNull();
  });

  it('메가 메뉴 안의 사이트 안 링크를 누르면 SPA 로 이동하고 판이 닫힌다', () => {
    render(<Header siteName="사이트" currentLocale="ko" menu={[link('community', { url: '', children: [link('free')] })]} />);

    fireEvent.click(screen.getByTestId('nav-menu-parent'));
    fireEvent.click(screen.getByText('free'));

    expect(navigate).toHaveBeenCalledWith('/free');
    expect(screen.queryByTestId('header-mega')).toBeNull();
  });

  it('게시판 전체를 하위 메뉴에 두면 판 안에 전부 나온다', () => {
    render(<Header siteName="사이트" currentLocale="ko" boards={boards} menu={[link('community', { url: '', children: [{ id: 'boards', kind: 'boards' }] })]} />);

    expect(screen.queryByText('게시판1')).toBeNull();

    fireEvent.click(screen.getByTestId('nav-menu-parent'));

    expect(screen.getByTestId('header-mega').querySelectorAll('a')).toHaveLength(7);
  });

  it('판은 연 항목 하나의 것이고, 다른 낱말에 올리면 그 항목으로 바뀐다', () => {
    render(<Header siteName="사이트" currentLocale="ko" boards={boards} menu={[link('about'), { id: 'shop', kind: 'shop' }, { id: 'boards', kind: 'boards' }]} />);

    const parents = screen.getAllByTestId('nav-menu-parent');
    expect(parents).toHaveLength(2);

    fireEvent.click(parents[1]);
    expect(screen.getAllByTestId('header-mega-column')).toHaveLength(1);
    expect(screen.getByTestId('header-mega').textContent).toContain('게시판1');

    fireEvent.mouseEnter(parents[0]);
    expect(screen.getByTestId('header-mega').textContent).not.toContain('게시판1');
    expect(parents[0].getAttribute('aria-expanded')).toBe('true');
    expect(parents[1].getAttribute('aria-expanded')).toBe('false');
  });

  it('판의 소개와 안내 상자는 nav.mega.<id> 문구가 있을 때만 그린다', () => {
    const copy: Record<string, string> = {
      'nav.mega.community.description': '함께 이야기하는 곳',
      'nav.mega.community.aside_title': '처음이라면',
      'nav.mega.community.aside_body': '공지부터 읽어 주세요',
      'nav.mega.free.description': '자유롭게 쓰는 곳',
    };
    (window as any).G7Core.t = (key: string) => copy[key] ?? key;
    render(<Header siteName="사이트" currentLocale="ko" menu={[link('community', { url: '', children: [link('free'), link('qna')] }), link('etc', { url: '', children: [link('a')] })]} />);
    const [community, etc] = screen.getAllByTestId('nav-menu-parent');

    fireEvent.click(community);
    const panel = screen.getByTestId('header-mega').textContent ?? '';
    expect(panel).toContain('함께 이야기하는 곳');
    expect(panel).toContain('자유롭게 쓰는 곳');
    expect(screen.getByTestId('header-mega-aside').textContent).toContain('처음이라면');

    fireEvent.mouseEnter(etc);
    expect(screen.queryByTestId('header-mega-aside')).toBeNull();
    expect(screen.getByTestId('header-mega').textContent).not.toContain('nav.mega');
  });

  it('눌러서 붙잡은 판을 같은 낱말로 다시 누르면 닫힌다', () => {
    render(<Header siteName="사이트" currentLocale="ko" menu={[link('community', { url: '', children: [link('free')] })]} />);
    const parent = screen.getByTestId('nav-menu-parent');

    fireEvent.click(parent);
    expect(screen.getByTestId('header-mega')).toBeTruthy();
    fireEvent.click(parent);

    expect(screen.queryByTestId('header-mega')).toBeNull();
  });

  it('같은 화면의 구역 링크(히어로 단추 등)는 브라우저의 해시 이동을 막고 바로 내린다 — 해시 이동의 popstate 를 코어가 경로 이동으로 받아 맨 위로 되돌렸다', () => {
    vi.useFakeTimers();
    const section = document.createElement('section');
    section.id = 'trial';
    section.getBoundingClientRect = () => ({ top: 900, bottom: 1300, left: 0, right: 1280, width: 1280, height: 400, x: 0, y: 900, toJSON: () => ({}) });
    const link = document.createElement('a');
    link.setAttribute('href', '/#trial');
    link.textContent = '체험 신청';
    document.body.append(section, link);
    const scrollTo = vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    const popstate = vi.fn();
    window.addEventListener('popstate', popstate);

    try {
      window.history.replaceState(null, '', '/');
      render(<Header siteName="사이트" boards={boards} />);

      const notPrevented = fireEvent.click(link);
      vi.advanceTimersByTime(500);

      expect(notPrevented).toBe(false);
      expect(window.location.hash).toBe('#trial');
      expect(popstate).not.toHaveBeenCalled();
      expect(scrollTo).toHaveBeenCalledWith(expect.objectContaining({ top: 900 }));
    } finally {
      window.removeEventListener('popstate', popstate);
      section.remove();
      link.remove();
      window.history.replaceState(null, '', '/');
      vi.useRealTimers();
    }
  });

  it('다른 화면으로 가는 링크와 보조 키 클릭은 건드리지 않는다', () => {
    const other = document.createElement('a');
    other.setAttribute('href', '/board/notice#top');
    const hash = document.createElement('a');
    hash.setAttribute('href', '/#trial');
    document.body.append(other, hash);
    // 링크 자신의 처리는 머리의 캡처 다음에 돈다 — 그때까지 기본 동작이 막혔는지 적고, jsdom 의 실제 이동은 여기서 막는다
    const prevented: boolean[] = [];
    const record = (event: Event) => {
      prevented.push(event.defaultPrevented);
      event.preventDefault();
    };
    other.addEventListener('click', record);
    hash.addEventListener('click', record);

    try {
      window.history.replaceState(null, '', '/');
      render(<Header siteName="사이트" boards={boards} />);

      fireEvent.click(other);
      fireEvent.click(hash, { ctrlKey: true });

      expect(prevented).toEqual([false, false]);
    } finally {
      other.remove();
      hash.remove();
      window.history.replaceState(null, '', '/');
    }
  });

  it('휴대폰 폭에서도(메가 메뉴를 그리지 않아도) 주소의 해시 구역으로 내려간다', () => {
    vi.useFakeTimers();
    (window as any).G7Core.useResponsive = () => ({ width: 375, breakpoint: 'mobile' });
    const section = document.createElement('section');
    section.id = 'box';
    section.getBoundingClientRect = () => ({ top: 1200, bottom: 1600, left: 0, right: 375, width: 375, height: 400, x: 0, y: 1200, toJSON: () => ({}) });
    document.body.appendChild(section);
    const scrollTo = vi.spyOn(window, 'scrollTo').mockImplementation(() => {});

    try {
      render(<Header siteName="사이트" boards={boards} />);
      expect(screen.queryByTestId('header-menu-nav')).toBeNull();

      window.history.replaceState(null, '', '/#box');
      vi.advanceTimersByTime(1000);

      expect(scrollTo).toHaveBeenCalledWith(expect.objectContaining({ top: 1200 }));
    } finally {
      section.remove();
      window.history.replaceState(null, '', '/');
      vi.useRealTimers();
    }
  });
});
