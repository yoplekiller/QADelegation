"""Holdout4 집계 — docs/HOLDOUT4_PREREG.md §3~§5 그대로. 실행 결과를 본 뒤 이 집계 방식은 바꾸지 않는다.

입력: 계획마다 통합 run 2개 — M(AI+경계+다단계), N(AI+경계+일반). 나머지 군은 테스트 ID 부분집합 집계.
탐지 = 엄격 기준(결함 requirement_ids 연결 테스트 FAIL, clean FAIL 테스트 제외), 반복 1.
판정은 '전체' 그룹으로만 한다(§4). 다단계/단일 그룹은 보고만.
"""
from __future__ import annotations

import json
import statistics
from collections import Counter
from pathlib import Path

from ..evaluate.metrics import load_runs
from .holdout2 import _bad, ai_outcome, detect, mcnemar

PLANS = ["v1", "v1c", "v2a", "v2b", "v2c", "v3a", "v3b", "v3c"]
SHOW = ["AI 단독", "경계 단독", "다단계 단독", "일반 단독", "AI+경계", "AI+경계+다단계", "AI+경계+일반"]
PRIMARY_PP, PRIMARY_N, MANDATORY_N, CEILING = 8.0, 6, 6, 90.0


def _meta(run: Path) -> dict:
    return json.loads((run / "plan.json").read_text(encoding="utf-8"))["meta"]


def analyse(run_root: Path, faults: dict) -> dict:
    h4 = {f: x for f, x in faults.items() if x.get("split") == "holdout4"}
    groups = {
        "전체": sorted(h4),
        "다단계": sorted(f for f, x in h4.items() if x.get("multistep")),
        "단일": sorted(f for f, x in h4.items() if not x.get("multistep")),
    }
    rate = lambda d, ids: (sum(d.get(f, False) for f in ids), len(ids))
    res = {"groups": {k: len(v) for k, v in groups.items()}, "plans": {}}
    for v in PLANS:
        M, N = run_root / f"h4_{v}+m", run_root / f"h4_{v}+n"
        manM, rowsM, _ = load_runs([M]); manN, rowsN, _ = load_runs([N])
        mM, mN = _meta(M), _meta(N)
        ai, bnd, ms = set(mM["ai_ids"]), set(mM["boundary_ids"]), set(mM["multistep_ids"])
        aiN, bndN, gen = set(mN["ai_ids"]), set(mN["boundary_ids"]), set(mN["generic_ids"])
        arms = {
            "AI 단독": detect(rowsM, h4, ai),
            "경계 단독": detect(rowsM, h4, bnd),
            "다단계 단독": detect(rowsM, h4, ms),
            "AI+경계": detect(rowsM, h4, ai | bnd),
            "AI+경계+다단계": detect(rowsM, h4),
            "일반 단독": detect(rowsN, h4, gen),
            "AI+경계(N run)": detect(rowsN, h4, aiN | bndN),
            "AI+경계+일반": detect(rowsN, h4),
        }
        hit = lambda a: {f for f, x in arms[a].items() if x}
        out = ai_outcome(rowsM, h4, ai)
        res["plans"][v] = {
            "rates": {a: {g: rate(d, ids) for g, ids in groups.items()} for a, d in arms.items()},
            "detected": {a: sorted(hit(a)) for a in arms},
            "ai_outcome": dict(Counter(out.values())),
            "ai_false_pass": sorted(f for f, o in out.items() if o == "FALSE_PASS"),
            "clean_fail": {"m": sorted(_bad(rowsM)), "n": sorted(_bad(rowsN))},
            "multistep_added": sorted(hit("AI+경계+다단계") - hit("AI+경계")),
            "generic_added": sorted(hit("AI+경계+일반") - hit("AI+경계")),
            "lost_m": sorted(hit("AI+경계") - hit("AI+경계+다단계")),
            "bnd_run_mismatch": sorted(f for f in h4 if arms["AI+경계"].get(f) != arms["AI+경계(N run)"].get(f)),
            "mcnemar": {"AI+경계 vs AI+경계+다단계": mcnemar(arms["AI+경계"], arms["AI+경계+다단계"]),
                        "AI+경계+일반 vs AI+경계+다단계": mcnemar(arms["AI+경계+일반"], arms["AI+경계+다단계"])},
            "duration_s": {"m": manM[0].get("elapsed_s"), "n": manN[0].get("elapsed_s")},
        }
    pct = lambda r, a, g: 100 * r[a][g][0] / r[a][g][1] if r[a][g][1] else 0.0
    res["criteria"] = {}
    for g in groups:
        R = [res["plans"][v]["rates"] for v in PLANS]
        imp = [pct(r, "AI+경계+다단계", g) - pct(r, "AI+경계", g) for r in R]
        gimp = [pct(r, "AI+경계+일반", g) - pct(r, "AI+경계", g) for r in R]
        beat = sum(pct(r, "AI+경계+다단계", g) > pct(r, "AI+경계+일반", g) for r in R)
        base = [pct(r, "AI+경계", g) for r in R]
        n_ai = [r["AI 단독"][g][0] for r in R]
        n_full = [r["AI+경계+다단계"][g][0] for r in R]
        res["criteria"][g] = {
            "improvement_pp": [round(x, 1) for x in imp], "median_pp": round(statistics.median(imp), 1),
            "n_improved": sum(x > 0 for x in imp), "n_beat_generic": beat,
            "primary_met": statistics.median(imp) >= PRIMARY_PP and sum(x > 0 for x in imp) >= PRIMARY_N,
            "mandatory_met": beat >= MANDATORY_N,
            "generic_improvement_pp": [round(x, 1) for x in gimp],
            "generic_median_pp": round(statistics.median(gimp), 1), "generic_n_improved": sum(x > 0 for x in gimp),
            "base_median_rate": round(statistics.median(base), 1),
            "ceiling": statistics.median(base) >= CEILING,
            "spread_ai": max(n_ai) - min(n_ai), "spread_full": max(n_full) - min(n_full),
        }
    every = set(h4)
    for v in PLANS:
        d = res["plans"][v]["detected"]
        every -= set(d["AI+경계+다단계"]) | set(d["AI+경계+일반"])
    res["missed_by_all"] = [{"id": f, "multistep": h4[f].get("multistep"), "repro": h4[f].get("repro")}
                            for f in sorted(every)]
    return res


