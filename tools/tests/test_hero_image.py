"""hero_image 시험 — 단색·반반 색 그림을 사진 대신 넣고 결과 그림의 칸마다 색을 본다."""

import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hero_image as hi  # noqa: E402

TINT = (44, 16, 18)
PHOTO = (210, 190, 60)
TOLERANCE = 6


def close(actual, expected) -> bool:
    return all(abs(a - e) <= TOLERANCE for a, e in zip(actual, expected))


def photo_file(tmp_path: Path, size=(1024, 576), color=PHOTO, name="photo.jpg") -> Path:
    path = tmp_path / name
    Image.new("RGB", size, color).save(path, quality=95)
    return path


def split_photo(tmp_path: Path) -> Path:
    """왼쪽 절반 빨강, 오른쪽 절반 파랑인 4:1 그림 — 두 칸보다 가로로 길어 가로 초점이 자를 자리를 정한다."""
    image = Image.new("RGB", (2400, 600), (220, 30, 30))
    image.paste((30, 30, 220), (1200, 0, 2400, 600))
    path = tmp_path / "split.png"
    image.save(path)
    return path


def make(tmp_path: Path, photo: Path, *args: str) -> tuple:
    code = hi.main([str(photo), str(tmp_path / "out" / "slide"), "--color", "#2c1012", *args])
    assert code == 0
    # 바로 읽어 둔다 — Image.open 은 픽셀을 늦게 읽어, 같은 이름으로 다시 만들면 앞의 결과가 덮인다
    return tuple(Image.open(tmp_path / "out" / f"slide-{kind}.jpg").convert("RGB") for kind in ("pc", "mobile"))


def test_makes_pc_and_mobile_at_the_banner_sizes(tmp_path):
    pc, mobile = make(tmp_path, photo_file(tmp_path))

    assert pc.size == (1920, 640)
    assert mobile.size == (750, 1000)


def test_pc_shades_only_the_text_side_and_leaves_the_photo_bright(tmp_path):
    pc, _ = make(tmp_path, photo_file(tmp_path))
    rgb = pc.convert("RGB")

    assert close(rgb.getpixel((100, 400)), TINT)
    assert close(rgb.getpixel((int(1920 * 0.29), 400)), TINT)
    assert close(rgb.getpixel((int(1920 * 0.85), 400)), PHOTO)
    middle = rgb.getpixel((int(1920 * 0.50), 400))
    assert not close(middle, TINT) and not close(middle, PHOTO)


def test_pc_lays_a_band_under_the_header_and_nothing_darker(tmp_path):
    pc, _ = make(tmp_path, photo_file(tmp_path))
    rgb = pc.convert("RGB")
    x = int(1920 * 0.85)

    assert sum(rgb.getpixel((x, 2))) < sum(rgb.getpixel((x, 400)))
    assert close(rgb.getpixel((x, hi.TOP_BAND + 10)), PHOTO)


def test_mobile_keeps_the_photo_on_top_and_the_text_area_solid(tmp_path):
    _, mobile = make(tmp_path, photo_file(tmp_path))
    rgb = mobile.convert("RGB")

    assert close(rgb.getpixel((375, 250)), PHOTO)
    assert close(rgb.getpixel((375, hi.MOB_TEXT_TOP)), TINT)
    assert close(rgb.getpixel((375, 990)), TINT)


def test_text_on_the_right_mirrors_the_wide_layout(tmp_path):
    pc, mobile = make(tmp_path, photo_file(tmp_path), "--text-side", "right")
    rgb = pc.convert("RGB")

    assert close(rgb.getpixel((1820, 400)), TINT)
    assert close(rgb.getpixel((int(1920 * 0.15), 400)), PHOTO)
    assert close(mobile.convert("RGB").getpixel((375, 250)), PHOTO)


def test_focus_picks_which_part_of_the_photo_stays_in_the_frame(tmp_path):
    photo = split_photo(tmp_path)

    right_pc, right_mobile = make(tmp_path, photo, "--focus", "1,0.5")
    left_pc, left_mobile = make(tmp_path, photo, "--focus", "0,0.5")

    photo_start = 1920 - round(1920 * hi.PHOTO_SHARE)
    assert right_pc.getpixel((photo_start + 700, 400))[2] > 150
    assert left_pc.getpixel((photo_start + 700, 400))[0] > 150
    assert right_mobile.getpixel((40, 250))[2] > 150
    assert left_mobile.getpixel((700, 250))[0] > 150


