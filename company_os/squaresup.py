"""SquaresUp configuration: real IDs, protected facts, real policies.

Everything in this module is a fact about Kevin's actual business, taken
from the wiring plan (``docs/squaresup-wiring-plan.md``) and the live page.
The protected-facts block is injected into agent prompts VERBATIM and
post-checked after drafting — an agent may frame these facts, never edit
them. The remedy's tolerance numbers are deliberately NOT here: they were
drafted but never specifically approved by Kevin, so new copy does not
restate them (the banned-phrases list enforces that).
"""

from __future__ import annotations

from . import hormozi

# -- Facebook -------------------------------------------------------------
PAGE_ID = "61597254080481"  # SquaresUp Page (profile id used by facebook-cli)

# Groups Kevin joined for SquaresUp, with the IDs of HIS posts in them.
# (Roof Talk with Roofing Professionals is excluded: his post there is still
# pending admin approval and its group ID is not recorded.)
GROUPS = [
    {"name": "Roofers Needed", "group_id": "707353766654531",
     "kevin_post_ids": ["2135258757197351"]},
    {"name": "Roofing group.", "group_id": "2885633568385688",
     "kevin_post_ids": ["4766221576993535"]},
    {"name": "Roofing Contractors & Builder Group", "group_id": "1070240623094035",
     "kevin_post_ids": ["29087469154277806"]},
]

# -- Cloudflare D1 (squaresup-db) -----------------------------------------
CF_ACCOUNT_ID = "395d731f281a850147c72068d9ea5fd6"
D1_DATABASE_ID = "82af4f8f-d70a-4100-80dd-c5f69e50d8ab"  # squaresup-db
CF_API_SCRIPT = "~/workspace/custom-connectors/custom.cloudflare/bin/cf_api.py"

# -- Gmail ------------------------------------------------------------------
# hello@squaresup.ca forwards into Kevin's eedge157@gmail.com mailbox.
GMAIL_ACCOUNT_ID = "cdfc55a01067486a98e172d4085878d4"  # eedge157@gmail.com
GMAIL_SUPPORT_QUERY = "to:hello@squaresup.ca"

# -- Protected facts (verbatim — never edited by an agent) ------------------
FREE_SCOPE_LINE = "Your first scope is free — no account, no card."
PRICE_LINE = "$79 CAD/month flat. Unlimited roofs."
BENCHMARK_LINE = (
    "Checked a second way on 621 real roofs in London, Ontario — "
    "roof size typically within 3.6%, pitch typically within 0.6°."
)
REMEDY_LINE = "Wrong past the line? The remedy pays — it's in writing, on the site."
DEMO_TOTAL_LINE = "Demo roof, full itemized quote: $8,519.01."
CTA_LINE = "Scope your first roof free at squaresup.ca"
PAYPAL_LINK = "https://paypal.me/edgeagent/79"
ACTIVATION_LINE = "Activation is manual — usually the same day once your payment is confirmed in PayPal."

FACTS_BLOCK = "\n".join(
    [FREE_SCOPE_LINE, PRICE_LINE, BENCHMARK_LINE, REMEDY_LINE, DEMO_TOTAL_LINE, CTA_LINE]
)

# Markers a daily post must still contain after drafting (the fact check).
REQUIRED_POST_MARKERS = ["$79 CAD", "621", "3.6%", "0.6°", "squaresup.ca", "free"]

# Phrases no SquaresUp draft may contain: the remedy tolerance numbers Kevin
# never approved, and guarantee claims SquaresUp has no policy for.
BANNED_DRAFT_PHRASES = [
    "half a square",
    "50 sq ft",
    "3% of total area",
    "money-back guarantee",
    "money back guarantee",
]

# -- Real policies (the guarantee builder may only use these) ---------------
# The remedy as published on squaresup.ca is a make-it-right commitment:
# SquaresUp keeps working / fixes it. There is deliberately NO refund policy
# here — SquaresUp does not offer one, so no agent can promise one.
SQUARESUP_POLICIES = [
    {
        "type": "service_commitment",
        "description": (
            "The written remedy, as published on squaresup.ca: if SquaresUp's "
            "starting satellite measurement is wrong past the line, SquaresUp "
            "makes it right. (Wording as published; tolerance numbers are not "
            "restated in new copy.)"
        ),
    },
]


def squaresup_guarantee() -> dict:
    """The named SquaresUp guarantee, built from the real remedy policy only.

    The builder supplies the terms from the policy on file; the public name
    is the one from the approved Hormozi pack (The Verified-Squares
    Guarantee). Asking this system for a money-back guarantee raises
    :class:`hormozi.GuaranteeError` — SquaresUp has no refund policy.
    """
    built = hormozi.build_guarantee(claim="free_service_until_result", policies=SQUARESUP_POLICIES)
    built["name"] = "The Verified-Squares Guarantee"
    return built


# -- CMO angle rotation (from the existing daily-programme spec) ------------
ANGLE_ROTATION = [
    "free scope",
    "benchmark",
    "remedy",
    "flat-vs-meter",
    "demo video",
    "bar short",
]

ANGLE_BRIEFS = {
    "free scope": "Lead with the free first scope: a roofer types an address and gets the full measurement plus an itemized quote at their own rates, no account, no card.",
    "benchmark": "Lead with the proof: the measurement was checked a second way on 621 real London, Ontario roofs. Honest numbers, including that tree cover can still beat it and those roofs get flagged for a field check.",
    "remedy": "Lead with the written remedy: if the starting satellite number is wrong past the line, SquaresUp makes it right — in writing, on the site. Use the guarantee name: The Verified-Squares Guarantee.",
    "flat-vs-meter": "Lead with the math: one flat monthly price vs per-roof meter pricing that stacks up every single roof, forever.",
    "demo video": "Lead with the 15-second demo video: a real roof traced, measured, and quoted on screen. Invite roofers to try their own address.",
    "bar short": "Lead with the bar short: the owner pricing jobs from across the street while the crew works. Funny, real, one CTA.",
}
