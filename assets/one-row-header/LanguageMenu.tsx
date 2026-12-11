/**
 * 언어 선택 — 단추 하나와 그 위(또는 아래)로 펴지는 언어 목록.
 *
 * listbox 패턴이다: 단추가 aria-controls 로 목록을 가리키고, 열면 현재 언어 항목에 초점을 두며
 * ↓/↑/Home/End 로 옮기고 Enter 로 고른다. Esc 는 닫고 단추로 돌아간다.
 * 언어 전환은 비회원도 쓸 수 있는 코어 기능(setLocale)이다.
 */

import React, { useEffect, useId, useRef, useState } from 'react';

import { Div } from '../basic/Div';
import { Button } from '../basic/Button';
import { Span } from '../basic/Span';
import { Icon } from '../basic/Icon';
import { getLocaleDisplayName } from '../../support/localeName';
import { useLocaleSwitchFocusReturn } from '../../support/localeSwitchFocus';

const t = (key: string) => (window as any).G7Core?.t?.(key) ?? key;

interface LanguageMenuProps {
  availableLocales?: string[];
  currentLocale?: string;
  /** 목록이 펴지는 방향 — 꼬리에서는 위로(`up`) 편다 */
  placement?: 'up' | 'down';
  /** 언어 전환 뒤 초점을 돌려줄 때 인스턴스를 가르는 키 */
  focusKey?: string;
  className?: string;
}

const LanguageMenu: React.FC<LanguageMenuProps> = ({
  availableLocales = [],
  currentLocale = 'ko',
  placement = 'down',
  focusKey = 'site:language',
  className = '',
}) => {
  const [open, setOpen] = useState(false);
  // 언어 전환이 끝날 때까지 참 — 그 사이에는 목록을 다시 열지 않는다(곧 화면 전체가 다시 그려져 연 목록이 사라진다)
  const [switching, setSwitching] = useState(false);
  const wrapRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const optionRefs = useRef<(HTMLButtonElement | null)[]>([]);
  const pendingFocusRef = useRef<number | null>(null);
  const listboxId = `${useId()}-language-listbox`;

  // 언어 전환은 같은 화면을 새로 마운트한다 — 고른 뒤 언어 단추에 있던 초점을 새 단추로 돌린다
  useLocaleSwitchFocusReturn(focusKey, wrapRef, () => triggerRef.current);

  useEffect(() => {
    const handleOutside = (event: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener('mousedown', handleOutside);

    return () => document.removeEventListener('mousedown', handleOutside);
  }, []);

  // 목록이 열린 뒤 맡겨 둔 항목으로 초점을 옮긴다
  useEffect(() => {
    if (!open || pendingFocusRef.current === null) return;
    optionRefs.current[pendingFocusRef.current]?.focus();
    pendingFocusRef.current = null;
  }, [open]);

  if (availableLocales.length <= 1) {
    return null;
  }

  // 초점은 현재 언어 항목(없으면 where 쪽 끝 항목)
  const openMenu = (where: 'first' | 'last' = 'first') => {
    if (switching) return;
    const selected = availableLocales.indexOf(currentLocale);
    const index = selected >= 0 ? selected : (where === 'last' ? availableLocales.length - 1 : 0);
    if (open) {
      optionRefs.current[index]?.focus();
      return;
    }
    pendingFocusRef.current = index;
    setOpen(true);
  };

  const closeMenu = (returnFocus: boolean) => {
    setOpen(false);
    if (returnFocus) triggerRef.current?.focus();
  };

  const handleTriggerKeyDown = (event: React.KeyboardEvent<HTMLButtonElement>) => {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      openMenu(event.key === 'ArrowUp' ? 'last' : 'first');
    }
  };

  const handleListKeyDown = (event: React.KeyboardEvent<HTMLDivElement>) => {
    const count = availableLocales.length;
    const current = optionRefs.current.findIndex((el) => el === document.activeElement);
    let next: number;

    switch (event.key) {
      case 'ArrowDown':
        next = current < 0 ? 0 : (current + 1) % count;
        break;
      case 'ArrowUp':
        next = current < 0 ? count - 1 : (current - 1 + count) % count;
        break;
      case 'Home':
        next = 0;
        break;
      case 'End':
        next = count - 1;
        break;
      case 'Escape':
        event.preventDefault();
        event.stopPropagation();
        closeMenu(true);
        return;
      case 'Tab':
        closeMenu(false);
        return;
      default:
        return;
    }
    event.preventDefault();
    optionRefs.current[next]?.focus();
  };

  const handleSelect = (locale: string) => {
    const pending = (window as any).G7Core?.dispatch?.({ handler: 'setLocale', target: locale });
    if (locale !== currentLocale) {
      setSwitching(true);
      // 전환이 실패하거나 화면을 다시 그리지 않고 끝나면 다시 열 수 있게 푼다
      void Promise.resolve(pending).finally(() => setSwitching(false));
    }
    closeMenu(true);
  };

  return (
    <Div ref={wrapRef} className={`relative ${className}`}>
      <Button
        ref={triggerRef}
        onClick={() => (open ? closeMenu(false) : openMenu())}
        onKeyDown={handleTriggerKeyDown}
        aria-busy={switching || undefined}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={open ? listboxId : undefined}
        aria-label={t('common.language')}
        data-testid="language-menu-trigger"
        className="flex items-center gap-1.5 px-2.5 py-2 text-sm text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg cursor-pointer transition-colors"
      >
        <Icon name="globe" className="w-4 h-4" />
        <Span className="font-medium">{getLocaleDisplayName(currentLocale)}</Span>
        <Icon name={placement === 'up' ? 'chevron-up' : 'chevron-down'} className="w-3 h-3" />
      </Button>
      {open && (
        <Div
          id={listboxId}
          role="listbox"
          aria-label={t('common.language')}
          onKeyDown={handleListKeyDown}
          className={`absolute right-0 ${placement === 'up' ? 'bottom-full mb-2' : 'mt-2'} w-44 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg shadow-lg py-1 z-50 overflow-hidden`}
        >
          {availableLocales.map((locale, index) => {
            const selected = locale === currentLocale;

            return (
              <Button
                key={locale}
                ref={(el: HTMLButtonElement | null) => { optionRefs.current[index] = el; }}
                type="button"
                role="option"
                aria-selected={selected}
                tabIndex={selected ? 0 : -1}
                onClick={() => handleSelect(locale)}
                className={`justify-start w-full px-4 py-2.5 text-left text-sm flex items-center gap-3 cursor-pointer transition-colors ${
                  selected
                    ? 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400'
                    : 'text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700'
                }`}
              >
                <Span className="flex-1 font-medium">{getLocaleDisplayName(locale)}</Span>
                {selected && <Icon name="check" className="w-4 h-4" />}
              </Button>
            );
          })}
        </Div>
      )}
    </Div>
  );
};

export default LanguageMenu;
