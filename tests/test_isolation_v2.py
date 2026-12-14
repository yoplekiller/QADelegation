"""GPT 검토 Phase 2-2: 변형 정답·변형 소스·검증 계획이 AI 입력으로 새지 않는지."""
import pytest

from qadf import ROOT
from qadf.agents.planner import REQ_DOC, prompt_info
from qadf.isolation import IsolationError, check_prompt, read_for_ai


@pytest.mark.parametrize("rel", [
    "datasets/ground_truth/mutants.yaml",
    "datasets/ground_truth/faults.yaml",
    "plans/oracle_supplement.yaml",
    "plans/scripted_baseline.yaml",
    "sut/app.py",
    "runs/holdout_log.jsonl",
])
def test_evaluator_files_blocked(rel):
    with pytest.raises(IsolationError):
        read_for_ai(ROOT / rel)


def test_mutant_id_blocked_in_prompt():
    with pytest.raises(IsolationError):
        check_prompt("이 테스트는 M031 을 잡아야 한다")


def test_actual_ai_inputs_are_clean():
    for v in [p.stem.split("_", 1)[1] for p in (ROOT / "qadf" / "prompts").glob("planner_*.md")]:
        text, _ = prompt_info(v)
        check_prompt(text)
    check_prompt(read_for_ai(REQ_DOC))
