"""Mutation 기반 결함 생성 (명세 §18).

sut/app.py 의 기능 코드에 '한 곳만 바꾼' 변형(mutant)을 만든다. 기존 결함 스위치(fault 호출)·테스트 제어
엔드포인트·초기 데이터는 건드리지 않는다.

연산자
- ROR  관계 연산자: < ↔ <=, > ↔ >=, == ↔ !=            (경계·조건 결함)
- CRP  상수 ±1 (비교식 안의 정수, 정책 상수)              (off-by-one·정책 값 결함)
- LCR  and ↔ or                                          (조건 결합 결함)
- UOI  not 제거                                           (조건 반전 — 권한·검증 누락 등)
- AOR  + ↔ -                                              (계산 결함)

정답(Ground Truth) 확정은 `verify`(검증용 테스트 묶음으로 clean 과 동작이 다른지 확인)에서 한다.
동작 차이가 관측되지 않은 변형은 '동등 변형 또는 관측 불가'로 보고 평가에서 제외한다.
이 파일은 결함 위치를 알고 있으므로 AI 쪽(qadf/agents, prompts)에서 읽지 않는다(격리 대상 경로와 별개로 코드 규칙).
"""

from __future__ import annotations

import ast
import hashlib
from dataclasses import dataclass, asdict
from pathlib import Path

from . import ROOT

SUT = ROOT / "sut" / "app.py"
SKIP_FUNCS = {"fault", "reset_state", "now", "err", "_api_error", "api_reset", "api_clock", "api_carrier",
              "health", "__init__"}
POLICY_CONSTS = {"SESSION_TTL", "LOCK_AFTER", "FREE_SHIP_MIN", "SHIP_FEE", "CARRIER_TIMEOUT"}
ROR = {ast.Lt: ("<", "<="), ast.LtE: ("<=", "<"), ast.Gt: (">", ">="), ast.GtE: (">=", ">"),
       ast.Eq: ("==", "!="), ast.NotEq: ("!=", "==")}
AOR = {ast.Add: ("+", "-"), ast.Sub: ("-", "+")}


@dataclass
class Mutant:
    id: str
    op: str
    func: str
    line: int
    start: int          # 바이트 오프셋(UTF-8)
    end: int
    original: str
    replacement: str
    context: str        # 바뀐 줄 (사람 확인용)


def _offsets(src: bytes) -> list[int]:
    offs, pos = [0], 0
    for line in src.split(b"\n"):
        pos += len(line) + 1
        offs.append(pos)
    return offs


def _calls_fault(node) -> bool:
    return any(isinstance(n, ast.Call) and getattr(n.func, "id", None) == "fault" for n in ast.walk(node))


def _span(offs, a_line, a_col, b_line, b_col):
    return offs[a_line - 1] + a_col, offs[b_line - 1] + b_col


