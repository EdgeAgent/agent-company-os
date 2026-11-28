"""The morning one-page brief: what came in, what went out, what needs your yes."""

from __future__ import annotations

from .state import State


def render_brief(state: State) -> str:
    data = state.data
    day = data["day"]
    lines = [f"# Morning Brief — Day {day}", ""]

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
    lines.append("")

    executed_today = [e for e in data["executed_log"] if e["day"] == day]
    lines.append("## What went out (approved by you)")
    lines += [f"- {e['title']}" for e in executed_today] or ["- Nothing yet — approvals execute here."]
    lines.append("")

    pending = state.actions_with_status("pending")
    lines.append(f"## What needs your yes ({len(pending)})")
    lines += [f"- [{a['id']}] ({a['department']}) {a['title']}" for a in pending] or ["- Queue is clear."]
    lines.append("")
    lines.append("_Approve with: `python -m company_os approve <id>` (or `--all`). Nothing on this page went live without your yes._")
    return "\n".join(lines) + "\n"
