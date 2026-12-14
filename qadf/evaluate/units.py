"""평가 단위별 지표 분리 (GPT 검토 Phase 1).

서로 다른 단위의 분자·분모를 섞지 않도록 단위마다 혼동행렬과 지표를 따로 낸다.
분모가 0 이면 None(보고서에서 N/A). 0% 로 바꾸지 않는다.

단위
- repeat_requirement : (변형, 요구사항, 반복)          — systematic.py 의 혼동행렬과 같은 정의
- fault_requirement  : (변형, 요구사항) 반복을 묶음     — 반복 전부 FAIL=TP, 전부 PASS=FN(체계적), 섞이면 MIXED
- test_case          : (변형, 테스트) 반복 과반 판정    — 결함 요구사항에 연결된 테스트=Positive, clean=Negative
- fault              : 결함 1개                         — 어느 반복에서든 관련 요구사항 FAIL = 탐지(엄격)
- trial              : (결함, 반복)                     — metrics.py Recall 과 같은 정의(반복은 독립 표본 아님)

실행 상태(exec_status) — 결과 파일은 바꾸지 않고 평가 시점에 파생
- PASS / FAIL
- BLOCKED          : 전제조건 실패
- EXECUTION_ERROR  : BLOCKED 중 사유가 '실행 오류:' 로 시작(도구 예외) — 과거 결과는 BLOCKED 로 저장돼 있음
- NOT_EXECUTED     : NOT_RUN
- INCONCLUSIVE     : 판정 근거 없음(Assertion 없음·judge 미사용)
Positive 케이스의 평가 결과(outcome)
- TP / FALSE_PASS(실행됐고 PASS) / NO_VERDICT(실행 안 됨·BLOCKED 등 — False PASS 아님) / NOT_COVERED(연결 테스트 없음)
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict

EXECUTED = ("PASS", "FAIL")


def _r(k, n):
    return round(k / n, 6) if n else None


def exec_status(row: dict) -> str:
    s = row["status"]
    if s == "BLOCKED" and str(row.get("reason", "")).startswith("실행 오류"):
        return "EXECUTION_ERROR"
    if s == "NOT_RUN":
        return "NOT_EXECUTED"
    return s


def _beta_cdf_binom(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def cp_upper(k: int, n: int, alpha: float) -> float | None:
    """P(X<=k | p) = alpha 인 p. 단측 (1-alpha) 상한."""
    if n == 0:
        return None
    if k >= n:
        return 1.0
    lo, hi = k / n, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if _beta_cdf_binom(k, n, mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def cp_lower(k: int, n: int, alpha: float) -> float | None:
    """P(X>=k | p) = alpha 인 p. 단측 (1-alpha) 하한."""
    if n == 0:
        return None
    if k == 0:
        return 0.0
    lo, hi = 0.0, k / n
    for _ in range(80):
        mid = (lo + hi) / 2
        if 1 - _beta_cdf_binom(k - 1, n, mid) < alpha:
            lo = mid
        else:
            hi = mid
    return lo


def clopper_pearson(k: int, n: int, conf: float = 0.95) -> tuple[float | None, float | None]:
    """양측 Clopper-Pearson (exact) 구간."""
    if n == 0:
        return None, None
    a = (1 - conf) / 2
    lo, hi = cp_lower(k, n, a), cp_upper(k, n, a)
    return round(lo, 4), round(hi, 4)


def binary_metrics(tp: int, fn: int, tn: int, fp: int) -> dict:
    return {
        "TP": tp, "FN": fn, "TN": tn, "FP": fp,
        "precision": _r(tp, tp + fp), "precision_frac": f"{tp}/{tp + fp}",
        "recall": _r(tp, tp + fn), "recall_frac": f"{tp}/{tp + fn}",
        "FNR": _r(fn, tp + fn), "FNR_frac": f"{fn}/{tp + fn}",
        "FPR": _r(fp, fp + tn), "FPR_frac": f"{fp}/{fp + tn}",
        "false_pass_rate_FOR": _r(fn, fn + tn), "FOR_frac": f"{fn}/{fn + tn}",
    }


def _family(f: dict) -> str:
    if f.get("defect_family_id"):
        return f["defect_family_id"]
    if f.get("source") == "mutation":
        return f"LOC:{f.get('func')}:{f.get('line')}"
    return f"HAND:{f['id']}"


def evaluate_units(rows: list[dict], faults: dict, clean_bad: set[str]) -> dict:
    variants = sorted({r["variant"] for r in rows})
    repeats = sorted({r["repeat"] for r in rows})
    fault_vars = [v for v in variants if v != "clean" and v in faults]

    # ---- 실행 상태 분포 ----
    st = Counter(exec_status(r) for r in rows)
    n_rows = len(rows)
    execution = {
        "unit": "테스트 실행 1회 (변형×반복×테스트)", "n": n_rows, "counts": dict(st),
        "evaluable_rate": _r(st["PASS"] + st["FAIL"], n_rows),
        "blocked_rate": _r(st["BLOCKED"], n_rows),
        "execution_error_rate": _r(st["EXECUTION_ERROR"], n_rows),
        "not_executed_rate": _r(st["NOT_EXECUTED"], n_rows),
        "inconclusive_rate": _r(st["INCONCLUSIVE"], n_rows),
    }

    # ---- (변형, 요구사항, 반복) 판정 ----
    acc = defaultdict(lambda: {"tests": set(), "fail": False, "exec": 0})
    for r in rows:
        for q in r["requirement_ids"]:
            a = acc[(r["variant"], r["repeat"], q)]
            a["tests"].add(r["test_id"])
            if r["status"] in EXECUTED:
                a["exec"] += 1
            if r["status"] == "FAIL" and not (r["variant"] != "clean" and r["test_id"] in clean_bad):
                a["fail"] = True

    def verdict(v, k, q):
        a = acc.get((v, k, q))
        if not a:
            return "NOT_COVERED"
        if a["fail"]:
            return "FAIL"
        return "PASS" if a["exec"] else "NO_VERDICT"

    all_reqs = sorted({q for r in rows for q in r["requirement_ids"]})
    pos = defaultdict(list)  # (fault, req) -> [verdict per repeat]
    neg = defaultdict(list)  # req -> [verdict per repeat] on clean
    for v in fault_vars:
        for q in faults[v]["requirement_ids"]:
            for k in repeats:
                pos[(v, q)].append(verdict(v, k, q))
    if "clean" in variants:
        for q in all_reqs:
            for k in repeats:
                vv = verdict("clean", k, q)
                if vv != "NOT_COVERED":
                    neg[q].append(vv)

    outcome = Counter()
    for vs in pos.values():
        for x in vs:
            outcome[{"FAIL": "TP", "PASS": "FALSE_PASS", "NO_VERDICT": "NO_VERDICT", "NOT_COVERED": "NOT_COVERED"}[x]] += 1
    tn = sum(x == "PASS" for vs in neg.values() for x in vs)
    fp = sum(x == "FAIL" for vs in neg.values() for x in vs)
    rr = binary_metrics(outcome["TP"], outcome["FALSE_PASS"], tn, fp) | {
        "unit": "(변형, 요구사항, 반복)", "positive_outcomes": dict(outcome),
        "note": "NO_VERDICT·NOT_COVERED 는 혼동행렬 밖(False PASS 아님, 미탐). 반복은 독립 표본 아님"}

    # ---- (결함, 요구사항) 쌍 ----
    pair = Counter()
    for vs in pos.values():
        ex = [x for x in vs if x in EXECUTED]
        if not ex:
            pair["NOT_COVERED" if all(x == "NOT_COVERED" for x in vs) else "NO_VERDICT"] += 1
        elif all(x == "FAIL" for x in ex):
            pair["TP"] += 1
        elif all(x == "PASS" for x in ex):
            pair["FN_systematic"] += 1
        else:
            pair["MIXED"] += 1
    ntn = sum(1 for vs in neg.values() if vs and all(x == "PASS" for x in vs if x in EXECUTED) and any(x in EXECUTED for x in vs))
    nfp = sum(1 for vs in neg.values() if any(x == "FAIL" for x in vs))
    fr = binary_metrics(pair["TP"], pair["FN_systematic"], ntn, nfp) | {
        "unit": "(결함, 요구사항) 쌍 — 반복 묶음", "counts": dict(pair),
        "note": "MIXED(반복마다 다름)·NO_VERDICT 는 혼동행렬 밖. Negative 쌍 = clean 의 요구사항"}

    # ---- 테스트케이스 단위 (변형, 테스트) 과반 ----
    by_vt = defaultdict(list)
    treqs = {}
    for r in rows:
        by_vt[(r["variant"], r["test_id"])].append(r["status"])
        treqs[r["test_id"]] = r["requirement_ids"]
    t_tp = t_fn = t_tn = t_fp = t_nv = 0
    for (v, t), sts in by_vt.items():
        c = Counter(sts)
        maj = c.most_common(1)[0][0]
        if v == "clean":
            if maj == "PASS":
                t_tn += 1
            elif maj == "FAIL":
                t_fp += 1
            continue
        f = faults.get(v)
        if not f or not set(treqs[t]) & set(f["requirement_ids"]) or t in clean_bad:
            continue
        if maj == "FAIL":
            t_tp += 1
        elif maj == "PASS":
            t_fn += 1
        else:
            t_nv += 1
    tc = binary_metrics(t_tp, t_fn, t_tn, t_fp) | {
        "unit": "(변형, 테스트) — 반복 과반 판정", "no_verdict": t_nv,
        "note": "Positive = 결함 요구사항에 연결된 테스트. 한 결함을 여러 테스트가 보면 여러 번 셈 → 결함 탐지율과 다름. "
                "FN 은 '이 테스트가 이 결함을 못 봄'이지 결함 미탐이 아님"}

    # ---- 결함 단위 ----
    per_fault = {}
    for v in fault_vars:
        vs_all = [x for q in faults[v]["requirement_ids"] for x in pos[(v, q)]]
        if any(x == "FAIL" for x in vs_all):
            o = "DETECTED"
        elif any(x == "PASS" for x in vs_all):
            o = "MISSED_FALSE_PASS"
        elif all(x == "NOT_COVERED" for x in vs_all):
            o = "MISSED_NOT_COVERED"
        else:
            o = "MISSED_NO_VERDICT"
        per_fault[v] = o
    fo = Counter(per_fault.values())
    nf = len(per_fault)
    det = fo["DETECTED"]
    miss = nf - det
    fams = defaultdict(list)
    for v in per_fault:
        fams[_family(faults[v])].append(v)
    fam_missed = sum(1 for vs in fams.values() if all(per_fault[x] != "DETECTED" for x in vs))
    fam_partial = sum(1 for vs in fams.values()
                      if any(per_fault[x] == "DETECTED" for x in vs) and any(per_fault[x] != "DETECTED" for x in vs))
    fault_unit = {
        "unit": "결함 (어느 반복에서든 관련 요구사항 FAIL = 탐지)",
        "n": nf, "detected": det, "missed": miss, "outcomes": dict(fo),
        "detection_rate": _r(det, nf), "detection_frac": f"{det}/{nf}",
        "detection_cp95_two_sided": clopper_pearson(det, nf),
        "FNR": _r(miss, nf), "FNR_frac": f"{miss}/{nf}",
        "miss_upper95_one_sided": None if nf == 0 else round(cp_upper(miss, nf, 0.05), 4),
        "FPR": None, "false_pass_rate_FOR": None,
        "note": "결함 단위엔 Negative(결함 없는 표본)가 없어 FPR·FOR 은 N/A. "
                "신뢰구간은 결함이 독립·대표 표본이라는 가정의 참고값(같은 코드 위치 변형은 독립 아님)",
        "per_fault": per_fault,
    }

    # ---- 반복(시행) 단위 ----
    trials = [(v, k) for v in fault_vars for k in repeats]
    tdet = sum(1 for v, k in trials if any(verdict(v, k, q) == "FAIL" for q in faults[v]["requirement_ids"]))
    trial_unit = {"unit": "(결함, 반복)", "n": len(trials), "detected": tdet, "rate": _r(tdet, len(trials)),
                  "frac": f"{tdet}/{len(trials)}",
                  "note": "반복은 독립 표본이 아님 — 신뢰구간을 내지 않는다(결함 단위 구간 사용)"}

    # ---- 표본 수(독립성) ----
    used = [faults[v] for v in fault_vars]
    samples = {
        "faults": nf,
        "unique_code_locations": len({(f.get("func"), f.get("line")) for f in used if f.get("source") == "mutation"})
                                 + sum(1 for f in used if f.get("source") != "mutation"),
        "defect_families": len(fams),
        "families_all_missed": fam_missed, "families_partially_missed": fam_partial,
        "requirements": len({q for f in used for q in f["requirement_ids"]}),
        "repeats": len(repeats),
        "note": "결함군(=코드 위치) 수도 통계적 독립 표본 수로 자동 간주하지 않는다",
    }
    # 그룹별 결함 단위 탐지 (분자·분모 모두 결함 수 — 반복 시행 수와 섞지 않는다)
    by_group = {}
    for key in ("area", "op", "type", "severity", "split"):
        g = defaultdict(lambda: [0, 0])
        for v, o in per_fault.items():
            val = faults[v].get(key) or "-"
            g[val][1] += 1
            g[val][0] += o == "DETECTED"
        by_group[key] = {k: {"detected": d, "faults": n, "frac": f"{d}/{n}", "rate": _r(d, n),
                             "cp95_two_sided": clopper_pearson(d, n)} for k, (d, n) in sorted(g.items())}
    fault_unit["by_group"] = by_group

    return {"execution": execution, "repeat_requirement": rr, "fault_requirement": fr, "test_case": tc,
            "fault": fault_unit, "trial": trial_unit, "samples": samples}
