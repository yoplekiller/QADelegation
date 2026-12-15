"""개선 1: 규칙 기반 경계 테스트 생성기."""
from qadf import boundary as bd
from qadf.dsl import validate_plan

PRODS = [{"id": 1, "price": 9000, "stock": 50}, {"id": 2, "price": 4500, "stock": 30},
         {"id": 6, "price": 7000, "stock": 0}, {"id": 7, "price": 21000, "stock": 15}]


def test_cart_combo_exact_below_above():
    assert bd._amount(PRODS, bd.cart_combo(PRODS, 30000, "exact")) == 30000
    below = bd._amount(PRODS, bd.cart_combo(PRODS, 30000, "below"))
    above = bd._amount(PRODS, bd.cart_combo(PRODS, 30000, "above"))
    assert below == 27000 and above == 31500      # 9,000·4,500·21,000 조합에서 30,000 바로 아래/위
    assert all(pid != 6 for pid, _ in bd.cart_combo(PRODS, 7000, "exact") or [])   # 품절 상품은 안 씀


def test_generated_plan_is_valid_and_covers_every_number():
    plan = bd.generate()
    valid, problems = validate_plan(plan)
    assert not problems and len(valid) == len(plan["tests"]) >= 30
    assert plan["coverage"]["unused"] == []
    assert all(t["source"] == "rule-boundary" for t in plan["tests"])
    # 문서가 정하지 않은 결과는 테스트 대신 질문으로
    assert any("1800" in (q.get("question") or "") for q in plan["questions"])


def test_generator_reads_only_requirements_doc(monkeypatch):
    """정답지(ground_truth)를 읽으면 실패하도록 막고 생성."""
    import builtins
    real = builtins.open

    def guarded(f, *a, **k):
        assert "ground_truth" not in str(f), f
        return real(f, *a, **k)
    monkeypatch.setattr(builtins, "open", guarded)
    from pathlib import Path
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: (_ for _ in ()).throw(AssertionError(self))
                        if "ground_truth" in str(self) else real(self, encoding="utf-8").read())
    assert bd.generate()["tests"]


def test_merge_keeps_ai_tests_and_renames_collisions():
    base = {"meta": {"planner": "llm"}, "tests": [{"id": "TC-BND-01", "steps": []}]}
    extra = {"meta": {"planner": "rule-boundary"}, "tests": [{"id": "TC-BND-01", "steps": []}, {"id": "TC-BND-02", "steps": []}]}
    m = bd.merge(base, extra)
    assert [t["id"] for t in m["tests"]] == ["TC-BND-01", "TC-BND-01b", "TC-BND-02"]
    assert m["meta"]["n_ai_tests"] == 1 and m["meta"]["n_rule_tests"] == 2 and m["meta"]["planner"] == "llm"


def test_combine_union():
    from qadf.evaluate.combine import combine
    faults = {"A": {"area": "boundary"}, "B": {"area": "calc"}, "C": {"area": "x"}}
    r = combine({"A": False, "B": True, "C": False}, {"A": True, "B": False, "C": False}, faults)
    assert (r["ai"], r["rule"], r["union"]) == (1, 1, 2)
    assert r["only_rule"] == ["A"] and r["only_ai"] == ["B"] and r["missed_by_both"] == ["C"]
