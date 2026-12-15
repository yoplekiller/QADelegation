"""위임 유형 v2.1 — 위험도별 기준·위임 후보·테스트 방식 구분 (2026-12-15, holdout2 결함 생성 전 고정).

기존 Level(L1~L4, classifier.py)은 바꾸지 않는다. 그 결과(강제 규칙·측정 근거)를 성격별로 다시 읽어 유형을 정한다.

유형
- AI_DELEGATED            완전 위임: TC 위험 등급의 미탐 상한 기준을 독립 결함군 표본으로 충족 (Critical 은 대상 아님)
- AI_DELEGATION_CANDIDATE 위임 후보: 결정론적으로 확인 가능한 검증(문구·입력값·정렬·계산)인데 표본이 모자람. 완전 위임율에 넣지 않음
- HYBRID                  AI 검증 + 사람 핵심 검증
- HUMAN_REQUIRED          사람 직접 검증 필수(객관 기준 없음·주관 판단)
- INSUFFICIENT_EVIDENCE   위임 판단 근거 부족

위험 등급(미탐률 단측 95% 상한, 미탐 0건일 때 필요한 독립 결함군 수): low 10%(29) / medium 5%(59) / high 2%(149) / critical 1%(299)
- 실험상 위임 판단 정책일 뿐 실제 서비스의 미탐 확률을 보장하지 않는다.
- High: 하이브리드 우선(기준을 채워야만 완전 위임). Critical: 완전 위임 없음 — AI 적극 활용 + 사람 필수 검증 + 최종 승인.

통계 원칙
- 표본 = 독립 결함군(defect_family_id, 같은 코드 위치에서 파생된 변형은 1개). 반복 실행 횟수는 표본이 아니다.
- 요구사항마다 따로 센다: 여러 요구사항을 다루는 TC 는 가장 표본이 적은 요구사항 기준(합산하지 않음).
- 계획(run)마다 따로 평가한다: 다른 계획이 같은 결함을 잡은 것을 표본으로 더하지 않는다.
- 기능(영역) 위험과 TC 위험을 분리: TC 위험 = 그 TC 가 검증하는 요구사항의 영향도, 기능 위험 = 같은 영역 요구사항 중 최고 → 최종 승인.
"""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from ..evaluate.metrics import load_req_meta
from ..report.tcs import USER_VIEW, describe_steps

TYPES = ["AI_DELEGATED", "AI_DELEGATION_CANDIDATE", "HYBRID", "HUMAN_REQUIRED", "INSUFFICIENT_EVIDENCE"]
KO = {"AI_DELEGATED": "완전 위임", "AI_DELEGATION_CANDIDATE": "위임 후보", "HYBRID": "하이브리드",
      "HUMAN_REQUIRED": "사람 필수", "INSUFFICIENT_EVIDENCE": "검증 근거 부족"}
TIERS = ["low", "medium", "high", "critical"]
SEVERE = {"high", "critical"}
CANDIDATE_KINDS = {"문구 일치", "입력값 검증", "정렬", "계산"}
METHODS = {"RULE": "규칙 기반 결정론적", "LLM_ASSERT": "LLM 계획 + 코드 Assertion 판정", "LLM_JUDGE": "LLM 결과 판정 포함"}
CALC_WORDS = ("total", "subtotal", "discount", "shipping_fee", "amount", "refund", "line_total")


def _rules(c: dict) -> set[str]:
    return {f["rule"] for f in c.get("forced", [])}


def required_n(bound: float) -> int:
    import math
    return math.ceil(math.log(0.05) / math.log(1 - bound))


def miss_upper(n: int) -> float:
    return round(1 - 0.05 ** (1 / n), 4) if n else 1.0


def method_of(test: dict) -> str:
    if any(s.get("action") == "judge" for s in test.get("steps", [])):
        return "LLM_JUDGE"
    return "RULE" if test.get("source") == "rule-boundary" else "LLM_ASSERT"


def check_kind(test: dict) -> str:
    st = test.get("steps", [])
    acts = {s.get("action") for s in st}
    asserts = [s for s in st if s.get("action") == "assert"]
    if "judge" in acts or not asserts:
        return "주관·기타"
    if acts & {"clock", "carrier"}:
        return "시간·외부 연동"
    tg = " ".join(str(s.get("target", "")) for s in asserts)
    if "browser" in acts or ".testids." in tg or "pg." in tg:
        return "문구 일치"
    if any(s.get("kind") == "sorted" for s in asserts):
        return "정렬"
    if any(w in tg for w in CALC_WORDS):
        return "계산"
    login_n = sum(s.get("action") == "login" for s in st)
    posts = [s for s in st if s.get("action") == "http" and s.get("method") == "POST" and not s.get("precondition")]
    if login_n <= 1 and posts and all(str(s.get("path", "")).startswith(("/api/signup", "/api/cart/items")) for s in posts):
        return "입력값 검증"
    if all(str(s.get("path", "")).startswith("/api/shipping") for s in st if s.get("action") == "http"):
        return "입력값 검증"
    return "상태·권한·흐름"


