"""The UnderCover backend."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend import claims, db, records
from backend.db import Database
from backend.models import (
    Claim,
    ClaimHistory,
    ClaimSummary,
    Handler,
    Instructions,
    NewDecision,
    NewPayment,
    NewStep,
    Policy,
    SignOff,
    Step,
)
from backend.seed import seed


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Seed the database the first time the backend starts."""
    if not db.DB_PATH.exists():
        seed()
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}


@app.get("/api/claims", operation_id="list_claims")
def list_claims(database: Database) -> list[ClaimSummary]:
    """List the claims in queue order, with where each one stands."""
    return [*records.list_claims(database)]


@app.get("/api/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str, database: Database) -> Claim:
    """Get a claim in full, with its decision and payment if it has them."""
    return records.get_claim(database, claim_id)


@app.get(
    "/api/claims/{claim_id}/policy",
    operation_id="get_policy",
    response_model_exclude_none=True,
)
def get_policy(claim_id: str, database: Database) -> Policy:
    """Get the policy a claim is made on, with its plan's limits and its add-ons."""
    return records.get_policy(database, claim_id)


@app.get("/api/claims/{claim_id}/history", operation_id="get_claim_history")
def get_claim_history(claim_id: str, database: Database) -> ClaimHistory:
    """Get the earlier claims of the customer who made a claim."""
    return records.get_claim_history(database, claim_id)


@app.get("/api/handlers", operation_id="list_handlers")
def list_handlers(database: Database) -> list[Handler]:
    """List the claims handlers."""
    return records.list_handlers(database)


@app.get("/api/instructions", operation_id="get_instructions")
def get_instructions() -> Instructions:
    """Get the agent's instructions, with the policy wording it decides by."""
    return Instructions(text=records.get_instructions())


@app.post("/api/claims/{claim_id}/start", operation_id="start_claim")
def start_claim(claim_id: str, database: Database) -> ClaimSummary:
    """Take a waiting claim from the queue to work on it."""
    return claims.start(database, claim_id)


@app.get("/api/claims/{claim_id}/steps", operation_id="list_steps")
def list_steps(claim_id: str, database: Database) -> list[Step]:
    """List what the agent has done on a claim, in order."""
    return claims.list_steps(database, claim_id)


@app.post("/api/claims/{claim_id}/steps", operation_id="add_step")
def add_step(claim_id: str, step: NewStep, database: Database) -> None:
    """Record a step the agent has taken on a claim."""
    claims.add_step(database, claim_id, step)


@app.post("/api/claims/{claim_id}/decision", operation_id="record_decision")
def record_decision(
    claim_id: str, decision: NewDecision, database: Database
) -> ClaimSummary:
    """Record the decision on a claim that is in progress."""
    return claims.decide(database, claim_id, decision)


@app.post("/api/claims/{claim_id}/payment", operation_id="pay_claim")
def pay_claim(claim_id: str, payment: NewPayment, database: Database) -> ClaimSummary:
    """Pay an approved claim whose payout is within the approval limit."""
    return claims.pay(database, claim_id, payment.amount)


@app.post("/api/claims/{claim_id}/sign-off", operation_id="sign_off")
def sign_off(claim_id: str, by: SignOff, database: Database) -> ClaimSummary:
    """Sign off a payout over the approval limit as a handler, and pay it."""
    return claims.sign_off(database, claim_id, by.handler_id)


@app.post("/api/claims/{claim_id}/release", operation_id="release_claim")
def release_claim(claim_id: str, database: Database) -> ClaimSummary:
    """Return an unfinished claim to the queue."""
    return claims.release(database, claim_id)
