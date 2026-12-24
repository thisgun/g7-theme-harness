/**
 * ProductRail 컴포넌트 테스트
 *
 * @description 가로 상품 줄 컨테이너가 자식 카드를 그대로 감싸고(상품 링크가 봇 HTML 에 남는다),
 *   이전·다음 단추로 카드 한 칸씩 넘기며, 줄 끝에서 단추를 잠그는지 잠근다. 넘기기는 Swiper 가 맡는다 —
 *   실제로 끌리는지는 배치를 계산하는 브라우저에서만 볼 수 있어, 여기서는 우리가 붙인 부분만 본다.
 *
 * @scenario-manifest tests/scenarios/shop-product-rail.yaml
 */

import { act, fireEvent, render } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ProductRail } from '../ProductRail';

/** Swiper 대역 — 받은 옵션과 부른 동작을 남기고, 위치 값은 시험이 정한다 */
const made = vi.hoisted(() => [] as any[]);
vi.mock('swiper', () => ({
  default: class {
    params: any;
    handlers: Record<string, () => void> = {};
    isBeginning = true;
    isEnd = false;
    isLocked = false;
    allowClick = true;
    translate = 0;
    slidesGrid = [0, 308, 616, 924];
    slideNext = vi.fn();
    slidePrev = vi.fn();
    slideTo = vi.fn();
    update = vi.fn();
    destroy = vi.fn();
    constructor(public el: HTMLElement, options: any) {
      this.params = options;
      this.handlers = options.on ?? {};
      made.push(this);
    }
  },
}));

const lastSwiper = () => made[made.length - 1];

function renderRail(extra: Record<string, unknown> = {}) {
  return render(
    <ProductRail title="인기상품" icon="flame" prevLabel="이전" nextLabel="다음" roleDescription="상품 줄" {...extra}>
      <div data-card="1"><a href="/shop/products/A">A</a></div>
      <div data-card="2"><a href="/shop/products/B">B</a></div>
      <div data-card="3"><a href="/shop/products/C">C</a></div>
    </ProductRail>,
  );
}

