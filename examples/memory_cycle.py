"""Run one SquaresUp C-suite cycle on Memory in a Box memory, and print
the measured token comparison.

Uses the fixture adapters from tests/test_squaresup.py (the connector
shapes verified live on 2026-11-28) in a throwaway directory — no live
accounts, no real state file. The executives propose through the gate
exactly as in production; nothing is approved or executed.

    PYTHONPATH=. python3 examples/memory_cycle.py
"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))

from company_os import engine, memory_box  # noqa: E402
from company_os.llm import StubLLM  # noqa: E402
from company_os.state import State  # noqa: E402
from test_squaresup import NOW, live_adapters  # noqa: E402


def main():
    tmp = Path(tempfile.mkdtemp())
    state = State(tmp / "state.json")
    memory = memory_box.CompanyMemory.for_state(state.path)
    fb, d1, gmail = live_adapters()

    summary = engine.run_squaresup_day(
        state, llm=StubLLM(), fb=fb, d1=d1, gmail=gmail, now=NOW, memory=memory,
    )

    print(f"Day {summary['day']} — {len(summary['proposed'])} proposal(s) queued, "
          f"all pending: {all(a['status'] == 'pending' for a in summary['proposed'])}")
    m = summary["memory"]
    print(f"Memory: {m['facts_written']} facts written, {m['episodes_written']} episodes, "
          f"consolidation archived {m['consolidation']['archived_count']}")
    print(f"During the run: {m['packs_during_run']} executive prompts packed — "
          f"{m['packed_tokens_during_run']} tokens vs {m['naive_tokens_during_run']} naive")

    report = memory.role_pack_report()
    print("\nPer-executive context pack (budget "
          f"{memory_box.DEFAULT_PACK_BUDGET} tokens each):")
    for role, r in report["per_role"].items():
        print(f"  {role}: packed {r['packed_tokens']} vs naive {r['naive_tokens']} "
              f"({r['included']['fact']} facts, {r['included']['episode']} episodes)")
    print(f"TOTAL: packed {report['packed_tokens']} vs naive {report['naive_tokens']} — "
          f"saved {report['saved_tokens']} tokens ({report['savings_pct']}%)")
    memory.close()


if __name__ == "__main__":
    main()
