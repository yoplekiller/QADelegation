"""반복 유형 B — 같은 계획, 다른 테스트 데이터 (GPT 검토 Phase 4-1/4-2).

계획의 기대값·경계값을 바꾸지 않고 '테스트가 새로 만드는 입력 데이터'만 동치 치환한다.
- 대상: 회원가입 email/password/name, 주문 idempotency_key (테스트 안에서 처음 생성되는 값)
- 제외: 요구사항 문서의 고정 데이터(시드 계정·비밀번호·쿠폰), 수치(경계값일 수 있음), 열거값(상태·정렬·카테고리), 검색어
- 치환 규칙: 길이와 문자 종류를 위치별로 보존 (한글→한글, 영문 대/소→대/소, 숫자→숫자, 기호·공백·@·. 은 그대로)
  → 유효/무효 판정(길이·형식·문자 구성)이 바뀌지 않는다
- 같은 테스트 안에서는 같은 원본 → 같은 치환(중복 가입 테스트 등 일관성 유지), 기대값 문자열 안의 원본도 함께 치환
- seed 별로 재현 가능: random.Random(f"{seed}:{test_id}")
데이터를 바꿔 실행해도 같은 결함에 대한 실행이므로 독립 결함 표본으로 세지 않는다.
"""

from __future__ import annotations

import copy
import json
import random
import re
import string

from . import ROOT
from .dsl import plan_hash

REQ_DOC = ROOT / "datasets" / "requirements" / "shop_requirements.md"
VARY_FIELDS = {"/api/signup": ("email", "password", "name"), "/api/orders": ("idempotency_key",)}
MIN_LEN = 3


def fixtures() -> set[str]:
    """요구사항 문서에 적힌 고정 데이터(계정·비밀번호·쿠폰 코드) — 바꾸지 않는다."""
    text = REQ_DOC.read_text(encoding="utf-8")
    out = set(re.findall(r"[\w.+-]+@[\w.-]+", text))
    out |= set(re.findall(r"/\s*([^\s(,]+)\s*\(", text))   # "email / Passw0rd! (구매자)" 의 비밀번호
    out |= set(re.findall(r"\b[A-Z][A-Z0-9]{3,}\b", text))   # 쿠폰·코드
    return out


def _sub_char(c: str, rng: random.Random) -> str:
    if "가" <= c <= "힣":
        return chr(rng.randint(0xAC00, 0xD7A3))
    if c in string.ascii_lowercase:
        return rng.choice(string.ascii_lowercase)
    if c in string.ascii_uppercase:
        return rng.choice(string.ascii_uppercase)
    if c in string.digits:
        return rng.choice(string.digits)
    return c


def equivalent(s: str, rng: random.Random) -> str:
    if "@" in s:   # 이메일은 도메인을 그대로 두고 로컬 부분만 바꾼다(도메인 검증 차이 방지)
        local, _, dom = s.partition("@")
        return equivalent(local, rng) + "@" + dom
    for _ in range(20):
        t = "".join(_sub_char(c, rng) for c in s)
        if t != s or not any(ch.isalnum() for ch in s):
            return t
    return t


def _walk_replace(v, mapping: dict):
    if isinstance(v, str):
        if v in mapping:
            return mapping[v]
        for o, n in sorted(mapping.items(), key=lambda x: -len(x[0])):
            if len(o) >= MIN_LEN and o in v:
                v = v.replace(o, n)
        return v
    if isinstance(v, list):
        return [_walk_replace(x, mapping) for x in v]
    if isinstance(v, dict):
        return {k: _walk_replace(x, mapping) for k, x in v.items()}
    return v


def vary_test(test: dict, seed: int, fixed: set[str]) -> tuple[dict, dict]:
    rng = random.Random(f"{seed}:{test['id']}")
    mapping: dict[str, str] = {}
    for st in test.get("steps", []):
        if st.get("action") != "http" or not isinstance(st.get("json"), dict):
            continue
        path = str(st.get("path", ""))
        for p, keys in VARY_FIELDS.items():
            if path.rstrip("/") != p:
                continue
            for k in keys:
                v = st["json"].get(k)
                if isinstance(v, str) and len(v) >= MIN_LEN and v not in fixed and v not in mapping:
                    mapping[v] = equivalent(v, rng)
    if not mapping:
        return copy.deepcopy(test), {}
    t2 = copy.deepcopy(test)
    t2["steps"] = [{k: (x if k in ("action", "save", "auth", "kind", "target", "method", "path") else _walk_replace(x, mapping))
                    for k, x in st.items()} for st in test["steps"]]
    return t2, mapping


def vary_plan(tests: list[dict], seed: int) -> tuple[list[dict], dict]:
    fixed = fixtures()
    out, log = [], {}
    for t in tests:
        t2, m = vary_test(t, seed, fixed)
        out.append(t2)
        if m:
            log[t["id"]] = m
    return out, {"seed": seed, "plan_sha256": plan_hash({"tests": out}), "n_tests_changed": len(log),
                 "substitutions": log}


def describe(log: dict) -> str:
    return json.dumps(log, ensure_ascii=False)[:400]
