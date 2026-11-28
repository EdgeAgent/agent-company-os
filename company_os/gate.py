"""THE APPROVAL GATE — the core rule of this system, enforced in code.

Agents can only *propose* actions. A proposal sits in the queue as
``pending`` until a human approves or rejects it. :func:`execute` is the
single choke point every "go live" effect must pass through, and it refuses
anything that is not ``approved``. There is no other execution path.
"""

from __future__ import annotations

from .state import State


class GateError(RuntimeError):
    """Raised when something tries to bypass the approval gate."""


def propose(state: State, *, department: str, kind: str, title: str, detail: str, day: int) -> dict:
    """Queue a new action for human review. Never executes anything."""
    return state.add_action(
        {
            "department": department,
            "kind": kind,
            "title": title,
            "detail": detail,
            "day_proposed": day,
            "status": "pending",  # pending -> approved | rejected -> executed
        }
    )


def approve(state: State, action_id: str) -> dict:
    action = _must_find(state, action_id)
    if action["status"] != "pending":
        raise GateError(f"{action_id} is '{action['status']}', not pending — cannot approve.")
    action["status"] = "approved"
    return action


def reject(state: State, action_id: str) -> dict:
    action = _must_find(state, action_id)
    if action["status"] != "pending":
        raise GateError(f"{action_id} is '{action['status']}', not pending — cannot reject.")
    action["status"] = "rejected"
    return action


def execute(state: State, action_id: str) -> dict:
    """Run an action's real-world effect — ONLY if a human approved it.

    In demo mode the "effect" is an audit-log entry (nothing leaves the
    machine). Real integrations plug in here, behind this same check.
    """
    action = _must_find(state, action_id)
    if action["status"] != "approved":
        raise GateError(
            f"BLOCKED: {action_id} ('{action['title']}') has status "
            f"'{action['status']}'. Nothing goes live without human approval."
        )
    action["status"] = "executed"
    entry = {"action_id": action_id, "title": action["title"], "day": state.data["day"]}
    state.data["executed_log"].append(entry)
    return entry


def _must_find(state: State, action_id: str) -> dict:
    action = state.get_action(action_id)
    if action is None:
        raise GateError(f"No action with id '{action_id}'.")
    return action
