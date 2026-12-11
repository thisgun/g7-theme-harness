/**
 * 머리 한 줄 메뉴와 메가 메뉴
 *
 * 상위 항목을 머리 한 줄에 낱말로 늘어놓고, 하위가 있는 항목에 마우스를 올리거나 초점을 두면
 * 머리 바로 아래에 화면 폭의 판을 펴서 하위가 있는 모든 항목의 2차 메뉴를 단으로 보여 준다.
 *
 * ┌──────────────────────────────────────────────────────────────┐
 * │ [로고]  소개  진료 ▾  커뮤니티 ▾  문의          (오른쪽 단추들) │
 * ├──────────────────────────────────────────────────────────────┤
 * │         진료          커뮤니티                                  │
 * │         ─────         ─────                                    │
 * │         임플란트       공지사항                                 │
 * │         교정           치료 후기                                │
 * └──────────────────────────────────────────────────────────────┘
 */

import React, { useEffect, useId, useRef, useState } from 'react';

import { Div } from '../basic/Div';
import { Button } from '../basic/Button';
import { Span } from '../basic/Span';
import { Icon } from '../basic/Icon';
import { A } from '../basic/A';
import { Ul } from '../basic/Ul';
import { Li } from '../basic/Li';
import { LinkButton } from '../../support/LinkButton';
import { isEntryActive, isLeafActive, type MenuEntry, type MenuLeaf } from './headerMenuModel';

/** 마우스가 메뉴를 벗어난 뒤 판을 닫기까지 기다리는 시간 — 낱말에서 판으로 건너가는 사이에 닫히지 않게 한다 */
const CLOSE_DELAY_MS = 140;
/** 메가 메뉴 한 단의 최대 폭 */
const COLUMN_MAX_WIDTH = '13rem';
/** 한 줄 낱말의 좌우 안쪽 여백(px-3) — 단의 왼쪽을 첫 낱말의 글자에 맞추는 데 쓴다 */
const TOP_ITEM_PADDING_PX = 12;

const t = (key: string) => (window as any).G7Core?.t?.(key) ?? key;

interface HeaderMegaMenuProps {
  entries: MenuEntry[];
  currentPath: string;
  /** 사이트 안 경로로 옮긴다 */
  onNavigate: (path: string) => void;
  /** 판이 열리고 닫힐 때 알린다 — 머리가 투명한 동안 바탕을 채우는 데 쓴다 */
  onOpenChange?: (open: boolean) => void;
  className?: string;
}

const TOP_ITEM_CLASS = 'relative flex items-center gap-1 h-16 px-3 text-sm font-medium whitespace-nowrap cursor-pointer transition-colors';
const TOP_IDLE_CLASS = 'text-gray-700 dark:text-gray-300 hover:text-blue-600 dark:hover:text-blue-400';
const TOP_ACTIVE_CLASS = 'text-blue-600 dark:text-blue-400';

