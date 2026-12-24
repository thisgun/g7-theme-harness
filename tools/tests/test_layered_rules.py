"""layered_rules 의 동작 시험 — 층 안에서 부품의 유틸리티 클래스에 지는 규칙만 찾는다."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_theme as ck  # noqa: E402
import layered_rules as lr  # noqa: E402
from test_check_theme import CSS, KEEP_ALL, keys, pair, write  # noqa: E402, F401

MAIN = Path("src/styles/main.css")
CARD = """const Card = ({ className }: Props) => {
  const [open, setOpen] = useState<boolean>(false);
  const cardClassName = `g7-product-card block w-full ${className}`;
  return (
    <Button onClick={() => setOpen(!open)} className={cardClassName}>
      <Div className="g7-product-card-media relative aspect-square rounded-lg" />
      <Div className="g7-product-card-body pt-3 pb-1">
        <H3 className="mt-1 text-sm font-normal line-clamp-2 text-gray-900 dark:text-white">{name}</H3>
        <Div className={`mt-2 flex ${wide ? 'gap-2' : 'gap-1'} flex-wrap`}>{price}</Div>
      </Div>
      <Div data-card-actions="" className="absolute right-2 aspect-square border shadow-sm" />
      <Input type="text" className="w-full" />
    </Button>
  );
};
"""


BUTTON = "const baseClasses = ['inline-flex items-center justify-center', extra].join(' ');\nexport const Button = () => <button className={baseClasses} />;\n"


def lost(root: Path, css: str) -> list:
    write(root / "src/components/basic/Button.tsx", BUTTON)
    write(root / "src/components/composite/ProductCard.tsx", CARD)
    write(root / MAIN, CSS + KEEP_ALL + css)
    return lr.lost_rules(root, "")


@pytest.mark.parametrize(("rule", "prop"), [
    (".best .g7-product-card-media { aspect-ratio: 4 / 5; }", "aspect-ratio"),
    (".best .g7-product-card-body { padding: 1rem; }", "padding"),
    (".best .g7-product-card-body h3 { font-size: 1.1rem; }", "font-size"),
    (".best .g7-product-card-body h3:hover { color: red; }", "color"),
    (".best .g7-product-card-body > .flex-wrap { margin-top: 1rem; }", "margin-top"),
    (".best .g7-product-card { display: flex; }", "display"),
    (".best [data-card-actions] { right: auto; }", "right"),
    (".best .g7-product-card-body h3 { @apply text-lg; }", "font-size"),
    # 카드 전체에 거는 규칙, 이름표 하나만 고른 규칙
    (".best .g7-product-card { align-items: stretch; }", "align-items"),
    (".best .g7-product-card-body h3 { overflow: visible; }", "overflow"),
    (".best [data-card-actions] { box-shadow: none; }", "box-shadow"),
    (".best [data-card-actions] { border: 0; }", "border"),
    (".best { .g7-product-card-media { aspect-ratio: 4 / 5; } }", "aspect-ratio"),
    (".best .g7-product-card-body { & h3 { font-size: 1.1rem; } }", "font-size"),
    ("@media (min-width: 768px) { .best .g7-product-card-media { border-radius: 0; } }", "border-radius"),
])
def test_a_layered_rule_that_loses_to_a_utility_is_found(pair, rule, prop):  # noqa: F811
    found = lost(pair[0], f"@layer components {{ {rule} }}")

    assert len(found) == 1
    assert found[0].startswith("src/styles/main.css 의 .best ") and f"({prop})" in found[0]


@pytest.mark.parametrize("css", [
    "@layer components { .g7-product-card-media { aspect-ratio: 4 / 5; } }",
    "@layer components { [data-card-actions] { aspect-ratio: auto; } }",
    "@layer components.shop { .best .g7-product-card-media { aspect-ratio: 4 / 5; } }",
    # 같은 이름표에 층 밖의 규칙이 따로 있어도 층 안의 규칙은 진다
    ".g7-product-card-media { outline: 0; } @layer components { .best .g7-product-card-media { aspect-ratio: 4 / 5; } }",
    ".g7-product-card:hover { box-shadow: none; } @layer components { .best .g7-product-card { display: block; } }",
])
def test_every_way_of_writing_a_layered_rule_is_read(pair, css):  # noqa: F811
    assert len(lost(pair[0], css)) == 1


@pytest.mark.parametrize("css", [
    # 층 밖에 두면 유틸리티를 이긴다
    ".best .g7-product-card-media { aspect-ratio: 4 / 5; }",
    # 유틸리티가 정하지 않은 속성은 층 안에서도 듣는다
    "@layer components { .best .g7-product-card-media { outline: 1px solid; } }",
    "@layer components { .best .g7-product-card-body { padding-left: 1rem; } }",
    # 층 안의 !important 는 유틸리티를 이긴다
    "@layer components { .best .g7-product-card-media { aspect-ratio: 4 / 5 !important; } }",
    # 내 구역의 클래스는 내가 단 유틸리티에 지는 것이 정상이다
    "@layer components { .best-title { font-size: 2rem; } .best h3 { font-size: 2rem; } }",
    # 가상 요소는 다른 상자다
    "@layer components { .best .g7-product-card-media::after { aspect-ratio: 1; } }",
    # 변수는 유틸리티와 부딪치지 않는다
    "@layer components { .best .g7-product-card { --gap: 1rem; } }",
    # 값이 다른 속성 선택자와, 어느 요소인지 알 수 없는 마지막 마디는 묻지 않는다
    "@layer base { form input[type='radio'] { width: 20px; } }",
    "@layer components { .best .g7-product-card-body :first-child { padding-top: 0; } }",
    "@layer components { .best .g7-product-card-body :where(p, span) { padding-top: 0; } }",
    "/* @layer components { .best .g7-product-card-media { aspect-ratio: 4 / 5; } } */",
])
def test_rules_that_take_effect_are_left_alone(pair, css):  # noqa: F811
    assert lost(pair[0], css) == []


def test_rules_that_came_with_the_base_template_are_not_reported(pair):  # noqa: F811
    root, _ = pair
    css = "@layer components { .best .g7-product-card-media { aspect-ratio: 4 / 5; } }"
    lost(root, css)

    assert lr.lost_rules(root, css) == []


def test_classes_the_base_stylesheet_owns_are_meant_to_yield(pair):  # noqa: F811
    # .g7-product-card-media 를 원본 스타일시트가 정했다면 .card, .btn 처럼 유틸리티에 양보하는 것이 뜻한 바다
    root, _ = pair
    lost(root, "@layer components { .best .g7-product-card-media { aspect-ratio: 4 / 5; } }")

    assert lr.lost_rules(root, "@layer components { .g7-product-card-media { color: red; } }") == []


def test_theme_check_warns_with_the_way_to_fix_it(pair):  # noqa: F811
    root, base = pair
    lost(root, "@layer components { .best .g7-product-card-media { aspect-ratio: 4 / 5; } }")

    found = [item for item in ck.run_checks(root, base) if item.key == "layer-loses"]

    assert keys(found) == ["layer-loses"]
    assert found[0].level == ck.WARNING
    assert "@layer" in found[0].message and "밖" in found[0].message
