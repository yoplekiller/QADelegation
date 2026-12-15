import yaml

from qadf import ROOT
from qadf.delegation.types import check_kind, decide, method_of, miss_upper, required_n

POL = yaml.safe_load((ROOT / "config" / "qadf.yaml").read_text(encoding="utf-8"))["delegation_v2"]


def test_tier_sample_sizes():
    b = POL["risk_tier_miss_upper95"]
    assert [required_n(b[k]) for k in ("low", "medium", "high", "critical")] == [29, 59, 149, 299]
    assert miss_upper(29) <= 0.10 < miss_upper(28)


def test_check_kind_and_method():
    ui = {"steps": [{"action": "browser", "path": "/shop", "save": "pg"},
                    {"action": "assert", "kind": "eq", "target": "pg.testids.pay-button", "expected": "결제하기"}]}
    assert check_kind(ui) == "문구 일치" and method_of(ui) == "LLM_ASSERT"
    sort = {"steps": [{"action": "http", "method": "GET", "path": "/api/products", "save": "r"},
                      {"action": "assert", "kind": "sorted", "target": "r.json.items[*].price", "expected": "asc"}]}
    assert check_kind(sort) == "정렬"
    judge = {"steps": [{"action": "judge", "target": "pg", "question": "?"}]}
    assert method_of(judge) == "LLM_JUDGE"
    assert method_of({"source": "rule-boundary", "steps": []}) == "RULE"


def test_upgrade_one_step_and_revalidation():
    ctx = {k: "a" for k in POL["revalidate_on"]}
    prev = {"applied_type": "INSUFFICIENT_EVIDENCE"} | ctx
    assert decide(prev, "AI_DELEGATED", ctx, POL)[:2] == ("HYBRID", "UPGRADE_ONE_STEP")
    assert decide(prev, "AI_DELEGATION_CANDIDATE", ctx, POL)[:2] == ("AI_DELEGATION_CANDIDATE", "UPGRADE")
    prev = {"applied_type": "AI_DELEGATION_CANDIDATE"} | ctx
    assert decide(prev, "AI_DELEGATED", ctx, POL)[:2] == ("AI_DELEGATED", "UPGRADE")
    a, d, why = decide(prev, "AI_DELEGATED", ctx | {"prompt_version": "b"}, POL)
    assert (a, d) == ("HYBRID", "REVALIDATION_REQUIRED") and why == ["prompt_version"]
    prev = {"applied_type": "AI_DELEGATED"} | ctx
    assert decide(prev, "INSUFFICIENT_EVIDENCE", ctx, POL)[:2] == ("INSUFFICIENT_EVIDENCE", "DOWNGRADE")
