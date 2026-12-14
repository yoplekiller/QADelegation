from qadf import dsl


def test_resolve_paths():
    ctx = {"r": {"json": {"items": [{"p": 3}, {"p": 1}], "n": 2}}}
    assert dsl.resolve(ctx, "r.json.n") == 2
    assert dsl.resolve(ctx, "r.json.items.1.p") == 1
    assert dsl.resolve(ctx, "r.json.items[*].p") == [3, 1]
    assert dsl.is_missing(dsl.resolve(ctx, "r.json.nope"))


def test_render_keeps_type_and_substitutes():
    ctx = {"o": {"json": {"id": 1001}}}
    assert dsl.render("{{o.json.id}}", ctx) == 1001
    assert dsl.render("/api/orders/{{o.json.id}}/cancel", ctx) == "/api/orders/1001/cancel"


def test_compare_kinds():
    assert dsl.compare("eq", 1, 1)
    assert not dsl.compare("eq", dsl.resolve({}, "x"), None)  # 값 없음은 항상 실패
    assert dsl.compare("sorted", [3, 2, 1], "desc")
    assert not dsl.compare("sorted", [1, 2, 3], "desc")
    assert not dsl.compare("sorted", [1], "asc")  # 원소 1개로는 정렬 검증 불가
    assert dsl.compare("all", [5, 6], 5, "gte")
    assert not dsl.compare("all", [], 5, "gte")  # 빈 목록은 통과시키지 않음
    assert not dsl.compare("gt", "10", 5)  # 타입 다르면 실패
    assert dsl.compare("contains", "결제하기", "결제")


def test_validate_plan_rejects_and_reports():
    plan = {"tests": [
        {"id": "A", "requirement_ids": ["R"], "steps": [{"action": "assert", "kind": "eq", "target": "x"}]},
        {"id": "A", "requirement_ids": ["R"], "steps": [{"action": "assert", "kind": "eq", "target": "x"}]},
        {"id": "B", "requirement_ids": [], "steps": [{"action": "http", "path": "/x"}]},
        {"id": "C", "requirement_ids": ["R"], "steps": [{"action": "rm -rf"}]},
    ]}
    valid, problems = dsl.validate_plan(plan)
    assert [t["id"] for t in valid] == ["A"]
    assert len(problems) == 3


def test_resolve_bracket_index_same_as_dot():
    from qadf.dsl import resolve
    ctx = {"r": {"json": {"items": [{"id": 6, "sold_out": True}, {"id": 7}]}}}
    assert resolve(ctx, "r.json.items[0].id") == 6
    assert resolve(ctx, "r.json.items[0].sold_out") is True
    assert resolve(ctx, "r.json.items[-1].id") == 7
    assert resolve(ctx, "r.json.items.1.id") == 7
