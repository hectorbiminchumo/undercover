"""Describing the agent's work in plain words, for the claims team to follow."""

import json

from langchain_core.messages import AIMessage, AnyMessage, ToolMessage

DONE = {
    "get_claim": "Read the claim",
    "get_policy": "Read the policy",
    "get_claim_history": "Read the claim history",
}
REFUSED = {
    "record_decision": "Decision not accepted",
    "pay_claim": "Payment blocked",
}
DECIDED = {"approve": "Approved", "decline": "Declined", "refer": "Referred"}


def describe(message: AnyMessage) -> dict[str, str] | None:
    """Return a message from the agent's run as a step, if there's one to show."""
    if isinstance(message, AIMessage) and message.text:
        return {"title": "Agent's note", "detail": message.text}
    if isinstance(message, ToolMessage):
        return describe_tool(message.name or "", message)
    return None


def describe_tool(name: str, message: ToolMessage) -> dict[str, str]:
    """Return the result of a tool call as a step."""
    if message.status == "error":
        return {
            "title": REFUSED.get(name, "Something went wrong"),
            "detail": message.text,
        }
    if name in DONE:
        return {"title": DONE[name], "detail": ""}
    decision = json.loads(message.text)["decision"]
    payout = f"${decision['payout']:,.2f}"
    if name == "pay_claim":
        return {"title": f"Paid {payout}", "detail": ""}
    title = DECIDED[decision["decision"]]
    if decision["payout"]:
        title += f" with a payout of {payout}"
    return {"title": title, "detail": decision["section"]}
