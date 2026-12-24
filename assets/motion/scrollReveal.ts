/**
 * 스크롤 등장 연출 — 화면에 들어온 요소를 아래에서 위로 떠오르게 한다. 내릴 때도 올릴 때도, 들어올 때마다 다시 재생한다.
 *
 * 계약(레이아웃 ↔ 이 스크립트 ↔ main.css):
 * - 레이아웃은 클래스만 단다. `g7-reveal` 은 그 요소가, `g7-reveal-group` 은 그 요소의 자식들이 저마다 등장한다.
 *   묶음을 한꺼번에 켜지 않는 까닭: 화면보다 긴 구역은 끝이 보이는 순간 화면 밖의 제목까지 재생이 끝나 버린다.
 * - 이 스크립트가 준비되면 문서 뿌리에 `data-reveal-ready` 를 단다. main.css 는 이 속성이 있을 때만 아직 등장하지 않은
 *   요소를 숨긴다. 그래서 스크립트가 돌지 않는 곳(검색 로봇용 화면, 레이아웃 편집기, 움직임 줄이기 설정)에서는
 *   내용이 처음부터 그대로 보인다.
 * - 화면에 들어온 요소에는 `data-revealed` 를 달고, 화면 밖으로 완전히 나가면 뗀다. 클래스가 아니라 속성인 까닭은 React 가
 *   다시 그리며 className 을 통째로 바꿔도 지워지지 않기 때문이다.
 */

/** 준비됐다는 표시 — 문서 뿌리에 단다 */
export const READY_ATTRIBUTE = 'data-reveal-ready';

/** 등장한 요소의 표시 — 값은 함께 들어온 형제 가운데 몇 번째인지(0부터)이고, main.css 가 그만큼 늦게 띄운다 */
export const REVEALED_ATTRIBUTE = 'data-revealed';

/** 스크립트가 켜지기 전에 이미 화면에 그려져 있던 요소의 값 — 숨겼다가 다시 띄우지 않는다 */
export const INSTANT_VALUE = 'instant';

/** 차례의 끝 — 더 뒤의 형제는 이 순서와 같은 때에 나온다(main.css 의 규칙도 여기까지다) */
export const LAST_STEP = 6;

const TARGET_SELECTOR = '.g7-reveal, .g7-reveal-group > *';

/**
 * 화면 위아래 끝의 이만큼은 아직 들어오지 않은 것으로 본다 — 조금 들어온 뒤에 등장해야 움직임이 보인다.
 * 아래쪽은 떠오르는 거리의 한도와 같다(main.css 의 g7-reveal-in). 위쪽은 따라다니는 머리의 가장 낮은 높이다. 이보다 크면 머리 바로 밑에 온전히 보이는 글이 숨은 채 남는다.
 */
const TOP_INSET = 56;
const BOTTOM_INSET = 40;

let started = false;

function prefersReducedMotion(): boolean {
  return typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

function findTargets(): HTMLElement[] {
  return Array.from(document.querySelectorAll<HTMLElement>(TARGET_SELECTOR));
}

function isInViewport(element: HTMLElement): boolean {
  const rect = element.getBoundingClientRect();

  return rect.bottom > 0 && rect.top < window.innerHeight;
}

/** 문서의 맨 위나 맨 아래에 붙어 있어, 끝까지 스크롤해도 위아래 여유를 넘지 못하는 요소인지 */
function isStuckAtPageEdge(rect: DOMRectReadOnly): boolean {
  const pageHeight = document.documentElement.scrollHeight;

  return rect.bottom + window.scrollY <= TOP_INSET || rect.top + window.scrollY >= pageHeight - BOTTOM_INSET;
}

/** 함께 들어온 요소들을 띄운다. 같은 부모의 형제끼리 차례를 매긴다. 이미 떠 있는 것은 건드리지 않는다 */
function reveal(elements: Element[]): void {
  const steps = new Map<Element | null, number>();

  elements
    .filter((element) => !element.hasAttribute(REVEALED_ATTRIBUTE))
    .forEach((element) => {
      const step = steps.get(element.parentElement) ?? 0;
      steps.set(element.parentElement, step + 1);
      element.setAttribute(REVEALED_ATTRIBUTE, String(Math.min(step, LAST_STEP)));
    });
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

  // 켜는 선과 끄는 선을 달리 둔다 — 조금이라도 보이는 요소는 끄지 않아, 끝에 걸친 채 멈춰도 사라지거나 깜빡이지 않는다
  const leaving = new IntersectionObserver((entries) => {
    entries.filter((entry) => !entry.isIntersecting).forEach((entry) => entry.target.removeAttribute(REVEALED_ATTRIBUTE));
    reveal(entries.filter((entry) => entry.isIntersecting && isStuckAtPageEdge(entry.boundingClientRect)).map((entry) => entry.target));
  });
  const entering = new IntersectionObserver(
    (entries) => reveal(entries.filter((entry) => entry.isIntersecting).map((entry) => entry.target)),
    { rootMargin: `-${TOP_INSET}px 0px -${BOTTOM_INSET}px 0px` },
  );

  const watched = new WeakSet<HTMLElement>();
  const watchNewTargets = () => {
    findTargets().forEach((element) => {
      if (watched.has(element)) return;
      watched.add(element);
      leaving.observe(element);
      entering.observe(element);
    });
  };

  // 이미 그려져 화면에 보이던 것은 숨기지 않고 등장한 것으로 친다(보이다가 사라졌다 다시 뜨면 깜빡임이다)
  findTargets()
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
