"""Tests for the six-piece blueprint upgrades (v0.5).

Piece 1 context, Piece 2 skills, Piece 3 memory, Piece 5 schedules,
Piece 6 board. (Piece 4 — tools behind the gate — is covered by
test_gate.py; it was already the architecture.)
"""

import json

import pytest

from company_os import context as context_mod
from company_os import engine, gate, memory_log, schedules, skills
from company_os.board import render_board, stuck_items
from company_os.brief import render_brief
from company_os.state import State


class RecordingLLM:
    """Fake LLM that remembers every prompt it was given."""

    def __init__(self):
        self.prompts = []

    def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return "draft text"


# -- Piece 1: context -------------------------------------------------------

def _write_context(folder, filename, status, body="Real facts here."):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / filename).write_text(f"STATUS: {status}\n\n{body}\n")


def test_context_ignores_template_files(tmp_path):
    _write_context(tmp_path, "01-business.md", "TEMPLATE — not filled in yet")
    ctx = context_mod.BusinessContext.load(tmp_path)
    assert not ctx.is_configured
    assert ctx.block() == ""
    assert ctx.skipped == ["01-business.md"]


def test_context_loads_filled_files_and_strips_status(tmp_path):
    _write_context(tmp_path, "02-prices.md", "FILLED IN", body="Everything costs $10.")
    ctx = context_mod.BusinessContext.load(tmp_path)
    assert ctx.is_configured
    assert "Everything costs $10." in ctx.block()
    assert "STATUS:" not in ctx.block()


def test_context_reaches_agent_prompts_only_when_filled(tmp_path):
    _write_context(tmp_path, "01-business.md", "FILLED IN", body="We sell roof scopes.")
    ctx = context_mod.BusinessContext.load(tmp_path)
    llm = RecordingLLM()
    state = State(tmp_path / "state.json")
    engine.run_day(state, llm=llm, context=ctx, memory=memory_log.MemoryLog(tmp_path / "m.jsonl"))
    assert llm.prompts, "departments should have drafted"
    assert all("We sell roof scopes." in p for p in llm.prompts)

    bare = context_mod.BusinessContext.load(tmp_path / "missing")
    llm2 = RecordingLLM()
    state2 = State(tmp_path / "state2.json")
    engine.run_day(state2, llm=llm2, context=bare, memory=memory_log.MemoryLog(tmp_path / "m2.jsonl"))
    assert all("Business context" not in p for p in llm2.prompts)


def test_shipped_context_folder_is_all_templates():
    ctx = context_mod.load_default()
    assert not ctx.is_configured
    assert len(ctx.skipped) == 6  # the six fill-in files, none pretending to be facts


# -- Piece 2: skills --------------------------------------------------------

def test_shipped_skills_library_loads():
    library = skills.load_skills()
    assert len(library) == 2
    by_role = {s.used_by for s in library}
    assert by_role == {"CMO", "COO"}
    cmo = skills.for_department(library, "CMO")
    assert len(cmo) == 1 and "approval gate" in cmo[0].steps


def test_malformed_skill_fails_loudly(tmp_path):
    (tmp_path / "bad.md").write_text("# Skill: No trigger\nUsed by: CMO\n\n1. Do stuff.\n")
    with pytest.raises(skills.SkillError):
        skills.load_skills(tmp_path)


# -- Piece 3: memory ----------------------------------------------------------

def test_memory_log_appends_reads_and_searches(tmp_path):
    log = memory_log.MemoryLog(tmp_path / "memory.jsonl")
    log.record("day_run", "Day 1: 6 proposals queued", day=1, ts=100)
    log.record("execution", "Executed: Publish post", day=1, ts=200)
    assert len(log) == 2
    assert log.recent(1)[0]["kind"] == "execution"
    assert [e["kind"] for e in log.search("publish")] == ["execution"]
    # A fresh instance reads the same record back — memory persists.
    assert len(memory_log.MemoryLog(tmp_path / "memory.jsonl")) == 2


def test_run_day_and_execution_are_remembered(tmp_path):
    state = State(tmp_path / "state.json")
    mem = memory_log.MemoryLog(tmp_path / "memory.jsonl")
    engine.run_day(state, memory=mem)
    assert any(e["kind"] == "day_run" for e in mem.entries())
    for a in state.actions_with_status("pending"):
        gate.approve(state, a["id"])
    engine.execute_approved(state, memory=mem)
    assert any(e["kind"] == "execution" for e in mem.entries())
    brief = render_brief(state, memory=mem)
    assert "## Memory — what the company remembers" in brief


# -- Piece 5: schedules -------------------------------------------------------

def test_shipped_schedules_are_valid():
    entries = schedules.load_schedules()
    assert len(entries) == 4
    assert all(e["command"] in schedules.KNOWN_COMMANDS for e in entries)


def test_cron_expression_conversion():
    assert schedules.cron_expression({"days": "daily", "time": "07:30"}) == "30 7 * * *"
    assert schedules.cron_expression({"days": "monday", "time": "07:15"}) == "15 7 * * 1"
    assert schedules.cron_expression({"days": "weekdays", "time": "16:00"}) == "0 16 * * 1-5"


def test_schedule_pointing_at_nothing_real_is_rejected(tmp_path):
    bad = tmp_path / "schedules.json"
    bad.write_text(json.dumps({"schedules": [
        {"name": "Nope", "when": {"days": "daily", "time": "07:30"},
         "command": "launch-the-rockets", "description": "not a real command"},
    ]}))
    with pytest.raises(schedules.ScheduleError):
        schedules.load_schedules(bad)


# -- Piece 6: board -----------------------------------------------------------

def test_board_has_three_columns_and_honest_empties(tmp_path):
    state = State(tmp_path / "state.json")
    board = render_board(state)
    assert "## Done (0)" in board
    assert "## Waiting for your yes (0)" in board
    assert "## Stuck (0)" in board
    assert "Nothing stuck." in board


def test_board_stuck_surfaces_claims_failures_and_adapter_errors(tmp_path):
    state = State(tmp_path / "state.json")
    engine.run_day(state)
    state.data["observations"].append(
        {"kind": "payment_claim", "key": "k1", "day_seen": 1, "text": "Claimed $79 from a@b.c"})
    state.data["observations"].append(
        {"kind": "fact_check_failed", "key": "k2", "day_seen": 1, "text": "Draft cited an unbacked number"})
    state.data["coverage"]["1"] = {"adapter_errors": ["facebook: timeout"], "notes": [], "llm": "stub"}
    items = stuck_items(state)
    assert len(items) == 3
    board = render_board(state)
    assert "## Stuck (3)" in board
    assert "PayPal confirmation" in board
