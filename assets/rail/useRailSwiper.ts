import { useCallback, useEffect, useRef, useState } from 'react';
import type { DragEvent, FocusEvent, MouseEvent, RefObject, UIEvent } from 'react';
import Swiper from 'swiper';
import { FreeMode, Mousewheel } from 'swiper/modules';

/** 카드 간격(px) — 줄의 `gap-4` 와 같아야 한다 */
const CARD_GAP = 16;
/** 넘기는 시간(ms) */
const STEP_MS = 300;
/**
 * 한 장의 클래스 — 기본 이름(`swiper-slide`)을 쓰면 히어로 배너가 싣는 Swiper CSS 가 카드 폭을 100% 로 늘린다.
 */
const SLIDE_CLASS = 'g7-rail-slide';

export interface RailSwiper {
  /** 넘치는 카드를 가리는 바깥 칸 */
  viewportRef: RefObject<HTMLDivElement | null>;
  /** 카드가 바로 아래에 놓이는 줄 */
  trackRef: RefObject<HTMLDivElement | null>;
  /** 처음에 닿아 이전으로 갈 수 없는지 */
  atStart: boolean;
  /** 끝에 닿아 다음으로 갈 수 없는지 */
  atEnd: boolean;
  /** 카드 한 칸 넘긴다 */
  step: (direction: 1 | -1) => void;
  /** 바깥 칸에 붙일 이벤트 */
  viewportHandlers: {
    onClickCapture: (event: MouseEvent) => void;
    onDragStart: (event: DragEvent) => void;
    onFocus: (event: FocusEvent) => void;
    onScroll: (event: UIEvent<HTMLElement>) => void;
  };
}

/**
 * 가로 상품 줄을 Swiper 로 넘긴다 — 손가락·마우스 끌기, 터치패드·Shift+휠, 단추.
 *
 * 카드는 레이아웃 엔진이 한 덩어리로 그려 넣으므로 `SwiperSlide` 로 하나씩 감쌀 수 없다. 줄(DOM)의 바로 아래 자식을
 * 한 장으로 삼는다. 카드 폭과 간격은 줄의 CSS 가 정해, 스크립트가 붙기 전과 뒤의 배치가 같다.
 *
 * @param isLocked 끌기를 끌지 (레이아웃 편집기)
 * @param viewportWidth 엔진 폭 — 바뀌면 카드 폭이 달라져 다시 잰다
 */
export function useRailSwiper(isLocked: boolean, viewportWidth: number): RailSwiper {
  const viewportRef = useRef<HTMLDivElement | null>(null);
  const trackRef = useRef<HTMLDivElement | null>(null);
  const swiperRef = useRef<Swiper | null>(null);
  const [atStart, setAtStart] = useState(true);
  const [atEnd, setAtEnd] = useState(false);

  useEffect(() => {
    const viewport = viewportRef.current;
    const track = trackRef.current;
    if (!viewport || !track) return undefined;

    const markSlides = () => {
      for (const card of Array.from(track.children)) card.classList.add(SLIDE_CLASS);
    };
    const syncEdges = () => {
      const swiper = swiperRef.current;
      if (!swiper) return;
      setAtStart(swiper.isBeginning || swiper.isLocked);
      setAtEnd(swiper.isEnd || swiper.isLocked);
    };
    const isReduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;

    markSlides();
    swiperRef.current = new Swiper(viewport, {
      modules: [FreeMode, Mousewheel],
      wrapperClass: 'g7-rail-track',
      slideClass: SLIDE_CLASS,
      containerModifierClass: 'g7-rail-',
      slidesPerView: 'auto',
      spaceBetween: CARD_GAP,
      speed: isReduced ? 0 : STEP_MS,
      allowTouchMove: !isLocked,
      grabCursor: !isLocked,
      // pointerdown 을 막으면 mousedown 이 생기지 않아, 바깥 누름으로 닫히는 머리글 메뉴가 열린 채 남는다
      touchStartPreventDefault: false,
      // 세게 밀면 여러 장을 지나가고, 멈출 때는 카드에 맞춘다
      freeMode: { enabled: true, sticky: true, momentum: !isReduced },
      // 옆으로 미는 터치패드와 Shift+휠만 받는다. 세로 휠은 화면을 내린다
      mousewheel: { forceToAxis: true },
      on: { progress: syncEdges, update: syncEdges, lock: syncEdges, unlock: syncEdges },
    });
    syncEdges();

    const observer = new MutationObserver(() => {
      markSlides();
      swiperRef.current?.update();
      syncEdges();
    });
    observer.observe(track, { childList: true });

    return () => {
      observer.disconnect();
      swiperRef.current?.destroy();
      swiperRef.current = null;
    };
  }, [isLocked]);

  useEffect(() => {
    swiperRef.current?.update();
  }, [viewportWidth]);

  const step = useCallback((direction: 1 | -1) => {
    if (direction === 1) swiperRef.current?.slideNext();
    else swiperRef.current?.slidePrev();
  }, []);

  /** 끌고 놓은 자리의 링크·찜·담기가 눌리지 않게 한다. */
  const onClickCapture = useCallback((event: MouseEvent) => {
    if (isLocked || swiperRef.current?.allowClick !== false) return;
    event.preventDefault();
    event.stopPropagation();
  }, [isLocked]);

  /** 그림과 링크를 파일처럼 끌어내는 브라우저 동작이 줄 끌기를 가로채지 않게 한다. */
  const onDragStart = useCallback((event: DragEvent) => {
    if (!isLocked) event.preventDefault();
  }, [isLocked]);

  /** Tab 키로 가려진 카드에 가면 그 카드가 보이게 넘긴다. */
  const onFocus = useCallback((event: FocusEvent) => {
    const card = (event.target as HTMLElement).closest(`.${SLIDE_CLASS}`);
    if (!card || !event.target.matches(':focus-visible')) return;
    requestAnimationFrame(() => {
      const viewport = viewportRef.current;
      if (!viewport || !trackRef.current) return;
      const seen = viewport.getBoundingClientRect();
      const box = card.getBoundingClientRect();
      if (box.left >= seen.left - 1 && box.right <= seen.right + 1) return;
      swiperRef.current?.slideTo(Array.from(trackRef.current.children).indexOf(card));
    });
  }, []);

  /**
   * 찾기(Ctrl+F)·화면 낭독기·Tab 이 가려진 카드를 찾아가면 브라우저가 바깥 칸을 스스로 스크롤한다.
   * Swiper 는 그 위치를 몰라 이전 단추가 잠긴 채 앞 카드로 갈 수 없게 되므로, 같은 만큼 Swiper 로 넘기고 스크롤은 되돌린다.
   */
  const onScroll = useCallback((event: UIEvent<HTMLElement>) => {
    const viewport = event.currentTarget;
    const swiper = swiperRef.current;
    if (!swiper || event.target !== viewport || viewport.scrollLeft === 0) return;
    const position = viewport.scrollLeft - swiper.translate;
    viewport.scrollLeft = 0;
    const index = swiper.slidesGrid.findIndex((start) => start >= position - 1);
    swiper.slideTo(index === -1 ? swiper.slidesGrid.length - 1 : index);
  }, []);

  return { viewportRef, trackRef, atStart, atEnd, step, viewportHandlers: { onClickCapture, onDragStart, onFocus, onScroll } };
}
