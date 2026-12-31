"""글 제목, 상품 이름, 작성자 이름이 길 때 화면이 버티는지 잰다(check_site 가 쓴다).

시험용 사이트의 글과 상품은 이름이 짧아, 긴 이름 하나에 화면이 옆으로 밀리는 테마도 다른 검사를 통과한다. 그래서 열어 놓은 화면의
이름만 긴 글로 바꿔 한 번 더 재고 바로 되돌린다. 브라우저 안에서만 바뀌고 사이트의 자료는 그대로다.
이름은 글(/board/게시판/번호)과 상품(…/products/번호)으로 가는 링크에서 찾는다. 메뉴, 히어로, 단추처럼 생긴 링크의 글은 테마가 정한 것이라 둔다.
주문 내역처럼 상품 링크가 없는 줄의 이름과 비회원 작성자의 이름은 찾지 못한다.
"""

from __future__ import annotations

import re
from collections import Counter

from text_cover import MEASURE_JS as COVER_JS

# 넣을 수 있는 길이(글 제목 200자, 상품 이름 100자)보다 짧은, 흔히 볼 길이다. 끝의 낱말은 모델명처럼 줄이 바뀌지 않는 글이다
WORDS = {"title": "제목이 길어도 칸을 밀지 않고 줄이 바뀌거나 줄어듭니다 LongModelName", "nick": "열두글자까지긴닉네임입니다"}
OWN = "긴 이름"
FOUND_LIMIT = 6

