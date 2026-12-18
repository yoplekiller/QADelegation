"""2번째 모델(Gemma) 계획(docs/MODEL2_PREREG.md §2): gm_{v} = Gemma AI + 경계 40 + 탐색 40. holdout 3·5·6 공통."""
import hashlib
import json
from qadf import ROOT
from qadf.boundary import merge

G = ROOT / "plans" / "generated"
OUT = ROOT / "plans" / "model2"; OUT.mkdir(parents=True, exist_ok=True)
SHA = {"rule_boundary.json": "ff00bfe2479a57b3", "rule_explore.json": "4f272c0e9804b51c"}
for n, s in SHA.items():
    b = (G / n).read_bytes()
    assert s in {hashlib.sha256(x).hexdigest()[:16] for x in (b, b.replace(b"\r\n", b"\n"))}, f"{n} sha 불일치"
load = lambda n: json.loads((G / n).read_text(encoding="utf-8"))
bnd, ex = load("rule_boundary.json"), load("rule_explore.json")
for v in ["v3a", "v3b", "v3c"]:
    ai = load(f"gemma_{v}.json")
    n_ai, n_b = len(ai["tests"]), len(bnd["tests"])
    p = merge(merge(ai, bnd), ex)
    ids = [t["id"] for t in p["tests"]]
    p["meta"] |= {"n_ai_tests": n_ai, "ai_ids": ids[:n_ai], "boundary_ids": ids[n_ai:n_ai + n_b], "explore_ids": ids[n_ai + n_b:]}
    assert p["meta"]["ai_ids"] == [t["id"] for t in ai["tests"]] and len(p["meta"]["explore_ids"]) == 40
    (OUT / f"gm_{v}.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    print(v, "AI", n_ai, "합계", len(ids))
