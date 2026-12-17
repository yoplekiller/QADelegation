"""Holdout4 통합 계획 16개(prereg §3): {v}+m = AI + 경계 40 + 다단계 35, {v}+n = AI + 경계 40 + 일반 40.
부분집합 집계용 ID 목록을 meta 에 기록(ai_ids·boundary_ids·multistep_ids·generic_ids)."""
import hashlib
import json
from qadf import ROOT
from qadf.boundary import merge

G = ROOT / "plans" / "generated"
SHA = {"rule_boundary.json": "ff00bfe2479a57b3", "rule_multistep.json": "080248994313d978", "generic_set1.json": "0ef8e5bc8bf805fc"}
for n, s in SHA.items():
    b = (G / n).read_bytes()  # 등록 SHA 가 CRLF(작업 폴더)·LF(커밋) 섞여 기록됨 — 둘 중 하나 일치(prereg §9)
    assert s in {hashlib.sha256(x).hexdigest()[:16] for x in (b, b.replace(b"\r\n", b"\n"))}, f"{n} sha 불일치(prereg §1)"
load = lambda n: json.loads((G / n).read_text(encoding="utf-8"))
bnd, ms, gen = load("rule_boundary.json"), load("rule_multistep.json"), load("generic_set1.json")
assert len(bnd["tests"]) == 40 and len(ms["tests"]) == 35 and len(gen["tests"]) == 40
for v in ["v1", "v1c", "v2a", "v2b", "v2c", "v3a", "v3b", "v3c"]:
    ai = load(f"gemini_{v}.json")
    n_ai, n_b = len(ai["tests"]), len(bnd["tests"])
    out = {}
    for k, extra, key in (("m", ms, "multistep_ids"), ("n", gen, "generic_ids")):
        p = merge(merge(ai, bnd), extra)
        ids = [t["id"] for t in p["tests"]]
        p["meta"] |= {"n_ai_tests": n_ai, "ai_ids": ids[:n_ai], "boundary_ids": ids[n_ai:n_ai + n_b], key: ids[n_ai + n_b:]}
        assert p["meta"]["ai_ids"] == [t["id"] for t in ai["tests"]] and len(p["meta"][key]) == len(extra["tests"])
        (ROOT / "plans" / "holdout4" / f"{v}+{k}.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
        out[k] = len(p["tests"])
    print(v, "AI", n_ai, out)
