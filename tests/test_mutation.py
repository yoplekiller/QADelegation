"""Mutation 결함 생성기: 생성·적용·격리·분할 규칙."""

import ast

import pytest

from qadf import ROOT
from qadf.isolation import IsolationError, read_for_ai
from qadf.mutation import SUT, apply, generate, split_for


@pytest.fixture(scope="module")
def mutants():
    return generate()


def test_every_mutant_compiles_and_changes_exactly_one_spot(mutants):
    base = SUT.read_text(encoding="utf-8")
    assert len(mutants) >= 50
    for m in mutants:
        new = apply(m)
        ast.parse(new)
        assert new != base
        assert len(new) - len(base) == len(m.replacement) - len(m.original)


def test_existing_fault_switches_and_test_endpoints_untouched(mutants):
    src = SUT.read_bytes()
    for m in mutants:
        line = src.decode("utf-8").splitlines()[m.line - 1]
        assert m.func not in {"fault", "api_reset", "api_clock", "api_carrier", "reset_state"}
        # fault(...) 호출 자체를 바꾸는 변형은 없다
        assert "fault(" not in m.original


def test_not_removal_keeps_parentheses(mutants):
    m = next(x for x in mutants if x.op == "UOI" and "len(body.password)" in x.context)
    new_line = apply(m).splitlines()[m.line - 1]
    assert "if (min_len <= len(body.password) <= 20):" in new_line


def test_policy_constant_off_by_one_present(mutants):
    ids = {(m.func, m.replacement) for m in mutants if m.op == "CRP"}
    assert ("FREE_SHIP_MIN", "30001") in ids and ("LOCK_AFTER", "4") in ids


def test_split_is_deterministic():
    assert split_for("M001") == split_for("M001")
    shares = [split_for(f"M{i:03d}") for i in range(1, 201)]
    assert 0.25 < shares.count("holdout") / 200 < 0.55


def test_ground_truth_and_mutation_code_hidden_from_ai():
    for p in (ROOT / "datasets" / "ground_truth" / "mutants.yaml", ROOT / "qadf" / "mutation.py",
              ROOT / "sut" / "app.py"):
        with pytest.raises(IsolationError):
            read_for_ai(p)


def test_rebase_offsets_insert_only():
    import pytest
    from qadf.mutation import rebase_offsets
    old = b"a = 1\nb = 2\n"
    new = b"import z\na = 1\nx = 0\nb = 2\n"
    ms = [{"id": "A", "start": 4, "end": 5, "original": "1"}, {"id": "B", "start": 10, "end": 11, "original": "2"}]
    assert rebase_offsets(old, new, ms) == 2
    assert [new[m["start"]:m["end"]] for m in ms] == [b"1", b"2"]
    with pytest.raises(ValueError):
        rebase_offsets(old, b"a = 9\nb = 2\n", [{"id": "C", "start": 4, "end": 5, "original": "1"}])
