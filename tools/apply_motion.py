"""복제한 그누보드7 사용자 템플릿에 움직임(스크롤 등장, 카드 떠오름)을 넣는다.

기본 템플릿의 본문에는 등장 연출이 없다. 이 도구를 돌리면 레이아웃에서 클래스 세 개를 쓸 수 있다.

    g7-reveal        이 요소가 화면에 들어올 때마다(내릴 때도 올릴 때도) 아래에서 떠오른다
    g7-reveal-group  이 요소의 자식들이 저마다 떠오른다
    g7-lift          마우스를 올리면 살짝 떠오른다

하는 일:
    1. 등장 연출 스크립트를 템플릿에 복사한다(assets/motion/scrollReveal.ts → src/support/).
    2. src/index.ts 의 템플릿 초기화에서 그 스크립트를 켠다.
    3. main.css 끝에 움직임 규칙을 더한다(assets/motion/motion.css).

index.ts 의 표식 문장이 없거나 둘 이상이면 아무 파일도 고치지 않고 멈춘다. 이미 적용한 템플릿은 건드리지 않고,
일부만 들어가 있으면 빠진 것만 채운다.

사용법:
    python tools/apply_motion.py <템플릿 폴더> [--dry-run] [--update]

--update 는 이미 넣은 스크립트와 main.css 의 표식 구간을 지금의 자산으로 맞춘다. `--g7-motion-*` 값을 그 구간 안에서
고쳤다면 기본값으로 돌아가므로, 값을 바꿀 때는 구간 밖(뒤)에 `:root { … }` 로 덮어 적는다.

적용한 뒤에는 빌드한다. 종료 코드: 적용했거나 이미 적용돼 있으면 0, 적용할 수 없으면 1.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from apply_header import ApplyError, append_marked, find_once, insert_before, replace_marked, use_utf8_output

ASSET_DIR = Path(__file__).resolve().parents[1] / "assets" / "motion"
SCRIPT_NAME = "scrollReveal.ts"
STYLE_NAME = "motion.css"
SCRIPT_FILE = Path("src/support") / SCRIPT_NAME
ENTRY_FILE = Path("src/index.ts")
STYLE_FILE = Path("src/styles/main.css")
APPLIED_SIGN = "startScrollReveal"
STYLE_SIGN = "@keyframes g7-reveal-in"
STYLE_MARK = "motion"

# 기본 템플릿 index.ts 의 표식 문장
ENTRY_IMPORT_AFTER = "import './styles/main.css';\n"
ENTRY_CALL_BEFORE = "  // ActionDispatcher가 로드될 때까지 대기 후 핸들러 등록\n"
ENTRY_IMPORT = "\n// 스크롤 등장 연출\nimport { startScrollReveal } from './support/scrollReveal';\n"
ENTRY_CALL = "  // 스크롤 등장 연출을 켠다 — 이 템플릿의 화면에서만 켜고(위 가드), 레이아웃 편집기에서는 켜지 않는다\n  startScrollReveal();\n\n"


def rewrite_entry(source: str) -> str:
    """index.ts 에 등장 연출의 import 와 호출을 끼운 글을 돌려준다."""
    label = "index.ts"
    position = find_once(source, ENTRY_IMPORT_AFTER, label) + len(ENTRY_IMPORT_AFTER)
    text = source[:position] + ENTRY_IMPORT + source[position:]
    return insert_before(text, ENTRY_CALL_BEFORE, ENTRY_CALL, label)


def apply_motion(template: Path, asset_dir: Path = ASSET_DIR, dry_run: bool = False, update: bool = False) -> list:
    """템플릿에 움직임을 넣고 바뀐 파일 목록(템플릿 기준 경로)을 돌려준다. 이미 적용돼 있으면 빈 목록.

    세 가지(스크립트, 초기화 호출, 규칙)를 따로 본다. 앞선 실행이 중간에 멈춰 일부만 들어가 있으면 빠진 것만 채운다.
    갱신(update)이면 이미 들어 있는 스크립트와 규칙도 지금의 자산으로 맞춘다.
    """
    if not (template / "template.json").is_file():
        raise ApplyError(f"템플릿 폴더가 아닙니다(template.json 없음): {template}")
    for relative in (ENTRY_FILE, STYLE_FILE):
        if not (template / relative).is_file():
            raise ApplyError(f"파일이 없습니다: {relative.as_posix()}")
    for name in (SCRIPT_NAME, STYLE_NAME):
        if not (asset_dir / name).is_file():
            raise ApplyError(f"하네스의 자산 파일이 없습니다: {name}")
    entry = (template / ENTRY_FILE).read_text(encoding="utf-8")
    style = (template / STYLE_FILE).read_text(encoding="utf-8")
    # 쓸 내용을 모두 만든 뒤에 쓴다 — 표식이 어긋나면 아무것도 바뀌지 않는다
    planned: dict = {}
    if APPLIED_SIGN not in entry:
        planned[ENTRY_FILE] = rewrite_entry(entry)
    rules = (asset_dir / STYLE_NAME).read_text(encoding="utf-8")
    if STYLE_SIGN not in style:
        planned[STYLE_FILE] = append_marked(style, STYLE_MARK, rules)
    elif update and replace_marked(style, STYLE_MARK, rules, "main.css") != style:
        planned[STYLE_FILE] = replace_marked(style, STYLE_MARK, rules, "main.css")
    script = template / SCRIPT_FILE
    # 줄 끝(CRLF·LF)만 다른 스크립트는 같다고 본다 — Windows 에서 저장한 테마를 다시 쓰지 않게
    copy_script = not script.is_file() or (
        update and script.read_bytes().replace(b"\r\n", b"\n") != (asset_dir / SCRIPT_NAME).read_bytes().replace(b"\r\n", b"\n")
    )
    changed = [relative.as_posix() for relative in planned] + ([SCRIPT_FILE.as_posix()] if copy_script else [])
    if dry_run or not changed:
        return changed
    # 스크립트를 먼저 둔다 — index.ts 가 없는 파일을 가져오는 상태로 멈추지 않게
    if copy_script:
        (template / SCRIPT_FILE).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(asset_dir / SCRIPT_NAME, template / SCRIPT_FILE)
    for relative, content in planned.items():
        (template / relative).write_text(content, encoding="utf-8", newline="\n")
    return changed


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="복제한 그누보드7 사용자 템플릿에 움직임을 넣는다.")
    parser.add_argument("template", help="템플릿 폴더")
    parser.add_argument("--dry-run", action="store_true", help="바뀔 파일만 알리고 쓰지 않는다")
    parser.add_argument("--update", action="store_true", help="이미 넣은 스크립트와 규칙도 지금의 자산으로 맞춘다")
    use_utf8_output()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        changed = apply_motion(Path(args.template), dry_run=args.dry_run, update=args.update)
    except ApplyError as error:
        print(f"적용하지 못했습니다. {error}", file=sys.stderr)
        return 1
    if not changed:
        print("지금의 자산과 같습니다. 바꾼 것이 없습니다." if args.update else "이미 움직임이 들어 있습니다. 바꾼 것이 없습니다.")
        return 0
    print("바뀔 파일:" if args.dry_run else "바꾼 파일:")
    for name in changed:
        print(f"  {name}")
    if not args.dry_run:
        print("다음: 홈 조각에 g7-reveal, g7-reveal-group, g7-lift 를 달고 빌드한다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
