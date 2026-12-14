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
