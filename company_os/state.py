"""JSON-backed state store.

All company state lives in one JSON file (default: ``company_state.json`` in
the working directory, override with ``--state`` or ``$COMPANY_OS_STATE``).
Keeping it a single inspectable file is deliberate: the owner can read exactly
what the agents proposed, approved, and executed — no hidden database.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULT_STATE_PATH = os.environ.get("COMPANY_OS_STATE", "company_state.json")

EMPTY_STATE: dict = {
    "day": 0,
    "goals": [],          # CEO weekly goals: {id, text, set_on_day}
    "actions": [],        # every proposed action, see gate.Action shape
    "ledger": [],         # CFO view: {day, kind, amount, note}
    "executed_log": [],   # audit trail of what actually went live
    "observations": [],   # real-world inputs seen by adapters (SquaresUp wiring)
    "coverage": {},       # per-day coverage notes: what was/wasn't monitored
}


class State:
    def __init__(self, path: str | Path = DEFAULT_STATE_PATH):
        self.path = Path(path)
        if self.path.exists():
            self.data: dict = json.loads(self.path.read_text())
        else:
            self.data = json.loads(json.dumps(EMPTY_STATE))  # deep copy
        for key, default in EMPTY_STATE.items():
            self.data.setdefault(key, json.loads(json.dumps(default)))

    def save(self) -> None:
        self.path.write_text(json.dumps(self.data, indent=2) + "\n")

    # -- actions ---------------------------------------------------------
    def add_action(self, action: dict) -> dict:
        action = dict(action)
        action["id"] = f"a{len(self.data['actions']) + 1:03d}"
        self.data["actions"].append(action)
        return action

    def get_action(self, action_id: str) -> dict | None:
        for a in self.data["actions"]:
            if a["id"] == action_id:
                return a
        return None

    def actions_with_status(self, status: str) -> list[dict]:
        return [a for a in self.data["actions"] if a["status"] == status]