# 바꾸고 되돌리는 것이 한 번의 호출 안에서 끝나 화면의 다른 스크립트가 끼어들지 못한다
LONG_TEXT_JS = r"""(measure, words) => {
  const POST = /^\/board\/[^/]+\/\d+$/, BOARD = /^\/board\/[^/]+$/, ITEM = /^(?:\/[^/]+)*\/products\/[^/]+$/;
  const FIXED = 'header, footer, nav, .hs-slider, [role="dialog"], dialog, [aria-hidden="true"], .swiper-slide-duplicate';
  const OUTSIDE = 'header, footer, .hs-slider, [role="dialog"], dialog, script, style, noscript, textarea, select, svg';
  const MAX_BUTTON_HEIGHT = 64, THIN_EM = 6, THIN_LINES = 5, NEAR = 3;
  const clean = (text) => text.replace(/\s+/g, ' ').trim();
  const pathOf = (a) => { try { const u = new URL(a.href); return u.origin === location.origin ? u.pathname.replace(/\/$/, '') : ''; } catch { return ''; } };
  const now = location.pathname.replace(/\/$/, '');
  // 값, 날짜, 개수(22만원, 12-31, 3개, 3시간 전)는 이름이 아니다
  const AGO = /^(?:방금(?: 전)?|오늘|어제|그저께|\d+\s*\p{L}{1,3}\s*전|.*\bago)$/iu;
  const lettered = (text) => (text.match(/\p{L}/gu) || []).length > 1 && !AGO.test(clean(text)) && !/^[^\p{L}]*\d[\d.,]*\s*\p{L}{1,3}$/u.test(clean(text));
  const nodesOf = (root) => { const list = [], walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n = walk.nextNode(); n; n = walk.nextNode()) if (n.data.trim() && !n.parentElement.closest(OUTSIDE)) list.push(n); return list; };
  // 검색 결과는 찾은 낱말을 <mark> 로 감싸 이름 하나가 여러 조각이다. 첫 조각이 그 이름을 대신한다
  const piecesOf = (node) => { const el = node.parentElement, host = el.matches('mark') ? el.parentElement : el; return host.querySelector(':scope > mark') ? nodesOf(host) : [node]; };
  const isLead = (node) => piecesOf(node)[0] === node;
  const textOf = (node) => { const pieces = piecesOf(node); return clean(pieces.length > 1 ? pieces.map((n) => n.data).join('') : node.data); };

  // 글의 상자 가운데 조상의 overflow 에 잘리지 않고 보이는 부분. 옆으로 밀어서 볼 수 있는 상자(auto)는 자르는 것이 아니다
  const range = document.createRange();
  const boxes = (node) => { const el = node.parentElement;
    if (!el.checkVisibility({ visibilityProperty: true, opacityProperty: true })) return [];
    range.selectNodeContents(node);
    let list = [...range.getClientRects()].map((r) => ({ left: r.left, top: r.top, right: r.right, bottom: r.bottom }));
    for (let p = el; p && p !== document.body && list.length; p = p.parentElement) { const s = getComputedStyle(p); const b = p.getBoundingClientRect();
      if (/hidden|clip/.test(s.overflowX)) list = list.map((r) => ({ ...r, left: Math.max(r.left, b.left), right: Math.min(r.right, b.right) }));
      if (/hidden|clip/.test(s.overflowY)) list = list.map((r) => ({ ...r, top: Math.max(r.top, b.top), bottom: Math.min(r.bottom, b.bottom) })); }
    return list.filter((r) => r.right - r.left > 2 && r.bottom - r.top > 2); };
  const visible = (node) => boxes(node).length > 0;

  // 등장을 기다리며 숨은 구역도 재는 동안은 보이게 한다
  const freeze = document.createElement('style');
  freeze.textContent = '* { transition: none !important; animation: none !important; } .g7-reveal, .g7-reveal-group > * { opacity: 1 !important; transform: none !important; }';
  document.head.appendChild(freeze);
  const old = [];
  try {
    // 색을 칠하거나 테두리를 두른 낮은 링크는 「예약하기」 같은 단추다. 페이지와 같은 색은 칠한 것이 아니다
    const isClear = (color) => /^(?:transparent|rgba\(.*, 0\))$/.test(color);
    const pageColor = getComputedStyle(document.body).backgroundColor, ground = isClear(pageColor) ? 'rgb(255, 255, 255)' : pageColor;
    const isButton = (a) => { const s = getComputedStyle(a); const height = a.getBoundingClientRect().height;
      const painted = (!isClear(s.backgroundColor) && s.backgroundColor !== ground) || (parseFloat(s.borderLeftWidth) > 0 && parseFloat(s.borderTopWidth) > 0);
      return painted && height > 0 && height <= MAX_BUTTON_HEIGHT && nodesOf(a).length === 1; };
    const links = [...document.querySelectorAll('a[href]')].map((a) => ({ a, to: pathOf(a) }))
      .filter(({ a, to }) => (POST.test(to) || ITEM.test(to)) && to !== now && !a.closest(FIXED) && !isButton(a));
    const goals = new Map(links.map(({ a, to }) => [a, to]));
    // 줄이나 카드 하나: 다른 글로 가는 링크가 끼기 전까지의 바깥 상자
    const alone = (el, to) => [...el.querySelectorAll('a[href]')].every((a) => !goals.has(a) || goals.get(a) === to);
    const rowOf = (a, to) => { let row = a;
      for (let p = a.parentElement; p && !p.matches('main, section, body, ul, ol, tbody') && alone(p, to); p = p.parentElement) row = p;
      return row; };
    // 글이 없는 링크(줄 위에 덮은 링크, 사진 링크)의 이름은 그 줄에 있다
    const scopeOf = (a, row) => { for (let el = a; el; el = el === row ? null : el.parentElement) if (nodesOf(el).some((n) => lettered(textOf(n)) && visible(n))) return el;
      return null; };
    // 이름일 수 있는 글을 그럴듯한 차례로 낸다: 링크의 이름표나 사진의 설명과 같은 글, 제목 자리의 글, 나머지. 저마다 크고 굵고 긴 것부터다(본문 발췌는 제목보다 길지만 작거나 가늘다)
    const NAME = 'h1, h2, h3, h4, strong, b, [class*="title"], [class*="name"]';
    const weigh = (n) => { const s = getComputedStyle(n.parentElement); return [parseFloat(s.fontSize), parseInt(s.fontWeight, 10), textOf(n).length]; };
    const heavier = (x, y) => { const i = x.rank.findIndex((v, at) => v !== y.rank[at]); return i < 0 ? 0 : y.rank[i] - x.rank[i]; };
    const candidates = (root, labels) => {
      const list = nodesOf(root).filter((n) => isLead(n) && lettered(textOf(n)) && visible(n) && !n.parentElement.closest('button')).map((n) => ({ n, rank: weigh(n) })).sort(heavier).map(({ n }) => n);
      const inName = (n) => { const el = n.parentElement.closest(NAME); return !!el && root.contains(el); };
      return [...new Set([...list.filter((n) => labels.includes(textOf(n))), ...list.filter(inName), ...list])]; };
    const read = links.map(({ a, to }) => { const row = rowOf(a, to), root = scopeOf(a, row);
      const labels = [a.getAttribute('aria-label') || '', ...[...row.querySelectorAll('img[alt]')].map((img) => img.alt)].map(clean);
      return { to, row, labels, nodes: root ? candidates(root, labels) : [] }; });
    // 여러 글에 똑같이 붙는 글(BEST, 무료 배송, 작성자)은 이름이 아니다. 이름표와 같은 글은 제목이 같은 글(「문의드립니다」)이라 이름이다.
    // 앞선 후보보다 작은 글은 발췌나 분류이니, 큰 글이 되풀이되어 빠졌으면 그 줄은 건너뛴다
    const uses = new Map();
    for (const { to, nodes } of read) for (const n of nodes) { const text = textOf(n); uses.set(text, (uses.get(text) || new Set()).add(to)); }
    const pick = ({ nodes, labels }) => { const node = nodes.find((n) => labels.includes(textOf(n)) || uses.get(textOf(n)).size === 1);
      return node && nodes.slice(0, nodes.indexOf(node)).every((n) => weigh(n)[0] <= weigh(node)[0]) ? node : null; };
    const named = read.map((line) => ({ to: line.to, row: line.row, node: pick(line) })).filter(({ node }) => node);
    // 같은 글로 가는 링크가 여럿이면 가장 긴 것이 이름이다. 분류나 「보러 가기」만 적은 링크는 뺀다
    const full = new Map();
    for (const { to, node } of named) if (textOf(node).length > (full.get(to) || '').length) full.set(to, textOf(node));

    const slots = new Map(), rows = new Set();
    for (const { to, row, node } of named) if (textOf(node) === full.get(to)) {
      piecesOf(node).forEach((n) => slots.set(n, n === node ? words.title : '')); rows.add(row); }
    const content = nodesOf(document.body);
    // 지금 보는 글이나 상품의 이름. 창 제목에도 있는 제목이고(운영자가 창 제목을 따로 정했으면 첫 h1), 경로 표시와 구매 막대에도 같은 이름이 적힌다
    if (POST.test(now) || ITEM.test(now)) {
      const boards = new Set([...document.querySelectorAll('a[href]')].filter((a) => BOARD.test(pathOf(a))).map((a) => clean(a.textContent)));
      const [h1, h2] = ['h1', 'h2'].map((tag) => [...document.querySelectorAll(tag)].filter((h) => clean(h.textContent).length > 1 && !h.closest(OUTSIDE) && !boards.has(clean(h.textContent))));
      const titled = (list) => list.filter((h) => document.title.includes(clean(h.textContent)));
      const headings = [titled(h1), titled(h2), h1.slice(0, 1)].find((list) => list.length) || [];
      const titles = new Set(headings.map((h) => clean(h.textContent)));
      for (const n of content) if (titles.has(clean(n.data)) && visible(n)) slots.set(n, words.title);
      for (const h of headings) rows.add(h.parentElement.parentElement || h.parentElement);
    }
    // 작성자: 이름을 누르면 메뉴가 열리는 단추(원본의 UserInfo 부품. 정렬 같은 다른 메뉴 단추와는 감싼 상자가 다르다), 누를 수 없는 비공개 회원,
    // 가운데를 가린 후기 작성자
    const WRITER = '.relative.inline-block > div > [aria-haspopup="menu"], [data-testid="userinfo-name-private"]';
    const isWriter = (n) => (!!n.parentElement.closest(WRITER) && lettered(n.data)) || /^\p{L}+\*+\p{L}*$/u.test(clean(n.data));
    for (const n of content) if (!slots.has(n) && isWriter(n) && visible(n)) slots.set(n, words.nick);
    if (!slots.size) return null;

    // 이름마다 하나씩. 비운 조각은 뺀다
    const owners = [...slots.keys()].filter((n) => slots.get(n));
    const names = owners.map(textOf);
    const label = (node) => { const el = node.parentElement, box = el.closest('[data-testid], [id]:not([id^="_r_"], [id^=":r"])');
      return '「' + textOf(node).slice(0, 16) + '」 (' + ((box && (box.getAttribute('data-testid') || box.id)) || el.tagName.toLowerCase()) + ')'; };
    const beside = [...rows].map((row) => { const all = nodesOf(row); return { row, mine: all.filter((n) => slots.has(n)), texts: all.filter((n) => !slots.has(n) && visible(n)) }; });
    const meet = (x, y) => Math.min(x.right, y.right) - Math.max(x.left, y.left) > NEAR && Math.min(x.bottom, y.bottom) - Math.max(x.top, y.top) > NEAR;
    // 카드 안의 모습: 이름과 겹친 글(단추와 겹친 것은 measure 가 본다), 카드 밖으로 나간 글
    const cardsNow = () => { const met = new Set(), out = new Set();
      for (const { row, mine, texts } of beside) { const edge = row.getBoundingClientRect(); const own = mine.flatMap(boxes);
        for (const n of texts) if (!n.parentElement.closest('button') && boxes(n).some((y) => own.some((x) => meet(x, y)))) met.add(n);
        if (edge.width > 0) for (const n of [...mine, ...texts]) if (boxes(n).some((r) => r.right > edge.right + NEAR || r.bottom > edge.bottom + NEAR)) out.add(n); }
      return { met, out }; };
    const isThin = (n) => { const list = boxes(n); const size = parseFloat(getComputedStyle(n.parentElement).fontSize) || 16;
      return new Set(list.map((r) => Math.round(r.top))).size >= THIN_LINES && Math.max(...list.map((r) => r.right - r.left)) / size < THIN_EM; };

    // 옆으로 미는 상자(표를 감싼 overflow-x: auto)는 페이지를 밀지 않지만, 전에는 다 보이던 날짜가 밀려나 보이지 않는다
    const scrollers = [...new Set(owners.flatMap((n) => { const list = []; for (let p = n.parentElement; p && p !== document.body; p = p.parentElement) if (/auto|scroll/.test(getComputedStyle(p).overflowX)) list.push(p);
      return list; }))].filter((el) => el.scrollWidth <= el.clientWidth + 1).map((el) => [el, owners.find((n) => el.contains(n))]);
    const before = measure(), was = cardsNow();
    const shown = new Map(owners.map((n) => [n, label(n)]));
    for (const [node, text] of slots) { old.push([node, node.data]); node.data = text; }
    const after = measure(), is = cardsNow();
    const told = (nodes) => [...new Set([...nodes].map((n) => shown.get(n) || label(n)))];
    return { names, before, after, cards: {
      slid: told(scrollers.filter(([el]) => el.scrollWidth > el.clientWidth + 1).map(([, n]) => n)),
      thin: told(owners.filter(isThin)),
      gone: told([...owners, ...beside.flatMap(({ texts }) => texts)].filter((n) => !visible(n))),
      met: told([...is.met].filter((n) => !was.met.has(n))),
      out: told([...is.out].filter((n) => !was.out.has(n))) } };
  } finally {
    old.forEach(([node, text]) => { node.data = text; });
    freeze.remove();
  }
}"""

