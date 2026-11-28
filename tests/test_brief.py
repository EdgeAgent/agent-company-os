from company_os import engine, gate
from company_os.brief import render_brief
from company_os.state import State


def test_brief_has_all_three_sections(tmp_path):
    state = State(tmp_path / "state.json")
    engine.run_day(state)
    brief = render_brief(state)
    assert "## What came in" in brief
    assert "## What went out" in brief
    assert "## What needs your yes" in brief


def test_brief_lists_pending_and_clears_after_approval(tmp_path):
    state = State(tmp_path / "state.json")
    engine.run_day(state)
    pending = state.actions_with_status("pending")
    brief = render_brief(state)
    assert f"What needs your yes ({len(pending)})" in brief
    for a in pending:
        gate.approve(state, a["id"])
    engine.execute_approved(state)
    brief = render_brief(state)
    assert "What needs your yes (0)" in brief
    assert "Queue is clear." in brief
