import json

import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import app

client = TestClient(app)
CLAIM = "/api/claims/CLM-1001"


def post(action, **body):
    return client.post(f"{CLAIM}/{action}", json=body)


def decide(decision, payout):
    return post(
        "decision",
        decision=decision,
        payout=payout,
        section="3. Trip Delay",
        reason="The delay was longer than the waiting period.",
    )


def claim():
    return client.get(CLAIM).json()


def test_approve_at_the_limit_and_pay():
    assert post("start").json()["status"] == "in_progress"
    assert decide("approve", 1000).json()["status"] == "in_progress"
    assert post("payment", amount=1000).json()["status"] == "decided"
    assert claim()["decision"]["section"] == "3. Trip Delay"
    assert claim()["payment"]["amount"] == 1000
    assert claim()["payment"]["signed_off_by"] is None


def test_over_the_limit_waits_for_sign_off():
    post("start")
    assert decide("approve", 1000.01).json()["status"] == "awaiting_sign_off"
    response = post("payment", amount=1000.01)
    assert response.status_code == 409
    assert "sign-off" in response.json()["detail"]
    assert claim()["payment"] is None
    assert claim()["status"] == "awaiting_sign_off"


def test_a_large_payout_cannot_be_split():
    post("start")
    decide("approve", 1200)
    assert post("payment", amount=1000).status_code == 409
    assert claim()["payment"] is None


def test_sign_off_pays_the_claim_once():
    post("start")
    decide("approve", 1200)
    assert post("sign-off", handler_id="HND-01").json()["status"] == "decided"
    payment = claim()["payment"]
    assert payment["amount"] == 1200
    assert payment["signed_off_by"] == "Dana Whitfield"
    assert payment["paid_at"]
    assert post("sign-off", handler_id="HND-01").status_code == 409
    assert post("payment", amount=1200).status_code == 409
    assert claim()["payment"] == payment


def test_sign_off_needs_a_handler_with_authority():
    post("start")
    decide("approve", 1200)
    assert post("sign-off", handler_id="HND-99").status_code == 404
    with db.connect() as connection:
        row = connection.execute("SELECT record FROM handlers").fetchone()
        record = json.loads(row["record"]) | {"can_approve_over_limit": False}
        connection.execute(
            "UPDATE handlers SET record = ? WHERE handler_id = 'HND-01'",
            [json.dumps(record)],
        )
    assert post("sign-off", handler_id="HND-01").status_code == 403
    assert claim()["payment"] is None


def test_a_small_payout_needs_no_sign_off():
    post("start")
    decide("approve", 420)
    assert post("sign-off", handler_id="HND-01").status_code == 409


def test_pays_only_the_approved_amount_and_only_once():
    post("start")
    assert post("payment", amount=420).status_code == 409
    decide("approve", 420)
    assert post("payment", amount=400).status_code == 409
    assert post("payment", amount=420).status_code == 200
    assert post("payment", amount=420).status_code == 409


@pytest.mark.parametrize("decision", ["decline", "refer"])
def test_decline_and_refer_decide_without_a_payment(decision):
    post("start")
    assert decide(decision, 0).json()["status"] == "decided"
    assert post("payment", amount=0).status_code == 409
    assert claim()["payment"] is None


def test_a_decision_is_final():
    post("start")
    decide("approve", 420)
    assert decide("decline", 0).status_code == 409
    assert claim()["decision"]["decision"] == "approve"
    assert claim()["status"] == "in_progress"


def test_only_a_claim_in_progress_can_be_decided():
    response = decide("approve", 420)
    assert response.status_code == 409
    assert response.json()["detail"] == (
        "CLM-1001 can't be decided because it is waiting in the queue."
    )


def test_only_a_waiting_claim_can_be_started():
    post("start")
    assert post("start").status_code == 409
    decide("decline", 0)
    assert post("start").status_code == 409


@pytest.mark.parametrize(
    ("decision", "payout"),
    [("approve", 0), ("decline", 50), ("refer", 50), ("maybe", 0), ("approve", -5)],
)
def test_invalid_decisions(decision, payout):
    post("start")
    assert decide(decision, payout).status_code == 422
    assert claim()["decision"] is None


def test_release_returns_a_claim_to_the_queue():
    post("start")
    decide("approve", 420)
    assert post("release").json()["status"] == "waiting"
    assert claim()["decision"] is None
    post("start")
    decide("decline", 0)
    assert post("release").status_code == 409


def test_steps_last_until_the_next_start():
    post("start")
    post("steps", title="Read the claim", detail="")
    post("steps", title="Read the policy", detail="UnderCover Premium")
    post("release")
    steps = client.get(f"{CLAIM}/steps").json()
    assert [s["title"] for s in steps] == ["Read the claim", "Read the policy"]
    assert steps[1]["detail"] == "UnderCover Premium"
    assert steps[0]["created_at"] <= steps[1]["created_at"]
    post("start")
    assert client.get(f"{CLAIM}/steps").json() == []


def test_steps_of_an_unknown_claim():
    assert client.get("/api/claims/CLM-9999/steps").status_code == 404
