"""The C-suite, working SquaresUp's real observations (Phase 1).

Same rule as the demo company: agents only *propose* through the gate.
What changed is the inputs — real Page/group comments, real D1 signups,
trials and payment claims, real hello@squaresup.ca mail — and the copy
discipline:

- CMO drafts are built around the protected-facts block from
  :mod:`company_os.squaresup`, injected verbatim, then post-checked. A
  draft that drops a required fact or picks up a banned phrase (the
  unapproved remedy tolerance numbers, an invented guarantee) is NOT
  queued — the failure is recorded as an observation for the brief.
- The same post-check also runs the Proof Vault
  (:mod:`company_os.proof_vault`): any number, price, or guarantee claim
  Maya makes that no verified vault claim backs is rejected on the same
  path. And her angle/hook picks read the Scoreboard
  (:mod:`company_os.scoreboard`) — proven angles and hooks are weighted
  up; with nothing recorded she drafts unweighted and the draft says so.
- CFO never treats a D1 payment claim as proof of payment. It flags the
  claim for Kevin's PayPal confirmation; activation stays Kevin's hands.
- Execution is untouched: approved items still only write the audit log
  in Phase 1. Nothing posts, sends, or activates.
"""

from __future__ import annotations

import datetime as _dt

from . import gate, hormozi, proof_vault, scoreboard as scoreboard_mod, squaresup
from .llm import LLM
from .personas import get_persona
from .state import State

BUYING_SIGNALS = [
    "price", "cost", "how much", "$", "sign up", "signup", "sign-up",
    "trial", "interested", "where do i", "link", "buy",
]
QUESTION_HINTS = ["?", "how do", "how does", "can it", "does it", "what if", "work on", "accurate"]


# ---------------------------------------------------------------------------
# Fact check
# ---------------------------------------------------------------------------

def check_draft(
    text: str,
    *,
    required: list[str] | None = None,
    vault: proof_vault.ProofVault | None = None,
) -> list[str]:
    """Return the list of fact problems with a draft (empty = clean).

    Three deterministic checks, no LLM judgement: banned phrases, required
    facts present, and — when a Proof Vault is given — every numeric or
    guarantee claim in the draft backed by a verified vault entry.
    """
    problems = []
    lowered = text.lower()
    for phrase in squaresup.BANNED_DRAFT_PHRASES:
        if phrase in lowered:
            problems.append(f"banned phrase present: '{phrase}'")
    for marker in required or []:
        if marker.lower() not in lowered:
            problems.append(f"required fact missing: '{marker}'")
    if vault is not None:
        problems.extend(vault.uncited_problems(text))
    return problems


def _propose(state: State, role: str, kind: str, title: str, detail: str) -> dict:
    persona = get_persona(role)
    return gate.propose(
        state, department=role, kind=kind, title=title,
        detail=persona.frame(detail), day=state.data["day"],
    )


def _date(ts: int | None) -> str:
    if not ts:
        return "unknown date"
    return _dt.datetime.fromtimestamp(ts, tz=_dt.timezone.utc).strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# CEO — weekly goals from real numbers
# ---------------------------------------------------------------------------

def ceo_goals(state: State, observations: list[dict]) -> list[dict]:
    day = state.data["day"]
    if state.data["goals"] and (day - state.data["goals"][-1]["set_on_day"]) < 7:
        return state.data["goals"]
    signups = sum(1 for o in observations if o["kind"] == "signup")
    comments = sum(1 for o in observations if o["kind"] in ("page_comment", "group_comment"))
    expiring = sum(1 for o in observations if o["kind"] == "trial_expiring")
    texts = [
        f"Turn SquaresUp attention into trials: {signups} signup(s) on the books, "
        f"{comments} roofer comment(s) flagged so far — every one answered or followed up.",
        f"Convert trials before they lapse: {expiring} trial(s) expire in the next 3 days — "
        "no trial ends without a nudge in the queue.",
    ]
    goals = []
    for text in texts:
        goal = {"id": f"g{len(state.data['goals']) + len(goals) + 1}", "text": text, "set_on_day": day}
        state.data["goals"].append(goal)
        goals.append(goal)
    return goals


# ---------------------------------------------------------------------------
# CMO — the one daily post, facts verbatim, checked before queueing
# ---------------------------------------------------------------------------

def _choose_angle(day: int, board: scoreboard_mod.Scoreboard) -> str:
    """Today's angle: the rotation pick, unless the Scoreboard says another
    angle has proven results — then the proven angle goes first. Ties (and
    an empty scoreboard) fall back to rotation order, so an unweighted day
    drafts exactly as before."""
    rotation = squaresup.ANGLE_ROTATION
    start = (day - 1) % len(rotation)
    ordered = [rotation[(start + i) % len(rotation)] for i in range(len(rotation))]
    weights = board.angle_weights()
    return max(ordered, key=lambda a: (weights.get(a, 0), -ordered.index(a)))


