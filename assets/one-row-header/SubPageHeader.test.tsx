// e2e:allow Vitest 컴포넌트 렌더 테스트(마이페이지 요약 줄). 사용자 화면 반영은 브라우저 실측으로 별도 검증.
/**
 * SubPageHeader — 마이페이지 요약 줄
 *
 * - 로그인한 회원이 마이페이지에 있으면 인사와 숫자 칸(진행 중 주문·쿠폰·적립금·찜)을 그린다. 칸은 그 탭으로 가는 링크다.
 * - 진행 중 주문은 결제 대기·결제 완료·준비·배송의 합이다(배송 완료·구매 확정은 빼고 센다).
 * - 적립금 기능이 꺼진 쇼핑몰은 적립금 칸을 그리지 않는다. 한 API 가 실패하면 그 칸만 빠진다.
 * - 비회원, 쇼핑몰이 꺼진 사이트, 마이페이지가 아닌 화면에는 요약 줄이 없다.
 */

import { render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import SubPageHeader from '../SubPageHeader';

const RESPONSES: Record<string, unknown> = {
  '/api/modules/sirsoft-ecommerce/user/orders?per_page=1': {
    data: { statistics: { pending_payment: 1, payment_complete: 2, preparing: 3, shipping: 4, delivered: 50, confirmed: 60 } },
  },
  '/api/modules/sirsoft-ecommerce/user/coupons?status=available&per_page=1': { data: { coupons: { pagination: { total: 5 } } } },
  '/api/modules/sirsoft-ecommerce/user/mileage': { data: { mileage: { enabled: true, available: 12500 } } },
  '/api/modules/sirsoft-ecommerce/wishlist?per_page=1': { data: { pagination: { total: 7 } } },
};

const setup = (options: { user?: object | null; responses?: Record<string, unknown>; failing?: string[] } = {}) => {
  const responses = options.responses ?? RESPONSES;
  (window as any).G7Core = {
    t: (key: string, params?: Record<string, string | number>) => (params?.name ? `${key}:${params.name}` : key),
    dispatch: vi.fn(),
    state: { get: () => ({ currentUser: options.user === undefined ? { uuid: 'u1', name: '홍길동' } : options.user }) },
    api: {
      get: vi.fn(async (url: string) => {
        if (options.failing?.includes(url)) throw new Error('server');
        return responses[url];
      }),
    },
  };
};

const goTo = (path: string) => window.history.pushState({}, '', path);

beforeEach(() => goTo('/mypage/orders'));

afterEach(() => {
  vi.clearAllMocks();
  goTo('/');
});

const stats = () => screen.getAllByTestId('mypage-summary-stat').map((el) => [el.getAttribute('href'), el.textContent]);

describe('SubPageHeader 마이페이지 요약 줄', () => {
  it('회원에게 인사와 네 칸(진행 중 주문·쿠폰·적립금·찜)을 탭 링크로 그린다', async () => {
    setup();
    render(<SubPageHeader shopEnabled />);

    await waitFor(() => expect(screen.getAllByTestId('mypage-summary-stat')).toHaveLength(4));
    expect(screen.getByTestId('mypage-summary-greeting').textContent).toBe('mypage.summary.greeting:홍길동');
    expect(stats()).toEqual([
      ['/mypage/orders', 'mypage.summary.orders10'],
      ['/mypage/coupons', 'mypage.summary.coupons5'],
      ['/mypage/mileage', `mypage.summary.mileage${(12500).toLocaleString()}`],
      ['/mypage/wishlist', 'mypage.summary.wishlist7'],
    ]);
  });

  it('적립금 기능이 꺼졌거나 API 하나가 실패하면 그 칸만 뺀다', async () => {
    setup({
      responses: { ...RESPONSES, '/api/modules/sirsoft-ecommerce/user/mileage': { data: { mileage: { enabled: false, available: 0 } } } },
      failing: ['/api/modules/sirsoft-ecommerce/wishlist?per_page=1'],
    });
    render(<SubPageHeader shopEnabled />);

    await waitFor(() => expect(screen.getAllByTestId('mypage-summary-stat')).toHaveLength(2));
    expect(stats().map(([href]) => href)).toEqual(['/mypage/orders', '/mypage/coupons']);
  });

  it('비회원·쇼핑몰이 꺼진 사이트·마이페이지 밖에서는 요약 줄이 없고 API 도 부르지 않는다', async () => {
    setup({ user: null });
    const { unmount } = render(<SubPageHeader shopEnabled />);
    expect(screen.queryByTestId('mypage-summary')).toBeNull();
    unmount();

    setup();
    const second = render(<SubPageHeader shopEnabled={false} />);
    expect(screen.queryByTestId('mypage-summary')).toBeNull();
    second.unmount();

    setup();
    goTo('/board/free');
    render(<SubPageHeader shopEnabled boards={[{ id: 1, name: '자유', slug: 'free' }]} />);
    await waitFor(() => expect(screen.getByTestId('sub-page-header')).toBeTruthy());
    expect(screen.queryByTestId('mypage-summary')).toBeNull();
    expect((window as any).G7Core.api.get).not.toHaveBeenCalled();
  });
});
