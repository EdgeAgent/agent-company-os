"""The Hormozi marketing engine — $100M Offers / $100M Leads mechanics as code.

Four working pieces, all deterministic and offline:

1. **Value equation scoring** — (dream outcome × perceived likelihood of
   achievement) ÷ (time delay × effort & sacrifice). Score the offer before
   you ship it.
2. **Grand Slam Offer builder** — stacks a core offer with real bonuses into
   a priced offer stack and scores it.
3. **Guarantee builder** — names and drafts a guarantee ONLY from real
   policies the business actually has. Asking it to build a money-back
   guarantee the business doesn't offer raises :class:`GuaranteeError`.
   Invented guarantees are how businesses (and agents) get in trouble.
4. **Lead magnets + hooks** — $100M Leads-style free-value offers and
   headline frameworks that make the offer the story.

Everything produced here is a *draft for the approval queue*. This module
proposes; :mod:`company_os.gate` still decides what goes live.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 1. Value equation
# ---------------------------------------------------------------------------


def value_equation_score(
    dream_outcome: float,
    perceived_likelihood: float,
    time_delay_days: float,
    effort: float,
) -> float:
    """Score an offer on Hormozi's value equation.

    ``dream_outcome`` and ``perceived_likelihood`` and ``effort`` are 0–10
    ratings; ``time_delay_days`` is days until the buyer gets the result.
    Higher is better. Time delay is compressed to a 1–10 divisor so a 1-day
    and a 90-day delivery don't produce absurd ratios.
    """
    for label, value in (("dream_outcome", dream_outcome), ("perceived_likelihood", perceived_likelihood), ("effort", effort)):
        if not 0 <= value <= 10:
            raise ValueError(f"{label} must be 0–10, got {value}")
    if time_delay_days < 0:
        raise ValueError("time_delay_days cannot be negative")
    time_divisor = 1 + min(time_delay_days, 90) / 10  # 1 day ≈ 1.1 … 90+ days = 10
    effort_divisor = max(effort, 0.5)  # zero-effort claims are not credible
    return round((dream_outcome * perceived_likelihood) / (time_divisor * effort_divisor), 2)


# ---------------------------------------------------------------------------
# 2. Grand Slam Offer builder
# ---------------------------------------------------------------------------


def build_offer(
    *,
    product: str,
    price: float,
    core_value: float,
    bonuses: list[dict],
    dream_outcome: float,
    perceived_likelihood: float,
    time_delay_days: float,
    effort: float,
    guarantee_name: str | None = None,
) -> dict:
    """Build a scored Grand Slam Offer stack.

    ``bonuses`` is a list of ``{"name": str, "value": number}`` — bonuses must
    be things the business actually delivers; this builder stacks and scores,
    it does not invent deliverables.
    """
    if price <= 0:
        raise ValueError("price must be positive")
    stack = [{"item": product, "value": core_value, "kind": "core"}]
    for b in bonuses:
        if "name" not in b or "value" not in b:
            raise ValueError(f"bonus needs a name and a value: {b!r}")
        stack.append({"item": b["name"], "value": b["value"], "kind": "bonus"})
    total_value = sum(item["value"] for item in stack)
    return {
        "product": product,
        "price": price,
        "stack": stack,
        "total_value": total_value,
        "value_to_price_ratio": round(total_value / price, 2),
        "value_score": value_equation_score(dream_outcome, perceived_likelihood, time_delay_days, effort),
        "guarantee": guarantee_name,
        "label": "[DEMO DRAFT] Offer stack — bonuses and values must be verified real before use.",
    }


def render_offer(offer: dict) -> str:
    """Render an offer stack as queue-ready draft text."""
    lines = [f"{offer['label']}", f"Offer: {offer['product']} — ${offer['price']}"]
    for item in offer["stack"]:
        tag = "CORE " if item["kind"] == "core" else "BONUS"
        lines.append(f"  [{tag}] {item['item']} (value ${item['value']})")
    lines.append(f"Total stacked value: ${offer['total_value']} for ${offer['price']} "
                 f"({offer['value_to_price_ratio']}× value-to-price)")
    lines.append(f"Value equation score: {offer['value_score']} "
                 "(dream outcome × perceived likelihood ÷ time delay × effort)")
    if offer["guarantee"]:
        lines.append(f"Guarantee: {offer['guarantee']}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 3. Guarantee builder — real policies only
# ---------------------------------------------------------------------------


class GuaranteeError(RuntimeError):
    """Raised when a guarantee is requested that no real policy supports."""


# Claim types a guarantee can make, and the policy type each one requires.
CLAIM_REQUIRES_POLICY = {
    "money_back_refund": "refund",
    "replacement": "replacement",
    "free_service_until_result": "service_commitment",
    "pay_on_result": "performance",
}


def build_guarantee(*, claim: str, policies: list[dict]) -> dict:
    """Build a named guarantee from REAL policies only.

    ``policies`` is the business's actual policy list, e.g.
    ``[{"type": "replacement", "description": "Dead lead? We replace it free."}]``.
    If ``claim`` needs a policy type the business doesn't have, this raises
    :class:`GuaranteeError` — it will not dress an invented claim up as real.
    """
    if claim not in CLAIM_REQUIRES_POLICY:
        raise GuaranteeError(f"Unknown guarantee claim '{claim}'. Known: {sorted(CLAIM_REQUIRES_POLICY)}")
    needed = CLAIM_REQUIRES_POLICY[claim]
    match = next((p for p in policies if p.get("type") == needed), None)
    if match is None:
        raise GuaranteeError(
            f"REFUSED: a '{claim}' guarantee requires a real '{needed}' policy, "
            f"and none was provided. Guarantees are built from policies the "
            f"business actually honours — never invented."
        )
    names = {
        "money_back_refund": "The Money-Back Guarantee",
        "replacement": "The Replacement Guarantee",
        "free_service_until_result": "The We-Work-Until-It-Works Guarantee",
        "pay_on_result": "The Pay-On-Results Guarantee",
    }
    return {
        "name": names[claim],
        "claim": claim,
        "terms": match["description"],
        "based_on_policy_type": needed,
        "honest_note": "Built from a real policy on file. Wording must match what the business actually does.",
    }


# ---------------------------------------------------------------------------
# 4. Lead magnets + hooks ($100M Leads)
# ---------------------------------------------------------------------------


def generate_lead_magnets(*, product: str, audience: str, pain: str) -> list[dict]:
    """Free-value lead magnets: solve a narrow piece of the problem, free."""
    return [
        {"type": "free_sample", "title": f"One free sample of {product}",
         "pitch": f"For {audience}: get one real result before you pay anything — the sample proves it works on your {pain}."},
        {"type": "calculator", "title": f"The {pain} cost calculator",
         "pitch": f"A 60-second calculator showing {audience} exactly what {pain} costs per month — and what fixing it is worth."},
        {"type": "checklist", "title": f"The 7-point {pain} audit checklist",
         "pitch": f"The same checklist we run inside {product}, free. Find the gaps yourself; hire us when you want them closed."},
        {"type": "teardown", "title": f"Free teardown: your {pain}, reviewed",
         "pitch": f"Send us your current setup and we record a short teardown — three fixes, no pitch until the end."},
    ]


def generate_hooks(*, product: str, audience: str, pain: str, outcome: str) -> list[str]:
    """Headline hooks in Hormozi-style frameworks. Drafts, not claims —
    any number used in a hook must be replaced with a real one before use."""
    return [
        f"How {audience} get {outcome} without living with {pain}",
        f"The exact system behind {product} — steal the checklist free",
        f"Stop paying for {pain}. Start paying for {outcome}.",
        f"Everything you're doing about {pain} is backwards. Here's the fix.",
        f"We gave {audience} one free sample. Here's what happened next.",
        f"{outcome} isn't a talent problem. It's an offer problem.",
    ]
