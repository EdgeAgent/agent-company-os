"""Skills — Piece 2 of the blueprint.

Every job the business does more than twice gets written down once, step
by step. That written-down job is a *skill*: one Markdown file in
``skills/`` with a small header and the procedure in plain language.

File format (header lines, then the steps):

    # Skill: <name>
    Used by: <CEO|CMO|CRO|COO|CFO>
    Trigger: <when this job comes up>

    1. Step one…
    2. Step two…

Skills are procedures, not powers: following a skill still ends at the
approval gate. A skill tells an agent *how* to draft the work; the gate
decides whether it ships. Malformed files raise :class:`SkillError` —
a library the owner can't trust is worse than no library.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_SKILLS_DIR = os.environ.get(
    "COMPANY_OS_SKILLS",
    str(Path(__file__).resolve().parent.parent / "skills"),
)


class SkillError(RuntimeError):
    """Raised when a skill file doesn't follow the library format."""


@dataclass(frozen=True)
class Skill:
    name: str
    used_by: str   # department role: CEO / CMO / CRO / COO / CFO
    trigger: str   # when this job comes up
    steps: str     # the written-down procedure, verbatim
    source: str    # filename it was loaded from


def _parse_skill(path: Path) -> Skill:
    lines = path.read_text().splitlines()
    name = used_by = trigger = None
    body_start = 0
    for i, line in enumerate(lines):
        if line.startswith("# Skill:"):
            name = line.split(":", 1)[1].strip()
            body_start = i + 1
        elif line.startswith("Used by:"):
            used_by = line.split(":", 1)[1].strip().upper()
            body_start = i + 1
        elif line.startswith("Trigger:"):
            trigger = line.split(":", 1)[1].strip()
            body_start = i + 1
        elif line.strip() == "" and name is not None:
            body_start = i + 1
            break
    if not name or not used_by or not trigger:
        raise SkillError(
            f"{path.name}: skill files need '# Skill:', 'Used by:' and 'Trigger:' header lines."
        )
    steps = "\n".join(lines[body_start:]).strip()
    if not steps:
        raise SkillError(f"{path.name}: skill '{name}' has no steps written down.")
    return Skill(name=name, used_by=used_by, trigger=trigger, steps=steps, source=path.name)


def load_skills(path: str | Path | None = None) -> list[Skill]:
    """Load every skill in the library folder (missing folder = empty library)."""
    folder = Path(path) if path is not None else Path(DEFAULT_SKILLS_DIR)
    if not folder.is_dir():
        return []
    return [_parse_skill(f) for f in sorted(folder.glob("*.md")) if f.name != "README.md"]


def for_department(skills: list[Skill], role: str) -> list[Skill]:
    """The skills one department follows."""
    return [s for s in skills if s.used_by == role.upper()]
