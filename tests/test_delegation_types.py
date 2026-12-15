import yaml

from qadf import ROOT
from qadf.delegation.types import decide, test_type as classify_type

POL = yaml.safe_load((ROOT / "config" / "qadf.yaml").read_text(encoding="utf-8"))["delegation_v2"]


def _c(rules, unmet=()):
    return {"forced": [{"rule": r, "why": r} for r in rules], "l1_unmet_evidence_only": list(unmet)}


def test_type_order():
    assert classify_type(_c(["subjective", "unestablished_reliability"]), POL)[0] == "HUMAN_REQUIRED"
    assert classify_type(_c(["unestablished_reliability", "miss_history"]), POL)[0] == "INSUFFICIENT_EVIDENCE"
    assert classify_type(_c(["miss_history"]), POL)[0] == "HYBRID"
    assert classify_type(_c([], ["미탐률 95% 상한"]), POL)[0] == "HYBRID"


def test_high_risk_alone_does_not_block_full_delegation():
    # 위험 규칙만 있고 측정 근거가 기준을 모두 충족 → 테스트 단위는 완전 위임 (요구사항 단위 최종 승인은 별도)
    assert classify_type(_c(["security_or_critical", "high_impact", "hard_recovery"]), POL)[0] == "AI_DELEGATED"


def test_upgrade_one_step_and_revalidation():
    ctx = {k: "a" for k in POL["revalidate_on"]}
    prev = {"applied_type": "INSUFFICIENT_EVIDENCE"} | ctx
    assert decide(prev, "AI_DELEGATED", ctx, POL)[:2] == ("HYBRID", "UPGRADE_ONE_STEP")
    prev = {"applied_type": "HYBRID"} | ctx
    assert decide(prev, "AI_DELEGATED", ctx, POL)[:2] == ("AI_DELEGATED", "UPGRADE")
    # 프롬프트가 바뀌면 완전 위임 보류
    changed = ctx | {"prompt_version": "b"}
    a, d, why = decide(prev, "AI_DELEGATED", changed, POL)
    assert (a, d) == ("HYBRID", "REVALIDATION_REQUIRED") and why == ["prompt_version"]
    # 강등은 즉시
    prev = {"applied_type": "AI_DELEGATED"} | ctx
    assert decide(prev, "INSUFFICIENT_EVIDENCE", ctx, POL)[:2] == ("INSUFFICIENT_EVIDENCE", "DOWNGRADE")
