/**
 * 서브 비주얼과 메뉴 탭 — 홈이 아닌 모든 화면(게시판, 문서, 쇼핑, 마이페이지)의 본문 위 띠
 *
 * 지금 주소가 머리 메뉴의 어느 묶음에 속하는지 찾아, 묶음 이름과 소개, 이동 경로, 같은 묶음의 다른 화면으로 가는
 * 탭을 보여 준다. 한국 웹사이트의 「서브 비주얼 + 지역 메뉴(LNB)」 관행이다. 소개 문구는 메가 메뉴의 판 문구
 * (`nav.mega.<묶음 id>.description`)를 그대로 쓴다 — 메뉴를 풍부하게 짜 두면 서브 화면도 함께 풍부해진다.
 *
 * ┌──────────────────────────────────────────────────────────────┐
 * │ 홈 › 상담·문의 › 공지사항                                      │
 * │ 상담·문의                                                     │
 * │ 상담은 예약제로 운영합니다. 원하는 방법으로 문의해 주세요.        │
 * │ [상담 예약] [방문 안내] [법률 Q&A] [공지사항]                    │
 * └──────────────────────────────────────────────────────────────┘
 *
 * 메뉴에 없는 화면은 구역 이름(마이페이지, 쇼핑, 게시판)으로 띠만 그리고, 게시판 화면이면 게시판 목록을 탭으로 쓴다.
 * 화면의 첫 제목이 띠 제목과 같으면(쇼핑 화면의 「쇼핑」) 띠를 작게 줄인다 — 같은 제목이 두 번 크게 나오지 않게.
 * 홈에서는 그리지 않는다(홈은 히어로가 있다).
 */

import React, { useEffect, useRef, useState } from 'react';

import { Div } from '../basic/Div';
import { Span } from '../basic/Span';
import { P } from '../basic/P';
import { Icon } from '../basic/Icon';
import { LinkButton } from '../../support/LinkButton';
import { routePath } from '../../support/apiUrl';
import { buildHeaderMenu, isEntryActive, type HeaderMenuItem, type MenuBoard, type MenuEntry, type MenuLeaf } from './headerMenuModel';

/** 주소가 바뀌었는지 보는 간격 — 라우터는 화면을 옮겨도 이 부품에 알리지 않는다 */
const PATH_WATCH_MS = 250;

const t = (key: string): string => (window as any).G7Core?.t?.(key) ?? key;
const copy = (key: string): string => {
  const value = t(key);

  return value && value !== key ? value : '';
};
/**
 * 사이트 안 주소로 옮긴다. 해시(`/#people`)가 붙으면 라우터에는 경로만 넘기고(해시를 넘기면 화면을 통째로 다시
 * 불러온다) 주소에 해시를 다시 붙인다 — 구역까지 내려가는 일은 머리의 메가 메뉴가 해시를 보고 맡는다.
 */
const navigate = (path: string) => {
  const index = path.indexOf('#');
  const pathname = index < 0 ? path : path.slice(0, index) || window.location.pathname;
  if (pathname !== window.location.pathname || index < 0) {
    (window as any).G7Core?.dispatch?.({ handler: 'navigate', params: { path: pathname } });
  }
  if (index >= 0) {
    window.setTimeout(() => window.history.replaceState(window.history.state, '', `${window.location.pathname}${window.location.search}${path.slice(index)}`), 0);
  }
};

export interface SubPageHeaderProps {
  /** 템플릿 설정 header.menu 를 거른 값(머리와 같은 값) */
  menu?: HeaderMenuItem[] | null;
  boards?: MenuBoard[];
  boardEnabled?: boolean;
  shopEnabled?: boolean;
  shopBase?: string;
  currentLocale?: string;
  className?: string;
}

interface Section {
  key: string;
  title: string;
  description: string;
  crumb: string;
  tabs: MenuLeaf[];
}

const boardTabs = (boards: MenuBoard[]): MenuLeaf[] =>
  boards.map((board) => ({
    key: `board-${board.id}`,
    label: board.name,
    href: `/board/${board.slug}`,
    newTab: false,
    internal: true,
    activePrefixes: [],
    exact: false,
    testId: 'sub-page-tab',
  }));

/**
 * 탭과 이동 경로의 「지금 화면」 — 주소가 그 링크 자체이거나 그 아래일 때만 참이다. 머리 메뉴의 판정(isLeafActive)은
 * 쇼핑 묶음이 장바구니·결제에서도 켜지도록 넓게 잡혀 있어, 띠에서 그대로 쓰면 장바구니에서 「전체 상품」 탭이 켜진다.
 */
const leafMatches = (leaf: MenuLeaf, path: string): boolean => {
  if (!leaf.internal || !leaf.href || leaf.href.includes('#')) return false;
  const href = leaf.href.split('?')[0];

  return path === href || path.startsWith(`${href}/`);
};

