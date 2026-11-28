"""The Scoreboard — Maya learns from what actually happened.

Until now the CMO drafted blind: same rotation, same hooks, no memory of
what a post *did* once it shipped. The scoreboard is that memory. Every
published CMO item can be recorded with its real outcomes — comments,
replies, signups, sales — and Maya's drafting reads it back:

- angles and hooks with proven results are weighted up when she picks
  today's angle and lead hook;
- the morning brief carries a Scoreboard section: the top performer so
  far and one line on what Maya "learned".

Honesty rules, same as everywhere in this system: an empty scoreboard is
reported as empty — the brief says no results are recorded yet and Maya
drafts unweighted. Metrics are only ever what a human recorded through
``record-outcome``; nothing here invents, estimates, or back-fills a
number.

Storage is one inspectable JSON file (default ``data/scoreboard.json``
in the repo, override with ``$COMPANY_OS_SCOREBOARD`` or an explicit
path). Recording is a human action (the CLI command); drafting only reads.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULT_SCOREBOARD_PATH = os.environ.get(
    "COMPANY_OS_SCOREBOARD",
    str(Path(__file__).resolve().parent.parent / "data" / "scoreboard.json"),
)

METRICS = ("comments", "replies", "signups", "sales")

# One engagement score per recorded item. Sales and signups are worth more
# than conversation — that ordering is the whole point of the weighting.
METRIC_WEIGHTS = {"comments": 1, "replies": 2, "signups": 5, "sales": 10}


def engagement(entry: dict) -> int:
    """Weighted engagement for one recorded item."""
    return sum(int(entry.get(m, 0)) * METRIC_WEIGHTS[m] for m in METRICS)


class Scoreboard:
    """Recorded real outcomes for published CMO items, backed by one JSON file."""

    def __init__(self, entries: list[dict] | None = None, path: str | Path | None = None):
        self.path = Path(path) if path is not None else None
        self.entries: list[dict] = list(entries or [])

    # -- storage ---------------------------------------------------------
    @classmethod
    def load(cls, path: str | Path | None = None) -> "Scoreboard":
        """Load the scoreboard (missing file = honestly empty, never seeded)."""
        path = Path(path) if path is not None else Path(DEFAULT_SCOREBOARD_PATH)
        if path.exists():
            data = json.loads(path.read_text())
            return cls(entries=data.get("entries", []), path=path)
        return cls(entries=[], path=path)

    def save(self) -> None:
        if self.path is None:
            raise ValueError("This scoreboard has no path to save to.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"entries": self.entries}, indent=2) + "\n")

    # -- recording (a human action — drafting never writes here) ----------
    def record(
        self,
        *,
        post_id: str,
        angle: str,
        hook: str,
        date: str,
        comments: int = 0,
        replies: int = 0,
        signups: int = 0,
        sales: int = 0,
    ) -> dict:
        """Record the real outcomes of one published item."""
        metrics = {"comments": comments, "replies": replies, "signups": signups, "sales": sales}
        for name, value in metrics.items():
            if int(value) < 0:
                raise ValueError(f"{name} cannot be negative, got {value}")
        entry = {"post_id": post_id, "angle": angle, "hook": hook, "date": date, **metrics}
        self.entries.append(entry)
        return entry

    # -- what Maya reads ---------------------------------------------------
    def angle_weights(self) -> dict[str, float]:
        """Total recorded engagement per angle (empty dict when nothing recorded)."""
        weights: dict[str, float] = {}
        for entry in self.entries:
            weights[entry["angle"]] = weights.get(entry["angle"], 0) + engagement(entry)
        return weights

    def hook_weight(self, hook: str) -> float:
        """Total recorded engagement for items that led with this exact hook."""
        return sum(engagement(e) for e in self.entries if e["hook"] == hook)

    def top_performer(self) -> dict | None:
        """The single best recorded item by engagement (None when empty)."""
        if not self.entries:
            return None
        return max(self.entries, key=engagement)

    def learned_line(self) -> str | None:
        """One plain line on what the results say so far (None when empty)."""
        if not self.entries:
            return None
        weights = self.angle_weights()
        best_angle = max(weights, key=lambda a: weights[a])
        count = sum(1 for e in self.entries if e["angle"] == best_angle)
        return (
            f"'{best_angle}' is the best angle by recorded results "
            f"(engagement {weights[best_angle]:g} across {count} item(s)) — Maya weights it first."
        )

    def drafting_note(self) -> str:
        """The line stamped on a CMO draft explaining how the scoreboard shaped it."""
        learned = self.learned_line()
        if learned is None:
            return "Scoreboard: no recorded outcomes yet — drafting unweighted."
        top = self.top_performer()
        return (
            f"Scoreboard: {learned} "
            f"Top performer so far: [{top['post_id']}] \"{top['hook']}\" "
            f"({top['comments']} comments, {top['replies']} replies, "
            f"{top['signups']} signups, {top['sales']} sales)."
        )


def load_default() -> Scoreboard:
    """The scoreboard Maya reads when drafting (empty until outcomes are recorded)."""
    return Scoreboard.load()
