"""The UnderCover Agent."""

import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from agent.backend import request
from agent.steps import describe
from agent.tools import TOOLS, ClaimContext

load_dotenv(override=True)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"
# A claim takes about 12 steps. This stops a confused model from running up a bill.
STEP_LIMIT = 40


class UnfinishedError(Exception):
    """The agent stopped before the claim was decided, and paid if it had to be."""


def model() -> ChatOpenAI:
    """Return the model named in MODEL_NAME, or GPT-6 Luna by default."""
    name = os.getenv("MODEL_NAME")
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=OPENROUTER_BASE_URL,
        api_key=SecretStr(os.environ["OPENROUTER_API_KEY"]),
        reasoning_effort=None if name else "low",
    )


def work(claim_id: str, thread_id: str, llm: BaseChatModel) -> str:
    """Run the agent on a claim, recording each step, and return its final reply."""
    agent = create_agent(
        llm,
        tools=TOOLS,
        system_prompt=request("GET", "/api/instructions")["text"],
        context_schema=ClaimContext,
    )
    updates = agent.stream(
        {"messages": [{"role": "user", "content": f"Decide claim {claim_id}."}]},
        config={
            "configurable": {"thread_id": thread_id},
            "recursion_limit": STEP_LIMIT,
        },
        context=ClaimContext(claim_id),
        stream_mode="updates",
    )
    reply = ""
    for update in updates:
        for node in update.values():
            for message in node["messages"]:
                reply = message.text
                if step := describe(message):
                    request("POST", f"/api/claims/{claim_id}/steps", step)
    return reply


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Take a claim from the queue, decide it and return the agent's final reply.

    A claim that isn't finished goes back to the queue, whatever stopped it.
    """
    llm = llm or model()
    path = f"/api/claims/{claim_id}"
    request("POST", f"{path}/start")
    try:
        reply = work(claim_id, thread_id, llm)
    finally:
        unfinished = request("GET", path)["status"] == "in_progress"
        if unfinished:
            request("POST", f"{path}/release")
    if unfinished:
        raise UnfinishedError(f"The agent stopped before it finished {claim_id}.")
    return reply