def generate(src_path: Path = SUT) -> list[Mutant]:
    src = src_path.read_bytes()
    offs = _offsets(src)
    tree = ast.parse(src)
    lines = src.decode("utf-8").splitlines()
    found: list[tuple] = []

    def add(op, func, node_line, start, end, repl):
        orig = src[start:end].decode("utf-8")
        if orig == repl:
            return
        found.append((op, func, node_line, start, end, orig, repl))

    # 정책 상수(모듈 수준)
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", None) in POLICY_CONSTS:
            v = node.value
            if isinstance(v, ast.Constant) and isinstance(v.value, (int, float)) and not isinstance(v.value, bool):
                s, e = _span(offs, v.lineno, v.col_offset, v.end_lineno, v.end_col_offset)
                step = 1 if isinstance(v.value, int) else 0.5
                for d in (step, -step):
                    add("CRP", node.targets[0].id, v.lineno, s, e, repr(v.value + d))

    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) or fn.name in SKIP_FUNCS:
            continue
        for node in ast.walk(fn):
            if isinstance(node, ast.Compare) and not _calls_fault(node):
                prev = node.left
                for op, comp in zip(node.ops, node.comparators):
                    if type(op) in ROR:
                        a, b = ROR[type(op)]
                        s, e = _span(offs, prev.end_lineno, prev.end_col_offset, comp.lineno, comp.col_offset)
                        seg = src[s:e].decode("utf-8")
                        i = seg.find(a)
                        if i >= 0:
                            bs = s + len(seg[:i].encode("utf-8"))
                            add("ROR", fn.name, node.lineno, bs, bs + len(a), b)
                    prev = comp
                for c in [node.left, *node.comparators]:
                    if isinstance(c, ast.Constant) and type(c.value) is int and abs(c.value) <= 100:
                        s, e = _span(offs, c.lineno, c.col_offset, c.end_lineno, c.end_col_offset)
                        for d in (1, -1):
                            add("CRP", fn.name, c.lineno, s, e, str(c.value + d))
            elif isinstance(node, ast.BoolOp) and not _calls_fault(node):
                a, b = ("and", "or") if isinstance(node.op, ast.And) else ("or", "and")
                v0, v1 = node.values[0], node.values[1]
                s, e = _span(offs, v0.end_lineno, v0.end_col_offset, v1.lineno, v1.col_offset)
                seg = src[s:e].decode("utf-8")
                i = seg.find(a)
                if i >= 0:
                    bs = s + len(seg[:i].encode("utf-8"))
                    add("LCR", fn.name, node.lineno, bs, bs + len(a), b)
            elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not) and not _calls_fault(node):
                s = offs[node.lineno - 1] + node.col_offset
                e = s + 3                                   # 'not'
                while src[e:e + 1] == b" ":
                    e += 1                                  # 괄호는 남기고 'not ' 만 제거
                add("UOI", fn.name, node.lineno, s, e, "")
            elif isinstance(node, ast.BinOp) and type(node.op) in AOR and not _calls_fault(node):
                if any(isinstance(x, ast.Constant) and isinstance(x.value, str) for x in (node.left, node.right)):
                    continue
                if isinstance(node.left, ast.JoinedStr) or isinstance(node.right, ast.JoinedStr):
                    continue
                a, b = AOR[type(node.op)]
                s, e = _span(offs, node.left.end_lineno, node.left.end_col_offset, node.right.lineno, node.right.col_offset)
                seg = src[s:e].decode("utf-8")
                i = seg.find(a)
                if i >= 0:
                    bs = s + len(seg[:i].encode("utf-8"))
                    add("AOR", fn.name, node.lineno, bs, bs + len(a), b)

    seen, out = set(), []
    for op, func, line, s, e, orig, repl in sorted(found, key=lambda x: (x[3], x[0], x[6])):
        if (s, e, repl) in seen:
            continue
        seen.add((s, e, repl))
        out.append(Mutant(f"M{len(out) + 1:03d}", op, func, line, s, e, orig, repl, lines[line - 1].strip()))
    return out


def apply(m: dict | Mutant, src_path: Path = SUT) -> str:
    m = asdict(m) if isinstance(m, Mutant) else m
    src = src_path.read_bytes()
    assert src[m["start"]:m["end"]].decode("utf-8") == m["original"], f"{m['id']}: 원본이 바뀜 — 변형 재생성 필요"
    new = src[:m["start"]] + m["replacement"].encode("utf-8") + src[m["end"]:]
    text = new.decode("utf-8")
    compile(text, f"<{m['id']}>", "exec")
    return text


def source_sha() -> str:
    return hashlib.sha256(SUT.read_bytes()).hexdigest()[:16]


def split_for(mid: str, holdout_share: float = 0.4) -> str:
    h = int(hashlib.sha256(f"qadf-split:{mid}".encode()).hexdigest(), 16) % 1000
    return "holdout" if h < holdout_share * 1000 else "dev"


def apply_many(ms: list[dict], src_path: Path = SUT) -> str:
    """여러 변형을 한 소스에 적용(반복 유형 E 릴리스). 위치가 겹치면 거부."""
    src = src_path.read_bytes()
    ms = sorted(ms, key=lambda x: x["start"], reverse=True)
    for a, b in zip(ms, ms[1:]):
        if b["end"] > a["start"]:
            raise ValueError(f"변형 위치 겹침: {b['id']} / {a['id']}")
    for x in ms:
        assert src[x["start"]:x["end"]].decode("utf-8") == x["original"], f"{x['id']}: 원본이 바뀜"
        src = src[:x["start"]] + x["replacement"].encode("utf-8") + src[x["end"]:]
    text = src.decode("utf-8")
    compile(text, "<release>", "exec")
    return text


def write_mutant_app(m: dict, base: Path) -> Path:
    d = base / m["id"]
    d.mkdir(parents=True, exist_ok=True)
    code = apply_many(m["components"]) if m.get("components") is not None else apply(m)
    (d / "mutant_app.py").write_text(code, encoding="utf-8")
    return d


