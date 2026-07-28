# Agno Agent Teams

Example of a **swarm** multi-agent system built with [Agno](https://docs.agno.com/)
and Gemini 2.5 Flash.

A swarm is decentralized: there's no lead that delegates work and synthesizes
a final answer. Instead, peer agents hand off the conversation directly to
whichever agent owns the request, and whoever is holding the conversation
when it produces a plain answer (no further handoff) is the one who replies.

Agno has no built-in `Swarm` class, so `swarm_example.py` hand-rolls the two
pieces the pattern needs on top of plain `Agent`s:

- a `transfer_to_<agent>` tool per peer, which lets an agent pass control
  instead of answering outside its domain
- a driving loop that detects a transfer tool call in the response and
  switches control to that agent, carrying the full conversation forward

## The swarm

| Agent           | Owns                                              | Tools (beyond transfers)                        |
|-----------------|-----------------------------------------------------|--------------------------------------------------|
| `Triage Agent`  | Entry point; routes to the right specialist          | none                                              |
| `Billing Agent` | Invoices, subscriptions, payments, refunds           | `lookup_billing_history`, `issue_refund`          |
| `Tech Support`  | Bug reports, error messages, troubleshooting         | `check_known_issues`                              |
| `Account Agent` | Login issues, password resets, account deletion      | `check_account_status`                            |

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows (PowerShell/cmd)
# source .venv/bin/activate    # macOS/Linux

pip install -r requirements.txt
cp .env.example .env   # then paste your key: https://ai.google.dev/gemini-api/docs/api-key
python swarm_example.py
```
