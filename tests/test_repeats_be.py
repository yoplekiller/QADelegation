"""반복 유형 B(데이터 동치 치환)·E(릴리스) 단위 테스트."""
import random

from qadf.datavary import equivalent, vary_test
from qadf.evaluate.repeats import compare_ab, needed_repeats
from qadf.mutation import apply_many
from qadf.releases import load_releases


def test_equivalent_preserves_length_and_class():
    rng = random.Random(1)
    for s in ["Password123!", "홍길동", "pw_min@test.com", "ab cd", "일이삼사오육칠팔구십일이삼사오육칠팔구십일"]:
        t = equivalent(s, rng)
        assert len(t) == len(s)
        for a, b in zip(s, t):
            assert (a.isdigit(), a.isupper(), a.islower(), "가" <= a <= "힣") == (b.isdigit(), b.isupper(), b.islower(), "가" <= b <= "힣")
            if not a.isalnum():
                assert a == b
    assert equivalent("x1@test.com", rng).endswith("@test.com")


def test_vary_keeps_fixtures_and_consistency():
    t = {"id": "T", "requirement_ids": ["REQ-AUTH-03"], "steps": [
        {"action": "http", "method": "POST", "path": "/api/signup", "json": {"email": "dup@test.com", "password": "Abcd1234!", "name": "홍길동"}},
        {"action": "http", "method": "POST", "path": "/api/signup", "json": {"email": "dup@test.com", "password": "Abcd1234!", "name": "홍길동"}, "save": "r"},
        {"action": "http", "method": "POST", "path": "/api/signup", "json": {"email": "buyer1@test.com", "password": "Passw0rd!", "name": "구매"}},
        {"action": "assert", "kind": "eq", "target": "r.json.name", "expected": "홍길동"}]}
    fixed = {"buyer1@test.com", "Passw0rd!"}
    t2, m = vary_test(t, 7, fixed)
    s = t2["steps"]
    assert s[0]["json"] == s[1]["json"] and s[0]["json"]["email"] != "dup@test.com"     # 중복 가입 일관성
    assert s[2]["json"]["email"] == "buyer1@test.com" and s[2]["json"]["password"] == "Passw0rd!"  # 고정 데이터 유지
    assert s[3]["expected"] == s[1]["json"]["name"] and s[3]["target"] == "r.json.name"  # 기대값도 같이 치환
    assert vary_test(t, 7, fixed)[0] == t2                                               # seed 재현


def test_releases_apply_and_compile():
    rs = {r["id"]: r for r in load_releases()}
    assert set(rs) == {"E1", "E2", "E3", "E4", "E5"}
    for r in rs.values():
        apply_many(r["components"])
    assert rs["E1"]["regressions"] == [] and rs["E4"]["prev"] == "E2"


def test_repeat_recommendation():
    assert needed_repeats(1.0) == 1 and needed_repeats(0) is None and needed_repeats(0.5) == 5
    r = compare_ab({"F1": [True] * 3, "F2": [False] * 3, "F3": [True] * 3},
                   {"F1": [True] * 5, "F2": [False] * 5, "F3": [True, False, True, True, False]})
    assert r["data_dependent"] == {"F3": {"A": "ALWAYS", "B": "SOMETIMES", "A_hits": "3/3", "B_hits": "3/5"}}
    assert r["repeat_recommendation"]["never_detected"] == ["F2"]
    # F3 는 A·B 분류가 달라 데이터 의존 → B(3/5)만으로 계산
    assert r["repeat_recommendation"]["max_n_for_95"] == needed_repeats(3 / 5)


def test_data_dependent_fault_uses_b_only_for_recommendation():
    from qadf.evaluate.repeats import compare_ab
    r = compare_ab({"D": [False] * 3, "X": [True, False, True]}, {"D": [True] * 5, "X": [True, True, False]})
    rr = r["repeat_recommendation"]
    assert "D" in r["data_dependent"] and rr["needs_data_variation"] == ["D"]
    assert "D" not in rr["per_fault"]                      # B 기준 p=1 → 추가 반복 불필요
    assert rr["per_fault"]["X"]["basis"] == "A+B"
