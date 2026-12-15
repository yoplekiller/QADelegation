"""반복 유형 A/B 비교 + 적정 반복 횟수 추천 (GPT 검토 Phase 4-1, 4-3).

결함별 반복(또는 seed)마다 '엄격 탐지(관련 요구사항 테스트 FAIL)' 여부를 모아
- 항상 탐지 / 항상 미탐 / 반복에 따라 다름(간헐) 으로 나눈다
- A(고정 데이터)와 B(데이터 변경)에서 결과가 다른 결함 = 데이터 의존 결함
적정 반복 횟수: 결함별 관측 탐지 확률 p(0<p<1)에서 '한 번 이상 탐지' 확률 95% 에 필요한 n = ceil(log 0.05 / log(1-p)).
p=1 이면 1회, p=0 이면 반복으로 해결 안 됨(테스트 설계 문제). 관측 p 는 표본이 작아 참고값이다.
"""

from __future__ import annotations

import math
from collections import defaultdict

from .units import evaluate_units  # noqa: F401  (같은 판정 정의 사용 표시)


def per_fault_repeat_detection(rows: list[dict], faults: dict, clean_bad: set[str],
                               signal: bool = False) -> dict[str, list[bool]]:
    """엄격(기본): 결함 요구사항에 연결된 테스트가 FAIL.
    signal=True: 요구사항과 무관하게, 같은 반복(같은 데이터 seed)의 clean 에서 FAIL 이 아니던 테스트가 FAIL."""
    clean_fail = {(r["repeat"], r["test_id"]) for r in rows if r["variant"] == "clean" and r["status"] == "FAIL"}
    det = defaultdict(dict)
    for r in rows:
        v = r["variant"]
        f = faults.get(v)
        if not f or v == "clean":
            continue
        d = det[v]
        if signal:
            hit = r["status"] == "FAIL" and (r["repeat"], r["test_id"]) not in clean_fail
        else:
            hit = r["status"] == "FAIL" and r["test_id"] not in clean_bad and bool(set(r["requirement_ids"]) & set(f["requirement_ids"]))
        d[r["repeat"]] = d.get(r["repeat"], False) or hit
    return {v: [d[k] for k in sorted(d)] for v, d in det.items()}


def classify(det: dict[str, list[bool]]) -> dict[str, str]:
    return {f: ("ALWAYS" if all(x) else "NEVER" if not any(x) else "SOMETIMES") for f, x in det.items()}


def needed_repeats(p: float, target: float = 0.95) -> int | None:
    if p <= 0:
        return None
    if p >= 1:
        return 1
    return math.ceil(math.log(1 - target) / math.log(1 - p))


def compare_ab(det_a: dict, det_b: dict) -> dict:
    ca, cb = classify(det_a), classify(det_b)
    common = sorted(set(ca) & set(cb))
    changed = {f: {"A": ca[f], "B": cb[f], "A_hits": f"{sum(det_a[f])}/{len(det_a[f])}", "B_hits": f"{sum(det_b[f])}/{len(det_b[f])}"}
               for f in common if ca[f] != cb[f]}
    counts = {k: {"A": sum(ca[f] == k for f in common), "B": sum(cb[f] == k for f in common)}
              for k in ("ALWAYS", "SOMETIMES", "NEVER")}
    rec = {}
    for f in common:
        # A·B 분류가 다르면 데이터 의존 결함: 고정 데이터 반복(A)은 도움이 안 되므로 B 만으로 계산
        basis = "B" if f in changed else "A+B"
        hits = det_b[f] if f in changed else det_a[f] + det_b[f]
        p = sum(hits) / len(hits)
        rec[f] = {"p_obs": round(p, 3), "n_obs": len(hits), "n_for_95": needed_repeats(p), "basis": basis}
    som = [r for r in rec.values() if 0 < r["p_obs"] < 1]
    need_vary = sorted(f for f in changed if cb[f] != "NEVER" and ca[f] == "NEVER")
    return {
        "faults": len(common), "counts": counts, "data_dependent": changed,
        "intermittent_or_data_dependent": sorted(f for f in common if ca[f] == "SOMETIMES" or cb[f] == "SOMETIMES"),
        "repeat_recommendation": {
            "per_fault": {f: r for f, r in rec.items() if 0 < r["p_obs"] < 1},
            "needs_data_variation": need_vary,
            "max_n_for_95": max((r["n_for_95"] for r in som), default=1),
            "never_detected": sorted(f for f, r in rec.items() if r["p_obs"] == 0),
            "note": "p 는 A+B 실행을 합친 관측 비율(데이터 의존 결함은 B 만, 표본 작음). 항상 미탐 결함은 반복을 늘려도 잡히지 않는다 → 테스트 설계 보강 대상",
        },
    }


def render_ab(name: str, r: dict) -> str:
    c = r["counts"]
    L = [f"## 반복 유형 A(고정 데이터) vs B(데이터 변경) — {name}\n",
         f"결함 {r['faults']}개 (결함마다 반복별 {r.get('basis_label', '엄격')} 탐지 여부)\n",
         "| 분류 | A | B |\n|---|---|---|"]
    for k, nm in (("ALWAYS", "항상 탐지"), ("SOMETIMES", "반복에 따라 다름"), ("NEVER", "항상 미탐")):
        L.append(f"| {nm} | {c[k]['A']} | {c[k]['B']} |")
    L.append("\n**데이터를 바꾸자 결과가 달라진 결함**\n")
    if r["data_dependent"]:
        L.append("| 결함 | A | B |\n|---|---|---|")
        for f, x in r["data_dependent"].items():
            L.append(f"| {f} | {x['A']} ({x['A_hits']}) | {x['B']} ({x['B_hits']}) |")
    else:
        L.append("- 없음")
    rr = r["repeat_recommendation"]
    L.append(f"\n**적정 반복 횟수(참고)**: 간헐 결함 기준 95% 로 한 번 이상 잡으려면 최대 {rr['max_n_for_95']}회 · "
             f"항상 미탐 {len(rr['never_detected'])}개는 반복으로 해결 안 됨")
    for f, x in rr["per_fault"].items():
        L.append(f"- {f}: 관측 탐지 {x['p_obs']} ({x['n_obs']}회, {x.get('basis', 'A+B')} 기준) → {x['n_for_95']}회")
    if rr.get("needs_data_variation"):
        L.append(f"- **고정 데이터로는 반복해도 0회, 데이터를 바꿔야 잡힘**: {', '.join(rr['needs_data_variation'])}")
    L.append(f"\n> {rr['note']}")
    return "\n".join(L)
