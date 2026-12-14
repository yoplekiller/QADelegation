"""평가 지표·위임 분류·사람 개입 실험을 결과가 정해진 가짜 run 으로 검증."""

import copy
import json

from qadf.delegation.classifier import classify, summarize
from qadf.evaluate.metrics import evaluate, load_runs, wilson
from qadf.experiments import sampling

TESTS = [
    {"id": "T-UI", "title": "문구", "requirement_ids": ["REQ-UI-01"], "area": "ui_text",
     "steps": [{"action": "assert", "kind": "eq", "target": "x", "expected": 1}]},
    {"id": "T-SHIP", "title": "배송비", "requirement_ids": ["REQ-CART-03"], "area": "boundary",
     "steps": [{"action": "assert", "kind": "eq", "target": "x", "expected": 1}]},
    {"id": "T-UX", "title": "사용성", "requirement_ids": ["REQ-UX-01"], "area": "usability",
     "steps": [{"action": "judge", "target": "p", "question": "?"}]},
    {"id": "T-ACL", "title": "권한", "requirement_ids": ["REQ-ACL-02"], "area": "access_control",
     "steps": [{"action": "assert", "kind": "eq", "target": "x", "expected": 1}]},
]


def make_run(tmp_path, name, outcomes, repeats=1, split="dev"):
    """outcomes: {variant: {test_id: status}} (반복마다 같은 결과, 함수면 repeat 인자로 호출)"""
    rd = tmp_path / name
    rd.mkdir()
    (rd / "plan.json").write_text(json.dumps({"tests": TESTS, "meta": {"planner": "scripted"}}), encoding="utf-8")
    for v, per in outcomes.items():
        for k in range(repeats):
            st = per(k) if callable(per) else per
            res = [{"test_id": t["id"], "title": t["title"], "requirement_ids": t["requirement_ids"],
                    "area": t["area"], "status": st.get(t["id"], "PASS"), "reason": "", "duration_s": 0.1,
                    "evidence_agrees": True} for t in TESTS]
            d = rd / "variants" / v / f"r{k}"
            d.mkdir(parents=True)
            (d / "results.json").write_text(json.dumps({"variant": v, "repeat": k, "results": res}), encoding="utf-8")
    (rd / "manifest.json").write_text(json.dumps({
        "run_id": name, "plan_sha256": "x", "plan_meta": {"planner": "scripted"}, "split": split,
        "repeats": repeats, "elapsed_s": 10, "violations": []}), encoding="utf-8")
    return rd


def test_precision_recall_fpr(tmp_path, cfg):
    rd = make_run(tmp_path, "r", {
        "clean": {"T-UX": "INCONCLUSIVE"},
        "F01": {"T-UI": "FAIL", "T-UX": "INCONCLUSIVE"},           # 탐지(TP)
        "F02": {"T-UI": "FAIL", "T-UX": "INCONCLUSIVE"},           # 미탐 + 엉뚱한 테스트 FAIL(FP)
    })
    ev = evaluate([rd], cfg)
    o = ev["overall"]
    assert o["recall"] == 0.5
    assert o["tp_findings"] == 1 and o["fp_findings"] == 1 and o["precision"] == 0.5
    assert o["false_positive_rate"] == 0.0
    assert ev["per_fault"]["F02"]["detected"] == 0
    assert "REQ-UX-01" in o["uncovered_requirements"]  # INCONCLUSIVE 는 커버로 세지 않음


def test_clean_failure_counts_as_fp_and_not_detection(tmp_path, cfg):
    rd = make_run(tmp_path, "r", {"clean": {"T-UI": "FAIL"}, "F01": {"T-UI": "FAIL"}})
    ev = evaluate([rd], cfg)
    assert ev["overall"]["false_positive_rate"] == 0.25
    assert ev["overall"]["recall"] == 0.0  # 원래 깨지는 테스트로는 탐지 인정 안 함
    assert ev["clean_failing_tests"] == ["T-UI"]


