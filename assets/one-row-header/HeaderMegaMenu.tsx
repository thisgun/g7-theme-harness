/**
 * 머리 한 줄 메뉴와 메가 메뉴
 *
 * 상위 항목을 머리 한 줄에 낱말로 늘어놓고, 하위가 있는 항목에 마우스를 올리거나 초점을 두면 머리 바로 아래에
 * 화면 폭의 판을 편다. 판은 연 항목 하나의 것이고 세 칸이다 — 왼쪽에 항목 이름과 소개, 가운데에 하위 링크,
 * 오른쪽에 안내 상자. 다른 낱말로 옮기면 판의 내용이 그 항목으로 바뀐다.
 *
 * ┌────────────────────────────────────────────────────────────────────┐
 * │ [로고]  홈  업무 분야 ▾  구성원 ▾  상담 ▾              (오른쪽 단추들) │
 * ├────────────────────────────────────────────────────────────────────┤
 * │  업무 분야          민사·상사 분쟁        가사·상속      ┌──────────┐ │
 * │  사건마다 쟁점과    기업·계약 자문        형사 사건      │ 처음 상담 │ │
 * │  절차가 다릅니다.   행정·조세             모든 분야 →    │ 이라면…   │ │
 * │                                                       └──────────┘ │
 * └────────────────────────────────────────────────────────────────────┘
 *
 * 소개와 안내 상자의 문구는 메뉴 설정이 아니라 테마 문구 파일에 있다(메뉴 설정은 이름·주소만 저장한다).
 * 항목 id 를 열쇠로 `nav.mega.<id>.description`, `nav.mega.<id>.aside_title`, `nav.mega.<id>.aside_body` 를 읽고,
 * 하위 링크의 한 줄 설명은 `nav.mega.<하위 id>.description` 을 읽는다. 문구가 없으면 그 칸을 그리지 않는다 —
 * 운영자가 새로 만든 항목도 링크만으로 깨지지 않고 나온다.
 *
 * 하위 링크가 `/#구역` 꼴이면 그 화면의 `id` 가 같은 요소까지 내려간다. 코어 라우터는 해시로 스크롤하지 않아
 * 이 컴포넌트가 맡는다(첫 화면 열기, 메뉴로 옮기기, 서랍 메뉴로 옮기기 모두).
 */

import React, { useEffect, useId, useRef, useState } from 'react';

import { Div } from '../basic/Div';
import { Button } from '../basic/Button';
import { Span } from '../basic/Span';
import { P } from '../basic/P';
import { Icon } from '../basic/Icon';
import { A } from '../basic/A';
import { Ul } from '../basic/Ul';
import { Li } from '../basic/Li';
import { LinkButton } from '../../support/LinkButton';
import { isEntryActive, isLeafActive, type MenuEntry, type MenuLeaf } from './headerMenuModel';

/** 마우스가 메뉴를 벗어난 뒤 판을 닫기까지 기다리는 시간 — 낱말에서 판으로 건너가는 사이에 닫히지 않게 한다 */
const CLOSE_DELAY_MS = 140;
/** 하위 링크가 이보다 많으면 두 단으로 나눈다 — 한 단으로 길게 늘어서면 판 가운데가 비어 보인다 */
const SINGLE_COLUMN_MAX = 2;
/** 해시 구역을 기다리는 시간 — 자료가 늦게 와 구역이 나중에 그려져도 찾는다 */
const HASH_WAIT_MS = 3000;
const HASH_POLL_MS = 150;
/** 주소의 해시가 바뀌었는지 보는 간격 — 라우터가 해시만 바꿀 때는 알림이 없다 */
const HASH_WATCH_MS = 300;

const t = (key: string): string => (window as any).G7Core?.t?.(key) ?? key;

/** 문구 파일에 있는 값만 돌려준다(없는 키는 번역 함수가 키를 그대로 돌려준다) */
const copy = (key: string): string => {
  const value = t(key);

  return value && value !== key ? value : '';
};

/** 구역이 머리 바로 아래에 왔다고 볼 거리(px) */
const HASH_SETTLED_PX = 48;

/** 화면 위에 붙어 있는 머리의 아래 끝(px) */
const stickyHeaderBottom = (): number => {
  let bottom = 0;
  document.querySelectorAll<HTMLElement>('.g7-site-header').forEach((header) => {
    const rect = header.getBoundingClientRect();
    if (rect.height > 0 && rect.top <= 0 + 1) bottom = Math.max(bottom, rect.bottom);
  });

  return bottom;
};

/**
 * 주소의 해시가 가리키는 요소까지 내려간다. 요소가 아직 없으면 잠시 기다린다.
 *
 * 한 번 내리고 끝내지 않는다 — 코어의 스크롤 기억이 새로 연 화면을 맨 위로 되돌리거나, 위쪽 구역이 늦게 그려져
 * 자리가 밀리면 다시 내린다. 구역이 머리 바로 아래에 두 번 연속 머물면 멈춘다.
 */