def build(classes: list[dict], tests: dict, ev: dict, cfg: dict, faults: dict) -> dict:
    pol = cfg["delegation_v2"]
    bounds = pol["risk_tier_miss_upper95"]
    meta = load_req_meta()
    rows = ev["_rows"]
    tr = ev["fault_trials"]
    tested = {x["fault_id"] for x in tr}
    missed_trial = {x["fault_id"] for x in tr if not x["detected"]}
    clean_bad = set(ev.get("clean_failing_tests", []))

    def tier_of(qs):
        return max((meta.get(q, {}).get("impact", "medium") for q in qs), key=TIERS.index, default="medium")

    area_tier = defaultdict(lambda: "low")
    for q, m in meta.items():
        a = m.get("area", "")
        area_tier[a] = max(area_tier[a], m.get("impact", "medium"), key=TIERS.index)

    def families(q):
        return {faults[f].get("defect_family_id", f) for f in tested if q in faults.get(f, {}).get("requirement_ids", [])}

    def high_risk(q):
        m = meta.get(q, {})
        return m.get("impact", "medium") in ("high", "critical")

    def final_approval(q):
        fa = pol["final_approval_if"]
        m = meta.get(q, {})
        feat = area_tier[m.get("area", "")]
        return (m.get("impact", "medium") in fa["impact"] or (fa.get("security") and m.get("security"))
                or m.get("recoverability", "easy") in fa["recoverability"] or feat in fa["impact"])

    per = {}
    for c in classes:
        tid = c["test_id"]
        t = tests[tid]
        r = _rules(c)
        why = {f["rule"]: f["why"] for f in c.get("forced", [])}
        qs = c["requirement_ids"]
        tier = tier_of(qs)
        bound = bounds[tier]
        n_by_req = {q: len(families(q)) for q in qs}
        n_min = min(n_by_req.values()) if n_by_req else 0
        any_miss = any(f in missed_trial for q in qs for f in tested if q in faults.get(f, {}).get("requirement_ids", []))
        upper = 1.0 if any_miss else miss_upper(n_min)
        meth, kind = method_of(t), check_kind(t)
        # 위험 규칙·전역 조건(커버리지)·미탐 상한은 위에서 따로 다루므로 나머지 L1 측정 조건만 본다
        other_unmet = [u for u in (c.get("l1_unmet_evidence_only") or [])
                       if not u.startswith(("미탐률 95% 상한", "요구사항 커버리지"))]
        trust = [x for x in pol["trust_loss_rules"] if x in r]
        ev_rules = [x for x in pol["evidence_rules"] if x in r and x != "unestablished_reliability"]
        reasons = []
        if any(x in r for x in pol["human_rules"]):
            typ = "HUMAN_REQUIRED"
            reasons = [why[x] for x in pol["human_rules"] if x in r]
        elif ev_rules:
            typ = "INSUFFICIENT_EVIDENCE"
            reasons = [why[x] for x in ev_rules]
        elif meth == "LLM_JUDGE":
            typ = "HYBRID"
            reasons = ["LLM 이 PASS/FAIL 을 판정 — 사람 판정과 비교한 LLM 판정 정확도 근거 없음"]
        elif trust or other_unmet:
            typ = "HYBRID"
            reasons = [why[x] for x in trust] + [f"완전 위임 조건 미달 — {u}" for u in other_unmet]
        elif upper <= bound and tier != "critical":
            typ = "AI_DELEGATED"
            reasons = [f"{tier} 기준 미탐 상한 {upper} ≤ {bound} (독립 결함군 {n_min}개)"]
        else:
            short = f"독립 결함군 {n_min}개 → 미탐 상한 {upper}, {tier} 기준 {bound} 충족에 {required_n(bound)}개 필요"
            if tier == "critical":
                typ = "HYBRID"
                reasons = ["Critical — 완전 위임 대상 아님(사람 필수 검증·최종 승인 유지)", short]
            elif kind in CANDIDATE_KINDS and meth != "LLM_JUDGE":
                typ = "AI_DELEGATION_CANDIDATE"
                reasons = [f"결정론적 확인 가능({kind}) — 표본 부족", short]
            elif n_min < 2:
                typ = "INSUFFICIENT_EVIDENCE"
                reasons = [short]
            else:
                typ = "HYBRID"
                reasons = [short]
        st = Counter(x["status"] for x in rows if x["variant"] == "clean" and x["test_id"] == tid)
        ai = st.most_common(1)[0][0] if st else "NOT_RUN"
        reason = next((x.get("reason", "") for x in rows if x["variant"] == "clean" and x["test_id"] == tid
                       and x["status"] == ai), "")
        per[tid] = {"test_id": tid, "title": c["title"], "requirement_ids": qs, "area": c["area"], "type": typ,
                    "type_reasons": reasons, "level_name": c["level_name"], "tc_risk_tier": tier,
                    "feature_risk_tier": max((area_tier[meta.get(q, {}).get("area", "")] for q in qs), key=TIERS.index,
                                             default="medium"),
                    "miss_upper95": upper, "required_bound": bound, "independent_families_min": n_min,
                    "families_by_requirement": n_by_req, "method": meth, "check_kind": kind,
                    "ai_result": ai, "ai_reason": reason, "impact": c["impact"], "security": c["security"],
                    "env_gap": c.get("env_gap"), "trust_loss_why": [why[x] for x in trust],
                    "severe_missed": c.get("severe_missed", []), "clean_false_fail": tid in clean_bad}

    # 사람이 수행할 TC — 유형 5가지 + AI FAIL·불확실 확인
    human = {}

    def pick(tid, cat, why, prio):
        h = human.setdefault(tid, {"cats": [], "reasons": [], "priority": prio})
        if cat not in h["cats"]:
            h["cats"].append(cat)
        h["reasons"].append(why)
        h["priority"] = min(h["priority"], prio)

    for tid, p in per.items():
        crit = p["tc_risk_tier"] == "critical" or p["security"]
        if p["type"] == "HUMAN_REQUIRED":
            pick(tid, "주관적 판단", "; ".join(p["type_reasons"]), "P1" if crit else "P2")
        if p["type"] == "INSUFFICIENT_EVIDENCE":
            if p["env_gap"] == "high":
                pick(tid, "운영 환경에서만 확인 가능", "테스트 환경이 모의(외부 연동 등) — " + "; ".join(p["type_reasons"]), "P2")
            else:
                pick(tid, "실험 근거 부족", "; ".join(p["type_reasons"]), "P1" if crit else "P2")
        if p["type"] == "AI_DELEGATION_CANDIDATE" and p["tc_risk_tier"] == "high":
            pick(tid, "실험 근거 부족", "High 위임 후보 — 표본 확보 전까지 사람 확인", "P2")
        if p["trust_loss_why"]:
            pick(tid, "AI 미탐지 이력", " / ".join(dict.fromkeys(p["trust_loss_why"])), "P1" if p["severe_missed"] else "P2")
        if p["type"] == "HYBRID" and p["method"] == "LLM_JUDGE":
            pick(tid, "주관적 판단", p["type_reasons"][0], "P2")
        if p["ai_result"] != "PASS":
            pick(tid, "AI FAIL·불확실 결과 확인", f"AI 결과 {p['ai_result']} — 결함인지 AI 오판인지 확인", "P1" if crit else "P2")
    reqs = sorted(set(meta) | {q for p in per.values() for q in p["requirement_ids"]})
    tests_of = defaultdict(list)
    for p in per.values():
        for q in p["requirement_ids"]:
            tests_of[q].append(p)
    k = pol.get("key_tc_per_high_risk_requirement", 1)
    for q in reqs:
        if not high_risk(q) or not tests_of[q]:
            continue
        if sum(1 for p in tests_of[q] if p["test_id"] in human) >= k:
            continue
        # 핵심 시나리오: 문구·단순 입력값 검증이 아닌 TC 우선, Assertion 많은 순
        cand = sorted((p for p in tests_of[q] if p["test_id"] not in human),
                      key=lambda p: (p["check_kind"] in CANDIDATE_KINDS,
                                     -sum(s["action"] == "assert" for s in tests[p["test_id"]]["steps"]), p["test_id"]))
        m = meta.get(q, {})
        for p in cand[:k]:
            pick(p["test_id"], "고위험 핵심 검증", f"{q} 영향도 {m.get('impact')}·보안 {bool(m.get('security'))} 핵심 시나리오 — AI PASS 여도 확인",
                 "P1" if m.get("impact") == "critical" or m.get("security") else "P2")

    mins = pol["assumed_minutes"]
    human_rows = []
    for tid, h in sorted(human.items(), key=lambda x: (x[1]["priority"], x[0])):
        p, t = per[tid], tests[tid]
        pre, data, proc, exp = describe_steps(t)
        area = meta.get(p["requirement_ids"][0], {}).get("area", p["area"]) if p["requirement_ids"] else p["area"]
        items = [USER_VIEW[area]] if area in USER_VIEW else []
        items += [f"기대 결과 '{e}' 를 직접 확인" for e in exp[:3]]
        human_rows.append({
            "Requirement ID": " ".join(p["requirement_ids"]), "Test Case ID": tid, "기능명": area,
            "테스트 제목": p["title"], "AI 위임 유형": KO[p["type"]], "TC 위험 등급": p["tc_risk_tier"],
            "기능 위험 등급": p["feature_risk_tier"], "테스트 방식": METHODS[p["method"]],
            "AI 테스트 실행 결과": p["ai_result"],
            "AI 판정 근거 및 증빙": (p["ai_reason"] or ("Assertion 전부 통과" if p["ai_result"] == "PASS" else "-"))[:200],
            "사람 검증 유형": " / ".join(h["cats"]), "사람 검증 필요 사유": " / ".join(h["reasons"]),
            "사람이 확인해야 하는 세부 항목": "\n".join(items) or "-", "우선순위": h["priority"],
            "사전 조건": "\n".join(pre) or "-", "테스트 절차": "\n".join(f"{i}. {x}" for i, x in enumerate(proc, 1)) or "-",
            "기대 결과": "\n".join(exp) or "(Assertion 없음 — 사람 판단)",
            "예상 수동 테스트 소요 시간(분, 가정)": mins[h["priority"]],
        })

    req_out = []
    for q in reqs:
        ts = tests_of.get(q, [])
        tset = {p["type"] for p in ts}
        if not ts:
            rt, why = "INSUFFICIENT_EVIDENCE", ["이 요구사항을 실행한 AI 테스트 없음"]
        elif "HUMAN_REQUIRED" in tset:
            rt, why = "HUMAN_REQUIRED", ["사람 필수 TC 포함"]
        elif "INSUFFICIENT_EVIDENCE" in tset:
            rt, why = "INSUFFICIENT_EVIDENCE", ["근거 부족 TC 포함"]
        elif tset == {"AI_DELEGATED"} and not final_approval(q):
            rt, why = "AI_DELEGATED", ["모든 TC 완전 위임 기준 충족"]
        elif tset <= {"AI_DELEGATED", "AI_DELEGATION_CANDIDATE"} and not final_approval(q):
            rt, why = "AI_DELEGATION_CANDIDATE", ["TC 가 위임 후보(표본 부족)"]
        else:
            rt, why = "HYBRID", ["AI 검증 + 사람 핵심 검증"]
        req_out.append({"requirement_id": q, "type": rt, "reasons": why,
                        "tc_risk_tier": meta.get(q, {}).get("impact", "medium"),
                        "feature_risk_tier": area_tier[meta.get(q, {}).get("area", "")],
                        "final_approval_required": bool(final_approval(q)),
                        "independent_families": len(families(q)),
                        "tests": {p["test_id"]: p["type"] for p in ts},
                        "human_tcs": sorted(p["test_id"] for p in ts if p["test_id"] in human)})

    return {"policy": pol, "tests": list(per.values()), "human_tcs": human_rows, "requirements": req_out,
            "metrics": metrics(per, human, human_rows, req_out, ev, faults, tests)}