def test_consistency_detects_flaky(tmp_path, cfg):
    rd = make_run(tmp_path, "r", {"clean": {}, "F01": lambda k: {"T-UI": "FAIL" if k == 0 else "PASS"}}, repeats=3)
    ev = evaluate([rd], cfg)
    assert ev["overall"]["verdict_consistency"] < 1
    assert "F01:T-UI" in ev["overall"]["inconsistent_cases"]
    assert ev["per_fault"]["F01"]["detected"] == 1 and ev["per_fault"]["F01"]["trials"] == 3


def test_wilson_bounds():
    lo, hi = wilson(3, 3)
    assert lo < 1 and hi == 1
    assert wilson(0, 0) == (None, None)


def _classes(tmp_path, cfg, outcomes, repeats=3):
    rd = make_run(tmp_path, "r", outcomes, repeats=repeats)
    ev = evaluate([rd], cfg)
    _, _, tests = load_runs([rd])
    return ev, tests, {c["test_id"]: c for c in classify(ev, tests, cfg)}


def test_forced_rules(tmp_path, cfg):
    ev, tests, c = _classes(tmp_path, cfg, {"clean": {"T-UX": "INCONCLUSIVE"}, "F01": {"T-UI": "FAIL"},
                                            "H03": {}})
    assert c["T-UX"]["level"] == 4                                   # 주관·기준 없음
    assert c["T-ACL"]["level"] >= 3                                   # 보안 + 심각 결함(H03) 미탐
    assert any(f["rule"] == "severe_miss_history" for f in c["T-ACL"]["forced"])
    assert c["T-UI"]["level"] >= 2                                    # 결함 1종뿐 → 신뢰성 미확립
    assert c["T-UI"]["reliability"] == "RELIABILITY_NOT_ESTABLISHED"
    assert all(x["human_intervention_reason"] for x in c.values() if x["level"] >= 2)


def test_thresholds_from_config(tmp_path, cfg):
    outcomes = {"clean": {}, "F01": {"T-UI": "FAIL"}}
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    _, _, c1 = _classes(tmp_path / "a", cfg, outcomes)
    relaxed = copy.deepcopy(cfg)
    relaxed["evaluation"]["min_distinct_faults"] = 1
    relaxed["delegation"]["l1_criteria"]["enabled"] = False
    _, _, c2 = _classes(tmp_path / "b", relaxed, outcomes)
    assert c1["T-UI"]["level"] >= 2 and c2["T-UI"]["level"] == 1    # 설정만 바꿔 결과가 바뀜
    assert summarize(list(c2.values()))["levels"]["AI_AUTONOMOUS"] >= 1


def test_sampling_human_catches_missed_fault(tmp_path, cfg):
    ev, tests, c = _classes(tmp_path, cfg, {"clean": {}, "F02": {}}, repeats=1)  # F02 를 AI 가 놓침
    exp = sampling.run(ev, tests, list(c.values()), cfg)
    g = {x["group"]: x for x in exp["groups"]}
    assert g["AI 단독"]["residual_rate"] == 1.0
    # 사람 30% = 테스트 4개 중 2개. risk 우선이면 T-SHIP(high) 포함 → 잡힘
    assert g["AI 전체 + 사람 30% (risk)"]["residual_rate"] == 0.0
    assert g["AI 전체 + 사람 30% (risk)"]["kind"] == "SIMULATED"
    assert g["사람 중심 수동 테스트"]["kind"] == "NOT_RUN"


