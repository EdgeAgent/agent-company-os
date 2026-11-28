<p align="center">
  <img src="assets/banner.png" alt="Agent Company OS — Business in a Box: C-Suite" width="100%">
</p>

# Agent Company OS

<img align="right" src="assets/icon.png" alt="Agent Company OS icon" width="110">

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Tests](https://img.shields.io/badge/tests-36%20passing-brightgreen)
![Dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-green)
![Approval Gate](https://img.shields.io/badge/approval%20gate-enforced%20in%20code-red)
![Status](https://img.shields.io/badge/status-demo%20mode-orange)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

**A business-in-a-box C-suite: five AI executives run the day-to-day — and nothing goes live without the owner's yes.**

A viral reel claimed "53 AI agents run a $1M business with zero employees" — then admitted in its own caption that the screens were an *illustrated example, not a product you can install*. This repo is the honest version: a small, runnable operating system for an agent-run company. A CEO sets the goals, four department heads do the work, a Hormozi-school marketing engine builds the offers — and a hard approval gate, enforced in code and proven by tests, decides what actually ships. Demo data is clearly labelled demo data. There is no "$1M" claim anywhere in this repo.

## The one rule

> **Agents propose. Humans approve. Nothing executes without approval.**

This is not a comment in the code — it is the architecture. Every agent action lands in an approval queue as `pending`. The single execution choke point (`company_os/gate.py::execute`) refuses anything that isn't `approved`, and the test suite proves unapproved and rejected actions can never execute, and approved ones can never execute twice.

## Architecture

```mermaid
flowchart TD
    CEO["AI CEO — Atlas Reed<br/>sets weekly goals, assigns work"]
    CMO["AI CMO — Maya Brooks<br/>offers, lead magnets, hooks"]
    CRO["AI CRO — Derek Kane<br/>lead follow-up, call booking"]
    COO["AI COO — Priya Nair<br/>delivery & support"]
    CFO["AI CFO — Tom Okafor<br/>invoices, cash watch, anomaly flags"]
    GATE{{"APPROVAL GATE<br/>pending → approved / rejected"}}
    HUMAN["Owner<br/>approve / reject via CLI"]
    EXEC["Execution<br/>audit-logged"]
    BRIEF["Morning Brief<br/>in · out · needs your yes"]

    CEO --> CMO & CRO & COO & CFO
    CMO & CRO & COO & CFO --> GATE
    HUMAN -->|approves| GATE
    GATE -->|approved only| EXEC
    GATE --> BRIEF
    EXEC --> BRIEF
    CFO --> BRIEF
```

## Workflow Map

The daily operating loop — one full turn of the company, start to finish:

```mermaid
flowchart LR
    A["🌅 Day starts"] --> B["CEO sets / refreshes<br/>the week's 2 goals"]
    B --> C["Departments draft<br/>CMO · CRO · COO · CFO"]
    C --> D{"APPROVAL GATE<br/>owner reviews queue"}
    D -->|reject| X["Dead — can never execute"]
    D -->|approve| E["Execution<br/>audit-logged"]
    E --> F["CFO ledger updates<br/>invoices · payments · anomalies"]
    F --> G["Morning Brief<br/>in · out · needs your yes"]
    G --> H["Owner decides<br/>the day's yeses"]
    H -->|next day| A
```

In commands: `run-day` runs steps B–C (proposals only — it executes nothing). `approvals` is the gate review. `approve` / `reject` is the owner's decision. `execute` is E. `brief` is G. The loop repeats daily; goals refresh weekly.

## Quickstart (under 2 minutes)

No API keys. No dependencies for the demo — Python 3.10+ standard library only.

```bash
git clone https://github.com/EdgeAgent/agent-company-os.git
cd agent-company-os

python3 -m company_os run-day      # CEO sets goals; departments propose a day of work
python3 -m company_os approvals    # see what's waiting for you
python3 -m company_os brief        # the morning one-pager

python3 -m company_os approve --all   # your yes
python3 -m company_os execute         # approved work goes live (audit-logged)
python3 -m company_os brief           # brief now shows what went out
```

State lives in one inspectable JSON file (`company_state.json`, override with `--state PATH` or `$COMPANY_OS_STATE`).

## Run the tests

```bash
pip install pytest
python3 -m pytest
```

36 tests: the approval gate (unapproved/rejected actions never execute, no double-execution, `run-day` proposes but executes nothing), the brief generator (all three sections, queue counts, clearing after approval), the personas (all five charters load; a persona's sign-off shapes its department's drafts), the Hormozi engine (scored offer stacks; the guarantee builder refuses an invented refund claim), the SquaresUp wiring (adapter parsers, protected-fact checks on CMO drafts, guarantee discipline, full-day queue integration, observation dedupe, and the brief's coverage line), and the CMO upgrades (the Proof Vault rejects uncited claims and invented guarantee language before queueing; the Scoreboard's empty state stays honest and recorded outcomes change Maya's angle and hook picks).

## The C-Suite (personas)

Each agent has a name, a voice, and a charter — what they optimise for and what they never do. Personas live in `company_os/personas.py` and shape the output: every proposal in the queue is framed and signed in its persona's voice. Shared rules for all five live in [`MANIFESTO.md`](MANIFESTO.md).

| Role | Persona | Voice | Optimises for | Never does |
|---|---|---|---|---|
| CEO | **Atlas Reed** | Calm operator; two priorities a week, no to the rest | Leverage — revenue first, then systems | Sets more than two weekly goals; bypasses the owner's approval |
| CMO | **Maya Brooks** | Hormozi-school direct response; value first, no hype the product can't cash | Offers so good people feel stupid saying no | Invents a guarantee, testimonial, or number; publishes unapproved |
| CRO | **Derek Kane** | Value-first seller; gives before he asks | Booked calls and honest pipeline | Sends an unapproved pitch; pressures or double-spams |
| COO | **Priya Nair** | Systems thinker; solves it in one reply, logs the fix | Response time under 4h, zero repeat tickets | Closes a ticket with a non-answer; promises unconfirmed dates |
| CFO | **Tom Okafor** | Plain numbers; anomalies flagged the day they appear | Cash clarity — every dollar accounted for | Moves money or refunds unapproved; smooths over an anomaly |

## The Hormozi Engine (`company_os/hormozi.py`)

The marketing mechanics from *$100M Offers* and *$100M Leads*, implemented as real functions — not buzzwords:

- **Value equation scoring** — `(dream outcome × perceived likelihood) ÷ (time delay × effort)`. Every offer gets a number before it gets shipped.
- **Grand Slam Offer builder** — stacks a core offer with real bonuses into a priced offer stack with total value, value-to-price ratio, and the value-equation score. (Demo day 1: $2,350 stacked value at $499 → 4.71× ratio, score 21.18.)
- **Guarantee builder — real policies only.** It names and drafts a guarantee *only* from policies the business actually has. Ask it for a money-back guarantee when no refund policy exists and it raises `GuaranteeError`. The demo business has replacement + service policies, so the CMO offers "The Replacement Guarantee" — and cannot offer a refund.
- **Lead magnets** — free-sample, calculator, checklist, and teardown generators in the $100M Leads pattern: solve a narrow piece of the problem free, let the sample sell the product.
- **Hooks** — headline frameworks ("How [audience] get [outcome] without [pain]", …). Drafts, not claims: any number in a hook must be replaced with a real one before use.

Everything the engine produces is a draft for the approval queue. It proposes; the gate decides.

## The CMO, upgraded — Proof Vault + Scoreboard

Two upgrades make Maya Brooks a CMO instead of a draft machine. Both run inside the SquaresUp programme today, and both are enforced in code, not promised in a caption:

- **The Proof Vault (`company_os/proof_vault.py`) — Maya can only cite verified claims.** Every factual claim she may use lives in a verified-claims store: the exact claim text, the values it backs, a source note, and the date it was verified — seeded with SquaresUp's real facts (the free first scope, $79 CAD/month flat, the 621-roof London benchmark, the written remedy, the demo total, the CTA). Her daily post is post-checked against the vault: a draft asserting a number, price, or guarantee that no vault entry backs is **rejected before it reaches the approval queue**, and the rejection lands in the morning brief — the same failure path as a banned phrase. The guarantee builder already refused to invent guarantees; the vault extends that refusal to every claim she makes. The check is deterministic (token extraction + set membership) — no LLM judgement inside the gate.
- **The Scoreboard (`company_os/scoreboard.py`) — Maya learns from what actually happened.** Real outcomes for published posts (comments, replies, signups, sales) are recorded by the owner with `record-outcome`; Maya's next draft reads them back — angles and hooks with proven results are weighted up in her picks, and every draft states how the scoreboard shaped it. The morning brief gains a Scoreboard section: the top performer so far, and one line on what she learned. Empty state stays honest: with nothing recorded, the brief says so and she drafts unweighted. No metric is ever invented, estimated, or back-filled.

## What's real vs stubbed — honestly

| Piece | Status |
|---|---|
| Approval gate, queue, audit log | **Real.** Enforced in code, covered by tests. |
| Personas (5 charters, voice framing) | **Real.** Loaded from `personas.py`; sign-offs shape every proposal. |
| Hormozi engine (value equation, offer builder, guarantee builder, lead magnets, hooks) | **Real logic**, running on demo inputs. The guarantee refusal is enforced and tested. |
| Proof Vault (verified-claims store + draft enforcement) | **Real.** Seeded with SquaresUp's verified facts; uncited claims are rejected before queueing, tested. |
| Scoreboard (recorded outcomes → CMO weighting + brief section) | **Real.** Empty until the owner records real results — it never fabricates a metric. |
| CEO goal-setting, department workflows | **Real logic**, running on deterministic demo data (sample leads, tickets, clients — all fake and labelled). |
| Morning brief | **Real.** Rendered from live state every time. |
| The "LLM" | **Stub.** `company_os/llm.py` ships `StubLLM`, which returns clearly-marked `[DEMO DRAFT]` template text offline. |
| Execution effects | **Demo.** Approving an action writes an audit-log entry; nothing leaves the machine. |
| Revenue / "$1M business" | **Not claimed.** There are no real customers, payments, or posts in demo mode. |

## Benchmarks & credits — patterns borrowed, code original

Kevin's standing rule: *open source is the benchmark.* Before finalising this layout we swept the established open-source multi-agent company/org frameworks and adopted the structural patterns that fit. **No code was installed or vendored — patterns only, rewritten.**

| Project | Pattern borrowed |
|---|---|
| [MetaGPT](https://github.com/FoundationAgents/MetaGPT) | **Role schema** — an agent defined by name / profile / goal / constraints maps directly onto our `Persona` (name / voice / optimises-for / never-does). **SOP thinking** — a fixed, ordered daily procedure (our Workflow Map) instead of free-form agent chat. **Structured artifacts as the medium** — agents here communicate through typed gate proposals (department / kind / title / detail / status), not chat transcripts. |
| [ChatDev](https://github.com/OpenBMB/ChatDev) | **The company metaphor with a CEO on top** and phase-based work — our CEO → departments → gate loop is a phase pipeline, not a swarm free-for-all. |
| [CrewAI](https://github.com/crewAIInc/crewAI) | **Agent definitions separated from engine code** (their `config/agents.yaml` / `agents/*.jsonc`) — our personas live in their own module, editable without touching the engine. Agent = role + goal + backstory ≈ our role + optimises-for + voice/charter. |
| [agency-swarm](https://github.com/VRSEN/agency-swarm) | **`agency_manifesto.md`** — shared instructions binding every agent; ours is [`MANIFESTO.md`](MANIFESTO.md). **Explicit, directional communication flows** — here the flow is one-directional by design: CEO → departments → gate → owner. Nobody talks around the gate. |
| [AutoGen](https://github.com/microsoft/autogen) | Surveyed; its conversational group-chat pattern was **not** adopted — free-form agent conversation is exactly what the approval gate exists to prevent. |

**Roadmap (patterns that would need a rewrite, listed honestly instead of faked):** per-agent folders with their own tools (agency-swarm layout), a typed pub/sub message bus (MetaGPT), YAML/JSONC-defined crews loaded at runtime (CrewAI), and pluggable real-tool execution behind the gate.

## Plugging in a real model

Implement the `LLM` protocol from `company_os/llm.py` (one method: `complete(prompt) -> str`) with your provider's SDK, and pass it to `engine.run_day(state, llm=your_client)`. Real outbound effects (posting, emailing, invoicing) belong behind `gate.execute` — the same choke point — so the approval rule survives going live.

## Layout

```
MANIFESTO.md            shared rules every agent operates under
assets/
  banner.png            README banner (1280x320)
  icon.png              logo mark (1024x1024)
  social-preview.png    GitHub social preview image (1280x640)
company_os/
  __main__.py           CLI: run-day / run-squaresup / record-outcome / approvals / approve / reject / execute / brief
  engine.py             the simulated day (the daily SOP) + execute-approved
  agents.py             CEO + CMO / CRO / COO / CFO
  personas.py           the five C-suite personas (name, voice, charter)
  hormozi.py            value equation, offer builder, guarantee builder, lead magnets, hooks
  proof_vault.py        verified-claims store — the CMO may only cite what's on file
  scoreboard.py         recorded real outcomes — the CMO's picks learn from results
  gate.py               THE approval gate — the only execution path
  brief.py              morning one-page brief renderer
  state.py              single-file JSON state store
  llm.py                LLM protocol + offline StubLLM
  squaresup.py          SquaresUp config: protected facts, real policies
  adapters.py           read-only adapters: Facebook, D1, Gmail
  squaresup_agents.py   the C-suite running the SquaresUp programme
docs/
  squaresup-wiring-plan.md  the one-gate wiring plan + Kevin's decision
tests/
  test_gate.py            gate enforcement tests
  test_brief.py           brief generator tests
  test_personas_hormozi.py  persona + Hormozi engine tests
  test_squaresup.py       SquaresUp wiring tests
  test_cmo_upgrades.py    Proof Vault + Scoreboard tests
```

## License

MIT
