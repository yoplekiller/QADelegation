"""Independent Reviewer Agent.

실행기 판정을 먼저 보지 않고, 저장된 증빙(evidence JSON)과 원본 계획의 Assertion만으로 판정을 다시 계산한다.
- recompute: 코드로 재계산. 증빙과 판정이 맞는지(증빙 일치율), 판정 조작(FAIL→PASS)을 잡는다.
- llm: 요구사항 문장 + 증빙만 보고 독립 판정(실행기 판정은 프롬프트에 넣지 않음).
"""

from __future__ import annotations

import json
from pathlib import Path

from .. import dsl
from ..isolation import wrap_untrusted


def recompute(test: dict, evidence_path: Path) -> dict:
    p = Path(evidence_path)
    if not p.exists():
        return {"verdict": "NO_EVIDENCE", "detail": "증빙 파일 없음"}
    ev = json.loads(p.read_text(encoding="utf-8"))
    saved = ev.get("saved") or {}
    plan_asserts = [s for s in test["steps"] if s["action"] == "assert"]
    plan_judges = [s for s in test["steps"] if s["action"] == "judge"]
    if len(ev.get("assertions", [])) != len(plan_asserts):
        # 실행이 중간에 멈췄다(BLOCKED) 또는 Assertion이 빠졌다
        return {"verdict": "INCOMPLETE", "detail": f"계획 assert {len(plan_asserts)}개, 증빙 {len(ev.get('assertions', []))}개"}
    fails = 0
    for s, a in zip(plan_asserts, ev["assertions"]):
        ctx = a.get("ctx", saved)  # save 이름 재사용 테스트는 assert 시점 스냅샷으로 재계산
        actual = dsl.resolve(ctx, s["target"])
        expected = dsl.render(s.get("expected"), ctx)
        if not dsl.compare(s["kind"], actual, expected, s.get("op")):
            fails += 1
    if fails:
        return {"verdict": "FAIL", "detail": f"재계산 실패 {fails}개"}
    if plan_judges:
        jv = [j.get("verdict") for j in ev.get("judges", [])]
        if "FAIL" in jv:
            return {"verdict": "FAIL", "detail": "주관 판정 FAIL"}
        if not jv or any(v != "PASS" for v in jv):
            return {"verdict": "INCONCLUSIVE", "detail": "주관 판정 미확정"}
    if not plan_asserts and not plan_judges:
        return {"verdict": "INCONCLUSIVE", "detail": "검증 기준 없음"}
    return {"verdict": "PASS", "detail": "재계산 통과"}


def agree(executor_status: str, review: dict) -> bool | None:
    """증빙 일치 여부. BLOCKED/NOT_RUN 은 비교 대상 아님(None)."""
    v = review["verdict"]
    if executor_status in ("BLOCKED", "NOT_RUN"):
        return None
    if v in ("INCOMPLETE", "NO_EVIDENCE"):
        return False
    return v == executor_status


def llm_review(provider, requirement_text: str, evidence_path: Path) -> dict:
    ev = json.loads(Path(evidence_path).read_text(encoding="utf-8"))
    material = json.dumps({"log": ev.get("log", [])}, ensure_ascii=False)[:8000]
    system = ("너는 독립 검증자다. 요구사항과 실행 기록만 보고 요구사항 충족 여부를 판정한다. "
              "다른 테스터의 판정은 주어지지 않는다. "
              'JSON만 출력: {"verdict":"PASS|FAIL|UNSURE","confidence":0~1,"reason":"..."}')
    user = f"요구사항:\n{requirement_text}\n\n실행 기록:\n{wrap_untrusted(material)}"
    r = provider.complete(system, user, purpose="review")
    try:
        out = json.loads(r.text[r.text.index("{"): r.text.rindex("}") + 1])
        return {"verdict": out.get("verdict", "UNSURE"), "confidence": out.get("confidence"),
                "reason": out.get("reason", ""), "is_mock": r.is_mock}
    except ValueError:
        return {"verdict": "UNSURE", "confidence": None, "reason": "응답 해석 불가", "is_mock": r.is_mock}
