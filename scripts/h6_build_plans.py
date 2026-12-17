"""Holdout6 계획(prereg §3): {v}+x = AI + 경계 40 + 탐색 40, {v}+y = AI + 경계 40 + 일반 40 (8계획씩),
w = 약한 40 + 약한 s2 40 + 약한 s3 40 + 탐색 s2 40 + 탐색 s3 40 (AI 무관, 1개). 부분집합 집계용 ID 목록을 meta 에 기록."""
import hashlib
import json
from qadf import ROOT
from qadf.boundary import merge

G = ROOT / "plans" / "generated"
OUT = ROOT / "plans" / "holdout6"
SHA = {"rule_boundary.json": "ff00bfe2479a57b3", "generic_set1.json": "0ef8e5bc8bf805fc",
       "rule_explore.json": "4f272c0e9804b51c", "rule_explore_weak.json": "2a793e4666296ffa",
       "rule_explore_s2.json": "7c1a82e5b608f9ea", "rule_explore_s3.json": "17bb58266c005362",
       "rule_explore_weak_s2.json": "0717345970aab255", "rule_explore_weak_s3.json": "3940294da644cfbd"}
for n, s in SHA.items():
    b = (G / n).read_bytes()  # 작업 폴더 CRLF / 등록값 LF·CRLF 섞임 → 둘 중 하나 일치(holdout4 §9)
    assert s in {hashlib.sha256(x).hexdigest()[:16] for x in (b, b.replace(b"\r\n", b"\n"))}, f"{n} sha 불일치(prereg §1)"
load = lambda n: json.loads((G / n).read_text(encoding="utf-8"))
bnd, gen, ex = load("rule_boundary.json"), load("generic_set1.json"), load("rule_explore.json")
weak, s2, s3 = load("rule_explore_weak.json"), load("rule_explore_s2.json"), load("rule_explore_s3.json")
weak2, weak3 = load("rule_explore_weak_s2.json"), load("rule_explore_weak_s3.json")
assert all(len(p["tests"]) == 40 for p in (bnd, gen, ex, weak, s2, s3, weak2, weak3))
for v in ["v1", "v1c", "v2a", "v2b", "v2c", "v3a", "v3b", "v3c"]:
    ai = load(f"gemini_{v}.json")
    n_ai, n_b = len(ai["tests"]), len(bnd["tests"])
    out = {}
    for k, extra, key in (("x", ex, "explore_ids"), ("y", gen, "generic_ids")):
        p = merge(merge(ai, bnd), extra)
        ids = [t["id"] for t in p["tests"]]
        p["meta"] |= {"n_ai_tests": n_ai, "ai_ids": ids[:n_ai], "boundary_ids": ids[n_ai:n_ai + n_b], key: ids[n_ai + n_b:]}
        assert p["meta"]["ai_ids"] == [t["id"] for t in ai["tests"]] and len(p["meta"][key]) == 40
        (OUT / f"{v}+{k}.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
        out[k] = len(p["tests"])
    print(v, "AI", n_ai, out)
w = merge(merge(merge(merge(weak, weak2), weak3), s2), s3)
ids = [t["id"] for t in w["tests"]]
w["meta"] |= {"weak_ids": ids[:40], "weak2_ids": ids[40:80], "weak3_ids": ids[80:120], "s2_ids": ids[120:160], "s3_ids": ids[160:]}
assert len(set(ids)) == 200 and all(i.startswith("TC-EXW2-") for i in ids[40:80]) and all(i.startswith("TC-EX3-") for i in ids[160:])
(OUT / "w.json").write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
print("w", len(ids))
