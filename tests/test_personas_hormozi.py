"""Personas shape the work; the Hormozi engine scores offers and refuses
invented guarantees."""

import pytest

from company_os import hormozi
from company_os.agents import CMO, DEMO_POLICIES
from company_os.llm import StubLLM
from company_os.personas import PERSONAS, get_persona
from company_os.state import State


def test_all_six_personas_exist_with_charters():
    assert set(PERSONAS) == {"CEO", "CMO", "CRO", "COO", "CFO", "ENG"}
    for persona in PERSONAS.values():
        assert persona.name and persona.voice and persona.optimises_for and persona.never_does
        assert persona.principles, f"{persona.role} is missing its operating principles"


def test_charter_principles_are_baked_in():
    # Founder-archetype operating principles, in our own words — the
    # charters carry the thinking, never a real person's name or likeness.
    assert "Saying no" in PERSONAS["CEO"].principles
    assert "customer actually feels" in PERSONAS["CEO"].principles
    assert "Work backwards" in PERSONAS["COO"].principles
    assert "measurable mechanisms" in PERSONAS["COO"].principles
    assert "what does it cost, what does it return" in PERSONAS["CFO"].principles
    assert "bleeds cash" in PERSONAS["CFO"].principles
    assert "value equation" in PERSONAS["CMO"].principles  # Maya keeps her engine
    eng = PERSONAS["ENG"]
    assert eng.name == "Ingrid Voss"
    assert "first principles" in eng.principles.lower()
    assert "deleting it" in eng.principles


def test_offer_builder_produces_scored_stack():
    offer = hormozi.build_offer(
        product="Demo Product", price=100, core_value=300,
        bonuses=[{"name": "Bonus A", "value": 50}, {"name": "Bonus B", "value": 25}],
        dream_outcome=8, perceived_likelihood=7, time_delay_days=3, effort=2,
    )
    assert [i["kind"] for i in offer["stack"]] == ["core", "bonus", "bonus"]
    assert offer["total_value"] == 375
    assert offer["value_to_price_ratio"] == 3.75
    assert offer["value_score"] > 0
    rendered = hormozi.render_offer(offer)
    assert "Bonus A" in rendered and "Value equation score" in rendered


def test_value_equation_rewards_likelihood_and_punishes_delay():
    fast = hormozi.value_equation_score(9, 9, 1, 1)
    slow = hormozi.value_equation_score(9, 9, 90, 1)
    assert fast > slow


def test_guarantee_builder_refuses_invented_refund():
    # DEMO_POLICIES has replacement + service policies, NO refund policy.
    with pytest.raises(hormozi.GuaranteeError):
        hormozi.build_guarantee(claim="money_back_refund", policies=DEMO_POLICIES)


def test_guarantee_builder_builds_from_real_policy():
    g = hormozi.build_guarantee(claim="replacement", policies=DEMO_POLICIES)
    assert g["based_on_policy_type"] == "replacement"
    assert "replace it free" in g["terms"]


def test_persona_shapes_department_draft(tmp_path):
    state = State(tmp_path / "state.json")
    state.data["day"] = 1
    actions = CMO(StubLLM()).work(state)
    assert actions, "CMO should propose work"
    maya = get_persona("CMO")
    assert all(maya.signoff in a["detail"] for a in actions)
    # And the Hormozi engine's output is in the queue, still only a proposal.
    offer_actions = [a for a in actions if a["kind"] == "offer"]
    assert offer_actions and "Value equation score" in offer_actions[0]["detail"]
    assert all(a["status"] == "pending" for a in actions)
