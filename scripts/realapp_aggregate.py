"""STEP 4 집계: 실제 앱 AI 계획 실행 결과 → 지표 + 위임 재분류 (REALAPP_PREREG §5·§6, 결과 보기 전 고정 2026-12-20).

입력: 계획 1개 + run 폴더 여러 개(정상 반복 run, 결함 반복 run 등. variants/<v>/r<k>/results.json)
출력: runs/<out>/summary.json, summary.md

결함 세트(faults/<app>.json 의 set): real(비누설 실제 버그, 위임 근거) / leak·interp(따로 집계, 근거 제외) /
dev(연산자 변형, 도구 점검용, 근거 제외) / excluded(실행하지 않음).

탐지 정의: 결함 빌드 반복 k 에서, 정상 빌드에서 한 번도 FAIL 하지 않은 테스트 중 하나라도 FAIL → 그 반복은 탐지.
  (정상 빌드에서도 FAIL 하는 테스트의 FAIL 은 오탐이라 탐지로 세지 않는다.)
결함 ↔ 테스트 관련: 결함의 spec_ref 기획서 번호(예: EOLMA-02)와 테스트 요구사항 id 의 기획서 번호가 같으면 관련.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from qadf.evaluate.metrics import wilson  # noqa: E402

BOUNDS = {"low": 0.10, "medium": 0.05, "high": 0.02, "critical": 0.01}
KO = {"AI_DELEGATED": "AI 단독(AI Only)", "HYBRID": "하이브리드", "HUMAN_REQUIRED": "사람 필수",
      "INSUFFICIENT_EVIDENCE": "근거 부족"}
PROV_KO = {"AI_ONLY_CANDIDATE": "AI Only 후보", "HYBRID": "하이브리드", "HUMAN_REQUIRED": "사람 필수"}
MIN_PER_HUMAN_TC = 6   # 사람 TC 1건 수행 시간(분) — 추정(config delegation_v2.assumed_minutes P2). 실측 아님
DEFAULT_RATING = {"risk": "low", "impact": "medium", "recovery": "쉬움", "clarity": "명확", "observable": "가능"}


def required_n(bound: float) -> int:
    return math.ceil(math.log(0.05) / math.log(1 - bound))


def spec_no(s: str) -> str | None:
    m = re.search(r"([A-Z]+)-(\d{2})", s)
    return f"{m.group(1)}-{m.group(2)}" if m else None


def load_ratings(app: str) -> tuple[dict, str]:
    p = ROOT / "realapp" / "requirements" / f"{app.lower()}_s2.json"
    if p.exists():
        return {r["id"]: r for r in json.loads(p.read_text(encoding="utf-8"))["ratings"]}, "S2 사용자 입력(임의 값)"
    return {}, "기본값(S2 미작성)"


def load_rows(run_dirs: list[Path]) -> list[dict]:
    rows = []
    for rd in run_dirs:
        for f in sorted((rd / "variants").glob("*/r*/results.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            for r in d["results"]:
                rows.append(r | {"variant": d["variant"], "repeat": d["repeat"], "run": rd.name,
                                 "elapsed_variant": d.get("elapsed_s")})
    return rows


def rate(k, n):
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None,
            "ci95": [None if lo is None else round(lo, 4), None if hi is None else round(hi, 4)]}


def aggregate(app: str, plan: dict, run_dirs: list[Path]) -> dict:
    faults = {f["id"]: f for f in json.loads((ROOT / "realapp" / "faults" / f"{app.lower()}.json")
                                              .read_text(encoding="utf-8"))["faults"]}
    dev_p = ROOT / "realapp" / "faults" / f"{app.lower()}_dev.json"
    if dev_p.exists():
        faults |= {f["id"]: f for f in json.loads(dev_p.read_text(encoding="utf-8"))["faults"]}
    reqs = json.loads((ROOT / "realapp" / "requirements" / f"{app.lower()}.json").read_text(encoding="utf-8"))["requirements"]
    req_ids = [r["id"] for r in reqs]
    ratings, rating_src = load_ratings(app)
    rt = lambda q: ratings.get(q, DEFAULT_RATING)  # noqa: E731
    tests = {t["id"]: t for t in plan["tests"]}
    rows = [r for r in load_rows(run_dirs) if r["test_id"] in tests]

    clean = [r for r in rows if r["variant"] == "clean"]
    by_test_clean = defaultdict(list)
    for r in clean:
        by_test_clean[r["test_id"]].append(r)
    clean_fail = {t for t, rs in by_test_clean.items() if any(r["status"] == "FAIL" for r in rs)}
    clean_blocked = {t for t, rs in by_test_clean.items() if any(r["status"] == "BLOCKED" for r in rs)}
    n_clean_rep = len({(r["run"], r["repeat"]) for r in clean})

    # --- 실행 상태(별도 칸) ---
    status_clean = Counter(r["status"] for r in clean)
    status_all = Counter((r["variant"] == "clean" and "clean" or "fault", r["status"]) for r in rows)

    # --- 정상 오탐률: 정상 빌드 실행(BLOCKED·INCONCLUSIVE 제외) 중 FAIL ---
    judged = [r for r in clean if r["status"] in ("PASS", "FAIL")]
    fpr_runs = rate(sum(r["status"] == "FAIL" for r in judged), len(judged))
    fpr_tests = rate(len(clean_fail), len([t for t in by_test_clean if any(r["status"] in ("PASS", "FAIL")
                                                                         for r in by_test_clean[t])]))

    # --- 판정 일관성: (테스트, 빌드)별 반복 결과가 모두 같은 비율 (반복 2회 이상인 칸만) ---
    cells = defaultdict(list)
    for r in rows:
        cells[(r["test_id"], r["variant"], r["run"])].append(r["status"])
    multi = {k: v for k, v in cells.items() if len(v) >= 2}
    consistent = sum(len(set(v)) == 1 for v in multi.values())
    flaky_cells = sorted([f"{k[0]}@{k[1]}: {dict(Counter(v))}" for k, v in multi.items() if len(set(v)) > 1])

    # --- 결함별 탐지 ---
    per_fault = {}
    for fid in sorted({r["variant"] for r in rows if r["variant"] != "clean"}):
        f = faults.get(fid, {"set": "?"})
        reps = defaultdict(list)
        for r in rows:
            if r["variant"] == fid:
                reps[(r["run"], r["repeat"])].append(r)
        det = []
        detectors = Counter()
        for k, rs in sorted(reps.items()):
            hit = [r["test_id"] for r in rs if r["status"] == "FAIL" and r["test_id"] not in clean_fail]
            det.append(bool(hit))
            detectors.update(hit)
        per_fault[fid] = {"set": f.get("set"), "spec": spec_no(f.get("spec_ref", "")), "repeats": len(det),
                          "detected_repeats": sum(det),
                          "pattern": ("항상 탐지" if all(det) else "항상 미탐" if not any(det) else "반복마다 다름"),
                          "detected_by": dict(detectors.most_common())}

    def set_rate(s, unit="fault"):
        fs = [v for v in per_fault.values() if v["set"] == s]
        if unit == "fault":   # 결함 단위: 반복 과반 탐지면 탐지
            return rate(sum(v["detected_repeats"] * 2 > v["repeats"] for v in fs), len(fs))
        return rate(sum(v["detected_repeats"] for v in fs), sum(v["repeats"] for v in fs))

    detection = {s: {"결함 단위(과반 탐지)": set_rate(s), "시행 단위(결함×반복)": set_rate(s, "trial")}
                 for s in ("real", "leak", "interp", "dev") if any(v["set"] == s for v in per_fault.values())}

    # --- 요구사항 커버리지 ---
    planned = {q for t in tests.values() for q in t["requirement_ids"]} & set(req_ids)
    executed = {q for t, rs in by_test_clean.items() if any(r["status"] in ("PASS", "FAIL") for r in rs)
                for q in tests[t]["requirement_ids"]} & set(req_ids)
    skipped = plan.get("skipped", [])
    skip_ids = {s.get("requirement_id") for s in skipped}
    coverage = {"계획": rate(len(planned), len(req_ids)), "정상 빌드에서 판정까지 실행": rate(len(executed), len(req_ids)),
                "AI가 건너뜀(사람 몫)": len(skip_ids & set(req_ids) - planned),
                "건너뜀 사유": dict(Counter((s.get("reason") or "").split(":")[0] for s in skipped)),
                "계획에 없는 id": sorted({q for t in tests.values() for q in t["requirement_ids"]} - set(req_ids))[:20]}

    # --- 위임 분류: 잠정(§5.1, 측정 전 정보만) → 재분류(§5.2) ---
    real_by_spec = defaultdict(list)
    for fid, v in per_fault.items():
        if v["set"] == "real":
            real_by_spec[v["spec"]].append(fid)
    classes = []
    for tid, t in tests.items():
        qs = [q for q in t["requirement_ids"] if q in set(req_ids)] or t["requirement_ids"]
        rs = [rt(q) for q in qs]
        tier = max((r["risk"] for r in rs), key=list(BOUNDS).index, default="low")
        unclear = any(r["clarity"] != "명확" for r in rs)
        unobs = any(r["observable"] != "가능" for r in rs)
        n_assert = sum(s["action"] == "assert" for s in t["steps"])
        has_judge = any(s["action"] == "judge" for s in t["steps"])
        if tier == "critical" or unclear or unobs:
            prov = "HUMAN_REQUIRED"
        elif has_judge or tier == "high":
            prov = "HYBRID"
        else:
            prov = "AI_ONLY_CANDIDATE"

        specs = {spec_no(q) for q in qs}
        rel = sorted(f for s in specs for f in real_by_spec.get(s, []))
        missed = [f for f in rel if per_fault[f]["detected_repeats"] < per_fault[f]["repeats"]]
        need = required_n(BOUNDS[tier])
        upper = 1.0 if (missed or not rel) else round(1 - 0.05 ** (1 / len(rel)), 4)
        sts = [r["status"] for r in by_test_clean.get(tid, [])]
        why = []
        if tier == "critical" or unclear or unobs or n_assert == 0:
            typ = "HUMAN_REQUIRED"
            why = [w for c, w in [(tier == "critical", "위험등급 critical"), (unclear, "기대 결과 불명확"),
                                  (unobs, "웹에서 관측 불가(실기기)"), (n_assert == 0, "코드 판정 기준(assert) 없음")] if c]
        elif tid in clean_fail or any(r.get("evidence_agrees") is False for r in rows if r["test_id"] == tid):
            typ = "HUMAN_REQUIRED"
            why = ["정상 빌드에서 FAIL(오탐)" if tid in clean_fail else "증빙 재계산 불일치"]
        elif not sts or tid in clean_blocked or "INCONCLUSIVE" in sts:
            typ = "INSUFFICIENT_EVIDENCE"
            why = ["정상 빌드에서 실행 불가(BLOCKED)" if tid in clean_blocked or not sts else "판정 없음(INCONCLUSIVE)"]
        elif len(set(sts)) > 1:
            typ = "INSUFFICIENT_EVIDENCE"
            why = [f"정상 빌드 반복 결과가 갈림 {dict(Counter(sts))}"]
        elif not rel:
            typ = "INSUFFICIENT_EVIDENCE"
            why = ["관련 기획서에 측정된 실제 결함 0개(표본 0)"]
        elif missed:
            typ = "HYBRID"
            why = [f"관련 실제 결함 미탐 {missed} — 이 TC 는 사람이 직접 확인"]
        elif len(rel) < need:
            typ = "HYBRID"
            why = [f"관련 실제 결함 {len(rel)}개 < 필요 {need}개({tier}, 미탐 상한 {BOUNDS[tier]:.0%}) — 미탐 상한 {upper}"]
        else:
            typ = "AI_DELEGATED"
            why = [f"관련 실제 결함 {len(rel)}개 전부 탐지, 미탐 상한 {upper} ≤ {BOUNDS[tier]}"]
        classes.append({"test_id": tid, "title": t.get("title", ""), "requirement_ids": t["requirement_ids"],
                        "tier": tier, "provisional": prov, "ai_hint": t.get("delegation_hint"),
                        "final": typ, "why": why, "clean_status": dict(Counter(sts)), "related_real": rel,
                        "missed_related": missed, "needed_faults": need})

    n = len(classes)
    prov_ratio = {PROV_KO[k]: rate(v, n) for k, v in Counter(c["provisional"] for c in classes).items()}
    final_ratio = {KO[k]: rate(v, n) for k, v in Counter(c["final"] for c in classes).items()}
    hint_agree = [c for c in classes if c["ai_hint"]]
    hint_map = {"AI_ONLY": "AI_ONLY_CANDIDATE", "HYBRID": "HYBRID", "HUMAN_REQUIRED": "HUMAN_REQUIRED"}
    changed = Counter((PROV_KO[c["provisional"]], KO[c["final"]]) for c in classes)

    # --- 사람 개입(운영, §6.3) ---
    hybrid = sum(c["final"] == "HYBRID" for c in classes)
    human = sum(c["final"] in ("HUMAN_REQUIRED", "INSUFFICIENT_EVIDENCE") for c in classes)
    anomalies = len(clean_fail)
    skip_human = coverage["AI가 건너뜀(사람 몫)"]
    interventions = {"하이브리드 TC 확인": hybrid, "사람 필수·근거 부족 TC": human,
                     "정상 빌드 FAIL 판정(오탐인지 진짜 버그인지)": anomalies,
                     "AI가 건너뛴 요구사항": skip_human, "출시 판단": 1}
    total_iv = sum(interventions.values())

    meta = plan.get("meta", {})
    elapsed = {}
    for r in rows:
        elapsed[(r["run"], r["variant"], r["repeat"])] = r.get("elapsed_variant") or 0
    exec_s = round(sum(elapsed.values()), 1)

    return {
        "app": app, "plan_tag": meta.get("tag"), "model": meta.get("model"), "rating_source": rating_src,
        "sample": {"테스트 수": n, "요구사항 수": len(req_ids), "정상 빌드 반복": n_clean_rep,
                   "결함 빌드": {fid: v["repeats"] for fid, v in per_fault.items()}, "실행 행": len(rows)},
        "execution_status": {"정상 빌드": dict(status_clean),
                             "결함 빌드": {k[1]: v for k, v in status_all.items() if k[0] == "fault"}},
        "detection": detection, "per_fault": per_fault,
        "false_positive": {"실행 단위": fpr_runs, "테스트 단위(한 번이라도 FAIL)": fpr_tests,
                           "정상 빌드 FAIL 테스트": sorted(clean_fail)},
        "consistency": {**rate(consistent, len(multi)), "갈린 칸": flaky_cells[:30]},
        "coverage": coverage,
        "delegation": {"잠정(§5.1)": prov_ratio, "재분류(§5.2)": final_ratio,
                       "잠정→재분류": {f"{a} → {b}": v for (a, b), v in changed.items()},
                       "AI 힌트와 잠정 분류 일치": rate(sum(hint_map.get(c["ai_hint"]) == c["provisional"] for c in hint_agree),
                                                len(hint_agree)),
                       "tests": classes},
        "human": {"개입 횟수(운영)": interventions, "합계": total_iv,
                  "사람 TC 수행 시간(추정)": f"{(hybrid + human) * MIN_PER_HUMAN_TC}분 = TC {hybrid + human}개 × {MIN_PER_HUMAN_TC}분 (추정, 실측 아님)"},
        "ai_cost": {"모델": meta.get("model"), "토큰 in/out": [meta.get("tokens_in"), meta.get("tokens_out")],
                    "비용": "0원(Gemma 무료 등급)" if meta.get("provider") == "gemma" else "원장 참고",
                    "계획 생성 LLM 시간(초)": meta.get("llm_seconds"), "계획 생성 전체(초, STEP 2 포함)": meta.get("total_seconds"),
                    "브라우저 실행 합계(초)": exec_s},
    }


def render(d: dict) -> str:
    L = [f"# STEP 4 결과 — {d['app']} (계획 {d['plan_tag']}, {d['model']})", "",
         f"위험등급 출처: {d['rating_source']} → 위임 분류는 참고용(PREREG §9).", "",
         "## 표본", "", "```", json.dumps(d["sample"], ensure_ascii=False, indent=1), "```", "",
         "## 실행 상태 (BLOCKED·확인 없음은 PASS/FAIL 로 바꾸지 않음)", "", "```",
         json.dumps(d["execution_status"], ensure_ascii=False, indent=1), "```", "",
         "## 결함 탐지", "", "| 세트 | 결함 단위(과반) | 95% CI | 시행 단위 | 95% CI |", "|---|---|---|---|---|"]
    for s, v in d["detection"].items():
        a, b = v["결함 단위(과반 탐지)"], v["시행 단위(결함×반복)"]
        L.append(f"| {s} | {a['k']}/{a['n']} | {a['ci95']} | {b['k']}/{b['n']} | {b['ci95']} |")
    L += ["", "| 결함 | 세트 | 기획서 | 반복 | 탐지 | 양상 | 잡은 테스트 |", "|---|---|---|---|---|---|---|"]
    for fid, v in d["per_fault"].items():
        L.append(f"| {fid} | {v['set']} | {v['spec']} | {v['repeats']} | {v['detected_repeats']} | {v['pattern']} | "
                 f"{', '.join(list(v['detected_by'])[:5])} |")
    fp = d["false_positive"]
    L += ["", "## 정상 오탐", "", f"- 실행 단위: {fp['실행 단위']['k']}/{fp['실행 단위']['n']} (CI {fp['실행 단위']['ci95']})",
          f"- 테스트 단위: {fp['테스트 단위(한 번이라도 FAIL)']['k']}/{fp['테스트 단위(한 번이라도 FAIL)']['n']}",
          f"- 정상 빌드 FAIL 테스트: {', '.join(fp['정상 빌드 FAIL 테스트']) or '없음'}", "",
          "## 판정 일관성", "", f"- 반복 결과가 모두 같은 칸: {d['consistency']['k']}/{d['consistency']['n']}",
          *[f"  - {x}" for x in d["consistency"]["갈린 칸"]], "",
          "## 요구사항 커버리지", "", "```", json.dumps(d["coverage"], ensure_ascii=False, indent=1), "```", "",
          "## 위임 분류", ""]
    dl = d["delegation"]
    for k in ("잠정(§5.1)", "재분류(§5.2)"):
        L.append(f"- {k}: " + ", ".join(f"{a} {v['k']}/{v['n']}" for a, v in dl[k].items()))
    L.append("- 잠정→재분류: " + ", ".join(f"{a} {v}" for a, v in dl["잠정→재분류"].items()))
    h = dl["AI 힌트와 잠정 분류 일치"]
    L += [f"- Gemma 자기 힌트와 잠정 분류 일치: {h['k']}/{h['n']}", "",
          "| TC | 요구사항 | 잠정 | 재분류 | 이유 | 정상 빌드 |", "|---|---|---|---|---|---|"]
    for c in dl["tests"]:
        L.append(f"| {c['test_id']} | {', '.join(c['requirement_ids'][:3])} | {PROV_KO[c['provisional']]} | {KO[c['final']]} | "
                 f"{'; '.join(c['why'])} | {c['clean_status']} |")
    L += ["", "## 사람 개입 (운영)", "", "```", json.dumps(d["human"], ensure_ascii=False, indent=1), "```", "",
          "## AI 비용·시간", "", "```", json.dumps(d["ai_cost"], ensure_ascii=False, indent=1), "```", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("app")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    d = aggregate(a.app.upper(), plan, [ROOT / "runs" / r for r in a.runs])
    out = ROOT / "runs" / a.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "summary.md").write_text(render(d), encoding="utf-8")
    print(f"{out / 'summary.md'}")


if __name__ == "__main__":
    main()
