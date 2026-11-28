"""Read-only input adapters for the SquaresUp wiring (Phase 1).

Each adapter shells out to an already-connected connector CLI and parses
its JSON. Adapters are READ-ONLY by construction: they expose no write
methods, and everything they find lands in state as an *observation* —
never as an action. Turning an observation into work is the agents' job,
and turning work into effects stays behind the approval gate.

The command runner is injectable so tests can feed fixture JSON instead of
touching live accounts. Parsers are pure functions over the connector
output shapes verified live on 2026-11-28.

Coverage honesty: there is deliberately NO Page-inbox adapter. The
facebook_cli connector has no Page inbox/messages command (verified), so
Page DMs cannot be read here and the brief says so.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Callable

from . import squaresup

FB_CLI = "/opt/hatch/bin/facebook-cli"
GMAIL_CLI = "/opt/hatch/bin/hatch_gws_cli"

Runner = Callable[[list[str]], dict]


class AdapterError(RuntimeError):
    """A connector read failed. Collected and reported, never retried in a loop."""


def subprocess_runner(argv: list[str]) -> dict:
    """Run a connector CLI and parse its stdout as JSON.

    A command that succeeds with empty stdout (e.g. Gmail triage reporting
    "no messages" on stderr) parses as an empty dict — the parsers treat
    missing keys as no results.
    """
    proc = subprocess.run(argv, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip()[-400:]
        raise AdapterError(f"{argv[0]} {' '.join(argv[1:3])} failed (exit {proc.returncode}): {tail}")
    out = proc.stdout.strip()
    if not out:
        return {}
    try:
        return json.loads(out)
    except json.JSONDecodeError as exc:
        raise AdapterError(f"{argv[0]} returned non-JSON output: {exc}") from exc


# ---------------------------------------------------------------------------
# Pure parsers (fixture-tested)
# ---------------------------------------------------------------------------

def _count_from_activity(activity: list[dict], field: str) -> int | None:
    """pages posts list reports counts as display text when value is null."""
    for entry in activity or []:
        if entry.get("field") == field:
            if isinstance(entry.get("value"), (int, float)):
                return int(entry["value"])
            text = (entry.get("rendered_text") or "").strip()
            return int(text) if text.isdigit() else None
    return None


def parse_page_posts(raw: dict) -> list[dict]:
    posts = []
    for item in raw.get("results", []):
        posts.append(
            {
                "post_id": item.get("object_id"),
                "published_time": item.get("published_time"),
                "comment_count": _count_from_activity(item.get("activity", []), "comment_count"),
                "caption": (item.get("metadata") or {}).get("caption_excerpt"),
            }
        )
    return [p for p in posts if p["post_id"]]


def parse_comments(raw: dict, *, source: str, post_id: str, post_url: str | None = None) -> list[dict]:
    comments = []
    for c in raw.get("data", []):
        comments.append(
            {
                "key": f"fb-comment:{c.get('id')}",
                "source": source,
                "kind": "page_comment" if source == "facebook_page" else "group_comment",
                "ref": post_id,
                "post_url": post_url or (raw.get("summary") or {}).get("post_url"),
                "author": c.get("author_name"),
                "author_id": c.get("author_id"),
                "text": c.get("text") or "",
                "at": c.get("created_time"),
                "url": c.get("comment_url"),
                "meta": {},
            }
        )
    return comments


def parse_d1_rows(raw: dict) -> list[dict]:
    """cf_api wraps D1 results as {result: [{results: [rows...]}]}."""
    result = raw.get("result") or []
    if result and isinstance(result[0], dict):
        return result[0].get("results") or []
    return []


def parse_gmail_triage(raw: dict) -> list[dict]:
    mail = []
    for m in raw.get("messages", []):
        mail.append(
            {
                "key": f"gmail:{m.get('id')}",
                "source": "gmail",
                "kind": "support_email",
                "ref": m.get("id"),
                "author": m.get("from"),
                "text": f"{m.get('subject', '')} — {m.get('snippet', '')}".strip(" —"),
                "at": (m.get("message_sent_at") or {}).get("utc") or m.get("date"),
                "meta": {"subject": m.get("subject")},
            }
        )
    return mail


def observations_from_d1(users: list[dict], claims: list[dict], now: int) -> list[dict]:
    """Turn D1 user/payment rows into observations (pure, fixture-tested)."""
    obs: list[dict] = []
    for u in users:
        obs.append(
            {
                "key": f"d1-signup:{u['id']}",
                "source": "d1",
                "kind": "signup",
                "ref": u["id"],
                "author": u.get("email"),
                "text": f"Signup: {u.get('email')} ({u.get('company') or 'no company name'}), plan_state={u.get('plan_state')}",
                "at": u.get("created_at"),
                "meta": {
                    "email": u.get("email"),
                    "company": u.get("company") or "",
                    "plan_state": u.get("plan_state"),
                    "trial_ends_at": u.get("trial_ends_at"),
                    "paid_until": u.get("paid_until"),
                },
            }
        )
        ends = u.get("trial_ends_at")
        if u.get("plan_state") == "trial" and isinstance(ends, int):
            if ends < now:
                kind = "trial_expired"
            elif ends - now <= 3 * 24 * 60 * 60:
                kind = "trial_expiring"
            else:
                continue
            obs.append(
                {
                    "key": f"d1-{kind}:{u['id']}:{ends}",
                    "source": "d1",
                    "kind": kind,
                    "ref": u["id"],
                    "author": u.get("email"),
                    "text": f"Trial {'expired' if kind == 'trial_expired' else 'expiring'}: {u.get('email')}, trial_ends_at={ends}",
                    "at": ends,
                    "meta": {"email": u.get("email"), "company": u.get("company") or "", "trial_ends_at": ends},
                }
            )
    for p in claims:
        obs.append(
            {
                "key": f"d1-claim:{p['id']}",
                "source": "d1",
                "kind": "payment_claim",
                "ref": p["id"],
                "author": p.get("account_email"),
                "text": (
                    f"Payment claim: {p.get('account_email')} says they paid "
                    f"${p.get('amount')} {p.get('currency')} via PayPal ({p.get('paypal_email') or 'no PayPal email given'}). "
                    "A claim is NOT proof of payment."
                ),
                "at": p.get("created_at"),
                "meta": {
                    "email": p.get("account_email"),
                    "amount": p.get("amount"),
                    "currency": p.get("currency"),
                    "paypal_email": p.get("paypal_email") or "",
                },
            }
        )
    return obs


# ---------------------------------------------------------------------------
# Live adapters (thin shells over the parsers)
# ---------------------------------------------------------------------------

class FacebookAdapter:
    """Page post comments + comments on Kevin's posts in the roofing groups."""

    def __init__(self, runner: Runner = subprocess_runner):
        self.runner = runner

    def page_posts(self) -> list[dict]:
        raw = self.runner([FB_CLI, "pages", "posts", "list", "--page-id", squaresup.PAGE_ID, "--limit", "10"])
        return parse_page_posts(raw)

    def comments(self, post_id: str) -> list[dict]:
        raw = self.runner([FB_CLI, "post", "comments", "read", "--post-id", post_id, "--limit", "20"])
        return raw

    def collect(self) -> list[dict]:
        obs: list[dict] = []
        for post in self.page_posts():
            raw = self.comments(post["post_id"])
            obs.extend(parse_comments(raw, source="facebook_page", post_id=post["post_id"]))
        for group in squaresup.GROUPS:
            for post_id in group["kevin_post_ids"]:
                raw = self.comments(post_id)
                parsed = parse_comments(raw, source="facebook_group", post_id=post_id)
                for c in parsed:
                    c["meta"] = {"group": group["name"]}
                obs.extend(parsed)
        return obs


