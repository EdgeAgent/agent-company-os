"""LLM interface.

DEMO MODE ships with :class:`StubLLM`, which returns deterministic,
clearly-labelled draft text built from templates — no API key, no network.
To use a real model later, implement the :class:`LLM` protocol and pass your
client to the agents / engine. That is the only plug-in point you need.
"""

from __future__ import annotations

from typing import Protocol


class LLM(Protocol):
    """Anything that can turn a prompt into text can drive the agents."""

    def complete(self, prompt: str) -> str: ...


class StubLLM:
    """Deterministic offline stand-in for a real model.

    Every output is prefixed so demo text can never be mistaken for real,
    model-written copy in the approval queue.
    """

    def complete(self, prompt: str) -> str:
        topic = prompt.strip().splitlines()[0] if prompt.strip() else "the offer"
        return f"[DEMO DRAFT] {topic} — written by the stub engine, ready for your edit."
