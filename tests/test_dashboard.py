"""Dashboard tests — the Company Brain one-pager renders real state only."""

from company_os import engine, gate
from company_os.dashboard import (
    brief_to_html,
    build_dashboard,
    executive_status,
    squaresup_numbers,
    write_dashboard,
)
from company_os.proof_vault import ProofVault
from company_os.scoreboard import Scoreboard
from company_os.state import State

EMPTY_VAULT = ProofVault(claims=[])
EMPTY_BOARD = Scoreboard(entries=[])


def _dashboard(state, **kwargs):
    kwargs.setdefault("board", EMPTY_BOARD)
    kwargs.setdefault("vault", EMPTY_VAULT)
    kwargs.setdefault("generated_at", "2026-11-28 09:44")
    return build_dashboard(state, **kwargs)


def test_dashboard_has_all_sections_and_all_six_executives(tmp_path):
    page = _dashboard(State(tmp_path / "state.json"))
    for name in ("Atlas Reed", "Maya Brooks", "Derek Kane", "Priya Nair", "Tom Okafor", "Ingrid Voss"):
        assert name in page
    for section in ("The Approval Gate", "Today's Morning Brief", "Scoreboard",
                    "Proof Vault", "SquaresUp Programme"):
        assert section in page


def test_empty_state_is_honest(tmp_path):
    state = State(tmp_path / "state.json")
    page = _dashboard(state)
    assert "Queue is clear — nothing is waiting on you." in page
    assert "No outcomes recorded yet" in page
    assert "No adapter observations recorded yet" in page
    numbers = squaresup_numbers(state)
    assert numbers["users"] == 0
    assert numbers["payment_claims"] == 0
    assert numbers["page_comments"] == 0
    assert numbers["group_comments"] == 0


def test_dashboard_reflects_the_real_gate_queue(tmp_path):
    state = State(tmp_path / "state.json")
    a1 = gate.propose(state, department="CMO", kind="post", title="Pending post", detail="d", day=1)
    a2 = gate.propose(state, department="CFO", kind="invoice", title="Approved invoice", detail="d", day=1)
    a3 = gate.propose(state, department="CRO", kind="pitch", title="Rejected pitch", detail="d", day=1)
    gate.approve(state, a2["id"])
    gate.execute(state, a2["id"])
    gate.reject(state, a3["id"])
    page = _dashboard(state)
    assert "Waiting for your yes (1)" in page
    assert "Approved (1)" in page
    assert "Rejected (1)" in page
    assert "Pending post" in page
    assert "Approved invoice" in page
    assert "Rejected pitch" in page
    assert executive_status(state, "CMO")["counts"]["pending"] == 1


def test_dashboard_escapes_html_in_state(tmp_path):
    state = State(tmp_path / "state.json")
    gate.propose(state, department="CMO", kind="post",
                 title='<script>alert("x")</script>', detail="d", day=1)
    page = _dashboard(state)
    assert "<script>alert" not in page
    assert "&lt;script&gt;" in page


def test_squaresup_numbers_come_from_observations(tmp_path):
    state = State(tmp_path / "state.json")
    state.data["observations"] = [
        {"key": "d1-signup:1", "kind": "signup", "ref": 1},
        {"key": "d1-signup:2", "kind": "signup", "ref": 2},
        {"key": "d1-claim:1", "kind": "payment_claim", "ref": 1},
        {"key": "fb-comment:1", "kind": "page_comment", "ref": "p1"},
        {"key": "fb-comment:2", "kind": "page_comment", "ref": "p1"},
        {"key": "fb-comment:3", "kind": "group_comment", "ref": "g1"},
        {"key": "d1-trial_expiring:1", "kind": "trial_expiring", "ref": 1},
    ]
    numbers = squaresup_numbers(state)
    assert numbers["users"] == 2
    assert numbers["payment_claims"] == 1
    assert numbers["page_comments"] == 2
    assert numbers["group_comments"] == 1
    assert numbers["posts_with_comments"] == 2
    assert numbers["trials_expiring"] == 1
    page = _dashboard(state)
    assert "2 real observation" not in page  # 7 observations, not 2
    assert "7 real observation(s) on the books" in page


def test_scoreboard_numbers_render_when_recorded(tmp_path):
    board = Scoreboard(entries=[])
    board.record(post_id="post-1", angle="benchmark", hook="Checked a second way",
                 date="2026-11-28", comments=4, replies=2, signups=1, sales=0)
    page = _dashboard(State(tmp_path / "state.json"), board=board)
    assert "Checked a second way" in page
    assert '<span class="num">1</span> recorded outcome(s)' in page


def test_proof_vault_claims_render(tmp_path):
    vault = ProofVault(claims=[{"id": "x", "text": "A verified claim.",
                                "values": [], "source": "s", "verified_on": "2026-11-28"}])
    page = _dashboard(State(tmp_path / "state.json"), vault=vault)
    assert "A verified claim." in page
    assert "verified 2026-11-28" in page


def test_brief_is_embedded(tmp_path):
    state = State(tmp_path / "state.json")
    engine.run_day(state)
    page = _dashboard(state)
    assert "Morning Brief — Day" in page
    assert "What needs your yes" in page


def test_brief_to_html_subset():
    md = "# Title\n\n## Section\n\n- one\n- two **bold**\n\nA paragraph with `code`.\n"
    out = brief_to_html(md)
    assert "<h3>Title</h3>" in out
    assert "<h3>Section</h3>" in out
    assert "<li>one</li>" in out
    assert "<strong>bold</strong>" in out
    assert "<code>code</code>" in out


def test_brief_to_html_keeps_underscores_in_identifiers():
    md = "_Approve with: `python -m company_os approve` today._\n"
    out = brief_to_html(md)
    assert "<em>Approve with:" in out
    assert "company_os" in out
    assert "yes._" not in out and out.rstrip().endswith("</em></p>")


def test_write_dashboard_creates_the_file(tmp_path):
    out = write_dashboard(State(tmp_path / "state.json"), tmp_path / "dash" / "index.html",
                          board=EMPTY_BOARD, vault=EMPTY_VAULT, generated_at="2026-11-28 09:44")
    assert out.exists()
    assert "BUSINESS DASHBOARD" in out.read_text()
