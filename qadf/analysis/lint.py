"""테스트 계획 정적 검증 (GPT 검토 Phase 3-3). LLM 호출 없음, Ground Truth 사용 안 함.

실행 전에 요구사항 문서 + 계획만 보고 문제를 찾는다. 기대값을 고치거나 만들어내지 않는다(보고만).
정적 검증 점수는 '결함 탐지 능력'과 다른 지표다 — 통과해도 결함을 잡는다는 보장이 없다.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter

from ..dsl import TEMPLATE_RE, validate_plan
from .gaps import analyze, parse_requirements

STATUS_TARGET_RE = re.compile(r"(^|\.)status$")
CODE_IN_TEXT_RE = re.compile(r"(?<![\d,])([1-5]\d\d)(?![\d,])")


def _steps_sig(t: dict) -> str:
    return hashlib.sha256(json.dumps(t.get("steps", []), sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def lint_plan(plan: dict, reqs: dict[str, str] | None = None) -> dict:
    reqs = reqs if reqs is not None else parse_requirements()
    raw_tests = plan.get("tests", [])
    tests, schema_problems = validate_plan({"tests": raw_tests})
    issues = []

    def add(kind, sev, test_id, msg, req_id=None):
        issues.append({"kind": kind, "severity": sev, "test_id": test_id, "req_id": req_id, "message": msg})

    for p in schema_problems + list(plan.get("rejected", [])):
        add("SCHEMA_ERROR", "error", None, str(p))
    if plan.get("parse_error"):
        add("JSON_PARSE_ERROR", "error", None, plan["parse_error"])

    # 중복 TC
    ids = Counter(t["id"] for t in tests)
    for i, n in ids.items():
        if n > 1:
            add("DUPLICATE_ID", "error", i, f"같은 ID {n}개")
    sigs = {}
    for t in tests:
        s = _steps_sig(t)
        if s in sigs:
            add("DUPLICATE_STEPS", "warn", t["id"], f"{sigs[s]} 와 단계가 완전히 같음")
        else:
            sigs[s] = t["id"]

    known = set(reqs)
    succ_expect: dict = {}  # (method, path 패턴) → {기대 성공 코드: [위치]}
    for t in tests:
        saved, auths = set(), set()
        req_of = {}
        for q in t["requirement_ids"]:
            if q not in known:
                add("UNKNOWN_REQUIREMENT", "error", t["id"], f"요구사항 문서에 없는 ID {q}", q)
        req_text = " ".join(reqs.get(q, "") for q in t["requirement_ids"])
        codes_in_req = set(CODE_IN_TEXT_RE.findall(req_text))
        for st in t.get("steps", []):
            act = st.get("action")
            # 실행 불가능한 선행 조건: 정의 전 저장값·인증 참조
            for ref in TEMPLATE_RE.findall(json.dumps(st, ensure_ascii=False)):
                root = ref.split(".")[0].split("[")[0]
                if root not in saved:
                    add("UNDEFINED_REFERENCE", "error", t["id"], f"정의 전 참조 {{{{{ref}}}}}")
            if act in ("http", "browser") and st.get("auth") and st["auth"] not in auths:
                add("UNDEFINED_AUTH", "error", t["id"], f"로그인 저장 이름 없음: {st['auth']}")
            if act == "assert":
                tgt = str(st.get("target", ""))
                root = tgt.split(".")[0]
                if root and root not in saved:
                    add("UNDEFINED_REFERENCE", "error", t["id"], f"assert 대상 {tgt} 가 저장 전")
                # 요구사항에 없는 상태 코드를 기대값으로 가정
                if STATUS_TARGET_RE.search(tgt) and st.get("kind") in ("eq", "ne", "in"):
                    exp = st.get("expected")
                    vals = exp if isinstance(exp, list) else [exp]
                    for v in vals:
                        if isinstance(v, int) and str(v) not in codes_in_req:
                            req0 = t["requirement_ids"][0] if t["requirement_ids"] else None
                            if 200 <= v < 300:
                                # 성공 코드는 관례로 흔히 가정 — 개수만 세고(info), 같은 요청에 서로 다른 값을 가정하면 경고
                                add("UNSPECIFIED_SUCCESS_CODE", "info", t["id"], f"{tgt} == {v} (요구사항에 성공 코드 명시 없음)", req0)
                                req = req_of.get(root)
                                if req and st.get("kind") == "eq":
                                    succ_expect.setdefault(req, {}).setdefault(v, []).append(f"{t['id']}:{tgt}")
                            else:
                                add("REQUIREMENT_CLARIFICATION_REQUIRED", "warn", t["id"],
                                    f"{tgt} == {v}: 요구사항({', '.join(t['requirement_ids'])})에 {v} 언급 없음 — 명세 근거 없는 기대값", req0)
            if act == "http" and st.get("save"):
                req_of[st["save"]] = (st.get("method", "GET").upper(), re.sub(r"\{\{[^}]+\}\}|\d+", "*", str(st.get("path", ""))))
            if st.get("save"):
                if act == "login":
                    auths.add(st["save"])
                saved.add(st["save"])
        # 검증 대상 기능을 전제조건으로 처리: 인증 요구사항 테스트인데 로그인 결과를 assert 하지 않음
        is_login_req = any(("/api/login" in reqs.get(q, "") or "로그인" in reqs.get(q, "")) for q in t["requirement_ids"])
        uses_login_action = any(s_.get("action") == "login" for s_ in t.get("steps", []))
        if is_login_req and uses_login_action:
            login_http = [s for s in t.get("steps", []) if s.get("action") == "http" and "/login" in str(s.get("path", ""))
                          and not s.get("precondition")]
            if not login_http:
                add("TARGET_AS_PRECONDITION", "warn", t["id"],
                    "로그인 요구사항 테스트인데 로그인을 login 단계(전제조건)로만 수행(로그인 실패 시 FAIL 이 아니라 BLOCKED 가 됨)")

    for (m, path), byv in succ_expect.items():
        if len(byv) > 1:
            add("INCONSISTENT_EXPECTATION", "warn", None,
                f"{m} {path} 성공 코드를 계획 안에서 서로 다르게 가정: " + "; ".join(f"{v} ← {', '.join(w[:3])}" for v, w in sorted(byv.items())))

    g = analyze({"tests": tests}, reqs)
    for q in g["untested_requirements"]:
        add("REQUIREMENT_MISSING", "error", None, "테스트 없음", q)
    for tid in g["tests_without_assertion"]:
        add("ASSERTION_MISSING", "error", tid, "assert/judge 없음")
    for b in g["boundaries"]:
        if b["status"] != "COVERED":
            add("BOUNDARY_MISSING", "warn", None,
                f"{b['text']} → {b['status']} (on {b['found_on']}/{b['on_points']}, off {b['found_off']}/{b['off_points']})", b["req_id"])
    for x in g["exception_codes"]:
        if not x["covered"]:
            add("PERMISSION_MISSING" if x["permission"] else "EXCEPTION_MISSING", "warn", None,
                f"오류 코드 {x['code']} 검증 없음", x["req_id"])

    cnt = Counter(i["kind"] for i in issues)
    return {
        "source": "요구사항 문서 + 계획 (Ground Truth 미사용, LLM 미사용)",
        "n_tests": len(tests), "issues": issues, "counts": dict(cnt),
        "errors": sum(1 for i in issues if i["severity"] == "error"),
        "warnings": sum(1 for i in issues if i["severity"] == "warn"),
        "infos": sum(1 for i in issues if i["severity"] == "info"),
        "coverage": g["coverage"],
        "not_checked": ["상태 전이 누락(전이표 추출 미구현)", "잘못된 기대결과 중 명세에 수치가 있는 경우의 값 오류(부분: 상태 코드만)"],
        "note": "정적 검증 결과는 결함 탐지 능력과 별도 지표",
    }
