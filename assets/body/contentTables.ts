/**
 * 본문 HTML 의 표 표시 처리 (HtmlContent 전용).
 *
 * 글 상자는 긴 주소가 칸을 넘지 않게 아무 데서나 줄을 바꾼다(wrap-anywhere). 표의 칸은 그 규칙에서 가장 좁은 폭이 글자
 * 하나가 되어, 휴대폰에서 「주차」·「190,000원」 같은 짧은 칸이 옆 칸에 눌려 글자마다 끊긴다. 그래서 표 안에서는 낱말을
 * 쪼개지 않고, 그래도 화면보다 넓은 표는 본문 대신 표만 좌우로 민다. 긴 주소가 든 칸에는 표식을 달아 그 칸만 어디서나 끊는다.
 * 규칙은 main.css 의 g7-harness:korean-body 구간에 있다. 저장된 본문은 바꾸지 않는다.
 */

/** 표를 감싸 좌우로 미는 상자의 클래스 */
export const TABLE_SCROLL_CLASS = 'g7-table-scroll';

/** 띄어쓰기 없이 긴 글(주소·파일 이름)이 든 칸의 표식 */
export const LONG_WORD_ATTR = 'data-long-word';

const LONG_WORD = /\S{20,}/;

/** 글 마디마다 본다 — 문단을 이어 붙인 textContent 로 보면 짧은 문단 여럿이 긴 낱말 하나로 읽힌다 */
function hasLongWord(cell: Element): boolean {
  const walker = cell.ownerDocument.createTreeWalker(cell, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    if (LONG_WORD.test(walker.currentNode.nodeValue ?? '')) {
      return true;
    }
  }
  return false;
}

export function decorateContentTables(root: Element): void {
  root.querySelectorAll(`[${LONG_WORD_ATTR}]`).forEach((element) => element.removeAttribute(LONG_WORD_ATTR));
  root.querySelectorAll('td, th').forEach((cell) => {
    if (hasLongWord(cell)) {
      cell.setAttribute(LONG_WORD_ATTR, '');
    }
  });
  root.querySelectorAll('table').forEach((table) => {
    // 표 안의 표는 바깥 표의 상자가 함께 민다
    if (table.parentElement?.closest('table')) {
      return;
    }
    const box = table.ownerDocument.createElement('div');
    box.className = TABLE_SCROLL_CLASS;
    table.replaceWith(box);
    box.appendChild(table);
  });
}