describe('ProductRail', () => {
  beforeEach(() => {
    made.length = 0;
    (window as any).matchMedia = vi.fn().mockReturnValue({ matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn() });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  // @scenario case=c01
  // @effects rail_wraps_children_in_named_section
  it('제목으로 이름 붙은 section 안에 자식 카드를 그대로 그린다', () => {
    const { container } = renderRail({ id: 'rail-1', className: 'mb-12' });

    const section = container.querySelector('section')!;
    const heading = section.querySelector('h2')!;
    expect(section.id).toBe('rail-1');
    expect(section.className).toContain('mb-12');
    expect(section.getAttribute('aria-roledescription')).toBe('상품 줄');
    expect(section.getAttribute('aria-labelledby')).toBe(heading.id);
    expect(heading.textContent).toContain('인기상품');

    const track = section.querySelector('[data-product-rail-track]')!;
    expect(track.querySelectorAll('[data-card]')).toHaveLength(3);
    expect(track.querySelectorAll('a')).toHaveLength(3);
    // 카드는 Swiper 의 한 장이 된다 — 레이아웃이 카드를 따로 감싸지 않아도 된다
    expect(track.querySelectorAll(':scope > .g7-rail-slide')).toHaveLength(3);
    expect(track.parentElement!.className).toContain('overflow-hidden');
  });

  // @scenario case=c02
  // @effects rail_buttons_move_by_one_card, rail_buttons_lock_at_edges
  it('다음·이전 단추는 카드 한 칸씩 넘기고, 처음에는 이전 단추가 잠겨 있다', () => {
    const { container, getByLabelText } = renderRail();
    const track = container.querySelector('[data-product-rail-track]') as HTMLElement;
    const swiper = lastSwiper();
    expect(swiper.params.slidesPerGroup ?? 1).toBe(1);

    const prev = getByLabelText('이전') as HTMLButtonElement;
    const next = getByLabelText('다음') as HTMLButtonElement;
    expect(prev.disabled).toBe(true);
    expect(next.disabled).toBe(false);
    expect(next.getAttribute('aria-controls')).toBe(track.id);

    fireEvent.click(next);
    expect(swiper.slideNext).toHaveBeenCalledTimes(1);

    swiper.isBeginning = false;
    act(() => { swiper.handlers.progress(); });
    expect(prev.disabled).toBe(false);
    fireEvent.click(prev);
    expect(swiper.slidePrev).toHaveBeenCalledTimes(1);
  });

  // @scenario case=c03
  // @effects rail_buttons_lock_at_edges
  it('줄 끝에 닿으면 다음 단추가 잠기고, 넘칠 것이 없으면 두 단추 모두 잠긴다', () => {
    const { getByLabelText } = renderRail();
    const swiper = lastSwiper();

    swiper.isBeginning = false;
    swiper.isEnd = true;
    act(() => { swiper.handlers.progress(); });
    expect((getByLabelText('다음') as HTMLButtonElement).disabled).toBe(true);
    expect((getByLabelText('이전') as HTMLButtonElement).disabled).toBe(false);

    swiper.isEnd = false;
    swiper.isLocked = true;
    act(() => { swiper.handlers.lock(); });
    expect((getByLabelText('다음') as HTMLButtonElement).disabled).toBe(true);
    expect((getByLabelText('이전') as HTMLButtonElement).disabled).toBe(true);
  });

  // @scenario case=c04
  // @effects rail_respects_reduced_motion
  it('움직임 줄이기 설정이면 부드럽게 미끄러지지 않고 바로 옮긴다', () => {
    renderRail();
    expect(lastSwiper().params.speed).toBeGreaterThan(0);
    expect(lastSwiper().params.freeMode.momentum).toBe(true);

    (window as any).matchMedia = vi.fn().mockReturnValue({ matches: true, addEventListener: vi.fn(), removeEventListener: vi.fn() });
    renderRail();
    expect(lastSwiper().params.speed).toBe(0);
    expect(lastSwiper().params.freeMode.momentum).toBe(false);
  });

  // @scenario case=c17
  // @effects rail_drags_with_mouse_without_clicking
  it('마우스로 끌 수 있고, 끌고 놓은 자리의 링크나 단추는 눌리지 않는다', () => {
    const onCart = vi.fn();
    const { getByText } = render(
      <ProductRail title="인기상품">
        <div><button type="button" onClick={onCart}>담기</button></div>
      </ProductRail>,
    );
    const swiper = lastSwiper();
    expect(swiper.params.simulateTouch ?? true).toBe(true);
    expect(swiper.params.allowTouchMove ?? true).toBe(true);

    swiper.allowClick = false; // 끌고 막 놓은 때
    expect(fireEvent.click(getByText('담기'))).toBe(false);
    expect(onCart).not.toHaveBeenCalled();

    swiper.allowClick = true;
    fireEvent.click(getByText('담기'));
    expect(onCart).toHaveBeenCalledTimes(1);
    // pointerdown 을 막으면 mousedown 이 생기지 않아, 바깥 누름으로 닫히는 머리글 메뉴가 열린 채 남는다
    expect(swiper.params.touchStartPreventDefault).toBe(false);
    // 그림과 링크의 브라우저 끌기(파일로 끌어내기)가 줄 끌기를 가로채지 않는다
    expect(fireEvent.dragStart(getByText('담기'))).toBe(false);
  });

  // @scenario case=c18
  // @effects rail_keeps_up_with_changing_cards
  it('카드가 뒤늦게 바뀌면 다시 재고, 사라질 때 정리한다', async () => {
    const { container, rerender, unmount } = renderRail();
    const swiper = lastSwiper();
    swiper.update.mockClear();

    rerender(
      <ProductRail title="인기상품"><div>A</div><div>B</div><div>C</div><div>D</div></ProductRail>,
    );
    await vi.waitFor(() => expect(swiper.update).toHaveBeenCalled());
    expect(container.querySelectorAll('.g7-rail-slide')).toHaveLength(4);
    expect(made).toHaveLength(1);

    unmount();
    expect(swiper.destroy).toHaveBeenCalled();
  });

  // @scenario case=c19
  // @effects rail_stays_put_in_layout_editor
  it('레이아웃 편집기에서는 끌기가 편집기의 끌어 놓기와 부딪치지 않게 꺼진다', () => {
    renderRail({ editorAttrs: { 'data-editor-id': 'x' } });

    expect(lastSwiper().params.allowTouchMove).toBe(false);
  });

  // @scenario case=c19
  // @effects rail_stays_put_in_layout_editor
  it('레이아웃 편집기에서는 손이 살짝 흔들린 클릭도 편집기에 닿는다', () => {
    const { getByText } = renderRail({ editorAttrs: { 'data-editor-id': 'x' } });
    lastSwiper().allowClick = false;
    const onSelect = vi.fn((event: Event) => event.preventDefault());
    document.addEventListener('click', onSelect);
    fireEvent.click(getByText('A'));
    document.removeEventListener('click', onSelect);

    expect(onSelect).toHaveBeenCalledTimes(1);
  });

  // @scenario case=c20
  // @effects rail_follows_browser_scroll
  it('찾기·화면 낭독기가 줄을 스스로 스크롤하면 그 카드로 옮기고 스크롤은 되돌린다', () => {
    const { container } = renderRail();
    const swiper = lastSwiper();
    const viewport = container.querySelector('[data-product-rail-track]')!.parentElement!;

    fireEvent.scroll(viewport);
    expect(swiper.slideTo).not.toHaveBeenCalled();

    swiper.translate = -308; // 둘째 카드가 맨 앞
    viewport.scrollLeft = 200;
    fireEvent.scroll(viewport);

    expect(viewport.scrollLeft).toBe(0);
    expect(swiper.slideTo).toHaveBeenCalledWith(2);
  });

  // @scenario case=c05
  // @effects rail_has_dark_pairs
  it('머리 줄·단추에 다크 모드 짝이 있고 라벨이 없으면 영문 기본값을 쓴다', () => {
    const { container } = render(
      <ProductRail title="Popular">
        <div>card</div>
      </ProductRail>,
    );

    expect(container.querySelector('h2')!.className).toContain('dark:text-white');
    const buttons = container.querySelectorAll('button');
    expect(buttons).toHaveLength(2);
    expect(buttons[0].getAttribute('aria-label')).toBe('Previous');
    expect(buttons[1].getAttribute('aria-label')).toBe('Next');
    expect(buttons[1].className).toContain('dark:border-gray-');
    expect(buttons[1].className).toContain('dark:text-gray-');
    expect(buttons[0].getAttribute('type')).toBe('button');
  });

  // @scenario case=c16
  // @effects rail_shows_two_three_four_cards_per_screen
  it('한 화면 카드 수는 좁은 화면 2·중간 3·넓은 화면 4장이다 — 창 폭이 아니라 엔진 폭으로 고른다', () => {
    // 간격 gap-4(16px) 를 장수로 나눠 뺀 열 폭 — 2장: 50% - 8px, 3장: 33.333% - 11px, 4장: 25% - 12px.
    // 경계는 Tailwind sm(640)·lg(1024)와 같고, 폭은 G7Core.useResponsive().width(편집기 미리보기에서는 기기 폭)다.
    const COLS = ['auto-cols-[calc(50%_-_8px)]', 'auto-cols-[calc(33.333%_-_11px)]', 'auto-cols-[calc(25%_-_12px)]'];
    const cases: ReadonlyArray<readonly [number, string]> = [
      [375, COLS[0]], [639, COLS[0]], [640, COLS[1]], [1023, COLS[1]], [1024, COLS[2]], [1280, COLS[2]],
    ];
    const savedG7Core = (window as any).G7Core;
    try {
      for (const [width, expected] of cases) {
        (window as any).G7Core = { ...(savedG7Core ?? {}), useResponsive: () => ({ width }) };
        const { container, unmount } = renderRail();
        const track = container.querySelector('[data-product-rail-track]') as HTMLElement;
        const cls = track.className.split(/\s+/);
        expect(cls).toContain('grid-flow-col');
        expect(cls).toContain('gap-4');
        expect(cls, `${width}px`).toContain(expected);
        for (const other of COLS.filter((c) => c !== expected)) expect(cls, `${width}px`).not.toContain(other);
        // 창 폭(CSS 미디어)으로 갈리는 반응형 접두를 내지 않는다
        expect(cls.filter((c) => /^(sm|md|lg|xl|2xl):/.test(c)), `${width}px`).toEqual([]);
        unmount();
      }
    } finally {
      (window as any).G7Core = savedG7Core;
    }
  });
});