def render(res: dict) -> str:
    c0 = res["criteria"]["전체"]
    verdict = ("다단계 규칙 효과 확인" if c0["primary_met"] and c0["mandatory_met"]
               else "주 기준 충족, 필수 미충족 → 다단계 규칙 효과 아님(테스트 양 효과)" if c0["primary_met"]
               else "주 기준 미충족 → 다단계 규칙 효과 확인 안 됨")
    L = ["# Holdout4 결과 (사전 등록 docs/HOLDOUT4_PREREG.md 기준)", "",
         f"결함: {res['groups']} — 반복 1, 군은 통합 run 의 테스트 부분집합 집계. 판정은 '전체' 그룹.", ""]
    if c0["ceiling"]:
        L += [f"**천장(사전 선언): AI+경계 탐지율 중앙값 {c0['base_median_rate']}% ≥ 90% — 개선 판정력 부족.**", ""]
    L += [f"**판정: {verdict}**", ""]
    for g in res["groups"]:
        c = res["criteria"][g]
        L += [f"## {g}" + (" (판정용)" if g == "전체" else " (보고만)"), "",
              "| 계획 | " + " | ".join(SHOW) + " | 다단계 − AI+경계 | 다단계 − 일반 |", "|---" * (len(SHOW) + 3) + "|"]
        for v, p in res["plans"].items():
            r = p["rates"]
            pc = lambda a: 100 * r[a][g][0] / r[a][g][1] if r[a][g][1] else 0
            L.append(f"| {v} | " + " | ".join(f"{r[a][g][0]}/{r[a][g][1]}" for a in SHOW)
                     + f" | {pc('AI+경계+다단계') - pc('AI+경계'):+.1f}%p | {pc('AI+경계+다단계') - pc('AI+경계+일반'):+.1f}%p |")
        L += ["", f"- 다단계 향상 중앙값 {c['median_pp']}%p, 향상 계획 {c['n_improved']}/8, AI+경계+일반 초과 {c['n_beat_generic']}/8"
                  f" → 주 기준 {'충족' if c['primary_met'] else '미충족'}, 필수 조건 {'충족' if c['mandatory_met'] else '미충족'}",
              f"- (보조, 가설 3) 일반 향상 중앙값 {c['generic_median_pp']}%p, 향상 계획 {c['generic_n_improved']}/8",
              f"- AI+경계 탐지율 중앙값 {c['base_median_rate']}% · 계획 간 편차: AI 단독 {c['spread_ai']} → AI+경계+다단계 {c['spread_full']}", ""]
    L += ["## 모든 구성에서 미탐", ""]
    L += [f"- {m['id']} ({'다단계' if m['multistep'] else '단일'}): {m['repro']}" for m in res["missed_by_all"]] or ["- 없음"]
    L += ["", "## 계획별 상세", ""]
    for v, p in res["plans"].items():
        L += [f"### {v}", f"- AI 결함별 결과: {p['ai_outcome']} — AI False PASS: {', '.join(p['ai_false_pass']) or '없음'}",
              f"- 다단계가 더한 것(AI+경계 대비): {p['multistep_added'] or '없음'} · 일반이 더한 것: {p['generic_added'] or '없음'}",
              f"- 병합으로 잃은 탐지(M): {p['lost_m'] or '없음'} · 두 run 의 AI+경계 불일치: {p['bnd_run_mismatch'] or '없음'}",
              f"- clean FAIL 테스트: {p['clean_fail']}",
              f"- McNemar(보조): {p['mcnemar']}", f"- 실행 시간(초): {p['duration_s']} · LLM 0원", ""]
    return "\n".join(L)
