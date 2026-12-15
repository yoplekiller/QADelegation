from qadf.report.holdout2 import ai_outcome, detect, mcnemar

F = {"X": {"requirement_ids": ["REQ-A"]}, "Y": {"requirement_ids": ["REQ-B"]}}


def row(v, rep, t, st, reqs):
    return {"variant": v, "repeat": rep, "test_id": t, "status": st, "requirement_ids": reqs}


def test_detect_subset_and_false_pass():
    rows = [row("clean", k, t, "PASS", r) for k in (1, 2, 3) for t, r in (("A1", ["REQ-A"]), ("R1", ["REQ-B"]))]
    rows += [row("X", k, "A1", "FAIL", ["REQ-A"]) for k in (1, 2, 3)] + [row("X", k, "R1", "PASS", ["REQ-B"]) for k in (1, 2, 3)]
    rows += [row("Y", k, "A1", "PASS", ["REQ-A"]) for k in (1, 2, 3)] + [row("Y", k, "R1", "FAIL", ["REQ-B"]) for k in (1, 2, 3)]
    assert detect(rows, F) == {"X": True, "Y": True}
    assert detect(rows, F, {"A1"}) == {"X": True, "Y": False}
    assert ai_outcome(rows, F, {"A1"}) == {"X": "DETECTED", "Y": "NOT_COVERED"}


def test_mcnemar():
    a = {"1": True, "2": False, "3": False}
    b = {"1": True, "2": True, "3": True}
    r = mcnemar(a, b)
    assert r["only_first"] == 0 and r["only_second"] == 2 and r["p_exact"] == 0.5