const HeaderMegaMenu: React.FC<HeaderMegaMenuProps> = ({ entries, currentPath, onNavigate, onOpenChange, className = '' }) => {
  // 판은 하나다 — openKey 는 어느 낱말에서 열었는지(그 단을 강조한다), null 이면 닫힘
  const [openKey, setOpenKey] = useState<string | null>(null);
  // 단이 시작하는 왼쪽 자리 — 한 줄 메뉴의 첫 낱말 글자에 맞춘다(열 때 잰다)
  const [panelLeft, setPanelLeft] = useState(0);
  const pinnedRef = useRef(false);
  const skipFocusOpenRef = useRef(false);
  const closeTimerRef = useRef<number | null>(null);
  const navRef = useRef<HTMLElement>(null);
  const panelId = `${useId()}-mega`;
  const groups = entries.filter((entry) => entry.children.length > 0);

  const cancelClose = () => {
    if (closeTimerRef.current !== null) {
      window.clearTimeout(closeTimerRef.current);
      closeTimerRef.current = null;
    }
  };

  const close = () => {
    cancelClose();
    pinnedRef.current = false;
    setOpenKey(null);
  };

  const scheduleClose = () => {
    cancelClose();
    if (pinnedRef.current) return;
    closeTimerRef.current = window.setTimeout(close, CLOSE_DELAY_MS);
  };

  const openBy = (key: string) => {
    cancelClose();
    setPanelLeft((navRef.current?.getBoundingClientRect().left ?? 0) + TOP_ITEM_PADDING_PX);
    setOpenKey(key);
  };

  useEffect(() => {
    onOpenChange?.(openKey !== null);
  }, [openKey]);

  useEffect(() => cancelClose, []);

  // 열린 동안 Esc 로 닫고 연 낱말로 초점을 돌린다. 메뉴 밖을 누르면 닫는다
  useEffect(() => {
    if (openKey === null) return undefined;

    const handleKey = (event: KeyboardEvent) => {
      if (event.key !== 'Escape') return;
      const trigger = navRef.current?.querySelector<HTMLElement>(`[data-menu-key="${openKey}"]`);
      close();
      // 초점을 낱말로 돌려놓을 때 그 초점 때문에 판이 다시 열리지 않게 한다
      skipFocusOpenRef.current = !!trigger && document.activeElement !== trigger;
      trigger?.focus();
    };
    const handleOutside = (event: MouseEvent) => {
      if (navRef.current && !navRef.current.contains(event.target as Node)) close();
    };
    document.addEventListener('keydown', handleKey);
    document.addEventListener('mousedown', handleOutside);

    return () => {
      document.removeEventListener('keydown', handleKey);
      document.removeEventListener('mousedown', handleOutside);
    };
  }, [openKey]);

  const go = (path: string) => {
    onNavigate(path);
    close();
  };

  const renderLink = (item: MenuLeaf, linkClassName: string, children: React.ReactNode, extra: Record<string, unknown> = {}) => {
    const active = isLeafActive(item, currentPath);

    if (!item.href) {
      return <Span className={linkClassName} {...extra}>{children}</Span>;
    }

    return item.internal && !item.newTab ? (
      <LinkButton href={item.href} onNavigate={() => go(item.href)} className={linkClassName} data-testid={item.testId} aria-current={active ? 'page' : undefined} {...extra}>
        {children}
      </LinkButton>
    ) : (
      <A href={item.href} target={item.newTab ? '_blank' : undefined} rel={item.newTab ? 'noopener noreferrer' : undefined} className={linkClassName} data-testid={item.testId} {...extra}>
        {children}
        {item.newTab && <Icon name="arrow-up-right-from-square" className="w-3 h-3 ml-1" />}
      </A>
    );
  };

  const activeBar = <Span aria-hidden="true" className="g7-menu-bar absolute left-3 right-3 bottom-0 h-0.5 bg-blue-600 dark:bg-blue-400" />;

  const renderTop = (entry: MenuEntry) => {
    const active = isEntryActive(entry, currentPath);

    if (entry.children.length === 0) {
      return (
        <React.Fragment key={entry.key}>
          {renderLink(
            entry,
            `${TOP_ITEM_CLASS} ${active ? TOP_ACTIVE_CLASS : TOP_IDLE_CLASS}`,
            <><Span className="max-w-40 truncate">{entry.label}</Span>{active && activeBar}</>,
            { onMouseEnter: scheduleClose },
          )}
        </React.Fragment>
      );
    }

    const open = openKey === entry.key;

    return (
      <Button
        key={entry.key}
        type="button"
        data-menu-key={entry.key}
        data-testid="nav-menu-parent"
        aria-haspopup="true"
        aria-expanded={openKey !== null}
        aria-controls={openKey !== null ? panelId : undefined}
        onMouseEnter={() => openBy(entry.key)}
        onFocus={() => {
          if (skipFocusOpenRef.current) {
            skipFocusOpenRef.current = false;
            return;
          }
          openBy(entry.key);
        }}
        onClick={() => {
          // 마우스를 올려 이미 열린 판은 눌러도 닫지 않고 붙잡아 둔다. 눌러서 붙잡은 판을 다시 누르면 닫는다
          if (open && pinnedRef.current) {
            close();
            return;
          }
          pinnedRef.current = true;
          openBy(entry.key);
        }}
        className={`${TOP_ITEM_CLASS} ${open || active ? TOP_ACTIVE_CLASS : TOP_IDLE_CLASS}`}
      >
        <Span className="max-w-40 truncate">{entry.label}</Span>
        <Icon name="chevron-down" className={`text-[0.625rem] transition-transform ${open ? 'rotate-180' : ''}`} />
        {(open || active) && activeBar}
      </Button>
    );
  };

  return (
    <nav
      ref={navRef}
      aria-label={t('user.menu')}
      className={`flex-1 min-w-0 ${className}`}
      onMouseEnter={cancelClose}
      onMouseLeave={scheduleClose}
      onBlur={(event) => {
        // 초점이 메뉴 밖으로 나가면 눌러서 붙잡아 둔 판도 닫는다 — 키보드로 검색 단추에 가서 열면 두 판이 겹친다
        if (!navRef.current?.contains(event.relatedTarget as Node | null)) close();
      }}
    >
      <Div className="flex items-center h-16 overflow-x-auto scrollbar-hide" data-testid="header-menu-nav">
        {entries.map(renderTop)}
      </Div>

      {openKey !== null && groups.length > 0 && (
        <Div
          id={panelId}
          data-testid="header-mega"
          className="g7-header-panel absolute left-0 right-0 top-full bg-white dark:bg-gray-900 border-t border-b border-gray-200 dark:border-gray-800 shadow-lg"
        >
          <Div className="pr-8 py-8" style={{ paddingLeft: `${panelLeft}px` }}>
            <Div className="grid gap-x-10 gap-y-8" style={{ gridTemplateColumns: `repeat(auto-fill, minmax(9rem, ${COLUMN_MAX_WIDTH}))` }}>
              {groups.map((group) => {
                const lit = group.key === openKey;

                return (
                  <Div key={group.key} className="g7-header-panel-item" data-testid="header-mega-column" onMouseEnter={() => setOpenKey(group.key)}>
                    {renderLink(
                      { ...group, testId: 'header-mega-heading' },
                      `justify-start block w-full text-left pb-3 mb-3 border-b-2 text-sm font-semibold text-gray-900 dark:text-white ${lit ? 'border-blue-600 dark:border-blue-400' : 'border-gray-200 dark:border-gray-700'}`,
                      <Span className="block truncate">{group.label}</Span>,
                    )}
                    <Ul className="space-y-1">
                      {group.children.map((child) => (
                        <Li key={child.key}>
                          {renderLink(
                            child,
                            `justify-start flex items-center w-full text-left py-1.5 text-sm cursor-pointer ${isLeafActive(child, currentPath) ? 'text-blue-600 dark:text-blue-400 font-medium' : 'text-gray-600 dark:text-gray-400 hover:text-blue-600 dark:hover:text-blue-400'}`,
                            <>
                              {child.icon && <Span className="mr-1.5">{child.icon}</Span>}
                              <Span className="min-w-0 truncate">{child.label}</Span>
                            </>,
                          )}
                        </Li>
                      ))}
                    </Ul>
                  </Div>
                );
              })}
            </Div>
          </Div>
        </Div>
      )}
    </nav>
  );
};

export default HeaderMegaMenu;
