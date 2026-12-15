"""Holdout2 기계 생성(G) 결함 — 기존 변형(ROR·CRP·LCR·UOI·AOR)에 없던 연산자 (docs/HOLDOUT2_PREREG.md §2·§3).

연산자
- SDL  상태 변경 문장 1개를 `pass` 로 (STATE·주문·장바구니·세션 값을 바꾸는 대입/증감/pop)
- RVR  오류 코드·상태 문자열을 같은 파일의 다른 값으로 (예: "REFUNDED" → 다음 상태 문자열)
- VAR  같은 종류의 필드 바꿔치기: subtotal↔total, price↔stock, shipping_fee↔discount, user_id↔id, email↔name
- CRL  숫자 상수 큰 변화: ×10, 0 (기존 CRP 는 ±1)
- ARG  함수의 앞 두 위치 인자 순서 바꾸기 (상수 인자 제외)

대상에서 빼는 것(§3-1 #1): 테스트 제어 함수, fault()/reset_state, 초기 데이터(USERS_SEED·PRODUCTS_SEED·COUPONS·PAGE),
fault() 를 부르는 식, fault() 조건 아래에서만 실행되는 문장(죽은 코드).
선정: 후보 전체를 결정적 순서로 나열 → random.Random(SEED).shuffle → 앞에서부터, 연산자별 상한 6개.
정답 확정은 결함별 독립 Oracle 로만 한다(검증용 계획 필터 사용 안 함). 이 파일은 AI 쪽에서 읽지 않는다.
"""

from __future__ import annotations

import ast
import random
from dataclasses import dataclass, asdict

from .mutation import SUT, SKIP_FUNCS, POLICY_CONSTS, _offsets, _span, _calls_fault

SEED = 20261215
PER_OP_CAP = 6
TARGET = 20
FIELD_PAIRS = {"subtotal": "total", "total": "subtotal", "price": "stock", "stock": "price",
               "shipping_fee": "discount", "discount": "shipping_fee", "user_id": "id",
               "email": "name", "name": "email"}
STATUS_WORDS = ["PAID", "PREPARING", "SHIPPING", "DELIVERED", "CANCELED", "APPROVED", "REFUNDED"]


@dataclass
class G:
    id: str
    op: str
    func: str
    line: int
    start: int
    end: int
    original: str
    replacement: str
    context: str


def _parents(tree):
    par = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            par[c] = n
    return par


def _under_fault(node, par) -> bool:
    """fault() 조건의 if 본문 안(= 결함 켜야만 실행)이면 True. else 쪽(정상 경로)은 False."""
    cur = node
    while cur in par:
        p = par[cur]
        if isinstance(p, ast.If) and _calls_fault(p.test) and cur in p.body:
            return True
        cur = p
    return False


def _is_state_target(t) -> bool:
    # STATE[...][...] / o["..."] / cart[...] / STATE["next_order"] 같은 저장 값
    return isinstance(t, ast.Subscript)


