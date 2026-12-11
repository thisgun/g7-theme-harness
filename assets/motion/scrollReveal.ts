/**
 * 스크롤 등장 연출 — 화면에 들어온 구역을 아래에서 위로 떠오르게 한다.
 *
 * 계약(레이아웃 ↔ 이 스크립트 ↔ main.css):
 * - 레이아웃은 클래스만 단다. `g7-reveal` 은 그 요소가, `g7-reveal-group` 은 그 요소의 자식들이 차례로 등장한다.
 * - 이 스크립트가 준비되면 문서 뿌리에 `data-reveal-ready` 를 단다. main.css 는 이 속성이 있을 때만 아직 등장하지 않은
 *   요소를 숨긴다. 그래서 스크립트가 돌지 않는 곳(검색 로봇용 화면, 레이아웃 편집기, 움직임 줄이기 설정)에서는
 *   내용이 처음부터 그대로 보인다.
 * - 화면에 들어온 요소에는 `data-revealed` 를 단다. 클래스가 아니라 속성인 까닭은 React 가 다시 그리며 className 을
 *   통째로 바꿔도 지워지지 않기 때문이다.
 */

/** 준비됐다는 표시 — 문서 뿌리에 단다 */
export const READY_ATTRIBUTE = 'data-reveal-ready';

/** 등장한 요소의 표시 */
export const REVEALED_ATTRIBUTE = 'data-revealed';

/** 스크립트가 켜지기 전에 이미 화면에 그려져 있던 요소의 값 — 숨겼다가 다시 띄우지 않는다 */
export const INSTANT_VALUE = 'instant';

const TARGET_SELECTOR = '.g7-reveal, .g7-reveal-group';

/**
 * 화면 아래쪽 이만큼은 아직 들어오지 않은 것으로 본다 — 구역이 조금 올라온 뒤에 등장한다.
 * 비율이 아니라 작은 고정 값이다: 스크롤할 수 없는 짧은 화면에서 맨 아래 띠에 걸린 요소는 영영 들어오지 못하는데,
 * 본문 아래에는 늘 이보다 높은 꼬리가 있어 이 값이면 그런 요소가 생기지 않는다.
 */
const VIEWPORT_BOTTOM_INSET = '-40px';

/**
 * 화면 위쪽으로는 판정 범위를 크게 넓힌다 — 맨 아래로 한 번에 건너뛰면(End 키, 앵커 이동) 지나친 구역은 화면에 든 적이 없어
 * 숨은 채 남는다. 화면 위에 있는 것도 들어온 것으로 쳐서 등장시킨다.
 */
const PASSED_ABOVE_MARGIN = '100000px';

let started = false;

function prefersReducedMotion(): boolean {
  return typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

function pendingTargets(): HTMLElement[] {
  return Array.from(document.querySelectorAll<HTMLElement>(TARGET_SELECTOR)).filter(
    (element) => !element.hasAttribute(REVEALED_ATTRIBUTE),
  );
}

function isInViewport(element: HTMLElement): boolean {
  const rect = element.getBoundingClientRect();

  return rect.bottom > 0 && rect.top < window.innerHeight;
}

/**
 * 등장 연출을 켭니다. 여러 번 불러도 한 번만 켜진다.
 *
 * 켤 수 없는 환경(IntersectionObserver 없음, 움직임 줄이기 설정)에서는 아무것도 하지 않는다 — 내용은 그대로 보인다.
 */
export function startScrollReveal(): void {
  if (started || typeof window === 'undefined' || typeof document === 'undefined') {
    return;
  }
  if (typeof IntersectionObserver === 'undefined' || typeof MutationObserver === 'undefined' || prefersReducedMotion()) {
    return;
  }
  if (!document.body) {
    // 번들이 본문보다 먼저 실행된 경우 — 본문이 생긴 뒤에 다시 켠다
    document.addEventListener('DOMContentLoaded', startScrollReveal, { once: true });

    return;
  }
  started = true;

  const watched = new WeakSet<HTMLElement>();
  const intersection = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.setAttribute(REVEALED_ATTRIBUTE, '');
        intersection.unobserve(entry.target);
      });
    },
    { rootMargin: `${PASSED_ABOVE_MARGIN} 0px ${VIEWPORT_BOTTOM_INSET} 0px` },
  );

  const watchNewTargets = () => {
    pendingTargets().forEach((element) => {
      if (watched.has(element)) return;
      watched.add(element);
      intersection.observe(element);
    });
  };

  // 이미 그려져 화면에 보이던 것은 숨기지 않고 등장한 것으로 친다(보이다가 사라졌다 다시 뜨면 깜빡임이다)
  pendingTargets()
    .filter(isInViewport)
    .forEach((element) => element.setAttribute(REVEALED_ATTRIBUTE, INSTANT_VALUE));
  document.documentElement.setAttribute(READY_ATTRIBUTE, '');
  watchNewTargets();

  // 화면을 옮기거나 자료가 늦게 와서 새로 그려지는 요소도 지켜본다. 한 프레임에 한 번만 훑는다
  let scheduled = false;
  const mutation = new MutationObserver(() => {
    if (scheduled) return;
    scheduled = true;
    window.requestAnimationFrame(() => {
      scheduled = false;
      watchNewTargets();
    });
  });
  mutation.observe(document.body, { childList: true, subtree: true });
}
