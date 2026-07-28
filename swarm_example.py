"""
Agno equivalent of a "swarm" multi-agent system: decentralized peer agents
that hand off control to one another directly, with no fixed lead
synthesizing a final answer.

Contrast with the other patterns in this repo:
  - subagents (develop/subagents branch): a lead delegates one focused
    sub-task at a time and always reports back through itself.
  - agent teams (develop/agent-teams branch): a lead runs a shared,
    dependency-aware task list but still owns the final summary.
A swarm has no such center. Whichever agent is holding the conversation
when it answers without handing off further is the one that replies to
the user -- the "lead" role rotates with the conversation itself.

Agno has no built-in Swarm class (unlike Team's coordinate/route/broadcast/
tasks modes), so this hands-rolls the two pieces the pattern needs:
  - a transfer_to_<agent> tool per peer, which each agent can call to pass
    control instead of answering outside its domain
  - a small driving loop that detects a transfer tool call in the agent's
    response, and switches control to that agent, carrying the full
    conversation along so context isn't lost across the handoff

Each specialist also gets real (mocked) backend tools -- without something
to look up, a "support" agent has nothing to do but say it can't help.

Requires: GOOGLE_API_KEY in a .env file (Google AI Studio key for Gemini).
Install:  pip install -r requirements.txt
Run:      python swarm_example.py
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from agno.agent import Agent
from agno.models.google import Gemini
from agno.models.message import Message

REPO_ROOT = Path(__file__).parent

load_dotenv(REPO_ROOT / ".env")

if not os.environ.get("GOOGLE_API_KEY"):
    sys.exit("Set GOOGLE_API_KEY in a .env file before running this example.")

MODEL_ID = "gemini-2.5-flash"
MAX_HANDOFFS = 6

# --- Mock backend: the data the domain agents can actually look up ---

CUSTOMERS = {
    "cust_123": {
        "name": "Jordan",
        "account_status": "active",
        "charges": [
            {"date": "2026-07-01", "amount": 29.00, "description": "Pro Plan - Monthly"},
            {"date": "2026-07-01", "amount": 29.00, "description": "Pro Plan - Monthly"},
        ],
        "refunds": [],
    }
}

KNOWN_ISSUES = {
    "blank invoice page": {
        "ticket": "ENG-4821",
        "summary": (
            "Known bug: the invoice page renders blank for accounts with a duplicate charge "
            "in the same billing cycle, due to a currency-formatting error. Fixed and deployed "
            "on 2026-07-27; affected users just need to hard-refresh (Ctrl+Shift+R) once."
        ),
    }
}


def lookup_billing_history(customer_id: str) -> str:
    """Look up a customer's recent charges by customer ID."""
    customer = CUSTOMERS.get(customer_id)
    if customer is None:
        return f"No customer found with ID {customer_id}."
    lines = [f"{c['date']}: ${c['amount']:.2f} - {c['description']}" for c in customer["charges"]]
    return "Charges:\n" + "\n".join(lines)


def issue_refund(customer_id: str, amount: float, reason: str) -> str:
    """Issue a refund to a customer for a given amount and reason."""
    customer = CUSTOMERS.get(customer_id)
    if customer is None:
        return f"No customer found with ID {customer_id}."
    customer["refunds"].append({"amount": amount, "reason": reason})
    return f"Refund of ${amount:.2f} issued to {customer_id}. Reason: {reason}"


def check_account_status(customer_id: str) -> str:
    """Look up a customer's account status by customer ID."""
    customer = CUSTOMERS.get(customer_id)
    if customer is None:
        return f"No customer found with ID {customer_id}."
    return f"Account {customer_id} ({customer['name']}) is {customer['account_status']}."


def check_known_issues(symptom: str) -> str:
    """Search known engineering issues for a matching symptom description."""
    symptom_lower = symptom.lower()
    for key, issue in KNOWN_ISSUES.items():
        if key in symptom_lower or symptom_lower in key:
            return f"[{issue['ticket']}] {issue['summary']}"
    return f"No known issue matches '{symptom}'. Escalate to engineering with a bug report."


