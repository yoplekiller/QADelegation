"""전체 파이프라인 통합 테스트(mock LLM). 결과는 MOCK 으로 표시되어야 한다."""

import json

from qadf import ROOT
from qadf.cli import main


def test_mock_pipeline_end_to_end(tmp_path, capsys):
    plan = tmp_path / "mock_plan.json"
    main(["plan", "--provider", "mock", "--out", str(plan)])
    p = json.loads(plan.read_text(encoding="utf-8"))
    assert p["meta"]["is_mock"] is True
    assert len(p["tests"]) == 3 and len(p["rejected"]) == 1  # 알 수 없는 action 은 거부·기록
    assert p["skipped"][0]["requirement_id"] == "REQ-UX-01"

    run_id = "pytest-mock-run"
    run_dir = ROOT / "runs" / run_id
    try:
        main(["run", "--plan", str(plan), "--split", "dev", "--repeats", "1", "--variants", "clean,F01,F02",
              "--run-id", run_id])
        out = tmp_path / "report"
        main(["report", "--runs", str(run_dir), "--out", str(out)])
        rep = json.loads((out / "report.json").read_text(encoding="utf-8"))
        ev = rep["evaluation"]
        assert ev["is_mock"] and ev["label"].startswith("MOCK")
        assert ev["per_fault"]["F01"]["detected"] == 1
        # TC-M-02 는 기대값이 틀림 → 정상 버전에서 FAIL(오탐), F02 탐지로 인정 안 함
        assert "TC-M-02" in ev["clean_failing_tests"]
        assert ev["per_fault"]["F02"]["detected"] == 0
        assert ev["overall"]["false_positive_rate"] > 0
        lv = {c["test_id"]: c for c in rep["delegation"]}
        assert lv["TC-M-03"]["level"] == 4  # 검증 기준 없음
        assert any(f["rule"] == "false_positive_in_clean" for f in lv["TC-M-02"]["forced"])
        assert ev["confidence_calibration"]["n_wrong"] == 1
        for f in ("report.md", "dashboard.html", "delegation.csv", "metrics_by_area.csv", "experiment.csv"):
            assert (out / f).exists()
        assert "MOCK" in (out / "report.md").read_text(encoding="utf-8")
    finally:
        import shutil

        shutil.rmtree(run_dir, ignore_errors=True)
