"""Holdout2 집계 — docs/HOLDOUT2_PREREG.md §6~§8 그대로. 실행 결과를 본 뒤 이 집계 방식은 바꾸지 않는다.

입력: 계획마다 통합 run 2개(AI+규칙, AI+일반). AI 단독·규칙 단독·일반 단독은 그 run 의 부분집합(테스트 ID)으로 집계.
탐지 = 엄격 기준(결함 요구사항에 연결된 테스트 FAIL, clean 과반 FAIL 테스트 제외) 반복 과반.
"""

from __future__ import annotations

import json
import math
import statistics
from collections import Counter
from pathlib import Path

from .. import ROOT
from ..evaluate.metrics import load_runs
from ..evaluate.repeats import per_fault_repeat_detection

PLANS = ["v1", "v1c", "v2a", "v2b", "v2c"]


def _bad(rows) -> set[str]:
    cl = [r for r in rows if r["variant"] == "clean"]
    n = len({r["repeat"] for r in cl}) or 1
    return {t for t, k in Counter(r["test_id"] for r in cl if r["status"] == "FAIL").items() if k / n > 0.5}


def detect(rows, faults, ids: set[str] | None = None) -> dict[str, bool]:
    sub = [r for r in rows if ids is None or r["test_id"] in ids]
    det = per_fault_repeat_detection(sub, faults, _bad(sub))
    out = {f: sum(h) / len(h) > 0.5 for f, h in det.items()}
    for f in faults:                       # 연결 테스트가 하나도 안 돈 결함도 미탐으로
        if f in {r["variant"] for r in rows}:
            out.setdefault(f, False)
    return out


def ai_outcome(rows, faults, ai_ids: set[str]) -> dict[str, str]:
    """AI 테스트 기준 결함별 결과: DETECTED / FALSE_PASS(연결 테스트 과반 PASS) / NO_VERDICT / NOT_COVERED."""
    det = detect(rows, faults, ai_ids)
    out = {}
    for f, ok in det.items():
        if ok:
            out[f] = "DETECTED"
            continue
        linked = [r for r in rows if r["variant"] == f and r["test_id"] in ai_ids
                  and set(r["requirement_ids"]) & set(faults[f]["requirement_ids"])]
        if not linked:
            out[f] = "NOT_COVERED"
            continue
        reps = sorted({r["repeat"] for r in linked})
        passed = [all(r["status"] == "PASS" for r in linked if r["repeat"] == k) for k in reps]
        out[f] = "FALSE_PASS" if sum(passed) / len(passed) > 0.5 else "NO_VERDICT"
    return out


def mcnemar(a: dict[str, bool], b: dict[str, bool]) -> dict:
    """짝 결함: b10 = a 만 탐지, b01 = b 만 탐지. 정확 이항 양측 p. 보조 지표."""
    ids = set(a) & set(b)
    b10 = sum(a[f] and not b[f] for f in ids)
    b01 = sum(b[f] and not a[f] for f in ids)
    n = b10 + b01
    p = 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, k) for k in range(0, min(b10, b01) + 1)) / 2 ** n)
    return {"only_first": b10, "only_second": b01, "p_exact": round(p, 4)}


def _rate(d: dict[str, bool], ids) -> tuple[int, int]:
    ids = [f for f in ids if f in d]
    return sum(d[f] for f in ids), len(ids)


