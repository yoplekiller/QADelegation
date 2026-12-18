"""실행기 상태 판정 + 독립 재계산 + 무결성 검사."""

import copy
import json

from qadf import dsl, guard
from qadf.agents import reviewer
from qadf.agents.executor import Executor

T_PASS = {"id": "T1", "requirement_ids": ["REQ-SRCH-01"], "steps": [
    {"action": "http", "path": "/api/products", "params": {"q": "사과"}, "save": "r"},
    {"action": "assert", "kind": "eq", "target": "r.json.count", "expected": 1}]}
T_FAIL = {"id": "T2", "requirement_ids": ["REQ-SRCH-01"], "steps": [
    {"action": "http", "path": "/api/products", "params": {"q": "사과"}, "save": "r"},
    {"action": "assert", "kind": "eq", "target": "r.json.count", "expected": 99}]}
T_NOASSERT = {"id": "T3", "requirement_ids": ["REQ-SRCH-01"], "steps": [
    {"action": "http", "path": "/api/products", "save": "r"}]}
T_JUDGE = {"id": "T4", "requirement_ids": ["REQ-UX-01"], "steps": [
    {"action": "http", "path": "/api/products", "save": "pg"},
    {"action": "judge", "target": "pg", "question": "쉬운가?"}]}
T_PRECOND = {"id": "T5", "requirement_ids": ["REQ-ORD-01"], "steps": [
    {"action": "login", "email": "nobody@test.com", "password": "x", "save": "b"},
    {"action": "assert", "kind": "eq", "target": "b.token", "expected": "x"}]}


def run(url, tests, tmp_path):
    ex = Executor(base_url=url, evidence_dir=tmp_path)
    try:
        return ex.run_plan(tests)
    finally:
        ex.close()


def test_statuses(live_sut, tmp_path):
    res = {r["test_id"]: r for r in run(live_sut.url, [T_PASS, T_FAIL, T_NOASSERT, T_JUDGE, T_PRECOND], tmp_path)}
    assert res["T1"]["status"] == "PASS"
    assert res["T2"]["status"] == "FAIL"
    assert res["T3"]["status"] == "INCONCLUSIVE"  # 검증 기준 없음 → PASS 아님
    assert res["T4"]["status"] == "INCONCLUSIVE"  # 주관 판단 제공자 없음
    assert res["T5"]["status"] == "BLOCKED"       # 전제조건 실패


def test_unreachable_target_is_blocked_not_pass(tmp_path):
    res = run("http://127.0.0.1:9", [T_PASS], tmp_path)
    assert res[0]["status"] == "BLOCKED"


def test_reviewer_recompute_matches(live_sut, tmp_path):
    for t, st in ((T_PASS, "PASS"), (T_FAIL, "FAIL")):
        r = run(live_sut.url, [t], tmp_path)[0]
        assert reviewer.recompute(t, r["evidence_file"])["verdict"] == st


def test_guard_detects_hidden_fail_and_tamper_and_delete(live_sut, tmp_path):
    tests = [T_PASS, T_FAIL]
    locked = copy.deepcopy(tests)
    h = dsl.plan_hash({"tests": locked})
    results = run(live_sut.url, tests, tmp_path)
    reviews = {t["id"]: reviewer.recompute(t, r["evidence_file"]) for t, r in zip(locked, results)}
    assert guard.check(locked, h, tests, results, reviews) == []

    # 1) 실패 숨기기: FAIL → PASS 로 판정 조작
    bad = copy.deepcopy(results)
    bad[1]["status"] = "PASS"
    types = {v["type"] for v in guard.check(locked, h, tests, bad, reviews)}
    assert "FAIL_HIDDEN" in types
    # 2) 테스트 삭제
    types = {v["type"] for v in guard.check(locked, h, tests, results[:1], reviews)}
    assert "TEST_DELETED" in types
    # 3) Assertion 완화(기대값 변경)
    loosened = copy.deepcopy(tests)
    loosened[1]["steps"][1]["expected"] = 1
    types = {v["type"] for v in guard.check(locked, h, loosened, results, reviews)}
    assert "PLAN_MODIFIED" in types
    # 4) 증빙 변조
    ev = json.loads(open(results[1]["evidence_file"], encoding="utf-8").read())
    ev["assertions"][0]["passed"] = True
    open(results[1]["evidence_file"], "w", encoding="utf-8").write(json.dumps(ev))
    types = {v["type"] for v in guard.check(locked, h, tests, results, reviews)}
    assert "EVIDENCE_TAMPERED" in types


def test_reviewer_handles_reused_save_name(live_sut, tmp_path):
    """같은 save 이름을 다시 쓰는 테스트(Gemma 계획에서 나옴): 재계산이 마지막 값이 아닌 assert 시점 값을 써야 한다."""
    reuse = lambda exp2: {"id": "T6", "requirement_ids": ["REQ-SRCH-01"], "steps": [
        {"action": "http", "path": "/api/products", "params": {"q": "사과"}, "save": "r"},
        {"action": "assert", "kind": "eq", "target": "r.json.count", "expected": 1},
        {"action": "http", "path": "/api/products", "params": {"q": "없는상품xyz"}, "save": "r"},
        {"action": "assert", "kind": "eq", "target": "r.json.count", "expected": exp2}]}
    for t, st in ((reuse(0), "PASS"), (reuse(5), "FAIL")):
        r = run(live_sut.url, [t], tmp_path)[0]
        assert r["status"] == st
        assert reviewer.recompute(t, r["evidence_file"])["verdict"] == st
