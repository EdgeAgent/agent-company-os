"""The operating day, in two modes.

Demo mode (:func:`run_day`): CEO sets goals → departments propose work on
simulated data → gate queues it.

SquaresUp mode (:func:`run_squaresup_day`, Phase 1 of the wiring plan):
read-only adapters collect REAL observations → the C-suite drafts from
them through the same gate → brief. Execution still only writes the audit
log; nothing posts or sends.
"""

from __future__ import annotations

import time
from pathlib import Path

from . import adapters as adapters_mod
from . import context as context_mod
from . import gate, memory_box as memory_box_mod, memory_log as memory_mod, proof_vault, scoreboard as scoreboard_mod, squaresup_agents
from .agents import CEO, all_departments
from .llm import LLM, HttpLLM, LLMError, StubLLM, get_default_llm
from .state import State


def _memory_for(state: State, memory: memory_mod.MemoryLog | None) -> memory_mod.MemoryLog:
    """The run's memory log: explicit if passed, else a sibling of the state file."""
    if memory is not None:
        return memory
    return memory_mod.MemoryLog(Path(state.path).with_name("memory.jsonl"))


def run_day(
    state: State,
    llm: LLM | None = None,
    context: context_mod.BusinessContext | None = None,
    memory: memory_mod.MemoryLog | None = None,
) -> dict:
    """Advance one day. Returns a summary; executes NOTHING on its own.

    Piece 1 (context): when the owner has filled in the context folder,
    every prompt the departments send is preceded by the business context —
    agents read it first, by construction. Piece 3 (memory): the day's run
    is appended to the company memory log.
    """
    llm = llm or StubLLM()
    context = context if context is not None else context_mod.load_default()
    llm = context_mod.wrap_llm(llm, context)
    state.data["day"] += 1
    goals = CEO(llm).set_goals(state)
    proposed = []
    for dept in all_departments(llm):
        proposed.extend(dept.work(state))
    state.save()
    memory = _memory_for(state, memory)
    memory.record(
        "day_run",
        f"Day {state.data['day']} (demo): {len(proposed)} proposal(s) queued for approval; "
        f"context {'loaded' if context.is_configured else 'not filled in'}.",
        day=state.data["day"],
    )
    return {"day": state.data["day"], "goals": goals, "proposed": proposed}


def run_squaresup_day(
    state: State,
    llm: LLM | None = None,
    fb=None,
    d1=None,
    gmail=None,
    now: int | None = None,
    vault: proof_vault.ProofVault | None = None,
    board: scoreboard_mod.Scoreboard | None = None,
    memory: memory_box_mod.CompanyMemory | None = None,
) -> dict:
    """One real SquaresUp day: monitor → flag → draft → queue → brief.

    Adapters are injectable (tests pass fixture-backed ones). With no
    adapters passed, the live connector adapters are built. A configured
    real LLM that fails its probe falls back to the stub — and the brief
    says so; drafts are never silently fake.

    Memory (optional): a :class:`~company_os.memory_box.CompanyMemory`
    seeds the Proof Vault into the semantic store, precedes every
    executive prompt with a budgeted context pack, writes the run's
    facts and episodes, and consolidates at the end. It informs prompts
    only — the approval gate's flow is exactly as without it.
    """
    now = int(now if now is not None else time.time())
    if llm is None:
        llm, llm_label = get_default_llm()
    else:
        llm_label = type(llm).__name__
    notes: list[str] = []
    if isinstance(llm, HttpLLM):
        try:
            llm.complete("Reply with: ok")
        except LLMError as exc:
            notes.append(f"Real LLM unreachable ({exc}) — fell back to the stub; draft bodies are placeholders.")
            llm, llm_label = StubLLM(), "stub (real LLM route configured but unreachable)"

    fb = fb or adapters_mod.FacebookAdapter()
    d1 = d1 or adapters_mod.D1Adapter()
    gmail = gmail or adapters_mod.GmailAdapter()

    if memory is not None:
        vault_for_seed = vault if vault is not None else proof_vault.load_default()
        memory.seed_vault(vault_for_seed)
        llm = memory.wrap_llm(llm)

    state.data["day"] += 1
    day = state.data["day"]

    collected, adapter_errors = adapters_mod.collect_all(fb, d1, gmail, now)
    seen = {o["key"] for o in state.data["observations"]}
    new_observations = []
    for obs in collected:
        if obs["key"] not in seen:
            obs = {**obs, "day_seen": day}
            state.data["observations"].append(obs)
            new_observations.append(obs)
            seen.add(obs["key"])

    vault = vault if vault is not None else proof_vault.load_default()
    board = board if board is not None else scoreboard_mod.load_default()

    goals = squaresup_agents.ceo_goals(state, state.data["observations"])
    proposed = []
    post = squaresup_agents.cmo_daily_post(state, llm, llm_label, vault=vault, board=board)
    if post is not None:
        proposed.append(post)
    proposed.extend(squaresup_agents.cro_work(state, llm, new_observations))
    proposed.extend(squaresup_agents.coo_work(state, llm, new_observations))
    proposed.extend(squaresup_agents.cfo_work(state, new_observations))
    proposed.extend(squaresup_agents.engineer_work(state, new_observations))

    state.data["coverage"][str(day)] = {
        "page_inbox": "not covered",
        "adapter_errors": adapter_errors,
        "notes": notes,
        "llm": llm_label,
        "new_observations": len(new_observations),
    }
    state.save()
    _memory_for(state, None).record(
        "day_run",
        f"Day {day} (SquaresUp): {len(new_observations)} new real observation(s), "
        f"{len(proposed)} proposal(s) queued; draft engine: {llm_label}.",
        day=day,
    )
    result = {
        "day": day,
        "goals": goals,
        "proposed": proposed,
        "new_observations": new_observations,
        "adapter_errors": adapter_errors,
        "llm": llm_label,
    }
    if memory is not None:
        result["memory"] = memory.sync_run(
            day=day, goals=goals, proposed=proposed,
            new_observations=new_observations, llm_label=llm_label,
        )
    return result


def execute_approved(state: State, memory: memory_mod.MemoryLog | None = None) -> list[dict]:
    """Execute everything a human has approved. The only way work goes live."""
    done = [gate.execute(state, a["id"]) for a in state.actions_with_status("approved")]
    state.save()
    if done:
        memory = _memory_for(state, memory)
        for entry in done:
            memory.record(
                "execution",
                f"Executed after owner approval: {entry['title']} [{entry['action_id']}]",
                day=entry["day"],
            )
    return done