# ---- 메타데이터(GPT 검토 Phase 2-1). 정답 라벨(verified·requirement_ids·severity·split)은 바꾸지 않는다 ----
ROOT_CAUSE = {"ROR": "wrong_comparison", "CRP": "wrong_constant", "LCR": "wrong_logic_operator",
              "UOI": "missing_negation", "AOR": "wrong_arithmetic"}
# 검증 계획으로 관측 안 된 5개의 제외 사유 — 작성자 분석(추정). 실제 관측 불가 여부는 증명되지 않음
EXCLUSION_ANALYSIS = {
    "M005": "무료배송 기준 30000→29999. 상품 가격이 100원 단위라 소계 29,999원을 만들 수 없음 → 사실상 동등 변형(추정)",
    "M016": "세션 만료 > → >=. 정확히 1800.0초일 때만 차이. 검증 계획은 1800.5초만 봄 → 현재 계획으로 관측 못 함(관측 불가 아님)",
    "M045": "F02 결함 스위치가 꺼져 있으면 실행 안 되는 분기 → 죽은 코드(평가 대상 아님)",
    "M065": "쿠폰 최소주문 < → <=. 소계가 정확히 최소주문액일 때만 차이. 검증 계획이 그 조합을 안 만듦(추정)",
    "M067": "H08 결함 스위치 뒤 분기 → 죽은 코드",
}


def annotate(data: dict, dataset_version: str = "mut-v1") -> dict:
    from collections import defaultdict

    fam_splits = defaultdict(set)
    for m in data["mutants"]:
        if m.get("verified"):
            fam_splits[f"LOC-{m['func']}-L{m['line']}"].add(m["split"])
    for m in data["mutants"]:
        fam = f"LOC-{m['func']}-L{m['line']}"
        m.setdefault("defect_id", m["id"])
        m["defect_family_id"] = fam
        m["mutation_location"] = f"sut/app.py:{m['line']} ({m['func']})"
        m["mutation_operator"] = m["op"]
        m["root_cause_type"] = ROOT_CAUSE.get(m["op"], "unknown")
        m["feature_category"] = m.get("area", "unknown")
        m["dataset_version"] = dataset_version
        m["observability"] = "OBSERVED_BY_ORACLE" if m.get("verified") else "NOT_OBSERVED_BY_ORACLE"
        m["ground_truth_source"] = "oracle_run: scripted_baseline + oracle_supplement (작성자 계획)"
        m["family_split_conflict"] = bool(m.get("verified")) and len(fam_splits[fam]) > 1
        if m["id"] in EXCLUSION_ANALYSIS:
            m["exclusion_analysis"] = EXCLUSION_ANALYSIS[m["id"]] + " [작성자 분석, 미확정]"
    return data


def rebase_offsets(old: bytes, new: bytes, items: list[dict]) -> int:
    """SUT 에 코드를 '끼워 넣기만' 했을 때 변형 위치(start/end)를 옮긴다. ID·라벨은 그대로.
    기존 바이트를 지우거나 바꾼 편집이면 거부한다(변형 재생성 필요). 옮긴 뒤 원본 텍스트 일치를 검증.
    반환: 위치가 바뀐 항목 수."""
    import difflib

    ops = difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
    if any(t in ("delete", "replace") for t, *_ in ops):
        raise ValueError("삽입 외 변경이 있음 — rebase 불가, `qadf mutants generate` 필요")
    ins = [(i1, j2 - j1) for t, i1, i2, j1, j2 in ops if t == "insert"]

    def shift(pos: int, is_end: bool) -> int:
        # 시작 위치는 같은 지점 삽입 뒤로, 끝 위치는 같은 지점 삽입 앞에 머문다
        return pos + sum(n for p, n in ins if p < pos or (p == pos and not is_end))

    moved = 0
    for m in items:
        s, e = shift(m["start"], False), shift(m["end"], True)
        if any(m["start"] < p < m["end"] for p, _ in ins):
            raise ValueError(f"{m.get('id')}: 변형 구간 안에 삽입됨")
        if new[s:e].decode("utf-8") != m["original"]:
            raise ValueError(f"{m.get('id')}: 옮긴 위치의 원본 불일치")
        moved += (s, e) != (m["start"], m["end"])
        m["start"], m["end"] = s, e
    return moved
