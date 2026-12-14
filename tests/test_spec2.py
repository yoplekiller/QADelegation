"""명세 v2 추가 기능: 누락 분석, 체계적 False PASS, 미탐 상한, L1 기준, 배포 권고, TC 내보내기, 비용 상한."""

import json

import pytest

from qadf.analysis.gaps import analyze, extract_boundaries
from qadf.evaluate.systematic import clopper_pearson_upper, evaluate_systematic, zero_miss_upper

REQS = {
    "REQ-A": "배송비는 subtotal이 30,000원 **이상**이면 0원, 미만이면 3,000원",
    "REQ-B": "qty는 1~10. 위반 시 422 `INVALID_QTY`",
    "REQ-C": "비밀번호는 8자 이상 20자 이하. 위반 시 422 `INVALID_PASSWORD`",
    "REQ-D": "택배사 실패 시 503 `CARRIER_UNAVAILABLE` (500 금지)",
}


def _t(tid, req, steps):
    return {"id": tid, "requirement_ids": [req], "steps": steps}


def test_spec_examples_for_zero_miss_upper():
    # 명세 §20 예시값
    assert [round(zero_miss_upper(n) * 100, 2) for n in (20, 100, 300, 1000)] == [13.91, 2.95, 0.99, 0.30]
    assert clopper_pearson_upper(0, 20) == pytest.approx(zero_miss_upper(20), abs=1e-3)
    assert clopper_pearson_upper(1, 6) > 0.5   # 6개 중 1개 미탐 → 상한 크다


def test_boundary_on_point_must_be_on_named_field():
    # total 이 30000 인 것은 subtotal 경계 검증이 아니다 (12-14 오판 사례)
    plan = {"tests": [_t("T1", "REQ-A", [
        {"action": "assert", "kind": "eq", "target": "r.json.subtotal", "expected": 27000},
        {"action": "assert", "kind": "eq", "target": "r.json.total", "expected": 30000}])]}
    b = next(x for x in analyze(plan, REQS)["boundaries"] if x["req_id"] == "REQ-A")
    assert b["status"] == "NOT_EXERCISED"
    plan["tests"].append(_t("T2", "REQ-A", [
        {"action": "assert", "kind": "eq", "target": "r.json.subtotal", "expected": 30000},
        {"action": "assert", "kind": "eq", "target": "r2.json.subtotal", "expected": 29500}]))
    b = next(x for x in analyze(plan, REQS)["boundaries"] if x["req_id"] == "REQ-A")
    assert b["status"] == "COVERED"


def test_range_and_length_boundaries_and_error_codes():
    plan = {"tests": [
        _t("T1", "REQ-B", [{"action": "http", "json": {"qty": q}} for q in (0, 1, 10, 11)]
           + [{"action": "assert", "kind": "eq", "target": "r.json.code", "expected": "INVALID_QTY"},
              {"action": "assert", "kind": "eq", "target": "r.status", "expected": 422}]),
        _t("T2", "REQ-C", [{"action": "http", "json": {"password": "a" * 8}}])]}
    a = analyze(plan, REQS)
    st = {(b["req_id"], b["text"]): b["status"] for b in a["boundaries"]}
    assert st[("REQ-B", "1~10")] == "COVERED"
    assert st[("REQ-C", "8자 이상")] == "PARTIAL"         # 8 은 있고 7 은 없음
    assert st[("REQ-C", "20자 이하")] == "NOT_EXERCISED"
    codes = {(x["req_id"], x["code"]): x["covered"] for x in a["exception_codes"]}
    assert codes[("REQ-B", "INVALID_QTY")] and codes[("REQ-B", "422")]
    assert ("REQ-D", "500") not in codes                  # '(500 금지)' 는 기대 코드가 아님
    assert a["untested_requirements"] == ["REQ-A", "REQ-D"]


def _ev(rows):
    return {"_rows": rows, "clean_failing_tests": []}


def _row(v, k, tid, req, st):
    return {"variant": v, "repeat": k, "test_id": tid, "requirement_ids": [req], "status": st}


FAULTS = {"FX": {"id": "FX", "type": "boundary", "severity": "medium", "requirement_ids": ["REQ-A"]},
          "FY": {"id": "FY", "type": "wrong_text", "severity": "low", "requirement_ids": ["REQ-B"]}}