# 조사 결과의 항목과 알리는 말
KINDS = {"squeezed": "좁은 칸에 찌그러짐", "overlaps": "단추·링크가 옆 요소와 겹침", "edges": "글이 면의 끝에 붙음", "brokenWords": "옆의 낱말이 끊김",
         "coveredTexts": "단추가 글을 덮음"}
CARD_KINDS = {"slid": "목록이 옆으로 밀려 끝이 보이지 않음", "thin": "이름이 좁은 칸에 찌그러짐", "gone": "글이 사라짐", "met": "이름이 옆의 글을 덮음", "out": "카드 밖으로 나감"}
SPOT_IN_BRACKETS = re.compile(r"\([^()]*\)$")
# 조사 결과는 글의 앞부분만 싣는다. 이만큼 같으면 긴 이름이다
OWN_START = re.compile("(?:" + "|".join(re.escape(text[:8]) for text in WORDS.values()) + r").*?(?=」| ↔ | \(|$)")


def place(told: str) -> str:
    """지적에서 이름이 바뀌면 달라지는 글을 뺀, 문제가 난 자리. 「버튼 ↔ 상자」는 상자, 「낱말 (자리)」는 자리, 나머지는 낫표 밖의 글이다."""
    if " ↔ " in told:
        return told.rsplit(" ↔ ", 1)[1]
    spot = SPOT_IN_BRACKETS.search(told)
    if spot:
        return spot.group()
    return re.sub(r"「[^」]*」", "", told) if "「" in told else ""


