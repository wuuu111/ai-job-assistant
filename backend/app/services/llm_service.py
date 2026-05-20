from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter

import httpx

from app.core.config import get_settings


@dataclass
class LLMResult:
    output: str
    provider: str
    model: str
    input_tokens: int | None
    output_tokens: int | None
    cost: float | None
    latency_ms: int


class BaseLLMProvider:
    async def generate(self, prompt: str) -> LLMResult:
        raise NotImplementedError


class OpenAICompatibleProvider(BaseLLMProvider):
    def __init__(self) -> None:
        self.settings = get_settings()

    async def generate(self, prompt: str) -> LLMResult:
        if not self.settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured")
        started = perf_counter()
        async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
            response = await client.post(
                f"{self.settings.openai_base_url.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {self.settings.openai_api_key}"},
                json={
                    "model": self.settings.openai_model,
                    "messages": [
                        {"role": "system", "content": "You write safe, truthful job application materials."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.4,
                },
            )
            response.raise_for_status()
        payload = response.json()
        usage = payload.get("usage", {})
        output = payload["choices"][0]["message"]["content"]
        return LLMResult(
            output=output,
            provider="openai-compatible",
            model=self.settings.openai_model,
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
            cost=None,
            latency_ms=int((perf_counter() - started) * 1000),
        )


def get_llm_provider() -> BaseLLMProvider:
    return OpenAICompatibleProvider()
