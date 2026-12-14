"""GPT 검토 Phase 1: 통계 회귀(기존 실측값) + 단위 분리 + N/A + 상태 분리."""
from qadf.evaluate.systematic import clopper_pearson_upper, zero_miss_upper
from qadf.evaluate.units import binary_metrics, clopper_pearson, evaluate_units, exec_status


def test_regression_existing_bounds():
    assert round(zero_miss_upper(16), 3) == 0.171          # 기준선 0/16
    assert round(clopper_pearson_upper(11, 57), 3) == 0.299  # Gemini v1 11/57 (scipy beta.ppf 와 대조)
    assert round(clopper_pearson_upper(16, 57), 3) == 0.395  # Gemini v1c 16/57
    assert zero_miss_upper(299) <= 0.01
    assert zero_miss_upper(298) > 0.01                       # 반올림으로 L1 통과하던 버그 방지


def test_two_sided_cp_matches_scipy():
    assert clopper_pearson(46, 57) == (0.6809, 0.8995)
    assert clopper_pearson(0, 0) == (None, None)


def test_zero_denominator_is_none_not_zero():
    m = binary_metrics(0, 0, 0, 0)
    assert m["precision"] is None and m["recall"] is None and m["FPR"] is None and m["false_pass_rate_FOR"] is None


def test_exec_status_split():
    assert exec_status({"status": "BLOCKED", "reason": "실행 오류: KeyError"}) == "EXECUTION_ERROR"
    assert exec_status({"status": "BLOCKED", "reason": "전제조건 요청 실패"}) == "BLOCKED"
    assert exec_status({"status": "NOT_RUN"}) == "NOT_EXECUTED"


def _row(v, k, t, q, s, reason=""):
    return {"variant": v, "repeat": k, "test_id": t, "requirement_ids": [q], "status": s, "reason": reason}


def test_false_pass_vs_no_verdict_vs_not_covered():
    faults = {"FA": {"id": "FA", "requirement_ids": ["A"]}, "FB": {"id": "FB", "requirement_ids": ["B"]},
              "FC": {"id": "FC", "requirement_ids": ["Z"]}, "FD": {"id": "FD", "requirement_ids": ["A"]}}
    rows = []
    for k in range(2):
        rows += [_row("clean", k, "T1", "A", "PASS"), _row("clean", k, "T2", "B", "PASS"),
                 _row("FA", k, "T1", "A", "PASS"), _row("FA", k, "T2", "B", "PASS"),        # 실행해서 PASS → False PASS
                 _row("FB", k, "T1", "A", "PASS"), _row("FB", k, "T2", "B", "BLOCKED"),     # 실행 못 함 → NO_VERDICT
                 _row("FC", k, "T1", "A", "PASS"), _row("FC", k, "T2", "B", "PASS"),        # 테스트 없음
                 _row("FD", k, "T1", "A", "FAIL"), _row("FD", k, "T2", "B", "PASS")]
    u = evaluate_units(rows, faults, set())
    assert u["fault"]["per_fault"] == {"FA": "MISSED_FALSE_PASS", "FB": "MISSED_NO_VERDICT",
                                       "FC": "MISSED_NOT_COVERED", "FD": "DETECTED"}
    rr = u["repeat_requirement"]
    assert (rr["TP"], rr["FN"], rr["TN"], rr["FP"]) == (2, 2, 4, 0)   # BLOCKED·NOT_COVERED 은 FN 아님
    assert rr["positive_outcomes"] == {"FALSE_PASS": 2, "NO_VERDICT": 2, "NOT_COVERED": 2, "TP": 2}
    assert u["fault"]["FPR"] is None and u["fault"]["miss_upper95_one_sided"] > 0.75
    assert u["trial"]["frac"] == "2/8"
