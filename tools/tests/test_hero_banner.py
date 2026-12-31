"""hero_banner 의 요청 본문 조립과 입력 검증 시험(네트워크를 부르지 않는다)."""

import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hero_banner as hb  # noqa: E402

SPEC = {"position": "home_hero", "image": "a.jpg", "title": {"ko": "제목", "en": "Title"}}


def test_rejects_spec_without_korean_title():
    with pytest.raises(hb.HeroError):
        hb.validate_spec({**SPEC, "title": {"en": "Title"}})


def test_turning_a_banner_off_keeps_its_text_and_drops_fields_the_api_does_not_take():
    current = {"id": 7, "position": "home_hero", "title": {"ko": "제목"}, "title_color": "#111111", "is_active": True, "status": "active", "images": [1], "revision": 3}

    payload = hb.carry_over(current, is_active=False)

    assert payload == {"position": "home_hero", "title": {"ko": "제목"}, "title_color": "#111111", "is_active": False}


def test_rejects_unknown_width():
    with pytest.raises(hb.HeroError):
        hb.validate_spec({**SPEC, "settings": {"width": "wide"}})


def test_payload_fills_required_fields_with_plugin_defaults():
    payload = hb.build_banner_payload(SPEC, "key", 7)

    assert payload["pc_image_id"] == 7
    assert payload["temp_key"] == "key"
    assert payload["display_period"] == "always"
    assert payload["title_color"] == "#FFFFFF"
    assert payload["description_visible"] is False
    assert payload["presentation"] == {"tone": "dark", "overlay": "none"}


def test_payload_carries_text_position_only_when_given():
    payload = hb.build_banner_payload({**SPEC, "text_pc_y": 50, "description": {"ko": "설명"}}, "key", 1)

    assert payload["presentation"]["text_pc_y"] == 50
    assert "text_pc_x" not in payload["presentation"]
    assert payload["description_visible"] is True


def test_text_box_width_is_for_wide_screens_and_phones_get_the_full_width():
    # 「설명이 길면 text_width 50~60」을 따르면 휴대폰에서도 글 상자가 절반 폭이 되어 제목이 좁게 세 줄로 꺾였다
    payload = hb.build_banner_payload({**SPEC, "text_width": 48}, "key", 1)
    assert payload["presentation"]["text_width"] == 48
    assert payload["presentation"]["text_width_mobile"] == 100

    chosen = hb.build_banner_payload({**SPEC, "text_width": 48, "text_width_mobile": 80}, "key", 1)
    assert chosen["presentation"]["text_width_mobile"] == 80
    assert "text_width_mobile" not in hb.build_banner_payload(SPEC, "key", 1)["presentation"]


@pytest.mark.parametrize("change, named", [
    ({"eyebrow": {"ko": "머리글", "en": "x" * 51}}, "eyebrow.en"),
    ({"title": {"ko": "가" * 101}}, "title.ko"),
    ({"button_text": {"ko": "가" * 31}}, "button_text.ko"),
    ({"text_width": 20}, "text_width"),
])
def test_rejects_copy_and_widths_the_plugin_would_refuse_before_sending(change, named):
    with pytest.raises(hb.HeroError, match=named.replace(".", r"\.")):
        hb.validate_spec({**SPEC, **change})


def test_light_tone_defaults_to_dark_text_and_eyebrow_gets_a_color():
    payload = hb.build_banner_payload({**SPEC, "tone": "light", "eyebrow": {"ko": "머리글"}}, "key", 1)

    assert payload["title_color"] == "#111827"
    assert payload["eyebrow_visible"] is True
    assert payload["eyebrow_color"] == "#111827"


def test_explicit_colors_win_over_tone_defaults():
    payload = hb.build_banner_payload({**SPEC, "tone": "light", "title_color": "#8A4F30"}, "key", 1)

    assert payload["title_color"] == "#8A4F30"
    assert payload["eyebrow_visible"] is False


