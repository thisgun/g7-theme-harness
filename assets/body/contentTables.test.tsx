import { render } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { HtmlContent } from '../../components/composite/HtmlContent';
import { LONG_WORD_ATTR, TABLE_SCROLL_CLASS } from '../contentTables';

const LONG_URL = 'https://example.com/guide/how-to-get-here';

function drawn(content: string): HTMLElement {
  return render(<HtmlContent content={content} />).container;
}

describe('본문 표', () => {
  it('표마다 좌우로 미는 상자를 하나씩 씌우고 표의 내용은 그대로 둔다', () => {
    const page = drawn('<p>앞</p><table><tbody><tr><td>주차</td></tr></tbody></table><table><tbody><tr><td>요금</td></tr></tbody></table>');
    const boxes = [...page.querySelectorAll(`.${TABLE_SCROLL_CLASS}`)];

    expect(boxes.map((box) => box.textContent)).toEqual(['주차', '요금']);
    expect(boxes.every((box) => box.firstElementChild?.tagName === 'TABLE')).toBe(true);
  });

  it('표 안의 표에는 상자를 또 씌우지 않는다', () => {
    const page = drawn('<table><tbody><tr><td><table><tbody><tr><td>안쪽</td></tr></tbody></table></td></tr></tbody></table>');

    expect(page.querySelectorAll('table')).toHaveLength(2);
    expect(page.querySelectorAll(`.${TABLE_SCROLL_CLASS}`)).toHaveLength(1);
  });

  it('긴 주소가 든 칸에만 표식을 달고, 짧은 문단이 여럿인 칸에는 달지 않는다', () => {
    const page = drawn(
      `<table><tbody><tr><th>누리집</th><td>${LONG_URL}</td></tr>` +
        '<tr><th>차림</th><td><p>아메리카노와 라떼</p><p>제철 과일 주스</p><p>쑥 라떼와 호두과자</p></td></tr></tbody></table>',
    );

    expect([...page.querySelectorAll(`[${LONG_WORD_ATTR}]`)].map((cell) => cell.textContent)).toEqual([LONG_URL]);
  });

  it('작성자가 적은 표식은 지운다', () => {
    const page = drawn(`<table><tbody><tr><td ${LONG_WORD_ATTR}="">주차</td></tr></tbody></table>`);

    expect(page.querySelector(`[${LONG_WORD_ATTR}]`)).toBeNull();
  });
});
