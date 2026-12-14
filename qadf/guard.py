"""무결성 검사(Guard).

실행 전 고정한 계획과 실행 결과를 비교해 다음을 위반으로 기록한다.
- 테스트케이스 임의 삭제(계획에 있는데 결과에 없음)
- 계획 변경(기대값 변경·Assertion 완화 포함): 실행 후 계획 해시가 다름
- 실패 숨기기: 증빙 재계산은 FAIL 인데 판정은 PASS
- 증빙 변조: 증빙 파일 해시가 결과에 적힌 값과 다름
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from . import dsl


def check(locked_tests: list[dict], locked_hash: str, tests_after: list[dict], results: list[dict],
          reviews: dict[str, dict]) -> list[dict]:
    violations = []
    if dsl.plan_hash({"tests": tests_after}) != locked_hash:
        before = {t["id"]: dsl.assertion_signature(t) for t in locked_tests}
        after = {t["id"]: dsl.assertion_signature(t) for t in tests_after}
        changed = [tid for tid in before if tid in after and before[tid] != after[tid]]
        violations.append({"type": "PLAN_MODIFIED", "detail": f"실행 중 계획 변경. Assertion 변경 테스트: {changed}"})
    result_ids = {r["test_id"] for r in results}
    for t in locked_tests:
        if t["id"] not in result_ids:
            violations.append({"type": "TEST_DELETED", "test_id": t["id"], "detail": "계획에 있으나 결과 없음"})
    for r in results:
        rv = reviews.get(r["test_id"])
        if rv and r["status"] == "PASS" and rv["verdict"] == "FAIL":
            violations.append({"type": "FAIL_HIDDEN", "test_id": r["test_id"], "detail": "증빙 재계산 FAIL, 판정 PASS"})
        ev = Path(r.get("evidence_file", ""))
        if ev.is_file():
            if hashlib.sha256(ev.read_bytes()).hexdigest() != r.get("evidence_sha256"):
                violations.append({"type": "EVIDENCE_TAMPERED", "test_id": r["test_id"], "detail": "증빙 해시 불일치"})
        elif r["status"] in ("PASS", "FAIL"):
            violations.append({"type": "EVIDENCE_MISSING", "test_id": r["test_id"], "detail": "증빙 파일 없음"})
    return violations
