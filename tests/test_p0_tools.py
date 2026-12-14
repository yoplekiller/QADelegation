"""GPT 검토 P0: 계획 정적 검증·결함 비교·요구사항 위임 이력·holdout 봉인."""
import json

from qadf.analysis.lint import lint_plan
from qadf.delegation.history import by_requirement, record
from qadf.report.export import compare_faults

REQS = {"REQ-A": "주문 성공 시 주문을 반환한다", "REQ-B": "로그인 실패는 401 `BAD`", "REQ-C": "수량은 1~10"}


def _http(save, path="/api/orders", method="POST"):
    return {"action": "http", "method": method, "path": path, "save": save}


def test_lint_flags_inconsistent_success_codes_and_unspecified_error():
    plan = {"tests": [
        {"id": "T1", "requirement_ids": ["REQ-A"], "steps": [_http("o"), {"action": "assert", "kind": "eq", "target": "o.status", "expected": 201}]},
        {"id": "T2", "requirement_ids": ["REQ-A"], "steps": [_http("o"), {"action": "assert", "kind": "eq", "target": "o.status", "expected": 200},
                                                             {"action": "assert", "kind": "eq", "target": "o.status", "expected": 409}]},
        {"id": "T3", "requirement_ids": ["REQ-B"], "steps": [{"action": "login", "email": "a", "password": "b", "save": "u"},
                                                             {"action": "assert", "kind": "eq", "target": "x.status", "expected": 401}]},
    ]}
    r = lint_plan(plan, REQS)
    k = r["counts"]
    assert k["INCONSISTENT_EXPECTATION"] == 1
    assert k["REQUIREMENT_CLARIFICATION_REQUIRED"] == 1      # 409 는 요구사항에 없음
    assert k["TARGET_AS_PRECONDITION"] == 1                  # 로그인 요구사항을 login 단계로만
    assert k["UNDEFINED_REFERENCE"] == 1                     # x 저장 전 참조
    assert k["REQUIREMENT_MISSING"] == 1                     # REQ-C
    assert all(i["kind"] != "SCHEMA_ERROR" for i in r["issues"])


def _rep(per_fault):
    return {"evaluation": {"units": {"fault": {"per_fault": per_fault}}}}


def test_compare_faults_transitions_and_regression():
    a = _rep({"M1": "DETECTED", "M2": "MISSED_FALSE_PASS", "M3": "DETECTED", "M4": "MISSED_NO_VERDICT"})
    b = _rep({"M1": "DETECTED", "M2": "DETECTED", "M3": "MISSED_FALSE_PASS", "M4": "MISSED_FALSE_PASS"})
    r = compare_faults(a, b)
    assert r["transitions"] == {"v1_miss_to_v2_detect": ["M2"], "v1_detect_to_v2_miss": ["M3"],
                                "both_detect": ["M1"], "both_miss": ["M4"]}
    assert r["mcnemar_exact_p_two_sided"] == 1.0


def test_requirement_level_and_upgrade_hold(tmp_path):
    classes = [{"test_id": "T1", "requirement_ids": ["REQ-A"], "level": 2, "human_intervention_reason": "x", "l1_criteria_failed": []},
               {"test_id": "T2", "requirement_ids": ["REQ-A"], "level": 3, "human_intervention_reason": "y", "l1_criteria_failed": ["recall"]}]
    rq = by_requirement(classes, ["REQ-A", "REQ-Z"], None, None, {})
    d = {r["requirement_id"]: r for r in rq}
    assert d["REQ-A"]["level"] == 3 and d["REQ-Z"]["level"] == 4      # 가장 보수적 / 테스트 없음
    h = tmp_path / "h.jsonl"
    ctx = {"plan_hash": "p1", "dataset_version": "d1"}
    record(rq, ctx, h)
    rq2 = [r | {"level": 1} for r in rq]                                 # 근거 없이 L1 로 상향 시도
    ch = record(rq2, {"plan_hash": "p2", "dataset_version": "d1"}, h)
    assert {c["decision"] for c in ch} == {"UPGRADE_HELD"} and all(c["current_level"] in (3, 4) for c in ch)
    rq3 = [r | {"level": 4} for r in rq]
    ch3 = record(rq3, {"plan_hash": "p3", "dataset_version": "d1"}, h)
    assert any(c["decision"] == "DOWNGRADE_MORE_HUMAN" for c in ch3)  # 사람 개입 강화는 즉시


def test_llm_holdout_report_is_sealed(tmp_path, monkeypatch):
    import pytest

    from qadf import cli
    rd = tmp_path / "r"
    rd.mkdir()
    (rd / "manifest.json").write_text(json.dumps({"split": "holdout", "plan_meta": {"planner": "llm"}}), encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        cli.main(["report", "--runs", str(rd), "--out", str(tmp_path / "o")])
    assert "봉인" in str(e.value)


def test_budget_counts_copied_ledger_once(tmp_path, monkeypatch):
    from qadf import cli
    (tmp_path / "plans").mkdir()
    (tmp_path / "runs" / "r1").mkdir(parents=True)
    (tmp_path / "runs" / "r2").mkdir(parents=True)
    call = json.dumps({"at": "t1", "purpose": "plan", "model": "m", "input_tokens": 1, "output_tokens": 2,
                       "cost_krw_est": 100.0, "is_mock": False})
    (tmp_path / "plans" / "p.ledger.jsonl").write_text(call + "\n", encoding="utf-8")
    for r in ("r1", "r2"):   # run 마다 복사된 같은 호출
        (tmp_path / "runs" / r / "llm_ledger.jsonl").write_text(call + "\n", encoding="utf-8")
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    assert cli.spent_krw() == (100.0, 1)
