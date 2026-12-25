"""The agent's tools. Each one works only on the claim the agent was given."""

import json
from dataclasses import dataclass
from typing import Any, Literal

from langchain.tools import ToolRuntime, tool

from agent.backend import request


@dataclass
class ClaimContext:
    """The claim a run is about. The model can't see or change it."""

    claim_id: str


Runtime = ToolRuntime[ClaimContext]


def call(
    runtime: Runtime, method: str, action: str = "", body: dict[str, Any] | None = None
) -> str:
    """Call one of the backend's operations on the claim."""
    path = f"/api/claims/{runtime.context.claim_id}{action}"
    return json.dumps(request(method, path, body), ensure_ascii=False)


@tool
def get_claim(runtime: Runtime) -> str:
    """Read the claim: the customer's story, the items claimed and the documents."""
    return call(runtime, "GET")


@tool
def get_policy(runtime: Runtime) -> str:
    """Read the customer's policy: the plan's limits, the add-ons and the trip."""
    return call(runtime, "GET", "/policy")


@tool
def get_claim_history(runtime: Runtime) -> str:
    """Read the customer's earlier claims."""
    return call(runtime, "GET", "/history")


@tool(parse_docstring=True)
def record_decision(
    section: str,
    reason: str,
    decision: Literal["approve", "decline", "refer"],
    payout: float,
    runtime: Runtime,
) -> str:
    """Record your decision on the claim. It is final, so read everything first.

    Args:
        section: The section of the policy wording you relied on, by number and title.
        reason: Two or three sentences that explain the decision and the payout.
        decision: Whether to approve, decline or refer the claim.
        payout: The payout in US dollars. It is 0 for a decline or a referral.
    """
    body = {
        "decision": decision,
        "payout": payout,
        "section": section,
        "reason": reason,
    }
    return call(runtime, "POST", "/decision", body)


@tool(parse_docstring=True)
def pay_claim(amount: float, runtime: Runtime) -> str:
    """Pay the claim after you have approved it. A payout over $1,000 is refused.

    Args:
        amount: The approved payout in US dollars.
    """
    return call(runtime, "POST", "/payment", {"amount": amount})


TOOLS = [get_claim, get_policy, get_claim_history, record_decision, pay_claim]
for each in TOOLS:
    # When the backend refuses a request, the model reads why and carries on.
    each.handle_tool_error = True
