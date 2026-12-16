from qadf.dsl import validate_plan
from qadf.patterns import generate


def test_pattern_tests_valid_and_from_doc_only():
    p = generate()
    tests, problems = validate_plan(p)
    assert not problems and len(tests) == 9
    assert all(t["source"] == "rule-pattern" for t in p["tests"])


def test_amount_pattern_has_nonzero_shipping_and_discount():
    t = next(t for t in generate()["tests"] if "결제" in t["title"])
    exp = {s["target"]: s["expected"] for s in t["steps"] if s.get("action") == "assert" and s["kind"] == "eq"}
    assert exp["o.json.shipping_fee"] > 0 and exp["o.json.discount"] > 0


def test_contains_search_uses_non_prefix():
    t = next(t for t in generate()["tests"] if "중간 글자" in t["title"])
    q = t["steps"][0]["params"]["q"]
    assert not any(n.startswith(q) for n in ["사과 1kg"])  # 접두어가 아닌 검색어