/** 주소에 맞는 묶음을 찾는다. 메뉴에서 못 찾으면 구역 이름으로, 그것도 아니면 null */
export const findSection = (entries: MenuEntry[], path: string, ctx: { boards: MenuBoard[]; shopBase: string }): Section | null => {
  if (path === '/' || path === '') return null;
  const entry = entries.find((item) => item.children.length > 0 && isEntryActive(item, path)) ?? entries.find((item) => isEntryActive(item, path));
  if (entry && entry.key !== 'home') {
    const child = entry.children.find((item) => leafMatches(item, path));
    return {
      key: entry.key,
      title: entry.label,
      description: copy(`nav.mega.${entry.key}.description`),
      crumb: child && child.label !== entry.label ? child.label : '',
      tabs: entry.children.length > 1 ? entry.children : [],
    };
  }
  const shopRoot = ctx.shopBase === '/' ? '' : ctx.shopBase;
  if (path.startsWith('/mypage')) return { key: 'mypage', title: t('nav.mypage'), description: '', crumb: '', tabs: [] };
  if (path.startsWith('/board')) {
    const slug = path.split('/')[2] ?? '';
    const board = ctx.boards.find((item) => item.slug === slug);
    return { key: 'boards', title: t('nav.boards'), description: copy('nav.mega.boards.description'), crumb: board?.name ?? '', tabs: ctx.boards.length > 1 ? boardTabs(ctx.boards) : [] };
  }
  if (shopRoot !== '' ? path.startsWith(shopRoot) : /^\/(products|cart|checkout|category|reviews|coupons)/.test(path)) {
    return { key: 'shop', title: t('nav.shop'), description: copy('nav.mega.shop.description'), crumb: '', tabs: [] };
  }

  return null;
};

const SubPageHeader: React.FC<SubPageHeaderProps> = ({ menu, boards = [], boardEnabled = true, shopEnabled = false, shopBase = '/shop', currentLocale = 'ko', className = '' }) => {
  const [path, setPath] = useState(routePath(window.location.pathname));
  const [compact, setCompact] = useState(false);
  const bandRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const timer = window.setInterval(() => {
      const next = routePath(window.location.pathname);
      setPath((previous) => (previous === next ? previous : next));
    }, PATH_WATCH_MS);

    return () => window.clearInterval(timer);
  }, []);

  const entries = buildHeaderMenu(menu, { locale: currentLocale, boards, boardEnabled, shopEnabled, shopBase, t });
  const section = findSection(entries, path, { boards: boardEnabled ? boards : [], shopBase });

  // 화면의 첫 제목이 띠 제목과 같으면 작게 줄인다 — 본문은 띠보다 늦게 그려질 수 있어 잠시 뒤에 다시 본다
  useEffect(() => {
    setCompact(false);
    if (!section) return undefined;
    const check = () => {
      const main = bandRef.current?.parentElement?.querySelector<HTMLElement>('[data-slot="content"], .min-h-fit');
      const heading = main?.querySelector('h1, h2');
      setCompact(!!heading && (heading.textContent ?? '').replace(/\s+/g, ' ').trim() === section.title);
    };
    const timers = [100, 600, 1500].map((delay) => window.setTimeout(check, delay));

    return () => timers.forEach((timer) => window.clearTimeout(timer));
  }, [path, section?.title]);

  if (!section) return null;

  const crumbs = [t('nav.home'), section.title, section.crumb].filter(Boolean);

  return (
    <section
      ref={bandRef}
      data-testid="sub-page-header"
      aria-label={section.title}
      className={`g7-sub-header w-full bg-blue-50 dark:bg-gray-900 border-b border-blue-100 dark:border-gray-800 ${className}`}
    >
      <Div className={`max-w-7xl mx-auto px-4 md:px-6 lg:px-8 ${compact ? 'pt-5' : 'pt-10'} ${section.tabs.length > 0 ? '' : compact ? 'pb-5' : 'pb-10'}`}>
        <P className="flex flex-wrap items-center gap-1.5 text-xs text-gray-600 dark:text-gray-400" data-testid="sub-page-crumbs">
          {crumbs.map((crumb, index) => (
            <React.Fragment key={`${crumb}-${index}`}>
              {index > 0 && <Icon name="chevron-right" className="text-[0.5rem] text-gray-400" />}
              <Span className={index === crumbs.length - 1 ? 'font-medium text-gray-800 dark:text-gray-200' : ''}>{crumb}</Span>
            </React.Fragment>
          ))}
        </P>
        {!compact && (
          <>
            <P className="mt-3 text-3xl font-bold tracking-tight text-gray-900 dark:text-white break-keep" data-testid="sub-page-title">{section.title}</P>
            {section.description && <P className="mt-3 max-w-2xl text-sm leading-6 text-gray-600 dark:text-gray-400 break-keep">{section.description}</P>}
          </>
        )}
        {section.tabs.length > 0 && (
          <nav aria-label={section.title} className={`${compact ? 'mt-3' : 'mt-8'} -mb-px flex gap-1 overflow-x-auto scrollbar-hide`} data-testid="sub-page-tabs">
            {section.tabs.map((tab) => {
              const active = leafMatches(tab, path);
              const tabClass = `shrink-0 whitespace-nowrap border-b-2 px-4 py-3 text-sm font-medium transition-colors ${active ? 'border-blue-600 text-blue-600 dark:border-blue-400 dark:text-blue-400' : 'border-transparent text-gray-600 hover:text-gray-900 dark:text-gray-400 dark:hover:text-white'}`;

              return tab.internal && !tab.newTab ? (
                <LinkButton key={tab.key} href={tab.href} onNavigate={() => navigate(tab.href)} className={tabClass} aria-current={active ? 'page' : undefined} data-testid="sub-page-tab">
                  {tab.label}
                </LinkButton>
              ) : (
                <a key={tab.key} href={tab.href} target={tab.newTab ? '_blank' : undefined} rel={tab.newTab ? 'noopener noreferrer' : undefined} className={tabClass} data-testid="sub-page-tab">
                  {tab.label}
                </a>
              );
            })}
          </nav>
        )}
      </Div>
    </section>
  );
};

export default SubPageHeader;
