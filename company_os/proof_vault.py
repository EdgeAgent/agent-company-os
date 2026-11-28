"""The Proof Vault — Maya may only cite claims that are verified and on file.

The guarantee builder (:mod:`company_os.hormozi`) already refuses to invent
a *guarantee*. The vault extends that honesty rule to every factual claim
in a CMO draft: numbers, percentages, prices, and guarantee language must
trace back to a verified claim stored here — an exact claim text, the
values it backs, a source note, and the date it was verified.

The check is deliberately deterministic — regex token extraction plus
set membership, no LLM judgement — so it can sit inside the draft gate:
:func:`company_os.squaresup_agents.check_draft` rejects a post whose
claims are not in the vault, on the same failure path as the banned-phrase
check, and the rejection lands in the morning brief.

Storage is one inspectable JSON file (default ``data/proof_vault.json``
in the repo, override with ``$COMPANY_OS_PROOF_VAULT`` or an explicit
path). When no file exists, the vault loads the seeded SquaresUp claims
in memory — nothing is written to disk until a claim is saved on purpose.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from . import squaresup

DEFAULT_VAULT_PATH = os.environ.get(
    "COMPANY_OS_PROOF_VAULT",
    str(Path(__file__).resolve().parent.parent / "data" / "proof_vault.json"),
)

# Guarantee-flavoured words a draft may only use when a vault claim's text
# backs them. "refund" / "money-back" are backed by nothing SquaresUp has —
# SquaresUp has no refund policy — so drafts using them are rejected.
GUARANTEE_TERMS = [
    "money-back",
    "money back",
    "refund",
    "guarantee",
    "guaranteed",
    "warranty",
    "risk-free",
    "risk free",
]

# Numeric claim tokens: $79 CAD, $8,519.01, 3.6%, 0.6°, 621, …
_TOKEN_RE = re.compile(r"\$?\d[\d,]*(?:\.\d+)?\s*(?:%|°|CAD|USD)?")
# Prose that merely *looks* numeric but asserts no claim — stripped before
# scanning so formatting never trips the gate: ISO dates (2026-11-30),
# day counters (day 12), and ranges (2-3 paragraphs).
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_DAY_RE = re.compile(r"\bday\s+\d+\b", re.IGNORECASE)
_RANGE_RE = re.compile(r"\d+\s*[-–]\s*\d+")


def _normalize(token: str) -> str:
    return re.sub(r"\s+", " ", token.strip())


def extract_claim_tokens(text: str) -> list[str]:
    """Pull every numeric claim token out of a draft, in order, de-duplicated."""
    cleaned = _RANGE_RE.sub(" ", _DAY_RE.sub(" ", _DATE_RE.sub(" ", text)))
    tokens: list[str] = []
    for match in _TOKEN_RE.finditer(cleaned):
        token = _normalize(match.group(0))
        if token and token not in tokens:
            tokens.append(token)
    return tokens


class ProofVault:
    """A verified-claims store backed by one JSON file."""

    def __init__(self, claims: list[dict] | None = None, path: str | Path | None = None):
        self.path = Path(path) if path is not None else None
        self.claims: list[dict] = list(claims or [])

    # -- storage ---------------------------------------------------------
    @classmethod
    def load(cls, path: str | Path | None = None) -> "ProofVault":
        """Load the vault from ``path`` (default: :data:`DEFAULT_VAULT_PATH`).

        A missing file is not an error: the seeded SquaresUp claims are
        returned in memory, unsaved, so the gate always has the verified
        facts to check against.
        """
        path = Path(path) if path is not None else Path(DEFAULT_VAULT_PATH)
        if path.exists():
            data = json.loads(path.read_text())
            return cls(claims=data.get("claims", []), path=path)
        return cls(claims=seed_squaresup_claims(), path=path)

    def save(self) -> None:
        if self.path is None:
            raise ValueError("This vault has no path to save to.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"claims": self.claims}, indent=2) + "\n")

    # -- claims ----------------------------------------------------------
    def add_claim(self, *, claim_id: str, text: str, values: list[str], source: str, verified_on: str) -> dict:
        if any(c["id"] == claim_id for c in self.claims):
            raise ValueError(f"Claim id '{claim_id}' already exists in the vault.")
        claim = {
            "id": claim_id,
            "text": text,
            "values": [_normalize(v) for v in values],
            "source": source,
            "verified_on": verified_on,
        }
        self.claims.append(claim)
        return claim

    def get(self, claim_id: str) -> dict | None:
        return next((c for c in self.claims if c["id"] == claim_id), None)

    def backed_values(self) -> set[str]:
        """Every value any claim in the vault backs."""
        return {_normalize(v) for c in self.claims for v in c.get("values", [])}

    # -- the gate check ----------------------------------------------------
    def uncited_problems(self, text: str) -> list[str]:
        """Fact problems with a draft, in the gate's problem-string style.

        Empty list = every numeric token and every piece of guarantee
        language in the draft is backed by a vault claim.
        """
        problems = []
        backed = self.backed_values()
        for token in extract_claim_tokens(text):
            if token not in backed:
                problems.append(f"uncited claim in draft: '{token}' is not backed by the Proof Vault")
        lowered = text.lower()
        claim_texts = [c["text"].lower() for c in self.claims]
        for term in GUARANTEE_TERMS:
            if term in lowered and not any(term in ct for ct in claim_texts):
                problems.append(f"uncited guarantee language in draft: '{term}' is not backed by the Proof Vault")
        return problems


def seed_squaresup_claims() -> list[dict]:
    """SquaresUp's verified facts, from the protected-facts block.

    Every value traces to :mod:`company_os.squaresup` — the same facts the
    CMO prompt injects verbatim — so a draft built from those facts passes
    the vault check by construction, and anything beyond them must earn a
    vault entry (with a source and a date) before Maya may say it.
    """
    verified = "2026-11-28"
    source = "company_os/squaresup.py protected facts (live squaresup.ca)"
    return [
        {"id": "free-first-scope", "text": squaresup.FREE_SCOPE_LINE,
         "values": ["free"], "source": source, "verified_on": verified},
        {"id": "flat-price", "text": squaresup.PRICE_LINE,
         "values": ["$79 CAD", "$79", "79"], "source": source, "verified_on": verified},
        {"id": "lidar-benchmark", "text": squaresup.BENCHMARK_LINE,
         "values": ["621", "3.6%", "0.6°"],
         "source": "docs/accuracy-benchmark-2026-11-27.md — engine vs independent LiDAR facet method, n=621 London homes",
         "verified_on": verified},
        {"id": "written-remedy", "text": squaresup.REMEDY_LINE,
         "values": [], "source": source, "verified_on": verified},
        {"id": "verified-squares-guarantee",
         "text": ("The Verified-Squares Guarantee: if SquaresUp's starting satellite "
                  "measurement is wrong past the line, SquaresUp makes it right — the "
                  "written remedy, as published on squaresup.ca."),
         "values": [], "source": "squaresup.squaresup_guarantee() — built from the real remedy policy only",
         "verified_on": verified},
        {"id": "demo-total", "text": squaresup.DEMO_TOTAL_LINE,
         "values": ["$8,519.01", "8519.01"], "source": source, "verified_on": verified},
        {"id": "cta", "text": squaresup.CTA_LINE,
         "values": ["squaresup.ca"], "source": source, "verified_on": verified},
    ]


def load_default() -> ProofVault:
    """The vault the CMO gate checks against (seeded when no file exists)."""
    return ProofVault.load()
