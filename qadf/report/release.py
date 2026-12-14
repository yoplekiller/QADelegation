"""최종 품질 평가 및 배포 권고 (명세 §27). 규칙 기반 '권고'일 뿐 — 배포 결정은 권한 있는 담당자가 한다.

평가 대상 빌드 = clean 변형(실험실에서 '실제로 내보낼 빌드'에 해당). 결함 변형은 신뢰성 측정용이라 권고에 쓰지 않는다.
판정 순서(먼저 걸리는 것):
1. RELEASE_NOT_RECOMMENDED : 대상 빌드 FAIL 중 사람이 결함으로 확정한 high/critical 건이 있음(confirmed_defects)
2. REVIEW_REQUIRED         : 확정 안 된 high/critical FAIL / 사람 필수 검증(L3·L4) 미완료 / 그 밖의 FAIL 원인 미확정
                             (AI FAIL 은 결함일 수도, AI 가 기대값을 잘못 세운 것일 수도 있으므로 단독으로 배포 불가 판정 안 함)
3. CONDITIONAL_RELEASE     : 미검증 요구사항·신뢰성 미확립 영역·체계적 False PASS 가 남아 있음
4. RELEASE_RECOMMENDED
"""

from __future__ import annotations

from collections import Counter, defaultdict

from ..evaluate.metrics import load_req_meta

ORDER = ["low", "medium", "high", "critical"]


def recommend(ev: dict, classes: list[dict], systematic: dict | None, gaps: dict | None,
              human: dict | None = None, confirmed_defects: set[str] | None = None) -> dict:
    confirmed_defects = confirmed_defects or set()
    meta = load_req_meta()
    rows = [r for r in ev["_rows"] if r["variant"] == "clean"]
    by_test = defaultdict(list)
    for r in rows:
        by_test[r["test_id"]].append(r)
    failing = []
    for tid, rs in by_test.items():
        cnt = Counter(r["status"] for r in rs)
        if cnt["FAIL"] * 2 > len(rs):
            imp = max((meta.get(q, {}).get("impact", "medium") for q in rs[0]["requirement_ids"]), key=ORDER.index)
            failing.append({"test_id": tid, "requirement_ids": rs[0]["requirement_ids"], "impact": imp,
                            "reason": rs[0].get("reason", "")[:160]})
    status = Counter(r["status"] for r in rows)
    mandatory = [c["test_id"] for c in classes if c["level"] >= 3]
    human_done = bool(human and human.get("reviewed"))
    sys_open = [x for x in (systematic or {}).get("systematic_false_pass", []) if x.get("status") == "UNRESOLVED"]
    not_est = sorted({c["area"] for c in classes if c["reliability"] != "ESTABLISHED"})
    uncovered = ev["overall"]["uncovered_requirements"]
    gap_b = [b for b in (gaps or {}).get("boundaries", []) if b["status"] != "COVERED"]

    reasons, result = [], None
    severe = [f for f in failing if f["impact"] in ("high", "critical")]
    sev_conf = [f for f in severe if f["test_id"] in confirmed_defects]
    if sev_conf:
        result = "RELEASE_NOT_RECOMMENDED"
        reasons.append("사람이 결함으로 확정한 영향도 high 이상 FAIL: " + ", ".join(f["test_id"] for f in sev_conf))
    elif severe:
        result = "REVIEW_REQUIRED"
        reasons.append(f"대상 빌드에서 영향도 high 이상 테스트 {len(severe)}개 FAIL — 결함인지 AI 기대값 오류인지 "
                       "사람 확인 전 배포 보류: " + ", ".join(f["test_id"] for f in severe))
    if result is None and (mandatory and not human_done):
        result = "REVIEW_REQUIRED"
        reasons.append(f"사람 필수 검증 {len(mandatory)}건 HUMAN_REVIEW_PENDING")
    if result is None and failing:
        result = "REVIEW_REQUIRED"
        reasons.append(f"대상 빌드 FAIL {len(failing)}건 원인 미확정")
    if result is None and (uncovered or not_est or sys_open or gap_b):
        result = "CONDITIONAL_RELEASE"
    if result is None:
        result = "RELEASE_RECOMMENDED"
    # 남은 위험은 결과와 무관하게 모두 기록
    if uncovered:
        reasons.append(f"미검증 요구사항: {uncovered}")
    if not_est:
        reasons.append(f"신뢰성 미확립 영역: {not_est}")
    if sys_open:
        reasons.append("미해결 체계적 False PASS: " + ", ".join(f"{x['fault_id']}/{x['req_id']}" for x in sys_open)
                       + " (실험실 결함 변형 기준 — 대상 빌드의 같은 영역도 AI 판정을 믿기 어려움)")
    if gap_b:
        reasons.append("경계값 미검증: " + ", ".join(f"{b['req_id']} {b['text']}({b['status']})" for b in gap_b))
    return {
        "recommendation": result,
        "decided_by": "규칙 기반 권고 — 최종 배포 결정은 권한 있는 담당자",
        "target_build": "clean",
        "scope": {"tests": len(by_test), "status_counts": dict(status),
                  "completion_rate": round((status["PASS"] + status["FAIL"]) / len(rows), 3) if rows else None,
                  "requirement_coverage": ev["overall"]["requirement_coverage_executed"]},
        "open_failures": failing,
        "human_mandatory_pending": [] if human_done else mandatory,
        "residual_risks": reasons,
        "additional_testing_needed": bool(uncovered or not_est or sys_open or gap_b or (mandatory and not human_done)),
    }
