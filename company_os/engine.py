"""The simulated day: CEO sets goals → departments propose work → gate queues it."""

from __future__ import annotations

from . import gate
from .agents import CEO, all_departments
from .llm import LLM, StubLLM
from .state import State


def run_day(state: State, llm: LLM | None = None) -> dict:
    """Advance one day. Returns a summary; executes NOTHING on its own."""
    llm = llm or StubLLM()
    state.data["day"] += 1
    goals = CEO(llm).set_goals(state)
    proposed = []
    for dept in all_departments(llm):
        proposed.extend(dept.work(state))
    state.save()
    return {"day": state.data["day"], "goals": goals, "proposed": proposed}


def execute_approved(state: State) -> list[dict]:
    """Execute everything a human has approved. The only way work goes live."""
    done = [gate.execute(state, a["id"]) for a in state.actions_with_status("approved")]
    state.save()
    return done
