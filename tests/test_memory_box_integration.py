"""Memory in a Box × Company OS integration.

Proves the memory layer drops in without touching the gate:

- one real SquaresUp cycle (fixture adapters, the shapes verified live
  2026-11-28) runs with memory on: vault facts seeded, prompts packed,
  run written back as facts + episodes, consolidation run;
- every pack assembled during the cycle respects its token budget;
- a fact written by one executive is recallable by another, source intact;
- a superseded fact returns the correction, never the stale claim;
- proposals still land as *pending* — memory changes nothing about who
  approves or executes.
"""

import pytest

from company_os import engine, memory_box, proof_vault
from company_os.llm import StubLLM
from company_os.state import State

from test_squaresup import NOW, live_adapters

BUDGET = memory_box.DEFAULT_PACK_BUDGET


@pytest.fixture()
def memory(tmp_path):
    mem = memory_box.CompanyMemory(tmp_path / "memory-box")
    yield mem
    mem.close()


def _run_cycle(tmp_path, memory):
    state = State(tmp_path / "state.json")
    fb, d1, gmail = live_adapters()
    return engine.run_squaresup_day(
        state, llm=StubLLM(), fb=fb, d1=d1, gmail=gmail, now=NOW, memory=memory,
    ), state


def test_cycle_with_memory_completes_and_records(tmp_path, memory):
    summary, state = _run_cycle(tmp_path, memory)

    assert summary["adapter_errors"] == []
    assert summary["proposed"], "the cycle should still propose work"
    # Gate untouched: everything pending, nothing executed.
    assert all(a["status"] == "pending" for a in summary["proposed"])
    assert state.data["executed_log"] == []

    report = summary["memory"]
    assert report["facts_written"] > 0
    assert report["episodes_written"] >= 1
    assert report["packs_during_run"] > 0
    assert "archived_count" in report["consolidation"]

    episodes = memory.mem.episodes()
    assert any("Day 1 (SquaresUp)" in e["text"] for e in episodes)
    assert any("queued at the approval gate" in e["text"] for e in episodes)


def test_vault_facts_seeded_with_sources(tmp_path, memory):
    _run_cycle(tmp_path, memory)
    facts = memory.mem.facts()
    benchmark = [f for f in facts if "621" in f["claim"]]
    assert benchmark, "the LiDAR benchmark claim should be seeded from the vault"
    assert "accuracy-benchmark" in benchmark[0]["source"]
    assert all(f["source"] for f in facts), "no fact without a source, ever"


def test_packs_respect_budget_during_cycle(tmp_path, memory):
    _run_cycle(tmp_path, memory)
    reports = memory._wrapper.pack_reports
    assert reports, "executive prompts should have been packed"
    for report in reports:
        assert report["packed_tokens"] <= BUDGET
        assert report["packed_tokens"] <= report["naive_tokens"]


def test_role_pack_report_measures_savings(tmp_path, memory):
    _run_cycle(tmp_path, memory)
    report = memory.role_pack_report()
    assert set(report["per_role"]) == {"CEO", "CMO", "CRO", "COO", "CFO", "ENG"}
    assert report["packed_tokens"] < report["naive_tokens"]
    assert report["savings_pct"] > 0
    for role_report in report["per_role"].values():
        assert role_report["packed_tokens"] <= BUDGET


def test_fact_written_by_cfo_recalled_by_cro(memory):
    # Tom (CFO) writes a fact during his pass…
    memory.mem.remember(
        "SquaresUp payment claim",
        "dan@roofco.ca claimed $79 CAD via PayPal, awaiting confirmation",
        source="Tom Okafor, CFO (payment_claim pay1)",
        salience=0.8,
    )
    # …and Derek's (CRO) pack for a follow-up task surfaces it, source intact.
    pack = memory.mem.pack(
        "Follow up the payment claim from dan@roofco.ca about the $79 CAD PayPal payment",
        budget=BUDGET,
    )
    assert "dan@roofco.ca claimed $79 CAD" in pack.context
    assert "Tom Okafor, CFO" in pack.context


def test_superseded_fact_returns_correction(memory):
    memory.mem.remember(
        "SquaresUp pricing",
        "SquaresUp costs $69 CAD per month flat",
        source="old launch draft",
        date="2026-11-01",
        salience=0.9,
    )
    memory.mem.correct(
        "SquaresUp pricing",
        "SquaresUp costs $79 CAD per month flat",
        source="owner decision, 2026-11-27",
        date="2026-11-27",
    )
    pack = memory.mem.pack("What is the SquaresUp pricing per month?", budget=BUDGET)
    assert "$79 CAD" in pack.context
    assert "$69 CAD" not in pack.context
    # The stale claim is retained as history, marked superseded — not deleted.
    assert len(memory.mem.facts(status="superseded")) == 1
