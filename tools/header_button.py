"""머리 신청 단추의 기본값(템플릿 설정 header.cta_label·cta_href)이 화면에 나올 수 있는 값인지 본다.

관리 화면에서 저장하는 값은 코어의 link 칸이 서버에서 거르지만, 테마가 적어 둔 기본값은 그 검증을 거치지 않는다.
check_theme.py 가 부른다.
"""

from __future__ import annotations

import re

OUTSIDE = ("http://", "https://")
# 코어의 link 칸이 거부하는 글자 — 공백과 역슬래시(브라우저가 `/\host` 를 바깥 주소로 읽는다)
REFUSED = re.compile(r"[\s\\]")


def has_text(label: object) -> bool:
    values = label.values() if isinstance(label, dict) else [label]
    return any(isinstance(value, str) and value.strip() for value in values)


def button_problems(header: dict, element_ids: set) -> list:
    """header 구획의 기본값에서 찾은 문제를 문장 목록으로 돌려준다. 단추를 쓰지 않으면(둘 다 빔) 빈 목록."""
    href = str(header.get("cta_href") or "")
    text = has_text(header.get("cta_label"))
    if not href and not text:
        return []
    if not href:
        return ["신청 단추의 글(cta_label)만 있고 주소(cta_href)가 없어 단추가 나오지 않습니다"]
    if not text:
        return ["신청 단추의 주소(cta_href)만 있고 글(cta_label)이 없어 단추가 나오지 않습니다"]
    inside = href.startswith("/") and not href.startswith("//")
    if REFUSED.search(href) or not (inside or href.lower().startswith(OUTSIDE)):
        return [f"신청 단추의 주소는 사이트 안 경로(/page/contact, /#apply)나 http(s) 주소여야 하고 공백과 역슬래시가 없어야 합니다: {href}"]
    # 홈의 구역만 본다 — 문서 본문의 id 는 DB 에 있어 화면 원본에서 볼 수 없다
    if href.startswith("/#") and href[2:] not in element_ids:
        return [f"신청 단추의 구역 주소가 가리키는 id 가 화면 원본에 없습니다: {href}"]
    return []
