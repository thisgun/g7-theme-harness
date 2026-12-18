"""hero_banner 의 요청 본문 조립과 입력 검증 시험(네트워크를 부르지 않는다)."""

import json
import sys
from pathlib import Path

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
        page = int(path.split("page=")[1]) if "page=" in path else 1
        last = max(1, -(-len(self.rows) // self.per_page))
        start = (page - 1) * self.per_page
        return {"data": {"data": self.rows[start:start + self.per_page], "pagination": {"current_page": page, "last_page": last}}}


@pytest.mark.parametrize("total", [0, 20, 22, 45])
def test_list_reads_every_page(total):
    client = PagedClient(total)

    rows = hb.list_banners(client)

    assert [row["id"] for row in rows] == list(range(1, total + 1))
    assert len(client.paths) == max(1, -(-total // 20))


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
