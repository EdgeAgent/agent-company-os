"""Phase 1 SquaresUp wiring: adapter parsers, queue integration, fact check,
brief coverage honesty. All fixtures mirror the connector output shapes
verified live on 2026-11-28 — no live accounts are touched."""

import pytest

from company_os import adapters, engine, hormozi, squaresup, squaresup_agents
from company_os.brief import render_brief
from company_os.llm import StubLLM, get_default_llm
from company_os.state import State

NOW = 1_764_000_000  # fixed clock for every fixture
DAY = 24 * 60 * 60

# ---------------------------------------------------------------------------
# Fixtures (shapes copied from live connector output)
# ---------------------------------------------------------------------------

PAGE_POSTS_RAW = {
    "results": [
        {
            "object_id": "post1",
            "published_time": "2026-11-28T05:07:37Z",
            "activity": [
                {"field": "reactions", "value": None, "rendered_text": "0"},
                {"field": "comment_count", "value": None, "rendered_text": "2"},
            ],
            "metadata": {"caption_excerpt": "ROOFERS: Stop paying per roof."},
        },
        {
            "object_id": "post2",
            "published_time": "2026-11-28T04:57:34Z",
            "activity": [{"field": "comment_count", "value": None, "rendered_text": "0"}],
            "metadata": {"caption_excerpt": None},
        },
    ]
}

COMMENTS_RAW = {
    "data": [
        {
            "id": "cmt1", "text": "How much is it? Interested in trying it on my crew's jobs",
            "created_time": NOW - 3600, "reply_count": 0,
            "comment_url": "https://facebook.com/comment/cmt1",
            "author_id": "u100", "author_name": "Roofer Dan",
        },
        {
            "id": "cmt2", "text": "Does it work on flat roofs?",
            "created_time": NOW - 1800, "reply_count": 0,
            "comment_url": "https://facebook.com/comment/cmt2",
            "author_id": "u101", "author_name": "Sam FlatRoof",
        },
    ],
    "summary": {"post_url": "https://facebook.com/61597254080481/posts/post1/"},
}

EMPTY_COMMENTS_RAW = {"data": [], "summary": {"post_url": "https://facebook.com/x"}}

USERS_ROWS = [
    {"id": "usr1", "email": "dan@roofco.ca", "company": "RoofCo", "plan_state": "trial",
     "trial_ends_at": NOW + 2 * DAY, "paid_until": None, "created_at": NOW - 5 * DAY},
    {"id": "usr2", "email": "sam@flat.ca", "company": "FlatCo", "plan_state": "trial",
     "trial_ends_at": NOW - DAY, "paid_until": None, "created_at": NOW - 12 * DAY},
    {"id": "usr3", "email": "pat@paid.ca", "company": "PaidCo", "plan_state": "active",
     "trial_ends_at": NOW - 20 * DAY, "paid_until": NOW + 30 * DAY, "created_at": NOW - 40 * DAY},
]

CLAIM_ROWS = [
    {"id": "pay1", "status": "claimed", "amount": 79, "currency": "CAD",
     "paypal_email": "dan@roofco.ca", "created_at": NOW - 7200, "account_email": "dan@roofco.ca"},
]

GMAIL_RAW = {
    "messages": [
        {"id": "msg1", "from": "Mike <mike@roofs.ca>", "subject": "Can't log in",
         "date": "Fri, 28 Nov 2026 01:00:00 +0000", "snippet": "The login link expired before I used it",
         "message_sent_at": {"utc": "2026-11-28T01:00:00Z"}},
    ]
}


def d1_raw(rows):
    return {"success": True, "result": [{"results": rows, "success": True}]}


def fb_runner(argv):
    if argv[1:3] == ["pages", "posts"]:
        return PAGE_POSTS_RAW
    post_id = argv[argv.index("--post-id") + 1]
    return COMMENTS_RAW if post_id == "post1" else EMPTY_COMMENTS_RAW


def d1_runner(argv):
    sql = argv[-1]
    body = __import__("json").loads(sql)
    return d1_raw(USERS_ROWS) if "FROM users" in body["sql"] else d1_raw(CLAIM_ROWS)


def gmail_runner(argv):
    return GMAIL_RAW


def live_adapters():
    return (
        adapters.FacebookAdapter(runner=fb_runner),
        adapters.D1Adapter(runner=d1_runner),
        adapters.GmailAdapter(runner=gmail_runner),
    )


# ---------------------------------------------------------------------------
# Parsers
# ---------------------------------------------------------------------------

def test_parse_page_posts():
    posts = adapters.parse_page_posts(PAGE_POSTS_RAW)
    assert [p["post_id"] for p in posts] == ["post1", "post2"]
    assert posts[0]["comment_count"] == 2
    assert posts[1]["comment_count"] == 0


def test_parse_comments_shape():
    comments = adapters.parse_comments(COMMENTS_RAW, source="facebook_page", post_id="post1")
    assert len(comments) == 2
    assert comments[0]["kind"] == "page_comment"
    assert comments[0]["author"] == "Roofer Dan"
    assert comments[0]["key"] == "fb-comment:cmt1"
    assert comments[0]["post_url"].endswith("post1/")


