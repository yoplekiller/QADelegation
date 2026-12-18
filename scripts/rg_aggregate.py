"""같은 요청 재생성 편차 집계 — docs/REGEN_PREREG.md §3 그대로. 결과를 본 뒤 바꾸지 않는다.
실행: PYTHONIOENCODING=utf-8 PYTHONPATH=. python scripts/rg_aggregate.py → reports/regen/{report.md,result.json}
v3a~c AI 단독 = gm_h{h}_{v} 의 ai_ids, v3d~j = rg_h{h}_{v}(AI 전용 run). 경계·탐색 = gm_h{h}_v3a(규칙 테스트, 계획 무관)."""
import json
import statistics
from qadf import ROOT
from qadf.evaluate.metrics import load_runs
from qadf.runner import load_faults
from qadf.report.holdout2 import _bad, detect
from qadf.report.holdout5 import _meta, _or, narrow

OLD = ["v3a", "v3b", "v3c"]
NEW = ["v3d", "v3e", "v3f", "v3g", "v3h", "v3i", "v3j"]
G = ROOT / "plans" / "generated"
# 재생성 1회 후에도 테스트 0개인 자리는 '생성 실패'로만 세고 편차 집계에서 뺀다(prereg §1)
PLANS = [v for v in OLD + NEW if (G / f"gemma_{v}.json").exists()
         and json.loads((G / f"gemma_{v}.json").read_text(encoding="utf-8"))["tests"]]
faults = {f["id"]: f for f in load_faults("all")}
res = {"plans": {}, "holdouts": {}, "hyp": {}, "gen_failed_slots": [v for v in OLD + NEW if v not in PLANS]}
for v in PLANS:
    p = json.loads((G / f"gemma_{v}.json").read_text(encoding="utf-8"))
    led = [json.loads(l) for l in (G / f"gemma_{v}.ledger.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    res["plans"][v] = {"n_tests": len(p["tests"]), "n_calls": len(led)}
for h in (3, 5, 6):
    H = {f: x for f, x in faults.items() if x.get("split") == f"holdout{h}"}
    n = len(H)
    R0 = ROOT / "runs" / f"gm_h{h}_v3a"
    _, rows0, tests0 = load_runs([R0])
    m0 = _meta(R0)
    bnd, ex = set(m0["boundary_ids"]), set(m0["explore_ids"])
    gen = _or(detect(rows0, H, bnd), detect(narrow(rows0, tests0, ex), H, ex))
    out = {"n": n, "gen_count": sum(gen.get(f, False) for f in H), "plans": {}}
    for v in PLANS:
        if v in OLD:
            R = ROOT / "runs" / f"gm_h{h}_{v}"
            _, rows, _ = load_runs([R])
            ai = set(_meta(R)["ai_ids"])
            rows = [r for r in rows if r["test_id"] in ai]
        else:
            R = ROOT / "runs" / f"rg_h{h}_{v}"
            _, rows, _ = load_runs([R])
            ai = {r["test_id"] for r in rows}
        d = detect(rows, H, ai)
        dg = _or(d, gen)
        out["plans"][v] = {"ai": sum(d.get(f, False) for f in H), "ai_gen": sum(dg.get(f, False) for f in H),
                           "detected": sorted(f for f in H if d.get(f)), "clean_fail": sorted(_bad(rows))}
    ai = [out["plans"][v]["ai"] for v in PLANS]
    ag = [out["plans"][v]["ai_gen"] for v in PLANS]
    cnt = {f: sum(f in out["plans"][v]["detected"] for v in PLANS) for f in H}
    med = statistics.median(ai)
    out["stats"] = {
        "ai_min": min(ai), "ai_median": med, "ai_max": max(ai), "ai_range": max(ai) - min(ai),
        "ai_gen_min": min(ag), "ai_gen_median": statistics.median(ag), "ai_gen_max": max(ag), "ai_gen_range": max(ag) - min(ag),
        "faults_all": sorted(f for f, c in cnt.items() if c == len(PLANS)),
        "faults_some": {f: c for f, c in sorted(cnt.items()) if 0 < c < len(PLANS)},
        "faults_none": sorted(f for f, c in cnt.items() if c == 0),
        "single_plan_max_err_pp": round(100 * max(abs(a - med) for a in ai) / n, 1),
    }
    res["holdouts"][h] = out
S = {h: o["stats"] for h, o in res["holdouts"].items()}
n_fp = sum(any(res["holdouts"][h]["plans"][v]["clean_fail"] for h in S) for v in PLANS)
res["hyp"] = {"H1 재생성 편차 존재(전 holdout '일부만' ≥1)": all(len(s["faults_some"]) >= 1 for s in S.values()),
              "H2 생성기가 편차 흡수(전 holdout 범위 축소)": all(s["ai_gen_range"] < s["ai_range"] for s in S.values()),
              f"H3 오탐 재현(오탐 계획 ≥2, 실제 {n_fp}/{len(PLANS)})": n_fp >= 2}
L = [f"# 같은 요청 재생성 편차 (Gemma 4 31B, 계획 {len(PLANS)}개) — docs/REGEN_PREREG.md 기준", "", f"- 생성 실패로 빠진 자리: {res['gen_failed_slots'] or '없음'}"]
L += [f"- **{k}**: {'충족' if ok else '미충족'}" for k, ok in res["hyp"].items()]
L += ["", "| 계획 | 테스트 수 | 호출 수 | " + " | ".join(f"h{h} AI / +생성기" for h in S) + " | 오탐 테스트 |", "|---" * (4 + len(S)) + "|"]
for v in PLANS:
    cf = sorted({t for h in S for t in res["holdouts"][h]["plans"][v]["clean_fail"]})
    L.append(f"| {v} | {res['plans'][v]['n_tests']} | {res['plans'][v]['n_calls']} | "
             + " | ".join(f"{res['holdouts'][h]['plans'][v]['ai']} / {res['holdouts'][h]['plans'][v]['ai_gen']}" for h in S)
             + f" | {len(cf)} ({', '.join(cf) or '없음'}) |")
for h, s in S.items():
    o = res["holdouts"][h]
    L += ["", f"## holdout{h} (결함 {o['n']}, 생성기 단독 {o['gen_count']})",
          f"- AI 단독: 최소 {s['ai_min']} · 중앙값 {s['ai_median']} · 최대 {s['ai_max']} (범위 {s['ai_range']})",
          f"- AI+경계+탐색: 최소 {s['ai_gen_min']} · 중앙값 {s['ai_gen_median']} · 최대 {s['ai_gen_max']} (범위 {s['ai_gen_range']})",
          f"- 결함: {len(PLANS)}개 모두 잡음 {len(s['faults_all'])} · 일부만 {len(s['faults_some'])} · 아무도 못 잡음 {len(s['faults_none'])}",
          f"- 일부만(잡은 계획 수): {', '.join(f'{f}({c})' for f, c in s['faults_some'].items()) or '없음'}",
          f"- 계획 1개만 봤을 때 최대 오차: {s['single_plan_max_err_pp']}%p"]
od = ROOT / "reports" / "regen"; od.mkdir(parents=True, exist_ok=True)
(od / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
(od / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("\n".join(L))
