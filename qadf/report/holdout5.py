"""Holdout5 집계 — docs/HOLDOUT5_PREREG.md §1·§3~§5 그대로. 실행 결과를 본 뒤 이 집계 방식은 바꾸지 않는다.

입력: 계획마다 통합 run 2개 — X(AI+경계+탐색), Y(AI+경계+일반) — 와 AI 무관 run W(약한 탐색 + 탐색 s2 + s3) 1개.
나머지 군은 테스트 ID 부분집합 집계, 'A ∪ B' 군은 결함별 OR(테스트마다 reset 하므로 통합 run 과 같음, §1I).
탐지 = 엄격 기준(결함 requirement_ids 연결 테스트 FAIL, clean FAIL 테스트 제외), 반복 1.
탐색·약한 탐색 테스트는 **보조 기준**(prereg §1)도 계산: FAIL 난 Assertion 의 `reqs`(그 행동의 요구사항)가 결함 요구사항과
겹칠 때만 그 결함 탐지로 센다. 판정은 보조 기준(좁은 쪽), 엄격 기준은 함께 보고. 판정은 '전체' 그룹.
"""
from __future__ import annotations

import json
import statistics
from collections import Counter
from pathlib import Path

from ..evaluate.metrics import load_runs
from .holdout2 import _bad, ai_outcome, detect, mcnemar

PLANS = ["v1", "v1c", "v2a", "v2b", "v2c", "v3a", "v3b", "v3c"]
SHOW = ["AI 단독", "경계 단독", "탐색 단독", "약한탐색 단독", "일반 단독", "AI+경계",
        "AI+경계+탐색", "AI+경계+약한탐색", "AI+경계+일반"]
PRIMARY_PP, PRIMARY_N, MANDATORY_N, CEILING = 8.0, 6, 6, 90.0
TARGET = "AI+경계+탐색"


def _meta(run: Path) -> dict:
    return json.loads((run / "plan.json").read_text(encoding="utf-8"))["meta"]


def narrow(rows: list[dict], tests: dict, ids: set[str]) -> list[dict]:
    """보조 기준: ids(탐색류) 테스트의 FAIL 행은 requirement_ids 를 '실패한 Assertion 의 reqs 합집합'으로 바꾼다."""
    out = []
    for r in rows:
        if r["test_id"] in ids and r["status"] == "FAIL":
            ev = json.loads(Path(r["evidence_file"]).read_text(encoding="utf-8"))
            steps = tests[r["test_id"]]["steps"]
            reqs = sorted({q for a in ev["assertions"] if not a["passed"] for q in steps[a["step"]].get("reqs", [])})
            r = r | {"requirement_ids": reqs}
        out.append(r)
    return out


def _or(*ds: dict) -> dict:
    keys = set().union(*ds)
    return {f: any(d.get(f, False) for d in ds) for f in keys}