AGENT_SPECS = {
    "triage": (
        "Triage Agent",
        "First point of contact for support requests. Identify which specialist owns the "
        "request and hand off to them immediately. Only answer directly for a generic "
        "greeting or a request that doesn't fit any specialist.",
        ["billing", "tech_support", "account"],
        [],
    ),
    "billing": (
        "Billing Agent",
        "Handles invoices, subscription plans, payments, and refunds.",
        ["triage", "tech_support", "account"],
        [lookup_billing_history, issue_refund],
    ),
    "tech_support": (
        "Tech Support Agent",
        "Handles bug reports, error messages, and troubleshooting.",
        ["triage", "billing", "account"],
        [check_known_issues],
    ),
    "account": (
        "Account Agent",
        "Handles login issues, password resets, and account deletion requests.",
        ["triage", "billing", "tech_support"],
        [check_account_status],
    ),
}


def make_transfer_tool(target_key: str, target_label: str):
    def transfer() -> str:
        return f"HANDOFF:{target_key}"

    transfer.__name__ = f"transfer_to_{target_key}"
    transfer.__doc__ = (
        f"Hand off the conversation to the {target_label} when the request is theirs to handle."
    )
    return transfer


AGENTS: dict[str, Agent] = {}
for key, (agent_name, role, peers, domain_tools) in AGENT_SPECS.items():
    transfer_tools = [make_transfer_tool(peer, AGENT_SPECS[peer][0]) for peer in peers]
    AGENTS[key] = Agent(
        name=agent_name,
        role=role,
        model=Gemini(id=MODEL_ID),
        tools=[*domain_tools, *transfer_tools],
        instructions=[
            "Resolve the part of the user's request that's in your domain -- use your tools "
            "to look things up rather than guessing or asking the user to contact support.",
            "If the request isn't in your domain, call the matching transfer_to_* tool "
            "immediately instead of apologizing on behalf of a domain you don't own.",
            "If the request has multiple parts and only one is yours, resolve your part "
            "first, then hand off the remaining part to the right specialist -- don't end "
            "the conversation with an unresolved part still on the table.",
            "Never call a transfer tool for your own domain, and never call more than "
            "one transfer tool per turn.",
        ],
    )


def run_swarm(user_message: str, start_key: str = "triage") -> str | None:
    history = [Message(role="user", content=user_message)]
    current_key = start_key
    replies: list[str] = []

    for _ in range(MAX_HANDOFFS):
        agent = AGENTS[current_key]
        print(f"\n--- {agent.name} ---")
        response = agent.run(input=history)
        if response.content:
            print(response.content)
            replies.append(response.content)

        transfer_target = None
        for tool_call in response.tools or []:
            if tool_call.tool_name and tool_call.tool_name.startswith("transfer_to_"):
                transfer_target = tool_call.tool_name.removeprefix("transfer_to_")
                break

        if transfer_target is None:
            return "\n\n".join(replies) if replies else None

        print(f"(handing off to {AGENTS[transfer_target].name})")
        history.append(Message(role="assistant", content=response.content or "", name=agent.name))
        history.append(
            Message(
                role="user",
                content=(
                    f"[System: {agent.name} transferred this conversation to "
                    f"{AGENTS[transfer_target].name}.]"
                ),
            )
        )
        current_key = transfer_target

    print("Max handoffs reached without a final answer.")
    return "\n\n".join(replies) if replies else None


if __name__ == "__main__":
    run_swarm(
        "Hi, I'm customer cust_123. Two separate problems: first, I was charged twice for "
        "my subscription this month and want a refund for the duplicate. Second, and "
        "unrelated, my account keeps showing as suspended when I try to log in -- can "
        "you check what's going on with that?"
    )
