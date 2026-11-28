"""The sixth seat: Ingrid Voss, Chief Engineer (added 2026-11-28).

She participates in both cycles — demo and SquaresUp — proposing
first-principles process reviews through the same gate as everyone
else. Nothing about her seat bypasses approval.
"""

from company_os import engine, squaresup_agents
from company_os.agents import ChiefEngineer
from company_os.llm import StubLLM
from company_os.state import State

from test_squaresup import NOW, live_adapters


def test_engineer_proposes_in_demo_day(tmp_path):
    state = State(tmp_path / "state.json")
    summary = engine.run_day(state, llm=StubLLM())
    eng = [a for a in summary["proposed"] if a["department"] == "ENG"]
    assert len(eng) == 1
    assert eng[0]["kind"] == "process_review"
    assert "Delete-before-automating review" in eng[0]["title"]
    assert "Ingrid Voss, Chief Engineer" in eng[0]["detail"]
    assert eng[0]["status"] == "pending"


def test_engineer_proposes_in_squaresup_cycle(tmp_path):
    state = State(tmp_path / "state.json")
    fb, d1, gmail = live_adapters()
    summary = engine.run_squaresup_day(
        state, llm=StubLLM(), fb=fb, d1=d1, gmail=gmail, now=NOW)
    eng = [a for a in summary["proposed"] if a["department"] == "ENG"]
    assert len(eng) == 1
    assert "raw part" in eng[0]["detail"]
    assert "deletion candidate" in eng[0]["detail"]
    assert all(a["status"] == "pending" for a in summary["proposed"])
    assert state.data["executed_log"] == []


def test_engineer_review_rotates_and_is_deterministic(tmp_path):
    state = State(tmp_path / "state.json")
    state.data["day"] = 1
    first = squaresup_agents.engineer_work(state, [])
    state.data["day"] = 2
    second = squaresup_agents.engineer_work(state, [])
    assert first[0]["title"] != second[0]["title"]
    state.data["day"] = 1
    again = squaresup_agents.engineer_work(state, [])
    assert again[0]["title"] == first[0]["title"]


def test_chief_engineer_department_uses_persona():
    dept = ChiefEngineer(StubLLM())
    assert dept.persona.name == "Ingrid Voss"
    assert dept.persona.role == "ENG"
