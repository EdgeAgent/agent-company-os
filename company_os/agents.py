"""The company: one CEO orchestrator + five departments (incl. the Chief Engineer).

Every agent's output is a *proposal* handed to the approval gate
(:mod:`company_os.gate`). Agents hold no execution power of their own.
Demo data is deterministic (seeded by day) and clearly fake.
"""

from __future__ import annotations

import random

from . import gate, hormozi
from .llm import LLM
from .personas import Persona, get_persona
from .state import State

WEEKLY_GOAL_POOL = [
    "Grow the waitlist: publish 3 posts and 1 short video this week",
    "Close 2 discovery calls from warm leads",
    "Ship the onboarding email sequence",
    "Cut support response time under 4 hours",
]

SAMPLE_LEADS = ["Harbour Fitness (gym)", "Northbeam Dental", "Casa Verde Catering", "Peak Physio Clinic"]
SAMPLE_TICKETS = ["Login link expired before first use", "Invoice shows the wrong plan name", "How do I export my data?"]
SAMPLE_CLIENTS = ["Harbour Fitness", "Northbeam Dental"]


class CEO:
    """Sets the weekly goals and assigns them to departments."""

    def __init__(self, llm: LLM):
        self.llm = llm
        self.persona: Persona = get_persona("CEO")

    def set_goals(self, state: State) -> list[dict]:
        day = state.data["day"]
        if state.data["goals"] and (day - state.data["goals"][-1]["set_on_day"]) < 7:
            return state.data["goals"]  # goals already set for this week
        rng = random.Random(day)
        goals = []
        for text in rng.sample(WEEKLY_GOAL_POOL, k=2):
            goal = {"id": f"g{len(state.data['goals']) + len(goals) + 1}", "text": text, "set_on_day": day}
            state.data["goals"].append(goal)
            goals.append(goal)
        return goals


class Department:
    name = "BASE"

    def __init__(self, llm: LLM):
        self.llm = llm
        self.persona: Persona = get_persona(self.name)

    def work(self, state: State) -> list[dict]:
        raise NotImplementedError

    def _propose(self, state: State, kind: str, title: str, detail: str) -> dict:
        # Every proposal is framed in the department persona's voice, so the
        # owner sees who is asking and how they think.
        return gate.propose(
            state, department=self.name, kind=kind, title=title,
            detail=self.persona.frame(detail), day=state.data["day"]
        )


# The demo business and the policies it ACTUALLY has. The guarantee builder
# may only use these — note there is deliberately no refund policy here, so
# the CMO cannot (and does not) offer a money-back guarantee.
DEMO_PRODUCT = "Agent-Run Ops Setup Sprint"
DEMO_POLICIES = [
    {"type": "replacement", "description": "If a delivered setup doesn't work as specified, we fix it or replace it free."},
    {"type": "service_commitment", "description": "We keep working free until the agreed setup is live and running."},
]


class CMO(Department):
    """Marketing: Hormozi-school offers, lead magnets, hooks.

    Drafts only — everything routes through the approval gate.
    """

    name = "CMO"

    def work(self, state: State) -> list[dict]:
        day = state.data["day"]
        guarantee = hormozi.build_guarantee(claim="replacement", policies=DEMO_POLICIES)
        offer = hormozi.build_offer(
            product=DEMO_PRODUCT,
            price=499,
            core_value=1500,
            bonuses=[
                {"name": "Approval-gate setup for your existing tools", "value": 400},
                {"name": "Morning brief template, wired to your numbers", "value": 250},
                {"name": "First-week tuning session", "value": 200},
            ],
            dream_outcome=9, perceived_likelihood=8, time_delay_days=7, effort=2,
            guarantee_name=guarantee["name"],
        )
        hooks = hormozi.generate_hooks(
            product=DEMO_PRODUCT, audience="solo operators",
            pain="doing every job themselves", outcome="a company that runs while they decide",
        )
        magnets = hormozi.generate_lead_magnets(
            product=DEMO_PRODUCT, audience="solo operators", pain="operational overload",
        )
        draft = self.llm.complete(f"Social post, day {day}: why solo operators are switching to agent-run ops")
        return [
            self._propose(state, "post", f"Publish social post (day {day})", f"{draft}\nHook: {hooks[0]}"),
            self._propose(state, "offer", f"Grand Slam Offer stack (day {day})", hormozi.render_offer(offer)),
            self._propose(state, "lead_magnet", f"Lead magnet: {magnets[0]['title']}", magnets[0]["pitch"]),
        ]


