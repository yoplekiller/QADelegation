"""위임 유형 v2 — AI_DELEGATED / HYBRID / HUMAN_REQUIRED / INSUFFICIENT_EVIDENCE (2026-12-15).

기존 Level(L1~L4, classifier.py)은 바꾸지 않고, 그 결과(강제 규칙·측정 근거)를 성격별로 다시 읽어 유형을 정한다.
- 위험 메타데이터(사람 판단: 영향도·보안·복구) 와 측정 신뢰도(실험: 탐지율·미탐·오경보·일관성·표본 수)를 분리한다.
- 테스트 단위: 위험도가 높다는 이유만으로 사람에게 보내지 않는다. 고위험 기능은 요구사항 단위로 '최종 승인' + 핵심 TC 사람 검증.
- 반복 PASS 횟수는 판정 정확도 근거가 아니다: AI_DELEGATED 는 결함 기반 측정(탐지율·미탐 상한)으로만 연다.
판정 순서(먼저 걸리는 것)
1. HUMAN_REQUIRED        : 객관 기준(Assertion) 없음 / 주관 판단
2. INSUFFICIENT_EVIDENCE : 관련 결함 표본 부족 / 요구사항 모호 / clean 에서 실행 불가·FAIL / 증빙 불일치 / 반복 불안정 / 환경 차이 큼
3. AI_DELEGATED          : 신뢰 손실 이력 없고, 측정 근거만으로 l1_criteria 전부 충족
4. HYBRID                : 그 외(근거는 있으나 완전 위임 기준 미달, 또는 미탐 이력 — 해당 TC 는 사람 필수)
"""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from ..evaluate.metrics import load_req_meta
from ..report.tcs import USER_VIEW, describe_steps

TYPES = ["AI_DELEGATED", "HYBRID", "HUMAN_REQUIRED", "INSUFFICIENT_EVIDENCE"]
KO = {"AI_DELEGATED": "완전 위임", "HYBRID": "하이브리드", "HUMAN_REQUIRED": "사람 필수",
      "INSUFFICIENT_EVIDENCE": "검증 근거 부족"}
SEVERE = {"high", "critical"}


def _rules(c: dict) -> set[str]:
    return {f["rule"] for f in c.get("forced", [])}


def test_type(c: dict, pol: dict) -> tuple[str, list[str]]:
    r = _rules(c)
    why = {f["rule"]: f["why"] for f in c.get("forced", [])}
    hit = [x for x in pol["human_rules"] if x in r]
    if hit:
        return "HUMAN_REQUIRED", [why[x] for x in hit]
    hit = [x for x in pol["evidence_rules"] if x in r]
    if hit:
        return "INSUFFICIENT_EVIDENCE", [why[x] for x in hit]
    trust = [x for x in pol["trust_loss_rules"] if x in r]
    unmet = c.get("l1_unmet_evidence_only") or []
    if not trust and not unmet:
        return "AI_DELEGATED", ["측정 근거로 완전 위임 기준 전부 충족(위험 메타데이터와 별개)"]
    return "HYBRID", [why[x] for x in trust] + [f"완전 위임 기준 미달 — {u}" for u in unmet]


def _clean_status(rows, tid):
    sts = Counter(r["status"] for r in rows if r["variant"] == "clean" and r["test_id"] == tid)
    if not sts:
        return "NOT_RUN", ""
    st = sts.most_common(1)[0][0]
    reason = next((r.get("reason", "") for r in rows if r["variant"] == "clean" and r["test_id"] == tid
                   and r["status"] == st), "")
    return st, reason


