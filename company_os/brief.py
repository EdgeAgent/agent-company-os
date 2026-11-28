"""The morning one-page brief: what came in, what went out, what needs your yes."""

from __future__ import annotations

from . import context as context_mod
from . import memory_log as memory_mod
from . import scoreboard as scoreboard_mod
from .state import State


def render_brief(
    state: State,
    board: scoreboard_mod.Scoreboard | None = None,
    context: context_mod.BusinessContext | None = None,
    memory: memory_mod.MemoryLog | None = None,
) -> str:
    data = state.data
    day = data["day"]
    lines = [f"# Morning Brief — Day {day}", ""]

    context = context if context is not None else context_mod.load_default()
    lines.append(f"_{context.summary_line()}_")
    lines.append("")

    goals = data["goals"][-2:] if data["goals"] else []
    lines.append("## This week's goals (set by the CEO agent)")
    lines += [f"- {g['text']}" for g in goals] or ["- (none set yet — run a day)"]
    lines.append("")

    todays_ledger = [e for e in data["ledger"] if e["day"] == day]
    received = sum(e["amount"] for e in todays_ledger if e["kind"] == "payment_received")
    invoiced = sum(e["amount"] for e in todays_ledger if e["kind"] == "invoice_sent")
    lines.append("## What came in")
    lines.append(f"- Payments received: ${received} across {sum(1 for e in todays_ledger if e['kind'] == 'payment_received')} payment(s) (demo data)")
    lines.append(f"- Invoices sent: ${invoiced}")

    observations = data.get("observations", [])
    if observations:
        todays_obs = [o for o in observations if o.get("day_seen") == day]
        signups = sum(1 for o in observations if o["kind"] == "signup")
        comments = sum(1 for o in todays_obs if o["kind"] in ("page_comment", "group_comment"))
        claims = sum(1 for o in observations if o["kind"] == "payment_claim")
        expiring = sum(1 for o in todays_obs if o["kind"] == "trial_expiring")
        lines.append(f"- SquaresUp signups on the books: {signups} (real, from D1)")
        lines.append(f"- Roofer comments flagged today: {comments}")
        lines.append(f"- Payment claims awaiting your PayPal confirmation: {claims}")
        lines.append(f"- Trials expiring in the next 3 days: {expiring}")
        failed = [o for o in todays_obs if o["kind"] == "fact_check_failed"]
        for o in failed:
            lines.append(f"- ⚠ {o['text']}")
    lines.append("")

    executed_today = [e for e in data["executed_log"] if e["day"] == day]
    lines.append("## What went out (approved by you)")
    lines += [f"- {e['title']}" for e in executed_today] or ["- Nothing yet — approvals execute here."]
    lines.append("")

    pending = state.actions_with_status("pending")
    lines.append(f"## What needs your yes ({len(pending)})")
    lines += [f"- [{a['id']}] ({a['department']}) {a['title']}" for a in pending] or ["- Queue is clear."]
    lines.append("")

    board = board if board is not None else scoreboard_mod.load_default()
    lines.append("## Scoreboard — what Maya has learned")
    top = board.top_performer()
    if top is None:
        lines.append(
            "- No results recorded yet — Maya is drafting unweighted. "
            "Record a published post's real numbers with "
            "`python -m company_os record-outcome` and she starts learning."
        )
    else:
        lines.append(
            f"- Top performer: [{top['post_id']}] \"{top['hook']}\" ({top['angle']} angle, {top['date']}) — "
            f"{top['comments']} comments, {top['replies']} replies, {top['signups']} signups, {top['sales']} sales."
        )
        lines.append(f"- Learned: {board.learned_line()}")
    lines.append("")

    memory = memory if memory is not None else memory_mod.MemoryLog.for_state(state.path)
    lines.append("## Memory — what the company remembers")
    recent = memory.recent(3)
    if not recent:
        lines.append("- Memory log is empty — nothing recorded yet. Runs and executions land here as they happen.")
    else:
        lines += [f"- [day {e['day']}] {e['text']}" for e in recent]
    lines.append("")

    coverage = (data.get("coverage") or {}).get(str(day), {})
    lines.append("## Coverage — what is actually being watched")
    lines.append(
        "- Page inbox: not covered — Page DMs can't be read through any connected tool; "
        "check Meta Business Suite for Page messages. (hello@squaresup.ca email IS covered — it lands in Gmail.)"
    )
    if coverage.get("llm"):
        lines.append(f"- Draft engine: {coverage['llm']}")
    for err in coverage.get("adapter_errors", []):
        lines.append(f"- ⚠ Adapter failed today: {err}")
    for note in coverage.get("notes", []):
        lines.append(f"- ⚠ {note}")
    lines.append("")
    lines.append("_Approve with: `python -m company_os approve <id>` (or `--all`). Nothing on this page went live without your yes._")
    return "\n".join(lines) + "\n"