def _rate(a, b):
    return round(a / b, 3) if b else None


def _method_detection(ev, faults, per):
    """테스트 방식별 엄격 탐지(결함 반복 단위) + clean 오경보."""
    rows, tr = ev["_rows"], ev["fault_trials"]
    bad = set(ev.get("clean_failing_tests", []))
    out = {}
    for meth in METHODS:
        ts = {t for t, p in per.items() if p["method"] == meth}
        if not ts:
            continue
        fails = defaultdict(set)
        for r in rows:
            if r["test_id"] in ts and r["status"] == "FAIL" and r["test_id"] not in bad:
                fails[(r["variant"], r["repeat"])].update(r["requirement_ids"])
        cover = {q for t in ts for q in per[t]["requirement_ids"]}
        rel = [x for x in tr if set(faults.get(x["fault_id"], {}).get("requirement_ids", [])) & cover]
        det = sum(1 for x in rel if fails[(x["fault_id"], x["repeat"])] & set(faults[x["fault_id"]]["requirement_ids"]))
        out[meth] = {"label": METHODS[meth], "tests": len(ts), "detected_trials": det, "related_trials": len(rel),
                     "rate": _rate(det, len(rel)), "clean_false_fail_tests": sorted(ts & bad)}
    return out


def metrics(per, human, human_rows, req_out, ev, faults, tests) -> dict:
    n = len(per)
    cnt = Counter(p["type"] for p in per.values())
    rows = ev["_rows"]
    deleg = {
        "n_tests": n, "counts": {t: cnt.get(t, 0) for t in TYPES},
        "ai_delegated_rate": _rate(cnt["AI_DELEGATED"], n),
        "delegation_candidate_rate": _rate(cnt["AI_DELEGATION_CANDIDATE"], n),
        "hybrid_rate": _rate(cnt["HYBRID"], n),
        "ai_applied_rate": _rate(cnt["AI_DELEGATED"] + cnt["HYBRID"], n),
        "human_centered_rate": _rate(cnt["HUMAN_REQUIRED"], n),
        "insufficient_evidence_rate": _rate(cnt["INSUFFICIENT_EVIDENCE"], n),
        "needs_human_class_rate": _rate(n - cnt["AI_DELEGATED"], n),
        "human_tc_count": len(human),
        "human_tc_by_category": dict(Counter(c for h in human.values() for c in h["cats"])),
        "hybrid_human_tc_count": sum(1 for t in human if per[t]["type"] == "HYBRID"),
        "manual_skippable_tc_count": n - len(human),
        "ai_execution_coverage": _rate(sum(1 for p in per.values() if p["ai_result"] in ("PASS", "FAIL")), n),
        "by_tc_risk_tier": {k: dict(Counter(p["type"] for p in per.values() if p["tc_risk_tier"] == k)) for k in TIERS},
        "by_check_kind": {k: dict(Counter(p["type"] for p in per.values() if p["check_kind"] == k))
                          for k in sorted({p["check_kind"] for p in per.values()})},
        "note": "적용률(완전+하이브리드)은 수동 테스트 절감률이 아니다. 위임 후보는 완전 위임율에 넣지 않는다.",
    }
    tr = ev["fault_trials"]
    per_fault = ev["units"]["fault"]["per_fault"]
    req_type = {r["requirement_id"]: r["type"] for r in req_out}

    def group(keyf):
        g = defaultdict(lambda: [0, 0])
        for x in tr:
            for k in keyf(x):
                g[k][0] += x["detected"]
                g[k][1] += 1
        return {k: {"detected": a, "trials": b, "rate": _rate(a, b)} for k, (a, b) in sorted(g.items())}

    freq = lambda x: faults.get(x["fault_id"], {}).get("requirement_ids", [])
    excl = set(ev.get("clean_failing_tests", []))
    raw_det = sum(any(r["variant"] == x["fault_id"] and r["repeat"] == x["repeat"] and r["status"] == "FAIL"
                      and set(r["requirement_ids"]) & set(freq(x)) for r in rows) for x in tr)
    fu = ev["units"]["fault"]
    cons = ev.get("per_test_consistency", {})
    false_pass = sorted(f for f, o in per_fault.items() if "FALSE_PASS" in o)
    fams = {faults[f].get("defect_family_id", f) for f in per_fault if f in faults}
    sy = ev.get("systematic") or {}
    rel = {
        "fault_detection": {"detected": fu["detected"], "n": fu["n"], "rate": fu["detection_rate"],
                            "cp95": fu["detection_cp95_two_sided"], "miss_upper95_one_sided": fu["miss_upper95_one_sided"]},
        "independent_families": len(fams),
        "sample_note": "결함 수와 독립 결함군 수(같은 코드 위치 파생 변형 = 1)를 구분. 반복 실행 횟수는 표본이 아님",
        "trial_detection_with_clean_fail_excluded": _rate(sum(x["detected"] for x in tr), len(tr)),
        "trial_detection_without_exclusion": _rate(raw_det, len(tr)),
        "excluded_clean_failing_tests": sorted(excl),
        "exclusion_reason": "정상 버전(clean) 반복 과반에서 FAIL — 기대값 또는 테스트 자체 의심이라 결함 탐지로 세지 않음",
        "by_requirement": group(lambda x: freq(x)),
        "by_fault_type": group(lambda x: [x.get("type") or "unknown"]),
        "by_delegation_type": group(lambda x: {req_type.get(q) for q in freq(x)} - {None}),
        "by_test_method": _method_detection(ev, faults, per),
        "false_negative_faults": sorted(f for f, o in per_fault.items() if o != "DETECTED"),
        "false_positive_rate_clean": ev["overall"].get("false_positive_rate"),
        "verdict_consistency": ev["overall"].get("verdict_consistency"),
        "consistency_note": "반복 판정 일관성은 정확도가 아니다(체계적 False PASS = 일관성 100%·정확도 0%)",
        "flaky_test_rate": _rate(sum(1 for v in cons.values() if v is not None and v < 1.0), len(cons)),
        "ai_pass_but_defect": {"faults": false_pass, "count": len(false_pass), "of_faults": fu["n"],
                               "rate": _rate(len(false_pass), fu["n"]),
                               "def": "결함 요구사항의 AI 테스트가 실행돼 PASS 했는데 정답 데이터셋(독립 Oracle)상 결함 존재"},
        "systematic_false_pass": [f"{x['fault_id']}/{x['req_id']}" for x in sy.get("systematic_false_pass", [])],
        "critical_high_missed": sorted(f for f, o in per_fault.items() if o != "DETECTED"
                                       and faults.get(f, {}).get("severity") in SEVERE),
        "n_faults": fu["n"],
    }
    llm = ev.get("llm") or {}
    hm = sum(r["예상 수동 테스트 소요 시간(분, 가정)"] for r in human_rows)
    res = {
        "measured": {"ai_run_seconds": ev["overall"].get("run_seconds"),
                     "llm_cost_krw": None if llm.get("cost_usd") is None else round(llm["cost_usd"] * 1400, 1),
                     "llm_calls": llm.get("calls")},
        "estimated": {"human_required_minutes": hm, "note": "assumed_minutes(P1/P2/P3) × 사람 수행 TC 수. 실측 아님"},
        "not_measured": ["기존 전체 수동 테스트 소요 시간", "AI 완전 위임에 따른 실제 절감 시간", "하이브리드 사람 수행 실측 시간",
                         "AI 결과·증빙 검토 시간", "자동화 유지보수 시간", "전체 QA 수행 시간", "실제 수동 QA 리소스 절감률"],
        "how_to_measure": "python -m qadf timing-sheet → 사람이 직접 수행·기록 → python -m qadf timing-report",
    }
    return {"delegation": deleg, "reliability": rel, "resources": res}


