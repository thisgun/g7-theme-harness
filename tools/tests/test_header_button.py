"""머리 신청 단추의 기본값 검사(header_button.py) 시험."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from header_button import button_problems  # noqa: E402

IDS = {"apply"}


@pytest.mark.parametrize(
    "header",
    [
        {},
        {"cta_label": {}, "cta_href": ""},
        {"cta_label": {"ko": "상담 신청", "en": "Apply"}, "cta_href": "/#apply"},
        {"cta_label": {"ko": "상담 신청"}, "cta_href": "/page/contact"},
        {"cta_label": {"ko": "예약"}, "cta_href": "https://example.com/booking#time"},
        {"cta_label": {"ko": "예약"}, "cta_href": "HTTPS://example.com/booking"},
        # 문서 본문의 id 는 DB 에 있어 화면 원본에서 볼 수 없다
        {"cta_label": {"ko": "문의"}, "cta_href": "/page/contact#form"},
    ],
)
def test_empty_or_complete_buttons_are_fine(header):
    assert button_problems(header, IDS) == []


@pytest.mark.parametrize(
    ("header", "word"),
    [
        ({"cta_label": {"ko": "상담 신청"}, "cta_href": ""}, "주소"),
        ({"cta_label": {"ko": " "}, "cta_href": "/#apply"}, "글"),
        ({"cta_label": {"ko": "전화"}, "cta_href": "tel:02-000-0000"}, "tel:"),
        ({"cta_label": {"ko": "신청"}, "cta_href": "javascript:alert(1)"}, "javascript:"),
        ({"cta_label": {"ko": "신청"}, "cta_href": "//example.com"}, "//example.com"),
        ({"cta_label": {"ko": "신청"}, "cta_href": "#apply"}, "#apply"),
        ({"cta_label": {"ko": "신청"}, "cta_href": "/\\\\example.com"}, "example.com"),
        ({"cta_label": {"ko": "신청"}, "cta_href": " /page/contact"}, "/page/contact"),
        ({"cta_label": {"ko": "신청"}, "cta_href": "/#nowhere"}, "nowhere"),
    ],
)
def test_half_filled_refused_and_dangling_buttons_are_reported(header, word):
    problems = button_problems(header, IDS)

    assert len(problems) == 1 and word in problems[0]
