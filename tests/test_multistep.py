from collections import Counter

from qadf.dsl import validate_plan
from qadf.multistep import generate


def test_multistep_valid_and_deterministic():
    p = generate()
    tests, problems = validate_plan(p)
    assert not problems and len(tests) == 35
    assert all(t["source"] == "rule-multistep" for t in p["tests"])
    assert generate() == p


def test_every_rule_family_present():
    c = Counter(t["rule"] for t in generate()["tests"])
    assert set(c) == {"S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"}


def test_filter_pair_expected_sets_from_product_table():
    t = next(t for t in generate()["tests"] if t["rule"] == "S5" and "category" in t["steps"][0]["params"]
             and "q" in t["steps"][0]["params"])
    ids = [s["expected"] for s in t["steps"] if s.get("kind") == "contains"]
    assert ids == [1, 7]  # q=kg & fruit → 사과 1kg, 귤 3kg (바나나 제외)


def test_multi_item_uses_three_products_with_different_qty():
    t = next(t for t in generate()["tests"] if t["rule"] == "S4" and "복구" in t["title"])
    adds = [s["json"] for s in t["steps"] if s.get("path") == "/api/cart/items"]
    assert len({a["product_id"] for a in adds}) == 3 and len({a["qty"] for a in adds}) == 3