def build(classes: list[dict], tests: dict, ev: dict, cfg: dict, faults: dict) -> dict:
    pol = cfg["delegation_v2"]
    meta = load_req_meta()
    rows = ev["_rows"]
    fa = pol["final_approval_if"]

    def high_risk(q):
        m = meta.get(q, {})
        return m.get("impact", "medium") in ("high", "critical") or m.get("security") or m.get("recoverability") == "hard"

    def final_approval(q):
        m = meta.get(q, {})
        return (m.get("impact", "medium") in fa["impact"] or (fa.get("security") and m.get("security"))
                or m.get("recoverability", "easy") in fa["recoverability"])

    # 1) 테스트 단위 유형
    per = {}
    for c in classes:
        t, why = test_type(c, pol)
        st, reason = _clean_status(rows, c["test_id"])
        per[c["test_id"]] = {"test_id": c["test_id"], "title": c["title"], "requirement_ids": c["requirement_ids"],
                             "area": c["area"], "type": t, "type_reasons": why, "level_name": c["level_name"],
                             "ai_result": st, "ai_reason": reason, "impact": c["impact"], "security": c["security"],
                             "risk_rules": [f["why"] for f in c["forced"] if f["rule"] in pol["risk_rules"]],
                             "trust_loss": [f["rule"] for f in c["forced"] if f["rule"] in pol["trust_loss_rules"]],
                             "trust_loss_why": [f["why"] for f in c["forced"] if f["rule"] in pol["trust_loss_rules"]],
                             "severe_missed": c.get("severe_missed", []), "related_missed": c.get("related_missed", [])}

    # 2) 사람이 실제 수행할 TC 선정
    human = {}

    def pick(tid, why, prio):
        h = human.setdefault(tid, {"reasons": [], "priority": prio})
        h["reasons"].append(why)
        h["priority"] = min(h["priority"], prio)

    for tid, p in per.items():
        crit = p["impact"] == "critical" or p["security"]
        if p["type"] == "HUMAN_REQUIRED":
            pick(tid, "사람 필수: " + "; ".join(p["type_reasons"]), "P1" if crit else "P2")
        elif p["type"] == "INSUFFICIENT_EVIDENCE":
            pick(tid, "검증 근거 부족 — AI PASS 만으로 종료 불가: " + "; ".join(p["type_reasons"]), "P1" if crit else "P2")
        if p["trust_loss"]:
            pick(tid, "AI 가 놓친 이력(놓칠 가능성 높음): " + " / ".join(dict.fromkeys(p["trust_loss_why"])),
                 "P1" if p["severe_missed"] else "P2")
        if not p["ai_result"].startswith("PASS"):
            pick(tid, f"AI 결과 {p['ai_result']} — 결함인지 AI 기대값 오류인지 확인", "P1" if crit else "P2")
    reqs = sorted(set(meta) | {q for p in per.values() for q in p["requirement_ids"]})
    tests_of = defaultdict(list)
    for p in per.values():
        for q in p["requirement_ids"]:
            tests_of[q].append(p)
    k = pol.get("key_tc_per_high_risk_requirement", 1)
    for q in reqs:
        if not high_risk(q) or not tests_of[q]:
            continue
        already = [p for p in tests_of[q] if p["test_id"] in human]
        if len(already) >= k:
            continue
        cand = sorted((p for p in tests_of[q] if p["test_id"] not in human),
                      key=lambda p: (-sum(s["action"] == "assert" for s in tests[p["test_id"]]["steps"]), p["test_id"]))
        m = meta.get(q, {})
        for p in cand[:k - len(already)]:
            pick(p["test_id"], f"{q} 고위험(영향도 {m.get('impact', 'medium')}, 보안 {bool(m.get('security'))}) 핵심 시나리오 — AI PASS 여도 확인",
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
            "테스트 제목": p["title"], "AI 위임 유형": KO[p["type"]], "AI 테스트 실행 결과": p["ai_result"],
            "AI 판정 근거 및 증빙": (p["ai_reason"] or ("Assertion 전부 통과" if p["ai_result"] == "PASS" else "-"))[:200],
            "사람 검증 필요 여부": "필수", "사람 검증 필요 사유": " / ".join(h["reasons"]),
            "사람이 확인해야 하는 세부 항목": "\n".join(items) or "-", "우선순위": h["priority"],
            "사전 조건": "\n".join(pre) or "-", "테스트 절차": "\n".join(f"{i}. {x}" for i, x in enumerate(proc, 1)) or "-",
            "기대 결과": "\n".join(exp) or "(Assertion 없음 — 사람 판단)",
            "예상 수동 테스트 소요 시간(분, 가정)": mins[h["priority"]],
        })

    # 3) 요구사항 단위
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
        elif tset == {"AI_DELEGATED"} and not high_risk(q):
            rt, why = "AI_DELEGATED", ["모든 TC 완전 위임 기준 충족"]
        else:
            rt, why = "HYBRID", ["TC 일부 완전 위임 기준 미달 또는 고위험 기능"]
        rel = [f for f in faults.values() if q in f.get("requirement_ids", [])]
        req_out.append({"requirement_id": q, "type": rt, "reasons": why,
                        "final_approval_required": final_approval(q), "high_risk": bool(high_risk(q)),
                        "tests": {p["test_id"]: p["type"] for p in ts},
                        "human_tcs": sorted(p["test_id"] for p in ts if p["test_id"] in human),
                        "related_faults_in_dataset": len(rel)})

    return {"policy": {k: pol[k] for k in pol}, "tests": list(per.values()), "human_tcs": human_rows,
            "requirements": req_out, "metrics": metrics(per, human, human_rows, req_out, ev, faults, tests)}


