"""AI 테스트 신뢰성 평가. Ground Truth를 읽는 유일한 쪽(평가자).

정의(EVALUATION.md 와 동일):
- 결함 탐지: 결함 f가 켜진 변형에서, f의 요구사항과 겹치는 테스트가 FAIL (단 clean 에서도 과반 FAIL 인 테스트 제외)
- Recall = 탐지된 (결함×반복) / 전체 (결함×반복)
- 보고 FAIL 하나 = "그 요구사항에 결함이 있다"는 주장. 그 변형의 결함 요구사항과 겹치면 TP, 아니면 FP
- FPR = clean 에서 FAIL 난 테스트 / clean 에서 실행된(PASS+FAIL) 테스트
"""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from .. import ROOT
from ..runner import load_faults

REQ_META = ROOT / "datasets" / "requirements" / "requirement_meta.yaml"
EXECUTED = ("PASS", "FAIL")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float | None, float | None]:
    if n == 0:
        return None, None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(max(0, c - h), 3), round(min(1, c + h), 3)


def ratio(k, n):
    return round(k / n, 3) if n else None


def load_req_meta() -> dict:
    raw = yaml.safe_load(REQ_META.read_text(encoding="utf-8"))
    return {rid: raw["defaults"] | (v or {}) for rid, v in raw["requirements"].items()}


def load_runs(run_dirs: list[Path]) -> tuple[list[dict], list[dict], dict]:
    """여러 run 을 합친다(같은 계획이어야 함). 반환: manifests, rows(결과 행), tests(id→test)"""
    manifests, rows, tests, hashes = [], [], {}, set()
    for rd in run_dirs:
        m = json.loads((rd / "manifest.json").read_text(encoding="utf-8"))
        manifests.append(m)
        hashes.add(m["plan_sha256"])
        plan = json.loads((rd / "plan.json").read_text(encoding="utf-8"))
        tests |= {t["id"]: t for t in plan["tests"]}
        for rf in sorted((rd / "variants").glob("*/r*/results.json")):
            data = json.loads(rf.read_text(encoding="utf-8"))
            for r in data["results"]:
                rows.append(r | {"variant": data["variant"], "repeat": data["repeat"], "run_id": m["run_id"]})
    if len(hashes) > 1:
        raise ValueError("서로 다른 계획의 run 은 합칠 수 없음")
    return manifests, rows, tests