def _choose_hook(hooks: list[str], board: scoreboard_mod.Scoreboard) -> str:
    """The lead hook: the one with the best recorded results, else the first."""
    return max(hooks, key=lambda h: (board.hook_weight(h), -hooks.index(h)))


def cmo_daily_post(
    state: State,
    llm: LLM,
    llm_label: str,
    vault: proof_vault.ProofVault | None = None,
    board: scoreboard_mod.Scoreboard | None = None,
) -> dict | None:
    day = state.data["day"]
    vault = vault if vault is not None else proof_vault.load_default()
    board = board if board is not None else scoreboard_mod.load_default()
    angle = _choose_angle(day, board)
    hooks = hormozi.generate_hooks(
        product="SquaresUp", audience="roofers",
        pain="paying per-roof fees for every measurement",
        outcome="every roof measured for one flat monthly price",
    )
    hook = _choose_hook(hooks, board)
    prompt = (
        f"Write the body (2-3 short paragraphs, plain roofer language, no hype) of today's "
        f"SquaresUp Facebook post. Angle: {angle}. Brief: {squaresup.ANGLE_BRIEFS[angle]}\n"
        f"Use ONLY these facts, exactly as written:\n{squaresup.FACTS_BLOCK}"
    )
    body = llm.complete(prompt)
    post_text = "\n\n".join([hook, body, squaresup.FACTS_BLOCK])  # facts block ends with the CTA
    problems = check_draft(post_text, required=squaresup.REQUIRED_POST_MARKERS, vault=vault)
    if problems:
        state.data["observations"].append(
            {
                "key": f"fact-check-failed:day{day}",
                "source": "cmo",
                "kind": "fact_check_failed",
                "ref": f"day{day}",
                "author": "Maya Brooks, CMO",
                "text": f"Daily post draft REJECTED before queueing — {'; '.join(problems)}",
                "at": None,
                "meta": {"problems": problems},
                "day_seen": day,
            }
        )
        return None
    detail = (
        f"{post_text}\n\n"
        f"[Draft engine: {llm_label}. Facts block injected verbatim and post-checked — clean, "
        "including the Proof Vault: every claim in this draft is backed by a verified vault entry. "
        f"{board.drafting_note()} "
        "Approving this in Phase 1 only logs it; posting stays manual until Phase 2.]"
    )
    return _propose(state, "CMO", "post", f"SquaresUp daily post — {angle} angle (day {day})", detail)


# ---------------------------------------------------------------------------
# CRO — follow-ups: buying-intent comments + trial-expiry nudges
# ---------------------------------------------------------------------------

def cro_work(state: State, llm: LLM, new_observations: list[dict]) -> list[dict]:
    actions = []
    for obs in new_observations:
        if obs["kind"] == "trial_expiring":
            email = obs["meta"].get("email", "the roofer")
            ends = _date(obs["meta"].get("trial_ends_at"))
            draft = llm.complete(
                f"Write a short, friendly trial-ending nudge to {email} for SquaresUp. "
                f"Trial ends {ends}. Facts, exactly as written:\n{squaresup.FACTS_BLOCK}"
            )
            detail = (
                f"To: {email} (trial ends {ends})\n\n{draft}\n\n"
                f"Pay here: {squaresup.PAYPAL_LINK}\n{squaresup.ACTIVATION_LINE}"
            )
            if not check_draft(detail):
                actions.append(_propose(state, "CRO", "follow_up", f"Trial-expiry nudge: {email} (ends {ends})", detail))
        elif obs["kind"] in ("page_comment", "group_comment"):
            text = obs["text"].lower()
            if any(sig in text for sig in BUYING_SIGNALS):
                draft = llm.complete(
                    f"Write a short value-first reply to this roofer comment about SquaresUp: "
                    f"\"{obs['text']}\". Facts, exactly as written:\n{squaresup.FACTS_BLOCK}"
                )
                detail = (
                    f"In reply to {obs.get('author') or 'a roofer'} on {obs.get('post_url') or obs['ref']}:\n"
                    f"\"{obs['text']}\"\n\nDraft reply:\n{draft}"
                )
                if not check_draft(detail):
                    actions.append(_propose(state, "CRO", "follow_up", f"Follow up roofer comment: {obs['text'][:60]}", detail))
    return actions


# ---------------------------------------------------------------------------
# COO — support replies: question comments + hello@ mail
# ---------------------------------------------------------------------------

