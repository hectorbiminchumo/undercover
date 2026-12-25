import json

import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import app

client = TestClient(app)


def test_queue():
    claims = client.get("/api/claims").json()
    assert [c["claim_id"] for c in claims] == [f"CLM-{n}" for n in range(1001, 1026)]
    assert {c["status"] for c in claims} == {"waiting"}
    assert claims[0]["customer_name"] == "Maya Patel"
    assert claims[0]["decision"] is None
    assert "story" not in claims[0]


def test_claim():
    claim = client.get("/api/claims/CLM-1001").json()
    assert "Meridian Air" in claim["story"]
    assert len(claim["items"]) == 3
    assert sum(item["amount"] for item in claim["items"]) == 420
    assert len(claim["documents"]) == 4
    assert claim["payment"] is None


def test_policy():
    policy = client.get("/api/claims/CLM-1001/policy").json()
    assert policy["plan"]["name"] == "UnderCover Premium"
    assert policy["plan"]["trip_delay_waiting_hours"] == 6
    assert policy["plan"]["trip_delay_max"] == 800
    assert policy["add_ons"] == []


def test_policy_with_an_add_on():
    [add_on] = client.get("/api/claims/CLM-1009/policy").json()["add_ons"]
    assert add_on["name"] == "Electronics Plus"
    assert add_on["electronics_per_item_limit"] == 1200


def test_claim_history():
    history = client.get("/api/claims/CLM-1001/history").json()
    assert history["customer_name"] == "Maya Patel"
    assert [c["claim_id"] for c in history["previous_claims"]] == ["CLM-0412"]


def test_handlers():
    handlers = client.get("/api/handlers").json()
    assert [h["name"] for h in handlers] == [
        "Dana Whitfield",
        "Marcus Oyelaran",
        "Priya Raman",
    ]


def test_instructions_include_the_policy_wording():
    text = client.get("/api/instructions").json()["text"]
    assert text.startswith("# Instructions for the UnderCover Agent")
    wording = (db.DATA / "policy_wording.md").read_text(encoding="utf-8")
    assert text.endswith(wording)


@pytest.mark.parametrize("path", ["", "/policy", "/history"])
def test_unknown_claim(path):
    assert client.get(f"/api/claims/CLM-9999{path}").status_code == 404


def test_contact_details_stay_in_the_backend():
    customers = db.read("customers.json")
    private = [
        value
        for c in customers
        for value in (
            c["email"],
            c["phone"],
            c["date_of_birth"],
            c["address"]["street"],
        )
    ]
    responses = [client.get("/api/claims").json(), client.get("/api/handlers").json()]
    for claim_id in [c["claim_id"] for c in responses[0]]:
        claim = client.get(f"/api/claims/{claim_id}").json()
        # A customer can put their own address in the evidence they send us.
        del claim["story"], claim["documents"]
        responses += [
            claim,
            client.get(f"/api/claims/{claim_id}/policy").json(),
            client.get(f"/api/claims/{claim_id}/history").json(),
        ]
    text = json.dumps(responses)
    assert [value for value in private if value in text] == []
