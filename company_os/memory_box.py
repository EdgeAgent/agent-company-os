"""Memory layer — Memory in a Box, wired in as the company's memory.

The blueprint's Piece 3 used to be a flat append-only JSONL log
(:mod:`company_os.memory_log`): the whole file was the memory, and
reading it into a prompt meant paying for every line, every day. This
module replaces the *reading* side with Memory in a Box
(``~/workspace/memory-in-a-box``, ``from memorybox import MemoryBox``):

- **Semantic**: verified facts (seeded from the Proof Vault) live as
  typed facts with sources. A correction supersedes — the C-suite never
  drafts from a stale claim sitting next to its replacement.
- **Episodic**: each run appends what happened / was proposed / failed.
- **Working**: before any executive's prompt reaches the LLM, it is
  preceded by a context pack assembled for that prompt, inside a hard
  token budget, with the packed-vs-naive measurement recorded.
- **Forgetting**: every run ends with a consolidation pass (dedupe,
  decay, archive-with-reason — never delete).

The old JSONL log is still written by the engine, untouched: it is the
audit story. The gate is untouched too — memory only *informs* prompts;
it has no propose/approve/execute surface, so nothing about who may act
changes. When the memorybox package is not importable, this module
raises at import time rather than silently degrading — a memory layer
that quietly isn't there is worse than a loud failure.
"""

from __future__ import annotations

import sys
from pathlib import Path


def _load_memorybox():
    try:
        import memorybox
        return memorybox
    except ImportError:
        sibling = Path(__file__).resolve().parent.parent.parent / "memory-in-a-box"
        if (sibling / "memorybox").exists():
            sys.path.insert(0, str(sibling))
            import memorybox
            return memorybox
        raise ImportError(
            "memorybox package not found: install memory-in-a-box or keep it "
            "beside this repo (~/workspace/memory-in-a-box)"
        )


memorybox = _load_memorybox()
MemoryBox = memorybox.MemoryBox

DEFAULT_PACK_BUDGET = 600

ROLE_TASKS = {
    "CEO": "Set this week's goals for SquaresUp from signups, trials and roofer comments",
    "CMO": "Write today's SquaresUp Facebook post for roofers about the flat monthly price",
    "CRO": "Follow up SquaresUp roofer comments, trial expiries and payment claims",
    "COO": "Answer SquaresUp support questions from roofers by email and comments",
    "CFO": "Flag SquaresUp payment claims to confirm and trials that expired unpaid",
    "ENG": "Review SquaresUp process steps: raw-parts costs, delete a step before automating it",
}


class _MemoryLLM:
    """LLM wrapper: precedes every prompt with its own context pack.

    Follows the same one-method protocol as
    :class:`company_os.context._ContextLLM`. Every pack's measurement is
    recorded on the wrapper so the run can report what memory cost —
    and what the naive full-store dump would have cost instead.
    """

    def __init__(self, inner, mem: MemoryBox, budget: int = DEFAULT_PACK_BUDGET):
        self.inner = inner
        self.mem = mem
        self.budget = budget
        self.pack_reports: list[dict] = []

    def complete(self, prompt: str) -> str:
        result = self.mem.pack(prompt, budget=self.budget)
        self.pack_reports.append(result.report)
        included = sum(result.report["included"].values())
        if included:
            prompt = (
                f"Relevant company memory (packed to a {self.budget}-token "
                f"budget by Memory in a Box):\n{result.context}\n---\n{prompt}"
            )
        return self.inner.complete(prompt)


