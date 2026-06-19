from __future__ import annotations

import time
from typing import Protocol

from proposal_generator.models import Job
from proposal_generator.config import COMPANY_INFO
from proposal_generator.prompts import build_proposal_prompt


class LLMClient(Protocol):
    def generate(self, prompt: str) -> str: ...


def create_llm_client(provider: str, api_key: str, model: str) -> LLMClient:
    factory_map = {
        "gemini": _create_gemini,
        "groq": _create_groq,
        "openrouter": _create_openrouter,
        "openai": _create_openai,
    }
    factory = factory_map.get(provider.lower())
    if factory is None:
        raise ValueError(
            f"Unknown LLM provider: {provider}. "
            f"Supported: {', '.join(factory_map.keys())}"
        )
    return factory(api_key, model)


def _create_gemini(api_key: str, model: str) -> LLMClient:
    from google import genai
    from google.genai import types

    class GeminiClient:
        def __init__(self) -> None:
            self._client = genai.Client(api_key=api_key)
            self._model = model

        def generate(self, prompt: str) -> str:
            response = self._client.models.generate_content(
                model=self._model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.7, max_output_tokens=2048
                ),
            )
            return response.text or ""

    return GeminiClient()


def _create_groq(api_key: str, model: str) -> LLMClient:
    from groq import Groq

    class GroqClient:
        def __init__(self) -> None:
            self._client = Groq(api_key=api_key)
            self._model = model

        def generate(self, prompt: str) -> str:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=2048,
            )
            return response.choices[0].message.content or ""

    return GroqClient()


def _create_openrouter(api_key: str, model: str) -> LLMClient:
    from openai import OpenAI

    class OpenRouterClient:
        def __init__(self) -> None:
            self._client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=api_key,
            )
            self._model = model

        def generate(self, prompt: str) -> str:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=2048,
            )
            return response.choices[0].message.content or ""

    return OpenRouterClient()


def _create_openai(api_key: str, model: str) -> LLMClient:
    from openai import OpenAI

    class OpenAIClient:
        def __init__(self) -> None:
            self._client = OpenAI(api_key=api_key)
            self._model = model

        def generate(self, prompt: str) -> str:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=2048,
            )
            return response.choices[0].message.content or ""

    return OpenAIClient()


class ProposalGenerator:
    """Generates proposal text using a configured LLM provider."""

    def __init__(self, provider: str, api_key: str, model: str) -> None:
        self._provider = provider
        self._model = model
        self._client = create_llm_client(provider, api_key, model)
        self._max_retries = 2
        self._base_delay = 30

    def generate_proposal(
        self, job: Job, company_info: dict | None = None
    ) -> str:
        info = company_info or COMPANY_INFO
        prompt = build_proposal_prompt(job, info)

        last_error = None
        for attempt in range(self._max_retries):
            try:
                return self._client.generate(prompt)
            except Exception as e:
                last_error = e
                error_msg = str(e)
                if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                    delay = self._base_delay * (attempt + 1)
                    print(f"    Rate limited, waiting {delay}s...")
                    time.sleep(delay)
                elif "503" in error_msg or "UNAVAILABLE" in error_msg:
                    delay = 15 * (attempt + 1)
                    print(f"    Model unavailable, waiting {delay}s...")
                    time.sleep(delay)
                else:
                    raise

        raise last_error  # type: ignore[misc]
