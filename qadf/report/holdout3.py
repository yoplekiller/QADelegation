"""Holdout3 집계 — docs/HOLDOUT3_PREREG.md §3~§5 그대로. 실행 결과를 본 뒤 이 집계 방식은 바꾸지 않는다.

입력: 계획마다 통합 run 2개 — R(AI+경계+패턴), G(AI+일반). 나머지 군은 테스트 ID 부분집합 집계.
탐지 = 엄격 기준(결함 requirement_ids 연결 테스트 FAIL, clean FAIL 테스트 제외), 반복 1.
"""
from __future__ import annotations

import json
import statistics
from collections import Counter
from pathlib import Path

from ..evaluate.metrics import load_runs
from .holdout2 import _bad, ai_outcome, detect, mcnemar

PLANS = ["v1", "v1c", "v2a", "v2b", "v2c", "v3a", "v3b", "v3c"]
ARMS = ["AI 단독", "경계 단독", "패턴 단독", "일반 단독", "AI+경계", "AI+일반", "AI+경계+패턴"]


def analyse(run_root: Path, faults: dict) -> dict:
    h3 = {f: x for f, x in faults.items() if x.get("split") == "holdout3"}
    groups = {
        "전체": sorted(h3),
        "G": sorted(f for f, x in h3.items() if x.get("source") == "mutation"),
        "I": sorted(f for f, x in h3.items() if x.get("source") == "independent"),
        "경계": sorted(f for f, x in h3.items() if x.get("boundary")),
        "비경계": sorted(f for f, x in h3.items() if not x.get("boundary")),
    }
    rate = lambda d, ids: (sum(d.get(f, False) for f in ids), len(ids))
    res = {"groups": {k: len(v) for k, v in groups.items()}, "plans": {}}
    pattern_reqs = set()
    for v in PLANS:
        R, G = run_root / f"h3_{v}+rp", run_root / f"h3_{v}+generic"
        manR, rowsR, _ = load_runs([R]); manG, rowsG, _ = load_runs([G])
        mR = json.loads((R / "plan.json").read_text(encoding="utf-8"))["meta"]
        mG = json.loads((G / "plan.json").read_text(encoding="utf-8"))["meta"]
        ai, bnd, pat = set(mR["ai_ids"]), set(mR["boundary_ids"]), set(mR["pattern_ids"])
        gen = set(mG["generic_ids"])
        planR = json.loads((R / "plan.json").read_text(encoding="utf-8"))
        pattern_reqs |= {r for t in planR["tests"] if t["id"] in pat for r in t["requirement_ids"]}
        arms = {
            "AI 단독": detect(rowsR, h3, ai),
            "경계 단독": detect(rowsR, h3, bnd),
            "패턴 단독": detect(rowsR, h3, pat),
            "AI+경계": detect(rowsR, h3, ai | bnd),
            "AI+경계+패턴": detect(rowsR, h3),
            "AI 단독(일반 run)": detect(rowsG, h3, set(mG["ai_ids"])),
            "일반 단독": detect(rowsG, h3, gen),
            "AI+일반": detect(rowsG, h3),
        }
        out = ai_outcome(rowsR, h3, ai)
        res["plans"][v] = {
            "rates": {a: {g: rate(d, ids) for g, ids in groups.items()} for a, d in arms.items()},
            "detected": {a: sorted(f for f, x in d.items() if x) for a, d in arms.items()},
            "ai_outcome": dict(Counter(out.values())),
            "ai_false_pass": sorted(f for f, o in out.items() if o == "FALSE_PASS"),
            "clean_fail": {"rp": sorted(_bad(rowsR)), "generic": sorted(_bad(rowsG))},
            "pattern_added": sorted({f for f, x in arms["AI+경계+패턴"].items() if x}
                                    - {f for f, x in arms["AI+경계"].items() if x}),
            "lost": sorted(f for f, x in arms["AI 단독"].items() if x and not arms["AI+경계+패턴"].get(f)),
            "ai_run_mismatch": sorted(f for f in h3 if arms["AI 단독"].get(f) != arms["AI 단독(일반 run)"].get(f)),
            "mcnemar": {"AI 단독 vs AI+경계+패턴": mcnemar(arms["AI 단독"], arms["AI+경계+패턴"]),
                        "AI+일반 vs AI+경계+패턴": mcnemar(arms["AI+일반"], arms["AI+경계+패턴"])},
            "duration_s": {"rp": manR[0].get("elapsed_s"), "generic": manG[0].get("elapsed_s")},
        }
    pct = lambda r, a, g: 100 * r[a][g][0] / r[a][g][1] if r[a][g][1] else 0.0
    res["criteria"] = {}
    for g in groups:
        imp, beat, beat_eq = [], 0, 0
        for v in PLANS:
            r = res["plans"][v]["rates"]
            imp.append(pct(r, "AI+경계+패턴", g) - pct(r, "AI 단독", g))
            beat += pct(r, "AI+경계+패턴", g) > pct(r, "AI+일반", g)
            beat_eq += pct(r, "AI+경계", g) > pct(r, "AI+일반", g)
        n_ai = [res["plans"][v]["rates"]["AI 단독"][g][0] for v in PLANS]
        n_full = [res["plans"][v]["rates"]["AI+경계+패턴"][g][0] for v in PLANS]
        ai_rates = [pct(res["plans"][v]["rates"], "AI 단독", g) for v in PLANS]
        res["criteria"][g] = {
            "improvement_pp": [round(x, 1) for x in imp], "median_pp": round(statistics.median(imp), 1),
            "n_improved": sum(x > 0 for x in imp), "n_beat_generic": beat, "n_bnd_beat_generic_same_size": beat_eq,
            "primary_met": statistics.median(imp) >= 7.5 and sum(x > 0 for x in imp) >= 6,
            "mandatory_met": beat >= 6,
            "spread_ai": max(n_ai) - min(n_ai), "spread_full": max(n_full) - min(n_full),
            "spread_absorbed": (max(n_full) - min(n_full)) < (max(n_ai) - min(n_ai)),
            "ai_median_rate": round(statistics.median(ai_rates), 1),
            "ceiling": statistics.median(ai_rates) >= 90.0,
        }
    over = [f for f in groups["I"] if set(h3[f]["requirement_ids"]) & pattern_reqs]
    res["pattern_req_overlap_I"] = {"n": len(over), "of": len(groups["I"]), "ids": over}
    return res


