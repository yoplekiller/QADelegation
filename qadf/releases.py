"""반복 유형 E — 버전 변경 후 회귀 검증 (GPT 검토 Phase 4-1).

'릴리스' = 이전 버전 소스에 변경 여러 개를 함께 적용한 버전. 변경은 두 종류.
- regression : 검증된 dev 변형(정답 있음)
- refactor   : 동작이 같은 코드 정리(작성자 정의, 동등성은 clean 과 결과 비교로 확인)
시나리오와 정답은 평가자 전용(datasets/ground_truth/releases.yaml). AI 계획은 그대로 재사용한다.

평가(이전 버전 대비)
- 회귀 탐지: 각 regression 변경의 요구사항 테스트가 릴리스에서 FAIL (clean 에서도 FAIL 인 테스트 제외)
- 가림(masking): 단독 실행(반복 A run)에선 탐지됐는데 릴리스에선 탐지 안 됨 — 다른 변경이 막은 경우
- 거짓 회귀: 이전 버전 PASS → 릴리스 FAIL 인데 어떤 regression 의 요구사항과도 무관한 테스트
- BLOCKED 증가: 이전 PASS → 릴리스 BLOCKED/INCONCLUSIVE
- 수정 확인: 이전 버전엔 있었고 이번에 빠진(수정된) regression 의 관련 테스트가 FAIL → PASS 로 돌아왔는지

배포 게이트(개선 2 — 요구사항 연결과 무관한 신호까지 판정에 반영)
- 기준 빌드 = clean(마지막으로 검증된 정상 빌드). clean PASS 테스트가 릴리스에서 FAIL 또는 실행 안 됨(BLOCKED 등)이면 '보류'.
- '판정 불가 요구사항': clean 에서 PASS 테스트가 있었는데 릴리스에선 연결 테스트가 하나도 PASS/FAIL 판정을 못 낸 요구사항.
  이 요구사항은 '회귀 없음'이라고 말할 수 없다(가림 위험).
- 게이트 정답(평가자 전용): regression 이 하나라도 들어 있으면 '보류'가 맞다. 리팩터링만이면 '통과'가 맞다.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from . import ROOT
from .mutation import SUT, source_sha
from .runner import load_mutants

RELEASES_PATH = ROOT / "datasets" / "ground_truth" / "releases.yaml"

# 동작이 같은 코드 정리(작성자 정의). (원문, 바꾼 글) — 소스에서 정확히 한 번 나와야 한다
REFACTORS = {
    "R1": ('if p["stock"] == 0:', 'if 0 == p["stock"]:'),
    "R2": ('if not cv["items"]:', 'if len(cv["items"]) == 0:'),
    "R3": ('if p["price"] <= max_price]', 'if max_price >= p["price"]]'),
}

SCENARIOS = [
    {"id": "E1", "title": "리팩터링만(동작 동일)", "prev": "clean", "refactors": ["R1", "R2", "R3"], "regressions": []},
    {"id": "E2", "title": "회귀 2개(비밀번호 최대 길이 + 주문 총액 계산)", "prev": "clean", "refactors": [],
     "regressions": ["M022", "M069"]},
    {"id": "E3", "title": "회귀 3개(로그인 실패 + 검색 가격 필터 + 상태 전이)", "prev": "clean", "refactors": [],
     "regressions": ["M031", "M040", "M076"]},
    {"id": "E4", "title": "E2 에서 비밀번호 결함만 수정(총액 결함은 남음)", "prev": "E2", "refactors": [],
     "regressions": ["M069"]},
    {"id": "E5", "title": "회귀 1개(품절 표시) + 리팩터링", "prev": "clean", "refactors": ["R1", "R2", "R3"],
     "regressions": ["M078"]},
]


def _refactor_component(rid: str) -> dict:
    old, new = REFACTORS[rid]
    src = SUT.read_bytes()
    ob = old.encode("utf-8")
    if src.count(ob) != 1:
        raise ValueError(f"{rid}: 원문이 소스에 정확히 한 번 나와야 함({src.count(ob)}회)")
    start = src.index(ob)
    return {"id": rid, "kind": "refactor", "start": start, "end": start + len(ob), "original": old, "replacement": new}


def build() -> dict:
    muts = {m["id"]: m for m in load_mutants()}
    out = []
    for s in SCENARIOS:
        comps = [_refactor_component(r) for r in s["refactors"]]
        regs = []
        for mid in s["regressions"]:
            m = muts[mid]
            if m["split"] != "dev":
                raise ValueError(f"{mid}: 릴리스 시나리오는 dev 변형만 쓴다")
            comps.append({k: m[k] for k in ("id", "start", "end", "original", "replacement")} | {"kind": "regression"})
            regs.append({"id": mid, "requirement_ids": m["requirement_ids"], "severity": m["severity"], "area": m["area"]})
        out.append({"id": s["id"], "title": s["title"], "prev": s["prev"], "source": "release", "split": "release",
                    "type": "release", "area": "release",
                    "severity": max([r["severity"] for r in regs] or ["low"], key=["low", "medium", "high", "critical"].index),
                    "requirement_ids": sorted({q for r in regs for q in r["requirement_ids"]}),
                    "regressions": regs, "refactors": s["refactors"], "components": comps, "intermittent": False})
    data = {"note": "반복 유형 E 릴리스 시나리오 — 평가자 전용(AI 노출 금지)", "source_sha": source_sha(), "releases": out}
    from .mutation import apply_many
    for r in out:
        apply_many(r["components"])   # 적용·컴파일 확인
    RELEASES_PATH.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")
    return data


def load_releases() -> list[dict]:
    data = yaml.safe_load(RELEASES_PATH.read_text(encoding="utf-8"))
    if data["source_sha"] != source_sha():
        raise RuntimeError("sut/app.py 가 바뀜 — `qadf releases build` 다시")
    return data["releases"]


def _rows(run_dir: Path) -> list[dict]:
    rows = []
    for rf in sorted((run_dir / "variants").glob("*/r*/results.json")):
        d = json.loads(rf.read_text(encoding="utf-8"))
        rows += [r | {"variant": d["variant"], "repeat": d["repeat"]} for r in d["results"]]
    return rows


NO_VERDICT = ("BLOCKED", "INCONCLUSIVE", "NOT_RUN")


def evaluate(run_dir: Path, alone_report: Path | None = None) -> dict:
    rels = {r["id"]: r for r in load_releases()}
    rows = _rows(run_dir)
    by_vt = defaultdict(list)
    treqs = {}
    for r in rows:
        by_vt[(r["variant"], r["test_id"])].append(r["status"])
        treqs[r["test_id"]] = set(r["requirement_ids"])
    tests = sorted(treqs)

    def maj(v, t):
        s = by_vt.get((v, t))
        return Counter(s).most_common(1)[0][0] if s else None

    clean_bad = {t for t in tests if maj("clean", t) == "FAIL"}
    alone = {}
    if alone_report and alone_report.exists():
        alone = json.loads(alone_report.read_text(encoding="utf-8"))["evaluation"]["units"]["fault"]["per_fault"]

    def detected(v, reqs):
        return sorted({r["test_id"] for r in rows if r["variant"] == v and r["status"] == "FAIL"
                       and r["test_id"] not in clean_bad and set(r["requirement_ids"]) & set(reqs)})

    out = []
    for rid, rel in rels.items():
        if not any(v == rid for v, _ in by_vt):
            continue
        prev = rel["prev"]
        union = set(rel["requirement_ids"])
        new_fail = [t for t in tests if maj(prev, t) == "PASS" and maj(rid, t) == "FAIL"]
        false_reg = [t for t in new_fail if not (treqs[t] & union)]
        new_block = [t for t in tests if maj(prev, t) == "PASS" and maj(rid, t) in ("BLOCKED", "INCONCLUSIVE", "NOT_RUN")]
        regs = []
        for g in rel["regressions"]:
            d = detected(rid, g["requirement_ids"])
            a = alone.get(g["id"])
            regs.append({"id": g["id"], "severity": g["severity"], "detected_in_release": bool(d), "by_tests": d,
                         "detected_alone": None if a is None else a == "DETECTED",
                         "masked": bool(a == "DETECTED" and not d)})
        fixes = []
        if prev in rels:
            now_ids = {g["id"] for g in rel["regressions"]}
            for g in rels[prev]["regressions"]:
                if g["id"] in now_ids:
                    continue
                was = detected(prev, g["requirement_ids"])
                back = [t for t in was if maj(rid, t) == "PASS"]
                fixes.append({"id": g["id"], "failing_before": was, "pass_after": back,
                              "fix_verified": bool(was) and len(back) == len(was),
                              "note": "이전 버전에서 못 잡은 결함이면 수정 확인 불가" if not was else ""})
        # 배포 게이트 — clean 대비 모든 신호
        gate_fail = [t for t in tests if maj("clean", t) == "PASS" and maj(rid, t) == "FAIL"]
        gate_block = [t for t in tests if maj("clean", t) == "PASS" and maj(rid, t) in NO_VERDICT]
        req_tests = defaultdict(list)
        for t in tests:
            for q in treqs[t]:
                req_tests[q].append(t)
        unjudged = sorted(q for q, ts in req_tests.items()
                          if any(maj("clean", t) == "PASS" for t in ts)
                          and not any(maj(rid, t) in ("PASS", "FAIL") for t in ts))
        hidden = sorted(g["id"] for g in rel["regressions"] if not detected(rid, g["requirement_ids"])
                        and set(g["requirement_ids"]) & set(unjudged))
        reasons = []
        if gate_fail:
            reasons.append(f"정상 빌드 대비 새 FAIL {len(gate_fail)}개")
        if gate_block:
            reasons.append(f"정상 빌드 대비 실행 안 됨 {len(gate_block)}개")
        gate = "보류" if reasons else "통과"
        expected = "보류" if rel["regressions"] else "통과"
        out.append({"release": rid, "title": rel["title"], "prev": prev, "refactors": rel["refactors"],
                    "gate": {"verdict": gate, "expected": expected, "correct": gate == expected, "reasons": reasons,
                             "fail_tests": gate_fail, "no_verdict_tests": gate_block,
                             "unjudged_requirements": unjudged, "missed_but_flagged_unjudged": hidden},
                    "regressions": regs, "regressions_detected": f"{sum(r['detected_in_release'] for r in regs)}/{len(regs)}",
                    "masked": [r["id"] for r in regs if r["masked"]],
                    "new_fail_tests": new_fail, "false_regression_tests": false_reg, "new_blocked_tests": new_block,
                    "fix_checks": fixes})
    return {"run": run_dir.name, "clean_failing_tests": sorted(clean_bad), "releases": out,
            "note": "단일 run 의 반복 과반 판정 기준. 릴리스 결과는 같은 dev 변형의 조합이라 독립 결함 표본이 아니다"}


def render(res: dict) -> str:
    L = [f"## 반복 유형 E — 버전 변경 후 회귀 ({res['run']})\n",
         "| 릴리스 | 내용 | 이전 | 회귀 탐지 | 가림 | 거짓 회귀 | BLOCKED 증가 | 수정 확인 |",
         "|---|---|---|---|---|---|---|---|"]
    for r in res["releases"]:
        fx = "; ".join(f"{f['id']} {'확인' if f['fix_verified'] else '미확인'}" for f in r["fix_checks"]) or "-"
        L.append(f"| {r['release']} | {r['title']} | {r['prev']} | {r['regressions_detected']} | {', '.join(r['masked']) or '-'} | "
                 f"{len(r['false_regression_tests'])} | {len(r['new_blocked_tests'])} | {fx} |")
    L += ["\n### 배포 게이트 (정상 빌드 대비 새 FAIL·실행 안 됨이 하나라도 있으면 보류)\n",
          "| 릴리스 | 게이트 | 정답 | 맞음 | 사유 | 판정 불가 요구사항 | 엄격 기준 미탐 중 판정 불가 표시됨 |",
          "|---|---|---|---|---|---|---|"]
    for r in res["releases"]:
        g = r["gate"]
        L.append(f"| {r['release']} | {g['verdict']} | {g['expected']} | {'O' if g['correct'] else 'X'} | "
                 f"{'; '.join(g['reasons']) or '-'} | {', '.join(g['unjudged_requirements']) or '-'} | "
                 f"{', '.join(g['missed_but_flagged_unjudged']) or '-'} |")
    L.append(f"\n> {res['note']}")
    return "\n".join(L)
