"""복제한 그누보드7 사용자 템플릿의 머리를 한 줄로 바꾼다.

기본 템플릿의 머리는 두 줄이다(윗줄에 로고·검색칸·단추들, 아랫줄에 메뉴 탭). 이 도구는 그것을
한 줄(로고, 주메뉴, 검색, 화면 밝기, 알림, 장바구니, 회원)로 바꾸고 2차 메뉴를 메가 메뉴로 편다.
언어 선택, 통화 선택, 주문조회는 꼬리로 옮긴다.

하는 일:
    1. 새 컴포넌트 세 개와 시험 하나를 템플릿에 복사한다(assets/one-row-header/).
    2. Header.tsx 의 탭 줄·언어 목록·검색칸을 걷어 내고 한 줄 배치를 끼운다.
    3. Footer.tsx 에 주문조회·통화·언어를 넣는다.
    4. 베이스 레이아웃의 꼬리에 필요한 값을 넘긴다.
    5. main.css 에 판이 열렸을 때의 머리 바탕 규칙을 더한다.

기본 템플릿의 코드에서 정해 둔 표식 문장을 찾아 그 사이를 갈아 끼운다. 표식이 없거나 둘 이상이면
아무 파일도 고치지 않고 멈춘다(기본 템플릿이 달라졌다는 뜻이다). 이미 적용한 템플릿은 건드리지 않는다.

사용법:
    python tools/apply_header.py <템플릿 폴더> [--dry-run]

적용한 뒤에는 베이스 레이아웃을 다시 굽고(layout:decompile --sync) 빌드한다.
종료 코드: 적용했거나 이미 적용돼 있으면 0, 적용할 수 없으면 1.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ASSET_DIR = Path(__file__).resolve().parents[1] / "assets" / "one-row-header"
FRAGMENT_FILE = "fragments.txt"
FRAGMENT_MARK = "@@@@ "
COMPONENT_DIR = Path("src/components/composite")
NEW_COMPONENTS = ("HeaderMegaMenu.tsx", "LanguageMenu.tsx", "headerMenuModel.ts")
NEW_TESTS = ("headerMenuModel.test.ts",)
HEADER_FILE = COMPONENT_DIR / "Header.tsx"
FOOTER_FILE = COMPONENT_DIR / "Footer.tsx"
LAYOUT_FILE = Path("layouts/_user_base.g7.html")
STYLE_FILE = Path("src/styles/main.css")
APPLIED_SIGN = "HeaderMegaMenu"

# 기본 템플릿 Header.tsx 의 표식 문장 — (걷어 낼 구간의 첫 문장, 구간 바로 뒤에 남길 문장)
HEAD_RETURN = "  return (\n    <HeaderBasic"
HEAD_DOC = (" * @see 화면 구성:", "// G7Core.t() 번역 함수 참조")
HEAD_MENU_TYPES = ("/**\n * 헤더 메뉴 항목", "interface HeaderProps {")
HEAD_STATE = ("  const [showMoreBoards,", "  // 메뉴 겹침 —")
HEAD_MENU_RENDER = ("  // 경로 매칭 헬퍼 함수", "  const handleLogout = async")
HEAD_LANGUAGE = ("  // 언어 메뉴가 열린 뒤", HEAD_RETURN)
HEAD_ACTIONS = ("            {/* 다크모드 전환", "            {/* 언어 선택 —")
HEAD_MEMBER = ("            {/* 사용자 메뉴 —", '            ) : (\n              <Div className="flex items-center gap-1.5 whitespace-nowrap">')
HEAD_DROPPED_ARGS = ("  maxVisibleBoards = 5,\n", "  availableLocales = [],\n")

FOOT_IMPORT_AFTER = "import { Span } from '../basic/Span';\n"
FOOT_PROPS_BEFORE = "  /** 추가 CSS 클래스 */\n  className?: string;\n  /** 레이아웃 편집기 식별 속성(data-editor-*) — 시각적 루트에 spread */\n  editorAttrs?: Record<string, unknown>;\n}\n\n/** 푸터에 싣는 사업자 정보"
FOOT_ARGS_BEFORE = "  className = '',\n  editorAttrs,\n}) => {\n"
FOOT_POWERED_BY = (
    "          {showPoweredBy && (\n"
    '            <P className="text-sm text-muted" data-testid="footer-powered-by">\n'
    "              {t('footer.powered_by')}\n"
    "            </P>\n"
    "          )}\n"
)
LAYOUT_FOOTER_ATTR = 'documentAvailability="{{pageAvailability?.data?.items ?? null}}"'


class ApplyError(Exception):
    """적용할 수 없을 때 던진다."""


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


def find_once(text: str, marker: str, label: str) -> int:
    """표식 문장의 위치를 돌려준다. 없거나 둘 이상이면 멈춘다."""
    count = text.count(marker)
    if count != 1:
        first_line = marker.strip().splitlines()[0]
        raise ApplyError(f"{label}: 표식 문장이 {count}번 나옵니다(1번이어야 함): {first_line!r}")
    return text.index(marker)


def span(text: str, markers: tuple, label: str) -> tuple:
    """(시작, 끝) 위치 — 첫 표식부터 둘째 표식 바로 앞까지."""
    start = find_once(text, markers[0], label)
    end = find_once(text, markers[1], label)
    if end <= start:
        raise ApplyError(f"{label}: 표식 문장의 순서가 바뀌었습니다")
    return start, end


def replace_span(text: str, markers: tuple, replacement: str, label: str) -> str:
    start, end = span(text, markers, label)
    return text[:start] + replacement + text[end:]


def insert_before(text: str, marker: str, addition: str, label: str) -> str:
    position = find_once(text, marker, label)
    return text[:position] + addition + text[position:]


def rewrite_header(source: str, fragments: dict) -> str:
    """Header.tsx 를 한 줄 배치로 바꾼 글을 돌려준다."""
    label = "Header.tsx"
    action_start, action_end = span(source, HEAD_ACTIONS, label)
    member_start, member_end = span(source, HEAD_MEMBER, label)
    actions = source[action_start:action_end].rstrip()
    member = source[member_start:member_end].rstrip()

    # 그리는 부분(return 부터 끝까지)은 통째로 새로 쓰고, 그 앞의 준비 부분만 구간별로 갈아 끼운다
    setup = replace_span(source, HEAD_LANGUAGE, "", label)
    setup = setup[: find_once(setup, HEAD_RETURN, label)]
    setup = replace_span(setup, HEAD_MENU_RENDER, fragments["EFFECTS"] + "\n" + fragments["SEARCH_HANDLER"] + "\n", label)
    setup = replace_span(setup, HEAD_STATE, fragments["STATE"] + "\n", label)
    setup = replace_span(setup, HEAD_MENU_TYPES, "", label)
    setup = replace_span(setup, HEAD_DOC, fragments["DIAGRAM"] + "\n", label)
    for argument in HEAD_DROPPED_ARGS:
        find_once(setup, argument, label)
        setup = setup.replace(argument, "")

    render = fragments["RENDER_HEAD"] + actions + "\n\n" + member + "\n" + fragments["GUEST"].rstrip("\n") + "\n" + fragments["RENDER_TAIL"]
    return setup + render


def rewrite_footer(source: str, fragments: dict) -> str:
    """Footer.tsx 에 주문조회·통화·언어를 넣은 글을 돌려준다."""
    label = "Footer.tsx"
    position = find_once(source, FOOT_IMPORT_AFTER, label) + len(FOOT_IMPORT_AFTER)
    text = source[:position] + fragments["FOOTER_IMPORTS"] + source[position:]
    text = insert_before(text, FOOT_PROPS_BEFORE, fragments["FOOTER_PROPS"], label)
    position = find_once(text, FOOT_ARGS_BEFORE, label)
    text = text[:position] + fragments["FOOTER_ARGS"] + FOOT_ARGS_BEFORE + fragments["FOOTER_SETUP"] + text[position + len(FOOT_ARGS_BEFORE):]
    position = find_once(text, FOOT_POWERED_BY, label)
    return text[:position] + fragments["FOOTER_UTILITIES"] + text[position + len(FOOT_POWERED_BY):]


def rewrite_layout(source: str, fragments: dict) -> str:
    """베이스 레이아웃의 꼬리에 언어·쇼핑몰·로그인 값을 넘긴다."""
    position = find_once(source, LAYOUT_FOOTER_ATTR, "_user_base.g7.html") + len(LAYOUT_FOOTER_ATTR)
    return source[:position] + fragments["LAYOUT_ATTRS"].rstrip("\n") + source[position:]


def rewrite_style(source: str, fragments: dict) -> str:
    return source.rstrip("\n") + "\n\n" + fragments["CSS"]


REWRITES = (
    (HEADER_FILE, rewrite_header),
    (FOOTER_FILE, rewrite_footer),
    (LAYOUT_FILE, rewrite_layout),
    (STYLE_FILE, rewrite_style),
)


def is_applied(template: Path) -> bool:
    header = template / HEADER_FILE
    return header.is_file() and APPLIED_SIGN in header.read_text(encoding="utf-8")


def plan(template: Path, fragments: dict) -> dict:
    """고칠 파일의 새 내용을 모두 만든다. 하나라도 만들 수 없으면 아무것도 쓰기 전에 멈춘다."""
    planned: dict = {}
    for relative, rewrite in REWRITES:
        target = template / relative
        if not target.is_file():
            raise ApplyError(f"파일이 없습니다: {relative.as_posix()}")
        planned[relative] = rewrite(target.read_text(encoding="utf-8"), fragments)
    return planned


def apply_one_row_header(template: Path, asset_dir: Path = ASSET_DIR, dry_run: bool = False) -> list:
    """템플릿에 한 줄 머리를 적용하고 바뀐 파일 목록(템플릿 기준 경로)을 돌려준다. 이미 적용돼 있으면 빈 목록."""
    if not (template / "template.json").is_file():
        raise ApplyError(f"템플릿 폴더가 아닙니다(template.json 없음): {template}")
    if is_applied(template):
        return []
    planned = plan(template, load_fragments(asset_dir))
    copies = [(asset_dir / name, COMPONENT_DIR / name) for name in NEW_COMPONENTS]
    copies += [(asset_dir / name, COMPONENT_DIR / "__tests__" / name) for name in NEW_TESTS]
    changed = [relative.as_posix() for relative in planned] + [relative.as_posix() for _, relative in copies]
    if dry_run:
        return changed
    for relative, content in planned.items():
        (template / relative).write_text(content, encoding="utf-8", newline="\n")
    for source, relative in copies:
        (template / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, template / relative)
    return changed


def use_utf8_output() -> None:
    """Windows 콘솔(cp949)에서도 한글 출력이 깨지지 않게 한다."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="복제한 그누보드7 사용자 템플릿의 머리를 한 줄로 바꾼다.")
    parser.add_argument("template", help="템플릿 폴더")
    parser.add_argument("--dry-run", action="store_true", help="바뀔 파일만 알리고 쓰지 않는다")
    use_utf8_output()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        changed = apply_one_row_header(Path(args.template), dry_run=args.dry_run)
    except ApplyError as error:
        print(f"적용하지 못했습니다. {error}", file=sys.stderr)
        return 1
    if not changed:
        print("이미 한 줄 머리가 적용돼 있습니다. 바꾼 것이 없습니다.")
        return 0
    print("바뀔 파일:" if args.dry_run else "바꾼 파일:")
    for name in changed:
        print(f"  {name}")
    if not args.dry_run:
        print("다음: 베이스 레이아웃을 다시 굽고(layout:decompile <레이아웃> --sync) 빌드한다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
