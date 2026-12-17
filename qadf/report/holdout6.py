"""Holdout6 집계 — docs/HOLDOUT6_PREREG.md §1·§3~§5 그대로. 실행 결과를 본 뒤 이 집계 방식은 바꾸지 않는다.

holdout5 집계(`holdout5.py`)와 같은 방식(통합 run 부분집합·합집합, 엄격/보조 기준, 판정은 보조 기준·'전체' 그룹)에
prereg §4 의 B(시드 3개)·C(결함 단위) 를 더했다.
  X = AI+경계+탐색, Y = AI+경계+일반 (계획 8개씩),
  W = 약한 + 약한 s2 + 약한 s3 + 탐색 s2 + 탐색 s3 (AI 무관 1개).
  탐색3 = 탐색 ∪ s2 ∪ s3, 약한3 = 약한 ∪ 약한 s2 ∪ 약한 s3 (테스트마다 reset → 합집합 = 통합 run).
split·접두어를 인자로 받아, holdout6 를 보기 전에 holdout5 run 으로 동작을 확인한다(prereg §6-6).
"""
from __future__ import annotations

import json
import statistics
from collections import Counter
from pathlib import Path

from ..evaluate.metrics import load_runs
from .holdout2 import _bad, ai_outcome, detect, mcnemar
from .holdout5 import _meta, _or, narrow

PLANS = ["v1", "v1c", "v2a", "v2b", "v2c", "v3a", "v3b", "v3c"]
SHOW = ["AI 단독", "경계 단독", "탐색 단독", "탐색3 단독", "약한탐색 단독", "약한3 단독", "일반 단독", "AI+경계",
        "AI+경계+탐색", "AI+경계+탐색3", "AI+경계+약한탐색", "AI+경계+약한3", "AI+경계+일반"]
PRIMARY_PP, PRIMARY_N, MANDATORY_N, CEILING = 8.0, 6, 6, 90.0
SEED_PP, SEED_N = 4.0, 6
TARGET, TARGET3 = "AI+경계+탐색", "AI+경계+탐색3"


