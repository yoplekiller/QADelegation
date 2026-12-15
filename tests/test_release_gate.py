import json

from qadf import releases as rl


def _write(run, variant, statuses):
    d = run / "variants" / variant / "r1"
    d.mkdir(parents=True)
    res = [{"test_id": t, "status": s, "requirement_ids": [q]} for t, (q, s) in statuses.items()]
    (d / "results.json").write_text(json.dumps({"variant": variant, "repeat": 1, "results": res}), encoding="utf-8")


def test_gate_holds_on_blocked_and_flags_unjudged(tmp_path, monkeypatch):
    rels = [{"id": "R1", "title": "리팩터링", "prev": "clean", "refactors": ["x"], "regressions": [], "requirement_ids": []},
            {"id": "R2", "title": "로그인 회귀가 가림", "prev": "clean", "refactors": [], "requirement_ids": ["REQ-A", "REQ-B"],
             "regressions": [{"id": "MA", "requirement_ids": ["REQ-A"], "severity": "high"},
                             {"id": "MB", "requirement_ids": ["REQ-B"], "severity": "high"}]}]
    monkeypatch.setattr(rl, "load_releases", lambda: rels)
    _write(tmp_path, "clean", {"T1": ("REQ-A", "PASS"), "T2": ("REQ-B", "PASS"), "T3": ("REQ-C", "PASS")})
    _write(tmp_path, "R1", {"T1": ("REQ-A", "PASS"), "T2": ("REQ-B", "PASS"), "T3": ("REQ-C", "PASS")})
    _write(tmp_path, "R2", {"T1": ("REQ-A", "FAIL"), "T2": ("REQ-B", "BLOCKED"), "T3": ("REQ-C", "PASS")})
    out = {r["release"]: r["gate"] for r in rl.evaluate(tmp_path)["releases"]}
    assert out["R1"]["verdict"] == "통과" and out["R1"]["correct"]
    g = out["R2"]
    assert g["verdict"] == "보류" and g["correct"]
    assert g["unjudged_requirements"] == ["REQ-B"]
    assert g["missed_but_flagged_unjudged"] == ["MB"]   # 엄격 기준으로 놓친 MB 가 '판정 불가'로 드러남
