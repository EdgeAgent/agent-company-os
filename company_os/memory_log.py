"""Company memory — Piece 3 of the blueprint.

A running record the company reads and updates, so tomorrow it knows what
happened today: goals set, work proposed, what the owner approved, what
went live, what the adapters saw. State (``company_state.json``) is the
*present*; this log is the *story* — append-only, one JSON object per
line, in ``data/memory.jsonl`` (override with ``$COMPANY_OS_MEMORY``).

Honesty rules: entries are written only when the thing actually happens
(a run, an approval pass, an execution) — never back-filled, never
estimated. An empty log is reported as empty.

Engine runs write to the log that lives next to the state file
(``memory.jsonl`` beside ``company_state.json``) so each company's record
stays with its state; direct library use falls back to the default path
above.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

DEFAULT_MEMORY_PATH = os.environ.get(
    "COMPANY_OS_MEMORY",
    str(Path(__file__).resolve().parent.parent / "data" / "memory.jsonl"),
)


class MemoryLog:
    """Append-only record of what the company did, day by day."""

    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path is not None else Path(DEFAULT_MEMORY_PATH)

    @classmethod
    def for_state(cls, state_path: str | Path) -> "MemoryLog":
        """The memory log that belongs to a state file (same folder)."""
        return cls(Path(state_path).with_name("memory.jsonl"))

    # -- writing ---------------------------------------------------------
    def record(self, kind: str, text: str, day: int, ts: int | None = None) -> dict:
        """Append one entry. Kinds in use: day_run, execution, note."""
        entry = {
            "ts": int(ts if ts is not None else time.time()),
            "day": day,
            "kind": kind,
            "text": text,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as fh:
            fh.write(json.dumps(entry) + "\n")
        return entry

    # -- reading ----------------------------------------------------------
    def entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        out = []
        for line in self.path.read_text().splitlines():
            line = line.strip()
            if line:
                out.append(json.loads(line))
        return out

    def recent(self, n: int = 5) -> list[dict]:
        return self.entries()[-n:]

    def search(self, term: str) -> list[dict]:
        """Case-insensitive substring search over entry text."""
        needle = term.lower()
        return [e for e in self.entries() if needle in e["text"].lower()]

    def __len__(self) -> int:
        return len(self.entries())


def load_default() -> MemoryLog:
    return MemoryLog()
