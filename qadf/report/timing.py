"""사람 테스트 시간 실측 양식 (A: 전체 수동 vs B: AI 전체 + 사람 핵심 TC·AI 결과 검토).

원칙
- 사람이 실제로 수행·기록한 값만 집계한다. 빈 칸은 N/A — 추정값으로 채우지 않는다.
- 두 방식의 범위(같은 TC 집합)·환경(같은 SUT 코드, 결함만 다른 빌드)을 같게 둔다.
- 학습 효과: 같은 빌드를 두 번 테스트하지 않도록 결함 조합이 다른 빌드 X·Y 를 쓴다(A→X, B→Y). 순서는 seed 로 정하고 기록한다.
  한 사람이 두 방식을 모두 하므로 학습 효과를 완전히 없앨 수는 없다 → 보고서에 한계로 적는다.
- 블라인드: 빌드에 어떤 결함이 있는지는 키 파일에만 있다. 테스트가 끝나기 전에는 열지 않는다.
"""

from __future__ import annotations

import csv
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path

from .. import ROOT
from ..runner import load_faults
from .tcs import describe_steps

TIME_COLS = ["결과(P/F/N-A/N-T)", "시작(HH:MM)", "종료(HH:MM)", "소요(분)", "발견 내용·메모"]
SESSION_COLS = ["세션", "방식", "빌드", "순서", "날짜", "테스트 준비 시간(분)", "사람 TC 수행 시간(분, 시트 합계 자동)",
                "AI 결과·증빙 검토 시간(분)", "AI 오판 확인·재검증 시간(분)", "자동화 유지보수 시간(분)", "메모"]
KEY = ".timing_key.json"


def _pool(seed: int) -> tuple[list[str], list[str]]:
    """결함 스위치로 켜는 holdout 수작업 결함(간헐 결함 제외)을 seed 로 섞어 두 빌드로 나눈다."""
    hs = sorted(f["id"] for f in load_faults("hand") if f.get("split") == "holdout" and not f.get("intermittent"))
    random.Random(seed).shuffle(hs)
    h = (len(hs) + 1) // 2
    return sorted(hs[:h]), sorted(hs[h:])


def _write_csv(p: Path, cols: list[str], rows: list[dict]):
    with p.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in cols})


