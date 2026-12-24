"""복제한 그누보드7 사용자 템플릿의 가로 상품 줄을 PC 에서도 마우스로 끌어 넘길 수 있게 한다.

원본의 상품 줄(인기·신상품·최근 본·관련 상품)은 브라우저 스크롤이라 손가락과 터치패드로는 넘어가지만 마우스로는 끌리지 않는다.
이 도구는 넘기기를 Swiper 에 맡긴다. 카드 폭과 간격, 단추는 그대로다. 끌고 놓은 자리의 링크와 단추는 눌리지 않는다.

하는 일:
    1. 줄을 Swiper 로 넘기는 훅과 줄의 시험을 복사한다(assets/rail/).
    2. ProductRail.tsx 가 그 훅을 쓰게 하고, 시나리오와 컴포넌트 문서를 맞춘다.
    3. package.json 에 swiper 를 더하고, 라이선스 전문(dist/vendor/swiper/)과 LICENSE 의 표에 한 줄을 넣는다.

바꿀 자리의 글이 원본과 다르면 아무 파일도 고치지 않고 멈춘다. 이미 바꾼 자리는 건너뛰므로, 하네스의 자산이 바뀌었을 때도
그대로 다시 돌린다(달라진 파일만 쓴다). apply_body.py 와 순서를 가리지 않는다.

사용법:
    python tools/apply_rail.py <템플릿 폴더> [--dry-run]

적용한 뒤에는 템플릿 폴더에서 `npm install` 을 하고 빌드한다. 종료 코드: 적용했거나 이미 적용돼 있으면 0, 적용할 수 없으면 1.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from apply_header import ApplyError, differs, find_once, load_fragments, read_required, use_utf8_output

ASSET_DIR = Path(__file__).resolve().parents[1] / "assets" / "rail"
SWIPER_VERSION = "14.3.0"
COMPONENT_DIR = Path("src/components/composite")
RAIL_FILE = COMPONENT_DIR / "ProductRail.tsx"
PACKAGE_FILE = Path("package.json")
VENDOR_LICENSE = Path("dist/vendor/swiper") / SWIPER_VERSION / "LICENSE"
APPLIED_SIGN = "useRailSwiper"

# 바꿀 파일과, 그 파일에 쓰는 조각 이름의 앞부분
EDITS = {
    RAIL_FILE: "RAIL ",
    Path("tests/scenarios/shop-product-rail.yaml"): "SCENARIO ",
    Path("docs/components.md"): "DOCS",
    Path("LICENSE"): "LICENSE",
}
COPIES = {
    "useRailSwiper.ts": COMPONENT_DIR / "useRailSwiper.ts",
    "ProductRail.test.tsx": COMPONENT_DIR / "__tests__" / "ProductRail.test.tsx",
    "LICENSE.swiper.txt": VENDOR_LICENSE,
}


def is_applied(template: Path) -> bool:
    rail = template / RAIL_FILE
    return rail.is_file() and APPLIED_SIGN in rail.read_text(encoding="utf-8")


def swap_all(source: str, prefix: str, fragments: dict, label: str) -> str:
    """이름이 prefix 로 시작하는 조각마다 OLD 를 NEW 로 바꾼다. 이미 NEW 인 자리는 건너뛴다."""
    text = source
    for name in (key[: -len(" OLD")] for key in fragments if key.startswith(prefix) and key.endswith(" OLD")):
        old, new = fragments[f"{name} OLD"], fragments[f"{name} NEW"]
        # NEW 가 OLD 를 품은 조각(줄 더하기)도 있어 NEW 부터 찾는다
        if new in text:
            continue
        position = find_once(text, old, label)
        text = text[:position] + new + text[position + len(old):]
    return text


def add_dependency(source: str) -> str:
    """package.json 에 swiper 를 이름 순서에 맞춰 더한다. 들여쓰기와 나머지 내용은 그대로 둔다."""
    package = json.loads(source)
    dependencies = package.get("dependencies", {})
    if dependencies.get("swiper") == SWIPER_VERSION:
        return source
    indent = re.search(r'^( +)"', source, re.M)
    updated = {**package, "dependencies": dict(sorted({**dependencies, "swiper": SWIPER_VERSION}.items()))}
    return json.dumps(updated, ensure_ascii=False, indent=len(indent.group(1)) if indent else 2) + "\n"


def apply_rail(template: Path, asset_dir: Path = ASSET_DIR, dry_run: bool = False) -> list:
    """상품 줄을 바꾸고 바뀐 파일 목록(템플릿 기준 경로)을 돌려준다. 이미 지금의 자산과 같으면 빈 목록."""
    if not (template / "template.json").is_file():
        raise ApplyError(f"템플릿 폴더가 아닙니다(template.json 없음): {template}")
    fragments = load_fragments(asset_dir)
    # 쓸 내용을 모두 만든 뒤에 쓴다 — 자리가 어긋나면 아무것도 바뀌지 않는다
    planned = {
        relative: swap_all(read_required(template, relative), prefix, fragments, relative.name).encode("utf-8")
        for relative, prefix in EDITS.items()
    }
    planned[PACKAGE_FILE] = add_dependency(read_required(template, PACKAGE_FILE)).encode("utf-8")
    copies = {relative: (asset_dir / name).read_bytes() for name, relative in COPIES.items()}
    writes = {relative: content for relative, content in {**copies, **planned}.items() if differs(template / relative, content)}
    if not dry_run:
        for relative, content in writes.items():
            (template / relative).parent.mkdir(parents=True, exist_ok=True)
            (template / relative).write_bytes(content)
    return [relative.as_posix() for relative in writes]


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="상품 줄을 PC 에서도 마우스로 끌어 넘길 수 있게 한다.")
    parser.add_argument("template", help="템플릿 폴더")
    parser.add_argument("--dry-run", action="store_true", help="바뀔 파일만 알리고 쓰지 않는다")
    use_utf8_output()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        changed = apply_rail(Path(args.template), dry_run=args.dry_run)
    except ApplyError as error:
        print(f"적용하지 못했습니다. {error}", file=sys.stderr)
        return 1
    if not changed:
        print("이미 지금의 자산과 같습니다. 바꾼 것이 없습니다.")
        return 0
    print("바뀔 파일:" if args.dry_run else "바꾼 파일:")
    for name in changed:
        print(f"  {name}")
    if not args.dry_run:
        print("다음: 템플릿 폴더에서 npm install 을 하고 빌드한다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
