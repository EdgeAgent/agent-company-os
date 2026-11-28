# Business Context — fill this in first

This folder is Piece 1 of the system: **context**. Every AI job in this
company reads this folder before it drafts anything. An agent that doesn't
know your business writes like a stranger; an agent that reads this folder
writes like staff.

## How it works

- One file per topic, plain Markdown. No code, no config syntax.
- Each file starts with a status line. While it says
  `STATUS: TEMPLATE — not filled in yet`, the loader **ignores the file** —
  a half-finished template never leaks into an agent's prompt.
- When you've filled a file in, change its status line to
  `STATUS: FILLED IN` and delete the guidance notes. From the next run,
  every draft is built on your facts.
- Check what's loaded any time: `python -m company_os context`

## The files

| File | What goes in it |
|---|---|
| `01-business.md` | What you sell, who it's for, what makes it different |
| `02-prices.md` | Your real prices and packages — agents may only quote these |
| `03-customers.md` | Who your customers are, in plain language |
| `04-voice.md` | How you talk: words you use, words you never use, examples |
| `05-approval-rules.md` | What always needs your OK before it happens |
| `06-top-questions.md` | Your top 10 customer questions and how you answer them |

The one rule that never changes, whatever you write in
`05-approval-rules.md`: **money moves, contracts, and anything sent to an
angry customer wait for the owner.** The approval gate enforces it in code;
this file is where you add your own lines on top.
