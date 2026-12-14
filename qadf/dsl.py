"""테스트 계획 DSL: 검증, 값 참조, 코드 기반 Assertion 비교.

테스트 1개 = {id, title, requirement_ids, area, steps:[...]}
step.action: login | http | clock | carrier | browser | assert | judge
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from typing import Any

ACTIONS = {"login", "http", "clock", "carrier", "browser", "assert", "judge"}
ASSERT_KINDS = {"eq", "ne", "gt", "gte", "lt", "lte", "contains", "not_contains", "len_eq", "sorted", "all", "in"}
ENGINES = {"chromium", "firefox", "webkit"}
TEMPLATE_RE = re.compile(r"\{\{\s*([^}]+?)\s*\}\}")
_MISSING = object()


class PlanError(Exception):
    pass


def plan_hash(plan: dict) -> str:
    return hashlib.sha256(json.dumps(plan, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def assertion_signature(test: dict) -> list:
    """테스트의 Assertion 목록(완화·변경 감지용)."""
    return [copy.deepcopy(s) for s in test.get("steps", []) if s.get("action") in ("assert", "judge")]


def validate_plan(plan: dict) -> tuple[list[dict], list[str]]:
    """유효한 테스트만 돌려주고, 버린 이유를 기록한다(조용히 삭제하지 않음)."""
    valid, problems, seen = [], [], set()
    for i, t in enumerate(plan.get("tests", [])):
        tid = t.get("id") or f"#{i}"
        errs = []
        if not t.get("id"):
            errs.append("id 없음")
        elif tid in seen:
            errs.append("id 중복")
        if not t.get("requirement_ids"):
            errs.append("requirement_ids 없음")
        steps = t.get("steps") or []
        if not steps:
            errs.append("steps 없음")
        for j, s in enumerate(steps):
            a = s.get("action")
            if a not in ACTIONS:
                errs.append(f"step{j} 알 수 없는 action {a!r}")
            elif a == "assert" and s.get("kind") not in ASSERT_KINDS:
                errs.append(f"step{j} 알 수 없는 assert kind {s.get('kind')!r}")
            elif a == "http" and not str(s.get("path", "")).startswith("/"):
                errs.append(f"step{j} path 오류")
            elif a == "browser" and s.get("engine", "chromium") not in ENGINES:
                errs.append(f"step{j} engine 오류")
        if errs:
            problems.append(f"{tid}: " + ", ".join(errs))
        else:
            seen.add(tid)
            valid.append(t)
    return valid, problems


def resolve(ctx: dict, path: str) -> Any:
    """'r1.json.items.0.price', 'r1.json.items[*].price' 형식."""
    cur: Any = ctx
    # 'items[0]' 은 'items.0' 과 같은 뜻으로 정규화 (12-14: 미지원이라 값이 있어도 <없음> → 거짓 FAIL 발생)
    path = re.sub(r"\[(-?\d+)\]", r".\1", path)
    parts = path.split(".")
    for idx, part in enumerate(parts):
        if part.endswith("[*]"):
            key = part[:-3]
            lst = cur.get(key, _MISSING) if isinstance(cur, dict) else _MISSING
            if not isinstance(lst, list):
                return _MISSING
            rest = ".".join(parts[idx + 1:])
            return [resolve(x, rest) if rest else x for x in lst]
        if isinstance(cur, dict):
            cur = cur.get(part, _MISSING)
        elif isinstance(cur, list) and part.lstrip("-").isdigit():
            i = int(part)
            cur = cur[i] if -len(cur) <= i < len(cur) else _MISSING
        else:
            return _MISSING
        if cur is _MISSING:
            return _MISSING
    return cur


def render(value: Any, ctx: dict) -> Any:
    if isinstance(value, str):
        m = TEMPLATE_RE.fullmatch(value)
        if m:
            v = resolve(ctx, m.group(1))
            return None if v is _MISSING else v
        return TEMPLATE_RE.sub(lambda mm: str(resolve(ctx, mm.group(1))), value)
    if isinstance(value, dict):
        return {k: render(v, ctx) for k, v in value.items()}
    if isinstance(value, list):
        return [render(v, ctx) for v in value]
    return value


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def compare(kind: str, actual: Any, expected: Any, op: str | None = None) -> bool:
    if actual is _MISSING:
        return False
    try:
        if kind == "eq":
            return actual == expected
        if kind == "ne":
            return actual != expected
        if kind in ("gt", "gte", "lt", "lte"):
            if not (_num(actual) and _num(expected)):
                return False
            return {"gt": actual > expected, "gte": actual >= expected,
                    "lt": actual < expected, "lte": actual <= expected}[kind]
        if kind == "contains":
            return expected in actual
        if kind == "not_contains":
            return expected not in actual
        if kind == "len_eq":
            return len(actual) == expected
        if kind == "in":
            return actual in expected
        if kind == "sorted":
            if not isinstance(actual, list) or len(actual) < 2:
                return False
            return actual == sorted(actual, reverse=(expected == "desc"))
        if kind == "all":
            if not isinstance(actual, list) or not actual:
                return False
            return all(compare(op or "eq", a, expected) for a in actual)
    except TypeError:
        return False
    return False


def is_missing(v: Any) -> bool:
    return v is _MISSING


def json_safe(v: Any) -> Any:
    return "<없음>" if v is _MISSING else v