def run_ai(plan: dict, faults: list[str], out: Path) -> dict:
    from ..agents.executor import Executor
    from ..runner import SutServer
    t0 = time.time()
    with SutServer(faults) as sut:
        ex = Executor(base_url=sut.url, evidence_dir=out / "ai_evidence", judge=None)
        try:
            res = ex.run_plan(json.loads(json.dumps(plan["tests"])))
        finally:
            ex.close()
    sec = round(time.time() - t0, 1)
    d = {"ai_run_seconds": sec, "results": [{"test_id": r["test_id"], "status": r["status"],
                                             "reason": r.get("reason", "")[:200]} for r in res]}
    (out / "ai_results_B.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return d


def make_sheets(plan_path: Path, report_dir: Path, out: Path, seed: int = 20261215, ai: bool = True) -> list[Path]:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    tests = {t["id"]: t for t in plan["tests"]}
    out.mkdir(parents=True, exist_ok=True)
    x, y = _pool(seed)
    order = ["A", "B"] if random.Random(seed + 1).random() < 0.5 else ["B", "A"]
    build_of = {"A": "X", "B": "Y"}
    (out / KEY).write_text(json.dumps({"X": x, "Y": y, "order": order, "seed": seed,
                                       "note": "블라인드 키 — 테스트를 모두 마치고 timing-report 전까지 열지 않는다"},
                                      ensure_ascii=False, indent=1), encoding="utf-8")
    files = []
    # A: 전체 TC 수동
    a_rows = []
    for tid, t in tests.items():
        pre, data, proc, exp = describe_steps(t)
        a_rows.append({"TC ID": tid, "REQ ID": " ".join(t["requirement_ids"]), "제목": t.get("title", ""),
                       "사전 조건": "\n".join(pre) or "-", "테스트 절차": "\n".join(f"{i}. {p}" for i, p in enumerate(proc, 1)),
                       "기대 결과": "\n".join(exp)})
    cols = ["TC ID", "REQ ID", "제목", "사전 조건", "테스트 절차", "기대 결과"] + TIME_COLS
    p = out / "A_전체수동_빌드X.csv"
    _write_csv(p, cols, a_rows)
    files.append(p)
    # B: 사람 선정 TC + AI 결과 검토
    with (report_dir / "human_tcs_v2.csv").open(encoding="utf-8-sig") as f:
        hum = list(csv.DictReader(f))
    hum = [h for h in hum if h["Test Case ID"] in tests]
    b_rows = [{"구분": "사람 TC", "TC ID": h["Test Case ID"], "REQ ID": h["Requirement ID"], "제목": h["테스트 제목"],
               "선정 사유": h["사람 검증 유형"], "사전 조건": h["사전 조건"], "테스트 절차": h["테스트 절차"],
               "기대 결과": h["기대 결과"], "세부 확인 항목": h["사람이 확인해야 하는 세부 항목"]} for h in hum]
    ai_d = run_ai(plan, y, out) if ai else None
    if ai_d:
        for r in ai_d["results"]:
            if r["status"] != "PASS":
                t = tests[r["test_id"]]
                b_rows.append({"구분": "AI 결과 검토", "TC ID": r["test_id"], "REQ ID": " ".join(t["requirement_ids"]),
                               "제목": t.get("title", ""), "선정 사유": f"AI {r['status']}",
                               "기대 결과": "AI 판정이 맞는지(실제 결함인지/AI 오판인지) 확인", "세부 확인 항목": r["reason"]})
    cols = ["구분", "TC ID", "REQ ID", "제목", "선정 사유", "사전 조건", "테스트 절차", "기대 결과", "세부 확인 항목"] + TIME_COLS
    p = out / "B_하이브리드_빌드Y.csv"
    _write_csv(p, cols, b_rows)
    files.append(p)
    sess = [{"세션": i + 1, "방식": m, "빌드": build_of[m], "순서": i + 1} for i, m in enumerate(order)]
    p = out / "세션기록.csv"
    _write_csv(p, SESSION_COLS, sess)
    files.append(p)
    n_ai_review = sum(1 for r in b_rows if r["구분"] == "AI 결과 검토")
    guide = f"""# 사람 테스트 시간 실측 안내

**두 방식 비교** — 같은 TC 집합({len(tests)}개, `{plan_path.name}`), 같은 SUT 코드, 결함만 다른 빌드.

| 세션 | 방식 | 빌드 | 할 일 |
|---|---|---|---|
""" + "\n".join(
        f"| {i + 1} | {m} | {build_of[m]} | " + (f"`A_전체수동_빌드X.csv` 의 TC {len(a_rows)}개를 모두 직접 수행" if m == "A" else
                                              f"`B_하이브리드_빌드Y.csv` 의 사람 TC {len(hum)}개 수행 + AI 결과 검토 {n_ai_review}건")
        + " |" for i, m in enumerate(order)) + f"""

순서는 seed({seed})로 정했다. **이 순서대로** 하고, 두 세션 사이에 하루 이상 두기를 권장(학습 효과 완화).

## 서버 켜기 (세션마다)
```
python -m qadf timing-serve --dir {out.as_posix()} --build X   # A 세션
python -m qadf timing-serve --dir {out.as_posix()} --build Y   # B 세션
```
주소: http://127.0.0.1:8765 (API) · http://127.0.0.1:8765/shop (화면) · 데이터 초기화: POST /api/test/reset
도구는 자유(Postman·curl·브라우저). **두 세션에 같은 도구**를 쓴다.

## 기록 규칙
- 시트의 `시작/종료/소요(분)` 은 실제로 잰 값만. 안 한 TC 는 결과 `N-T`, 시간 비움 — 추정으로 채우지 않는다.
- 결과 F 면 `발견 내용·메모` 에 무엇이 기대와 달랐는지 적는다.
- `세션기록.csv`: 테스트 준비(서버 켜기·계정·도구 세팅), AI 결과·증빙 검토, AI 오판 재검증, 자동화 유지보수(계획·스크립트 수정) 시간을 분 단위로.
- AI 실행 시간·API 비용은 자동 기록(B 빌드 AI 실행: {ai_d['ai_run_seconds'] if ai_d else 'N/A'}초, API 비용 0원 — 기존 계획 재사용).
- `{KEY}` (어떤 결함이 들어있는지) 는 **두 세션을 모두 끝낼 때까지 열지 않는다.** `faults.yaml`·`RESULTS.md` 의 holdout 결함 설명도 보지 않는다.

## 끝나면
```
python -m qadf timing-report --dir {out.as_posix()}
```
→ 실측 시간 합계, 방식별 결함 발견 결과, (두 방식 모두 기록이 있으면) 실제 수동 QA 절감률.

## 한계
- 한 사람이 두 방식을 모두 하므로 학습 효과·피로·순서 영향을 완전히 없앨 수 없다(빌드 분리·순서 무작위로 완화만).
- 빌드 X·Y 의 결함이 달라 두 방식의 결함 발견률을 직접 비교하는 데는 한계가 있다(시간 비교가 주 목적).
"""
    p = out / "안내.md"
    p.write_text(guide, encoding="utf-8")
    files.append(p)
    return files


def serve(out: Path, build: str, port: int = 8765):
    key = json.loads((out / KEY).read_text(encoding="utf-8"))
    env = os.environ.copy() | {"QADF_FAULTS": ",".join(key[build])}
    print(f"빌드 {build} 실행 중 → http://127.0.0.1:{port}  (Ctrl+C 로 종료)")
    subprocess.call([sys.executable, "-m", "uvicorn", "sut.app:app", "--port", str(port), "--log-level", "warning"],
                    cwd=ROOT, env=env)


def _num(v):
    try:
        return float(str(v).strip())
    except ValueError:
        return None


def _read(p: Path) -> list[dict]:
    with p.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def report(out: Path) -> dict:
    key = json.loads((out / KEY).read_text(encoding="utf-8"))
    faults = {f["id"]: f for f in load_faults("hand")}
    a = _read(out / "A_전체수동_빌드X.csv")
    b = _read(out / "B_하이브리드_빌드Y.csv")
    sess = {r["방식"]: r for r in _read(out / "세션기록.csv")}
    ai = json.loads((out / "ai_results_B.json").read_text(encoding="utf-8")) if (out / "ai_results_B.json").exists() else None

    def tc_minutes(rows):
        vals = [_num(r["소요(분)"]) for r in rows]
        done = [v for v in vals if v is not None]
        return {"sum": round(sum(done), 1) if done else None, "recorded": len(done), "rows": len(rows)}

    def sess_min(m, col):
        return _num(sess.get(m, {}).get(col, ""))

    def found(rows, build, extra_fail_reqs=()):
        fail_reqs = set(extra_fail_reqs)
        for r in rows:
            if r["결과(P/F/N-A/N-T)"].strip().upper() == "F":
                fail_reqs |= set(r["REQ ID"].split())
        fs = key[build]
        hit = [f for f in fs if set(faults[f]["requirement_ids"]) & fail_reqs]
        all_reqs = {q for f in fs for q in faults[f]["requirement_ids"]}
        return {"faults_in_build": len(fs), "found": len(hit), "found_ids": hit, "missed_ids": sorted(set(fs) - set(hit)),
                "fail_reqs_outside_faults": sorted(fail_reqs - all_reqs)}

    ta, tb_h = tc_minutes(a), tc_minutes([r for r in b if r["구분"] == "사람 TC"])
    tb_r = tc_minutes([r for r in b if r["구분"] == "AI 결과 검토"])
    extra = {m: {c: sess_min(m, c) for c in SESSION_COLS[5:10] if "자동" not in c} for m in ("A", "B")}
    complete_a = ta["recorded"] == ta["rows"] and ta["rows"] > 0
    complete_b = tb_h["recorded"] == tb_h["rows"]

    def total(tc, m, more=0.0):
        if tc["sum"] is None:
            return None
        return round(tc["sum"] + more + sum(v for v in extra[m].values() if v is not None), 1)

    tot_a = total(ta, "A")
    tot_b = total(tb_h, "B", tb_r["sum"] or 0.0)
    # B 최종 결함: 사람 F + AI FAIL 을 검토에서 '결함'으로 확인한 것(검토 행 결과 F)
    res = {
        "A_full_manual": {"tc_minutes": ta, "session_minutes": extra["A"], "total_minutes": tot_a, "complete": complete_a,
                          "defects": found(a, "X")},
        "B_hybrid": {"human_tc_minutes": tb_h, "ai_review_rows_minutes": tb_r, "session_minutes": extra["B"],
                     "total_human_minutes": tot_b, "complete": complete_b,
                     "ai_run_seconds": ai["ai_run_seconds"] if ai else None, "api_cost_krw": 0,
                     "defects": found(b, "Y")},
        "order": key["order"], "builds": {"X": key["X"], "Y": key["Y"]},
    }
    res["manual_qa_reduction"] = (round(1 - tot_b / tot_a, 3) if (tot_a and tot_b is not None and complete_a and complete_b)
                                  else None)
    res["note"] = ("실측 기록만 집계. 미기록 칸은 N/A. 절감률은 두 방식 모두 기록이 완전할 때만 계산. "
                   "한 사람이 두 방식을 수행 — 학습 효과·순서 영향 남음. 빌드 결함이 달라 발견률 비교는 참고용.")
    (out / "timing_report.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    na = lambda v: "N/A" if v is None else v
    md = [f"# 사람 테스트 시간 실측 결과 ({out.name})\n", f"순서: {' → '.join(res['order'])}\n",
          "| 항목 | A 전체 수동 | B AI+사람 핵심 |", "|---|---|---|",
          f"| 사람 TC 수행 시간(분) | {na(ta['sum'])} ({ta['recorded']}/{ta['rows']}건 기록) | {na(tb_h['sum'])} ({tb_h['recorded']}/{tb_h['rows']}건) |",
          f"| AI 결과 검토 행 시간(분) | - | {na(tb_r['sum'])} ({tb_r['recorded']}/{tb_r['rows']}건) |"]
    for c in SESSION_COLS[5:10]:
        if "자동" in c:
            continue
        md.append(f"| {c} | {na(extra['A'][c])} | {na(extra['B'][c])} |")
    md += [f"| **사람 총 시간(분)** | **{na(tot_a)}** | **{na(tot_b)}** |",
           f"| AI 실행 시간(초) | - | {na(res['B_hybrid']['ai_run_seconds'])} |",
           "| API 비용(원) | - | 0 (기존 계획 재사용) |",
           f"| 결함 발견 | {res['A_full_manual']['defects']['found']}/{res['A_full_manual']['defects']['faults_in_build']} | "
           f"{res['B_hybrid']['defects']['found']}/{res['B_hybrid']['defects']['faults_in_build']} |",
           f"\n**실제 수동 QA 절감률**: {na(res['manual_qa_reduction'])}", f"\n> {res['note']}"]
    (out / "timing_report.md").write_text("\n".join(md), encoding="utf-8")
    return res
