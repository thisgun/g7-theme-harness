"""복제한 그누보드7 사용자 템플릿에 히어로 글이 잘리거나 스크롤되지 않고 화살표에 닿지 않게 하는 덮기 CSS 를 넣는다.

히어로 확장은 배너 높이를 그림 비율로만 정하고 넘치는 글을 상자 안에서 스크롤시킨다. 폭 768~1400px 에서 흔히 생긴다.
확장은 고치지 않고 템플릿의 덮기 CSS 로 「배너가 글 높이만큼 늘어나게」 한다. 넘김 화살표가 글에 겹치는 폭(1024~1303px)에서는 화살표를 좁힌다.
머리가 겹치는 밝은 배너(tone light)에서는 흰 화살표와 점이 묻히므로 짙게 바꾼다.

하는 일:
    1. src/styles/overrides/sirsoft-hero_section.css 끝에 표식으로 감싼 구간을 넣는다(assets/hero/hero-fit.css). 파일이 없으면 만든다.
       이미 있는 구간은 지금의 자산으로 갈아 끼운다. 구간 밖(단추 색, 글꼴)은 그대로 둔다.
    2. template.json 의 extension_css_overrides 에 선언이 없으면 더한다.

vite.config.ts 가 덮기 파일을 dist/ 로 옮기지 않으면 넣은 CSS 가 화면에 실리지 않으므로 알린다(고치는 법은 authoring 4절).

사용법:
    python tools/apply_hero.py <템플릿 폴더> [--dry-run]

여러 번 돌려도 된다. 적용한 뒤에는 빌드한다. 종료 코드: 적용했거나 이미 같으면 0, 적용할 수 없으면 1.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from apply_header import MARK_BEGIN, ApplyError, append_marked, marked, replace_marked, use_utf8_output

ASSET_FILE = Path(__file__).resolve().parents[1] / "assets" / "hero" / "hero-fit.css"
TARGET = "sirsoft-hero_section"
STYLE_FILE = Path("src/styles/overrides") / f"{TARGET}.css"
MANIFEST_FILE = Path("template.json")
BUILD_FILE = Path("vite.config.ts")
STYLE_MARK = "hero-fit"
DECLARATION = {"target": TARGET, "targetVersion": "^1.0", "path": f"dist/css/overrides/{TARGET}.css"}


def fit_style(source: str) -> str:
    """덮기 CSS 에 지금의 구간을 넣거나 갈아 끼운 글을 돌려준다."""
    rules = ASSET_FILE.read_text(encoding="utf-8")
    if MARK_BEGIN.format(name=STYLE_MARK) in source:
        return replace_marked(source, STYLE_MARK, rules, STYLE_FILE.name)
    return append_marked(source, STYLE_MARK, rules) if source.strip() else marked(STYLE_MARK, rules)


def declare_override(manifest: dict) -> dict:
    """확장 CSS 덮기 선언이 있는 선언 파일 내용을 돌려준다(이미 있으면 그대로)."""
    declared = manifest.get("extension_css_overrides", [])
    if any(item.get("target") == TARGET for item in declared):
        return manifest
    return {**manifest, "extension_css_overrides": [*declared, DECLARATION]}


def plan_hero(template: Path) -> dict:
    """바꿔 쓸 파일과 새 내용을 돌려준다. 이미 지금의 자산과 같으면 빈 사전이다."""
    if not (template / MANIFEST_FILE).is_file():
        raise ApplyError(f"템플릿 폴더가 아닙니다(template.json 없음): {template}")
    style_path = template / STYLE_FILE
    style = style_path.read_text(encoding="utf-8") if style_path.is_file() else ""
    fitted = fit_style(style)
    manifest = json.loads((template / MANIFEST_FILE).read_text(encoding="utf-8"))
    declared = declare_override(manifest)
    planned = {STYLE_FILE: fitted} if fitted != style else {}
    if declared != manifest:
        planned = {**planned, MANIFEST_FILE: json.dumps(declared, ensure_ascii=False, indent=4) + "\n"}
    return planned


def ships_overrides(template: Path) -> bool:
    """빌드 설정이 덮기 파일을 dist/ 로 옮기는가."""
    path = template / BUILD_FILE
    return path.is_file() and "overrides" in path.read_text(encoding="utf-8")


def apply_hero(template: Path, dry_run: bool = False) -> list:
    """덮기 CSS 와 선언을 넣고 바뀐 파일 목록(템플릿 기준 경로)을 돌려준다."""
    planned = plan_hero(template)
    if not dry_run:
        for relative, content in planned.items():
            (template / relative).parent.mkdir(parents=True, exist_ok=True)
            (template / relative).write_text(content, encoding="utf-8", newline="\n")
    return [relative.as_posix() for relative in planned]


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="히어로 글이 잘리거나 스크롤되지 않게 하는 덮기 CSS 를 넣는다.")
    parser.add_argument("template", type=Path, help="템플릿 폴더")
    parser.add_argument("--dry-run", action="store_true", help="바뀔 파일만 알리고 쓰지 않는다")
    use_utf8_output()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        changed = apply_hero(args.template, dry_run=args.dry_run)
    except ApplyError as error:
        print(f"적용하지 못했습니다. {error}", file=sys.stderr)
        return 1
    if changed:
        print("바뀔 파일:" if args.dry_run else "바꾼 파일:")
        print("\n".join(f"  {name}" for name in changed))
    else:
        print("지금의 자산과 같습니다. 바꾼 것이 없습니다.")
    if not ships_overrides(args.template):
        print("주의: vite.config.ts 가 덮기 파일을 dist/ 로 옮기지 않습니다. authoring 4절의 3번을 먼저 하세요.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
