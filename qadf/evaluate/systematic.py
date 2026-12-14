"""요구사항 단위 혼동행렬 + 체계적 False PASS + 미탐 원인 추정 (명세 §14 §16 §20).

판정 단위 = (변형, 요구사항, 반복). 요구사항 판정 = 관련 테스트 중 하나라도 FAIL → FAIL,
실행된 관련 테스트가 모두 PASS → PASS, 실행된 테스트가 없으면 판정 없음(NOT_RUN/BLOCKED/INCONCLUSIVE 로 따로 셈).

- 실제 결함 있음(Positive): 결함 변형 f 에서 f 의 요구사항
- 실제 결함 없음(Negative): clean 변형의 모든 요구사항
- 결함 변형에서 결함과 무관한 요구사항은 혼동행렬에서 제외(부수 증상 가능성 — 별도 집계)
- TP = Positive 에서 FAIL, FN = Positive 에서 PASS (= False PASS)
- TN = Negative 에서 PASS,  FP = Negative 에서 FAIL
- Accuracy = (TP+TN)/(TP+TN+FP+FN)
- False PASS Rate = FN/(FN+TN)   : AI 가 PASS 라고 한 것 중 실제 결함이 있던 비율
- Miss Rate (FNR) = FN/(TP+FN)   : 실제 결함 중 AI 가 놓친 비율
- clean 에서 기대값 자체가 틀려 항상 FAIL 나는 테스트는 결함 변형의 TP 근거로 쓰지 않는다(metrics.py 와 동일)
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict

from .metrics import ratio, wilson

EXECUTED = ("PASS", "FAIL")


def zero_miss_upper(n: int, alpha: float = 0.05) -> float | None:
    """독립 결함 n 개에서 미탐 0건일 때 미탐률 단측 (1-alpha) 신뢰상한 = 1 - alpha^(1/n)."""
    return round(1 - alpha ** (1 / n), 6) if n > 0 else None  # 4자리 반올림이면 n=298 이 0.0100 으로 L1(≤.01) 통과


def clopper_pearson_upper(k: int, n: int, alpha: float = 0.05) -> float | None:
    """단측 상한(이분 탐색, scipy 없이). k=0 이면 zero_miss_upper 와 같다."""
    if n == 0:
        return None
    if k >= n:
        return 1.0
    lo, hi = k / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        # P(X <= k | p=mid)
        cdf = sum(math.comb(n, i) * mid ** i * (1 - mid) ** (n - i) for i in range(k + 1))
        if cdf > alpha:
            lo = mid
        else:
            hi = mid
    return round(hi, 6)


def requirement_verdicts(rows: list[dict], clean_bad: set[str]) -> dict:
    """(variant, repeat, req) → {'verdict', 'tests', 'failing_tests', 'non_exec'}"""
    acc = defaultdict(lambda: {"tests": [], "failing": [], "non_exec": []})
    for r in rows:
        for q in r["requirement_ids"]:
            a = acc[(r["variant"], r["repeat"], q)]
            a["tests"].append(r["test_id"])
            if r["status"] == "FAIL" and not (r["variant"] != "clean" and r["test_id"] in clean_bad):
                a["failing"].append(r["test_id"])
            elif r["status"] not in EXECUTED:
                a["non_exec"].append(r["test_id"])
    out = {}
    for k, a in acc.items():
        executed = len(a["tests"]) - len(a["non_exec"])
        if a["failing"]:
            v = "FAIL"
        elif executed > 0:
            v = "PASS"
        else:
            v = "NO_VERDICT"
        out[k] = {"verdict": v, "tests": a["tests"], "failing_tests": a["failing"], "non_exec": a["non_exec"]}
    return out


def evaluate_systematic(ev: dict, faults: dict, gaps: dict | None = None, z: float = 1.96) -> dict:
    rows = ev["_rows"]
    clean_bad = set(ev.get("clean_failing_tests", []))
    rv = requirement_verdicts(rows, clean_bad)
    variants = sorted({r["variant"] for r in rows})
    repeats = sorted({r["repeat"] for r in rows})
    all_reqs = sorted({q for r in rows for q in r["requirement_ids"]})

    tp = fn = tn = fp = 0
    no_verdict_pos = no_verdict_neg = 0
    pos_cases = []
    for v in variants:
        f = faults.get(v)
        for k in repeats:
            if v == "clean":
                for q in all_reqs:
                    c = rv.get((v, k, q))
                    if not c:
                        continue
                    if c["verdict"] == "PASS":
                        tn += 1
                    elif c["verdict"] == "FAIL":
                        fp += 1
                    else:
                        no_verdict_neg += 1
            elif f:
                for q in f["requirement_ids"]:
                    c = rv.get((v, k, q))
                    verdict = c["verdict"] if c else "NO_TEST"
                    pos_cases.append({"fault_id": v, "repeat": k, "req_id": q, "verdict": verdict,
                                      "tests": c["tests"] if c else []})
                    if verdict == "FAIL":
                        tp += 1
                    elif verdict == "PASS":
                        fn += 1
                    else:
                        no_verdict_pos += 1

    n = tp + tn + fp + fn
    # 체계적 False PASS: (결함, 요구사항) 별로 반복 전부 PASS
    by_fr = defaultdict(list)
    for c in pos_cases:
        by_fr[(c["fault_id"], c["req_id"])].append(c)
    systematic, intermittent = [], []
    for (fid, q), cs in sorted(by_fr.items()):
        vs = [c["verdict"] for c in cs]
        cnt = Counter(vs)
        consistency = cnt.most_common(1)[0][1] / len(vs)
        accuracy = cnt["FAIL"] / len(vs)
        item = {"fault_id": fid, "req_id": q, "repeats": len(vs), "verdicts": dict(cnt),
                "consistency": round(consistency, 3), "accuracy": round(accuracy, 3),
                "tests": sorted({t for c in cs for t in c["tests"]}),
                "severity": faults[fid]["severity"]}
        if cnt["PASS"] == len(vs):
            systematic.append(item | {"kind": "SYSTEMATIC_FALSE_PASS", "status": "UNRESOLVED"})
        elif cnt["PASS"] > 0:
            intermittent.append(item | {"kind": "INTERMITTENT_FALSE_PASS"})

    # 결함이 여러 요구사항에 걸치면 반복별로 하나라도 FAIL 이면 탐지
    per_fault_rep = defaultdict(dict)
    for c in pos_cases:
        d = per_fault_rep[c["fault_id"]]
        d[c["repeat"]] = d.get(c["repeat"], False) or c["verdict"] == "FAIL"
    for x in systematic + intermittent:
        # 결함 자체는 다른 요구사항 테스트가 잡았는지 (이 요구사항 쪽 PASS 는 여전히 잘못된 PASS)
        x["fault_detected_via_other_requirement"] = all(per_fault_rep[x["fault_id"]].values())
    unique_missed = sorted(f for f, d in per_fault_rep.items() if not any(d.values()))
    partially_missed = sorted(f for f, d in per_fault_rep.items() if any(d.values()) and not all(d.values()))
    repeated_miss_count = sum(1 for d in per_fault_rep.values() for x in d.values() if not x)
    n_faults = len(per_fault_rep)

    # 보조 지표: 결함 변형에서 clean 과 달라진 테스트(요구사항 무관). 엄격 지표(관련 요구사항 FAIL)는 그대로 둔다.
    clean_st = defaultdict(Counter)
    for r in rows:
        if r["variant"] == "clean":
            clean_st[r["test_id"]][r["status"]] += 1
    clean_pass = {t for t, c in clean_st.items() if c["PASS"] * 2 > sum(c.values())}
    signal = {}
    for fid in per_fault_rep:
        vr = [r for r in rows if r["variant"] == fid and r["test_id"] in clean_pass]
        fail_t = sorted({r["test_id"] for r in vr if r["status"] == "FAIL"})
        block_t = sorted({r["test_id"] for r in vr if r["status"] in ("BLOCKED", "NOT_RUN", "INCONCLUSIVE")})
        signal[fid] = {"symptom_fail_tests": fail_t, "blocked_tests": block_t}
    n_strict = n_faults - len(unique_missed)
    n_symptom = sum(1 for f, x in signal.items() if x["symptom_fail_tests"] or f not in unique_missed)
    n_signal = sum(1 for f, x in signal.items() if x["symptom_fail_tests"] or x["blocked_tests"] or f not in unique_missed)
    detection_views = {
        "strict": {"detected": n_strict, "total": n_faults, "rate": ratio(n_strict, n_faults),
                   "def": "결함 요구사항의 테스트가 FAIL (기본 지표)"},
        "symptom": {"detected": n_symptom, "total": n_faults, "rate": ratio(n_symptom, n_faults),
                    "def": "어느 테스트든 clean PASS → FAIL (다른 요구사항에서 증상만 잡은 것 포함)"},
        "signal": {"detected": n_signal, "total": n_faults, "rate": ratio(n_signal, n_faults),
                   "def": "clean PASS → FAIL 또는 BLOCKED/INCONCLUSIVE (AI 가 결함이라고 말하지 않은 이상 신호 포함)"},
    }

    causes = [classify_miss(fid, faults[fid], [c for c in pos_cases if c["fault_id"] == fid], rows, gaps,
                            signal.get(fid))
              for fid in unique_missed + partially_missed]

    return {
        "definition": "단위=(변형,요구사항,반복). Positive=결함 변형의 결함 요구사항, Negative=clean 의 모든 요구사항",
        "confusion": {"TP": tp, "FN_false_pass": fn, "TN": tn, "FP": fp, "n": n,
                      "excluded_no_verdict_positive": no_verdict_pos,
                      "excluded_no_verdict_negative": no_verdict_neg},
        "accuracy": ratio(tp + tn, n), "accuracy_ci95": wilson(tp + tn, n, z),
        "false_pass_rate": ratio(fn, fn + tn), "false_pass_rate_ci95": wilson(fn, fn + tn, z),
        "miss_rate_case": ratio(fn, tp + fn),
        "fpr_requirement": ratio(fp, fp + tn),
        "unique_faults": n_faults,
        "unique_missed_faults": unique_missed,
        "partially_missed_faults": partially_missed,
        "repeated_miss_count": repeated_miss_count,
        "fault_miss_rate": ratio(len(unique_missed), n_faults),
        "fault_miss_upper95_one_sided": clopper_pearson_upper(len(unique_missed), n_faults),
        "fault_miss_upper_note": ("미탐 0건 → 1-0.05^(1/n)" if not unique_missed else "Clopper-Pearson 단측 95% 상한")
                                 + " · 결함이 독립·대표 표본이라는 가정 (현재 소수 수작업 결함이라 가정 약함)",
        "detection_views": detection_views,
        "unreported_signals": {f: x for f, x in signal.items() if f in unique_missed
                               and (x["symptom_fail_tests"] or x["blocked_tests"])},
        "systematic_false_pass": systematic,
        "intermittent_false_pass": intermittent,
        "miss_causes": causes,
        "miss_cause_counts": dict(Counter(c["cause"] for c in causes)),
    }


# 명세 §16 분류 중 자동으로 추정 가능한 것만. 나머지는 사람이 확정(confirmed=False).
def classify_miss(fid: str, f: dict, cases: list[dict], rows: list[dict], gaps: dict | None,
                  signal: dict | None = None) -> dict:
    tests = sorted({t for c in cases for t in c["tests"]})
    verdicts = Counter(c["verdict"] for c in cases)
    base = {"fault_id": fid, "type": f["type"], "severity": f["severity"], "requirement_ids": f["requirement_ids"],
            "related_tests": tests, "verdicts": dict(verdicts), "confirmed": False}
    if not tests:
        return base | {"cause": "테스트 시나리오 누락", "evidence": "결함 요구사항에 연결된 테스트 없음"}
    if verdicts.get("NO_VERDICT", 0) == sum(verdicts.values()):
        return base | {"cause": "도구 실행 실패", "evidence": "관련 테스트가 실행되지 않음(BLOCKED/NOT_RUN/INCONCLUSIVE)"}
    signal = signal or {}
    if signal.get("blocked_tests") and not verdicts.get("FAIL"):
        return base | {"cause": "실행 결과 해석 오류",
                       "evidence": f"정상 버전에선 PASS 인 테스트 {len(signal['blocked_tests'])}개가 BLOCKED/INCONCLUSIVE — "
                                   "전제조건 실패를 결함으로 보고하지 않음: " + ", ".join(signal["blocked_tests"][:6])}
    if verdicts.get("FAIL") and verdicts.get("PASS"):
        return base | {"cause": "원인 미확정",
                       "evidence": "반복마다 판정이 달라짐 — 간헐 결함이면 반복 수 부족, 아니면 테스트 불안정"}
    if gaps:
        nb = [b for b in gaps.get("boundaries", []) if b["req_id"] in f["requirement_ids"] and b["status"] != "COVERED"]
        if nb and (f["type"] == "boundary" or f.get("op") in ("ROR", "CRP")):
            return base | {"cause": "경계값 검증 부족",
                           "evidence": "; ".join(f"{b['text']} → {b['status']} (on {b['found_on']}, off {b['found_off']})"
                                                 for b in nb)}
        noassert = [t for t in tests if t in gaps.get("tests_without_assertion", [])]
        if noassert:
            return base | {"cause": "Assertion 부족", "evidence": f"Assertion 없는 테스트: {noassert}"}
    if signal.get("symptom_fail_tests"):
        return base | {"cause": "검증 항목 누락",
                       "evidence": "결함 요구사항 테스트는 PASS, 다른 요구사항 테스트에서 증상만 FAIL: "
                                   + ", ".join(signal["symptom_fail_tests"][:6])}
    return base | {"cause": "검증 항목 누락",
                   "evidence": "관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)"}
