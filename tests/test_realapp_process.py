"""6단계 프로세스용 추가분(2026-12-20): 오염 차단 확장, 화면 사전 가리기, 계획 2차 입력, TS 변형 스위치.
네트워크·브라우저·node 없이 돈다."""

import importlib.util
from pathlib import Path

import pytest

from qadf import ROOT, isolation
from qadf.realapp import ts_mutate


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.mark.parametrize("text", ["E01 버그", "O02", "M05", "D07", "F02", "M031"])
def test_real_fault_ids_blocked(text):
    with pytest.raises(isolation.IsolationError):
        isolation.check_prompt(text)


@pytest.mark.parametrize("text", ["EOLMA-01-S2-01", "MGMK-03-S4-05", "2026-03-10", "PM10", "UV 6"])
def test_requirement_ids_and_dates_pass(text):
    isolation.check_prompt(text)


@pytest.mark.parametrize("sub", ["faults", "patches", "oracles", "fixtures"])
def test_ground_truth_dirs_forbidden(sub):
    with pytest.raises(isolation.IsolationError):
        isolation.read_for_ai(ROOT / "realapp" / sub / "eolma.json")


def test_screen_mask_hides_numbers_keeps_placeholders():
    m = _load("realapp_screens")
    assert m.mask("오늘 사용 가능 14,285원") == "오늘 사용 가능 ##,###원"
    line = m.control_line({"tag": "input", "type": None, "id": None, "placeholder": "ex)350,000", "name": ""})
    assert 'placeholder="ex)350,000"' in line
    assert m.control_line({"tag": "button", "role": "button", "name": "AIT"}) is None
    assert m.control_line({"tag": "button", "role": "button", "name": "식비\n12"}) == '- button "식비 ##"'


def test_round2_feedback_has_no_fail_values():
    m = _load("realapp_plan")
    plan = {"tests": [{"id": "T1", "requirement_ids": ["R1"]}, {"id": "T2", "requirement_ids": ["R2"]},
                      {"id": "T3", "requirement_ids": ["R1"]}], "rejected": []}
    results = [{"test_id": "T1", "status": "FAIL", "reason": "x.number eq 0 (실제 10000)"},
               {"test_id": "T2", "status": "BLOCKED", "reason": "ui.click 대상 없음/안 보임: 저장"},
               {"test_id": "T3", "status": "PASS", "reason": "ok"}]
    fb = m.feedback(plan, results, ["R1", "R2", "R3"])
    assert "10000" not in fb and "실패" in fb
    assert "대상 없음" in fb
    assert "다루지 않은 요구사항 id: R3" in fb


def test_ts_switch_wraps_nested_and_keeps_original(tmp_path: Path):
    src = "export function f(a: number, b: number) {\n  return a >= 0 && b < 10;\n}\n"
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "x.ts").write_bytes(src.encode("utf-8"))
    whole = "a >= 0 && b < 10"
    s0 = src.index(whole)
    cands = [
        {"file": "src/x.ts", "start": s0, "end": s0 + len(whole), "op": "LCR", "orig": whole,
         "mutated": "a >= 0 || b < 10", "from": "&&", "to": "||", "op_at": whole.index("&&"), "line": 2},
        {"file": "src/x.ts", "start": s0, "end": s0 + 6, "op": "ROR", "orig": "a >= 0",
         "mutated": "a > 0", "from": ">=", "to": ">", "op_at": 2, "line": 2},
    ]
    for i, c in enumerate(cands, 1):
        c["id"] = f"D{i:02d}"
    out = ts_mutate.apply(tmp_path, cands)["src/x.ts"]
    assert 'import { qadfFault } from "../qadfFaults";' in out
    # 안쪽(D02)이 먼저 감싸지고, 바깥(D01)의 두 갈래 모두 안쪽 스위치를 그대로 품는다
    inner = '(qadfFault("D02") ? (a > 0) : (a >= 0))'
    assert out.count(inner) == 2
    assert f'(qadfFault("D01") ? ({inner} || b < 10) : ({inner} && b < 10))' in out