class CRO(Department):
    """Sales: follows up leads and books calls. Sends only after approval."""

    name = "CRO"

    def work(self, state: State) -> list[dict]:
        day = state.data["day"]
        rng = random.Random(1000 + day)
        lead = rng.choice(SAMPLE_LEADS)
        return [
            self._propose(state, "follow_up", f"Follow up lead: {lead}", f"Touch #{day % 3 + 1} of the sequence — value-first, no pressure."),
            self._propose(state, "book_call", f"Offer call slot to {lead}", "Send the booking link with two time options."),
        ]


class COO(Department):
    """Operations: delivery and support tickets. Replies only after approval."""

    name = "COO"

    def work(self, state: State) -> list[dict]:
        day = state.data["day"]
        rng = random.Random(2000 + day)
        ticket = rng.choice(SAMPLE_TICKETS)
        return [
            self._propose(state, "support_reply", f"Reply to ticket: '{ticket}'", self.llm.complete(f"Support reply draft for: {ticket}")),
        ]


class CFO(Department):
    """Finance: invoices, payment watch, cash anomaly flags.

    The CFO also writes directly to the ledger (internal bookkeeping, not an
    external effect) and flags anomalies as proposals for the owner.
    """

    name = "CFO"

    def work(self, state: State) -> list[dict]:
        day = state.data["day"]
        rng = random.Random(3000 + day)
        client = rng.choice(SAMPLE_CLIENTS)
        amount = rng.choice([79, 149, 299, 499])
        state.data["ledger"].append({"day": day, "kind": "invoice_sent", "amount": amount, "note": f"{client} (demo)"})
        state.data["ledger"].append({"day": day, "kind": "payment_received", "amount": amount, "note": f"{client} (demo)"})
        actions = [
            self._propose(state, "invoice", f"Send invoice ${amount} to {client}", "Demo invoice — sending is gated like everything else."),
        ]
        # Anomaly watch: a duplicate charge pattern shows up every few days in demo data.
        if day % 3 == 0:
            actions.append(
                self._propose(state, "flag", "⚠ Cash anomaly: duplicate $29 charge pattern", "Two identical charges 4 minutes apart (demo data). Review before refunding.")
            )
        return actions


PROCESS_STEPS = [
    ("Daily post drafting", "research angle → draft → fact-check → queue → owner approval → manual post"),
    ("Trial-expiry nudges", "watch trials → draft nudge → queue → owner approval → manual send"),
    ("Support triage", "read inbox → classify → draft reply → queue → owner approval → manual send"),
    ("Payment activation", "claim lands → owner confirms in PayPal → manual activation run"),
]


class ChiefEngineer(Department):
    """Engineering: first-principles reviews of how the company itself runs.

    The sixth seat (added 2026-11-28). Ingrid doesn't ship product
    features; she audits the company's own process steps — pricing each
    one from its raw parts (minutes, messages, compute) and arguing for
    deletion before automation. Proposals only, like everyone else.
    """

    name = "ENG"

    def work(self, state: State) -> list[dict]:
        day = state.data["day"]
        process, steps = PROCESS_STEPS[(day - 1) % len(PROCESS_STEPS)]
        detail = (
            f"First-principles review of: {process}.\n"
            f"Current steps: {steps}.\n"
            "Raw-parts costing: price this process from minutes, messages and "
            "compute up — not from what it has always cost. Then the deletion "
            "pass: which step can be removed entirely before any of it is "
            "automated? Automating a step that shouldn't exist is the most "
            "expensive kind of engineering."
        )
        return [
            self._propose(state, "process_review",
                          f"Delete-before-automating review: {process}", detail),
        ]


def all_departments(llm: LLM) -> list[Department]:
    return [CMO(llm), CRO(llm), COO(llm), CFO(llm), ChiefEngineer(llm)]
