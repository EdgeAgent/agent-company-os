"""Schedules — Piece 5 of the blueprint.

The work that happens every day shouldn't need the owner to push it: the
morning run, the Monday report, the follow-up sweep. Those live in
``schedules.json`` — one small file the owner can read in ten seconds:

    {"name": "Morning run", "when": {"days": "daily", "time": "07:30"},
     "command": "run-squaresup", "description": "…"}

This module loads and *validates* that file (an entry pointing at a
command that doesn't exist fails loudly, here, not at 7:30 AM) and renders
it two ways: a plain list for the owner, and ready-to-paste crontab lines
for whatever machine runs the company. Company OS itself doesn't daemonise
— cron (or any scheduler) is the clock; this file is the single source of
truth for what the clock should run.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULT_SCHEDULES_PATH = os.environ.get(
    "COMPANY_OS_SCHEDULES",
    str(Path(__file__).resolve().parent.parent / "schedules.json"),
)

# The CLI commands a schedule may point at — kept in step with __main__.py.
KNOWN_COMMANDS = {
    "run-day", "run-squaresup", "brief", "board", "approvals", "context",
    "skills", "schedule", "memory", "execute", "approve", "reject", "record-outcome",
}

_DAY_SPECS = {
    "daily": "*",
    "weekdays": "1-5",
    "weekends": "6,0",
    "monday": "1",
    "tuesday": "2",
    "wednesday": "3",
    "thursday": "4",
    "friday": "5",
    "saturday": "6",
    "sunday": "0",
}


class ScheduleError(RuntimeError):
    """Raised when schedules.json is malformed or points at nothing real."""


def cron_expression(when: dict) -> str:
    """Convert a ``{"days": …, "time": "HH:MM"}`` spec to a cron expression."""
    days = str(when.get("days", "daily")).lower()
    if days not in _DAY_SPECS:
        raise ScheduleError(f"Unknown days spec '{days}'. Known: {sorted(_DAY_SPECS)}")
    try:
        hh, mm = str(when["time"]).split(":")
        hour, minute = int(hh), int(mm)
        assert 0 <= hour <= 23 and 0 <= minute <= 59
    except (KeyError, ValueError, AssertionError) as exc:
        raise ScheduleError(f"Bad time '{when.get('time')}' — use 24h HH:MM.") from exc
    return f"{minute} {hour} * * {_DAY_SPECS[days]}"


def load_schedules(path: str | Path | None = None) -> list[dict]:
    """Load + validate the schedules file. Missing file = no schedules."""
    file = Path(path) if path is not None else Path(DEFAULT_SCHEDULES_PATH)
    if not file.exists():
        return []
    try:
        data = json.loads(file.read_text())
    except json.JSONDecodeError as exc:
        raise ScheduleError(f"{file.name} is not valid JSON: {exc}") from exc
    entries = data.get("schedules")
    if not isinstance(entries, list):
        raise ScheduleError(f"{file.name} must contain a top-level 'schedules' list.")
    for entry in entries:
        for field in ("name", "when", "command", "description"):
            if field not in entry:
                raise ScheduleError(f"Schedule entry missing '{field}': {entry!r}")
        if entry["command"] not in KNOWN_COMMANDS:
            raise ScheduleError(
                f"Schedule '{entry['name']}' points at unknown command '{entry['command']}'. "
                f"Known: {sorted(KNOWN_COMMANDS)}"
            )
        cron_expression(entry["when"])  # validates days + time eagerly
    return entries


def render_schedule(entries: list[dict]) -> str:
    """The owner's plain view of what runs when."""
    if not entries:
        return "No schedules configured — the company only runs when you run it."
    lines = ["# Schedules — what runs on its own", ""]
    for e in entries:
        lines.append(f"- **{e['name']}** — {e['when']['days']} at {e['when']['time']}: "
                     f"`python -m company_os {e['command']}` — {e['description']}")
    return "\n".join(lines) + "\n"


def render_crontab(entries: list[dict], python: str = "python3") -> str:
    """Ready-to-paste crontab lines for the configured schedules."""
    lines = ["# Agent Company OS — generated from schedules.json; edit the JSON, not this."]
    for e in entries:
        lines.append(f"{cron_expression(e['when'])}  cd /path/to/agent-company-os && {python} -m company_os {e['command']}  # {e['name']}")
    return "\n".join(lines) + "\n"