def analyse(run_root: Path, faults: dict) -> dict:
    h5 = {f: x for f, x in faults.items() if x.get("split") == "holdout5"}
    groups = {
        "전체": sorted(h5),
        "다단계": sorted(f for f, x in h5.items() if x.get("multistep")),
        "단일": sorted(f for f, x in h5.items() if not x.get("multistep")),
        "화면": sorted(f for f, x in h5.items() if x.get("screen")),
        "화면 제외": sorted(f for f, x in h5.items() if not x.get("screen")),
    }
    rate = lambda d, ids: (sum(d.get(f, False) for f in ids), len(ids))
    res = {"groups": {k: len(v) for k, v in groups.items()}, "plans": {}}

    W = run_root / "h5_w"
    manW, rowsW, testsW = load_runs([W])
    mW = _meta(W)
    weak, s2, s3 = set(mW["weak_ids"]), set(mW["s2_ids"]), set(mW["s3_ids"])
    nW = narrow(rowsW, testsW, weak | s2 | s3)
    w_arms = {"약한탐색 단독": detect(nW, h5, weak), "약한탐색 단독(엄격)": detect(rowsW, h5, weak),
              "탐색 s2 단독": detect(nW, h5, s2), "탐색 s3 단독": detect(nW, h5, s3)}
    res["w"] = {"clean_fail": sorted(_bad(rowsW)), "duration_s": manW[0].get("elapsed_s"),
                "detected": {a: sorted(f for f, x in d.items() if x) for a, d in w_arms.items()}}

    for v in PLANS:
        X, Y = run_root / f"h5_{v}+x", run_root / f"h5_{v}+y"
        manX, rowsX, testsX = load_runs([X]); manY, rowsY, _ = load_runs([Y])
        mX, mY = _meta(X), _meta(Y)
        ai, bnd, ex = set(mX["ai_ids"]), set(mX["boundary_ids"]), set(mX["explore_ids"])
        aiY, bndY, gen = set(mY["ai_ids"]), set(mY["boundary_ids"]), set(mY["generic_ids"])
        nX = narrow(rowsX, testsX, ex)
        base = detect(rowsX, h5, ai | bnd)
        ex_n, ex_s = detect(nX, h5, ex), detect(rowsX, h5, ex)
        arms = {
            "AI 단독": detect(rowsX, h5, ai),
            "경계 단독": detect(rowsX, h5, bnd),
            "탐색 단독": ex_n,
            "탐색 단독(엄격)": ex_s,
            "AI+경계": base,
            "AI+경계+탐색": _or(base, ex_n),
            "AI+경계+탐색(엄격)": detect(rowsX, h5),
            "약한탐색 단독": w_arms["약한탐색 단독"],
            "AI+경계+약한탐색": _or(base, w_arms["약한탐색 단독"]),
            "일반 단독": detect(rowsY, h5, gen),
            "AI+경계(Y run)": detect(rowsY, h5, aiY | bndY),
            "AI+경계+일반": detect(rowsY, h5),
        }
        hit = lambda a: {f for f, x in arms[a].items() if x}
        out = ai_outcome(rowsX, h5, ai)
        res["plans"][v] = {
            "rates": {a: {g: rate(d, ids) for g, ids in groups.items()} for a, d in arms.items()},
            "detected": {a: sorted(hit(a)) for a in arms},
            "ai_outcome": dict(Counter(out.values())),
            "ai_false_pass": sorted(f for f, o in out.items() if o == "FALSE_PASS"),
            "clean_fail": {"x": sorted(_bad(rowsX)), "y": sorted(_bad(rowsY))},
            "explore_added": sorted(hit("AI+경계+탐색") - hit("AI+경계")),
            "weak_added": sorted(hit("AI+경계+약한탐색") - hit("AI+경계")),
            "generic_added": sorted(hit("AI+경계+일반") - hit("AI+경계")),
            "strict_vs_narrow": sorted(hit("AI+경계+탐색(엄격)") ^ hit("AI+경계+탐색")),
            "explore_blocked": sum(1 for r in rowsX if r["test_id"] in ex and r["variant"] != "clean"
                                   and r["status"] == "BLOCKED"),
            "bnd_run_mismatch": sorted(f for f in h5 if arms["AI+경계"].get(f) != arms["AI+경계(Y run)"].get(f)),
            "mcnemar": {"AI+경계 vs AI+경계+탐색": mcnemar(arms["AI+경계"], arms["AI+경계+탐색"]),
                        "AI+경계+일반 vs AI+경계+탐색": mcnemar(arms["AI+경계+일반"], arms["AI+경계+탐색"]),
                        "AI+경계+약한탐색 vs AI+경계+탐색": mcnemar(arms["AI+경계+약한탐색"], arms["AI+경계+탐색"])},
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
        beat_g = sum(pct(r, TARGET, g) > pct(r, "AI+경계+일반", g) for r in R)
        beat_w = sum(pct(r, TARGET, g) > pct(r, "AI+경계+약한탐색", g) for r in R)
        base = [pct(r, "AI+경계", g) for r in R]
        n_ai = [r["AI 단독"][g][0] for r in R]
        n_full = [r[TARGET][g][0] for r in R]
        med = statistics.median(imp)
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
        }
    seeds = {k: set(res["w"]["detected"][k]) for k in ("탐색 s2 단독", "탐색 s3 단독")}
    seeds["탐색 본 단독"] = set(res["plans"][PLANS[0]]["detected"]["탐색 단독"])
    res["seed"] = {"counts": {k: len(v) for k, v in seeds.items()},
                   "intersection": sorted(set.intersection(*seeds.values())), "union": sorted(set.union(*seeds.values())),
                   "explore_same_across_plans": len({tuple(res["plans"][v]["detected"]["탐색 단독"]) for v in PLANS}) == 1}
    every = set(h5)
    for v in PLANS:
        d = res["plans"][v]["detected"]
        every -= set(d[TARGET]) | set(d["AI+경계+일반"]) | set(d["AI+경계+약한탐색"]) | set(d["AI+경계+탐색(엄격)"])
    every -= set(res["seed"]["union"])
    res["missed_by_all"] = [{"id": f, "multistep": h5[f].get("multistep"), "screen": h5[f].get("screen"),
                             "repro": h5[f].get("repro")} for f in sorted(every)]
    return res


