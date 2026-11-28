"""CLI for Agent Company OS.

    python -m company_os run-day          # CEO + departments propose a day of work (demo data)
    python -m company_os run-squaresup    # one REAL SquaresUp day: monitor → draft → queue
    python -m company_os record-outcome --post-id ID --angle A --hook H --date YYYY-MM-DD [--comments N --replies N --signups N --sales N]
                                          # record a published post's REAL results on Maya's scoreboard
    python -m company_os approvals        # list the approval queue
    python -m company_os approve a001     # approve one item  (or: approve --all)
    python -m company_os reject a001      # reject one item
    python -m company_os execute          # execute everything approved
    python -m company_os brief            # print the morning one-page brief
    python -m company_os dashboard [--out PATH]  # render the Company Brain one-page dashboard (HTML)
    python -m company_os board            # the board: done / waiting for your yes / stuck
    python -m company_os context          # what business context is loaded (Piece 1)
    python -m company_os skills           # list the skills library (Piece 2)
    python -m company_os memory [--search TERM]   # the company memory log (Piece 3)
    python -m company_os schedule [--crontab]     # what runs on its own (Piece 5)
"""

from __future__ import annotations

import argparse
import sys

from . import context as context_mod
from . import dashboard as dashboard_mod
from . import engine, gate, memory_log as memory_mod, schedules as schedules_mod
from . import scoreboard as scoreboard_mod, skills as skills_mod
from .board import render_board
from .brief import render_brief
from .state import State


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="company_os", description="Agent Company OS — agents propose, you approve.")
    parser.add_argument("--state", default=None, help="path to the state JSON file")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run-day")
    sub.add_parser("run-squaresup")
    sub.add_parser("approvals")
    sub.add_parser("brief")
    p_dash = sub.add_parser("dashboard")
    p_dash.add_argument("--out", default=None, help="output HTML path (default: dashboard/index.html in the repo)")
    sub.add_parser("board")
    sub.add_parser("context")
    sub.add_parser("skills")
    sub.add_parser("execute")
    p_memory = sub.add_parser("memory")
    p_memory.add_argument("--search", default=None, help="only entries containing this term")
    p_schedule = sub.add_parser("schedule")
    p_schedule.add_argument("--crontab", action="store_true", help="print ready-to-paste crontab lines")
    p_approve = sub.add_parser("approve")
    p_approve.add_argument("action_id", nargs="?", help="action id, e.g. a001")
    p_approve.add_argument("--all", action="store_true", help="approve everything pending")
    p_reject = sub.add_parser("reject")
    p_reject.add_argument("action_id")
    p_rec = sub.add_parser("record-outcome")
    p_rec.add_argument("--post-id", required=True)
    p_rec.add_argument("--angle", required=True)
    p_rec.add_argument("--hook", required=True)
    p_rec.add_argument("--date", required=True, help="YYYY-MM-DD the item was published")
    for metric in scoreboard_mod.METRICS:
        p_rec.add_argument(f"--{metric}", type=int, default=0)

    args = parser.parse_args(argv)
    state = State(args.state) if args.state else State()

    try:
        if args.cmd == "run-day":
            summary = engine.run_day(state)
            print(f"Day {summary['day']} complete. CEO goals in force: {len(summary['goals'])}.")
            print(f"{len(summary['proposed'])} action(s) proposed and queued for your approval:")
            for a in summary["proposed"]:
                print(f"  [{a['id']}] ({a['department']}) {a['title']}")
            print("\nNothing has gone live. Review with `approvals`, then `approve` / `reject`.")
        elif args.cmd == "run-squaresup":
            summary = engine.run_squaresup_day(state)
            print(f"SquaresUp day {summary['day']} complete. Draft engine: {summary['llm']}.")
            print(f"{len(summary['new_observations'])} new real observation(s) from Facebook, D1 and Gmail.")
            for err in summary["adapter_errors"]:
                print(f"  ⚠ adapter error: {err}")
            print(f"{len(summary['proposed'])} action(s) proposed and queued for your approval:")
            for a in summary["proposed"]:
                print(f"  [{a['id']}] ({a['department']}) {a['title']}")
            print("\nNothing has been posted or sent. Execution is audit-log-only in Phase 1.")
        elif args.cmd == "approvals":
            pending = state.actions_with_status("pending")
            if not pending:
                print("Approval queue is clear.")
            for a in pending:
                print(f"[{a['id']}] ({a['department']}) {a['title']}\n    {a['detail']}")
        elif args.cmd == "approve":
            ids = [a["id"] for a in state.actions_with_status("pending")] if args.all else [args.action_id]
            if not ids or ids == [None]:
                parser.error("approve needs an action id or --all")
            for action_id in ids:
                gate.approve(state, action_id)
                print(f"Approved {action_id}.")
            state.save()
        elif args.cmd == "reject":
            gate.reject(state, args.action_id)
            state.save()
            print(f"Rejected {args.action_id}. It will never execute.")
        elif args.cmd == "execute":
            done = engine.execute_approved(state)
            if not done:
                print("Nothing approved — nothing executed. The gate holds.")
            for e in done:
                print(f"EXECUTED [{e['action_id']}] {e['title']}")
        elif args.cmd == "record-outcome":
            board = scoreboard_mod.load_default()
            entry = board.record(
                post_id=args.post_id, angle=args.angle, hook=args.hook, date=args.date,
                comments=args.comments, replies=args.replies, signups=args.signups, sales=args.sales,
            )
            board.save()
            print(f"Recorded [{entry['post_id']}] on the scoreboard "
                  f"({entry['comments']} comments, {entry['replies']} replies, "
                  f"{entry['signups']} signups, {entry['sales']} sales).")
            learned = board.learned_line()
            if learned:
                print(f"Maya learned: {learned}")
        elif args.cmd == "brief":
            print(render_brief(state), end="")
        elif args.cmd == "dashboard":
            out = dashboard_mod.write_dashboard(state, args.out)
            print(f"Dashboard written to {out} — rendered from real state only; empty sources show empty.")
        elif args.cmd == "board":
            ctx = context_mod.load_default()
            print(render_board(state, context_line=ctx.summary_line()), end="")
        elif args.cmd == "context":
            ctx = context_mod.load_default()
            print(ctx.summary_line())
            for name in ctx.skipped:
                print(f"  - {name}: still a template — fill it in and set its status line to 'STATUS: FILLED IN'.")
        elif args.cmd == "skills":
            library = skills_mod.load_skills()
            if not library:
                print("Skills library is empty — write down a job you do twice into skills/.")
            for s in library:
                print(f"[{s.used_by}] {s.name} ({s.source})\n    Trigger: {s.trigger}")
        elif args.cmd == "memory":
            log = memory_mod.MemoryLog.for_state(state.path)
            entries = log.search(args.search) if args.search else log.recent(10)
            if not entries:
                print("Memory log is empty — nothing recorded yet." if not args.search
                      else f"No memory entries mention '{args.search}'.")
            for e in entries:
                print(f"[day {e['day']}] ({e['kind']}) {e['text']}")
        elif args.cmd == "schedule":
            entries = schedules_mod.load_schedules()
            print(schedules_mod.render_crontab(entries) if args.crontab
                  else schedules_mod.render_schedule(entries), end="")
    except gate.GateError as exc:
        print(f"Gate: {exc}", file=sys.stderr)
        return 1
    except (skills_mod.SkillError, schedules_mod.ScheduleError) as exc:
        print(f"Config: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
