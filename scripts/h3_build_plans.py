"""Holdout3 통합 계획 16개(prereg §3): {v}+rp = AI + 경계 40 + 패턴 9, {v}+generic = AI + 일반 40.
부분집합 집계용 ID 목록을 meta 에 기록(ai_ids·boundary_ids·pattern_ids·generic_ids)."""
import json
from qadf import ROOT
from qadf.boundary import merge

G = ROOT / "plans" / "generated"
load = lambda n: json.loads((G / n).read_text(encoding="utf-8"))
bnd, pat, gen = load("rule_boundary.json"), load("rule_pattern.json"), load("generic_set1.json")
for v in ["v1", "v1c", "v2a", "v2b", "v2c", "v3a", "v3b", "v3c"]:
    ai = load(f"gemini_{v}.json")
    ai_ids = [t["id"] for t in ai["tests"]]
    rp = merge(merge(ai, bnd), pat)
    n_ai, n_b = len(ai["tests"]), len(bnd["tests"])
    ids = [t["id"] for t in rp["tests"]]
    rp["meta"] |= {"n_ai_tests": n_ai, "n_rule_tests": len(ids) - n_ai, "ai_ids": ids[:n_ai],
                   "boundary_ids": ids[n_ai:n_ai + n_b], "pattern_ids": ids[n_ai + n_b:]}
    assert len(rp["meta"]["pattern_ids"]) == len(pat["tests"]) and rp["meta"]["ai_ids"] == ai_ids
    gp = merge(ai, gen)
    gids = [t["id"] for t in gp["tests"]]
    gp["meta"] |= {"ai_ids": gids[:n_ai], "generic_ids": gids[n_ai:]}
    for name, p in ((f"{v}+rp", rp), (f"{v}+generic", gp)):
        (ROOT / "plans" / "holdout3" / f"{name}.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    print(v, "AI", n_ai, "rp", len(rp["tests"]), "generic", len(gp["tests"]))
