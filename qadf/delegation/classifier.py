"""AI 위임 가능 여부 분류. 종합 점수 → Level, 그다음 강제 승격 규칙이 점수보다 우선한다."""

from __future__ import annotations

from collections import defaultdict

from ..evaluate.metrics import load_req_meta
from ..runner import load_faults

LEVELS = {1: "AI_AUTONOMOUS", 2: "AI_WITH_SAMPLING", 3: "AI_WITH_HUMAN_REVIEW", 4: "HUMAN_REQUIRED"}
SEVERE = {"high", "critical"}


def _worst(vals: list[str], order: list[str]) -> str:
    return max(vals, key=order.index) if vals else order[0]


def classify(evaluation: dict, tests: dict, cfg: dict) -> list[dict]:
    dc = cfg["delegation"]
    ev_cfg = cfg["evaluation"]
    fv = dc["factor_values"]
    rules = dc["force_rules"]
    req_meta = load_req_meta()
    faults = load_faults()
    rows = evaluation["_rows"]
    trials = evaluation["fault_trials"]
    clean_bad = set(evaluation["clean_failing_tests"])
    cons = evaluation["per_test_consistency"]

    rows_by_test = defaultdict(list)
    for r in rows:
        rows_by_test[r["test_id"]].append(r)

    out = []
    for tid, t in tests.items():
        metas = [req_meta.get(q, {}) for q in t["requirement_ids"]]
        clarity = _worst([m.get("clarity", "high") for m in metas], ["high", "medium", "low"])
        impact = _worst([m.get("impact", "medium") for m in metas], ["low", "medium", "high", "critical"])
        env_gap = _worst([m.get("env_gap", "low") for m in metas], ["low", "medium", "high"])
        recov = _worst([m.get("recoverability", "easy") for m in metas], ["easy", "hard"])
        security = any(m.get("security") for m in metas)
        subjective = any(m.get("subjective") for m in metas)

        n_assert = sum(s["action"] == "assert" for s in t["steps"])
        n_judge = sum(s["action"] == "judge" for s in t["steps"])
        objective = 1.0 if n_assert and not n_judge else (0.3 if n_judge else 0.0)

        trs = rows_by_test[tid]
        clean = [r for r in trs if r["variant"] == "clean"]
        blocked_clean = any(r["status"] == "BLOCKED" for r in clean)
        inconclusive = any(r["status"] == "INCONCLUSIVE" for r in clean)
        observ = 0.0 if blocked_clean else (0.3 if inconclusive else 1.0)
        evidence_bad = any(r.get("evidence_agrees") is False for r in trs)
        repro = cons.get(tid, 1.0 if len(clean) <= 1 else None)

        # 이 테스트 요구사항과 관련된 결함에 대한 실측 탐지율(어느 테스트로든)
        rel_ids = {f["id"] for f in faults if set(f["requirement_ids"]) & set(t["requirement_ids"])}
        rel = [x for x in trials if x["fault_id"] in rel_ids]
        rel_distinct = len({x["fault_id"] for x in rel})
        rel_reps = len({x["repeat"] for x in rel})
        meas_recall = (sum(x["detected"] for x in rel) / len(rel)) if rel else None
        established = rel_distinct >= ev_cfg["min_distinct_faults"] and rel_reps >= ev_cfg["min_repeats"]
        severe_miss = [x["fault_id"] for x in rel if not x["detected"] and x["severity"] in SEVERE]

        factors = {
            "clarity": fv["clarity"][clarity],
            "objective": objective,
            "observability": observ,
            "reproducibility": repro if repro is not None else 0.5,
            "measured_recall": meas_recall if meas_recall is not None else 0.5,
            "impact": fv["impact"][impact],
            "security": 0.3 if security else 1.0,
            "subjective": 0.0 if subjective else 1.0,
            "env_gap": fv["env_gap"][env_gap],
            "recoverability": fv["recoverability"][recov],
        }
        w = dc["weights"]
        score = round(sum(factors[k] * w[k] for k in factors) / sum(w[k] for k in factors), 3)
        th = dc["thresholds"]
        level = 1 if score >= th["L1"] else 2 if score >= th["L2"] else 3 if score >= th["L3"] else 4
        score_level = level

        forced = []

        def force(rule: str, cond: bool, why: str):
            nonlocal level
            lv = rules.get(rule)
            if cond and lv:
                forced.append({"rule": rule, "min_level": lv, "why": why})
                level = max(level, lv)

        force("no_objective_criterion", n_assert == 0, "코드로 비교할 검증 기준(Assertion)이 없음")
        force("subjective", subjective, "주관적 사용성 판단이 필요한 요구사항")
        force("low_clarity", clarity == "low", "요구사항 기준이 모호함")
        force("unestablished_reliability", not established,
              f"신뢰성 미확립: 관련 결함 {rel_distinct}종·반복 {rel_reps}회 "
              f"(기준 {ev_cfg['min_distinct_faults']}종·{ev_cfg['min_repeats']}회)")
        force("security_or_critical", security or impact == "critical", f"보안 관련={security}, 영향도={impact}")
        force("high_impact", impact == "high", "비즈니스 영향 높음")
        force("hard_recovery", recov == "hard", "운영 유출 시 복구 어려움")
        force("severe_miss_history", bool(severe_miss), f"심각 결함 미탐 이력: {sorted(set(severe_miss))}")
        force("evidence_mismatch", evidence_bad, "판정과 증빙 재계산 불일치")
        force("blocked_in_clean", blocked_clean, "정상 버전에서도 실행 불가(BLOCKED) — 검증 환경 부족")
        force("low_reproducibility", repro is not None and repro < dc["reproducibility_min"],
              f"반복 판정 일관성 {repro} < {dc['reproducibility_min']}")
        force("high_env_gap", env_gap == "high", "테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등)")
        force("false_positive_in_clean", tid in clean_bad, "정상 버전에서 FAIL — 기대값 또는 테스트 자체 의심")

        reasons = [f"종합 점수 {score} → Level {score_level}"] + [f"[승격 L{f['min_level']}] {f['why']}" for f in forced]
        human_need = None
        if level >= 2:
            human_need = "; ".join(f["why"] for f in forced if f["min_level"] == level) or \
                f"종합 점수 {score}가 Level 1 기준({th['L1']}) 미달"
        out.append({
            "test_id": tid, "title": t.get("title", ""), "requirement_ids": t["requirement_ids"],
            "area": t.get("area", ""), "level": level, "level_name": LEVELS[level], "score": score,
            "score_level": score_level, "factors": factors, "forced": forced, "reasons": reasons,
            "human_intervention_reason": human_need, "measured_recall": meas_recall,
            "related_faults_tested": rel_distinct, "reliability": "ESTABLISHED" if established else "UNESTABLISHED",
            "impact": impact, "security": security,
        })
    return sorted(out, key=lambda x: (-x["level"], x["test_id"]))


def summarize(classes: list[dict]) -> dict:
    n = len(classes)
    cnt = {LEVELS[k]: sum(c["level"] == k for c in classes) for k in LEVELS}
    rule_cnt = defaultdict(int)
    for c in classes:
        for f in c["forced"]:
            rule_cnt[f["rule"]] += 1
    return {"n_tests": n, "levels": cnt,
            "autonomous_ratio": round(cnt["AI_AUTONOMOUS"] / n, 3) if n else None,
            "human_required_or_review": cnt["AI_WITH_HUMAN_REVIEW"] + cnt["HUMAN_REQUIRED"],
            "forced_rule_counts": dict(sorted(rule_cnt.items(), key=lambda x: -x[1]))}
