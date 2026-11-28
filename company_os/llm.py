"""LLM interface.

Ships with :class:`StubLLM`, which returns deterministic, clearly-labelled
draft text built from templates — no API key, no network.

A real model plugs in through the same one-method :class:`LLM` protocol:

- :class:`HttpLLM` speaks the OpenAI-compatible chat-completions API, which
  covers a local OmniRoute router (``http://localhost:20128/v1``), OpenRouter,
  or any compatible endpoint. It activates only when configured via
  environment — ``COMPANY_OS_LLM_BASE_URL`` (required), plus optional
  ``COMPANY_OS_LLM_API_KEY`` and ``COMPANY_OS_LLM_MODEL``.
- :func:`get_default_llm` returns the configured real client, or the stub
  when no route is configured. Callers must surface which one is in use —
  stub output is always flagged ``[DEMO DRAFT]`` so it can never be mistaken
  for real, model-written copy.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Protocol


class LLM(Protocol):
    """Anything that can turn a prompt into text can drive the agents."""

    def complete(self, prompt: str) -> str: ...


class LLMError(RuntimeError):
    """Raised when a configured real LLM route fails."""


class StubLLM:
    """Deterministic offline stand-in for a real model.

    Every output is prefixed so demo text can never be mistaken for real,
    model-written copy in the approval queue.
    """

    def complete(self, prompt: str) -> str:
        topic = prompt.strip().splitlines()[0] if prompt.strip() else "the offer"
        return f"[DEMO DRAFT] {topic} — written by the stub engine, ready for your edit."


class HttpLLM:
    """OpenAI-compatible chat-completions client (stdlib only).

    Works with OmniRoute, OpenRouter, and compatible endpoints. Raises
    :class:`LLMError` on any failure so callers can fall back to the stub
    and say so, instead of silently producing nothing.
    """

    def __init__(self, base_url: str, api_key: str | None = None, model: str = "default", timeout: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def complete(self, prompt: str) -> str:
        body = json.dumps(
            {"model": self.model, "messages": [{"role": "user", "content": prompt}]}
        ).encode()
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions", data=body, method="POST",
            headers={"Content-Type": "application/json"},
        )
        if self.api_key:
            req.add_header("Authorization", f"Bearer {self.api_key}")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                payload = json.loads(resp.read())
        except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
            raise LLMError(f"LLM route {self.base_url} failed: {exc}") from exc
        try:
            return payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"LLM route {self.base_url} returned an unexpected shape: {exc}") from exc


def get_default_llm() -> tuple[LLM, str]:
    """Return ``(llm, label)`` — a real client if one is configured, else the stub.

    The label says plainly which engine is drafting, so the brief and the
    queue never hide a stub behind real-looking copy.
    """
    base_url = os.environ.get("COMPANY_OS_LLM_BASE_URL", "").strip()
    if base_url:
        llm = HttpLLM(
            base_url,
            api_key=os.environ.get("COMPANY_OS_LLM_API_KEY") or None,
            model=os.environ.get("COMPANY_OS_LLM_MODEL", "default"),
        )
        return llm, f"real LLM at {base_url}"
    return StubLLM(), "stub (no real LLM route configured — set COMPANY_OS_LLM_BASE_URL)"