def test_systematic_false_pass_consistency_vs_accuracy():
    rows = []
    for k in range(3):
        rows += [_row("clean", k, "T1", "REQ-A", "PASS"), _row("clean", k, "T2", "REQ-B", "PASS"),
                 _row("FX", k, "T1", "REQ-A", "PASS"), _row("FX", k, "T2", "REQ-B", "PASS"),   # 결함인데 계속 PASS
                 _row("FY", k, "T1", "REQ-A", "PASS"), _row("FY", k, "T2", "REQ-B", "FAIL" if k else "PASS")]
    gaps = {"boundaries": [{"req_id": "REQ-A", "text": "30,000원 이상", "status": "NOT_EXERCISED",
                            "found_on": [], "found_off": []}], "tests_without_assertion": []}
    s = evaluate_systematic(_ev(rows), FAULTS, gaps)
    c = s["confusion"]
    assert (c["TP"], c["FN_false_pass"], c["TN"], c["FP"]) == (2, 4, 6, 0)
    assert s["accuracy"] == round(8 / 12, 3)
    assert s["false_pass_rate"] == 0.4                       # PASS 10개 중 4개가 실제 결함
    sysf = s["systematic_false_pass"]
    assert len(sysf) == 1 and sysf[0]["fault_id"] == "FX"
    assert sysf[0]["consistency"] == 1.0 and sysf[0]["accuracy"] == 0.0
    assert [x["fault_id"] for x in s["intermittent_false_pass"]] == ["FY"]
    assert s["unique_missed_faults"] == ["FX"] and s["partially_missed_faults"] == ["FY"]
    assert s["repeated_miss_count"] == 4
    causes = {m["fault_id"]: m["cause"] for m in s["miss_causes"]}
    assert causes["FX"] == "경계값 검증 부족"
    assert all(m["confirmed"] is False for m in s["miss_causes"])


def test_non_executed_is_not_pass():
    rows = [_row("clean", 0, "T1", "REQ-A", "BLOCKED"), _row("FX", 0, "T1", "REQ-A", "NOT_RUN")]
    s = evaluate_systematic(_ev(rows), FAULTS, None)
    assert s["confusion"]["TN"] == 0 and s["confusion"]["FN_false_pass"] == 0
    assert s["confusion"]["excluded_no_verdict_positive"] == 1
    assert s["miss_causes"][0]["cause"] == "도구 실행 실패"


def test_budget_cap_blocks_paid_call(tmp_path, monkeypatch):
    from qadf import cli

    monkeypatch.setattr(cli, "spent_krw", lambda: (950.0, 7))
    cfg = {"llm": {"budget": {"max_total_krw": 1000, "est_krw_per_plan_call": 150}}}
    with pytest.raises(SystemExit):
        cli._check_budget(cfg, "gemini")
    cli._check_budget(cfg, "mock")            # mock 은 상한과 무관
    cfg["llm"]["budget"]["max_total_krw"] = 2000
    cli._check_budget(cfg, "gemini")          # 여유 있으면 통과


def test_blocked_storm_is_unreported_signal_not_silent_pass():
    """12-14 M031: 로그인이 통째로 깨졌는데 AI 테스트는 BLOCKED 로만 끝남 → 엄격 미탐이지만 신호로 드러나야 한다."""
    rows = []
    for k in range(2):
        rows += [_row("clean", k, "T1", "REQ-A", "PASS"), _row("clean", k, "T2", "REQ-B", "PASS"),
                 _row("clean", k, "T3", "REQ-C", "PASS"),
                 _row("FX", k, "T1", "REQ-A", "PASS"),          # 결함 요구사항 테스트는 PASS
                 _row("FX", k, "T2", "REQ-B", "BLOCKED"),       # 다른 테스트는 전제조건 실패
                 _row("FX", k, "T3", "REQ-C", "BLOCKED"),
                 _row("FY", k, "T1", "REQ-A", "PASS"), _row("FY", k, "T2", "REQ-B", "PASS"),
                 _row("FY", k, "T3", "REQ-C", "FAIL")]          # 결함 요구사항(B)은 PASS, 다른 곳 증상만
    s = evaluate_systematic(_ev(rows), FAULTS, None)
    dv = s["detection_views"]
    assert (dv["strict"]["detected"], dv["symptom"]["detected"], dv["signal"]["detected"]) == (0, 1, 2)
    causes = {m["fault_id"]: m for m in s["miss_causes"]}
    assert causes["FX"]["cause"] == "실행 결과 해석 오류"
    assert causes["FY"]["cause"] == "검증 항목 누락" and "T3" in causes["FY"]["evidence"]
    assert set(s["unreported_signals"]) == {"FX", "FY"}
