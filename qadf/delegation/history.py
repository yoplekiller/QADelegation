"""요구사항 단위 위임 수준 + 변경 이력 (GPT 검토 Phase 6-1, 6-4).

- 요구사항 Level = 그 요구사항을 다루는 테스트들의 Level 중 가장 보수적인 값(숫자가 큰 값)
- 테스트가 없는 요구사항 = L4 (AI 근거 없음)
- 전체 데이터셋 성능을 요구사항 신뢰성으로 그대로 옮기지 않는다: 요구사항별 관련 결함 수·미탐을 따로 표시
- 이력: runs/delegation_history.jsonl 에 추가만 한다(덮어쓰기 없음).
  자동 상향(숫자 감소)은 그 요구사항의 모든 테스트가 L1 기준 실패 항목 없이, 체계적 미탐·미탐 이력이 없을 때만 허용.
  그 외 상향은 UPGRADE_HELD 로 기록하고 이전 Level 을 유지한다. 하향(사람 개입 강화)은 즉시 반영.
"""

from __future__ import annotations

import json
import time
from collections import defaultdict
from pathlib import Path

from .. import ROOT

HISTORY = ROOT / "runs" / "delegation_history.jsonl"
LEVEL_NAME = {1: "AI_AUTONOMOUS", 2: "AI_WITH_SAMPLING", 3: "AI_WITH_HUMAN_REVIEW", 4: "HUMAN_REQUIRED"}


def by_requirement(classes: list[dict], all_reqs: list[str], systematic: dict | None, units: dict | None,
                   faults: dict) -> list[dict]:
    tests_of = defaultdict(list)
    for c in classes:
        for q in c["requirement_ids"]:
            tests_of[q].append(c)
    sysreq = defaultdict(list)
    for x in (systematic or {}).get("systematic_false_pass", []):
        sysreq[x["req_id"]].append(x["fault_id"])
    per_fault = (units or {}).get("fault", {}).get("per_fault", {})
    rel = defaultdict(list)
    for fid, o in per_fault.items():
        for q in faults.get(fid, {}).get("requirement_ids", []):
            rel[q].append((fid, o))
    out = []
    for q in sorted(set(all_reqs) | set(tests_of)):
        cs = tests_of.get(q, [])
        rf = rel.get(q, [])
        det = sum(o == "DETECTED" for _, o in rf)
        if not cs:
            lvl, why = 4, ["이 요구사항을 다루는 AI 테스트 없음 → 근거 없음"]
        else:
            worst = max(cs, key=lambda c: c["level"])
            lvl = worst["level"]
            why = [f"가장 보수적인 테스트 {worst['test_id']}: " + (worst.get("human_intervention_reason") or "기준 충족")]
        constraints = []
        if len(rf) < 2:
            constraints.append(f"관련 결함 {len(rf)}개 — 이 요구사항 단독 신뢰성 판단 근거 부족")
        if sysreq.get(q):
            constraints.append(f"체계적 False PASS: {', '.join(sorted(set(sysreq[q])))}")
        out.append({
            "requirement_id": q, "level": lvl, "level_name": LEVEL_NAME[lvl], "tests": [c["test_id"] for c in cs],
            "related_faults": len(rf), "related_detected": det,
            "related_missed": sorted(f for f, o in rf if o != "DETECTED"),
            "systematic_false_pass": sorted(set(sysreq.get(q, []))),
            "l1_criteria_failed": sorted({x for c in cs for x in (c.get("l1_criteria_failed") or [])}),
            "reasons": why, "constraints": constraints,
            "upgrade_eligible": bool(cs) and all(not c.get("l1_criteria_failed") for c in cs)
                                and not sysreq.get(q) and all(o == "DETECTED" for _, o in rf) and len(rf) > 0,
        })
    return out


def last_levels(path: Path = HISTORY) -> dict:
    last = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                e = json.loads(line)
                last[e["requirement_id"]] = e
    return last


def record(reqs: list[dict], ctx: dict, path: Path = HISTORY) -> list[dict]:
    """ctx: evidence_run_id, model_version, prompt_version, plan_hash, dataset_version, application_version."""
    prev = last_levels(path)
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    changes = []
    for r in reqs:
        p = prev.get(r["requirement_id"])
        pl = p["current_level"] if p else None
        cur = r["level"]
        decision = "INITIAL" if pl is None else "UNCHANGED" if cur == pl else "DOWNGRADE_MORE_HUMAN" if cur > pl else "UPGRADE"
        if decision == "UPGRADE" and not r["upgrade_eligible"]:
            decision, cur = "UPGRADE_HELD", pl
        if decision == "UNCHANGED" and p and all(p.get(k) == ctx.get(k) for k in ("plan_hash", "dataset_version")):
            continue  # 같은 근거로 다시 돌린 것 — 기록 생략
        e = {"requirement_id": r["requirement_id"], "previous_level": pl, "current_level": cur,
             "computed_level": r["level"], "decision": decision,
             "change_reason": "; ".join(r["reasons"] + r["constraints"]),
             "risk_level": None, "reviewer": None, "reviewer_note": "자동 산정 — 사람 검토 전",
             "changed_at": now} | ctx
        changes.append(e)
    if changes:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            for e in changes:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return changes