def render(res: dict) -> str:
    L = ["# Holdout3 결과 (사전 등록 docs/HOLDOUT3_PREREG.md 기준)", "",
         f"결함: {res['groups']} — 반복 1, 군은 통합 run 의 테스트 부분집합 집계.", ""]
    show = ["AI 단독", "경계 단독", "패턴 단독", "AI+경계", "AI+경계+패턴", "일반 단독", "AI+일반"]
    for g in res["groups"]:
        c = res["criteria"][g]
        L += [f"## {g}", ""]
        if c["ceiling"]:
            L += [f"**천장(사전 선언): AI 단독 탐지율 중앙값 {c['ai_median_rate']}% ≥ 90% — 개선 판정력 부족.**", ""]
        L += ["| 계획 | " + " | ".join(show) + " | +경계+패턴 − AI | +경계+패턴 − AI+일반 |", "|---" * (len(show) + 3) + "|"]
        for v, p in res["plans"].items():
            r = p["rates"]
            pc = lambda a: 100 * r[a][g][0] / r[a][g][1] if r[a][g][1] else 0
            L.append(f"| {v} | " + " | ".join(f"{r[a][g][0]}/{r[a][g][1]}" for a in show)
                     + f" | {pc('AI+경계+패턴') - pc('AI 단독'):+.1f}%p | {pc('AI+경계+패턴') - pc('AI+일반'):+.1f}%p |")
        L += ["", f"- 향상 중앙값 {c['median_pp']}%p, 향상 계획 {c['n_improved']}/8, AI+일반 초과 {c['n_beat_generic']}/8"
                  f" → 주 기준 {'충족' if c['primary_met'] else '미충족'}, 필수 조건 {'충족' if c['mandatory_met'] else '미충족'}",
              f"- 같은 크기 비교 AI+경계(40) > AI+일반(40): {c['n_bnd_beat_generic_same_size']}/8",
              f"- 계획 간 편차(최대−최소 탐지 수): AI 단독 {c['spread_ai']} → AI+경계+패턴 {c['spread_full']}"
              f" ({'흡수' if c['spread_absorbed'] else '흡수 안 됨'}) · AI 단독 탐지율 중앙값 {c['ai_median_rate']}%", ""]
    o = res["pattern_req_overlap_I"]
    L += ["## 계획별 상세", "", f"I 결함 중 패턴 테스트 요구사항과 겹치는 것: {o['n']}/{o['of']} {o['ids']}", ""]
    for v, p in res["plans"].items():
        L += [f"### {v}", f"- AI 결함별 결과: {p['ai_outcome']} — AI False PASS: {', '.join(p['ai_false_pass']) or '없음'}",
              f"- 패턴이 더한 것(AI+경계 대비): {p['pattern_added'] or '없음'} · 병합으로 잃은 탐지: {p['lost'] or '없음'}",
              f"- clean FAIL 테스트: {p['clean_fail']} · 두 run 의 AI 단독 불일치: {p['ai_run_mismatch'] or '없음'}",
              f"- McNemar(보조): {p['mcnemar']}", f"- 실행 시간(초): {p['duration_s']} · LLM 0원", ""]
    return "\n".join(L)
