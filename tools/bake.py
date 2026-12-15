"""테마의 레이아웃(.g7.html)을 그누보드7 굽기 명령으로 구워 짝 .json 을 맞춘다.

사용법:
    python tools/bake.py <g7_path>/templates/_bundled/<식별자>            # 짝보다 늦게 고친 것과 짝이 없는 것
    python tools/bake.py <테마> layouts/home.g7.html layouts/partials/…     # 이 파일들만
    python tools/bake.py <테마> --all                                       # 레이아웃 전부

파일마다 `php artisan layout:decompile <파일> --sync` 를 그누보드7 뿌리에서 돌리고 「구움 / 그대로 / 경고 / 실패」로 나눈다.
굽기 명령은 실패해도 마지막 줄이 「생성 0개, 갱신 0개, 무변경 0개」라 성공처럼 읽히고 짝 .json 은 옛 내용으로 남는다.
그래서 실패와 경고는 이유 줄과 함께 맨 끝에 모아 보이고, 실패가 하나라도 있으면 종료 코드 1 로 끝낸다.
테마는 그누보드7 설치본 안(<뿌리>/templates/_bundled/<식별자>)에 있어야 한다.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from apply_header import use_utf8_output
from check_theme import g7_root

BAKED = "구움"
UNCHANGED = "그대로"
WARNED = "경고"
FAILED = "실패"
STATES = (BAKED, UNCHANGED, WARNED, FAILED)
# 굽기 명령이 문제 하나마다 내는 줄 — 「<파일>.g7.html (3행 3열): 이유 [코드]」
REASON = re.compile(r"\.g7\.html (\(\d+행 \d+열\): .*\[[a-z_]+\])\s*$")
FAIL_COUNT = re.compile(r"실패 (\d+)개")
WARN_COUNT = re.compile(r"경고 있는 파일 (\d+)개")
UNCHANGED_COUNT = re.compile(r"무변경 (\d+)개")
COLOR = re.compile(r"\x1b\[[0-9;]*m")  # 굽기 명령이 줄마다 붙이는 색 코드
TIMEOUT_S = 120


class BakeError(Exception):
    """구울 수 없을 때 던진다."""


@dataclass(frozen=True)
class Result:
    name: str
    state: str
    reasons: list = field(default_factory=list)


def run_decompile(g7: Path, relative: str) -> tuple:
    """그누보드7 뿌리에서 굽기 명령을 돌리고 (종료 코드, 출력)을 돌려준다."""
    try:
        done = subprocess.run(
            ["php", "artisan", "layout:decompile", relative, "--sync"],
            cwd=g7,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_S,
        )
    except FileNotFoundError:
        return 127, "php 를 찾지 못했습니다"
    except subprocess.TimeoutExpired:
        return 124, f"{TIMEOUT_S}초 안에 끝나지 않았습니다"
    return done.returncode, done.stdout + done.stderr


def judge(code: int, output: str) -> tuple:
    """굽기 명령의 결과를 (상태, 이유 줄들)로 나눈다."""
    output = COLOR.sub("", output)
    reasons = [match.group(1) for line in output.splitlines() if (match := REASON.search(line.strip()))]
    if code != 0 or any(int(count) > 0 for count in FAIL_COUNT.findall(output)):
        lines = [line.strip() for line in output.splitlines() if line.strip()]
        return FAILED, reasons or lines[-1:]
    if any(int(count) > 0 for count in WARN_COUNT.findall(output)):
        return WARNED, reasons
    if any(int(count) > 0 for count in UNCHANGED_COUNT.findall(output)):
        return UNCHANGED, []
    return BAKED, []


def pair_of(source: Path) -> Path:
    return source.with_name(source.name.replace(".g7.html", ".json"))


def targets(root: Path, files: list | None, every: bool) -> list:
    """구울 원본 — 준 파일, 모두, 또는 짝이 없거나 짝보다 늦게 고친 것."""
    if files:
        chosen = [root / name for name in files]
        missing = [name for name, path in zip(files, chosen) if not path.is_file() or not path.name.endswith(".g7.html")]
        if missing:
            raise BakeError(f"테마 안의 .g7.html 이 아닙니다: {', '.join(missing)}")
        return chosen
    sources = sorted((root / "layouts").rglob("*.g7.html"))
    if every:
        return sources
    return [s for s in sources if not pair_of(s).is_file() or pair_of(s).stat().st_mtime < s.stat().st_mtime]


def bake(root: Path, files: list | None = None, every: bool = False, run=run_decompile) -> list:
    """원본을 하나씩 굽고 결과 목록을 돌려준다."""
    g7 = g7_root(root)
    if g7 is None:
        raise BakeError(f"그누보드7 설치본 안의 테마가 아닙니다(<뿌리>/templates/_bundled/<식별자> 이고 뿌리에 artisan 이 있어야 함): {root}")
    results = []
    for source in targets(root, files, every):
        state, reasons = judge(*run(g7, source.relative_to(g7).as_posix()))
        if state == UNCHANGED and pair_of(source).is_file():
            # 굽기가 짝이 최신이라고 확인했지만 다시 쓰지 않았다(공백만 바뀐 원본) — 시각만 맞춰 다음에 다시 묻지 않게 한다
            os.utime(pair_of(source))
        results.append(Result(source.relative_to(root).as_posix(), state, reasons))
    return results


def report(results: list) -> str:
    """파일별 줄, 상태별 개수, 경고와 실패의 이유, 마지막에 실패 개수."""
    count = {state: sum(result.state == state for result in results) for state in STATES}
    lines = [f"  {result.state:<3} {result.name}" for result in results]
    lines.append(f"\n구움 {count[BAKED]}개, 그대로 {count[UNCHANGED]}개, 경고 {count[WARNED]}개")
    for state, title in ((WARNED, "경고 — 고친 줄에서 난 것만 고친다(원본에서 온 경고는 둔다)"), (FAILED, "실패 — 짝 .json 은 옛 내용 그대로다")):
        troubled = [result for result in results if result.state == state]
        if troubled:
            lines.append(f"\n{title}")
            for result in troubled:
                lines.append(f"  {result.name}")
                lines.extend(f"    {reason}" for reason in result.reasons)
    failed = count[FAILED]
    lines.append(f"\n실패 {failed}개" + (" — 위 이유를 고치고 다시 돌린다" if failed else ""))
    return "\n".join(lines)


def main(argv: list | None = None, run=run_decompile) -> int:
    parser = argparse.ArgumentParser(description="테마의 레이아웃을 구워 짝 .json 을 맞추고, 실패를 모아 알린다.")
    parser.add_argument("template", help="테마 폴더(<g7_path>/templates/_bundled/<식별자>)")
    parser.add_argument("files", nargs="*", help="테마 기준 경로(layouts/…g7.html). 없으면 짝보다 늦게 고친 것과 짝이 없는 것")
    parser.add_argument("--all", dest="every", action="store_true", help="레이아웃을 전부 굽는다")
    use_utf8_output()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        results = bake(Path(args.template), files=args.files, every=args.every, run=run)
    except BakeError as error:
        print(f"굽지 못했습니다. {error}", file=sys.stderr)
        return 2
    if not results:
        print("구울 레이아웃이 없습니다(모두 짝 .json 보다 먼저 고쳤습니다).")
        return 0
    print(report(results))
    return 1 if any(result.state == FAILED for result in results) else 0


if __name__ == "__main__":
    sys.exit(main())