def test_ingest_human_counts_only_filled_rows(tmp_path, cfg):
    ev, tests, _ = _classes(tmp_path, cfg, {"clean": {}, "F02": {}}, repeats=1)
    rows = [{"variant": "F02", "repeat": "0", "test_id": "T-SHIP", "human_status": "FAIL", "minutes": "4"},
            {"variant": "F02", "repeat": "0", "test_id": "T-UI", "human_status": "", "minutes": ""}]
    h = sampling.ingest_human(ev, tests, rows)
    assert (h["kind"], h["reviewed"], h["human_minutes"], h["faults_caught_that_ai_missed"], h["human_false_positives"]) == \
        ("MEASURED_HUMAN", 1, 4.0, 1, 0)
    assert h["human_confusion"] == {"TP": 1, "FN": 0, "TN": 0, "FP": 0}
    assert sampling.ingest_human(ev, tests, rows[1:])["kind"] == "HUMAN_VALIDATION_PENDING"   # 빈 시트 = 대기
    h2 = sampling.ingest_human(ev, tests, [rows[0] | {"human_status": "f", "ai_status": "PASS"}])  # P/F 허용, 일치율
    assert h2["ai_human_agreement"] == 0.0 and h2["agreement_frac"] == "0/1"


def test_l1_criteria_caps_level_when_sample_small(tmp_path, cfg):
    relaxed = copy.deepcopy(cfg)
    relaxed["evaluation"]["min_distinct_faults"] = 1      # 점수상 L1 이 나오는 설정
    _, _, c = _classes(tmp_path, relaxed, {"clean": {}, "F01": {"T-UI": "FAIL"}})
    ui = c["T-UI"]
    assert ui["level"] == 2 and ui["score_level"] == 1
    assert any(f["rule"] == "l1_criteria" for f in ui["forced"])
    assert any("미탐률 95% 상한" in x for x in ui["l1_criteria_failed"])
    assert any("299" in x for x in ui["expansion_needs"])   # 미탐 0건 기준 1% 상한에 필요한 결함 수


def test_systematic_false_pass_forces_l3_and_release_exports(tmp_path, cfg):
    from qadf.evaluate.systematic import evaluate_systematic
    from qadf.report.release import recommend
    from qadf.report.tcs import write_tc_exports
    from qadf.runner import load_faults

    rd = make_run(tmp_path, "r", {"clean": {}, "F02": {}}, repeats=3)   # F02 를 3번 다 놓침
    ev = evaluate([rd], cfg)
    _, _, tests = load_runs([rd])
    sy = evaluate_systematic(ev, {f["id"]: f for f in load_faults()}, None)
    assert [x["fault_id"] for x in sy["systematic_false_pass"]] == ["F02"]
    cl = {c["test_id"]: c for c in classify(ev, tests, cfg, sy)}
    f02_tests = [t for t, x in tests.items() if "REQ-CART-03" in x["requirement_ids"]]
    assert f02_tests and all(cl[t]["level"] >= 3 for t in f02_tests)
    assert any(f["rule"] == "systematic_false_pass" for f in cl[f02_tests[0]]["forced"])

    rel = recommend(ev, list(cl.values()), sy, None)
    assert rel["recommendation"] == "REVIEW_REQUIRED"        # 사람 필수 검증 대기
    assert "담당자" in rel["decided_by"]

    files = write_tc_exports(tmp_path / "tc", tests, list(cl.values()), ev, cfg, sy, blind=True)
    names = {f.name for f in files}
    assert {"tc_전체TC.csv", "tc_사람필수TC.csv", "tc_사람표본TC.csv", "tc_탐색결함등록.csv", "testcases.xlsx"} <= names
    import csv
    with open(tmp_path / "tc" / "tc_전체TC.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows[0]) == 21
    assert any("HUMAN_REVIEW_PENDING" in r["실행 결과"] for r in rows)
    with open(tmp_path / "tc" / "tc_사람필수TC.csv", encoding="utf-8-sig") as f:
        hum = list(csv.DictReader(f))
    assert hum and all("숨김" in r["과거 미탐 원인"] for r in hum)        # 블라인드
    assert not any("AI PASS" in " ".join(r.values()) for r in hum)        # AI 판정 비노출
