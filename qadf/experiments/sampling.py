"""사람 개입 비율별 실험.

시뮬레이션 가정(SIMULATED — 사람 실측이 아님):
- 사람은 표본으로 고른 테스트를 다시 수행하고, 그 테스트 요구사항에 결함이 있으면 반드시 찾는다(완벽한 판정자).
- 사람은 정상 버전에서 오탐을 내지 않는다.
- 사람 1건 검증 시간은 설정값(가정).
따라서 시뮬레이션 수치는 "사람 개입의 상한 효과"다. 실제 사람 결과는 human_results 로 따로 넣는다.

선정 방식은 AI 출력(판정·일관성)과 요구사항 위험 메타만 본다. Ground Truth 는 보지 않는다.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict

from ..evaluate.metrics import load_req_meta
from ..runner import load_faults

IMPACT_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}
SEVERE = {"high", "critical"}


def _risk(test: dict, req_meta: dict) -> float:
    ms = [req_meta.get(q, {}) for q in test["requirement_ids"]]
    imp = max((IMPACT_RANK[m.get("impact", "medium")] for m in ms), default=1)
    sec = any(m.get("security") for m in ms)
    return imp / 3 + (0.5 if sec else 0)


def _unreliability(row: dict, cons: dict, classes: dict) -> float:
    u = 0.0
    if row["status"] in ("INCONCLUSIVE", "BLOCKED", "NOT_RUN"):
        u += 1.0
    u += 1 - cons.get(row["test_id"], 1.0)
    c = classes.get(row["test_id"])
    if c:
        u += (1 - c["score"]) + (0.3 if c["reliability"] != "ESTABLISHED" else 0)
    return u


def order_tests(strategy: str, rows: list[dict], tests: dict, req_meta: dict, cons: dict, classes: dict,
                rng: random.Random) -> list[str]:
    ids = [r["test_id"] for r in rows]
    by = {r["test_id"]: r for r in rows}
    if strategy == "random":
        ids = ids[:]
        rng.shuffle(ids)
        return ids
    if strategy == "risk":
        return sorted(ids, key=lambda t: (-_risk(tests[t], req_meta), t))
    if strategy == "reliability":
        return sorted(ids, key=lambda t: (-_unreliability(by[t], cons, classes), t))
    if strategy == "combined":
        return sorted(ids, key=lambda t: (-(_risk(tests[t], req_meta) + 0.5) * (_unreliability(by[t], cons, classes) + 0.1), t))
    raise ValueError(strategy)


def _outcome(fault, rows, sampled: set[str], ai_detected: bool) -> tuple[bool, bool]:
    """(AI 탐지 또는 사람 표본으로 잡힘, 사람이 잡음)"""
    if ai_detected:
        return True, False
    hit = any(r["test_id"] in sampled and set(r["requirement_ids"]) & set(fault["requirement_ids"]) for r in rows)
    return hit, hit


def run(evaluation: dict, tests: dict, classes_list: list[dict], cfg: dict) -> dict:
    ec = cfg["experiment"]
    req_meta = load_req_meta()
    faults = {f["id"]: f for f in load_faults()}
    cons = evaluation["per_test_consistency"]
    classes = {c["test_id"]: c for c in classes_list}
    rows = evaluation["_rows"]
    by_vr = defaultdict(list)
    for r in rows:
        by_vr[(r["variant"], r["repeat"])].append(r)
    detected = {(t["fault_id"], t["repeat"]): t["detected"] for t in evaluation["fault_trials"]}
    trial_keys = sorted(detected)
    n_tests = len(tests)
    minutes = ec["assumed_human_minutes_per_test"]
    ai_minutes = evaluation["overall"]["run_seconds"] / 60
    n_runs = len(by_vr) or 1
    n_reps = len({k for _, k in trial_keys}) or 1
    ai_minutes_per_suite = round(ai_minutes / n_runs, 2)

    def summarize_group(name, per_trial_sampled_fn, n_human, kind="SIMULATED", trials_n=1):
        residual = severe = human_caught = 0
        tot_res = tot_sev = tot_hc = 0
        for t in range(trials_n):
            residual = severe = human_caught = 0
            for (fid, k) in trial_keys:
                f = faults[fid]
                rs = by_vr[(fid, k)]
                sampled = per_trial_sampled_fn(rs, t)
                caught, by_human = _outcome(f, rs, sampled, detected[(fid, k)])
                if not caught:
                    residual += 1
                    severe += f["severity"] in SEVERE
                human_caught += by_human
            tot_res += residual
            tot_sev += severe
            tot_hc += human_caught
        n = len(trial_keys) or 1
        return {"group": name, "kind": kind, "human_tests_per_suite": n_human,
                "human_ratio": round(n_human / n_tests, 3) if n_tests else 0,
                "residual_faults_per_repeat": round(tot_res / trials_n / n_reps, 3),
                "residual_rate": round(tot_res / trials_n / n, 3),
                "severe_missed_rate": round(tot_sev / trials_n / n, 3),
                "caught_by_human_rate": round(tot_hc / trials_n / n, 3),
                "human_minutes_per_suite": n_human * minutes if kind == "SIMULATED" else None,
                "ai_minutes_per_suite": ai_minutes_per_suite}

    groups = []
    groups.append(summarize_group("AI 단독", lambda rs, t: set(), 0, kind="MEASURED"))
    groups.append(summarize_group("AI + 독립 검증(증빙 재계산)", lambda rs, t: set(), 0, kind="MEASURED")
                  | {"note": "재계산 검증은 판정 조작·증빙 불일치를 잡지만 새 결함은 찾지 않는다(탐지 수 동일)"})

    for ratio in ec["human_ratios"]:
        n_h = max(1, math.ceil(ratio * n_tests))
        for strat in ec["strategies"]:
            if strat == "random":
                trials = ec["random_trials"]

                def fn(rs, t, n_h=n_h):
                    rng = random.Random(ec["seed"] + t * 7919 + len(rs))
                    return set(order_tests("random", rs, tests, req_meta, cons, classes, rng)[:n_h])
                g = summarize_group(f"AI 전체 + 사람 {int(ratio*100)}% ({strat})", fn, n_h, trials_n=trials)
            else:
                def fn(rs, t, n_h=n_h, strat=strat):
                    return set(order_tests(strat, rs, tests, req_meta, cons, classes, random.Random(0))[:n_h])
                g = summarize_group(f"AI 전체 + 사람 {int(ratio*100)}% ({strat})", fn, n_h)
            groups.append(g | {"ratio": ratio, "strategy": strat})

    # Level 정책: L3·L4 전부 + L2 일부
    must = {c["test_id"] for c in classes_list if c["level"] >= 3}
    l2 = sorted(c["test_id"] for c in classes_list if c["level"] == 2)
    l2_n = math.ceil(len(l2) * ec["policy_l2_sample_ratio"])

    def policy_fn(rs, t):
        order = order_tests("combined", [r for r in rs if r["test_id"] in l2], tests, req_meta, cons, classes,
                            random.Random(0))
        return must | set(order[:l2_n])
    groups.append(summarize_group("Level 정책 (L3·L4 전부 + L2 일부)", policy_fn, len(must) + l2_n)
                  | {"strategy": "policy"})
    groups.append({"group": "사람 중심 수동 테스트", "kind": "NOT_RUN",
                   "note": "사람이 실제로 수행한 결과가 없어 기록하지 않음 (human-ingest 로 실측 입력 시 계산)"})
    return {"assumptions": {
        "human_oracle": "표본 테스트의 요구사항에 결함이 있으면 사람이 반드시 찾는다(상한 가정)",
        "human_false_positive": "사람 오탐 0 가정",
        "human_minutes_per_test": f"{minutes}분 (가정값, 실측 아님)",
        "unit": "결함 1개 × 반복 1회 = 시행 1건. residual_rate = 남은 결함 시행 비율"},
        "n_tests": n_tests, "fault_trials": len(trial_keys), "groups": groups}


def ingest_human(evaluation: dict, tests: dict, human_rows: list[dict]) -> dict:
    """사람이 실제 수행한 검증 결과(CSV) 반영 (실험 H1: 같은 TC 를 사람과 AI 가 실행). 채워진 행만 실측으로 센다.
    AI 가 사람 결과를 대신 채우지 않는다. 채워진 행이 없으면 HUMAN_VALIDATION_PENDING."""
    faults = {f["id"]: f for f in load_faults()}
    norm = {"P": "PASS", "PASS": "PASS", "F": "FAIL", "FAIL": "FAIL"}
    done = []
    for h in human_rows:
        s = norm.get((h.get("human_status") or "").strip().upper())
        if s:
            done.append(h | {"human_status": s})
    if not done:
        return {"kind": "HUMAN_VALIDATION_PENDING", "reviewed": 0, "rows": len(human_rows),
                "note": "사람이 채운 결과 없음 — 비교 지표를 계산하지 않는다"}
    caught, h_tp, h_fn, h_fp, h_tn = set(), 0, 0, 0, 0
    agree = comparable = 0
    minutes = 0.0
    for h in done:
        minutes += float(h.get("minutes") or 0)
        f = faults.get(h["variant"])
        t = tests.get(h["test_id"])
        positive = bool(f and t and set(t["requirement_ids"]) & set(f["requirement_ids"]))
        hs = h["human_status"]
        if positive:
            h_tp += hs == "FAIL"
            h_fn += hs == "PASS"
            if hs == "FAIL":
                caught.add((h["variant"], int(h["repeat"])))
        elif h["variant"] == "clean":
            h_fp += hs == "FAIL"
            h_tn += hs == "PASS"
        if h.get("ai_status") in ("PASS", "FAIL"):
            comparable += 1
            agree += h["ai_status"] == hs
    missed_by_ai = {(t["fault_id"], t["repeat"]) for t in evaluation["fault_trials"] if not t["detected"]}
    r = lambda k, n: round(k / n, 4) if n else None  # noqa: E731
    return {"kind": "MEASURED_HUMAN", "reviewed": len(done), "human_minutes": minutes,
            "minutes_per_test": r(minutes, len(done)),
            "human_confusion": {"TP": h_tp, "FN": h_fn, "TN": h_tn, "FP": h_fp},
            "human_detection_rate": r(h_tp, h_tp + h_fn), "human_FPR": r(h_fp, h_fp + h_tn),
            "ai_human_agreement": r(agree, comparable), "agreement_frac": f"{agree}/{comparable}",
            "faults_caught_that_ai_missed": len(caught & missed_by_ai),
            "human_false_positives": h_fp,
            "note": "결함 변형의 무관한 테스트는 혼동행렬에서 제외(부수 증상 가능)"}