def render(d: dict, label: str) -> str:
    m = d["metrics"]
    dl, rl, rs = m["delegation"], m["reliability"], m["resources"]
    pct = lambda v: "N/A" if v is None else f"{v * 100:.1f}%"
    b = d["policy"]["risk_tier_miss_upper95"]
    L = [f"# 위임 보고서 v2.1 — {label}\n",
         "> 기존 Level(L1~L4) 결과는 그대로 두고 함께 산출. 정책: `config/qadf.yaml` delegation_v2. "
         "위험 등급별 미탐 상한(단측 95%) " + " / ".join(f"{k} {v:.0%}({required_n(v)}개)" for k, v in b.items())
         + " — 실험상 위임 판단 정책이며 실제 서비스 미탐 확률을 보장하지 않는다. 반복 PASS 횟수는 근거로 쓰지 않는다.\n"]

    def req_list(t):
        rs_ = [r for r in d["requirements"] if r["type"] == t]
        return ", ".join(r["requirement_id"] + (" (최종 승인)" if r["final_approval_required"] else "") for r in rs_) or "없음"

    L += ["## 1. AI 완전 위임 가능 영역", req_list("AI_DELEGATED"),
          "\n## 1-1. 위임 후보 영역 (표본 부족 — 완전 위임율에 포함 안 함)", req_list("AI_DELEGATION_CANDIDATE"),
          "\n## 2. AI 하이브리드 위임 영역", req_list("HYBRID"),
          "\n## 3. 사람 필수 검증 영역", req_list("HUMAN_REQUIRED"),
          "\n## 4. 검증 근거 부족 영역", req_list("INSUFFICIENT_EVIDENCE"), ""]
    L += ["## 5. 사람이 수행해야 하는 테스트케이스\n",
          "| 우선 | TC | REQ | 위임 유형 | TC/기능 위험 | 사람 검증 유형 | AI 결과 | 사유 |", "|---|---|---|---|---|---|---|---|"]
    for r in d["human_tcs"]:
        L.append(f"| {r['우선순위']} | {r['Test Case ID']} {r['테스트 제목'][:28]} | {r['Requirement ID']} | {r['AI 위임 유형']} | "
                 f"{r['TC 위험 등급']}/{r['기능 위험 등급']} | {r['사람 검증 유형']} | {r['AI 테스트 실행 결과']} | {r['사람 검증 필요 사유'][:110]} |")
    L.append("\n상세(사전 조건·절차·기대 결과·세부 확인 항목·예상 시간): `human_tcs_v2.csv`\n")
    c = dl["counts"]
    L += ["## 6. AI 위임·협업 적용률\n", "| 지표 | 값 |", "|---|---|",
          f"| 전체 TC | {dl['n_tests']} |",
          f"| AI 완전 위임율 (확정) | {pct(dl['ai_delegated_rate'])} ({c['AI_DELEGATED']}) |",
          f"| 위임 후보 비율 (확정 아님) | {pct(dl['delegation_candidate_rate'])} ({c['AI_DELEGATION_CANDIDATE']}) |",
          f"| 하이브리드 위임율 | {pct(dl['hybrid_rate'])} ({c['HYBRID']}) |",
          f"| AI 위임·협업 적용률 (완전+하이브리드) | {pct(dl['ai_applied_rate'])} |",
          f"| 사람 중심 검증 비율 | {pct(dl['human_centered_rate'])} ({c['HUMAN_REQUIRED']}) |",
          f"| 검증 근거 부족 비율 | {pct(dl['insufficient_evidence_rate'])} ({c['INSUFFICIENT_EVIDENCE']}) |",
          f"| 사람 수행 TC 수 (하이브리드 중) | {dl['human_tc_count']} ({dl['hybrid_human_tc_count']}) |",
          f"| 사람 수행 TC 유형별 | {', '.join(f'{k} {v}' for k, v in dl['human_tc_by_category'].items())} |",
          f"| 수동 테스트 생략 가능 TC 수 | {dl['manual_skippable_tc_count']} |",
          f"| AI 테스트 실행 커버리지 | {pct(dl['ai_execution_coverage'])} |",
          "\n**TC 위험 등급별 유형**: " + "; ".join(f"{k}: {v}" for k, v in dl["by_tc_risk_tier"].items() if v),
          "\n**검증 종류별 유형**: " + "; ".join(f"{k}: {v}" for k, v in dl["by_check_kind"].items()),
          f"\n> {dl['note']}\n"]
    L += ["## 6-1. 테스트 방식별 신뢰도\n", "| 방식 | TC | 관련 결함 반복 중 탐지 | clean 오경보 TC |", "|---|---|---|---|"]
    for k, v in rl["by_test_method"].items():
        L.append(f"| {v['label']} | {v['tests']} | {v['detected_trials']}/{v['related_trials']} ({pct(v['rate'])}) | "
                 f"{', '.join(v['clean_false_fail_tests']) or '0'} |")
    L.append("\n> 규칙 기반이라고 정확하다고 보지 않는다 — 같은 미탐 상한 기준을 적용한다. LLM 판정 TC 는 사람 판정과 비교한 "
             "정확도 근거가 생기기 전까지 하이브리드 상한.\n")
    L += ["## 7. 실제 수동 테스트 절감률\n",
          "**N/A — 실측 없음.** " + rs["how_to_measure"],
          f"- 실측: AI 실행 {rs['measured']['ai_run_seconds']}초, LLM 비용 {rs['measured']['llm_cost_krw']}원",
          f"- 추정(가정): 사람 수행 TC {dl['human_tc_count']}개 × 가정 시간 = {rs['estimated']['human_required_minutes']}분",
          "- 미측정: " + ", ".join(rs["not_measured"]) + "\n"]
    fd = rl["fault_detection"]
    L += ["## 8. 위임 분류에 따른 잔여 위험\n",
          f"- 결함 탐지 {fd['detected']}/{fd['n']} ({pct(fd['rate'])}, 95% CI {fd['cp95']}), 미탐 단측 95% 상한 {fd['miss_upper95_one_sided']}",
          f"- 표본: 결함 {rl['n_faults']}개 = 독립 결함군 {rl['independent_families']}개 ({rl['sample_note']})",
          f"- 미탐 결함: {', '.join(rl['false_negative_faults']) or '없음'} · Critical/High 미탐: {', '.join(rl['critical_high_missed']) or '0건'}",
          f"- 정상 버전 오경보율 {rl['false_positive_rate_clean']} · 판정 일관성 {rl['verdict_consistency']} ({rl['consistency_note']}) · Flaky TC {pct(rl['flaky_test_rate'])}",
          f"- clean 과반 FAIL 테스트 제외 전/후 반복 탐지율: {pct(rl['trial_detection_without_exclusion'])} → {pct(rl['trial_detection_with_clean_fail_excluded'])} "
          f"(제외 {len(rl['excluded_clean_failing_tests'])}개: {', '.join(rl['excluded_clean_failing_tests']) or '-'})",
          "- 위임 유형별 결함 탐지(관련 요구사항 유형 기준): " + ", ".join(
              f"{KO[k]} {v['detected']}/{v['trials']}" for k, v in rl["by_delegation_type"].items()),
          "- 최종 승인 필요 요구사항: " + (", ".join(r["requirement_id"] for r in d["requirements"] if r["final_approval_required"]) or "없음"),
          ""]
    ap = rl["ai_pass_but_defect"]
    L += ["## 9. AI 가 PASS 했지만 실제 결함이 존재했던 사례\n",
          f"- {ap['count']}/{ap['of_faults']} 결함 ({pct(ap['rate'])}) — {ap['def']}",
          f"- 결함: {', '.join(ap['faults']) or '없음'}",
          f"- 체계적 False PASS(반복 전부 PASS): {', '.join(rl['systematic_false_pass']) or '없음'}\n"]
    L += ["## 10. 위임 수준을 높이기 위해 추가로 필요한 검증\n"]
    gap = defaultdict(list)
    for p in d["tests"]:
        if p["type"] == "AI_DELEGATION_CANDIDATE":
            gap[p["tc_risk_tier"]].append((p["test_id"], p["independent_families_min"]))
    for t, xs in gap.items():
        need = required_n(b[t])
        L.append(f"- {t} 위임 후보 {len(xs)}개: 요구사항별 독립 결함군 최소 {min(n for _, n in xs)}~{max(n for _, n in xs)}개 → "
                 f"미탐 0건으로 {need}개 필요")
    L.append("- 미탐 이력 TC: 원인 개선 후 새 독립 결함(holdout)으로 재검증")
    L.append("- LLM 판정 TC: 사람 판정과 비교(H1)해 판정 정확도 근거 확보")
    L.append("- 사람 시간 실측(A: 전체 수동 vs B: AI+사람 핵심) — `qadf timing-sheet`\n")
    return "\n".join(L)


