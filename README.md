<p align="center">
  <img src="assets/banner.png" alt="Agent Company OS — Business in a Box: C-Suite" width="100%">
</p>

# Agent Company OS

<img align="right" src="assets/icon.png" alt="Agent Company OS icon" width="110">

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Tests](https://img.shields.io/badge/tests-71%20passing-brightgreen)
![Dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-green)
![Approval Gate](https://img.shields.io/badge/approval%20gate-enforced%20in%20code-red)
![Status](https://img.shields.io/badge/status-demo%20mode-orange)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

**A business-in-a-box C-suite: six AI executives run the day-to-day — and nothing goes live without the owner's yes.**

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

71 tests: the approval gate (unapproved/rejected actions never execute, no double-execution, `run-day` proposes but executes nothing), the brief generator (all three sections, queue counts, clearing after approval), the personas (all six charters load with their operating principles; a persona's sign-off shapes its department's drafts), the Chief Engineer seat (she proposes first-principles process reviews in both cycles, through the same gate), the Hormozi engine (scored offer stacks; the guarantee builder refuses an invented refund claim), the SquaresUp wiring (adapter parsers, protected-fact checks on CMO drafts, guarantee discipline, full-day queue integration, observation dedupe, and the brief's coverage line), the CMO upgrades (the Proof Vault rejects uncited claims and invented guarantee language before queueing; the Scoreboard's empty state stays honest and recorded outcomes change Maya's angle and hook picks), and the six-piece blueprint upgrades (context templates never leak into prompts, filled-in context reaches every agent prompt, the skills library loads and rejects malformed files, runs and executions land in the memory log, schedules validate against real commands, and the board's stuck column surfaces claims, fact-check failures, and adapter errors), and the dashboard (all six executives, the real gate queue, the embedded brief, SquaresUp numbers counted from adapter observations, HTML escaping, and honest empty states — zeros shown as zeros), and the Memory in a Box integration (a full cycle runs on the memory layer with the gate untouched, packs respect their budget, one executive's fact is recallable by another with its source, and a superseded fact returns the correction).

## The C-Suite (personas)

Each agent has a name, a voice, and a charter — what they optimise for and what they never do — plus, since 2026-11-28, a set of **operating principles** baked into the charter: the founder-archetype thinking each seat runs on, written in our own words (taste and focus for the CEO, working-backwards for the COO, three-question money discipline for the CFO, first principles for the Chief Engineer; the CMO keeps her Hormozi engine). Personas live in `company_os/personas.py` and shape the output: every proposal in the queue is framed and signed in its persona's voice. Shared rules for all six live in [`MANIFESTO.md`](MANIFESTO.md).

| Role | Persona | Voice | Optimises for | Never does |
|---|---|---|---|---|
| CEO | **Atlas Reed** | Calm operator; two priorities a week, no to the rest | Leverage — revenue first, then systems | Sets more than two weekly goals; bypasses the owner's approval |
| CMO | **Maya Brooks** | Hormozi-school direct response; value first, no hype the product can't cash | Offers so good people feel stupid saying no | Invents a guarantee, testimonial, or number; publishes unapproved |
| CRO | **Derek Kane** | Value-first seller; gives before he asks | Booked calls and honest pipeline | Sends an unapproved pitch; pressures or double-spams |
| COO | **Priya Nair** | Systems thinker; solves it in one reply, logs the fix | Response time under 4h, zero repeat tickets | Closes a ticket with a non-answer; promises unconfirmed dates |
| CFO | **Tom Okafor** | Plain numbers; anomalies flagged the day they appear | Cash clarity — every dollar accounted for | Moves money or refunds unapproved; smooths over an anomaly |
| ENG | **Ingrid Voss** | First principles; prices from raw parts up, deletes before automating | Fewer parts, fewer steps, lower true cost | Automates a step that should be deleted; accepts a cost without a parts-up breakdown |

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

## The six pieces — the blueprint, completed

The standard blueprint for "AI running a business" has six pieces, in build order: **context, skills, memory, tools (behind hard permission limits), schedules, and a board.** This repo now has all six — each one real, each one tested:

| Piece | Where it lives | How it works |
|---|---|---|
| 1 · Context | `context/` + `company_os/context.py` | A folder of plain documents — what you sell, your real prices, your customers, your voice, what needs your OK, your top-10 questions. Ships as a fill-in template; a file still marked TEMPLATE is ignored by the loader, so placeholders never leak into a prompt. Fill one in and every agent prompt is preceded by your facts — read first, by construction. Check it: `python -m company_os context` |
| 2 · Skills | `skills/` + `company_os/skills.py` | Every job done more than twice, written down once: one Markdown file per job (header + steps). Ships with two worked examples (the CMO's morning post, the COO's one-pass support reply). Malformed files fail loudly. List them: `python -m company_os skills` |
| 3 · Memory | `company_os/memory_log.py` + `company_os/memory_box.py` | An append-only record (`memory.jsonl` beside the state file): every run and every execution lands in it as it happens, and the morning brief carries the latest entries. Tomorrow's company knows what today did. Read it: `python -m company_os memory`. **Upgraded 2026-11-28 with Memory in a Box** (the sibling `memory-in-a-box` repo): the Proof Vault's verified claims seed a semantic fact store, every executive prompt is preceded by a context pack inside a 600-token budget, each run writes its facts and episodes back, and a forgetting pass consolidates — measured at 48.8% fewer context tokens than full-store dumps after one day, across all six executives (see `examples/memory_cycle.py` and `tests/test_memory_box_integration.py`). The JSONL stays as the audit story; the gate is untouched — memory informs prompts, it cannot act. |
| 4 · Tools, with limits | `company_os/gate.py` + `MANIFESTO.md` | The permission limits *are* the architecture: agents can draft anything and execute nothing. Money, contracts, and angry customers wait for the owner — enforced by the single execution choke point, not by a policy doc. |
| 5 · Schedules | `schedules.json` + `company_os/schedules.py` | The recurring runs (morning run, morning brief, Monday goals, Friday board) in one readable file, validated against the real CLI commands — an entry pointing at a command that doesn't exist fails at load, not at 7:30 AM. Renders ready-to-paste crontab lines: `python -m company_os schedule --crontab` |
| 6 · A Board | `company_os/board.py` | Done / Waiting for your yes / Stuck — stuck defined narrowly: payment claims only the owner can confirm, drafts that failed the fact check, adapters that failed on the last run. Rejected work isn't stuck; it's dead, by your decision. See it: `python -m company_os board` |

## The Course

**Business in a Box: The Demo Course** — a video course, currently in production, that teaches this system the way it was built: every lesson demos the real repo running on screen. No illustrated screens, no mock dashboards — the same commands from the Quickstart, filmed live.

- **Module 0 — The Gate.** Why nothing executes without the owner's yes, proven live: a rejected action that can never run, an approved one that runs exactly once.
- **Module 1 — Context.** Fill in the `context/` folder and watch the drafts change from stranger-written to staff-written.
- **Module 2 — Skills.** Write down a job you do twice; watch a department follow it.
- **Module 3 — Memory.** The running record: what the company remembers tomorrow about today.
- **Module 4 — Tools & the hard limits.** What agents may touch, what waits for the owner, and why the limit lives in code.
- **Module 5 — Schedules.** Put the company on a clock with `schedules.json`.
- **Module 6 — The Board.** Done / waiting / stuck: running the company from one view.
- **Module 7 — The C-Suite layer.** Personas, the Hormozi engine, the Proof Vault and Scoreboard, and the real SquaresUp wiring behind the same one gate.

Lesson 1 drops **Saturday, December 5, 2026, 7:00 PM Toronto** in the Automation Legends community; the launch is a sign-up series — each lesson is a real run of this repo, and the free SUITE starter pack (repo quickstart + the context template + the gate demo) goes to everyone who signs up. What the course claims is exactly what this README claims: the gate, the personas, the engines, and the six pieces are real and tested; draft bodies are `[DEMO DRAFT]` template text until you plug in a real model (see "Plugging in a real model"), and demo-mode execution writes an audit log instead of touching the real world.

## What's real vs stubbed — honestly

| Piece | Status |
|---|---|
| Approval gate, queue, audit log | **Real.** Enforced in code, covered by tests. |
| Personas (5 charters, voice framing) | **Real.** Loaded from `personas.py`; sign-offs shape every proposal. |
| Hormozi engine (value equation, offer builder, guarantee builder, lead magnets, hooks) | **Real logic**, running on demo inputs. The guarantee refusal is enforced and tested. |
| Six pieces (context folder, skills library, memory log, schedules, board) | **Real.** Context ships as an unfilled template (the loader ignores template files — the demo business has no filled-in context, and the brief says so); skills/schedules ship with worked examples; memory records real runs of this repo only. |
| Proof Vault (verified-claims store + draft enforcement) | **Real.** Seeded with SquaresUp's verified facts; uncited claims are rejected before queueing, tested. |
| Scoreboard (recorded outcomes → CMO weighting + brief section) | **Real.** Empty until the owner records real results — it never fabricates a metric. |
| CEO goal-setting, department workflows | **Real logic**, running on deterministic demo data (sample leads, tickets, clients — all fake and labelled). |
| Morning brief | **Real.** Rendered from live state every time. |
| Dashboard (Company Brain one-pager) | **Real.** `python -m company_os dashboard` renders one self-contained HTML page from the same live state — executives, gate queue, the brief, Scoreboard/Proof Vault, and the SquaresUp numbers from adapter observations. Empty sources render empty; nothing is seeded or estimated. |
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
context/                Piece 1: the business-context folder (fill-in template)
skills/                 Piece 2: the skills library (one Markdown file per job)
schedules.json          Piece 5: what runs on its own, and when
assets/
  banner.png            README banner (1280x320)
  icon.png              logo mark (1024x1024)
  social-preview.png    GitHub social preview image (1280x640)
company_os/
  __main__.py           CLI: run-day / run-squaresup / record-outcome / approvals / approve / reject / execute / brief / dashboard / board / context / skills / memory / schedule
  engine.py             the simulated day (the daily SOP) + execute-approved
  agents.py             CEO + CMO / CRO / COO / CFO / ENG
  personas.py           the six C-suite personas (name, voice, charter, principles)
  hormozi.py            value equation, offer builder, guarantee builder, lead magnets, hooks
  proof_vault.py        verified-claims store — the CMO may only cite what's on file
  scoreboard.py         recorded real outcomes — the CMO's picks learn from results
  gate.py               THE approval gate — the only execution path
  brief.py              morning one-page brief renderer
  dashboard.py          the Company Brain one-pager: executives + gate + brief + scoreboard/vault + SquaresUp, as one HTML page
  context.py            Piece 1: context loader (templates never leak into prompts)
  skills.py             Piece 2: skills library loader
  memory_log.py         Piece 3: append-only company memory (memory.jsonl)
  schedules.py          Piece 5: schedules.json loader/validator + crontab render
  board.py              Piece 6: the board — done / waiting / stuck
  state.py              single-file JSON state store
  llm.py                LLM protocol + offline StubLLM
  squaresup.py          SquaresUp config: protected facts, real policies
  adapters.py           read-only adapters: Facebook, D1, Gmail
  squaresup_agents.py   the C-suite running the SquaresUp programme
dashboard/
  index.html            the generated Company Brain one-pager (regenerate: python -m company_os dashboard)
docs/
  squaresup-wiring-plan.md  the one-gate wiring plan + Kevin's decision
tests/
  test_gate.py            gate enforcement tests
  test_brief.py           brief generator tests
  test_personas_hormozi.py  persona + Hormozi engine tests
  test_squaresup.py       SquaresUp wiring tests
  test_cmo_upgrades.py    Proof Vault + Scoreboard tests
  test_blueprint.py       six-piece upgrade tests (context/skills/memory/schedules/board)
  test_dashboard.py       dashboard generator tests (sections, gate queue, escaping, honest empty states)
```

## License

MIT
