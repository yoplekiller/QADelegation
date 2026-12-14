"""테스트 누락 분석 (명세 §6). Ground Truth 를 보지 않는다 — 요구사항 문서와 계획만 비교.

산출:
- 요구사항별: 테스트 수, Assertion 수, Assertion 없는 테스트
- 경계값: 요구사항 문장에서 "N원 이상/미만", "A자 이상 B자 이하", "1~10", "최대 N원" 을 뽑아
  해당 요구사항 테스트 안에 경계 지점(on-point)과 바로 바깥 값(off-point)이 나오는지 확인
- 예외 코드: 요구사항의 `UPPER_SNAKE` 오류 코드와 4xx/5xx 상태 코드가 테스트 기대값에 나오는지
- 권한 조건: 401/403 이 들어간 요구사항의 해당 코드 검증 여부

주의: 2026-12-14 Gemini 계획이 F02(배송비 30,000원 경계)를 놓친 것을 본 뒤 만든 분석기다.
dev 에서 F02 원인을 짚는 것은 근거가 아니며, 새 경계값 결함(아직 없음)에서 따로 확인해야 한다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..isolation import read_for_ai
from ..agents.planner import REQ_DOC

ROW_RE = re.compile(r"^\|\s*(REQ-[A-Z]+-\d+)\s*\|\s*(.+?)\s*\|\s*$", re.M)
# 앞에 'subtotal이' 같은 영문 필드명이 있으면 그 필드의 검증값만 센다
CMP_RE = re.compile(r"(?:([A-Za-z_]+)\s*(?:이|가|은|는)\s*)?(\d[\d,]*)\s*(원|자|개|회)?\s*\**\s*(이상|이하|초과|미만)")
RANGE_RE = re.compile(r"(\d+)\s*~\s*(\d+)\s*(자)?")
CAP_RE = re.compile(r"최대\s*(\d[\d,]*)\s*원")
# 오류 응답: '4xx `CODE`' 쌍과 단독 4xx/5xx. 괄호 안 금지 코드('(500 금지)')는 제외
ERR_RE = re.compile(r"(?<![\d,])([45]\d\d)(?:\s*`([A-Z][A-Z_]{3,})`)?(?![\d,])(?!\s*금지)")


def parse_requirements(text: str | None = None) -> dict[str, str]:
    text = text if text is not None else read_for_ai(REQ_DOC)
    return {m.group(1): m.group(2) for m in ROW_RE.finditer(text)}


def _num(s: str) -> int:
    return int(s.replace(",", ""))


@dataclass
class Boundary:
    req_id: str
    text: str
    unit: str            # "length" | "number"
    on_points: list[int]
    off_points: list[int]  # 이상적인 바로 바깥 값(표시용)
    off_ranges: list[tuple[int, int]] = field(default_factory=list)  # 이 범위의 값이면 off-point 로 인정
    subject: str | None = None
    found_on: list[int] = field(default_factory=list)
    found_off: list[int] = field(default_factory=list)

    @property
    def status(self) -> str:
        need_off = len(self.off_ranges)
        hit_off = sum(any(lo <= v <= hi for v in self.found_off) for lo, hi in self.off_ranges)
        if set(self.on_points) <= set(self.found_on) and hit_off == need_off:
            return "COVERED"
        if self.found_on or self.found_off:
            return "PARTIAL"
        return "NOT_EXERCISED"


def extract_boundaries(reqs: dict[str, str]) -> list[Boundary]:
    out = []
    for rid, txt in reqs.items():
        for m in CMP_RE.finditer(txt):
            subj, n, unit, op = m.group(1), _num(m.group(2)), m.group(3) or "", m.group(4)
            kind = "length" if unit == "자" else "number"
            step = 1 if kind == "length" or unit in ("개", "회") else (1000 if n >= 1000 else 1)
            below = op in ("이상", "미만")
            off = n - 1 if below else n + 1
            rng = (n - step, n - 1) if below else (n + 1, n + step)
            # on = 경계값 자체, off = 반대쪽 바로 옆(금액은 1 단위 이내~step 이내 인정)
            out.append(Boundary(rid, m.group(0).replace("*", "").strip(), kind, [n], [off], [rng], subj))
        for m in RANGE_RE.finditer(txt):
            lo, hi = int(m.group(1)), int(m.group(2))
            kind = "length" if m.group(3) else "number"
            out.append(Boundary(rid, m.group(0), kind, [lo, hi], [lo - 1, hi + 1], [(lo - 1, lo - 1), (hi + 1, hi + 1)]))
        for m in CAP_RE.finditer(txt):
            out.append(Boundary(rid, m.group(0), "number", [_num(m.group(1))], []))
    return out


def _walk(v, nums: set, lens: set):
    if isinstance(v, bool) or v is None:
        return
    if isinstance(v, (int, float)):
        nums.add(int(v)) if float(v).is_integer() else None
    elif isinstance(v, str):
        if "{{" not in v:
            lens.add(len(v))
            if re.fullmatch(r"-?\d+", v.strip()):
                nums.add(int(v))
    elif isinstance(v, dict):
        for x in v.values():
            _walk(x, nums, lens)
    elif isinstance(v, list):
        for x in v:
            _walk(x, nums, lens)


def _field_values(test: dict, fld: str) -> set:
    """target 경로가 fld 로 끝나는 assert 의 숫자 기대값."""
    out = set()
    for s in test.get("steps", []):
        if s.get("action") == "assert" and str(s.get("target", "")).split(".")[-1] == fld:
            _walk(s.get("expected"), out, set())
    return out


def _test_values(test: dict) -> tuple[set, set, set]:
    """테스트가 쓰는 숫자(요청·기대값), 문자열 길이(요청 payload), 기대값으로 쓴 문자열/코드."""
    nums, lens, expected = set(), set(), set()
    for s in test.get("steps", []):
        for k in ("json", "params"):
            if k in s:
                _walk(s[k], nums, lens)
        if s.get("action") == "assert":
            e = s.get("expected")
            _walk(e, nums, set())
            if isinstance(e, (str, int)):
                expected.add(str(e))
            elif isinstance(e, list):
                expected |= {str(x) for x in e}
    return nums, lens, expected


def analyze(plan: dict, reqs: dict[str, str] | None = None) -> dict:
    reqs = reqs if reqs is not None else parse_requirements()
    tests = plan.get("tests", [])
    by_req: dict[str, list[dict]] = {r: [] for r in reqs}
    for t in tests:
        for r in t.get("requirement_ids", []):
            by_req.setdefault(r, []).append(t)

    per_req = {}
    for rid, ts in by_req.items():
        n_assert = [sum(1 for s in t.get("steps", []) if s.get("action") in ("assert", "judge")) for t in ts]
        per_req[rid] = {"tests": [t["id"] for t in ts], "n_tests": len(ts), "assertions": sum(n_assert),
                        "tests_without_assertion": [t["id"] for t, n in zip(ts, n_assert) if n == 0],
                        "known_requirement": rid in reqs}

    # 경계값
    bounds = extract_boundaries(reqs)
    for b in bounds:
        nums, lens = set(), set()
        for t in by_req.get(b.req_id, []):
            if b.subject:
                nums |= _field_values(t, b.subject)
            else:
                n, l, _ = _test_values(t)
                nums |= n
                lens |= l
        pool = lens if b.unit == "length" else nums
        b.found_on = sorted(p for p in b.on_points if p in pool)
        b.found_off = sorted({v for lo, hi in b.off_ranges for v in pool if lo <= v <= hi})

    # 예외 코드 / 권한
    exc = []
    for rid, txt in reqs.items():
        codes = {c for m in ERR_RE.finditer(txt) for c in m.groups() if c}
        if not codes:
            continue
        seen = set()
        for t in by_req.get(rid, []):
            seen |= _test_values(t)[2]
        for c in sorted(codes):
            exc.append({"req_id": rid, "code": c, "covered": c in seen,
                        "permission": c in ("401", "403")})

    def cov(items, key="covered"):
        n = len(items)
        k = sum(1 for x in items if x[key])
        return {"covered": k, "total": n, "rate": round(k / n, 3) if n else None}

    b_items = [{"covered": b.status == "COVERED"} for b in bounds]
    perm = [x for x in exc if x["permission"]]
    missing_req = sorted(r for r, v in per_req.items() if v["n_tests"] == 0 and v["known_requirement"])
    return {
        "source": "요구사항 문서 + 계획만 사용 (Ground Truth 미사용)",
        "coverage": {
            "requirement": {"covered": len(reqs) - len(missing_req), "total": len(reqs),
                            "rate": round((len(reqs) - len(missing_req)) / len(reqs), 3) if reqs else None},
            "boundary": cov(b_items),
            "exception_code": cov(exc),
            "permission": cov(perm),
            "state_transition": {"rate": None, "note": "미측정 — 상태 전이표 추출 미구현"},
        },
        "untested_requirements": missing_req,
        "tests_without_assertion": sorted({t for v in per_req.values() for t in v["tests_without_assertion"]}),
        "boundaries": [{"req_id": b.req_id, "text": b.text, "unit": b.unit, "subject": b.subject, "on_points": b.on_points,
                        "off_points": b.off_points, "found_on": b.found_on, "found_off": b.found_off,
                        "status": b.status} for b in bounds],
        "exception_codes": exc,
        "per_requirement": per_req,
    }
