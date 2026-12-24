"""hero_video 시험 — 장면을 그림으로 뽑아 배너 그림·글 자리·효과를 보고, 짧은 영상 하나로 파일 형식을 본다."""

import sys
from pathlib import Path

import pytest
from PIL import Image, ImageOps

np = pytest.importorskip("numpy")
av = pytest.importorskip("av")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hero_image as hi  # noqa: E402
import hero_video as hv  # noqa: E402

TINT = (44, 16, 18)
SECONDS = 4.0
DRAWN = [name for name in hv.EFFECTS if name != "none"]


def picture() -> Image.Image:
    """가로·세로로 밝기가 달라지는 중간 밝기 그림 — 자리가 어긋나면 값이 달라진다."""
    across = Image.linear_gradient("L").rotate(90).resize((1600, 900))
    down = Image.linear_gradient("L").resize((1600, 900))
    return Image.merge("RGB", (across, down, ImageOps.invert(across))).point(lambda v: 60 + v // 3)


def scene(kind="pc", **change):
    options = {"color": TINT, "focus": (0.5, 0.5), "text_side": "left", "subject": (0.65, 0.5), "seconds": SECONDS, **change}
    return hv.Scene(picture(), kind, hv.Options(**options))


def difference(a, b) -> float:
    return float(np.abs(a.astype(float) - b.astype(float)).mean())


@pytest.mark.parametrize("kind", ["pc", "mobile"])
@pytest.mark.parametrize("text_side", ["left", "right"])
@pytest.mark.parametrize("effect", hv.EFFECTS)
def test_first_scene_is_the_banner_image(kind, text_side, effect):
    # 그림이 먼저 뜨고 영상으로 바뀐다. 두 장이 다르면 바뀔 때 튄다
    images = hi.compose(picture(), TINT, (0.5, 0.5), text_side)

    first = scene(kind, text_side=text_side, effect=effect).frame(0)

    assert first.shape[:2] == {"pc": (640, 1920), "mobile": (1000, 750)}[kind]
    assert difference(first, np.asarray(images[kind].convert("RGB"))) < 1.5


@pytest.mark.parametrize("effect", hv.EFFECTS)
def test_the_text_area_never_moves(effect):
    # 글이 놓이는 자리에 효과가 지나가면 글이 읽히지 않는다
    pc, mobile = scene(effect=effect), scene("mobile", effect=effect)
    for t in (1.5, 2.5, 3.9):
        assert np.abs(pc.frame(t)[160:, :560].astype(int) - TINT).max() <= 1
        assert np.abs(mobile.frame(t)[hi.MOB_TEXT_TOP:].astype(int) - TINT).max() <= 1


@pytest.mark.parametrize("effect", DRAWN)
def test_each_effect_is_drawn_over_the_photo(effect):
    still, drawn = scene(effect="none"), scene(effect=effect)

    assert np.abs(drawn.frame(2.5).astype(int) - still.frame(2.5)).max() > 12


def test_the_camera_moves_toward_the_subject_and_stays_there():
    pc = scene(effect="none", zoom=0.1)
    x, y = pc.subject_at
    left, top = int(pc.left + x), int(y)
    window = np.s_[top - 8:top + 8, left - 8:left + 8]

    edge = np.s_[300:, -100:]

    assert difference(pc.frame(0)[window], pc.frame(3.9)[window]) < 1.5
    assert difference(pc.frame(0)[edge], pc.frame(3.9)[edge]) > 2


def test_steam_rises_above_the_subject():
    pc, still = scene(effect="steam", subject=(0.7, 0.7)), scene(effect="none", subject=(0.7, 0.7))
    added = np.abs(pc.frame(3).astype(float) - still.frame(3)).mean(axis=2)
    y = int(pc.subject_at[1])

    assert added[:y].sum() > 10 * added[y + 60:].sum()


def test_a_looping_video_ends_where_it_started():
    looped, plain = scene(effect="powder", loop=True), scene(effect="powder")

    def largest(one):
        return np.abs(one.frame(SECONDS).astype(int) - one.frame(0)).max()

    assert largest(looped) <= 2
    assert largest(plain) > 20


def test_scenes_are_the_same_every_time():
    assert np.array_equal(scene(effect="steam").frame(2), scene(effect="steam").frame(2))


def photo_file(tmp_path: Path) -> Path:
    path = tmp_path / "photo.jpg"
    picture().save(path, quality=95)
    return path


def test_writes_silent_h264_files_a_browser_can_start_before_they_finish_loading(tmp_path, capsys):
    prefix = tmp_path / "out" / "slide-1"
    args = [str(photo_file(tmp_path)), str(prefix), "--color", "#2c1012", "--subject", "0.7,0.5"]
    assert hi.main(args[:4]) == 0

    assert hv.main([*args, "--effect", "light", "--seconds", "3"]) == 0

    for name, size in (("pc", (1920, 640)), ("mobile", (750, 1000))):
        path = prefix.with_name(f"slide-1-{name}.mp4")
        with av.open(str(path)) as video:
            stream = video.streams.video[0]
            assert (stream.width, stream.height) == size
            assert (stream.codec_context.name, stream.codec_context.pix_fmt) == ("h264", "yuv420p")
            assert not video.streams.audio
            assert abs(float(stream.duration * stream.time_base) - 3) < 0.1
        head = path.read_bytes()
        assert head.index(b"moov") < head.index(b"mdat")
    assert "다릅니다" not in capsys.readouterr().out


def test_says_when_the_banner_image_does_not_match_the_video(tmp_path, capsys):
    prefix = tmp_path / "slide"
    pc = scene().frame(0)

    assert "없습니다" in hv.compare_with_image(pc, prefix.with_name("slide-pc.jpg"))
    Image.new("RGB", (1920, 640), (200, 200, 200)).save(prefix.with_name("slide-pc.jpg"))
    assert "다릅니다" in hv.compare_with_image(pc, prefix.with_name("slide-pc.jpg"))
    Image.fromarray(pc).save(prefix.with_name("slide-pc.jpg"), quality=95)
    assert hv.compare_with_image(pc, prefix.with_name("slide-pc.jpg")) == ""


@pytest.mark.parametrize("extra, message", [
    (["--effect", "snow"], "--effect"),
    (["--seconds", "60"], "--seconds"),
    (["--zoom", "0.9"], "--zoom"),
    (["--subject", "2,0"], "--subject"),
    (["--color", "red"], "--color"),
])
def test_wrong_values_are_refused(tmp_path, capsys, extra, message):
    code = hv.main([str(photo_file(tmp_path)), str(tmp_path / "x"), "--color", "#2c1012", *extra])

    assert code == 1
    assert message in capsys.readouterr().err


def test_a_page_is_not_a_photo_and_missing_libraries_are_named(tmp_path, capsys, monkeypatch):
    page = tmp_path / "bg.html"
    page.write_text("<p>x</p>", encoding="utf-8")
    assert hv.main([str(page), str(tmp_path / "x"), "--color", "#2c1012"]) == 1
    assert "사진" in capsys.readouterr().err

    monkeypatch.setattr(hv, "av", None)
    assert hv.main([str(photo_file(tmp_path)), str(tmp_path / "x"), "--color", "#2c1012"]) == 1
    assert "pip install numpy av" in capsys.readouterr().err