def added(before: list, after: list) -> list:
    """after 에서 before 에 이미 있던 만큼을 덜어 낸 나머지. 글까지 같은 것부터 덜고, 남은 것은 자리로 센다."""
    rest = Counter(place(told) for told in before if told not in after)
    found = []
    for told in (told for told in after if told not in before):
        if rest[place(told)]:
            rest[place(told)] -= 1
        else:
            found.append(told)
    return found


def by_place(told: list) -> list:
    """같은 자리의 카드는 까닭도 같으므로 첫 카드만 적고 나머지는 센다."""
    spots: dict = {}
    for text in told:
        spots.setdefault(place(text), []).append(text)
    return [same[0] + (f" 외 {len(same) - 1}곳" if len(same) > 1 else "") for same in spots.values()]


def is_own_word(told: str) -> bool:
    """긴 이름 안의 낱말이 끊긴 것인가. 일부러 넣은 긴 낱말이라 끊겨도 괜찮다."""
    return SPOT_IN_BRACKETS.sub("", told).strip() in {word for text in WORDS.values() for word in text.split(" ")}


def new_problems(seen: dict) -> list:
    """긴 이름을 넣고 새로 생긴 문제를 글로 낸다(브라우저 없이 시험할 수 있게 순수 함수로 둔다)."""
    before, after = seen["before"], seen["after"]
    found = []
    if after["scrollWidth"] > max(after["innerWidth"], before["scrollWidth"]) + 1:
        found.append(f"화면이 옆으로 밀림({after['scrollWidth']} > {after['innerWidth']}px)")
    for kind, name in KINDS.items():
        fresh = added(before.get(kind, []), after.get(kind, []))
        found += [f"{name}: {OWN_START.sub(OWN, told)}" for told in fresh if not (kind == "brokenWords" and is_own_word(told))]
    for kind, name in CARD_KINDS.items():
        found += [f"{name}: {told}" for told in by_place(seen["cards"].get(kind, []))]
    found = list(dict.fromkeys(found))
    return found[:FOUND_LIMIT] + ([f"그 밖에 {len(found) - FOUND_LIMIT}곳"] if len(found) > FOUND_LIMIT else [])


def look(page, survey_js: str, survey_args: list):
    """이름을 바꾸기 전과 뒤를 잰 값. 바꿀 이름이 없으면 None 이다."""
    measure = f"() => ({{ ...({survey_js})(args), coveredTexts: ({COVER_JS})() }})"
    return page.evaluate(f"([args, words]) => ({LONG_TEXT_JS})({measure}, words)", [survey_args, WORDS])


def long_text(page, survey_js: str, survey_args: list) -> dict:
    """열려 있는 화면의 이름을 긴 글로 바꿔 재고 되돌린다."""
    seen = look(page, survey_js, survey_args)
    return {"longTexts": new_problems(seen) if seen else []}
