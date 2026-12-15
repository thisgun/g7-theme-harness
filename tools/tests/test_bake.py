"""bake 의 동작 시험 — 가짜 그누보드7 뿌리와 테마를 만들고, 굽기 명령은 정해 둔 출력을 돌려주는 가짜로 바꾼다."""

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bake  # noqa: E402

# 그누보드7 굽기 명령(layout:decompile --sync)이 실제로 내는 끝줄들
BAKED = "완료 — 파일 1개, 실패 0개, 경고 있는 파일 0개.\n굽기 — 생성 0개, 갱신 1개, 무변경 0개.\n"
UNCHANGED = "완료 — 파일 1개, 실패 0개, 경고 있는 파일 0개.\n굽기 — 생성 0개, 갱신 0개, 무변경 1개.\n"
WARNED = (
    "x.g7.html (3행 7열): Div 는 자식으로 SubPageHeader 를 받도록 선언되지 않았습니다. [nesting_violation]\n"
    "✓ x.g7.html (경고 1건)\n"
    "완료 — 파일 1개, 실패 0개, 경고 있는 파일 1개.\n굽기 — 생성 0개, 갱신 1개, 무변경 0개.\n"
)
FAILED = (
    "x.g7.html (3행 3열): 한 태그 앞에 주석을 둘 이상 쓸 수 없습니다. 하나의 <!-- --> 안에 줄바꿈으로 쓰세요. [consecutive_comments]\n\n"
    "완료 — 파일 1개, 실패 1개, 경고 있는 파일 0개.\n굽기 — 생성 0개, 갱신 0개, 무변경 0개.\n"
)
MIX = "(135행 5열): portable 프리셋과 mobile/tablet 프리셋을 함께 썼습니다 — 범위가 겹쳐 예측이 어렵습니다. [responsive_breakpoint_mix]"
# 실제 명령은 줄마다 색 코드를 붙인다
COLORED_WARNED = (
    f"\x1b[33mC:\\g7\\templates/_bundled/acme-shop/layouts/home.g7.html {MIX}\x1b[39m\n"
    "\x1b[32m✓\x1b[39m C:\\g7\\templates/_bundled/acme-shop/layouts/home.g7.html \x1b[33m(경고 1건)\x1b[39m\n\n"
    "\x1b[32m완료 — 파일 1개, 실패 0개, 경고 있는 파일 1개.\x1b[39m\n"
    "\x1b[32m굽기 — 생성 0개, 갱신 0개, 무변경 1개.\x1b[39m\n"
)


def write(path: Path, text: str = "<partial/>\n") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def theme(tmp_path: Path) -> Path:
    g7 = tmp_path / "g7"
    write(g7 / "artisan", "<?php\n")
    root = g7 / "templates" / "_bundled" / "acme-shop"
    for name in ("home", "partials/shop/_cart_item", "partials/mypage/_tabs"):
        source = write(root / "layouts" / f"{name}.g7.html")
        pair = write(root / "layouts" / f"{name}.json", "{}")
        older = source.stat().st_mtime - 60
        os.utime(pair, (older, older))
    return root


def runner(outputs: dict):
    """파일 이름 끝 → (종료 코드, 출력). 부른 파일을 차례로 남긴다."""
    called = []

    def run(_g7: Path, relative: str):
        called.append(relative)
        for ending, result in outputs.items():
            if relative.endswith(ending):
                return result
        return 0, BAKED

    run.called = called
    return run


def test_bakes_every_layout_newer_than_its_pair_and_sorts_the_results(theme):
    run = runner({"_cart_item.g7.html": (1, FAILED), "_tabs.g7.html": (0, WARNED), "home.g7.html": (0, UNCHANGED)})

    results = bake.bake(theme, run=run)

    assert sorted(run.called) == [
        "templates/_bundled/acme-shop/layouts/home.g7.html",
        "templates/_bundled/acme-shop/layouts/partials/mypage/_tabs.g7.html",
        "templates/_bundled/acme-shop/layouts/partials/shop/_cart_item.g7.html",
    ]
    states = {result.name: result.state for result in results}
    assert states == {
        "layouts/home.g7.html": bake.UNCHANGED,
        "layouts/partials/mypage/_tabs.g7.html": bake.WARNED,
        "layouts/partials/shop/_cart_item.g7.html": bake.FAILED,
    }
    failed = next(result for result in results if result.state == bake.FAILED)
    assert failed.reasons == ["(3행 3열): 한 태그 앞에 주석을 둘 이상 쓸 수 없습니다. 하나의 <!-- --> 안에 줄바꿈으로 쓰세요. [consecutive_comments]"]


def test_reasons_are_read_from_the_coloured_output_of_the_real_command():
    assert bake.judge(0, COLORED_WARNED) == (bake.WARNED, [MIX])


def test_unchanged_layout_gets_its_pair_time_refreshed_so_it_is_not_asked_again(theme):
    source = theme / "layouts" / "home.g7.html"
    pair = theme / "layouts" / "home.json"

    bake.bake(theme, files=["layouts/home.g7.html"], run=runner({"home.g7.html": (0, UNCHANGED)}))

    assert pair.stat().st_mtime >= source.stat().st_mtime
    run = runner({})
    bake.bake(theme, run=run)
    assert not any(called.endswith("home.g7.html") for called in run.called)


def test_layouts_baked_after_their_last_edit_are_left_alone(theme):
    source = theme / "layouts" / "home.g7.html"
    newer = source.stat().st_mtime + 60
    os.utime(theme / "layouts" / "home.json", (newer, newer))
    run = runner({})

    bake.bake(theme, run=run)

    assert not any(called.endswith("home.g7.html") for called in run.called)


def test_named_files_and_all_override_the_newer_rule(theme):
    run = runner({})
    for pair in (theme / "layouts").rglob("*.json"):
        os.utime(pair, None)

    assert [r.name for r in bake.bake(theme, files=["layouts/home.g7.html"], run=run)] == ["layouts/home.g7.html"]
    assert len(bake.bake(theme, every=True, run=runner({}))) == 3


def test_main_lists_failures_last_and_exits_with_one(theme, capsys):
    bake_run = runner({"_cart_item.g7.html": (1, FAILED)})

    code = bake.main([str(theme)], run=bake_run)

    out = capsys.readouterr().out
    assert code == 1
    assert out.rstrip().splitlines()[-1].startswith("실패 1개")
    assert out.index("[consecutive_comments]") > out.index("구움 2개")


def test_theme_outside_a_g7_install_is_refused(tmp_path, capsys):
    root = tmp_path / "acme-shop"
    write(root / "layouts" / "home.g7.html")

    assert bake.main([str(root)], run=runner({})) == 2
    assert "그누보드7" in capsys.readouterr().err
