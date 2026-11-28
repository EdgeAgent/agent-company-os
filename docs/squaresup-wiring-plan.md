# Wiring Plan — Agent Company OS → SquaresUp (real everything)

> **DECISION — Kevin, 2026-11-28: "One gate — Company OS runs the whole SquaresUp
> programme."** The Company OS gate queue is the single approval point for the
> SquaresUp daily programme. The existing `squaresup-daily-post-and-monitor` cron
> is to be retired into Company OS at cutover (Phase 1 builds and proves the
> wiring first; the cron keeps running untouched until Kevin sees Phase 1
> working and orders the cutover).

**Date:** 2026-11-28 · **Status:** PLAN ONLY — no code changed, nothing sent or posted.
**Goal:** replace Company OS's demo data with SquaresUp's real inputs, real drafts, and
gate-approved real outputs, so the C-suite runs Kevin's actual roofing business
(squaresup.ca) instead of a simulation.

Everything below is grounded in files read on 2026-11-28: `company_os/` source,
the facebook_cli connector doc + references, `~/workspace/roofscope-ai/worker/schema.sql`
and `app-worker.js`, the existing daily-programme cron spec, and
`~/workspace/your_files/squaresup-hormozi-marketing-2026-11-27.md`.

---

## 1. What "real everything" means, concretely

Today Company OS is a sealed demo: `agents.py` runs on hardcoded `SAMPLE_LEADS`,
`SAMPLE_TICKETS`, a `DEMO_PRODUCT`, and day-seeded random numbers; `llm.py` ships only
`StubLLM`, whose output is prefixed `[DEMO DRAFT]`; `gate.execute()` writes an audit-log
entry and nothing leaves the machine. "Real everything" swaps each of those three layers:

**Real inputs (replace the SAMPLE_* constants and the random day-seed):**
- **Page post comments** — `facebook-cli pages posts list` (Page ID 61597254080481) to
  enumerate the SquaresUp Page's posts, then `post comments read` per post. Supported today.
- **Roofing-group comments** — `groups posts` + `post comments read` on Kevin's SquaresUp
  posts in the joined groups (Roofers Needed, Roofing group., Roofing Contractors &
  Builder Group; Roof Talk pending approval). Supported today.
- **Signup / trial events** — the SquaresUp accounts backend is real: D1 `squaresup-db`
  `users` table carries `created_at`, `trial_ends_at`, `plan_state`, `paid_until`
  (verified in `worker/schema.sql`). Signups, trial starts, and trial-expiry lists are
  queryable from D1. **Gap:** there is no admin/reporting API endpoint in `app-worker.js`
  (only `/api/signup`, `/api/me`, `/api/jobs`, `/api/payments/claim`, …) — reads go
  through D1 access via the Cloudflare connector, not an existing API.
- **Payment claims** — D1 `payments` table records "I've paid" claims
  (`status='claimed'`). A claim is explicitly **not** proof of payment (schema comment);
  confirmation still happens in PayPal, then `worker/activate.py` flips the account.
- **Page inbox DMs — NOT AVAILABLE (honest gap).** The facebook_cli connector has no
  Page inbox/messages command anywhere in its doc or references (verified by grep —
  "inbox/messages" appears only in the Marketplace selling guide). The separate
  Messenger connector covers Kevin's *personal* Messenger threads, not the Page's
  business inbox. Until that changes, Page DMs are Kevin-eyeballs-only in Meta Business
  Suite, and the wired system must say "inbox not covered" in the brief rather than
  imply full monitoring. Partial cover: `hello@squaresup.ca` forwards to Kevin's Gmail,
  which *is* readable, and personal-Messenger roofer replies are readable.

**Real drafts (replace StubLLM + demo copy):**
- A real LLM implements the one-method `LLM` protocol in `llm.py` — the only plug-in
  point needed. The `[DEMO DRAFT]` prefix disappears only when this lands.
- The CMO (Maya Brooks persona) drafts from the **protected-facts block**, taken verbatim
  from the existing daily-programme cron spec — never invented, never edited by an agent:
  first scope free with no account · $79 CAD/month flat · benchmark = 621 London, Ontario
  roofs, size typically within 3.6%, pitch within 0.6° · the written remedy · demo total
  $8,519.01 · single CTA squaresup.ca.
- Offer/guarantee copy comes from the already-built Hormozi pack
  (`squaresup-hormozi-marketing-2026-11-27.md`): the Grand Slam stack and the named
  guarantee built from the remedy as written on the live page. `hormozi.build_guarantee`
  already refuses to invent policies — SquaresUp's real policies (the remedy; the
  replacement-style terms) replace `DEMO_POLICIES`. **Standing flag from the pack:**
  the remedy's tolerance numbers were drafted and panel-flagged as never specifically
  approved by Kevin — the wired CMO uses the remedy wording as published, and does not
  restate tolerance numbers in new copy until Kevin rules on them.
- Angle rotation (free scope / benchmark / remedy / flat-vs-meter / 15s demo video /
  bar short) and the one-post-per-day budget come from the existing cron spec, not a
  new invention. Media assets already exist in `~/workspace/roofscope-ai/assets/` and
  `~/workspace/your_files/squaresup-assets-highimpact/` (incl. the 15s feed cut).

**Real outputs (only through the gate):**
- Agents still only `gate.propose()`. Nothing executes except via `gate.execute()` on
  an `approved` action — that code path already exists and already refuses everything
  else. Phase 2 (below) plugs the real effects into that one choke point.
