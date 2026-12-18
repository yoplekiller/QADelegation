"""LLM 제공자. 특정 모델에 묶이지 않도록 complete() 하나만 쓴다."""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ..isolation import check_prompt


@dataclass
class LLMResponse:
    text: str
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_s: float = 0.0
    cost_usd: float | None = None
    is_mock: bool = False


@dataclass
class LLMProvider:
    name: str = "base"
    model: str = "none"
    price_in_per_mtok: float | None = None
    price_out_per_mtok: float | None = None
    krw_per_usd: float | None = None
    ledger_path: Path | None = None
    calls: list = field(default_factory=list)
    is_mock: bool = False

    def _call(self, system: str, user: str) -> LLMResponse:  # pragma: no cover - 하위 클래스 구현
        raise NotImplementedError

    def complete(self, system: str, user: str, purpose: str) -> LLMResponse:
        check_prompt(system + "\n" + user)
        t0 = time.time()
        r = self._call(system, user)
        r.latency_s = round(time.time() - t0, 3)
        if self.price_in_per_mtok is not None and self.price_out_per_mtok is not None:
            r.cost_usd = round(r.input_tokens / 1e6 * self.price_in_per_mtok
                               + r.output_tokens / 1e6 * self.price_out_per_mtok, 6)
        rec = asdict(r) | {"purpose": purpose, "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                           "usage_raw": getattr(self, "last_usage_raw", None),
                           "cost_krw_est": (round(r.cost_usd * self.krw_per_usd, 1)
                                            if r.cost_usd is not None and self.krw_per_usd else None)}
        rec.pop("text")
        self.calls.append(rec)
        if self.ledger_path:
            self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
            with self.ledger_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return r


class MockProvider(LLMProvider):
    """파이프라인 검증용. 미리 준비한 응답을 돌려준다. 결과는 모델 성능으로 기록하지 않는다."""

    def __init__(self, responses: dict[str, str] | None = None, **kw):
        super().__init__(name="mock", model="mock", is_mock=True, **kw)
        self.responses = responses or {}

    def _call(self, system: str, user: str) -> LLMResponse:
        key = next((k for k in self.responses if k in user or k in system), None)
        text = self.responses.get(key, "{}") if key else "{}"
        return LLMResponse(text=text, provider="mock", model="mock",
                           input_tokens=len(system + user) // 4, output_tokens=len(text) // 4, is_mock=True)


class GeminiProvider(LLMProvider):
    """Gemini OpenAI 호환 엔드포인트. 키: 환경변수 GEMINI_API_KEY."""

    URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"

    def __init__(self, model: str | None = None, **kw):
        super().__init__(name="gemini", model=model or os.getenv("GEMINI_MODEL", "gemini-3.8-flash"), **kw)
        self.api_key = os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY 없음 — 실제 LLM 실행 불가 (mock 과 분리됨)")

    def _call(self, system: str, user: str) -> LLMResponse:
        import httpx

        body = {"model": self.model, "temperature": 0,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        body.update(getattr(self, "body_overrides", {}))
        for k in [k for k, v in body.items() if v is None]:
            body.pop(k)
        resp = httpx.post(self.URL, json=body, timeout=getattr(self, "timeout_s", 300),
                          headers={"Authorization": f"Bearer {self.api_key}"})
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage", {})
        prompt = usage.get("prompt_tokens", 0)
        completion = usage.get("completion_tokens", 0)
        # 생각(thinking) 토큰은 completion_tokens 에서 빠질 수 있으나 출력 요금으로 청구된다.
        # 청구 기준 출력 = total - prompt (total 이 없으면 completion).
        billed_out = max(completion, usage.get("total_tokens", 0) - prompt)
        self.last_usage_raw = usage
        return LLMResponse(text=data["choices"][0]["message"]["content"], provider="gemini", model=self.model,
                           input_tokens=prompt, output_tokens=billed_out)


class GemmaProvider(GeminiProvider):
    """Gemma 4 (같은 Gemini API 키, 무료 등급 전용 — 유료 등급 없음). 2번째 모델 비교용.

    Gemini 와 다른 계열(공개 가중치 모델). 요금 0 으로 기록한다(가격표: 무료 등급 "Free of charge", 2026-12-18 확인).
    """

    def __init__(self, model: str | None = None, **kw):
        super().__init__(model or os.getenv("GEMMA_MODEL", "gemma-4-31b-it"), **kw)
        self.name = "gemma"
        # 생각 켠 온도 0 은 3회 모두 같은 출력으로 생각 루프 → 출력 상한(32,768)에서 잘려 JSON 없음(2026-12-18, MODEL2_PREREG §9)
        self.body_overrides = {"reasoning_effort": "none", "temperature": None}
        self.timeout_s = 2700  # 무료 등급 31B 는 출력이 느림(약 35토큰/초, 300·900초 타임아웃, 2026-12-18)

    def _call(self, system: str, user: str) -> LLMResponse:
        r = super()._call(system, user)
        r.provider = "gemma"
        return r


def make_provider(name: str, model: str | None = None, ledger_path: Path | None = None,
                  prices: dict | None = None, mock_responses: dict | None = None) -> LLMProvider:
    prices = prices or {}
    kw = {"ledger_path": ledger_path, "price_in_per_mtok": prices.get("input"),
          "price_out_per_mtok": prices.get("output"), "krw_per_usd": prices.get("krw_per_usd")}
    if name == "mock":
        return MockProvider(mock_responses, **kw)
    if name == "gemini":
        return GeminiProvider(model, **kw)
    if name == "gemma":
        return GemmaProvider(model, **kw)
    raise ValueError(f"알 수 없는 LLM 제공자: {name}")
