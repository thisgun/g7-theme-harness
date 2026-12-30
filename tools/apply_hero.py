"""복제한 그누보드7 사용자 템플릿에 히어로 글이 잘리거나 스크롤되지 않고 화살표에 닿지 않게 하는 덮기 CSS 를 넣는다.

히어로 확장은 배너 높이를 그림 비율로만 정하고 넘치는 글을 상자 안에서 스크롤시킨다. 폭 768~1400px 에서 흔히 생긴다.
확장은 고치지 않고 템플릿의 덮기 CSS 로 「배너가 글 높이만큼 늘어나게」 한다. 넘김 화살표가 글에 겹치는 폭(1024~1303px)에서는 화살표를 좁힌다.
머리가 겹치는 밝은 배너(tone light)에서는 흰 화살표와 점이 묻히므로 짙게 바꾼다.
휴대폰에서는 글이 길어져도 그림의 사진 칸(위 41%) 위로 올라가지 않게 배너를 늘린다.

하는 일:
    1. src/styles/overrides/sirsoft-hero_section.css 끝에 표식으로 감싼 구간을 넣는다(assets/hero/hero-fit.css 와 hero-stack.css). 파일이 없으면 만든다.
       테마의 CSS 가 휴대폰 글 자리나 배너 높이를 스스로 정했으면 hero-stack.css 는 빼고 알린다(두 규칙이 겹치면 배너가 지나치게 길어진다).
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
import re
import sys
from pathlib import Path

from apply_header import MARK_BEGIN, ApplyError, append_marked, marked, replace_marked, use_utf8_output
from layered_rules import HARNESS_BLOCK, STYLES, clean, css_blocks, declared_properties

ASSET_FILE = Path(__file__).resolve().parents[1] / "assets" / "hero" / "hero-fit.css"
STACK_FILE = ASSET_FILE.with_name("hero-stack.css")
TARGET = "sirsoft-hero_section"
STYLE_FILE = Path("src/styles/overrides") / f"{TARGET}.css"
MANIFEST_FILE = Path("template.json")
BUILD_FILE = Path("vite.config.ts")
STYLE_MARK = "hero-fit"
DECLARATION = {"target": TARGET, "targetVersion": "^1.0", "path": f"dist/css/overrides/{TARGET}.css"}
# 넓은 화면만 고르는 규칙을 가려낸다 — 확장은 폭 768px 부터 휴대폰 모양을 떼어 낸다
PHONE_LIMIT_PX = 768
REM_PX = 16
MIN_WIDTH = re.compile(r"(?:min-width\s*:|width\s*>=?)\s*([\d.]+)(px|r?em)|([\d.]+)(px|r?em)\s*<=?\s*width")
WIDE_VARIANT = re.compile(r"@variant\s+(?:md|lg|xl|2xl)\b")
NEGATED = re.compile(r"\bnot\b")
CHOICE = re.compile(r":(?:is|where)\(([^()]*)\)")
NOT_MOBILE = ":not(.hs-slider--mobile)"
NOT_MOBILE_MARK = ".g7-not-mobile"
IMPORTANT = re.compile(r"\s*!\s*important", re.I)
SLIDER_ROOT = re.compile(r"\.hs-slider(?:--[\w-]+)?(?![\w-])")  # 배너 자체. 안쪽 부품(.hs-slider__eyebrow)은 아니다
TEXT_BAND = re.compile(r"\.hs-slider__text(?![\w-])")  # 글 띠. 안쪽 상자(.hs-slider__textbox)는 아니다
OTHER_SHAPE = re.compile(r"(?<!:not\()\.hs-slider--(?:promo|skeleton)\b")  # 새 규칙이 걸리지 않는 모양
TEXT_PLACE = {"padding-top", "padding-bottom", "padding-block-start", "padding-block-end"}
BANNER_HEIGHT = {"aspect-ratio", "height", "min-height", "max-height"}


def starts_wide(query: str) -> bool:
    """이 조건 하나가 폭 768px 이상에서만 맞는가."""
    if NEGATED.search(query):
        return False
    found = (match.groups() for match in MIN_WIDTH.finditer(query))
    widths = (float(a or b) * (1 if (a_unit or b_unit) == "px" else REM_PX) for a, a_unit, b, b_unit in found)
    return max(widths, default=0) >= PHONE_LIMIT_PX


def is_wide_only(at_rules: tuple) -> bool:
    """이 @ 머리말들이 휴대폰 폭을 빼는가. 겹친 머리말은 하나만 빼도 되고, 쉼표(또는)로 이은 조건은 모두 빼야 한다."""
    return any(WIDE_VARIANT.match(rule) or all(map(starts_wide, rule.split(","))) for rule in at_rules)


def plain_selectors(css: str) -> str:
    """판정에 걸리는 의사 클래스를 푼다 — css_blocks 는 괄호 속을 지운다. `:is(.a, .b)` 는 한 마디로 이어 붙인다."""
    return CHOICE.sub(lambda match: re.sub(r"[\s,]+", "", match.group(1)), css.replace(NOT_MOBILE, NOT_MOBILE_MARK))


def places_text(selector: str, properties: set) -> bool:
    """이 규칙이 휴대폰 배너의 글 자리(글 상자의 위아래 여백)나 배너 높이(밑받침 칸)를 정하는가."""
    if NOT_MOBILE_MARK in selector or OTHER_SHAPE.search(selector):
        return False
    target = selector.split()[-1]
    if TEXT_BAND.search(target):
        return bool(properties & TEXT_PLACE)
    return "::before" in target and bool(SLIDER_ROOT.search(target)) and bool(properties & BANNER_HEIGHT)


def places_mobile_text(template: Path) -> bool:
    """테마의 CSS(하네스 구간 밖)가 휴대폰 배너의 글 자리를 스스로 정했는가."""
    for path in sorted((template / STYLES).rglob("*.css")):
        source = HARNESS_BLOCK.sub("", path.read_text(encoding="utf-8"))
        for at_rules, selectors, body in css_blocks(IMPORTANT.sub("", plain_selectors(clean(source)))):
            properties = set().union(*declared_properties(body).values())
            if not is_wide_only(at_rules) and any(places_text(selector, properties) for selector in selectors):
                return True
    return False


def fit_style(source: str, stack: bool = True) -> str:
    """덮기 CSS 에 지금의 구간을 넣거나 갈아 끼운 글을 돌려준다. stack 이면 휴대폰에서 글을 사진 칸 아래에 두는 규칙까지 넣는다."""
    rules = ASSET_FILE.read_text(encoding="utf-8") + (STACK_FILE.read_text(encoding="utf-8") if stack else "")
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
    fitted = fit_style(style, stack=not places_mobile_text(template))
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
    if places_mobile_text(args.template):
        print("참고: 이 테마는 휴대폰 배너의 글 자리나 높이를 스스로 정해, 글을 사진 칸 아래에 두는 규칙을 넣지 않았습니다. 창 폭 320px 에서 글이 사진에 걸치지 않는지 확인하세요.")
    if not ships_overrides(args.template):
        print("주의: vite.config.ts 가 덮기 파일을 dist/ 로 옮기지 않습니다. authoring 4절의 3번을 먼저 하세요.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
