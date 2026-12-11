/**
 * 꼬리의 언어 메뉴 — listbox 구조와 키보드.
 *
 * 한 줄 머리에서는 언어 선택을 꼬리의 저작권 줄로 옮겼다. 계약은 머리에 있을 때와 같다 — 목록은 이름 있는
 * `role="listbox"`(단추가 aria-controls 로 가리킴), 항목은 `role="option"` + `aria-selected`, 단추에서 ↓/↑·Enter 로 열면
 * 현재 언어 항목에 초점, 목록 안 ↓/↑/Home/End 이동, Esc 는 닫고 단추로 초점.
 *
 * @vitest-environment jsdom
 */

import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import Footer from '../Footer';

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

describe('꼬리의 언어 메뉴 listbox', () => {
  // @scenario case=pack_locale_label
  // @effects option_label_uses_language_pack_name
  it('언어팩으로 켠 언어는 대문자 코드가 아니라 언어팩의 언어 이름으로 보인다 (공개 #148 — 종전 FIL-PH·ZH-HANT)', async () => {
    const user = userEvent.setup();
    (window as any).G7Core.state.get = () => ({ appConfig: { localeNames: { 'fil-PH': 'Filipino (Pilipinas)', 'zh-Hant': '繁體中文' } } });
    render(<Footer availableLocales={['ko', 'fil-PH', 'zh-Hant', 'haw']} currentLocale="ko" />);
    await user.click(screen.getByRole('button', { name: '언어' }));

    const labels = screen.getAllByRole('option').map((o) => o.textContent?.trim());
    expect(labels.some((t) => t?.includes('Filipino (Pilipinas)'))).toBe(true);
    expect(labels.some((t) => t?.includes('繁體中文'))).toBe(true);
    expect(labels.some((t) => t?.includes('FIL-PH') || t?.includes('ZH-HANT'))).toBe(false);
    expect(labels.some((t) => t?.includes('haw'))).toBe(true);
  });

  // @scenario case=open_by_click
  // @effects listbox_named, options_have_role, selected_marked, trigger_controls_listbox
  it('펼친 목록은 이름 있는 listbox 이고 단추가 aria-controls 로 가리킨다', async () => {
    const user = userEvent.setup();
    render(<Footer availableLocales={['ko', 'en', 'ja']} currentLocale="ko" />);
    const trigger = screen.getByRole('button', { name: '언어' });
    await user.click(trigger);

    const listbox = screen.getByRole('listbox', { name: '언어' });
    expect(trigger.getAttribute('aria-controls')).toBe(listbox.id);
    expect(listbox.id).not.toBe('');
    expect(screen.getAllByRole('option').map((o) => o.getAttribute('aria-selected'))).toEqual(['true', 'false', 'false']);
  });

  // @scenario case=open_by_arrow
  // @effects focus_on_selected_option
  it('단추에서 ↓ 를 누르면 목록이 열리고 현재 언어 항목에 초점이 간다', async () => {
    const user = userEvent.setup();
    render(<Footer availableLocales={['ko', 'en', 'ja']} currentLocale="en" />);
    screen.getByRole('button', { name: '언어' }).focus();
    await user.keyboard('{ArrowDown}');
    expect(document.activeElement).toBe(screen.getByRole('option', { name: /English/ }));
  });

  // @scenario case=arrow_and_enter
  // @effects arrow_moves_focus, enter_selects
  it('목록 안에서 ↓/End/Home 으로 옮기고 Enter 로 고르면 setLocale 을 부른다', async () => {
    const user = userEvent.setup();
    render(<Footer availableLocales={['ko', 'en', 'ja']} currentLocale="ko" />);
    screen.getByRole('button', { name: '언어' }).focus();
    await user.keyboard('{Enter}');
    expect(document.activeElement).toBe(screen.getByRole('option', { name: /한국어/ }));
    await user.keyboard('{End}');
    expect(document.activeElement).toBe(screen.getByRole('option', { name: /日本語/ }));
    await user.keyboard('{Home}');
    await user.keyboard('{ArrowDown}');
    expect(document.activeElement).toBe(screen.getByRole('option', { name: /English/ }));
    await user.keyboard('{Enter}');

    expect(dispatch).toHaveBeenCalledWith({ handler: 'setLocale', target: 'en' });
  });

  // @scenario case=escape
  // @effects escape_closes_and_returns_focus
  it('Esc 는 목록을 닫고 단추로 초점을 돌린다', async () => {
    const user = userEvent.setup();
    render(<Footer availableLocales={['ko', 'en']} currentLocale="ko" />);
    const trigger = screen.getByRole('button', { name: '언어' });
    trigger.focus();
    await user.keyboard('{ArrowDown}');
    await user.keyboard('{Escape}');
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument();
    expect(document.activeElement).toBe(trigger);
  });
});