def analyse(run_root: Path, faults: dict, split: str = "holdout6", prefix: str = "h6",
            prev: dict | None = None, prev_split: str = "holdout5") -> dict:
    """prev: 앞 holdout 의 result.json(prev_split) — C 의 합산 McNemar 에만 쓴다."""
    H = {f: x for f, x in faults.items() if x.get("split") == split}
    groups = {
        "전체": sorted(H),
        "다단계": sorted(f for f, x in H.items() if x.get("multistep")),
        "단일": sorted(f for f, x in H.items() if not x.get("multistep")),
        "화면": sorted(f for f, x in H.items() if x.get("screen")),
        "화면 제외": sorted(f for f, x in H.items() if not x.get("screen")),
    }
    rate = lambda d, ids: (sum(d.get(f, False) for f in ids), len(ids))
    res = {"split": split, "groups": {k: len(v) for k, v in groups.items()}, "plans": {}}

    W = run_root / f"{prefix}_w"
    manW, rowsW, testsW = load_runs([W])
    mW = _meta(W)
    ids = {k: set(mW.get(k, [])) for k in ("weak_ids", "weak2_ids", "weak3_ids", "s2_ids", "s3_ids")}
    nW = narrow(rowsW, testsW, set().union(*ids.values()))
    w_arms = {"약한탐색 단독": detect(nW, H, ids["weak_ids"]), "약한탐색 단독(엄격)": detect(rowsW, H, ids["weak_ids"]),
              "약한 s2 단독": detect(nW, H, ids["weak2_ids"]), "약한 s3 단독": detect(nW, H, ids["weak3_ids"]),
              "탐색 s2 단독": detect(nW, H, ids["s2_ids"]), "탐색 s3 단독": detect(nW, H, ids["s3_ids"])}
    weak3 = _or(w_arms["약한탐색 단독"], w_arms["약한 s2 단독"], w_arms["약한 s3 단독"])
    seeds23 = _or(w_arms["탐색 s2 단독"], w_arms["탐색 s3 단독"])
    res["w"] = {"clean_fail": sorted(_bad(rowsW)), "duration_s": manW[0].get("elapsed_s"),
                "n_tests": {k: len(v) for k, v in ids.items()},
                "detected": {a: sorted(f for f, x in d.items() if x) for a, d in w_arms.items()}}

    for v in PLANS:
        X, Y = run_root / f"{prefix}_{v}+x", run_root / f"{prefix}_{v}+y"
        manX, rowsX, testsX = load_runs([X]); manY, rowsY, _ = load_runs([Y])
        mX, mY = _meta(X), _meta(Y)
        ai, bnd, ex = set(mX["ai_ids"]), set(mX["boundary_ids"]), set(mX["explore_ids"])
        aiY, bndY, gen = set(mY["ai_ids"]), set(mY["boundary_ids"]), set(mY["generic_ids"])
        nX = narrow(rowsX, testsX, ex)
        base = detect(rowsX, H, ai | bnd)
        ex_n, ex_s = detect(nX, H, ex), detect(rowsX, H, ex)
        arms = {
            "AI 단독": detect(rowsX, H, ai),
            "경계 단독": detect(rowsX, H, bnd),
            "탐색 단독": ex_n,
            "탐색 단독(엄격)": ex_s,
            "탐색3 단독": _or(ex_n, seeds23),
            "AI+경계": base,
            "AI+경계+탐색": _or(base, ex_n),
            "AI+경계+탐색(엄격)": detect(rowsX, H),
            "AI+경계+탐색3": _or(base, ex_n, seeds23),
            "약한탐색 단독": w_arms["약한탐색 단독"],
            "약한3 단독": weak3,
            "AI+경계+약한탐색": _or(base, w_arms["약한탐색 단독"]),
            "AI+경계+약한3": _or(base, weak3),
            "일반 단독": detect(rowsY, H, gen),
            "AI+경계(Y run)": detect(rowsY, H, aiY | bndY),
            "AI+경계+일반": detect(rowsY, H),
        }
        hit = lambda a: {f for f, x in arms[a].items() if x}
        out = ai_outcome(rowsX, H, ai)
        res["plans"][v] = {
            "rates": {a: {g: rate(d, gids) for g, gids in groups.items()} for a, d in arms.items()},
            "detected": {a: sorted(hit(a)) for a in arms},
            "ai_outcome": dict(Counter(out.values())),
            "ai_false_pass": sorted(f for f, o in out.items() if o == "FALSE_PASS"),
            "clean_fail": {"x": sorted(_bad(rowsX)), "y": sorted(_bad(rowsY))},
            "explore_added": sorted(hit(TARGET) - hit("AI+경계")),
            "explore3_added": sorted(hit(TARGET3) - hit(TARGET)),
            "weak_added": sorted(hit("AI+경계+약한탐색") - hit("AI+경계")),
            "generic_added": sorted(hit("AI+경계+일반") - hit("AI+경계")),
            "strict_vs_narrow": sorted(hit("AI+경계+탐색(엄격)") ^ hit(TARGET)),
            "explore_blocked": sum(1 for r in rowsX if r["test_id"] in ex and r["variant"] != "clean"
                                   and r["status"] == "BLOCKED"),
            "bnd_run_mismatch": sorted(f for f in H if arms["AI+경계"].get(f) != arms["AI+경계(Y run)"].get(f)),
            "mcnemar": {"AI+경계 vs AI+경계+탐색": mcnemar(arms["AI+경계"], arms[TARGET]),
                        "AI+경계+일반 vs AI+경계+탐색": mcnemar(arms["AI+경계+일반"], arms[TARGET]),
                        "AI+경계+약한탐색 vs AI+경계+탐색": mcnemar(arms["AI+경계+약한탐색"], arms[TARGET]),
                        "AI+경계+탐색 vs AI+경계+탐색3": mcnemar(arms[TARGET], arms[TARGET3])},
            "duration_s": {"x": manX[0].get("elapsed_s"), "y": manY[0].get("elapsed_s")},
        }
    pct = lambda r, a, g: 100 * r[a][g][0] / r[a][g][1] if r[a][g][1] else 0.0
    res["criteria"] = {}
    for g in groups:
        R = [res["plans"][v]["rates"] for v in PLANS]
        imp = [pct(r, TARGET, g) - pct(r, "AI+경계", g) for r in R]
        imp_s = [pct(r, "AI+경계+탐색(엄격)", g) - pct(r, "AI+경계", g) for r in R]
        gimp = [pct(r, "AI+경계+일반", g) - pct(r, "AI+경계", g) for r in R]
        wimp = [pct(r, "AI+경계+약한탐색", g) - pct(r, "AI+경계", g) for r in R]
        s3imp = [pct(r, TARGET3, g) - pct(r, TARGET, g) for r in R]
        beat_g = sum(pct(r, TARGET, g) > pct(r, "AI+경계+일반", g) for r in R)
        beat_w = sum(pct(r, TARGET, g) > pct(r, "AI+경계+약한탐색", g) for r in R)
        beat_w3 = sum(pct(r, TARGET3, g) > pct(r, "AI+경계+약한3", g) for r in R)
        base = [pct(r, "AI+경계", g) for r in R]
        n_ai = [r["AI 단독"][g][0] for r in R]
        n_full = [r[TARGET][g][0] for r in R]
        med, med3 = statistics.median(imp), statistics.median(s3imp)
        res["criteria"][g] = {
            "improvement_pp": [round(x, 1) for x in imp], "median_pp": round(med, 1),
            "n_improved": sum(x > 0 for x in imp),
            "strict_median_pp": round(statistics.median(imp_s), 1), "strict_n_improved": sum(x > 0 for x in imp_s),
            "n_beat_generic": beat_g, "n_beat_weak": beat_w,
            "primary_met": med >= PRIMARY_PP and sum(x > 0 for x in imp) >= PRIMARY_N,
            "mandatory_generic_met": beat_g >= MANDATORY_N, "mandatory_weak_met": beat_w >= MANDATORY_N,
            "generic_median_pp": round(statistics.median(gimp), 1), "generic_n_improved": sum(x > 0 for x in gimp),
            "weak_median_pp": round(statistics.median(wimp), 1), "weak_n_improved": sum(x > 0 for x in wimp),
            "base_median_rate": round(statistics.median(base), 1), "ceiling": statistics.median(base) >= CEILING,
            "spread_ai": max(n_ai) - min(n_ai), "spread_full": max(n_full) - min(n_full),
            "seed3_improvement_pp": [round(x, 1) for x in s3imp], "seed3_median_pp": round(med3, 1),
            "seed3_n_improved": sum(x > 0 for x in s3imp), "seed3_n_beat_weak3": beat_w3,
            "b1_met": med3 >= SEED_PP and sum(x > 0 for x in s3imp) >= SEED_N, "b2_met": beat_w3 >= MANDATORY_N,
        }
    seeds = {k: set(res["w"]["detected"][k]) for k in ("탐색 s2 단독", "탐색 s3 단독")}
    seeds["탐색 본 단독"] = set(res["plans"][PLANS[0]]["detected"]["탐색 단독"])
    res["seed"] = {"counts": {k: len(v) for k, v in seeds.items()},
                   "intersection": sorted(set.intersection(*seeds.values())), "union": sorted(set.union(*seeds.values())),
                   "explore_same_across_plans": len({tuple(res["plans"][v]["detected"]["탐색 단독"]) for v in PLANS}) == 1}
    # C. 결함 단위 (판정 아님)
    added = sorted(set().union(*(res["plans"][v]["explore_added"] for v in PLANS)))
    added3 = sorted(set().union(*(set(res["plans"][v]["detected"][TARGET3]) - set(res["plans"][v]["detected"]["AI+경계"])
                                  for v in PLANS)))
    res["defect_level"] = {"explore_added_union": added, "n": len(added),
                           "n_multistep": sum(bool(H[f].get("multistep")) for f in added),
                           "explore3_added_union": added3, "n3": len(added3)}
    if prev:
        pooled = {}
        for v in PLANS:
            P = sorted(f for f, x in faults.items() if x.get("split") == prev_split)
            assert len(P) == prev["plans"][v]["rates"]["AI+경계"]["전체"][1]
            a = {f: f in set(prev["plans"][v]["detected"]["AI+경계"]) for f in P}
            b = {f: f in set(prev["plans"][v]["detected"][TARGET]) for f in P}
            a |= {f: f in set(res["plans"][v]["detected"]["AI+경계"]) for f in H}
            b |= {f: f in set(res["plans"][v]["detected"][TARGET]) for f in H}
            pooled[v] = mcnemar(a, b) | {"n_faults": len(a)}
        res["defect_level"]["pooled_mcnemar_prev_plus_this"] = pooled
    every = set(H)
    for v in PLANS:
        d = res["plans"][v]["detected"]
        every -= (set(d[TARGET3]) | set(d["AI+경계+일반"]) | set(d["AI+경계+약한3"]) | set(d["AI+경계+탐색(엄격)"]))
    every -= set(res["seed"]["union"])
    res["missed_by_all"] = [{"id": f, "multistep": H[f].get("multistep"), "screen": H[f].get("screen"),
                             "repro": H[f].get("repro")} for f in sorted(every)]
    return res