class CompanyMemory:
    """One MemoryBox per company, living beside the state file."""

    def __init__(self, path: str | Path):
        self.mem = MemoryBox.open(path)
        self._wrapper: _MemoryLLM | None = None

    @classmethod
    def for_state(cls, state_path: str | Path) -> "CompanyMemory":
        return cls(Path(state_path).with_name("memory-box"))

    # -- seeding ---------------------------------------------------------
    def seed_vault(self, vault) -> int:
        """Load the Proof Vault's verified claims as semantic facts.

        Idempotent per claim id: a claim already in the store (matched by
        entity + claim text) is not duplicated. Sources and verification
        dates carry over verbatim — the vault stays the origin of truth.
        """
        existing = {(f["entity"].lower(), f["claim"].strip().lower())
                    for f in self.mem.facts()}
        added = 0
        for claim in vault.claims:
            entity = f"SquaresUp verified claim: {claim['id']}"
            if (entity.lower(), claim["text"].strip().lower()) in existing:
                continue
            self.mem.remember(entity, claim["text"],
                              source=claim["source"], date=claim["verified_on"],
                              salience=0.9)
            added += 1
        return added

    # -- working layer -----------------------------------------------------
    def wrap_llm(self, llm, budget: int = DEFAULT_PACK_BUDGET):
        self._wrapper = _MemoryLLM(llm, self.mem, budget)
        return self._wrapper

    def role_pack_report(self, budget: int = DEFAULT_PACK_BUDGET) -> dict:
        """Measured token comparison: one pack per executive role.

        Naive = each executive's prompt carrying the whole store, the
        pre-memory way. Packed = what the packer actually assembled.
        """
        per_role = {}
        packed_total = naive_total = 0
        for role, task in ROLE_TASKS.items():
            report = self.mem.pack(task, budget=budget).report
            per_role[role] = report
            packed_total += report["packed_tokens"]
            naive_total += report["naive_tokens"]
        saved = naive_total - packed_total
        return {
            "per_role": per_role,
            "packed_tokens": packed_total,
            "naive_tokens": naive_total,
            "saved_tokens": saved,
            "savings_pct": round(100.0 * saved / naive_total, 1) if naive_total else 0.0,
        }

    # -- run sync ------------------------------------------------------------
    def sync_run(self, *, day: int, goals: list[dict], proposed: list[dict],
                 new_observations: list[dict], llm_label: str) -> dict:
        """Write one finished run into memory, then consolidate.

        Facts: the CEO's goals and each new observation, with the
        executive/source that produced them. Episodes: the day summary
        and every proposal queued at the gate. Nothing here proposes,
        approves, or executes — the gate's flow is unchanged.
        """
        facts_written = 0
        for goal in goals:
            self.mem.remember("Company goals", goal["text"],
                              source="Atlas Reed, CEO (ceo_goals)", salience=0.7)
            facts_written += 1
        for obs in new_observations:
            author = obs.get("author") or obs.get("source") or "adapter"
            self.mem.remember(
                f"SquaresUp observation: {obs['kind']}",
                obs["text"][:300],
                source=f"{author} via {obs.get('source', 'adapter')} ({obs.get('ref', obs['key'])})",
                salience=0.6,
            )
            facts_written += 1
        self.mem.log("happened",
                     f"Day {day} (SquaresUp): {len(new_observations)} new observation(s), "
                     f"{len(proposed)} proposal(s) queued at the gate; draft engine: {llm_label}.",
                     source="company-os engine (run_squaresup_day)")
        for action in proposed:
            self.mem.log("note",
                         f"{action['department']} proposed: {action['title']} "
                         f"[{action['id']}] — queued at the approval gate, not executed.",
                         source="company-os gate (propose)")
        consolidation = self.mem.consolidate()
        pack_reports = self._wrapper.pack_reports if self._wrapper else []
        return {
            "facts_written": facts_written,
            "episodes_written": 1 + len(proposed),
            "consolidation": consolidation,
            "packs_during_run": len(pack_reports),
            "packed_tokens_during_run": sum(r["packed_tokens"] for r in pack_reports),
            "naive_tokens_during_run": sum(r["naive_tokens"] for r in pack_reports),
        }

    def stats(self) -> dict:
        return self.mem.stats()

    def close(self):
        self.mem.close()
