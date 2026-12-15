from qadf.mutation2 import candidates, shuffled, SEED


def test_candidates_skip_fault_branches_and_compile():
    c = candidates()
    assert c, "후보가 있어야 함"
    assert {g.op for g in c} <= {"SDL", "RVR", "VAR", "CRL", "ARG"}
    for g in c:
        assert "fault(" not in g.original
        assert "SEED" not in g.context        # 초기 데이터 제외


def test_shuffle_is_deterministic():
    a = [(g.start, g.replacement) for g in shuffled()]
    b = [(g.start, g.replacement) for g in shuffled()]
    assert a == b and SEED == 20261215