def write(out: Path, d: dict, label: str) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    p1 = out / "delegation_v2.json"
    p1.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    p2 = out / "delegation_v2.md"
    p2.write_text(render(d, label), encoding="utf-8")
    p3 = out / "human_tcs_v2.csv"
    with p3.open("w", newline="", encoding="utf-8-sig") as f:
        keys = list(d["human_tcs"][0].keys()) if d["human_tcs"] else ["Test Case ID"]
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(d["human_tcs"])
    return [p1, p2, p3]


# ---- 승격·강등 이력 (요구사항 단위, 추가만) ----
from .. import ROOT  # noqa: E402

TYPE_HISTORY = ROOT / "runs" / "delegation_type_history.jsonl"
# 승격 사다리(순위). HUMAN_REQUIRED 는 사다리 밖. 위임 후보와 하이브리드는 같은 단계
RANK = {"INSUFFICIENT_EVIDENCE": 0, "AI_DELEGATION_CANDIDATE": 1, "HYBRID": 1, "AI_DELEGATED": 2}


def requirement_text_sha() -> dict:
    import hashlib
    import re
    doc = (ROOT / "datasets" / "requirements" / "shop_requirements.md").read_text(encoding="utf-8")
    out = {}
    for line in doc.splitlines():
        m = re.match(r"\|\s*(REQ-[A-Z]+-\d+)\s*\|(.*)\|\s*$", line)
        if m:
            out[m.group(1)] = hashlib.sha256(m.group(2).strip().encode()).hexdigest()[:12]
    return out


