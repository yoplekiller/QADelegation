"""2번째 모델(Gemma) 집계 — docs/MODEL2_PREREG.md §3 그대로. 결과를 본 뒤 바꾸지 않는다.
실행: PYTHONIOENCODING=utf-8 PYTHONPATH=. python scripts/m2_aggregate.py → reports/model2/{report.md,result.json}
일반·약한탐색 탐지는 기존 holdout5·6 result.json 의 '일반 단독'·'약한탐색 단독'(계획 무관, v1 run 기준)을 쓴다(prereg §2)."""
import json
import statistics
from qadf import ROOT
from qadf.evaluate.metrics import load_runs
from qadf.runner import load_faults
from qadf.report.holdout2 import _bad, ai_outcome, detect
from qadf.report.holdout5 import _meta, _or, narrow

PLANS = ["v3a", "v3b", "v3c"]
faults = {f["id"]: f for f in load_faults("all")}
res = {"holdouts": {}, "criteria": {}}
pct = lambda d, H: 100 * sum(d.get(f, False) for f in H) / len(H)
for h in (3, 5, 6):
    H = {f: x for f, x in faults.items() if x.get("split") == f"holdout{h}"}
    prev = json.loads((ROOT / "reports" / f"holdout{h}" / "result.json").read_text(encoding="utf-8"))
    ext = {}
    if h in (5, 6):
        ext = {k: {f: f in set(prev["plans"]["v1"]["detected"][k]) for f in H} for k in ("일반 단독", "약한탐색 단독")}
    out = {"n": len(H), "plans": {},
           "gemini_v3_ai": {v: prev["plans"][v]["rates"]["AI 단독"]["전체"] for v in PLANS},
           "gemini_v3_ai_bnd": {v: prev["plans"][v]["rates"]["AI+경계"]["전체"] for v in PLANS}}
    for v in PLANS:
        R = ROOT / "runs" / f"gm_h{h}_{v}"
        man, rows, tests = load_runs([R])
        m = _meta(R)
        ai, bnd, ex = set(m["ai_ids"]), set(m["boundary_ids"]), set(m["explore_ids"])
        base = detect(rows, H, ai | bnd)
        arms = {"AI 단독": detect(rows, H, ai), "경계 단독": detect(rows, H, bnd), "AI+경계": base,
                "탐색 단독": detect(narrow(rows, tests, ex), H, ex)}
        arms["AI+경계+탐색"] = _or(base, arms["탐색 단독"])
        if ext:
            arms["AI+경계+일반"] = _or(base, ext["일반 단독"])
            arms["AI+경계+약한탐색"] = _or(base, ext["약한탐색 단독"])
        ao = ai_outcome(rows, H, ai)
        out["plans"][v] = {"n_ai_tests": len(ai), "rates": {a: round(pct(d, H), 1) for a, d in arms.items()},
                           "counts": {a: sum(d.get(f, False) for f in H) for a, d in arms.items()},
                           "detected": {a: sorted(f for f in H if d.get(f)) for a, d in arms.items()},
                           "ai_missed": sum(1 for f in H if not arms["AI 단독"].get(f)),
                           "ai_false_pass": sorted(f for f, o in ao.items() if o == "FALSE_PASS"),
                           "clean_fail": sorted(_bad(rows)), "duration_s": man[0].get("elapsed_s")}
    P = [out["plans"][v]["rates"] for v in PLANS]
    c = {"ai_missed_all": all(out["plans"][v]["ai_missed"] >= 1 for v in PLANS)}
    if h == 3:
        imp = [r["AI+경계"] - r["AI 단독"] for r in P]
        c |= {"boundary_imp_pp": imp, "boundary_median_pp": statistics.median(imp), "boundary_n_improved": sum(x > 0 for x in imp)}
        c["boundary_met"] = c["boundary_median_pp"] >= 7.5 and c["boundary_n_improved"] == 3
    else:
        imp = [r["AI+경계+탐색"] - r["AI+경계"] for r in P]
        bg = sum(r["AI+경계+탐색"] > r["AI+경계+일반"] for r in P)
        bw = sum(r["AI+경계+탐색"] > r["AI+경계+약한탐색"] for r in P)
        c |= {"explore_imp_pp": imp, "explore_median_pp": statistics.median(imp), "explore_n_improved": sum(x > 0 for x in imp),
              "beat_generic": bg, "beat_weak": bw}
        c["explore_met"] = c["explore_median_pp"] >= 8 and c["explore_n_improved"] == 3 and bg == 3 and bw == 3
    res["holdouts"][h], res["criteria"][h] = out, c
cr = res["criteria"]
res["verdict"] = {"결론1 위임(AI 단독 미탐)": all(cr[h]["ai_missed_all"] for h in cr),
                  "결론2 경계(holdout3)": cr[3]["boundary_met"],
                  "결론3 탐색(holdout5)": cr[5]["explore_met"], "결론3 탐색(holdout6)": cr[6]["explore_met"]}
lines = ["# 2번째 모델(Gemma 4 31B) 결과 — docs/MODEL2_PREREG.md 기준", ""]
lines += [f"- **{k}**: {'충족' if ok else '미충족'}" for k, ok in res["verdict"].items()]
for h, out in res["holdouts"].items():
    lines += ["", f"## holdout{h} (결함 {out['n']})", "", "| 계획 | AI 테스트 수 | " + " | ".join(out["plans"]["v3a"]["counts"]) + " | Gemini 같은 v AI | Gemini AI+경계 | clean FAIL |",
              "|---" * (len(out["plans"]["v3a"]["counts"]) + 5) + "|"]
    for v, p in out["plans"].items():
        ga, gb = out["gemini_v3_ai"][v], out["gemini_v3_ai_bnd"][v]
        lines.append(f"| {v} | {p['n_ai_tests']} | " + " | ".join(f"{n}/{out['n']}" for n in p["counts"].values())
                     + f" | {ga[0]}/{ga[1]} | {gb[0]}/{gb[1]} | {', '.join(p['clean_fail']) or '없음'} |")
    lines += ["", f"- 기준: {json.dumps(cr[h], ensure_ascii=False)}"]
od = ROOT / "reports" / "model2"; od.mkdir(parents=True, exist_ok=True)
(od / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
(od / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("\n".join(lines))
