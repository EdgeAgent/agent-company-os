"""Business context — Piece 1 of the blueprint.

Every AI job in this company reads the owner's context folder first: what
the business sells, its real prices, who its customers are, how it talks,
what always needs the owner's OK, and its top-10 questions with answers.
Without it, every draft sounds like a stranger wrote it.

The folder is plain Markdown (see ``context/`` in the repo — one file per
topic, shipped as a fill-in template). Honesty rule, same as everywhere in
this system: a file still marked ``STATUS: TEMPLATE`` is *not* context —
the loader ignores it, so a half-finished template can never leak into an
agent's prompt and be mistaken for real business facts. Only files the
owner marked ``STATUS: FILLED IN`` are loaded.

When at least one file is filled in, :func:`wrap_llm` puts the context
block in front of every prompt the agents send to the model — context is
read first, by construction, not by convention.
"""

from __future__ import annotations

import os
from pathlib import Path

from .llm import LLM

DEFAULT_CONTEXT_DIR = os.environ.get(
    "COMPANY_OS_CONTEXT",
    str(Path(__file__).resolve().parent.parent / "context"),
)

TEMPLATE_MARKER = "STATUS: TEMPLATE"
FILLED_MARKER = "STATUS: FILLED IN"


class BusinessContext:
    """The owner's filled-in context files, loaded from one folder."""

    def __init__(self, sections: dict[str, str] | None = None, skipped: list[str] | None = None):
        self.sections: dict[str, str] = dict(sections or {})  # filename -> body (status line stripped)
        self.skipped: list[str] = list(skipped or [])          # template / unread files, by filename

    @classmethod
    def load(cls, path: str | Path | None = None) -> "BusinessContext":
        """Load a context folder. Missing folder = empty context, never an error."""
        folder = Path(path) if path is not None else Path(DEFAULT_CONTEXT_DIR)
        sections: dict[str, str] = {}
        skipped: list[str] = []
        if folder.is_dir():
            for file in sorted(folder.glob("*.md")):
                if file.name == "README.md":
                    continue  # instructions for the owner, not context for agents
                text = file.read_text()
                first_line = text.splitlines()[0] if text.splitlines() else ""
                if FILLED_MARKER in first_line:
                    body = "\n".join(text.splitlines()[1:]).strip()
                    if body:
                        sections[file.name] = body
                        continue
                skipped.append(file.name)
        return cls(sections, skipped)

    @property
    def is_configured(self) -> bool:
        """True when the owner has filled in at least one context file."""
        return bool(self.sections)

    def block(self) -> str:
        """The context block prepended to agent prompts. Empty when unconfigured."""
        if not self.is_configured:
            return ""
        parts = ["# Business context — read this first. Every draft must match these facts."]
        for name, body in self.sections.items():
            parts.append(f"\n## From {name}\n{body}")
        return "\n".join(parts)

    def summary_line(self) -> str:
        """One honest line for the brief/board: loaded, or not filled in yet."""
        if self.is_configured:
            return f"Business context: loaded ({len(self.sections)} file(s): {', '.join(self.sections)})."
        return (
            "Business context: not filled in yet — agents are drafting from demo "
            "assumptions. Fill in the context/ folder to ground them in your business."
        )


class _ContextLLM:
    """LLM wrapper that reads the business context before every job."""

    def __init__(self, inner: LLM, context: BusinessContext):
        self.inner = inner
        self.context = context

    def complete(self, prompt: str) -> str:
        block = self.context.block()
        if not block:
            return self.inner.complete(prompt)
        return self.inner.complete(f"{block}\n\n# The job\n{prompt}")


def wrap_llm(llm: LLM, context: BusinessContext) -> LLM:
    """Return ``llm`` wrapped so every prompt is preceded by the context block.

    When no context file is filled in, the llm is returned unchanged — the
    system never pretends template text is business fact.
    """
    if not context.is_configured:
        return llm
    return _ContextLLM(llm, context)


def load_default() -> BusinessContext:
    return BusinessContext.load()
