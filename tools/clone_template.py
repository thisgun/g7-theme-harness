"""그누보드7 사용자 템플릿을 새 식별자로 복제한다.

기본 템플릿 폴더를 통째로 복사하면서 식별자의 모든 표기(kebab, snake, Pascal, camel)를
새 식별자로 바꾼다. 원본 폴더는 건드리지 않는다.

사용법:
    python tools/clone_template.py <원본 폴더> <새 식별자> --name "표시 이름" [--out <부모 폴더>]

예:
    python tools/clone_template.py <G7>/templates/_bundled/sirsoft-basic acme-clinic --name "Clinic"
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

SKIP_DIRS = frozenset({"node_modules", ".git"})
IDENTIFIER_PATTERN = re.compile(r"^[a-z][a-z0-9]*-[a-z][a-z0-9_]*$")
INITIAL_VERSION = "0.1.0"
REMOVED_MANIFEST_KEYS = ("github_url", "github_changelog_url")


class CloneError(Exception):
    """복제를 진행할 수 없을 때 던진다."""


def split_words(identifier: str) -> list:
    """식별자를 단어로 나눈다(하이픈과 밑줄이 모두 경계다)."""
    return [word for word in re.split(r"[-_]", identifier) if word]


def to_pascal(identifier: str) -> str:
    return "".join(word.capitalize() for word in split_words(identifier))


def to_camel(identifier: str) -> str:
    pascal = to_pascal(identifier)
    return pascal[:1].lower() + pascal[1:]


def to_snake(identifier: str) -> str:
    return identifier.replace("-", "_")


def validate_identifier(identifier: str) -> None:
    if not IDENTIFIER_PATTERN.match(identifier):
        raise CloneError(
            f"식별자 형식이 맞지 않습니다: {identifier!r} (vendor-name 형식, 소문자·숫자·밑줄만)"
        )


def build_replacements(old_id: str, new_id: str, new_name: str) -> list:
    """(찾을 말, 바꿀 말) 목록. 긴 표기가 먼저 바뀌도록 길이 순으로 정렬한다."""
    old_vendor, old_rest = old_id.split("-", 1)
    old_title = f"{old_vendor.capitalize()} {to_pascal(old_rest)}"
    pairs = {
        old_id: new_id,
        to_snake(old_id): to_snake(new_id),
        to_pascal(old_id): to_pascal(new_id),
        to_camel(old_id): to_camel(new_id),
        old_title: new_name,
    }
    return sorted(pairs.items(), key=lambda pair: len(pair[0]), reverse=True)


def loose_pattern(identifier: str) -> re.Pattern:
    """대소문자와 구분자(-, _, 공백, 없음)가 달라도 같은 식별자로 보는 패턴."""
    return re.compile("[-_ ]?".join(re.escape(word) for word in split_words(identifier)), re.IGNORECASE)


def rename_identifiers(text: str, replacements: list) -> str:
    """정해진 표기를 먼저 바꾸고, 남은 변형(예: 대소문자가 섞인 Pascal)은 첫 글자에 맞춰 바꾼다."""
    result = text
    for old, new in replacements:
        result = result.replace(old, new)
    if not replacements:
        return result
    old_id, new_id = min(replacements, key=lambda pair: (("-" not in pair[0]), len(pair[0])))

    def fallback(match: re.Match) -> str:
        return to_pascal(new_id) if match.group(0)[0].isupper() else to_camel(new_id)

    return loose_pattern(old_id).sub(fallback, result)


def read_text(path: Path):
    """UTF-8 글이면 내용을, 아니면(이미지·글꼴 등) None 을 돌려준다."""
    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return None


def copy_tree(src: Path, dst: Path, replacements: list) -> int:
    """폴더를 복사하며 글 파일의 식별자를 바꾼다. 바꾼 파일 수를 돌려준다."""
    changed = 0
    for path in sorted(src.rglob("*")):
        relative = path.relative_to(src)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        target = dst / Path(rename_identifiers(relative.as_posix(), replacements))
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        text = read_text(path)
        if text is None:
            shutil.copy2(path, target)
            continue
        renamed = rename_identifiers(text, replacements)
        target.write_bytes(renamed.encode("utf-8"))
        if renamed != text:
            changed += 1
    return changed


def update_manifest(manifest: dict, new_id: str, new_name: str, author: str, today: str) -> dict:
    """template.json 의 새 값을 만든다(입력은 바꾸지 않는다)."""
    updated = {key: value for key, value in manifest.items() if key not in REMOVED_MANIFEST_KEYS}
    updated["identifier"] = new_id
    updated["vendor"] = new_id.split("-", 1)[0]
    updated["name"] = {locale: new_name for locale in manifest.get("locales", ["ko", "en"])}
    updated["version"] = INITIAL_VERSION
    updated["release_date"] = today
    updated["author"] = {"name": author}
    return updated


def write_json(path: Path, data: dict) -> None:
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=4) + "\n").encode("utf-8"))


def read_json(path: Path) -> dict:
    return json.loads(path.read_bytes().decode("utf-8"))


def reset_versions(dst: Path, new_id: str, new_name: str, author: str, today: str) -> None:
    manifest_path = dst / "template.json"
    write_json(manifest_path, update_manifest(read_json(manifest_path), new_id, new_name, author, today))

    package_path = dst / "package.json"
    if package_path.exists():
        write_json(package_path, {**read_json(package_path), "version": INITIAL_VERSION, "author": author})

    lock_path = dst / "package-lock.json"
    if lock_path.exists():
        lock = read_json(lock_path)
        root = {**lock.get("packages", {}).get("", {}), "version": INITIAL_VERSION}
        packages = {**lock.get("packages", {}), "": root}
        write_json(lock_path, {**lock, "version": INITIAL_VERSION, "packages": packages})

    changelog = (
        "# Changelog\n\n"
        f"## [{INITIAL_VERSION}] - {today}\n\n"
        "### Added\n\n"
        "- 기본 사용자 템플릿을 바탕으로 새 템플릿을 만들었다.\n"
    )
    (dst / "CHANGELOG.md").write_bytes(changelog.encode("utf-8"))


def find_leftovers(dst: Path, old_id: str) -> list:
    """옛 식별자가 대소문자·구분자만 바뀐 꼴로 남은 파일(있으면 복제가 불완전하다)."""
    pattern = loose_pattern(old_id)
    found = []
    for path in sorted(dst.rglob("*")):
        if not path.is_file():
            continue
        text = read_text(path)
        if text is not None and pattern.search(text):
            found.append(path.relative_to(dst).as_posix())
    return found


def clone_template(src: Path, parent: Path, new_id: str, new_name: str, author: str) -> dict:
    validate_identifier(new_id)
    if not (src / "template.json").is_file():
        raise CloneError(f"원본에 template.json 이 없습니다: {src}")
    dst = parent / new_id
    if dst.exists():
        raise CloneError(f"대상 폴더가 이미 있습니다: {dst}")

    old_id = read_json(src / "template.json")["identifier"]
    changed = copy_tree(src, dst, build_replacements(old_id, new_id, new_name))
    reset_versions(dst, new_id, new_name, author, date.today().isoformat())
    return {"target": dst, "changed_files": changed, "leftovers": find_leftovers(dst, old_id)}


def parse_args(argv: list) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="그누보드7 사용자 템플릿을 새 식별자로 복제한다.")
    parser.add_argument("source", type=Path, help="원본 템플릿 폴더(template.json 이 있는 곳)")
    parser.add_argument("identifier", help="새 식별자(vendor-name)")
    parser.add_argument("--name", required=True, help="관리 화면에 보일 이름")
    parser.add_argument("--author", default="", help="template.json 의 author.name (기본: 식별자의 vendor)")
    parser.add_argument("--out", type=Path, default=None, help="복제본을 둘 부모 폴더(기본: 원본의 부모)")
    return parser.parse_args(argv)


def main(argv: list | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # Windows 콘솔(cp949)에서도 한글 출력(도움말 포함)이 깨지지 않게
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = parse_args(sys.argv[1:] if argv is None else argv)
    parent = args.out if args.out is not None else args.source.parent
    author = args.author or args.identifier.split("-", 1)[0]
    try:
        result = clone_template(args.source, parent, args.identifier, args.name, author)
    except CloneError as error:
        print(f"복제 실패: {error}", file=sys.stderr)
        return 1
    print(f"복제 완료: {result['target']}")
    print(f"식별자를 바꾼 파일: {result['changed_files']}개")
    if result["leftovers"]:
        print(f"옛 식별자가 남은 파일: {len(result['leftovers'])}개", file=sys.stderr)
        for name in result["leftovers"][:20]:
            print(f"  - {name}", file=sys.stderr)
        return 1
    print("옛 식별자가 남은 파일: 0개")
    return 0


if __name__ == "__main__":
    sys.exit(main())