def _rate(a, b):
    return round(a / b, 3) if b else None


def metrics(per, human, human_rows, req_out, ev, faults, tests) -> dict:
    n = len(per)
    cnt = Counter(p["type"] for p in per.values())
    rows = ev["_rows"]
    deleg = {
        "n_tests": n, "counts": {t: cnt.get(t, 0) for t in TYPES},
        "ai_delegated_rate": _rate(cnt["AI_DELEGATED"], n),
        "hybrid_rate": _rate(cnt["HYBRID"], n),
        "ai_applied_rate": _rate(cnt["AI_DELEGATED"] + cnt["HYBRID"], n),
        "human_centered_rate": _rate(cnt["HUMAN_REQUIRED"], n),
        "insufficient_evidence_rate": _rate(cnt["INSUFFICIENT_EVIDENCE"], n),
        "needs_human_class_rate": _rate(n - cnt["AI_DELEGATED"], n),
        "human_tc_count": len(human),
        "hybrid_human_tc_count": sum(1 for t in human if per[t]["type"] == "HYBRID"),
        "manual_skippable_tc_count": n - len(human),
        "ai_execution_coverage": _rate(sum(1 for p in per.values() if p["ai_result"] in ("PASS", "FAIL")), n),
        "note": "AI 위임·협업 적용률은 수동 테스트 절감률이 아니다. 사람 수행 TC 수는 human_tc_count 로 따로 본다.",
    }
    # 신뢰도
    tr = ev["fault_trials"]
    per_fault = ev["units"]["fault"]["per_fault"]
    req_type = {r["requirement_id"]: r["type"] for r in req_out}
    by_type = defaultdict(lambda: [0, 0])
    for x in tr:
        for t in {req_type.get(q) for q in faults.get(x["fault_id"], {}).get("requirement_ids", [])} - {None}:
            by_type[t][0] += x["detected"]
            by_type[t][1] += 1
    by_req = defaultdict(lambda: [0, 0])
    for x in tr:
        for q in faults.get(x["fault_id"], {}).get("requirement_ids", []):
            by_req[q][0] += x["detected"]
            by_req[q][1] += 1
    by_ftype = defaultdict(lambda: [0, 0])
    for x in tr:
        by_ftype[x.get("type") or "unknown"][0] += x["detected"]
        by_ftype[x.get("type") or "unknown"][1] += 1
    # clean 과반 FAIL 테스트 제외 전/후
    excl = set(ev.get("clean_failing_tests", []))
    raw_det = 0
    for x in tr:
        reqs = set(faults.get(x["fault_id"], {}).get("requirement_ids", []))
        raw_det += any(r["variant"] == x["fault_id"] and r["repeat"] == x["repeat"] and r["status"] == "FAIL"
                       and set(r["requirement_ids"]) & reqs for r in rows)
    fu = ev["units"]["fault"]
    cons = ev.get("per_test_consistency", {})
    false_pass = sorted(f for f, o in per_fault.items() if "FALSE_PASS" in o)
    severe_missed = sorted(f for f, o in per_fault.items() if o != "DETECTED"
                           and faults.get(f, {}).get("severity") in SEVERE)
    sy = ev.get("systematic") or {}
    rel = {
        "fault_detection": {"detected": fu["detected"], "n": fu["n"], "rate": fu["detection_rate"],
                            "cp95": fu["detection_cp95_two_sided"], "miss_upper95_one_sided": fu["miss_upper95_one_sided"]},
        "trial_detection_with_clean_fail_excluded": _rate(sum(x["detected"] for x in tr), len(tr)),
        "trial_detection_without_exclusion": _rate(raw_det, len(tr)),
        "excluded_clean_failing_tests": sorted(excl),
        "exclusion_reason": "정상 버전(clean) 반복 과반에서 FAIL — 기대값 또는 테스트 자체 의심이라 결함 탐지로 세지 않음",
        "by_requirement": {q: {"detected": a, "trials": b, "rate": _rate(a, b)} for q, (a, b) in sorted(by_req.items())},
        "by_fault_type": {k: {"detected": a, "trials": b, "rate": _rate(a, b)} for k, (a, b) in sorted(by_ftype.items())},
        "by_delegation_type": {k: {"detected": a, "trials": b, "rate": _rate(a, b)} for k, (a, b) in sorted(by_type.items())},
        "false_negative_faults": sorted(f for f, o in per_fault.items() if o != "DETECTED"),
        "false_positive_rate_clean": ev["overall"].get("false_positive_rate"),
        "verdict_consistency": ev["overall"].get("verdict_consistency"),
        "flaky_test_rate": _rate(sum(1 for v in cons.values() if v is not None and v < 1.0), len(cons)),
        "ai_pass_but_defect": {"faults": false_pass, "count": len(false_pass), "of_faults": fu["n"],
                               "rate": _rate(len(false_pass), fu["n"]),
                               "def": "결함 요구사항의 AI 테스트가 실행돼 PASS 했는데 독립 Oracle(정답 데이터셋)상 결함 존재"},
        "systematic_false_pass": [f"{x['fault_id']}/{x['req_id']}" for x in sy.get("systematic_false_pass", [])],
        "critical_high_missed": severe_missed,
        "n_faults": fu["n"],
    }
    llm = ev.get("llm") or {}
    hm = sum(r["예상 수동 테스트 소요 시간(분, 가정)"] for r in human_rows)
    res = {
        "measured": {"ai_run_seconds": ev["overall"].get("run_seconds"),
                     "llm_cost_krw": None if llm.get("cost_usd") is None else round(llm["cost_usd"] * 1400, 1),
                     "llm_calls": llm.get("calls")},
        "estimated": {"human_required_minutes": hm,
                      "note": "assumed_minutes(P1/P2/P3) × 사람 수행 TC 수. 실측 아님"},
        "not_measured": ["기존 전체 수동 테스트 소요 시간", "AI 완전 위임에 따른 실제 절감 시간", "하이브리드 사람 수행 실측 시간",
                         "AI 결과·증빙 검토 시간", "자동화 유지보수 시간", "전체 QA 수행 시간", "실제 수동 QA 리소스 절감률"],
    }
    return {"delegation": deleg, "reliability": rel, "resources": res}