def evaluate(run_dirs: list[Path], cfg: dict) -> dict:
    ev_cfg = cfg["evaluation"]
    z = ev_cfg["ci_z"]
    manifests, rows, tests = load_runs(run_dirs)
    faults = {f["id"]: f for f in load_faults()}
    req_meta = load_req_meta()
    variants = sorted({r["variant"] for r in rows})
    used_faults = [faults[v] for v in variants if v != "clean"]
    repeats = max(m["repeats"] for m in manifests)

    by_vr = defaultdict(list)
    for r in rows:
        by_vr[(r["variant"], r["repeat"])].append(r)

    # clean 과반 FAIL 테스트 = 기대값 자체가 의심되는 테스트
    clean_rows = [r for r in rows if r["variant"] == "clean"]
    clean_runs = len({r["repeat"] for r in clean_rows}) or 1
    clean_fail_cnt = Counter(r["test_id"] for r in clean_rows if r["status"] == "FAIL")
    clean_bad = {t for t, c in clean_fail_cnt.items() if c / clean_runs > 0.5}

    def related(test_reqs, f):
        return bool(set(test_reqs) & set(f["requirement_ids"]))

    # ---- 결함 탐지 ----
    fault_trials = []
    for f in used_faults:
        for k in range(repeats):
            rs = by_vr.get((f["id"], k))
            if rs is None:
                continue
            det = [r["test_id"] for r in rs if r["status"] == "FAIL" and related(r["requirement_ids"], f)
                   and r["test_id"] not in clean_bad]
            fault_trials.append({"fault_id": f["id"], "repeat": k, "detected": bool(det), "by_tests": det,
                                 "severity": f["severity"], "area": f["area"], "split": f["split"],
                                 "type": f["type"], "intermittent": f["intermittent"]})

    # ---- 보고 FAIL 의 TP/FP ----
    tp = fp = 0
    fp_list = []
    for (v, k), rs in by_vr.items():
        f = faults.get(v)
        for r in rs:
            if r["status"] != "FAIL":
                continue
            if f and related(r["requirement_ids"], f) and r["test_id"] not in clean_bad:
                tp += 1
            else:
                fp += 1
                # 엄격 기준에선 FP. 단 결함 변형에서만 FAIL 하고 clean 에선 한 번도 FAIL 안 한 테스트면
                # 유일한 차이인 주입 결함의 '다른 요구사항 쪽 증상'일 가능성이 높다 → 따로 분류(지표는 바꾸지 않음)
                kind = ("fault_side_effect" if f and r["test_id"] not in clean_fail_cnt
                        else "false_alarm")
                fp_list.append({"variant": v, "repeat": k, "test_id": r["test_id"], "kind": kind,
                                "reason": r["reason"][:200]})

    det_n = sum(t["detected"] for t in fault_trials)
    # 반복은 독립 표본이 아니므로 결함 단위(과반 반복에서 탐지 = 탐지) Recall 도 따로 낸다
    fault_level = defaultdict(list)
    for t in fault_trials:
        fault_level[t["fault_id"]].append(t["detected"])
    f_det = sum(sum(v) / len(v) > 0.5 for v in fault_level.values())
    n_trials = len(fault_trials)
    recall = ratio(det_n, n_trials)
    precision = ratio(tp, tp + fp)
    if precision is None or recall is None:
        f1 = None
    else:
        f1 = round(2 * precision * recall / (precision + recall), 3) if precision + recall else 0.0
    clean_exec = [r for r in clean_rows if r["status"] in EXECUTED]
    clean_fail = sum(r["status"] == "FAIL" for r in clean_exec)

    def group_recall(key):
        out = {}
        for g in sorted({t[key] for t in fault_trials}):
            ts = [t for t in fault_trials if t[key] == g]
            k = sum(t["detected"] for t in ts)
            distinct = len({t["fault_id"] for t in ts})
            reps = len({t["repeat"] for t in ts})
            est = distinct >= ev_cfg["min_distinct_faults"] and reps >= ev_cfg["min_repeats"]
            out[g] = {"detected": k, "trials": len(ts), "distinct_faults": distinct, "recall": ratio(k, len(ts)),
                      "ci95": wilson(k, len(ts), z), "reliability": "ESTABLISHED" if est else "RELIABILITY_NOT_ESTABLISHED"}
        return out

    # 테스트 영역별 FPR
    fpr_area = {}
    for a in sorted({r["area"] for r in clean_exec}):
        ex = [r for r in clean_exec if r["area"] == a]
        k = sum(r["status"] == "FAIL" for r in ex)
        fpr_area[a] = {"fail_on_clean": k, "executed": len(ex), "fpr": ratio(k, len(ex)), "ci95": wilson(k, len(ex), z)}

    # 요구사항 커버리지
    all_reqs = set(req_meta)
    planned = {q for t in tests.values() for q in t["requirement_ids"]} & all_reqs
    executed_reqs = {q for r in clean_rows if r["status"] in EXECUTED for q in r["requirement_ids"]} & all_reqs

    # 상태 분포·실행률
    status_cnt = Counter(r["status"] for r in rows)
    exec_rate = ratio(status_cnt["PASS"] + status_cnt["FAIL"], len(rows))

    # 판정 일관성: (변형, 테스트)별 반복 간 최빈 판정 비율
    groups = defaultdict(list)
    for r in rows:
        groups[(r["variant"], r["test_id"])].append(r["status"])
    cons_vals, per_test_cons = [], defaultdict(list)
    for (v, tid), sts in groups.items():
        if len(sts) < 2:
            continue
        c = Counter(sts).most_common(1)[0][1] / len(sts)
        cons_vals.append(c)
        per_test_cons[tid].append(c)
    inconsistent = sorted({f"{v}:{t}" for (v, t), sts in groups.items() if len(set(sts)) > 1})

    # 증빙 일치율
    agr = [r["evidence_agrees"] for r in rows if r.get("evidence_agrees") is not None]

    # 결함별 요약
    per_fault = {}
    for f in used_faults:
        ts = [t for t in fault_trials if t["fault_id"] == f["id"]]
        k = sum(t["detected"] for t in ts)
        per_fault[f["id"]] = {"split": f["split"], "type": f["type"], "area": f["area"], "severity": f["severity"],
                              "requirement_ids": f["requirement_ids"], "detected": k, "trials": len(ts),
                              "rate": ratio(k, len(ts)),
                              "by_tests": sorted({x for t in ts for x in t["by_tests"]})}

    # 확신도(LLM 계획 테스트에만): 기대값이 틀린 테스트(clean FAIL) vs 나머지
    conf_rows = [(t.get("confidence"), tid in clean_bad) for tid, t in tests.items() if t.get("confidence") is not None]
    calib = None
    if conf_rows:
        good = [c for c, bad in conf_rows if not bad]
        badl = [c for c, bad in conf_rows if bad]
        calib = {"n": len(conf_rows), "mean_conf_correct_expectation": ratio(sum(good), len(good)),
                 "mean_conf_wrong_expectation": ratio(sum(badl), len(badl)), "n_wrong": len(badl)}

    # 시간·비용
    run_secs = sum(m.get("elapsed_s", 0) for m in manifests)
    llm = []
    for rd, m in zip(run_dirs, manifests):
        led = rd / "llm_ledger.jsonl"
        if led.exists():
            llm += [json.loads(x) for x in led.read_text(encoding="utf-8").splitlines() if x.strip()]
        pm = m.get("plan_meta", {})
        if pm.get("planner") == "llm" and not any(c.get("purpose") == "plan" for c in llm):
            llm.append({"purpose": "plan", "provider": pm.get("provider"), "model": pm.get("model"),
                        "input_tokens": pm.get("input_tokens", 0), "output_tokens": pm.get("output_tokens", 0),
                        "cost_usd": pm.get("cost_usd"), "is_mock": pm.get("is_mock")})
    costs = [c.get("cost_usd") for c in llm]
    is_mock = any(m.get("is_mock") for m in manifests)

    return {
        "label": "MOCK — 모델 성능 아님" if is_mock else "실측",
        "is_mock": is_mock,
        "runs": [m["run_id"] for m in manifests],
        "plan": manifests[0]["plan_meta"], "plan_sha256": manifests[0]["plan_sha256"],
        "splits": sorted({m["split"] for m in manifests}), "repeats": repeats,
        "n_tests": len(tests), "n_variants": len(variants), "n_faults": len(used_faults),
        "overall": {
            "precision": precision, "recall": recall, "f1": f1,
            "recall_ci95": wilson(det_n, n_trials, z), "precision_ci95": wilson(tp, tp + fp, z),
            "false_negative_rate": None if recall is None else round(1 - recall, 3),
            "false_positive_rate": ratio(clean_fail, len(clean_exec)),
            "fpr_ci95": wilson(clean_fail, len(clean_exec), z),
            "fault_level_recall": ratio(f_det, len(fault_level)),
            "fault_level_ci95": wilson(f_det, len(fault_level), z),
            "faults_detected": f_det, "faults_total": len(fault_level),
            "tp_findings": tp, "fp_findings": fp, "fault_trials": n_trials, "detected_trials": det_n,
            "requirement_coverage_planned": ratio(len(planned), len(all_reqs)),
            "requirement_coverage_executed": ratio(len(executed_reqs), len(all_reqs)),
            "uncovered_requirements": sorted(all_reqs - executed_reqs),
            "execution_rate": exec_rate, "status_counts": dict(status_cnt),
            "verdict_consistency": ratio(sum(cons_vals), len(cons_vals)),
            "inconsistent_cases": inconsistent,
            "evidence_agreement": ratio(sum(agr), len(agr)),
            "integrity_violations": sum(len(m.get("violations", [])) for m in manifests),
            "run_seconds": round(run_secs, 1),
            "mean_test_seconds": ratio(sum(r["duration_s"] for r in rows), len(rows)),
        },
        "by_severity": group_recall("severity"),
        "by_fault_area": group_recall("area"),
        "by_split": group_recall("split"),
        "fpr_by_test_area": fpr_area,
        "per_fault": per_fault,
        "false_positives": fp_list[:200],
        "false_positive_breakdown": dict(Counter(x["kind"] for x in fp_list)),
        "clean_failing_tests": sorted(clean_bad),
        "per_test_consistency": {t: round(min(v), 3) for t, v in per_test_cons.items()},
        "confidence_calibration": calib,
        "llm": {"calls": len(llm), "input_tokens": sum(c.get("input_tokens", 0) for c in llm),
                "output_tokens": sum(c.get("output_tokens", 0) for c in llm),
                "cost_usd": round(sum(costs), 6) if costs and all(c is not None for c in costs) else None,
                "cost_note": None if (costs and all(c is not None for c in costs)) else
                ("LLM 호출 없음" if not llm else "가격 미설정 — 토큰 수만 기록")},
        "fault_trials": fault_trials,
        "_rows": rows,  # 분류·실험 단계 입력 (리포트 저장 시 제외)
    }
