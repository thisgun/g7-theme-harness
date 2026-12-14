"""복제한 그누보드7 사용자 템플릿의 서브 화면 본문을 한국형 짜임으로 바꾼다.

머리·서브 비주얼(apply_header.py)과 움직임(apply_motion.py)만 바꾸면 본문은 기본 템플릿 그대로라,
색과 모서리만 다른 같은 사이트가 된다. 이 도구는 본문에서 가장 자주 보이는 두 곳을 바꾼다.

하는 일:
    1. 상품 카드(ProductCard.tsx) — 상자를 걷고 사진을 먼저 세운다. 이름 두 줄, 「할인율 + 판매가」, 정가,
       리뷰 수가 있을 때만 별점, 라벨은 사진 밖 아래. 기본 카드의 「할인율 0 이면 숫자 0 이 보이는」 결함도 고친다.
       카드 시험(ProductCard.test.tsx)의 「별 다섯 개」 묶음도 새 카드의 시험으로 바꾼다.
    2. 게시판 일반형 목록(layouts/partials/board/types/basic/index.g7.html) — 굵은 윗선의 표, 건수 줄,
       분류 탭, 목록 아래 가운데 검색(assets/body/board-list.g7.html 을 통째로 복사).
    3. 건수 줄의 번역 키(board.list_total, board.list_page)를 ko/en 에 없을 때만 더한다.

상품 카드는 늘 기본 템플릿의 원본에서 다시 만든다(--base, 기본값은 템플릿 폴더 옆의 sirsoft-basic).
그래서 처음 적용과 갱신이 같은 명령이고 몇 번 돌려도 결과가 같다. 두 파일을 손으로 고친 내용은 사라진다.
기본 템플릿에서 표식 문장을 못 찾으면 아무 파일도 고치지 않고 멈춘다(기본 템플릿이 달라졌다는 뜻이다).

사용법:
    python tools/apply_body.py <템플릿 폴더> [--base <기본 템플릿 폴더>] [--dry-run]

적용한 뒤에는 게시판 목록 조각을 굽고(layout:decompile <조각> --sync) 빌드한다.
종료 코드: 적용했거나 이미 같으면 0, 적용할 수 없으면 1.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from apply_header import ApplyError, find_once, read_required, replace_span, use_utf8_output

ASSET_DIR = Path(__file__).resolve().parents[1] / "assets" / "body"
FRAGMENT_FILE = "fragments.txt"
FRAGMENT_MARK = "@@@@ "
BASE_NAME = "sirsoft-basic"

CARD_FILE = Path("src/components/composite/ProductCard.tsx")
CARD_SIGN = "g7-product-card"
CARD_DISCOUNT = "  const hasDiscount = product.discount_rate && product.discount_rate > 0;\n"
CARD_ACTIONS = '    <Div data-card-actions="" className="absolute top-2 right-2 z-10 flex flex-col gap-2">\n'
CARD_BODY = ("  const cardClassName =", "  // 상세로 가는 카드는 링크")
CARD_STARS = ("/**\n * rating_avg(0~5)", "/** 카드 위 둥근 단추 공통 모양")

CARD_TEST_FILE = Path("src/components/composite/__tests__/ProductCard.test.tsx")
CARD_TEST_STARS = ("  describe('별점 (rating_avg / review_count)', () => {", "  describe('다중 통화 표시")

BOARD_LIST_FILE = Path("layouts/partials/board/types/basic/index.g7.html")
BOARD_LIST_ASSET = "board-list.g7.html"

LANG_FILE = "lang/partial/{lang}/board.json"
LANG_KEYS = {
    "ko": {"list_total": "전체 {{count}}건", "list_page": "{{current}} / {{last}} 쪽"},
    "en": {"list_total": "{{count}} posts", "list_total_one": "{{count}} post", "list_page": "Page {{current}} of {{last}}"},
}


def load_fragments(asset_dir: Path = ASSET_DIR) -> dict:
    """조각 파일을 {이름: 내용} 으로 읽는다. 첫 구분 줄 앞의 설명은 버린다."""
    fragments: dict = {}
    name = None
    for line in (asset_dir / FRAGMENT_FILE).read_text(encoding="utf-8").splitlines(keepends=True):
        if line.startswith(FRAGMENT_MARK):
            name = line[len(FRAGMENT_MARK):].strip()
            fragments[name] = ""
        elif name is not None:
            fragments[name] += line
    return fragments


def rewrite_card(source: str, fragments: dict) -> str:
    """기본 템플릿의 ProductCard.tsx 를 한국형 카드로 바꾼 글을 돌려준다."""
    label = "ProductCard.tsx"
    if CARD_SIGN in source:
        raise ApplyError(f"{label}: 이미 바꾼 카드입니다. --base 에는 기본 템플릿 폴더를 주세요")
    for line in (CARD_DISCOUNT, CARD_ACTIONS):
        find_once(source, line, label)
    text = source.replace(CARD_DISCOUNT, fragments["CARD_DISCOUNT"]).replace(CARD_ACTIONS, fragments["CARD_ACTIONS"])
    text = replace_span(text, CARD_BODY, fragments["CARD_BODY"], label)
    return replace_span(text, CARD_STARS, "", label)


def rewrite_card_test(source: str, fragments: dict) -> str:
    """기본 템플릿 카드 시험의 「별 다섯 개」 묶음을 한국형 카드의 시험으로 바꾼다."""
    return replace_span(source, CARD_TEST_STARS, fragments["CARD_TEST"], "ProductCard.test.tsx")


def merge_lang(source: str, additions: dict) -> str:
    """번역 파일에 없는 키만 더한다. 테마가 이미 옮긴 문구는 그대로 둔다."""
    data = json.loads(source)
    missing = {key: value for key, value in additions.items() if key not in data}
    if not missing:
        return source
    return json.dumps({**data, **missing}, ensure_ascii=False, indent=2) + "\n"


def resolve_base(template: Path, base: Path | None) -> Path:
    folder = base if base is not None else template.parent / BASE_NAME
    if not (folder / CARD_FILE).is_file():
        raise ApplyError(f"기본 템플릿의 상품 카드가 없습니다: {(folder / CARD_FILE).as_posix()} (--base 로 기본 템플릿 폴더를 주세요)")
    if folder.resolve() == template.resolve():
        raise ApplyError("템플릿 폴더와 기본 템플릿 폴더가 같습니다")
    return folder


def plan(template: Path, base: Path, asset_dir: Path = ASSET_DIR) -> dict:
    """고칠 파일의 새 내용을 모두 만든다. 하나라도 만들 수 없으면 아무것도 쓰기 전에 멈춘다."""
    for relative in (CARD_FILE, CARD_TEST_FILE, BOARD_LIST_FILE):
        read_required(template, relative)
    fragments = load_fragments(asset_dir)
    planned = {
        CARD_FILE: rewrite_card(read_required(base, CARD_FILE), fragments),
        CARD_TEST_FILE: rewrite_card_test(read_required(base, CARD_TEST_FILE), fragments),
        BOARD_LIST_FILE: (asset_dir / BOARD_LIST_ASSET).read_text(encoding="utf-8"),
    }
    for lang, additions in LANG_KEYS.items():
        relative = Path(LANG_FILE.format(lang=lang))
        planned[relative] = merge_lang(read_required(template, relative), additions)
    return planned


def apply_body(template: Path, base: Path | None = None, asset_dir: Path = ASSET_DIR, dry_run: bool = False) -> list:
    """템플릿에 한국형 본문을 적용하고 바뀐 파일 목록(템플릿 기준 경로)을 돌려준다. 같으면 빈 목록."""
    if not (template / "template.json").is_file():
        raise ApplyError(f"템플릿 폴더가 아닙니다(template.json 없음): {template}")
    planned = plan(template, resolve_base(template, base), asset_dir)
    writes = {
        relative: content.encode("utf-8")
        for relative, content in planned.items()
        if (template / relative).read_bytes() != content.encode("utf-8")
    }
    if not dry_run:
        for relative, content in writes.items():
            (template / relative).write_bytes(content)
    return [relative.as_posix() for relative in writes]


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="복제한 그누보드7 사용자 템플릿의 상품 카드와 게시판 목록을 한국형 짜임으로 바꾼다.")
    parser.add_argument("template", help="템플릿 폴더")
    parser.add_argument("--base", help=f"기본 템플릿 폴더 — 상품 카드를 이 원본에서 만든다(기본값: 템플릿 폴더 옆의 {BASE_NAME})")
    parser.add_argument("--dry-run", action="store_true", help="바뀔 파일만 알리고 쓰지 않는다")
    use_utf8_output()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        changed = apply_body(Path(args.template), base=Path(args.base) if args.base else None, dry_run=args.dry_run)
    except ApplyError as error:
        print(f"적용하지 못했습니다. {error}", file=sys.stderr)
        return 1
    if not changed:
        print("지금의 자산과 같습니다. 바꾼 것이 없습니다.")
        return 0
    print("바뀔 파일:" if args.dry_run else "바꾼 파일:")
    for name in changed:
        print(f"  {name}")
    if not args.dry_run and BOARD_LIST_FILE.as_posix() in changed:
        print(f"다음: 게시판 목록 조각을 굽고(layout:decompile <템플릿>/{BOARD_LIST_FILE.as_posix()} --sync) 빌드한다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