def candidates(src_path=SUT) -> list[G]:
    src = src_path.read_bytes()
    offs = _offsets(src)
    tree = ast.parse(src)
    par = _parents(tree)
    lines = src.decode("utf-8").splitlines()
    text = src.decode("utf-8")
    found = []

    def add(op, func, node, s, e, repl):
        orig = src[s:e].decode("utf-8")
        if orig != repl:
            found.append((op, func, node.lineno, s, e, orig, repl))

    # 결함 스위치 안의 코드(I 결함 등)는 후보 집합에도 영향을 주지 않게 제외
    codes = sorted({n.args[1].value for n in ast.walk(tree) if isinstance(n, ast.Call)
                    and getattr(n.func, "id", None) == "ApiError" and len(n.args) >= 2
                    and isinstance(n.args[1], ast.Constant) and isinstance(n.args[1].value, str)
                    and not _under_fault(n, par)})

    # CRL — 정책 상수
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", None) in POLICY_CONSTS:
            v = node.value
            s, e = _span(offs, v.lineno, v.col_offset, v.end_lineno, v.end_col_offset)
            for r in (v.value * 10, 0):
                add("CRL", node.targets[0].id, v, s, e, repr(r))

    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) or fn.name in SKIP_FUNCS:
            continue
        for node in ast.walk(fn):
            if _under_fault(node, par):
                continue
            # SDL
            if isinstance(node, (ast.Assign, ast.AugAssign)) and not _calls_fault(node):
                tg = node.targets if isinstance(node, ast.Assign) else [node.target]
                if all(_is_state_target(t) for t in tg):
                    s, e = _span(offs, node.lineno, node.col_offset, node.end_lineno, node.end_col_offset)
                    add("SDL", fn.name, node, s, e, "pass")
            elif (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                  and isinstance(node.value.func, ast.Attribute) and node.value.func.attr == "pop"
                  and not _calls_fault(node)):
                s, e = _span(offs, node.lineno, node.col_offset, node.end_lineno, node.end_col_offset)
                add("SDL", fn.name, node, s, e, "pass")
            # RVR
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "ApiError" and len(node.args) >= 2:
                c = node.args[1]
                if isinstance(c, ast.Constant) and c.value in codes:
                    s, e = _span(offs, c.lineno, c.col_offset, c.end_lineno, c.end_col_offset)
                    nxt = codes[(codes.index(c.value) + 1) % len(codes)]
                    add("RVR", fn.name, c, s, e, repr(nxt).replace("'", '"'))
            if (isinstance(node, ast.Constant) and node.value in STATUS_WORDS
                    and not isinstance(par.get(node), (ast.Compare, ast.Set))
                    and not (isinstance(par.get(node), ast.Dict) and node in par[node].keys)):
                s, e = _span(offs, node.lineno, node.col_offset, node.end_lineno, node.end_col_offset)
                nxt = STATUS_WORDS[(STATUS_WORDS.index(node.value) + 1) % len(STATUS_WORDS)]
                add("RVR", fn.name, node, s, e, f'"{nxt}"')
            # VAR — 읽기 위치의 필드 이름만(대입 대상은 SDL 이 다룸)
            if (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load)
                    and isinstance(node.slice, ast.Constant) and node.slice.value in FIELD_PAIRS):
                c = node.slice
                s, e = _span(offs, c.lineno, c.col_offset, c.end_lineno, c.end_col_offset)
                add("VAR", fn.name, c, s, e, f'"{FIELD_PAIRS[c.value]}"')
            # CRL — 함수 안 비교·연산의 정수 상수
            if isinstance(node, (ast.Compare, ast.BinOp)) and not _calls_fault(node):
                for c in ast.iter_child_nodes(node):
                    if isinstance(c, ast.Constant) and type(c.value) is int and c.value not in (0,):
                        s, e = _span(offs, c.lineno, c.col_offset, c.end_lineno, c.end_col_offset)
                        for r in (c.value * 10, 0):
                            add("CRL", fn.name, c, s, e, str(r))
            # ARG
            if isinstance(node, ast.Call) and len(node.args) >= 2 and not _calls_fault(node):
                a0, a1 = node.args[0], node.args[1]
                if not isinstance(a0, ast.Constant) and not isinstance(a1, ast.Constant):
                    s0, e0 = _span(offs, a0.lineno, a0.col_offset, a0.end_lineno, a0.end_col_offset)
                    s1, e1 = _span(offs, a1.lineno, a1.col_offset, a1.end_lineno, a1.end_col_offset)
                    t0, t1 = src[s0:e0].decode(), src[s1:e1].decode()
                    mid = src[e0:s1].decode()
                    add("ARG", fn.name, node, s0, e1, t1 + mid + t0)

    seen, out = set(), []
    for op, func, line, s, e, orig, repl in sorted(found, key=lambda x: (x[3], x[4], x[0], x[6])):
        if (s, e, repl) in seen:
            continue
        seen.add((s, e, repl))
        out.append(G("", op, func, line, s, e, orig, repl, lines[line - 1].strip()))
    for g in out:
        compile(text[:0] + (src[:g.start] + g.replacement.encode() + src[g.end:]).decode(), "<g>", "exec")
    return out


def shuffled(src_path=SUT) -> list[G]:
    """seed 고정 순서. 채택·대체는 이 순서대로(§3-2). 연산자 상한은 채택 단계에서 적용."""
    c = candidates(src_path)
    random.Random(SEED).shuffle(c)
    return c


def as_dicts(gs: list[G]) -> list[dict]:
    return [asdict(g) for g in gs]