def render(res: dict) -> str:
    c0 = res["criteria"]["전체"]
    ok = c0["primary_met"] and c0["mandatory_generic_met"] and c0["mandatory_weak_met"]
    if ok:
        verdict = "탐색 생성기 효과 확인(주 기준·필수 1·필수 2 모두 충족)"
    elif not c0["primary_met"]:
        verdict = "주 기준 미충족 → 탐색 생성기 효과 확인 안 됨"
    elif not c0["mandatory_generic_met"]:
        verdict = "주 기준 충족, 필수 1(일반 초과) 미충족 → 테스트 양 효과와 구분 안 됨"
    else:
        verdict = "주 기준·필수 1 충족, 필수 2(약한 탐색 초과) 미충족 → 효과는 요청 노출, 모델 오라클 효과 아님"
    L = ["# Holdout5 결과 (사전 등록 docs/HOLDOUT5_PREREG.md 기준)", "",
         f"결함: {res['groups']} — 반복 1, 군은 통합 run 의 테스트 부분집합·합집합 집계. 판정은 '전체' 그룹, 탐색은 보조 기준(좁은 쪽).", ""]
    if c0["ceiling"]:
        L += [f"**천장(사전 선언): AI+경계 탐지율 중앙값 {c0['base_median_rate']}% ≥ 90% — 개선 판정력 부족.**", ""]
    L += [f"**판정: {verdict}**", ""]
    for g in res["groups"]:
        c = res["criteria"][g]
        L += [f"## {g}" + (" (판정용)" if g == "전체" else " (보고만)"), "",
              "| 계획 | " + " | ".join(SHOW) + " | 탐색 − AI+경계 | 탐색 − 일반 | 탐색 − 약한 |", "|---" * (len(SHOW) + 4) + "|"]
        for v, p in res["plans"].items():
            r = p["rates"]
            pc = lambda a: 100 * r[a][g][0] / r[a][g][1] if r[a][g][1] else 0
            L.append(f"| {v} | " + " | ".join(f"{r[a][g][0]}/{r[a][g][1]}" for a in SHOW)
                     + f" | {pc(TARGET) - pc('AI+경계'):+.1f}%p | {pc(TARGET) - pc('AI+경계+일반'):+.1f}%p"
                     + f" | {pc(TARGET) - pc('AI+경계+약한탐색'):+.1f}%p |")
        L += ["", f"- 탐색 향상 중앙값 {c['median_pp']}%p, 향상 계획 {c['n_improved']}/8 → 주 기준 {'충족' if c['primary_met'] else '미충족'}"
                  f" (엄격 기준: {c['strict_median_pp']}%p, {c['strict_n_improved']}/8)",
              f"- AI+경계+일반 초과 {c['n_beat_generic']}/8 → 필수 1 {'충족' if c['mandatory_generic_met'] else '미충족'}"
                  f" · AI+경계+약한탐색 초과 {c['n_beat_weak']}/8 → 필수 2 {'충족' if c['mandatory_weak_met'] else '미충족'}",
              f"- (보고) 일반 향상 중앙값 {c['generic_median_pp']}%p({c['generic_n_improved']}/8) · 약한 탐색 향상 중앙값 {c['weak_median_pp']}%p({c['weak_n_improved']}/8)",
              f"- AI+경계 탐지율 중앙값 {c['base_median_rate']}% · 계획 간 편차: AI 단독 {c['spread_ai']} → AI+경계+탐색 {c['spread_full']}", ""]
    s = res["seed"]
    L += ["## 시드 민감도 (보고만)", "", f"- 단독 탐지 수: {s['counts']}",
          f"- 세 시드 모두 탐지: {s['intersection']}", f"- 하나라도 탐지: {s['union']}",
          f"- 본 탐색 결과가 8개 X run 에서 같음: {s['explore_same_across_plans']}", "",
          f"- W run: clean FAIL {res['w']['clean_fail'] or '없음'}, 시간 {res['w']['duration_s']}초, 탐지 {res['w']['detected']}", ""]
    L += ["## 모든 구성에서 미탐", ""]
    L += [f"- {m['id']} ({'다단계' if m['multistep'] else '단일'}{', 화면' if m['screen'] else ''}): {m['repro']}"
          for m in res["missed_by_all"]] or ["- 없음"]
    L += ["", "## 계획별 상세", ""]
    for v, p in res["plans"].items():
        L += [f"### {v}", f"- AI 결함별 결과: {p['ai_outcome']} — AI False PASS: {', '.join(p['ai_false_pass']) or '없음'}",
              f"- 탐색이 더한 것: {p['explore_added'] or '없음'} · 약한 탐색이 더한 것: {p['weak_added'] or '없음'} · 일반이 더한 것: {p['generic_added'] or '없음'}",
              f"- 엄격·보조 기준 차이: {p['strict_vs_narrow'] or '없음'} · 탐색 BLOCKED 행: {p['explore_blocked']}",
              f"- 두 run 의 AI+경계 불일치: {p['bnd_run_mismatch'] or '없음'} · clean FAIL: {p['clean_fail']}",
              f"- McNemar(보조): {p['mcnemar']}", f"- 실행 시간(초): {p['duration_s']} · LLM 0원", ""]
    return "\n".join(L)
