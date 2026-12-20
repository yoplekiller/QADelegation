"""앱 3개 × 계획 3개 집계(runs/agg_<app>_<tag>/summary.json) + 기존 QA 기준선(runs/baseline_<app>/baseline.json)
→ docs/REALAPP_RESULTS_TABLES.md (표만. 해석은 docs/REALAPP_RESULTS.md 에 사람이 읽게 씀)

사용: python scripts/realapp_report.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from qadf.evaluate.metrics import wilson  # noqa: E402

APPS = ["EOLMA", "OMIP", "MGMK"]
TAGS = ["g1", "g2", "g3"]


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def pct(k, n):
    return f"{k}/{n}" + (f" ({k / n:.0%})" if n else "")


def ci(k, n):
    lo, hi = wilson(k, n)
    return "-" if lo is None else f"[{lo:.0%}, {hi:.0%}]"


def main():
    L = ["# 실제 앱 6단계 프로세스 — 결과 표 (자동 생성)", "",
         "`python scripts/realapp_report.py` 로 다시 만든다. 수치 해석·한계는 `docs/REALAPP_RESULTS.md`.", "",
         "AI = Gemma `gemma-4-31b-it`(무료 등급, 0원). 계획 = 기획서+요구사항 목록+화면 사전으로 2회 생성(1차→정상 빌드 1회 실행→2차).",
         "정상 빌드 13회(10 + 결함 run 안의 3), 실제 결함 빌드 3회. 사람 시간은 **추정**(TC 1개 6분).", ""]

    # 1. 결함별 탐지 — 계획별 + 3개 합집합 + 기존 QA
    L += ["## 1. 결함별 탐지 (반복 3회 중 탐지 횟수)", "",
          "| 앱 | 결함 | 세트 | g1 | g2 | g3 | 계획 3개 중 하나라도 | 기존 QA(단위+e2e) |", "|---|---|---|---|---|---|---|---|"]
    tot = {"real": [0, 0, 0], "leak": [0, 0, 0], "interp": [0, 0, 0]}   # [AI 합집합 탐지, 기존 QA 탐지, 결함 수]
    per_plan = {"real": [], "leak": [], "interp": []}
    for app in APPS:
        aggs = {t: load(ROOT / "runs" / f"agg_{app.lower()}_{t}" / "summary.json") for t in TAGS}
        base = load(ROOT / "runs" / f"baseline_{app.lower()}" / "baseline.json") or {"variants": {}}
        fids = sorted({f for a in aggs.values() if a for f, v in a["per_fault"].items() if v["set"] in tot})
        for fid in fids:
            cells, union = [], False
            s = None
            for t in TAGS:
                v = aggs[t]["per_fault"].get(fid) if aggs[t] else None
                if v:
                    s = v["set"]
                    cells.append(f"{v['detected_repeats']}/{v['repeats']}")
                    union |= v["detected_repeats"] * 2 > v["repeats"]
                    per_plan[s].append(v["detected_repeats"] * 2 > v["repeats"])
                else:
                    cells.append("-")
            b = base["variants"].get(fid, {}).get("detected", {})
            bq = "탐지" if b.get("any") else ("미탐" if b else "-")
            if b.get("any"):
                bq += " (" + "·".join(k for k in ("unit", "e2e") if b.get(k)) + ")"
            tot[s][0] += union
            tot[s][1] += bool(b.get("any"))
            tot[s][2] += 1
            L.append(f"| {app} | {fid} | {s} | " + " | ".join(cells) + f" | {'탐지' if union else '미탐'} | {bq} |")
    L += ["", "세트: real = 실제 버그·비누설(위임 근거) / leak = 기획서에 정답이 드러난 실제 버그 / interp = 근거 해석이 필요한 실제 버그.", "",
          "| 세트 | 결함 수 | AI 계획 1개당 탐지(결함×계획) | 95% CI | AI 계획 3개 합집합 | 기존 QA |", "|---|---|---|---|---|---|"]
    for s, (u, b, n) in tot.items():
        k, m = sum(per_plan[s]), len(per_plan[s])
        L.append(f"| {s} | {n} | {pct(k, m)} | {ci(k, m)} | {pct(u, n)} | {pct(b, n)} |")
    L += ["", "기존 QA 주의: 앱의 기존 테스트에는 버그를 고친 **뒤** 추가한 회귀 테스트가 섞여 있어 출시 전 QA 보다 높게 나온다(과대).", ""]

    # 2. 계획별 지표
    L += ["## 2. 계획별 지표", "",
          "| 앱 | 계획 | 테스트 | 요구사항 커버리지(계획) | 판정까지 실행 | AI가 건너뜀 | 정상 BLOCKED(실행) | 정상 오탐(테스트) | 정상 오탐(실행) | 판정 일관성 |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for app in APPS:
        for t in TAGS:
            a = load(ROOT / "runs" / f"agg_{app.lower()}_{t}" / "summary.json")
            if not a:
                continue
            c, fp, st = a["coverage"], a["false_positive"], a["execution_status"]["정상 빌드"]
            nst = sum(st.values())
            L.append(f"| {app} | {t} | {a['sample']['테스트 수']} | {pct(c['계획']['k'], c['계획']['n'])} | "
                     f"{pct(c['정상 빌드에서 판정까지 실행']['k'], c['정상 빌드에서 판정까지 실행']['n'])} | {c['AI가 건너뜀(사람 몫)']} | "
                     f"{pct(st.get('BLOCKED', 0), nst)} | {pct(fp['테스트 단위(한 번이라도 FAIL)']['k'], fp['테스트 단위(한 번이라도 FAIL)']['n'])} | "
                     f"{pct(fp['실행 단위']['k'], fp['실행 단위']['n'])} | {pct(a['consistency']['k'], a['consistency']['n'])} |")
    L.append("")

    # 3. 위임 분류
    L += ["## 3. 위임 분류 (참고용 — 위험등급이 사용자 임의 값 또는 기본값)", "",
          "| 앱 | 계획 | 잠정: AI Only 후보 / 하이브리드 / 사람 필수 | 재분류: AI 단독 / 하이브리드 / 사람 필수 / 근거 부족 | Gemma 자기 힌트=잠정 일치 |",
          "|---|---|---|---|---|"]
    for app in APPS:
        for t in TAGS:
            a = load(ROOT / "runs" / f"agg_{app.lower()}_{t}" / "summary.json")
            if not a:
                continue
            p, f, h = a["delegation"]["잠정(§5.1)"], a["delegation"]["재분류(§5.2)"], a["delegation"]["AI 힌트와 잠정 분류 일치"]
            g = lambda d, k: d.get(k, {}).get("k", 0)  # noqa: E731
            L.append(f"| {app} | {t} | {g(p, 'AI Only 후보')} / {g(p, '하이브리드')} / {g(p, '사람 필수')} | "
                     f"{g(f, 'AI 단독(AI Only)')} / {g(f, '하이브리드')} / {g(f, '사람 필수')} / {g(f, '근거 부족')} | {pct(h['k'], h['n'])} |")
    L.append("")

    # 4. 사람·AI 비용
    L += ["## 4. 사람 개입·시간(추정)·AI 비용", "",
          "| 앱 | 계획 | 사람 개입(운영) | 사람 TC 시간(추정) | AI 토큰 in/out | AI 비용 | 계획 생성 LLM(초) | 브라우저 실행 합계(초) |",
          "|---|---|---|---|---|---|---|---|"]
    for app in APPS:
        for t in TAGS:
            a = load(ROOT / "runs" / f"agg_{app.lower()}_{t}" / "summary.json")
            if not a:
                continue
            h, c = a["human"], a["ai_cost"]
            L.append(f"| {app} | {t} | {h['합계']} | {h['사람 TC 수행 시간(추정)'].split(' =')[0]} | {c['토큰 in/out'][0]}/{c['토큰 in/out'][1]} | "
                     f"{c['비용']} | {c['계획 생성 LLM 시간(초)']} | {c['브라우저 실행 합계(초)']} |")
    L.append("")

    # 5. dev 변형(EOLMA)
    devs = {t: load(ROOT / "runs" / f"agg_eolma_{t}_dev" / "summary.json") for t in TAGS}
    if any(devs.values()):
        L += ["## 5. dev 변형 결함(EOLMA, 연산자 변형 33개, 도구 점검용 — 위임 근거 아님)", "",
              "| 계획 | 탐지 결함 | 95% CI |", "|---|---|---|"]
        for t, d in devs.items():
            if d and "dev" in d["detection"]:
                x = d["detection"]["dev"]["결함 단위(과반 탐지)"]
                L.append(f"| {t} | {pct(x['k'], x['n'])} | {ci(x['k'], x['n'])} |")
        L += ["", "참고: 같은 33개를 앱의 기존 단위 테스트는 33/33 잡는다(채택 조건이 '단위 테스트가 잡음'이라 정의상 100%).", ""]

    out = ROOT / "docs" / "REALAPP_RESULTS_TABLES.md"
    out.write_text("\n".join(L), encoding="utf-8", newline="\n")
    print(out)


if __name__ == "__main__":
    main()
