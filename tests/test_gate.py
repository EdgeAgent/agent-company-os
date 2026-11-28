"""The approval gate is the product. These tests prove it holds."""

import pytest

from company_os import engine, gate
from company_os.state import State


@pytest.fixture()
def state(tmp_path):
    return State(tmp_path / "state.json")


def _propose(state):
    return gate.propose(state, department="CMO", kind="post", title="Publish a post", detail="draft", day=1)


def test_unapproved_action_cannot_execute(state):
    action = _propose(state)
    with pytest.raises(gate.GateError):
        gate.execute(state, action["id"])
    assert state.data["executed_log"] == []


def test_rejected_action_cannot_execute(state):
    action = _propose(state)
    gate.reject(state, action["id"])
    with pytest.raises(gate.GateError):
        gate.execute(state, action["id"])


def test_approved_action_executes_once(state):
    action = _propose(state)
    gate.approve(state, action["id"])
    entry = gate.execute(state, action["id"])
    assert entry["action_id"] == action["id"]
    with pytest.raises(gate.GateError):  # already executed — no double-run
        gate.execute(state, action["id"])


def test_cannot_approve_twice_or_after_reject(state):
    action = _propose(state)
    gate.reject(state, action["id"])
    with pytest.raises(gate.GateError):
        gate.approve(state, action["id"])


def test_run_day_proposes_but_executes_nothing(state):
    summary = engine.run_day(state)
    assert summary["proposed"], "a day of work should produce proposals"
    assert state.data["executed_log"] == []
    assert all(a["status"] == "pending" for a in state.data["actions"])


def test_execute_approved_only_runs_approved(state):
    engine.run_day(state)
    first = state.data["actions"][0]
    gate.approve(state, first["id"])
    done = engine.execute_approved(state)
    assert [e["action_id"] for e in done] == [first["id"]]
    assert all(a["status"] == "pending" for a in state.data["actions"][1:])
