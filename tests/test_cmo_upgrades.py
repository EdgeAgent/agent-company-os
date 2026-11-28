"""CMO upgrades: the Proof Vault (Maya may only cite verified claims) and
the Scoreboard (Maya learns from recorded real outcomes). All offline —
fixtures mirror the protected facts and the deterministic hook generator."""

import pytest

from company_os import hormozi, proof_vault, scoreboard, squaresup, squaresup_agents
from company_os.brief import render_brief
from company_os.llm import StubLLM
from company_os.state import State

HOOKS = hormozi.generate_hooks(
    product="SquaresUp", audience="roofers",
    pain="paying per-roof fees for every measurement",
    outcome="every roof measured for one flat monthly price",
)


def seeded_vault(tmp_path):
    return proof_vault.ProofVault.load(tmp_path / "vault.json")  # missing file → seeded


# ---------------------------------------------------------------------------
# Proof Vault
# ---------------------------------------------------------------------------

def test_vault_seeds_the_verified_squaresup_facts(tmp_path):
    vault = seeded_vault(tmp_path)
    backed = vault.backed_values()
    for value in ("621", "3.6%", "0.6°", "$79 CAD", "$8,519.01", "squaresup.ca", "free"):
        assert value in backed
    for claim in vault.claims:
        assert claim["source"] and claim["verified_on"]  # every claim carries its provenance


def test_vault_cited_claims_pass(tmp_path):
    vault = seeded_vault(tmp_path)
    problems = squaresup_agents.check_draft(
        squaresup.FACTS_BLOCK, required=squaresup.REQUIRED_POST_MARKERS, vault=vault
    )
    assert problems == []


def test_vault_uncited_number_is_rejected(tmp_path):
    vault = seeded_vault(tmp_path)
    draft = f"{squaresup.FACTS_BLOCK}\nMost roofers save $499 a year with this."
    problems = squaresup_agents.check_draft(draft, required=squaresup.REQUIRED_POST_MARKERS, vault=vault)
    assert any("$499" in p and "Proof Vault" in p for p in problems)


def test_vault_uncited_guarantee_language_is_rejected(tmp_path):
    vault = seeded_vault(tmp_path)
    draft = f"{squaresup.FACTS_BLOCK}\nAnd if you don't love it, you get a full refund."
    problems = squaresup_agents.check_draft(draft, vault=vault)
    assert any("refund" in p for p in problems)
    # …while the real, on-file guarantee name passes.
    ok = f"{squaresup.FACTS_BLOCK}\nBacked by The Verified-Squares Guarantee."
    assert squaresup_agents.check_draft(ok, vault=vault) == []


def test_vault_roundtrip_through_json(tmp_path):
    path = tmp_path / "vault.json"
    vault = proof_vault.ProofVault.load(path)
    vault.add_claim(
        claim_id="crew-count", text="Two crews run SquaresUp installs.",
        values=["2"], source="Kevin, confirmed on the tools", verified_on="2026-11-28",
    )
    vault.save()
    reloaded = proof_vault.ProofVault.load(path)
    assert reloaded.get("crew-count")["values"] == ["2"]
    assert reloaded.uncited_problems("We run 2 crews.") == []
    with pytest.raises(ValueError):
        reloaded.add_claim(claim_id="crew-count", text="dup", values=[], source="x", verified_on="2026-11-28")


class InventingLLM:
    """A 'model' that makes up a stat — the vault must stop its draft."""

    def complete(self, prompt: str) -> str:
        return "Roofers tell us 9 out of 10 crews save $1,200 in the first month. Every time."


def test_cmo_post_with_invented_stat_is_rejected_before_queueing(tmp_path):
    state = State(tmp_path / "state.json")
    state.data["day"] = 1
    result = squaresup_agents.cmo_daily_post(
        state, InventingLLM(), "test double",
        vault=seeded_vault(tmp_path), board=scoreboard.Scoreboard(),
    )
    assert result is None
    assert state.data["actions"] == []  # nothing reached the gate
    failed = [o for o in state.data["observations"] if o["kind"] == "fact_check_failed"]
    assert len(failed) == 1
    assert "Proof Vault" in failed[0]["text"]  # the rejection lands in the brief


# ---------------------------------------------------------------------------
# Scoreboard
# ---------------------------------------------------------------------------

def test_scoreboard_empty_state_is_honest(tmp_path):
    board = scoreboard.Scoreboard.load(tmp_path / "board.json")  # missing file → empty
    assert board.entries == []
    assert board.angle_weights() == {}
    assert board.top_performer() is None
    assert board.learned_line() is None
    assert "no recorded outcomes yet" in board.drafting_note()

    state = State(tmp_path / "state.json")
    brief = render_brief(state, board=board)
    assert "No results recorded yet" in brief
    assert "drafting unweighted" in brief


def test_scoreboard_record_and_roundtrip(tmp_path):
    path = tmp_path / "board.json"
    board = scoreboard.Scoreboard.load(path)
    board.record(post_id="p1", angle="benchmark", hook=HOOKS[0], date="2026-11-28",
                 comments=12, replies=3, signups=2, sales=1)
    board.save()
    reloaded = scoreboard.Scoreboard.load(path)
    assert reloaded.entries[0]["post_id"] == "p1"
    assert reloaded.top_performer()["post_id"] == "p1"
    with pytest.raises(ValueError):
        board.record(post_id="bad", angle="x", hook="y", date="2026-11-28", sales=-1)


def test_scoreboard_weighting_changes_mayas_picks(tmp_path):
    board = scoreboard.Scoreboard()
    # Day 1 rotation would pick "free scope" and HOOKS[0]. Record proof that
    # "benchmark" + HOOKS[2] are what actually worked.
    board.record(post_id="p1", angle="benchmark", hook=HOOKS[2], date="2026-11-27",
                 comments=20, replies=5, signups=3, sales=1)
    board.record(post_id="p2", angle="free scope", hook=HOOKS[0], date="2026-11-27", comments=2)

    assert board.angle_weights()["benchmark"] > board.angle_weights()["free scope"]
    assert squaresup_agents._choose_angle(1, board) == "benchmark"
    assert squaresup_agents._choose_hook(HOOKS, board) == HOOKS[2]
    assert "benchmark" in board.learned_line()

    state = State(tmp_path / "state.json")
    state.data["day"] = 1
    post = squaresup_agents.cmo_daily_post(
        state, StubLLM(), "stub", vault=seeded_vault(tmp_path), board=board,
    )
    assert post is not None
    assert "benchmark angle" in post["title"]
    assert HOOKS[2] in post["detail"]
    assert "Scoreboard:" in post["detail"] and "Top performer" in post["detail"]

    brief = render_brief(state, board=board)
    assert "Top performer: [p1]" in brief
    assert "Learned:" in brief and "benchmark" in brief


def test_cmo_post_unweighted_without_outcomes(tmp_path):
    state = State(tmp_path / "state.json")
    state.data["day"] = 1
    post = squaresup_agents.cmo_daily_post(
        state, StubLLM(), "stub",
        vault=seeded_vault(tmp_path), board=scoreboard.Scoreboard(),
    )
    assert post is not None
    assert "free scope angle" in post["title"]  # plain rotation, as before
    assert "drafting unweighted" in post["detail"]
    assert post["status"] == "pending"  # the gate is untouched: queued, not executed
    assert state.data["executed_log"] == []