def coo_work(state: State, llm: LLM, new_observations: list[dict]) -> list[dict]:
    actions = []
    for obs in new_observations:
        if obs["kind"] == "support_email":
            draft = llm.complete(
                f"Write a support reply that solves this in one message. From {obs.get('author')}: "
                f"{obs['text']}. Facts, exactly as written:\n{squaresup.FACTS_BLOCK}"
            )
            detail = f"Support email from {obs.get('author')}:\n\"{obs['text']}\"\n\nDraft reply:\n{draft}"
            if not check_draft(detail):
                actions.append(_propose(state, "COO", "support_reply", f"Support reply (email): {obs['text'][:60]}", detail))
        elif obs["kind"] in ("page_comment", "group_comment"):
            text = obs["text"].lower()
            is_question = any(h in text for h in QUESTION_HINTS)
            is_buying = any(sig in text for sig in BUYING_SIGNALS)
            if is_question and not is_buying:
                draft = llm.complete(
                    f"Write a support reply that answers this roofer question about SquaresUp in one "
                    f"message: \"{obs['text']}\". Facts, exactly as written:\n{squaresup.FACTS_BLOCK}"
                )
                detail = (
                    f"Question from {obs.get('author') or 'a roofer'} on {obs.get('post_url') or obs['ref']}:\n"
                    f"\"{obs['text']}\"\n\nDraft reply:\n{draft}"
                )
                if not check_draft(detail):
                    actions.append(_propose(state, "COO", "support_reply", f"Support reply: {obs['text'][:60]}", detail))
    return actions


# ---------------------------------------------------------------------------
# Chief Engineer — first-principles review of the programme's own steps
# ---------------------------------------------------------------------------

PROCESS_TARGETS = [
    ("manual payment activation",
     "claim email → owner opens PayPal → owner confirms → owner runs activation by hand",
     "The owner's minutes are the raw part that costs most here. Deletion candidate: "
     "the separate 'I've paid' bookkeeping step — the claim already carries the payer email."),
    ("the daily post pipeline",
     "collect observations → draft → fact-check → queue → owner approval → manual post",
     "Deletion candidate: re-collecting observations the adapters already fetched this run."),
    ("trial-expiry handling",
     "watch trials → draft nudge → queue → approval → send → watch again for a claim",
     "Deletion candidate: the second watch — a claim and an expiry are the same event seen twice."),
    ("support triage",
     "read hello@ inbox → classify → draft → queue → approval → send",
     "Deletion candidate: classification as its own step — the draft prompt can classify inline."),
]


def engineer_work(state: State, new_observations: list[dict]) -> list[dict]:
    """One process review per day, rotating through the programme's steps.

    Deterministic, no LLM: the review is a costing-and-deletion argument
    written from the step's raw parts, queued at the same gate as
    everyone else's work.
    """
    day = state.data["day"]
    name, steps, deletion = PROCESS_TARGETS[(day - 1) % len(PROCESS_TARGETS)]
    detail = (
        f"First-principles review: {name}.\n"
        f"Steps today: {steps}.\n"
        f"{deletion}\n"
        f"New observations this run: {len(new_observations)} — each one is a raw part "
        "this process pays to handle; if a step exists only to move an observation "
        "from one list to another, it is a deletion candidate, not an automation candidate."
    )
    return [_propose(state, "ENG", "process_review",
                     f"Chief Engineer: delete-before-automating review — {name}", detail)]


# ---------------------------------------------------------------------------
# CFO — payment-claim flags + expired-trial list (never auto-activates)
# ---------------------------------------------------------------------------

def cfo_work(state: State, new_observations: list[dict]) -> list[dict]:
    actions = []
    for obs in new_observations:
        if obs["kind"] == "payment_claim":
            m = obs["meta"]
            detail = (
                f"{obs['text']}\n\n"
                f"Your move: confirm ${m.get('amount')} {m.get('currency')} from "
                f"{m.get('paypal_email') or m.get('email')} in PayPal, then run "
                "roofscope-ai/worker/activate.py. The CFO proposes — you activate."
            )
            actions.append(
                _propose(state, "CFO", "flag", f"⚠ Payment claim to confirm: {m.get('email')}", detail)
            )
    expired = [o for o in new_observations if o["kind"] == "trial_expired"]
    if expired:
        lines = [f"- {o['meta'].get('email')} (trial ended {_date(o['meta'].get('trial_ends_at'))})" for o in expired]
        detail = "Trials that lapsed without a payment claim:\n" + "\n".join(lines)
        actions.append(_propose(state, "CFO", "flag", f"⚠ {len(expired)} trial(s) expired unpaid", detail))
    return actions
