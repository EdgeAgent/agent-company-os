# The 56-Agent Loop, Rebuilt as Company OS Loops

Teardown of Andi Xiong's "56 AI Agents Run a One-Person Company" reel (posted 2026-11-28)
and the design for running the same system as **five standing loops inside Company OS** —
Kevin's executives, Kevin's skills, Kevin's gate, Kevin's CLIs. No paid SaaS stack.

The reel's "56" is a hook. Underneath it there are five loops and roughly a dozen real
roles. This doc names the roles, maps each loop to the executive who owns it, specifies
the skills each agent carries, and marks the three upgrades that are genuinely new.

---

## The whole system on one screen

| # | Loop | Owner | Cadence / trigger | Output |
|---|------|-------|-------------------|--------|
| 1 | **Signal & Content** (marketing) | Maya Brooks, CMO | Trend sweep daily ~07:00; content drafted in the 07:30 morning run | Approved posts/shorts shipped to FB, IG, LinkedIn, YouTube |
| 2 | **Front Desk** (engagement) | Priya Nair, COO | Always-on: every comment/DM lands in the One Inbox | Draft replies in Kevin's voice, stopped at the gate |
| 3 | **Pipeline** (sales) | Derek Kane, CRO | Always-on intake; follow-up sweep daily | Scored leads, booked calls, quotes + pay links |
| 4 | **The Spine** (orchestrator) | Atlas Reed, CEO (+ Ingrid Voss, Eng) | Daily cycle: 07:15 goal refresh → 07:30 run → 07:45 brief; Fri 16:00 board | The morning brief; every loop fed, gated, and logged |
| 5 | **The Scoreboard Loop** (feedback) | Tom Okafor, CFO → Maya | Weekly, Sun evening → feeds Monday 07:15 goal refresh | Next week's content plan, steered by what actually sold |

**The gate sits in the same place in every loop:** agents propose (`gate.propose`),
Kevin approves (`gate.approve`), and only an approved item can ever execute
(`gate.execute` — the single choke point in `company_os/gate.py`). Nothing sends,
posts, invoices, or books without passing it.

---

## The CLI layer — every agent's hands (standing rule)

