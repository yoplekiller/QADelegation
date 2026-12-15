"""개선 1 평가: AI 계획 단독 vs 규칙 경계 단독 vs 합집합(AI+규칙).

테스트마다 reset 후 시작하므로 합친 계획의 결과 = 두 계획 결과의 합집합(검증: 실제로 합친 run 1개와 대조).
탐지 = 엄격 기준(결함 요구사항에 연결된 테스트 FAIL, clean 과반 FAIL 테스트 제외) 반복 과반.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from .metrics import load_runs
from .repeats import per_fault_repeat_detection


def detected(run_dirs: list[Path], faults: dict) -> dict[str, bool]:
    out: dict[str, bool] = {}
    for rd in run_dirs:
        _, rows, _ = load_runs([Path(rd)])
        cl = [r for r in rows if r["variant"] == "clean"]
        n = len({r["repeat"] for r in cl}) or 1
        bad = {t for t, k in Counter(r["test_id"] for r in cl if r["status"] == "FAIL").items() if k / n > 0.5}
        for f, hits in per_fault_repeat_detection(rows, faults, bad).items():
            out[f] = out.get(f, False) or sum(hits) / len(hits) > 0.5
    return out


def clean_false_fails(run_dir: Path) -> int:
    _, rows, _ = load_runs([Path(run_dir)])
    return len({r["test_id"] for r in rows if r["variant"] == "clean" and r["status"] == "FAIL"})


def combine(ai: dict[str, bool], rule: dict[str, bool], faults: dict) -> dict:
    ids = sorted(set(ai) & set(rule))
    union = {f: ai[f] or rule[f] for f in ids}
    only_rule = [f for f in ids if rule[f] and not ai[f]]
    only_ai = [f for f in ids if ai[f] and not rule[f]]
    by_area = Counter(faults[f].get("area") for f in only_rule)
    return {"n": len(ids), "ai": sum(ai[f] for f in ids), "rule": sum(rule[f] for f in ids),
            "union": sum(union.values()), "only_rule": only_rule, "only_ai": only_ai,
            "missed_by_both": [f for f in ids if not union[f]], "only_rule_by_area": dict(by_area)}
