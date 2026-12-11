/**
 * 머리의 아이콘 단추 이름 — 아이콘만 있는 장바구니 단추는 담긴 수를 함께 말하는 이름을, 좁은 폭의 메뉴 단추도 이름을 갖는다.
 *
 * @vitest-environment jsdom
 */

import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import Header from '../Header';

let dispatch: ReturnType<typeof vi.fn>;

beforeEach(() => {
  dispatch = vi.fn();
  (window as any).G7Core = {
    t: (key: string, params?: Record<string, unknown>) => {
      const map: Record<string, string> = {
        'common.language': '언어',
        'nav.cart_with_count': '장바구니 (담긴 상품 {{count}}개)',
        'user.menu': '메뉴',
      };
      const text = map[key] ?? key;
      return params ? text.replace(/\{\{(\w+)\}\}/g, (_, k) => String(params[k] ?? '')) : text;
    },
    useResponsive: () => ({ width: 1280, breakpoint: 'desktop' }),
    dispatch,
    state: { getLocal: () => ({}), getGlobal: () => ({}), get: () => undefined },
    getSlotContext: () => ({ getSlotComponents: () => [], subscribeToSlot: () => () => {}, isEnabled: true }),
  };
  (window as any).__slotContextValue = (window as any).G7Core.getSlotContext();
});

afterEach(() => {
  vi.clearAllMocks();
  delete (window as any).G7Core;
  delete (window as any).__slotContextValue;
});

describe('머리의 아이콘 단추 이름', () => {
  // @scenario case=cart_name
  // @effects cart_named_with_count
  it('아이콘만 있는 장바구니 단추가 담긴 수를 함께 말하는 이름을 갖는다', () => {
    render(<Header siteName="S" availableLocales={['ko']} currentLocale="ko" cartCount={3} />);
    // 장바구니는 화면 이동이라 링크로 그린다(새 탭 열기) — 이름 계약은 그대로
    expect(screen.getByRole('link', { name: '장바구니 (담긴 상품 3개)' })).toBeInTheDocument();
  });

  // @scenario case=mobile_menu_name
  // @effects mobile_menu_named
  it('좁은 폭에서 그리는 메뉴 단추도 이름을 갖는다', () => {
    (window as any).G7Core.useResponsive = () => ({ width: 390, breakpoint: 'mobile' });
    render(<Header siteName="S" availableLocales={['ko']} currentLocale="ko" onMobileMenuOpen={() => {}} />);
    expect(screen.getByRole('button', { name: '메뉴' })).toBeInTheDocument();
  });
});