def render(d: dict, label: str) -> str:
    m = d["metrics"]
    dl, rl, rs = m["delegation"], m["reliability"], m["resources"]
    pct = lambda v: "N/A" if v is None else f"{v * 100:.1f}%"
    L = [f"# 위임 보고서 v2 — {label}\n",
         "> 기존 Level(L1~L4) 결과는 그대로 두고 함께 산출한 신규 평가. 정책: `config/qadf.yaml` delegation_v2. "
         "반복 PASS 횟수는 판정 정확도 근거로 쓰지 않는다.\n"]

    def req_list(t):
        rs_ = [r for r in d["requirements"] if r["type"] == t]
        return ", ".join(r["requirement_id"] + (" (최종 승인 필요)" if r["final_approval_required"] else "") for r in rs_) or "없음"

    L += ["## 1. AI 완전 위임 가능 영역", req_list("AI_DELEGATED"),
          "\n## 2. AI 하이브리드 위임 영역", req_list("HYBRID"),
          "\n## 3. 사람 필수 검증 영역", req_list("HUMAN_REQUIRED"),
          "\n## 4. 검증 근거 부족 영역", req_list("INSUFFICIENT_EVIDENCE"), ""]
    L += ["## 5. 사람이 수행해야 하는 테스트케이스\n",
          "| 우선 | TC | REQ | 유형 | AI 결과 | 사유 | 예상(분, 가정) |", "|---|---|---|---|---|---|---|"]
    for r in d["human_tcs"]:
        L.append(f"| {r['우선순위']} | {r['Test Case ID']} {r['테스트 제목'][:30]} | {r['Requirement ID']} | {r['AI 위임 유형']} | "
                 f"{r['AI 테스트 실행 결과']} | {r['사람 검증 필요 사유'][:120]} | {r['예상 수동 테스트 소요 시간(분, 가정)']} |")
    L.append("\n상세(사전 조건·절차·기대 결과·세부 확인 항목): `human_tcs_v2.csv`\n")
    c = dl["counts"]
    L += ["## 6. AI 위임·협업 적용률\n", "| 지표 | 값 |", "|---|---|",
          f"| 전체 TC | {dl['n_tests']} |",
          f"| AI 완전 위임율 | {pct(dl['ai_delegated_rate'])} ({c['AI_DELEGATED']}) |",
          f"| 하이브리드 위임율 | {pct(dl['hybrid_rate'])} ({c['HYBRID']}) |",
          f"| AI 위임·협업 적용률 | {pct(dl['ai_applied_rate'])} |",
          f"| 사람 중심 검증 비율 | {pct(dl['human_centered_rate'])} ({c['HUMAN_REQUIRED']}) |",
          f"| 검증 근거 부족 비율 | {pct(dl['insufficient_evidence_rate'])} ({c['INSUFFICIENT_EVIDENCE']}) |",
          f"| 사람 검증이 필요한 분류 비율 | {pct(dl['needs_human_class_rate'])} |",
          f"| 사람 필수 검증 TC 수 (하이브리드 중 사람 수행) | {dl['human_tc_count']} ({dl['hybrid_human_tc_count']}) |",
          f"| 수동 테스트 생략 가능 TC 수 | {dl['manual_skippable_tc_count']} |",
          f"| AI 테스트 실행 커버리지(clean PASS/FAIL 판정) | {pct(dl['ai_execution_coverage'])} |",
          f"\n> {dl['note']}\n"]
    L += ["## 7. 실제 수동 테스트 절감률\n",
          "**N/A — 실측 없음.** 기존 수동 테스트 시간과 도입 후 사람 시간을 둘 다 실측해야 계산한다.",
          f"- 실측: AI 실행 {rs['measured']['ai_run_seconds']}초, LLM 비용 {rs['measured']['llm_cost_krw']}원",
          f"- 추정(가정): 사람 수행 TC {dl['human_tc_count']}개 × 가정 시간 = {rs['estimated']['human_required_minutes']}분",
          "- 미측정: " + ", ".join(rs["not_measured"]) + "\n"]
    fd = rl["fault_detection"]
    L += ["## 8. 위임 분류에 따른 잔여 위험\n",
          f"- 결함 탐지 {fd['detected']}/{fd['n']} ({pct(fd['rate'])}, 95% CI {fd['cp95']}), 미탐 단측 95% 상한 {fd['miss_upper95_one_sided']}",
          f"- 미탐 결함: {', '.join(rl['false_negative_faults']) or '없음'}",
          f"- Critical/High 미탐: {', '.join(rl['critical_high_missed']) or '0건'}",
          f"- 정상 버전 오경보율 {rl['false_positive_rate_clean']} · 판정 일관성 {rl['verdict_consistency']} · Flaky TC 비율 {pct(rl['flaky_test_rate'])}",
          f"- clean 과반 FAIL 테스트 제외 전/후 반복 탐지율: {pct(rl['trial_detection_without_exclusion'])} → {pct(rl['trial_detection_with_clean_fail_excluded'])} "
          f"(제외 {len(rl['excluded_clean_failing_tests'])}개: {', '.join(rl['excluded_clean_failing_tests']) or '-'}; {rl['exclusion_reason']})",
          "- 위임 유형별 결함 탐지율(관련 요구사항의 유형 기준): " + ", ".join(
              f"{KO[k]} {v['detected']}/{v['trials']}" for k, v in rl["by_delegation_type"].items()),
          "- 결함 유형별 탐지율: " + ", ".join(f"{k} {v['detected']}/{v['trials']}" for k, v in rl["by_fault_type"].items()),
          "- 최종 승인 필요 요구사항: " + (", ".join(r["requirement_id"] for r in d["requirements"] if r["final_approval_required"]) or "없음"),
          ""]
    ap = rl["ai_pass_but_defect"]
    L += ["## 9. AI 가 PASS 했지만 실제 결함이 존재했던 사례\n",
          f"- {ap['count']}/{ap['of_faults']} 결함 ({pct(ap['rate'])}) — {ap['def']}",
          f"- 결함: {', '.join(ap['faults']) or '없음'}",
          f"- 체계적 False PASS(반복 전부 PASS): {', '.join(rl['systematic_false_pass']) or '없음'}\n"]
    L += ["## 10. 위임 수준을 높이기 위해 추가로 필요한 검증\n"]
    unmet = Counter()
    for p in d["tests"]:
        for r_ in p["type_reasons"]:
            unmet[r_.split(" — ")[-1].split(":")[0]] += 1
    for k, v in unmet.most_common(8):
        L.append(f"- {k} — TC {v}개")
    L.append("- 사람 검증 실측(H1) 후 사람 결과와 AI 결과 비교 → 승격 근거로 사용")
    L.append("- 요구사항별 독립 결함 표본 확대(holdout) — 표본 부족 요구사항은 근거 부족으로 유지\n")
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
ORDER = ["INSUFFICIENT_EVIDENCE", "HYBRID", "AI_DELEGATED"]   # 승격 사다리. HUMAN_REQUIRED 는 사다리 밖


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
        elif ORDER.index(computed) < ORDER.index(pt):
            applied, dec = computed, "DOWNGRADE"
        else:
            nxt = ORDER[ORDER.index(pt) + 1]
            applied, dec = nxt, ("UPGRADE" if nxt == computed else "UPGRADE_ONE_STEP")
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