export const scrollToHash = (hash: string = window.location.hash): void => {
  const id = decodeURIComponent(hash.replace(/^#/, ''));
  if (!id) return;
  const started = Date.now();
  let settledTimes = 0;
  const attempt = () => {
    const target = document.getElementById(id);
    if (target) {
      const offset = target.getBoundingClientRect().top - stickyHeaderBottom();
      if (Math.abs(offset) <= HASH_SETTLED_PX) {
        settledTimes += 1;
        if (settledTimes >= 2) return;
      } else {
        settledTimes = 0;
        window.scrollTo({ top: window.scrollY + offset, behavior: 'auto' });
      }
    }
    if (Date.now() - started < HASH_WAIT_MS) window.setTimeout(attempt, HASH_POLL_MS);
  };
  window.setTimeout(attempt, HASH_POLL_MS);
};

/**
 * 해시 구역 — 첫 화면과, 라우터가 해시만 바꾼 경우(서랍 메뉴, 본문 링크 등)를 보고 그 구역으로 내려간다.
 * 머리가 폭과 상관없이 부른다. 메가 메뉴는 휴대폰 폭에서 그리지 않으므로 그 안에 두면 휴대폰에서 아무 링크도 내려가지 않는다.
 */
export const useHashScroll = (): void => {
  useEffect(() => {
    let last = window.location.hash;
    scrollToHash(last);
    const timer = window.setInterval(() => {
      if (window.location.hash !== last) {
        last = window.location.hash;
        scrollToHash(last);
      }
    }, HASH_WATCH_MS);

    // 같은 화면의 구역 링크(히어로 단추처럼 평범한 <a>) — 브라우저의 해시 이동은 popstate 를 내고, 코어가 그것을 경로 이동으로
    // 받아 화면을 다시 그리며 맨 위로 되돌린다. 기본 동작만 막고(전달은 막지 않아 배너 클릭 집계는 돈다) 주소에 해시를 붙여 바로 내린다
    const onClick = (event: MouseEvent) => {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const anchor = (event.target as Element | null)?.closest?.('a[href]') as HTMLAnchorElement | null;
      if (!anchor || (anchor.target && anchor.target !== '_self') || anchor.hasAttribute('download')) return;
      const url = new URL(anchor.href, window.location.href);
      const here = window.location;
      if (!url.hash || url.origin !== here.origin || url.pathname !== here.pathname || url.search !== here.search) return;
      event.preventDefault();
      last = url.hash;
      window.history.replaceState(window.history.state, '', `${url.pathname}${url.search}${url.hash}`);
      scrollToHash(url.hash);
    };
    document.addEventListener('click', onClick, true);

    return () => {
      window.clearInterval(timer);
      document.removeEventListener('click', onClick, true);
    };
  }, []);
};

/**
 * 해시가 붙은 사이트 안 주소로 옮긴다. 라우터에는 경로만 넘기고(해시를 넘기면 화면을 통째로 다시 불러온다),
 * 주소에 해시를 다시 붙인 뒤 구역까지 내려간다. 지금 화면과 경로가 같으면 옮기지 않고 내리기만 한다.
 */
export const navigateWithHash = (path: string, onNavigate: (path: string) => void): void => {
  const index = path.indexOf('#');
  const pathname = path.slice(0, index) || window.location.pathname;
  const hash = path.slice(index);
  if (pathname !== window.location.pathname) onNavigate(pathname);
  window.setTimeout(() => {
    window.history.replaceState(window.history.state, '', `${window.location.pathname}${window.location.search}${hash}`);
    scrollToHash(hash);
  }, 0);
};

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
const CHILD_CLASS = 'group justify-start flex w-full items-start gap-3 rounded-lg px-3 py-2.5 text-left cursor-pointer transition-colors hover:bg-gray-50 dark:hover:bg-gray-800';

const HeaderMegaMenu: React.FC<HeaderMegaMenuProps> = ({ entries, currentPath, onNavigate, onOpenChange, className = '' }) => {
  // 판은 하나다 — openKey 는 지금 판에 그린 상위 항목, null 이면 닫힘
  const [openKey, setOpenKey] = useState<string | null>(null);
  // 판의 안쪽을 머리 컨테이너(로고부터 오른쪽 단추까지)의 폭에 맞춘다(열 때 잰다)
  const [gutter, setGutter] = useState({ left: 0, right: 0 });
  const pinnedRef = useRef(false);
  const skipFocusOpenRef = useRef(false);
  const closeTimerRef = useRef<number | null>(null);
  const navRef = useRef<HTMLElement>(null);
  const panelId = `${useId()}-mega`;
  const openEntry = entries.find((entry) => entry.key === openKey && entry.children.length > 0) ?? null;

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

  const measureGutter = () => {
    const container = navRef.current?.closest('.max-w-7xl') as HTMLElement | null;
    if (!container) return;
    const rect = container.getBoundingClientRect();
    const style = window.getComputedStyle(container);
    setGutter({
      left: rect.left + parseFloat(style.paddingLeft || '0'),
      right: window.innerWidth - rect.right + parseFloat(style.paddingRight || '0'),
    });
  };

  const openBy = (key: string) => {
    cancelClose();
    measureGutter();
    setOpenKey(key);
  };

  useEffect(() => {
    onOpenChange?.(openEntry !== null);
  }, [openEntry !== null]);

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
    close();
    if (path.includes('#')) {
      navigateWithHash(path, onNavigate);
      return;
    }
    onNavigate(path);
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
        aria-expanded={open}
        aria-controls={open ? panelId : undefined}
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

  const renderPanel = (entry: MenuEntry) => {
    const description = copy(`nav.mega.${entry.key}.description`);
    const asideTitle = copy(`nav.mega.${entry.key}.aside_title`);
    const asideBody = copy(`nav.mega.${entry.key}.aside_body`);
    const hasAside = Boolean(asideTitle || asideBody);
    const twoColumns = entry.children.length > SINGLE_COLUMN_MAX;
    const columns = hasAside ? 'minmax(12rem, 17rem) minmax(0, 1fr) minmax(14rem, 18rem)' : 'minmax(12rem, 17rem) minmax(0, 1fr)';

    return (
      <Div className="py-8" style={{ paddingLeft: `${gutter.left}px`, paddingRight: `${gutter.right}px` }}>
        <Div key={entry.key} className="grid gap-10 items-start" style={{ gridTemplateColumns: columns }}>
          <Div className="g7-header-panel-item min-w-0" data-testid="header-mega-column">
            {renderLink(
              { ...entry, testId: 'header-mega-heading' },
              'justify-start inline-flex items-center gap-2 text-left text-lg font-semibold text-gray-900 dark:text-white break-keep hover:text-blue-600 dark:hover:text-blue-400',
              <>
                <Span>{entry.label}</Span>
                {entry.href && <Icon name="arrow-right" className="text-xs" />}
              </>,
            )}
            {description && <P className="mt-3 text-sm leading-6 text-gray-600 dark:text-gray-400 break-keep">{description}</P>}
          </Div>

          <Ul className={`g7-header-panel-item grid gap-x-6 gap-y-1 ${twoColumns ? 'grid-cols-2' : 'grid-cols-1'}`}>
            {entry.children.map((child) => {
              const childDescription = copy(`nav.mega.${child.key}.description`);
              const childActive = isLeafActive(child, currentPath);

              return (
                <Li key={child.key} className="min-w-0">
                  {renderLink(
                    child,
                    `${CHILD_CLASS} ${childActive ? 'bg-blue-50 dark:bg-gray-800' : ''}`,
                    <>
                      {child.icon && <Span className="mt-0.5 shrink-0">{child.icon}</Span>}
                      <Span className="min-w-0 flex-1">
                        <Span className={`block text-sm font-medium break-keep ${childActive ? 'text-blue-600 dark:text-blue-400' : 'text-gray-900 dark:text-white group-hover:text-blue-600 dark:group-hover:text-blue-400'}`}>
                          {child.label}
                        </Span>
                        {childDescription && <Span className="mt-0.5 block text-xs leading-5 text-gray-600 dark:text-gray-400 break-keep">{childDescription}</Span>}
                      </Span>
                      <Icon name="arrow-right" className="mt-1 shrink-0 text-[0.625rem] text-gray-400 opacity-0 transition-opacity group-hover:opacity-100" />
                    </>,
                  )}
                </Li>
              );
            })}
          </Ul>

          {hasAside && (
            <Div className="g7-header-panel-item rounded-xl bg-gray-50 dark:bg-gray-800 p-5" data-testid="header-mega-aside">
              {asideTitle && <P className="text-sm font-semibold text-gray-900 dark:text-white break-keep">{asideTitle}</P>}
              {asideBody && <P className="mt-2 text-sm leading-6 text-gray-600 dark:text-gray-300 break-keep">{asideBody}</P>}
            </Div>
          )}
        </Div>
      </Div>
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

      {openEntry && (
        <Div
          id={panelId}
          data-testid="header-mega"
          className="g7-header-panel absolute left-0 right-0 top-full bg-white dark:bg-gray-900 border-t border-b border-gray-200 dark:border-gray-800 shadow-lg"
        >
          {renderPanel(openEntry)}
        </Div>
      )}
    </nav>
  );
};

export default HeaderMegaMenu;