def decide(prev: dict | None, computed: str, ctx: dict, pol: dict) -> tuple[str, str, list[str]]:
    """(적용 유형, 결정, 재평가 사유). 강등·HUMAN_REQUIRED 는 즉시, 승격은 한 단계씩, 근거 변경 시 완전 위임 보류."""
    changed = [k for k in pol["revalidate_on"] if prev and prev.get(k) != ctx.get(k)]
    if prev is None:
        applied, dec = computed, "INITIAL"
    else:
        pt = prev["applied_type"]
        if computed == pt:
            applied, dec = computed, "UNCHANGED"
        elif computed == "HUMAN_REQUIRED" or pt == "HUMAN_REQUIRED":
            applied, dec = computed, "RECLASSIFIED"
        elif RANK[computed] <= RANK[pt]:
            applied, dec = computed, ("DOWNGRADE" if RANK[computed] < RANK[pt] else "RECLASSIFIED")
        elif RANK[computed] == RANK[pt] + 1:
            applied, dec = computed, "UPGRADE"
        else:
            applied, dec = "HYBRID", "UPGRADE_ONE_STEP"
    if changed and applied == "AI_DELEGATED":
        applied, dec = "HYBRID", "REVALIDATION_REQUIRED"
    return applied, dec, changed


def record_types(d: dict, ctx: dict, cfg: dict, path: Path = TYPE_HISTORY) -> list[dict]:
    import time
    pol = cfg["delegation_v2"]
    prev = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                e = json.loads(line)
                prev[e["requirement_id"]] = e
    shas = requirement_text_sha()
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    out = []
    for r in d["requirements"]:
        q = r["requirement_id"]
        c = ctx | {"requirement_text_sha": shas.get(q)}
        applied, dec, changed = decide(prev.get(q), r["type"], c, pol)
        if dec == "UNCHANGED" and not changed and prev.get(q, {}).get("plan_hash") == c.get("plan_hash"):
            continue
        out.append({"requirement_id": q, "previous_type": (prev.get(q) or {}).get("applied_type"),
                    "computed_type": r["type"], "applied_type": applied, "decision": dec,
                    "revalidation_triggers": changed, "reasons": r["reasons"], "changed_at": now,
                    "reviewer": None, "reviewer_note": "자동 산정 — 사람 검토 전"} | c)
    if out:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            for e in out:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return out