def analyse(run_root: Path, faults: dict) -> dict:
    h2 = {f: x for f, x in faults.items() if x.get("split") == "holdout2"}
    groups = {
        "전체": sorted(h2),
        "G": sorted(f for f, x in h2.items() if x.get("source") == "mutation"),
        "I": sorted(f for f, x in h2.items() if x.get("source") == "independent"),
        "경계": sorted(f for f, x in h2.items() if x.get("boundary")),
        "비경계": sorted(f for f, x in h2.items() if not x.get("boundary")),
    }
    res = {"groups": {k: len(v) for k, v in groups.items()}, "plans": {}}
    for v in PLANS:
        P = {}
        for kind in ("rules", "generic"):
            rd = run_root / f"h2_{v}+{kind}"
            man, rows, tests = load_runs([rd])
            plan = json.loads((rd / "plan.json").read_text(encoding="utf-8"))
            n_ai = plan["meta"]["n_ai_tests"]
            ai_ids = {t["id"] for t in plan["tests"][:n_ai]}
            add_ids = {t["id"] for t in plan["tests"][n_ai:]}
            P[kind] = {"rows": rows, "ai": ai_ids, "add": add_ids, "man": man[0]}
        arms = {
            "AI 단독": detect(P["rules"]["rows"], h2, P["rules"]["ai"]),
            "규칙 단독": detect(P["rules"]["rows"], h2, P["rules"]["add"]),
            "AI+규칙": detect(P["rules"]["rows"], h2),
            "AI 단독(일반 run)": detect(P["generic"]["rows"], h2, P["generic"]["ai"]),
            "일반 단독": detect(P["generic"]["rows"], h2, P["generic"]["add"]),
            "AI+일반": detect(P["generic"]["rows"], h2),
        }
        rates = {a: {g: _rate(d, ids) for g, ids in groups.items()} for a, d in arms.items()}
        clean_fail = {}
        for kind in ("rules", "generic"):
            bad = _bad(P[kind]["rows"])
            clean_fail[kind] = {"ai": sorted(bad & P[kind]["ai"]), "added": sorted(bad & P[kind]["add"])}
        lost_rules = sorted(f for f in arms["AI 단독"] if arms["AI 단독"][f] and not arms["AI+규칙"].get(f))
        lost_generic = sorted(f for f in arms["AI 단독(일반 run)"] if arms["AI 단독(일반 run)"][f] and not arms["AI+일반"].get(f))
        dur = {k: P[k]["man"].get("elapsed_s") for k in P}
        res["plans"][v] = {
            "rates": rates,
            "detected": {a: sorted(f for f, x in d.items() if x) for a, d in arms.items()},
            "ai_outcome": Counter(ai_outcome(P["rules"]["rows"], h2, P["rules"]["ai"]).values()),
            "ai_false_pass": sorted(f for f, o in ai_outcome(P["rules"]["rows"], h2, P["rules"]["ai"]).items() if o == "FALSE_PASS"),
            "lost": {"rules": lost_rules, "generic": lost_generic},
            "clean_majority_fail": clean_fail,
            "mcnemar": {"AI 단독 vs AI+규칙": mcnemar(arms["AI 단독"], arms["AI+규칙"]),
                        "AI+일반 vs AI+규칙": mcnemar(arms["AI+일반"], arms["AI+규칙"])},
            "duration_s": dur,
        }
    # 성공 기준(§7) — 전체(G+I) 기준으로 판정, G·I 따로 보고
    res["criteria"] = {}
    for g in groups:
        imp, beat = [], 0
        for v in PLANS:
            r = res["plans"][v]["rates"]
            pct = lambda a: 100 * r[a][g][0] / r[a][g][1] if r[a][g][1] else 0.0
            imp.append(pct("AI+규칙") - pct("AI 단독"))
            beat += pct("AI+규칙") > pct("AI+일반")
        res["criteria"][g] = {"improvement_pp": [round(x, 1) for x in imp], "median_pp": round(statistics.median(imp), 1),
                              "n_improved": sum(x > 0 for x in imp), "n_beat_generic": beat,
                              "primary_met": statistics.median(imp) >= 7.5 and sum(x > 0 for x in imp) >= 4,
                              "mandatory_met": beat >= 4}
    return res


def render(res: dict) -> str:
    L = ["# Holdout2 결과 (사전 등록 docs/HOLDOUT2_PREREG.md 기준)", "",
         f"결함: {res['groups']} — AI 단독·규칙 단독·일반 단독은 통합 run 의 테스트 부분집합 집계.", ""]
    arms = ["AI 단독", "규칙 단독", "AI+규칙", "일반 단독", "AI+일반"]
    for g in res["groups"]:
        L += [f"## {g}", "", "| 계획 | " + " | ".join(arms) + " | AI+규칙 − AI | AI+규칙 − AI+일반 |",
              "|---" * (len(arms) + 3) + "|"]
        for v, p in res["plans"].items():
            r = p["rates"]
            cell = lambda a: f"{r[a][g][0]}/{r[a][g][1]}"
            pct = lambda a: 100 * r[a][g][0] / r[a][g][1] if r[a][g][1] else 0
            L.append(f"| {v} | " + " | ".join(cell(a) for a in arms)
                     + f" | {pct('AI+규칙') - pct('AI 단독'):+.1f}%p | {pct('AI+규칙') - pct('AI+일반'):+.1f}%p |")
        c = res["criteria"][g]
        L += ["", f"- 향상 중앙값 {c['median_pp']}%p, 향상 계획 {c['n_improved']}/5, AI+일반 초과 {c['n_beat_generic']}/5"
                  f" → 주 기준 {'충족' if c['primary_met'] else '미충족'}, 필수 조건 {'충족' if c['mandatory_met'] else '미충족'}", ""]
    L += ["## 계획별 상세", ""]
    for v, p in res["plans"].items():
        L += [f"### {v}", f"- AI 테스트 결함별 결과: {dict(p['ai_outcome'])} — AI False PASS: {', '.join(p['ai_false_pass']) or '없음'}",
              f"- 추가로 잃은 탐지: 규칙 {p['lost']['rules'] or '없음'} / 일반 {p['lost']['generic'] or '없음'}",
              f"- clean 과반 FAIL 테스트(새 오탐): {p['clean_majority_fail']}",
              f"- McNemar(보조): {p['mcnemar']}", f"- 실행 시간(초): {p['duration_s']} · LLM 비용 0원(새 호출 없음)",
              f"- 규칙만 잡은 것: {sorted(set(p['detected']['AI+규칙']) - set(p['detected']['AI 단독']))}",
              f"- 일반만 잡은 것: {sorted(set(p['detected']['AI+일반']) - set(p['detected']['AI 단독(일반 run)']))}", ""]
    return "\n".join(L)