def test_text_payload_for_update_carries_no_image_fields():
    payload = hb.build_text_payload({**SPEC, "text_width": 55})

    assert "temp_key" not in payload
    assert "pc_image_id" not in payload
    assert payload["title"] == SPEC["title"]
    assert payload["presentation"]["text_width"] == 55


def test_payload_includes_mobile_image_only_when_uploaded():
    assert "mobile_image_id" not in hb.build_banner_payload(SPEC, "key", 7)
    assert hb.build_banner_payload(SPEC, "key", 7, 9)["mobile_image_id"] == 9


def test_format_rows_shows_id_position_status_and_title():
    rows = [{"id": 3, "position": "home_hero", "status": "active", "title_localized": "제목"}]

    assert hb.format_rows(rows) == ["3\thome_hero\tactive\t제목"]
    assert hb.format_rows([]) == ["등록된 배너가 없습니다"]


def test_update_and_create_need_a_spec_file(capsys):
    assert hb.main(["--update", "3"]) == 1
    assert "명세 파일" in capsys.readouterr().err
    assert hb.main([]) == 1
    assert "명세 파일" in capsys.readouterr().err


def test_delete_and_list_need_credentials_but_no_spec(capsys, monkeypatch):
    for name in hb.ENV_NAMES:
        monkeypatch.delenv(name, raising=False)

    assert hb.main(["--delete", "3"]) == 1
    assert "환경 변수" in capsys.readouterr().err
    assert hb.main(["--list"]) == 1
    assert "환경 변수" in capsys.readouterr().err


def test_settings_payload_keeps_current_values_and_overrides_requested_ones():
    current = {"autoplay": True, "interval_seconds": 5, "effect": "slide", "width": "content", "max_height_pc": None}

    payload = hb.build_settings_payload(current, {"width": "full", "header_overlay": True, "unknown": 1})

    assert payload == {"autoplay": True, "interval_seconds": 5, "effect": "slide", "width": "full", "header_overlay": True}


HOME = {"key": "home_hero", "settings": {"autoplay": True, "interval_seconds": 5, "width": "content", "header_overlay": False, "max_height_pc": None}}


class FakeClient:
    """위치 설정 조회에 HOME 을 돌려주고, 보낸 요청을 남긴다."""

    def __init__(self):
        self.sent = []

    def send_json(self, method, path, payload=None):
        self.sent.append((method, path, payload))
        return {"data": {"positions": [HOME]}} if method == "GET" else {"data": {}}