def test_parse_gmail_triage():
    mail = adapters.parse_gmail_triage(GMAIL_RAW)
    assert len(mail) == 1
    assert mail[0]["kind"] == "support_email"
    assert "Can't log in" in mail[0]["text"]


def test_observations_from_d1_kinds():
    obs = adapters.observations_from_d1(USERS_ROWS, CLAIM_ROWS, NOW)
    kinds = {(o["kind"], o["meta"].get("email")) for o in obs}
    assert ("signup", "dan@roofco.ca") in kinds
    assert ("trial_expiring", "dan@roofco.ca") in kinds
    assert ("trial_expired", "sam@flat.ca") in kinds
    assert ("payment_claim", "dan@roofco.ca") in kinds
    # The paid, active user produces a signup observation only — no trial noise.
    assert not any(o["kind"].startswith("trial") and o["meta"].get("email") == "pat@paid.ca" for o in obs)


def test_facebook_adapter_collects_page_and_group_comments():
    fb = adapters.FacebookAdapter(runner=fb_runner)
    obs = fb.collect()
    page = [o for o in obs if o["kind"] == "page_comment"]
    assert len(page) == 2  # group post IDs fall through to the empty fixture


# ---------------------------------------------------------------------------
# Fact check + guarantee discipline
# ---------------------------------------------------------------------------

def test_fact_check_catches_unapproved_tolerance_numbers():
    draft = f"{squaresup.FACTS_BLOCK}\nCovers you past half a square or 50 sq ft."
    problems = squaresup_agents.check_draft(draft, required=squaresup.REQUIRED_POST_MARKERS)
    assert any("half a square" in p for p in problems)


def test_fact_check_catches_dropped_price():
    problems = squaresup_agents.check_draft("Great tool, see squaresup.ca, first one free",
                                             required=squaresup.REQUIRED_POST_MARKERS)
    assert any("$79 CAD" in p for p in problems)


def test_squaresup_guarantee_built_from_real_policy_only():
    g = squaresup.squaresup_guarantee()
    assert g["name"] == "The Verified-Squares Guarantee"
    assert g["based_on_policy_type"] == "service_commitment"
    with pytest.raises(hormozi.GuaranteeError):
        hormozi.build_guarantee(claim="money_back_refund", policies=squaresup.SQUARESUP_POLICIES)


def test_default_llm_is_stub_without_configuration(monkeypatch):
    monkeypatch.delenv("COMPANY_OS_LLM_BASE_URL", raising=False)
    llm, label = get_default_llm()
    assert isinstance(llm, StubLLM)
    assert "stub" in label


# ---------------------------------------------------------------------------
# Queue integration: a full Phase 1 day over fixture-backed adapters
# ---------------------------------------------------------------------------

def test_run_squaresup_day_queues_real_work(tmp_path):
    state = State(tmp_path / "state.json")
    fb, d1, gmail = live_adapters()
    summary = engine.run_squaresup_day(state, llm=StubLLM(), fb=fb, d1=d1, gmail=gmail, now=NOW)

    assert summary["adapter_errors"] == []
    titles = [a["title"] for a in summary["proposed"]]
    # CMO: the one daily post, facts intact.
    post = next(a for a in summary["proposed"] if a["kind"] == "post")
    for marker in squaresup.REQUIRED_POST_MARKERS:
        assert marker in post["detail"]
    assert squaresup.BENCHMARK_LINE in post["detail"]
    # CRO: buying-intent comment follow-up + trial-expiry nudge.
    assert any("Trial-expiry nudge: dan@roofco.ca" in t for t in titles)
    assert any(t.startswith("Follow up roofer comment") for t in titles)
    # COO: the flat-roof question + the support email.
    assert any(t.startswith("Support reply: Does it work on flat roofs") for t in titles)
    assert any(t.startswith("Support reply (email)") for t in titles)
    # CFO: the claim is a flag for Kevin, never an activation.
    assert any("Payment claim to confirm: dan@roofco.ca" in t for t in titles)
    assert any("trial(s) expired unpaid" in t for t in titles)
    # Everything is pending — nothing executed.
    assert all(a["status"] == "pending" for a in summary["proposed"])
    assert state.data["executed_log"] == []


def test_run_squaresup_day_dedupes_observations(tmp_path):
    state = State(tmp_path / "state.json")
    fb, d1, gmail = live_adapters()
    engine.run_squaresup_day(state, llm=StubLLM(), fb=fb, d1=d1, gmail=gmail, now=NOW)
    second = engine.run_squaresup_day(state, llm=StubLLM(), fb=fb, d1=d1, gmail=gmail, now=NOW)
    assert second["new_observations"] == []
    followups = [a for a in second["proposed"] if a["kind"] in ("follow_up", "support_reply", "flag")]
    assert followups == []  # no duplicate work for the same real-world items
    assert any(a["kind"] == "post" for a in second["proposed"])  # the daily post is daily


def test_brief_states_page_inbox_not_covered(tmp_path):
    state = State(tmp_path / "state.json")
    fb, d1, gmail = live_adapters()
    engine.run_squaresup_day(state, llm=StubLLM(), fb=fb, d1=d1, gmail=gmail, now=NOW)
    brief = render_brief(state)
    assert "Page inbox: not covered" in brief
    assert "SquaresUp signups on the books: 3" in brief
    assert "Payment claims awaiting your PayPal confirmation: 1" in brief
