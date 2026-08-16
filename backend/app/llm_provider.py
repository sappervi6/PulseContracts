# app/llm_provider.py
# One interface, two backends. Default is Ollama because sapper doesn't pay
# for APIs he doesn't have to. Anthropic is there if you want the extraction
# quality to stop being "enthusiastic intern" and start being "actually right."

import json
import re
import logging
from abc import ABC, abstractmethod

import requests

from app.config import settings

log = logging.getLogger("contract_iq.llm")


class LLMError(RuntimeError):
    pass


class LLMProvider(ABC):
    @abstractmethod
    def generate(self, system: str, user: str, max_tokens: int = 4000) -> str:
        ...

    def generate_json(self, system: str, user: str, max_tokens: int = 4000):
        """Call the model and force-parse a JSON value out of the response.
        Never trust an LLM to only say what you told it to say."""
        raw = self.generate(system, user, max_tokens=max_tokens)
        return _extract_json(raw)


def _extract_json(raw: str):
    raw = raw.strip()
    # Strip markdown fences if the model ignored instructions, because it will.
    raw = re.sub(r"^```(json)?", "", raw.strip())
    raw = re.sub(r"```$", "", raw.strip())
    raw = raw.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    # Last resort: grab the first {...} or [...] block.
    match = re.search(r"(\[.*\]|\{.*\})", raw, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError as e:
            raise LLMError(f"Model returned unparseable JSON: {e}\n---\n{raw[:500]}")
    raise LLMError(f"Model returned no JSON at all:\n---\n{raw[:500]}")


class OllamaProvider(LLMProvider):
    def __init__(self, host: str, model: str):
        self.host = host.rstrip("/")
        self.model = model

    def generate(self, system: str, user: str, max_tokens: int = 4000) -> str:
        try:
            resp = requests.post(
                f"{self.host}/api/chat",
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "stream": False,
                    "options": {"temperature": 0.1, "num_predict": max_tokens},
                },
                timeout=300,
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("message", {}).get("content", "")
        except requests.RequestException as e:
            raise LLMError(
                f"Could not reach Ollama at {self.host}. Is it running? "
                f"(`ollama serve`, and `ollama pull {self.model}`). Detail: {e}"
            )


class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        if not api_key:
            raise LLMError("ANTHROPIC_API_KEY is not set but LLM_PROVIDER=anthropic.")
        from anthropic import Anthropic
        self.client = Anthropic(api_key=api_key)
        self.model = model

    def generate(self, system: str, user: str, max_tokens: int = 4000) -> str:
        try:
            resp = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            parts = [b.text for b in resp.content if getattr(b, "type", "") == "text"]
            return "\n".join(parts)
        except Exception as e:
            raise LLMError(f"Anthropic API call failed: {e}")


_provider_instance = None


def get_provider() -> LLMProvider:
    global _provider_instance
    if _provider_instance is not None:
        return _provider_instance

    if settings.LLM_PROVIDER == "anthropic":
        _provider_instance = AnthropicProvider(settings.ANTHROPIC_API_KEY, settings.ANTHROPIC_MODEL)
    else:
        _provider_instance = OllamaProvider(settings.OLLAMA_HOST, settings.OLLAMA_MODEL)
    return _provider_instance
