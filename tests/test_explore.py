from collections import Counter

from qadf.dsl import validate_plan
from qadf.explore import N_WALKS, SEED, generate, shipping, weaken


def test_valid_and_deterministic():
    p = generate()
    tests, problems = validate_plan(p)
    assert not problems and len(tests) == N_WALKS
    assert generate() == p
    assert generate(seed=SEED + 1) != p


def test_reads_no_ground_truth():
    src = open("qadf/explore.py", encoding="utf-8").read()
    assert "faults.yaml" not in src.split('"""', 2)[2] and "sut/" not in src.split('"""', 2)[2]


def test_shipping_rule_from_spec():
    assert shipping(0) == 0 and shipping(29999) == 3000 and shipping(30000) == 0


def test_every_http_step_is_checked():
    for t in generate()["tests"]:
        steps = t["steps"]
        for i, s in enumerate(steps):
            if s["action"] == "http":
                nxt = [x for x in steps[i + 1:i + 3] if x["action"] == "assert"]
                assert nxt and nxt[0]["target"].startswith(s["save"] + "."), (t["id"], s)


def test_action_mix_covers_state_flow():
    titles = " ".join(t["title"] for t in generate()["tests"])
    c = Counter(titles.replace(":", "→").split("→"))
    for a in ("add", "order", "cancel", "admin", "clock", "badlogin", "logout", "search", "stock", "signup"):
        assert any(k.strip() == a for k in c), a


def test_weak_keeps_requests_drops_model_asserts():
    p = generate()
    w = weaken(p)
    for a, b in zip(p["tests"], w["tests"]):
        ha = [s for s in a["steps"] if s["action"] == "http"]
        hb = [s for s in b["steps"] if s["action"] == "http"]
        assert ha == hb
        asserts = [s for s in b["steps"] if s["action"] == "assert"]
        assert len(asserts) == len(hb) and all(s["kind"] == "ne" and s["expected"] == 500 for s in asserts)


def test_every_assert_tagged_with_action_requirements():
    for t in generate()["tests"]:
        for s in t["steps"]:
            if s["action"] == "assert":
                assert s.get("reqs") and set(s["reqs"]) <= set(t["requirement_ids"]) | {"REQ-AUTH-04"}, (t["id"], s)
