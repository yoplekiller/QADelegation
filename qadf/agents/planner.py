"""Test Planner Agent.

- scripted: 저장된 계획 파일을 그대로 읽는다(AI 아님, 기준선).
- llm: 요구사항 문서(허용 폴더)만 보고 계획을 생성한다. Ground Truth는 isolation 모듈이 차단.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import yaml

from .. import ROOT
from ..dsl import validate_plan
from ..isolation import read_for_ai

REQ_DOC = ROOT / "datasets" / "requirements" / "shop_requirements.md"
PROMPTS = ROOT / "qadf" / "prompts"


def prompt_info(version: str) -> tuple[str, str]:
    text = read_for_ai(PROMPTS / f"planner_{version}.md")
    return text, hashlib.sha256(text.encode()).hexdigest()[:12]


def load_scripted(path: Path) -> dict:
    plan = yaml.safe_load(path.read_text(encoding="utf-8"))
    tests, problems = validate_plan(plan)
    return {"meta": plan.get("meta", {}) | {"planner": "scripted", "source": str(path)},
            "tests": tests, "rejected": problems, "skipped": []}


def _extract_json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("JSON 없음")
    return json.loads(m.group(0))


def plan_with_llm(provider, prompt_version: str = "v1") -> dict:
    system, phash = prompt_info(prompt_version)
    req = read_for_ai(REQ_DOC)
    r = provider.complete(system, "요구사항 문서:\n\n" + req, purpose="plan")
    try:
        raw = _extract_json(r.text)
    except ValueError as e:
        raw = {"tests": [], "parse_error": str(e)}
    tests, problems = validate_plan(raw)
    return {"meta": {"planner": "llm", "provider": r.provider, "model": r.model, "prompt_version": prompt_version,
                     "prompt_sha": phash, "is_mock": r.is_mock, "input_tokens": r.input_tokens,
                     "output_tokens": r.output_tokens, "cost_usd": r.cost_usd, "latency_s": r.latency_s},
            "tests": tests, "rejected": problems, "skipped": raw.get("skipped", []),
            "parse_error": raw.get("parse_error"),
            # 원문은 CLI 가 별도 파일(.raw.txt)로 저장한다. 파싱 실패 원인 분석용(재호출 없이)
            "raw_text": r.text}


# ---------------------------------------------------------------------------
# 실제 앱(페이즈 R) 화면 테스트 계획 — 기획서 + 요구사항 목록 + 화면 사전만 입력(전부 read_for_ai)
from ..isolation import SPEC_DIR, wrap_untrusted  # noqa: E402

REALAPP_DIR = ROOT / "realapp"


def ui_inputs(app: str) -> str:
    app = app.upper()
    specs = sorted(SPEC_DIR.glob(f"SPEC-{app}-*.md"))
    if not specs:
        raise FileNotFoundError(f"기획서 없음: {SPEC_DIR}/SPEC-{app}-*.md")
    reqs = json.loads(read_for_ai(REALAPP_DIR / "requirements" / f"{app.lower()}.json"))["requirements"]
    parts = ["# 기획서\n"] + [read_for_ai(p) for p in specs]
    parts += ["\n# 요구사항 목록 (id: 원문)\n", "\n".join(f"{r['id']}: {r['text']}" for r in reqs)]
    parts += ["\n", read_for_ai(REALAPP_DIR / "ai_inputs" / f"{app.lower()}_screens.md")]
    data = REALAPP_DIR / "ai_inputs" / f"{app.lower()}_test_data.md"   # 외부 API 고정 응답 값(있는 앱만)
    if data.exists():
        parts += ["\n", read_for_ai(data)]
    return "\n".join(parts)


def plan_ui_with_llm(provider, app: str, prompt_version: str = "ui_v1", feedback: str | None = None) -> dict:
    system, phash = prompt_info(prompt_version)
    user = ui_inputs(app)
    purpose = "plan_ui"
    if feedback is not None:
        r2, r2hash = prompt_info(prompt_version.replace("ui_", "ui_r2_"))
        system = r2 + "\n\n--- 1차 지시문 ---\n" + system
        phash = phash + "+" + r2hash
        user += "\n\n# 1차 실행 결과 요약\n" + wrap_untrusted(feedback)
        purpose = "plan_ui_r2"
    r = provider.complete(system, user, purpose=purpose)
    try:
        raw = _extract_json(r.text)
    except (ValueError, json.JSONDecodeError) as e:
        raw = {"tests": [], "parse_error": str(e)}
    tests, problems = validate_plan(raw, ui=True)
    return {"meta": {"planner": "llm", "kind": "realapp_ui", "app": app.upper(), "provider": r.provider,
                     "model": r.model, "prompt_version": prompt_version, "prompt_sha": phash, "is_mock": r.is_mock,
                     "round": 2 if feedback is not None else 1, "input_tokens": r.input_tokens,
                     "output_tokens": r.output_tokens, "cost_usd": r.cost_usd, "latency_s": r.latency_s},
            "tests": tests, "rejected": problems, "skipped": raw.get("skipped", []),
            "parse_error": raw.get("parse_error"), "raw_text": r.text}
