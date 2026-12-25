"""The UnderCover backend."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend import db, records
from backend.db import Database
from backend.models import Claim, ClaimHistory, ClaimSummary, Handler, Policy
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