class PagedClient:
    """배너 목록을 한 쪽에 per_page 개씩 나눠 돌려준다(플러그인 API 와 같은 pagination 모양)."""

    def __init__(self, total, per_page=20):
        self.rows = [{"id": n, "position": "home_hero", "status": "inactive", "title_localized": f"배너 {n}"} for n in range(1, total + 1)]
        self.per_page = per_page
        self.paths = []

    def send_json(self, method, path, payload=None):
        self.paths.append(path)
        query = parse_qs(urlsplit(path).query)
        page = int(query.get("page", ["1"])[0])
        rows = [row for row in self.rows if row["position"] == query.get("position", ["home_hero"])[0]]
        last = max(1, -(-len(rows) // self.per_page))
        start = (page - 1) * self.per_page
        return {"data": {"data": rows[start:start + self.per_page], "pagination": {"current_page": page, "last_page": last}}}


@pytest.mark.parametrize("total", [0, 20, 22, 45])
def test_list_reads_every_page(total):
    client = PagedClient(total)

    rows = hb.list_banners(client, [HOME])

    assert [row["id"] for row in rows] == list(range(1, total + 1))
    assert len(client.paths) == max(1, -(-total // 20))


def test_list_includes_banners_outside_the_home_position():
    client = PagedClient(2)
    client.rows = [*client.rows, {"id": 9, "position": "shop_hero", "status": "active", "title_localized": "가게"}]

    rows = hb.list_banners(client, [HOME, {"key": "shop_hero", "settings": {}}])

    assert [row["id"] for row in rows] == [1, 2, 9]


def test_list_shows_each_position_with_its_settings():
    assert hb.format_position_settings([HOME]) == [
        "위치 설정",
        "home_hero\tautoplay=true interval_seconds=5 width=content header_overlay=false",
    ]


def test_changing_position_settings_reports_the_values_before_the_change():
    client = FakeClient()

    result = hb.change_settings(client, "home_hero", {"width": "full", "header_overlay": True})

    assert result["settings_before"] == {"width": "content", "header_overlay": False}
    assert client.sent[-1] == (
        "PUT",
        f"{hb.PLUGIN_API}/position-settings/home_hero",
        {"autoplay": True, "interval_seconds": 5, "width": "full", "header_overlay": True},
    )


def test_settings_given_on_the_command_line_are_read_as_their_types():
    pairs = ["width=content", "header_overlay=false", "interval_seconds=7", "effect=fade"]

    assert hb.parse_setting_pairs(pairs) == {"width": "content", "header_overlay": False, "interval_seconds": 7, "effect": "fade"}


@pytest.mark.parametrize("pairs", [["height=10"], ["width=wide"], ["width"], []])
def test_unknown_or_malformed_settings_are_refused(pairs):
    with pytest.raises(hb.HeroError):
        hb.parse_setting_pairs(pairs)


def test_find_position_settings_raises_for_unregistered_position():
    with pytest.raises(hb.HeroError):
        hb.find_position_settings([{"key": "shop_hero", "settings": {}}], "home_hero")


def test_dry_run_prints_payload_without_credentials(tmp_path, capsys, monkeypatch):
    for name in hb.ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    (tmp_path / "a.jpg").write_bytes(b"x")
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(SPEC), encoding="utf-8")

    code = hb.main([str(spec_path), "--dry-run"])

    assert code == 0
    assert json.loads(capsys.readouterr().out)["position"] == "home_hero"


def slide_specs(tmp_path: Path, count: int, missing: int | None = None) -> list:
    """장마다 그림 파일과 명세 하나 — missing 번째 장은 그림 파일을 만들지 않는다."""
    paths = []
    for n in range(1, count + 1):
        if n != missing:
            (tmp_path / f"{n}.jpg").write_bytes(b"x")
        path = tmp_path / f"slide{n}.json"
        path.write_text(json.dumps({**SPEC, "image": f"{n}.jpg", "title": {"ko": f"{n}장"}}), encoding="utf-8")
        paths.append(str(path))
    return paths


def test_several_slides_are_registered_in_the_order_given(tmp_path, capsys, monkeypatch):
    # 시안의 히어로가 여러 장이면 장마다 배너 하나 — 방문자 화면은 등록 순서대로 넘긴다
    registered = []
    monkeypatch.setattr(hb, "connect", lambda: "client")
    monkeypatch.setattr(hb, "register", lambda client, spec, spec_dir: registered.append(spec["title"]["ko"]) or {"banner_id": len(registered)})

    assert hb.main(slide_specs(tmp_path, 3)) == 0

    assert registered == ["1장", "2장", "3장"]
    assert "3장 등록" in capsys.readouterr().out


def test_no_slide_is_registered_when_any_slide_is_broken(tmp_path, capsys, monkeypatch):
    registered = []
    monkeypatch.setattr(hb, "connect", lambda: "client")
    monkeypatch.setattr(hb, "register", lambda client, spec, spec_dir: registered.append(spec) or {})

    assert hb.main(slide_specs(tmp_path, 3, missing=2)) == 1

    assert registered == []
    assert "이미지 파일이 없습니다" in capsys.readouterr().err


def test_update_and_dry_run_with_several_specs(tmp_path, capsys, monkeypatch):
    for name in hb.ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    paths = slide_specs(tmp_path, 2)

    assert hb.main([*paths, "--update", "3"]) == 1
    assert "하나만" in capsys.readouterr().err
    assert hb.main([*paths, "--dry-run"]) == 0
    assert [item["title"]["ko"] for item in json.loads(capsys.readouterr().out)] == ["1장", "2장"]


def test_dry_run_with_update_only_prints_and_never_connects(tmp_path, capsys, monkeypatch):
    # 미리 보기는 --update 와 함께 줘도 아무것도 보내지 않는다
    monkeypatch.setattr(hb, "connect", lambda: (_ for _ in ()).throw(AssertionError("connected")))

    assert hb.main([*slide_specs(tmp_path, 1), "--update", "3", "--dry-run"]) == 0

    assert json.loads(capsys.readouterr().out)["title"]["ko"] == "1장"


def test_main_fails_when_image_file_is_missing(tmp_path, capsys):
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(SPEC), encoding="utf-8")

    code = hb.main([str(spec_path)])

    assert code == 1
    assert "이미지 파일이 없습니다" in capsys.readouterr().err


class MediaClient:
    """이미지·영상 올리기에 번호를 차례로 주고, 배너 조회에는 준 media_type 을 돌려준다."""

    def __init__(self, media_type="image", is_active=True, period=None):
        self.period = period or {"display_period": "always", "starts_at_local": None, "ends_at_local": None}
        self.media_type = media_type
        self.is_active = is_active
        self.uploads = []
        self.saved = None

    def request(self, method, path, body=None, content_type="", timeout=0):
        text = body.decode("latin-1")
        read = lambda name: text.split(f'name="{name}"\r\n\r\n')[1].split("\r\n")[0]  # noqa: E731
        self.uploads.append((read("kind"), read("device"), read("temp_key")))
        return {"data": {"id": len(self.uploads)}}

    def send_json(self, method, path, payload=None):
        if method == "GET":
            return {"data": {"position": "home_hero", "media_type": self.media_type, "is_active": self.is_active, **self.period}}
        self.saved = payload
        return {"data": {"id": 9}}


VIDEO_SPEC = {**SPEC, "image_mobile": "b.jpg", "video": "a.mp4", "video_mobile": "b.webm"}


@pytest.fixture
def media_dir(tmp_path):
    for name in ("a.jpg", "b.jpg", "a.mp4", "b.webm"):
        (tmp_path / name).write_bytes(b"x")
    return tmp_path


def test_video_is_uploaded_with_its_poster_images_under_one_key(media_dir):
    client = MediaClient()

    hb.register(client, VIDEO_SPEC, media_dir)

    assert [upload[:2] for upload in client.uploads] == [("image", "pc"), ("image", "mobile"), ("video", "pc"), ("video", "mobile")]
    assert {upload[2] for upload in client.uploads} == {client.saved["temp_key"]}
    assert client.saved["media_type"] == "video"
    assert (client.saved["pc_image_id"], client.saved["mobile_image_id"]) == (1, 2)
    assert (client.saved["pc_video_id"], client.saved["mobile_video_id"]) == (3, 4)


@pytest.mark.parametrize("media_type", ["image", "video"])
def test_updating_the_copy_keeps_the_banner_an_image_or_a_video_as_it_was(media_dir, media_type):
    # 문구만 고쳤는데 media_type 을 늘 image 로 보내 영상 배너가 멈춘 그림이 됐다
    client = MediaClient(media_type)

    hb.update(client, 9, SPEC, media_dir)

    assert client.saved["media_type"] == media_type
    assert not [key for key in client.saved if key.endswith(("_image_id", "_video_id"))]
    assert client.uploads == []


@pytest.mark.parametrize("is_active", [True, False])
@pytest.mark.parametrize("flags", [{}, {"with_image": True}, {"with_video": True}, {"no_video": True}])
def test_updating_a_banner_leaves_it_on_or_off_as_it_was(media_dir, is_active, flags):
    # 꺼 둔 배너의 문구를 고치면 다시 켜져 방문자에게 보였다
    client = MediaClient("video", is_active)

    result = hb.update(client, 9, VIDEO_SPEC, media_dir, **flags)

    assert client.saved["is_active"] is is_active
    assert result["is_active"] is is_active


RANGE = {"display_period": "range", "starts_at_local": "2027-01-02T09:30", "ends_at_local": "2027-02-01T00:00"}


@pytest.mark.parametrize("change", [
    lambda client, folder: hb.update(client, 9, SPEC, folder),
    lambda client, folder: hb.set_active(client, 9, False),
    lambda client, folder: hb.set_active(client, 9, True),
])
def test_a_banner_with_a_period_keeps_its_dates(media_dir, change):
    # 고치면 「항상 노출」이 되어 끝난 행사가 계속 보였고, 켜고 끄기는 날짜가 빠졌다고 거부됐다
    client = MediaClient(period=RANGE)

    change(client, media_dir)

    sent = (client.saved["display_period"], client.saved["starts_at"], client.saved["ends_at"])
    assert sent == ("range", "2027-01-02T09:30", "2027-02-01T00:00")


def test_a_banner_without_a_period_stays_always_on_show(media_dir):
    client = MediaClient()

    hb.update(client, 9, SPEC, media_dir)

    assert client.saved["display_period"] == "always"
    assert "starts_at" not in client.saved


def test_replacing_the_video_keeps_the_images_and_drops_an_old_phone_video(media_dir):
    client = MediaClient("video")

    hb.update(client, 9, {**SPEC, "video": "a.mp4"}, media_dir, with_video=True)

    assert client.uploads[0][:2] == ("video", "pc")
    assert client.saved["media_type"] == "video"
    # 휴대폰 영상을 적지 않았으면 전의 휴대폰 영상(다른 장면)을 남기지 않고 PC 영상을 쓴다
    assert client.saved["mobile_video_id"] is None
    assert "pc_image_id" not in client.saved


def test_removing_the_video_turns_the_banner_back_into_an_image(media_dir):
    client = MediaClient("video")

    hb.update(client, 9, SPEC, media_dir, no_video=True)

    assert (client.saved["media_type"], client.saved["pc_video_id"], client.saved["mobile_video_id"]) == ("image", None, None)


@pytest.mark.parametrize("change, message", [
    ({"video": "a.mov"}, "MP4"),
    ({"video": None}, "video_mobile"),
    ({"video": "none.mp4"}, "영상 파일이 없습니다"),
])
def test_wrong_videos_stop_before_anything_is_sent(media_dir, capsys, monkeypatch, change, message):
    monkeypatch.setattr(hb, "connect", lambda: (_ for _ in ()).throw(AssertionError("connected")))
    (media_dir / "a.mov").write_bytes(b"x")
    path = media_dir / "spec.json"
    path.write_text(json.dumps({**VIDEO_SPEC, **change}), encoding="utf-8")

    assert hb.main([str(path)]) == 1

    assert message in capsys.readouterr().err


def test_a_video_over_the_plugin_limit_stops_before_upload(media_dir, monkeypatch):
    monkeypatch.setattr(hb, "MAX_VIDEO_BYTES", 0)

    with pytest.raises(hb.HeroError, match="30MB"):
        hb.video_paths(VIDEO_SPEC, media_dir)


@pytest.mark.parametrize("flags, message", [
    (["--with-video"], "--update"),
    (["--update", "3", "--with-video"], "video"),
    (["--update", "3", "--with-video", "--no-video"], "함께"),
])
def test_video_flags_that_make_no_sense_are_refused(media_dir, capsys, monkeypatch, flags, message):
    monkeypatch.setattr(hb, "connect", lambda: (_ for _ in ()).throw(AssertionError("connected")))
    path = media_dir / "spec.json"
    path.write_text(json.dumps(SPEC), encoding="utf-8")

    assert hb.main([str(path), *flags]) == 1

    assert message in capsys.readouterr().err


def test_dry_run_shows_that_the_banner_will_be_a_video(media_dir, capsys):
    path = media_dir / "spec.json"
    path.write_text(json.dumps(VIDEO_SPEC), encoding="utf-8")

    assert hb.main([str(path), "--dry-run"]) == 0

    assert json.loads(capsys.readouterr().out)["media_type"] == "video"


class TargetClient(PagedClient):
    """게시판 위치에는 공통 배너만 돌려주고, 대상 키를 주면 그 대상의 배너를 돌려준다."""

    def send_json(self, method, path, payload=None):
        url = urlsplit(path)
        if url.path.endswith("/positions/board_hero/placements"):
            page = int(parse_qs(url.query)["page"][0])
            targets = [{"key": "notice", "total": 1}, {"key": "빈 게시판", "total": 0}] if page == 1 else [{"key": "질문&답", "total": 1}]
            return {"data": {"data": targets, "pagination": {"current_page": page, "last_page": 2}}}
        target = parse_qs(url.query).get("target_key", [None])[0]
        kept = self.rows
        self.rows = [row for row in kept if row.get("target_key") == target]
        try:
            return super().send_json(method, path, payload)
        finally:
            self.rows = kept


def test_list_includes_banners_tied_to_one_board():
    client = TargetClient(1)
    common = {"id": 7, "position": "board_hero", "target_key": None, "status": "active", "title_localized": "공통"}
    client.rows = [*client.rows, common, {**common, "id": 8, "target_key": "notice"}, {**common, "id": 9, "target_key": "질문&답"}]

    rows = hb.list_banners(client, [HOME, {"key": "board_hero", "dynamic": True, "settings": {}}])

    assert [row["id"] for row in rows] == [1, 7, 8, 9]
    assert not any("%EB%B9%88" in path for path in client.paths)
    assert [line.split("\t")[1] for line in hb.format_rows(rows)] == ["home_hero", "board_hero", "board_hero/notice", "board_hero/질문&답"]


def test_a_title_with_line_breaks_stays_on_one_row():
    row = {"id": 3, "position": "home_hero", "status": "active", "title_localized": "아침에 받은 딸기로\n만들어요"}

    assert hb.format_rows([row]) == ["3\thome_hero\tactive\t아침에 받은 딸기로 만들어요"]


CHANGES = {
    "delete": ["--delete", "7"],
    "off": ["--off", "7"],
    "on": ["--on", "7"],
    "settings": ["--settings", "home_hero", "width=content"],
}


@pytest.fixture
def never_connects(monkeypatch):
    monkeypatch.setattr(hb, "connect", lambda: (_ for _ in ()).throw(AssertionError("connected")))


@pytest.mark.parametrize("name", [*CHANGES, "list"])
@pytest.mark.parametrize("dry_run_first", [True, False])
def test_dry_run_never_connects_whatever_the_command(name, dry_run_first, never_connects, capsys):
    command = CHANGES.get(name, ["--list"])
    argv = ["--dry-run", *command] if dry_run_first else [*command, "--dry-run"]

    assert hb.main(argv) == 0

    shown = capsys.readouterr().out
    assert "보내지 않았습니다" in shown
    assert name == "list" or command[1] in shown


def test_dry_run_still_refuses_settings_that_would_fail(never_connects, capsys):
    assert hb.main(["--settings", "home_hero", "colour=red", "--dry-run"]) == 1
    assert "colour" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [
    ["--delete", "7", "--off", "8"],
    ["--list", "--delete", "7"],
    ["--on", "7", "--off", "7"],
    ["spec.json", "--update", "3", "--delete", "3"],
])
def test_only_one_command_at_a_time(argv, never_connects, capsys):
    with pytest.raises(SystemExit) as stopped:
        hb.main(argv)

    assert stopped.value.code == 2


@pytest.mark.parametrize("command", [*CHANGES.values(), ["--list"]])
def test_an_update_option_beside_another_command_is_refused(command, never_connects, capsys):
    for option in ("--with-image", "--with-video", "--no-video"):
        assert hb.main([*command, option]) == 1
        assert "--update" in capsys.readouterr().err


@pytest.mark.parametrize("command", [*CHANGES.values(), ["--list"]])
def test_a_spec_beside_a_command_that_ignores_it_is_refused(command, never_connects, capsys):
    assert hb.main(["spec.json", *command]) == 1
    assert "명세" in capsys.readouterr().err