class D1Adapter:
    """SquaresUp signups, trials, and payment claims from D1 (read-only SQL)."""

    def __init__(self, runner: Runner = subprocess_runner):
        self.runner = runner
        self.base = (
            f"/accounts/{squaresup.CF_ACCOUNT_ID}/d1/database/{squaresup.D1_DATABASE_ID}/query"
        )
        self.script = str(Path(squaresup.CF_API_SCRIPT).expanduser())

    def query(self, sql: str) -> list[dict]:
        body = json.dumps({"sql": sql, "params": []})
        raw = self.runner([sys.executable, self.script, "post", self.base, body])
        if raw.get("success") is False:
            raise AdapterError(f"D1 query failed: {raw.get('errors')}")
        return parse_d1_rows(raw)

    def users(self) -> list[dict]:
        return self.query(
            "SELECT id, email, company, plan_state, trial_ends_at, paid_until, created_at "
            "FROM users ORDER BY created_at DESC LIMIT 200"
        )

    def payment_claims(self) -> list[dict]:
        return self.query(
            "SELECT p.id, p.status, p.amount, p.currency, p.paypal_email, p.created_at, "
            "u.email AS account_email FROM payments p JOIN users u ON u.id = p.user_id "
            "WHERE p.status = 'claimed' ORDER BY p.created_at DESC LIMIT 50"
        )

    def collect(self, now: int) -> list[dict]:
        return observations_from_d1(self.users(), self.payment_claims(), now)


class GmailAdapter:
    """Support mail sent to hello@squaresup.ca (lands in Kevin's Gmail)."""

    def __init__(self, runner: Runner = subprocess_runner):
        self.runner = runner

    def collect(self) -> list[dict]:
        raw = self.runner(
            [
                GMAIL_CLI, "gmail", "+triage",
                "--account", squaresup.GMAIL_ACCOUNT_ID,
                "--query", squaresup.GMAIL_SUPPORT_QUERY,
                "--max", "20", "--format", "json",
            ]
        )
        return parse_gmail_triage(raw)


def collect_all(fb: FacebookAdapter, d1: D1Adapter, gmail: GmailAdapter, now: int) -> tuple[list[dict], list[str]]:
    """Collect from every source; a failed source is reported, not fatal."""
    observations: list[dict] = []
    errors: list[str] = []
    for name, fn in (
        ("facebook", fb.collect),
        ("d1", lambda: d1.collect(now)),
        ("gmail", gmail.collect),
    ):
        try:
            observations.extend(fn())
        except AdapterError as exc:
            errors.append(f"{name}: {exc}")
    return observations, errors