**Principle: agents act through CLIs and APIs first. The browser is the fallback,
not the default.** Every agent in every loop is equipped with CLI access as its hands —
the same CLI-first doctrine the whole stack already runs on (it is why the credential
rule works: CLI routes need nothing from Kevin's hands).

The CLIs already on the box, and who drives them:

| CLI | What it does | Driven by |
|-----|--------------|-----------|
| `facebook-cli` | FB groups, Pages, posts, comments | Loops 1, 2, 3 |
| `hatch_messenger_cli` | Messenger reads/sends | Loops 2, 3 |
| `instagram-cli` / `instagram-messages-cli` | IG posts, DMs | Loops 1, 2, 3 |
| `hatch_gws_cli gmail` / `google_calendar` | Mail, calendar, booking | Loops 2, 3, 4 |
| Vapi CLI / API (custom connector) | AI calls, ring checks | Loop 3 |
| Twilio (agent-phone-skill route) | Scripted calls, SMS confirmations | Loop 3 |
| `cloudflare` | Sites, DNS, Workers (SquaresUp, AgencyLead) | Loop 4 (Ingrid) |
| GitHub connector | Repos, backups on finish | Loop 4 (Ingrid) |
| Company OS CLI (`run-day`, `run-squaresup`, `brief`, `board`) | The daily cycle itself | Loop 4 |

**Guardrails stay attached.** Ultimate CLI remains hard-blocked on platform bans,
credential capture, other people's access, and rate-limit bypass — equipping every
agent with CLIs does not widen what any agent is allowed to do. The gate still decides
*what* may run; the CLI layer is only *how* approved work gets done. New CLI needs go
through Tool Scout first (best tool, licence and maintenance checked), never installed
blind.

---

## Section-by-section teardown of the reel

### 1. Marketing — "One Brain" trend watch → content factory → scheduled shipping

- **What it does:** watches what's trending, turns it into content, ships it everywhere
  at the best times.
- **Agents it implies (≈10 of the "56"):** Trend Spotter, Keyword Miner, Topic Ranker,
  Script Writer, Hook Writer, Visual Maker, Shorts Renderer, Caption Writer,
  Scheduler, Channel Poster.
- **Tools it uses:** Google Trends, Semrush, SparkToro (trend data); Claude (writing);
  Higgsfield (visuals); Remotion (shorts rendering); Metricool (multi-channel
  scheduling).
- **The loop:** trend signals → ranked topics → drafted content → scheduled posts →
  engagement data flows to Section 2 and Section 5.

### 2. Engagement — instant replies in the owner's voice, stopped for approval

- **What it does:** every comment and DM gets an instant reply written as the owner —
  but the agent stops before sending and waits for a final yes.
- **Agents it implies (≈6):** Inbox Watcher, Comment Triager, DM Responder,
  Voice Matcher, Objection Handler, Escalation Router.
- **Tools:** ManyChat (the reply/approval layer).
- **The loop:** comment/DM arrives → draft reply in owner's voice → **approval stop** →
  send → conversation outcome flows to Section 3 as a lead signal.
- **Note:** this approval stop is the one place the reel's system and Kevin's agree
  completely — except Kevin's gate is enforced in code, not in a chatbot setting.

### 3. Sales — One Inbox, scoring, booking, quotes, deposits

- **What it does:** every lead source lands in one inbox, gets scored, gets booked,
  gets quoted, gets a deposit link.
- **Agents it implies (≈12):** Lead Catcher (per source), Deduper, Enricher, Scorer,
  Qualifier, Booker, Confirmation Sender, Quote Builder, Deposit Chaser,
  Follow-Up Runner, No-Show Recovery, Pipeline Cleaner.
- **Tools:** CallRail (call leads), website forms, DMs (sources); HubSpot (CRM +
  scoring); Calendly (booking); Twilio (confirmations).
- **The loop:** lead arrives → dedupe + enrich → score → qualify → book → confirm →
  quote + deposit → closed/won/lost flows to Section 5.

### 4. Orchestrator — the layer that ties it together

- **What it does:** one conductor reads plain files (voice, offer, rules) and drives
  CRM, calendar, and channels over MCP so the other sections behave as one company.
- **Agents it implies (≈4):** the Orchestrator itself, the Rules Keeper, the
  Connector Runner, the State Logger.
- **Tools:** Claude Code + MCP.
- **The loop:** plain-file rules in → tasks routed to sections → state logged →
  the owner reads one summary, not five dashboards.

### 5. Feedback — closed deals steer next week's content

- **What it does:** what sold becomes the input to what gets made next week.
- **Agents it implies (≈4):** Results Collector, Dashboard Builder, Insight Extractor,
  Content Strategist.
- **Tools:** Looker Studio.
- **The loop:** closed deals → weekly numbers → insights ("multi-unit content brought
  the buyers") → next week's topics — which is Section 1's input. **This is the loop
  that makes it a loop.** The remaining ~20 of the "56" are per-channel and per-source
  duplicates of the roles above (one catcher per source, one poster per channel).

---

## Mapped to Company OS — what Kevin already has, what's missing

| Reel section | Company OS owner | Already has | Genuinely missing |
|---|---|---|---|
| 1. Marketing | **Maya** (CMO) | Hormozi offer engine + Proof Vault (claims checked before the queue); `skills/morning-social-post.md`; content skills (`hermes-content-team`, `hermes-faceless-reels`, `hermes-stick-explainer`, `stick-shorts-director`, `copywriter`, `social_publishing`); SquaresUp daily post programme running | Trend feed as a *standing* input (Upgrade B); closed-loop steering (Upgrade A) |
| 2. Engagement | **Priya** (COO) | `skills/support-reply-one-pass.md`; the gate itself (stronger than ManyChat's pause); Messenger/Gmail/IG connectors all live; HEARTBEAT watches already flag replies on every watched thread | One Inbox consolidation (Upgrade C); a draft-reply pass that runs on *every* inbound, not just watched threads |
| 3. Sales | **Derek** (CRO) | AgencyLead CRM + the full lead spec and 0–100 buyer scoring (Real Estate Autopilot's 6-question rubric); `agencylead_pipeline`; `agent_phone_skill` (Vapi/Twilio, ring-verification standard); the 4-hourly FB group sales scan already running; PayPal links as the deposit rail | One Inbox (Upgrade C) feeding Derek instead of per-channel checks; automated quote assembly (templates exist in the Hormozi pack — wiring, not writing) |
| 4. Orchestrator | **Atlas** (CEO) + **Ingrid** (Eng) | The whole repo: personas + charters, `gate.py` choke point, `schedules.json` daily cycle, Memory in a Box integrated (48.8% token saving measured), the Jarvis crew registry (144+ agency-agents specialists behind the containment rule), context files `01-business` → `06-top-questions` = the reel's "plain files for voice, offer, rules" | A real model behind the executives (the Blocker, below) |
| 5. Feedback | **Tom** (CFO) → Maya | `scoreboard.py` + Maya's Scoreboard; the Friday board review (16:00) already renders what got done / what's waiting / what's stuck | The weekly hand-off itself: Tom's numbers becoming Maya's topic plan (Upgrade A) |

---

## The loop + skill spec

House rules hold in every loop: **the gate before anything sends or posts; one email
per person, sent once, follow-up only on reply; the scrub list is absolute; no spend.**

### Loop 1 — Signal & Content (Maya)

- **Trigger/cadence:** trend sweep daily ~07:00; drafting inside the 07:30 morning run
  (`run-squaresup` pattern, one run per business line).
- **Agents:** Trend Spotter → Topic Ranker → Maya (writer) → Channel Poster.
- **Skills:** `trend_research` (EXISTS — last-30-days sweep across Reddit/X/YouTube/HN,
  signal vs noise) · `copywriter` (EXISTS) · `hermes-content-team` /
  `hermes-faceless-reels` / `stick-shorts-director` (EXIST — video lanes) ·
  `social_publishing` + `social_post_caption_image_gate` (EXIST — post only counts
  done when read-back proves caption + image survived) · `youtube_upload_metadata_gate`
  (EXISTS) · **NEW: `trend-feed`** — one-line spec: runs `trend_research` on a fixed
  topic list per business line and writes a dated ranked-topic file to the business's
  context folder, so the morning run reads topics instead of inventing them.
- **CLIs driven:** `facebook-cli`, `instagram-cli`.
- **Inputs:** trend-feed file, Proof Vault claims, last week's Scoreboard (Loop 5).
- **Outputs:** drafted posts/shorts → gate queue.
- **Gate sits:** before any post ships — Maya proposes, Kevin approves, execute posts.

### Loop 2 — Front Desk (Priya)

- **Trigger/cadence:** always-on — a new item in the One Inbox (Upgrade C) starts a pass.
- **Agents:** Inbox Watcher → Priya (drafter) → Escalation Router (anything money,
  angry, or legal goes straight to Kevin, no draft).
- **Skills:** `support-reply-one-pass` pattern (repo skill, EXISTS) · `humanizer`
  (EXISTS — drafts read like a person) · `messaging` (EXISTS) · `email_management`
  (EXISTS) · **NEW: `inbox-draft-pass`** — one-line spec: for each new One-Inbox item,
  classify (question / buying intent / support / noise), draft one reply in Kevin's
  voice from the context files, and queue it at the gate; never sends.
- **CLIs driven:** `hatch_messenger_cli`, `instagram-messages-cli`, `hatch_gws_cli`.
- **Inputs:** One Inbox items; context files `04-voice.md`, `05-approval-rules.md`,
  `06-top-questions.md`.
- **Outputs:** reply drafts → gate queue; buying-intent items flagged to Loop 3.
- **Gate sits:** before any reply sends. (Keyword auto-sends Kevin already armed —
  GROK/SUITE/MEMORY and the rest — stay armed; they are pre-approved exceptions,
  not a new hole in the gate.)

### Loop 3 — Pipeline (Derek)

- **Trigger/cadence:** always-on intake from the One Inbox + the standing scans
  (AgencyLead FB group scan every ~4h, SquaresUp onboarder scan every ~4h — both
  already live); follow-up sweep daily.
- **Agents:** Lead Catcher → Deduper → Scorer → Derek (qualifier/booker) →
  Quote Builder.
- **Skills:** `agencylead_pipeline` (EXISTS — sourcing, enrichment, the locked lead
  spec) · `real-estate-autopilot` (EXISTS — 6-question scoring, Hot ≥70 / Warm 40–69 /
  Cold <40) · `agent_phone_skill` (EXISTS — Vapi/Twilio calls, ring-verification,
  booking tool-calls) · `hermes-revenue-lead-packs` / `hermes-revenue-booked-calls`
  (EXIST — the revenue playbooks) · `scheduling` (EXISTS) · **NEW: `quote-assembler`**
  — one-line spec: from an approved template + the lead's real numbers, assemble the
  branded quote/pack document and its PayPal link, ready for the gate; invents no
  numbers (Proof Vault rules apply).
- **CLIs driven:** Vapi, Twilio, `hatch_gws_cli` (Gmail + Calendar), `facebook-cli`.
- **Inputs:** One Inbox buying-intent items, scan results, the Detroit/Cincinnati
  lead pools.
- **Outputs:** scored leads in the CRM, booked calls, quote + pay-link drafts → gate.
- **Gate sits:** before any pitch, quote, or call campaign goes out. (Ring-check calls
  are verification, already standard; sales calls follow the phone skill's own
  approval gates.)

### Loop 4 — The Spine (Atlas + Ingrid)

- **Trigger/cadence:** the repo's own `schedules.json` — Mon 07:15 goal refresh,
  daily 07:30 run, 07:45 brief, Fri 16:00 board.
- **Agents:** Atlas (priorities, says no) → Ingrid (systems, CLI wiring, deletes
  steps before automating them) → the loop owners.
- **Skills:** `skill_delegator` (EXISTS — routes work to the right skill) ·
  `planning_with_files` (EXISTS — one living PLAN.md per multi-session job) ·
  `tool_scout` (EXISTS — any new tool gets scouted first) · `agent_tree` (EXISTS —
  Lead/Swarm/Advisor for big jobs) · Memory in a Box (INTEGRATED in the repo —
  `company_os/memory_box.py`).
- **CLIs driven:** the Company OS CLI itself, `cloudflare`, GitHub (backup on finish).
- **Inputs:** context files `01`–`06`, Memory in a Box packs, every loop's state.
- **Outputs:** the one-page morning brief; the gate queue Kevin works from.
- **Gate sits:** this loop *is* the gate's home — `propose → approve → execute`,
  execute exactly once, rejected items can never run.

### Loop 5 — The Scoreboard Loop (Tom → Maya)

- **Trigger/cadence:** weekly, Sunday evening; lands in Monday's 07:15 goal refresh.
- **Agents:** Tom (results collector — cash is only real when collected) → Insight
  Extractor → Maya (next week's topics).
- **Skills:** `autonomous-optimization-framework` (EXISTS — measure/diagnose/
  experiment under an economic control plane) · **NEW: `weekly-feedback-brief`** —
  one-line spec: reads the Scoreboard + CRM outcomes for the week, writes a one-page
  brief (what sold, which content preceded it, what to make more/less of) into Maya's
  context before the Monday refresh.
- **CLIs driven:** none directly — reads repo state and CRM records.
- **Inputs:** Scoreboard, closed/won/lost from Loop 3, engagement from Loop 1.
- **Outputs:** the feedback brief → Loop 1's topic ranking and Atlas's weekly goals.
- **Gate sits:** the brief is advice, not action — no gate needed; the content it
  steers still passes Loop 1's gate.

---

## The three genuine upgrades

### A. Closed-loop feedback — Derek's results → Maya's content plan

- **Exists:** `scoreboard.py`, the Friday board, Derek's pipeline records, Maya's
  topic drafting.
- **Build:** the `weekly-feedback-brief` skill + one join: tag each closed deal with
  the content/campaign the buyer touched (the SUITE/MEMORY keyword comments and the
  scan logs already carry this), then the Sunday brief ranks next week's topics by
  what preceded revenue, not by likes.
- **Size:** small — one skill, one tagging field, one scheduled run. Days, not weeks.

### B. Trend feed as a standing input

- **Exists:** `trend_research` does the full sweep today, but only when someone asks.
- **Build:** the `trend-feed` skill + a schedule entry per business line (daily
  ~07:00, before the morning run), writing the ranked-topic file the drafting pass
  already knows how to read.
- **Size:** small — one skill wrapper around an existing skill, plus schedule lines.

### C. One scored inbox across Messenger / Gmail / Instagram

- **Exists:** all three connectors live (`hatch_messenger_cli`, `hatch_gws_cli`,
  `instagram-messages-cli`); HEARTBEAT watches already sweep them for watched
  threads; AgencyLead scoring exists for real-estate leads.
- **Build:** one normaliser that lands every inbound (Messenger DM, Gmail message,
  IG DM) as a single inbox record — person, channel, text, timestamp, dedupe key —
  plus the `inbox-draft-pass` skill on top, and a scoring pass that routes
  buying-intent to Derek and everything else to Priya. Read/write through the CLIs;
  the browser is not involved.
- **Size:** the biggest of the three — a real build (normaliser + store + two
  passes), but every input already exists. Call it a focused week, test-first,
  per the software-company pipeline.

---

## The honest blocker

**The executives don't write for real yet.** `company_os/llm.py` ships `StubLLM` —
draft bodies come back as `[DEMO DRAFT]` template text until a real model is plugged
in behind the `LLM` protocol (`complete(prompt) -> str`) via
`COMPANY_OS_LLM_BASE_URL`. Picking that route is **Kevin's call**, and it is the only
blocker of its kind: the gate, the charters, the schedules, the Proof Vault, the
memory, the adapters, and every loop above are built and tested around it. The three
upgrades are all buildable now — they move data and drafts; the day the model route
lands, the same loops start producing real executive writing with no redesign.