- Kevin's standing daily-programme order (2026-11-27) already authorises the daily
  post; this plan keeps the gate **visible anyway**: every day's post, reply, and
  follow-up appears in the queue and the morning brief as a named item Kevin can
  reject, so the standing order never becomes an invisible auto-poster.

## 2. Role map — who does what for SquaresUp

| Role | Persona | SquaresUp job | Real inputs | Output (all via gate) |
|---|---|---|---|---|
| CEO | Atlas Reed | Weekly growth goals for SquaresUp (e.g. "X scopes started, Y trials") | Page reach/engagement (`pages posts list` metrics), signup counts from D1 | Goals in state + brief; assigns the week's angle emphasis |
| CMO | Maya Brooks | The ONE daily high-impact post + group value posts | Protected facts, Hormozi pack, angle rotation, yesterday's post metrics | 1 post draft/day (Page), value-post drafts for groups (≈2:1 value:pitch per panel guidance) |
| CRO | Derek Kane | Roofer reply follow-ups; trial→paying conversion | Comment/reply flags from monitoring; D1 trial list (trials ending in 3 days / expired) | Follow-up drafts per roofer; trial-expiry nudge drafts (PayPal link, activation-time honesty) |
| COO | Priya Nair | Support questions from Page comments (and Gmail via hello@) | Page post comments, hello@squaresup.ca mail in Gmail | Support reply drafts; "inbox not covered" note for Page DMs (gap above) |
| CFO | Tom Okafor | PayPal payment watch + trial-expiry list | D1 `payments` claims, `users.trial_ends_at` / `paid_until` | Daily list: claims awaiting Kevin's PayPal confirmation, trials expiring, accounts to activate (`activate.py` stays Kevin-run) |

The morning brief (`brief.py`) keeps its three sections — what came in / what went out /
what needs your yes — but fed with real numbers: comments flagged, signups, claims,
trials expiring, and the pending queue.

## 3. Phased wiring

**Phase 1 — Read-only real inputs + real drafts through the gate (build first)**
1. `squaresup.py` config module: Page ID, group IDs, protected-facts block, real
   policies for the guarantee builder, angle rotation. Demo constants deleted, not
   left alongside.
2. Input adapters (read-only): facebook_cli reads (Page posts/comments, group posts/
   comments), D1 reads (signups, trials, payment claims), Gmail check for hello@ mail.
   Each adapter lands its findings in state as *observations*, never actions.
3. Real LLM behind the `LLM` protocol; personas draft from observations + protected
   facts. CMO produces the daily post; CRO/COO produce reply/follow-up drafts; CFO
   produces the watch lists; CEO sets goals from real metrics.
4. `run-day` = the daily programme: monitor → flag → draft → queue → brief to Kevin.
   `execute_approved` still only writes the audit log in this phase — Kevin copies/
   approves as today. This phase changes **nothing** externally.
5. Reconcile with the existing `squaresup-daily-post-and-monitor` cron: Company OS
   becomes its drafting/queueing engine (one queue, one brief), not a second drafter
   running in parallel.

**Phase 2 — Execution hooks behind `gate.execute`**
1. Dispatch on action kind: `post` → `pages posts create` (or schedule, 10 min–29 days
   window); `comment_reply` → `pages comments reply`; group value posts → group post
   create; CRO follow-ups → the route the conversation already lives on (Messenger /
   Gmail).
2. Note the double gate: every facebook_cli write *also* raises its own approval card.
   That's acceptable (defence in depth) but must be designed for, so Kevin isn't
   asked twice in a confusing way — Company OS approval first, connector card as the
   final confirm.
3. CFO execution stays manual by design: PayPal confirmation and `activate.py` remain
   Kevin's hands — the CFO proposes, Kevin activates. No PayPal connector exists and
   PayPal notifications land in Kevin's iCloud email, which the system cannot see.
4. Kill-switches: per-kind auto-execution off by default; any Facebook 403/consent
   wall stops that step and reports once (the cron spec's crash rule), never retry-loops.

**Risks**
- **Platform walls:** Page commands can hit `PROFESSIONAL_CONSENT_REQUIRED` or the
  phone-app identity check (both already seen on this Page) — Kevin's hands, once,
  reported plainly.
- **Group rules:** Roof Talk Rule 1 bans self-promo; The Roofers Club bans ads. The
  CMO's group output must stay value-first or the account eats a ban — this is a
  content risk, not a code risk.
- **Fact drift:** an LLM drafting daily will eventually paraphrase a protected fact
  wrong (a price, the benchmark). Mitigation: protected facts are injected verbatim
  and post-checked against the block before queueing; a draft that alters one is
  auto-rejected before Kevin ever sees it.
- **Coverage illusion:** the brief must keep printing "Page inbox: not covered"
  until a real inbox route exists — otherwise Kevin believes DMs are watched when
  they aren't (the exact failure the current heartbeat already flags for group
  comments it can't verify).
- **Double systems:** if the old cron and Company OS both draft daily posts, Kevin
  gets two posts and two briefs. Phase 1 step 5 exists to prevent that.

## 4. The one decision Kevin needs to make

**Does the Company OS gate queue become the single approval point for the SquaresUp
daily programme — i.e. the existing daily cron is retired into Company OS (Phase 1
step 5) — or does Company OS run as a drafting sidecar while the current cron keeps
running the programme as-is?**

Recommendation: single queue. One place where Kevin says yes, one brief, no
duplicate posts — and the gate he asked for stays the visible centre of the system.
Everything else in this plan proceeds either way; this choice decides whether
Phase 1 ends with a merge or a parallel run.
