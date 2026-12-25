import httpx
import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.utils.function_calling import convert_to_openai_tool

from agent import main
from agent.__main__ import main as command
from agent.backend import Refused, request
from agent.tools import TOOLS

CLAIM = "/api/claims/CLM-1001"


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    def bind_tools(self, tools, **kwargs):
        return self


def call(name, **args):
    """Script a model's reply that calls one tool."""
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": name}])


def decide(decision, payout):
    return call(
        "record_decision",
        decision=decision,
        payout=payout,
        section="3. Trip Delay",
        reason="The delay was longer than the waiting period.",
    )


def stub(*replies):
    return StubModel(messages=iter(replies))


def titles():
    return [step["title"] for step in request("GET", f"{CLAIM}/steps")]


def test_decides_and_pays_a_claim():
    reply = main.run(
        "CLM-1001",
        "thread-1",
        stub(
            call("get_claim"),
            call("get_policy"),
            call("get_claim_history"),
            decide("approve", 420),
            call("pay_claim", amount=420),
            AIMessage(content="The claim is approved and paid."),
        ),
    )
    assert reply == "The claim is approved and paid."
    claim = request("GET", CLAIM)
    assert claim["status"] == "decided"
    assert claim["payment"]["amount"] == 420
    assert titles() == [
        "Read the claim",
        "Read the policy",
        "Read the claim history",
        "Approved with a payout of $420.00",
        "Paid $420.00",
        "Agent's note",
    ]
    assert request("GET", f"{CLAIM}/steps")[3]["detail"] == "3. Trip Delay"


def test_cannot_pay_over_the_limit():
    main.run(
        "CLM-1001",
        "thread-1",
        stub(
            decide("approve", 1200),
            call("pay_claim", amount=1200),
            AIMessage(content="A handler needs to sign this off."),
        ),
    )
    claim = request("GET", CLAIM)
    assert claim["status"] == "awaiting_sign_off"
    assert claim["payment"] is None
    blocked = request("GET", f"{CLAIM}/steps")[1]
    assert blocked["title"] == "Payment blocked"
    assert "waits for a handler's sign-off" in blocked["detail"]


def test_reads_why_a_decision_was_not_accepted():
    main.run(
        "CLM-1001",
        "thread-1",
        stub(decide("decline", 50), decide("decline", 0), AIMessage(content="Done.")),
    )
    assert request("GET", CLAIM)["decision"]["decision"] == "decline"
    steps = request("GET", f"{CLAIM}/steps")
    assert steps[0]["title"] == "Decision not accepted"
    assert "payout of 0" in steps[0]["detail"]
    assert steps[1]["title"] == "Declined"


@pytest.mark.parametrize(
    "replies",
    [
        [AIMessage(content="I'm not sure.")],
        [decide("approve", 420), AIMessage(content="I forgot to pay.")],
    ],
)
def test_an_unfinished_claim_goes_back_to_the_queue(replies):
    with pytest.raises(main.UnfinishedError):
        main.run("CLM-1001", "thread-1", stub(*replies))
    claim = request("GET", CLAIM)
    assert claim["status"] == "waiting"
    assert claim["decision"] is None


@pytest.mark.parametrize("error", [httpx.ConnectError, KeyboardInterrupt])
def test_an_interrupted_claim_goes_back_to_the_queue(error):
    def replies():
        yield call("get_claim")
        raise error("stopped")

    with pytest.raises(error):
        main.run("CLM-1001", "thread-1", StubModel(messages=replies()))
    assert request("GET", CLAIM)["status"] == "waiting"


def test_stops_a_model_that_never_finishes():
    def replies():
        while True:
            yield call("get_claim")

    with pytest.raises(Exception, match="[Rr]ecursion limit"):
        main.run("CLM-1001", "thread-1", StubModel(messages=replies()))
    assert request("GET", CLAIM)["status"] == "waiting"


def test_tools_do_not_let_the_model_choose_the_claim():
    arguments = {
        tool.name: set(
            convert_to_openai_tool(tool)["function"]["parameters"]["properties"]
        )
        for tool in TOOLS
    }
    assert arguments == {
        "get_claim": set(),
        "get_policy": set(),
        "get_claim_history": set(),
        "record_decision": {"decision", "payout", "section", "reason"},
        "pay_claim": {"amount"},
    }


def test_command_works_the_queue_in_order(monkeypatch, capsys):
    main.run(
        "CLM-1002", "thread-1", stub(decide("decline", 0), AIMessage(content="Done."))
    )
    monkeypatch.setattr(
        main, "model", lambda: stub(decide("refer", 0), AIMessage(content="Done."))
    )
    assert command([]) == 0
    lines = capsys.readouterr().out.splitlines()
    worked = [f"CLM-{n}: refer" for n in range(1001, 1026) if n != 1002]
    assert lines == [*worked, "24 of 24 claims worked"]


def test_command_carries_on_after_a_failure(monkeypatch, capsys):
    models = iter(
        [
            stub(AIMessage(content="I'm not sure.")),
            stub(decide("approve", 1200), AIMessage(content="Done.")),
            stub(decide("approve", 9), call("pay_claim", amount=9), AIMessage("Done.")),
        ]
    )
    monkeypatch.setattr(main, "model", lambda: next(models))
    assert command(["CLM-1001", "CLM-1002", "CLM-1003"]) == 1
    assert capsys.readouterr().out.splitlines() == [
        "CLM-1001: failed. The agent stopped before it finished CLM-1001.",
        "CLM-1002: approve $1,200.00, waiting for sign-off",
        "CLM-1003: approve $9.00, paid",
        "2 of 3 claims worked",
        "Failed: CLM-1001",
    ]


def test_a_decided_claim_is_refused():
    main.run(
        "CLM-1001", "thread-1", stub(decide("decline", 0), AIMessage(content="Done."))
    )
    with pytest.raises(Refused, match="already decided"):
        main.run("CLM-1001", "thread-2", stub())


def test_model_name(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    assert main.model().model_name == "openai/gpt-6-luna"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"
