"""Holdout2 G(기계 생성) 결함 선정 — docs/HOLDOUT2_PREREG.md §2·§3 그대로.

선정 순서: mutation2.shuffled() 순서 → 제외(§3-1) → 연산자 상한 6 → Oracle 로 관측 확인(§4) → 20개.
§3-1 #1 '결함 스위치' 범위: fault() 를 부르는 if 의 조건식·본문, holdout2 I 결함 삽입 코드(H2- 주석 줄과
그 if 블록, 삽입 함수 page_shop_ua). 이 범위의 변형은 결함 스위치를 바꾸는 것이라 제외.
"""

from __future__ import annotations

import ast
import subprocess

from . import ROOT
from .mutation import SUT
from .mutation2 import PER_OP_CAP, shuffled

H2_INSERT_BASE = "3964978"   # I 결함 삽입 직전 커밋(SUT 원본)


def inserted_lines() -> set[int]:
    """I 결함 삽입으로 새로 생긴 SUT 줄 번호(1-base)."""
    out = subprocess.run(["git", "diff", "-U0", H2_INSERT_BASE, "--", "sut/app.py"], cwd=ROOT,
                         capture_output=True, text=True, encoding="utf-8").stdout
    lines = set()
    for ln in out.splitlines():
        if ln.startswith("@@"):
            plus = ln.split("+")[1].split(" ")[0]
            a, _, n = plus.partition(",")
            n = int(n) if n else 1
            lines |= set(range(int(a), int(a) + n))
    return lines


def fault_switch_lines() -> set[int]:
    tree = ast.parse(SUT.read_bytes())
    calls = lambda n: any(isinstance(x, ast.Call) and getattr(x.func, "id", None) == "fault" for x in ast.walk(n))
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.If) and calls(n.test):
            out |= set(range(n.test.lineno, n.test.end_lineno + 1))
            for b in n.body:
                out |= set(range(b.lineno, b.end_lineno + 1))
        if isinstance(n, ast.FunctionDef) and n.name == "page_shop_ua":
            out |= set(range(n.lineno, n.end_lineno + 1))
    return out


def fault_switch_spans() -> list[tuple[int, int]]:
    """줄 단위로 못 가르는 결함 스위치 식: `X if fault(..) else Y` 의 X, `fault(..) and Z` 의 Z (바이트 구간)."""
    from .mutation import _offsets, _span
    src = SUT.read_bytes()
    offs = _offsets(src)
    tree = ast.parse(src)
    calls = lambda n: any(isinstance(x, ast.Call) and getattr(x.func, "id", None) == "fault" for x in ast.walk(n))
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.IfExp) and calls(n.test):
            out.append(_span(offs, n.body.lineno, n.body.col_offset, n.body.end_lineno, n.body.end_col_offset))
        if isinstance(n, ast.BoolOp) and isinstance(n.op, ast.And):
            for i, v in enumerate(n.values[:-1]):
                if calls(v):
                    for w in n.values[i + 1:]:
                        out.append(_span(offs, w.lineno, w.col_offset, w.end_lineno, w.end_col_offset))
    return out


def candidates_in_order(existing: set[tuple], i_dupes: set[tuple]) -> list[dict]:
    """§3-1 #1·#3·#4 적용 + 연산자 상한. Oracle(#2)·#5 는 이후 단계."""
    skip = inserted_lines() | fault_switch_lines()
    spans = fault_switch_spans()
    cnt, out = {}, []
    for g in shuffled():
        rec = {"op": g.op, "func": g.func, "line": g.line, "start": g.start, "end": g.end,
               "original": g.original, "replacement": g.replacement, "context": g.context}
        why = None
        if (any(l in skip for l in range(g.line, g.line + g.original.count("\n") + 1))
                or any(a <= g.start and g.end <= b for a, b in spans)):
            why = "§3-1#1 결함 스위치 코드"
        elif (g.start, g.end, g.replacement) in existing:
            why = "§3-1#3 기존 변형과 동일"
        elif (g.start, g.end, g.replacement) in i_dupes:
            why = "§3-1#4 holdout2 I 결함과 동일"
        elif cnt.get(g.op, 0) >= PER_OP_CAP:
            why = "연산자 상한"
        rec["skip"] = why
        if not why:
            cnt[g.op] = cnt.get(g.op, 0) + 1
        out.append(rec)
    return out