def render(res: dict) -> str:
    c0 = res["criteria"]["전체"]
    ok = c0["primary_met"] and c0["mandatory_generic_met"] and c0["mandatory_weak_met"]
    if ok:
        verdict = "재현됨 — 주 기준·필수 1·필수 2 모두 충족 (holdout5·6 두 번 충족)"
    elif not c0["primary_met"]:
        verdict = "재현 안 됨 — 주 기준 미충족 (holdout5 결과는 단일 관측으로 낮춰 보고)"
    elif not c0["mandatory_generic_met"]:
        verdict = "부분 재현 — 주 기준 충족, 필수 1(일반 초과) 미충족 → 테스트 양 효과와 구분 안 됨"
    else:
        verdict = "부분 재현 — 주 기준·필수 1 충족, 필수 2(약한 탐색 초과) 미충족 → 요청 노출 효과, 모델 오라클 효과 아님"
    b = ("충족 — 시드를 늘리면 더 잡는다(검증 효과)" if c0["b1_met"] and c0["b2_met"]
         else f"미충족 (B1 {'충족' if c0['b1_met'] else '미충족'}, B2 {'충족' if c0['b2_met'] else '미충족'})")
    L = [f"# {res['split'].capitalize()} 결과 (사전 등록 docs/HOLDOUT6_PREREG.md 기준)", "",
         f"결함: {res['groups']} — 반복 1, 군은 통합 run 의 테스트 부분집합·합집합 집계. 판정은 '전체' 그룹, 탐색류는 보조 기준(좁은 쪽).", ""]
    if c0["ceiling"]:
        L += [f"**천장(사전 선언): AI+경계 탐지율 중앙값 {c0['base_median_rate']}% ≥ 90% — 개선 판정력 부족.**", ""]
    L += [f"**A. 재현 판정: {verdict}**", "", f"**B. 시드 3개: {b}**", ""]
    for g in res["groups"]:
        c = res["criteria"][g]
        L += [f"## {g}" + (" (판정용)" if g == "전체" else " (보고만)"), "",
              "| 계획 | " + " | ".join(SHOW) + " | 탐색 − AI+경계 | 탐색 − 일반 | 탐색 − 약한 | 탐색3 − 탐색 |",
              "|---" * (len(SHOW) + 5) + "|"]
        for v, p in res["plans"].items():
            r = p["rates"]
            pc = lambda a: 100 * r[a][g][0] / r[a][g][1] if r[a][g][1] else 0
            L.append(f"| {v} | " + " | ".join(f"{r[a][g][0]}/{r[a][g][1]}" for a in SHOW)
                     + f" | {pc(TARGET) - pc('AI+경계'):+.1f}%p | {pc(TARGET) - pc('AI+경계+일반'):+.1f}%p"
                     + f" | {pc(TARGET) - pc('AI+경계+약한탐색'):+.1f}%p | {pc(TARGET3) - pc(TARGET):+.1f}%p |")
        L += ["", f"- A 주: 탐색 향상 중앙값 {c['median_pp']}%p, 향상 계획 {c['n_improved']}/8 → {'충족' if c['primary_met'] else '미충족'}"
                  f" (엄격 기준: {c['strict_median_pp']}%p, {c['strict_n_improved']}/8)",
              f"- A 필수: AI+경계+일반 초과 {c['n_beat_generic']}/8 → {'충족' if c['mandatory_generic_met'] else '미충족'}"
                  f" · AI+경계+약한탐색 초과 {c['n_beat_weak']}/8 → {'충족' if c['mandatory_weak_met'] else '미충족'}",
              f"- B: 탐색3 − 탐색 중앙값 {c['seed3_median_pp']}%p, {c['seed3_n_improved']}/8 → B1 {'충족' if c['b1_met'] else '미충족'}"
                  f" · 탐색3 > 약한3 {c['seed3_n_beat_weak3']}/8 → B2 {'충족' if c['b2_met'] else '미충족'}",
              f"- (보고) 일반 향상 중앙값 {c['generic_median_pp']}%p({c['generic_n_improved']}/8) · 약한 탐색 향상 중앙값 {c['weak_median_pp']}%p({c['weak_n_improved']}/8)",
              f"- AI+경계 탐지율 중앙값 {c['base_median_rate']}% · 계획 간 편차: AI 단독 {c['spread_ai']} → AI+경계+탐색 {c['spread_full']}", ""]
    d = res["defect_level"]
    L += ["## C. 결함 단위 (보고만)", "",
          f"- 탐색이 더한 서로 다른 결함(어느 계획에서든 AI+경계 미탐 → +탐색 탐지): {d['n']}개 {d['explore_added_union']} (다단계 {d['n_multistep']})",
          f"- 탐색3 기준: {d['n3']}개 {d['explore3_added_union']}"]
    if "pooled_mcnemar_prev_plus_this" in d:
        L += [f"- 앞 holdout + 이번 합산 McNemar(AI+경계 vs AI+경계+탐색, 계획별): {d['pooled_mcnemar_prev_plus_this']}"]
    s = res["seed"]
    L += ["", "## 시드 민감도 (보고만)", "", f"- 단독 탐지 수: {s['counts']}",
          f"- 세 시드 모두 탐지: {s['intersection']}", f"- 하나라도 탐지: {s['union']}",
          f"- 본 탐색 결과가 8개 X run 에서 같음: {s['explore_same_across_plans']}", "",
          f"- W run: clean FAIL {res['w']['clean_fail'] or '없음'}, 시간 {res['w']['duration_s']}초, 테스트 {res['w']['n_tests']}, 탐지 {res['w']['detected']}", ""]
    L += ["## 모든 구성에서 미탐", ""]
    L += [f"- {m['id']} ({'다단계' if m['multistep'] else '단일'}{', 화면' if m['screen'] else ''}): {m['repro']}"
          for m in res["missed_by_all"]] or ["- 없음"]
    L += ["", "## 계획별 상세", ""]
    for v, p in res["plans"].items():
        L += [f"### {v}", f"- AI 결함별 결과: {p['ai_outcome']} — AI False PASS: {', '.join(p['ai_false_pass']) or '없음'}",
              f"- 탐색이 더한 것: {p['explore_added'] or '없음'} · 탐색3 이 더 더한 것: {p['explore3_added'] or '없음'}"
              f" · 약한 탐색이 더한 것: {p['weak_added'] or '없음'} · 일반이 더한 것: {p['generic_added'] or '없음'}",
              f"- 엄격·보조 기준 차이: {p['strict_vs_narrow'] or '없음'} · 탐색 BLOCKED 행: {p['explore_blocked']}",
              f"- 두 run 의 AI+경계 불일치: {p['bnd_run_mismatch'] or '없음'} · clean FAIL: {p['clean_fail']}",
              f"- McNemar(보조): {p['mcnemar']}", f"- 실행 시간(초): {p['duration_s']} · LLM 0원", ""]
    return "\n".join(L)