def test_output_stays_under_the_banner_upload_limit(tmp_path):
    make(tmp_path, photo_file(tmp_path))

    for name in ("slide-pc.jpg", "slide-mobile.jpg"):
        assert (tmp_path / "out" / name).stat().st_size <= hi.MAX_BYTES


@pytest.mark.parametrize(
    "args",
    [
        ["--color", "2c1012"],
        ["--color", "#2c10"],
        ["--color", "#2c1012", "--focus", "1.2,0.5"],
        ["--color", "#2c1012", "--focus", "half"],
        ["--color", "#2c1012", "--text-side", "center"],
    ],
)
def test_bad_options_stop_without_writing(tmp_path, args, capsys):
    photo = photo_file(tmp_path)

    code = hi.main([str(photo), str(tmp_path / "out" / "slide"), *args])

    assert code != 0
    assert not (tmp_path / "out" / "slide-pc.jpg").exists()


def test_missing_photo_is_reported(tmp_path, capsys):
    code = hi.main([str(tmp_path / "none.jpg"), str(tmp_path / "slide"), "--color", "#2c1012"])

    assert code == 1
    assert "사진" in capsys.readouterr().err


DRAWN = """<style>body { margin: 0; background: #fbfaf3; } i { position: absolute; left: 60%; top: 0; width: 40%; height: 100%; background: #1f4d3a; }
@media (max-width: 750px) { i { left: 0; width: 100%; height: 40%; } }</style><i></i>"""


def test_draws_both_pictures_from_a_page_when_the_hero_has_no_photo(tmp_path):
    pytest.importorskip("playwright.sync_api")
    page = tmp_path / "hero.html"
    page.write_text(DRAWN, encoding="utf-8")

    assert hi.main([str(page), str(tmp_path / "out" / "slide")]) == 0

    with Image.open(tmp_path / "out" / "slide-pc.jpg") as pc, Image.open(tmp_path / "out" / "slide-mobile.jpg") as mobile:
        assert pc.size == (3840, 1280) and mobile.size == (1500, 2000)
        assert close(pc.getpixel((400, 600)), (251, 250, 243)) and close(pc.getpixel((3400, 600)), (31, 77, 58))
        assert close(mobile.getpixel((700, 200)), (31, 77, 58)) and close(mobile.getpixel((700, 1800)), (251, 250, 243))


def test_a_photo_still_needs_its_color(tmp_path, capsys):
    assert hi.main([str(photo_file(tmp_path)), str(tmp_path / "slide")]) == 1
    assert "--color" in capsys.readouterr().err


def test_says_which_page_file_is_missing(tmp_path, capsys):
    assert hi.main([str(tmp_path / "none.html"), str(tmp_path / "slide")]) == 1
    assert "none.html" in capsys.readouterr().err


FADING = """<style>body {{ margin: 0; background: #fff; }} svg {{ display: block; width: 100%; height: 640px; }}</style>
<svg viewBox="0 0 100 100" preserveAspectRatio="none"><rect width="50" height="100" fill="#000" opacity="0">
<animate attributeName="opacity" from="0" to="1" begin="0.2s" dur="2s" fill="freeze"/></rect>{}</svg>"""
SPINNING = '<rect x="60" width="10" height="100" fill="#f00"><animate attributeName="x" values="60;90;60" dur="4s" repeatCount="indefinite"/></rect>'


@pytest.mark.parametrize("extra", ["", SPINNING])
def test_a_shape_that_appears_once_is_drawn_after_it_has_appeared(tmp_path, extra):
    pytest.importorskip("playwright.sync_api")
    page = tmp_path / "hero.html"
    page.write_text(FADING.format(extra), encoding="utf-8")

    assert hi.main([str(page), str(tmp_path / "slide")]) == 0

    with Image.open(tmp_path / "slide-pc.jpg") as pc:
        assert close(pc.getpixel((800, 600)), (0, 0, 0))
