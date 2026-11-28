"""The Board — Piece 6 of the blueprint.

One view, three columns: what the company **did**, what's **waiting for
your yes**, and what's **stuck**. The morning brief stays the daily
one-pager; the board is the standing view the owner (or a Friday review)
reads when they want the whole picture at once.

"Stuck" is defined narrowly and honestly — things that need the owner
acting *outside* the approval queue:

- a payment claim a customer says they made, which only the owner can
  confirm in PayPal (a claim in D1 is not proof of payment);
- a draft that failed the protected-fact check and was never queued;
- an adapter that failed on the latest run, so part of the business
  wasn't watched that day.

A rejected action is not stuck — it's dead, by the owner's decision, and
the board says how many died rather than listing them as problems.
"""

from __future__ import annotations

from .state import State


def stuck_items(state: State) -> list[str]:
    """Everything currently stuck, as plain lines. Empty list = nothing stuck."""
    data = state.data
    items: list[str] = []
    for obs in data.get("observations", []):
        if obs["kind"] == "payment_claim":
            items.append(f"Payment claim awaiting your PayPal confirmation: {obs['text']}")
        elif obs["kind"] == "fact_check_failed":
            items.append(f"Draft failed the fact check and was never queued: {obs['text']}")
    coverage = data.get("coverage") or {}
    if coverage:
        latest = coverage[max(coverage, key=lambda k: int(k))]
        for err in latest.get("adapter_errors", []):
            items.append(f"Adapter failed on the last run (that source went unwatched): {err}")
    return items


def render_board(state: State, context_line: str | None = None) -> str:
    data = state.data
    day = data["day"]
    lines = [f"# The Board — Day {day}", ""]
    if context_line:
        lines += [context_line, ""]

    executed = data["executed_log"]
    lines.append(f"## Done ({len(executed)})")
    lines += [f"- [day {e['day']}] {e['title']}" for e in executed] or ["- Nothing has gone live yet."]
    lines.append("")

    pending = state.actions_with_status("pending")
    lines.append(f"## Waiting for your yes ({len(pending)})")
    lines += [f"- [{a['id']}] ({a['department']}) {a['title']}" for a in pending] or ["- Queue is clear."]
    lines.append("")

    stuck = stuck_items(state)
    lines.append(f"## Stuck ({len(stuck)})")
    lines += [f"- ⚠ {s}" for s in stuck] or ["- Nothing stuck."]
    lines.append("")

    rejected = state.actions_with_status("rejected")
    approved_waiting = state.actions_with_status("approved")
    lines.append(
        f"_Also on the books: {len(approved_waiting)} approved and waiting to execute; "
        f"{len(rejected)} rejected — dead by your decision, can never execute._"
    )
    return "\n".join(lines) + "\n"
