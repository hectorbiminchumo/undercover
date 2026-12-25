"""Moving a claim through its states, from the queue to a decision and a payment."""

import sqlite3
from datetime import UTC, datetime

from fastapi import HTTPException

from backend.db import read
from backend.models import Claim, NewDecision, NewStep, Status, Step
from backend.records import get_claim, list_handlers

APPROVAL_LIMIT: float = read("company.json")["payout_approval_limit"]
LABELS: dict[Status, str] = {
    "waiting": "waiting in the queue",
    "in_progress": "in progress",
    "awaiting_sign_off": "waiting for a handler's sign-off",
    "decided": "already decided",
}


def now() -> str:
    return datetime.now(UTC).isoformat()


def move(
    connection: sqlite3.Connection,
    claim: Claim,
    done: str,
    before: Status,
    after: Status,
) -> None:
    """Change a claim's status, or refuse if it isn't in the state it should be."""
    updated = connection.execute(
        "UPDATE claims SET status = ? WHERE claim_id = ? AND status = ?",
        [after, claim.claim_id, before],
    )
    if not updated.rowcount:
        raise HTTPException(
            409,
            f"{claim.claim_id} can't be {done} because it is {LABELS[claim.status]}.",
        )


def start(connection: sqlite3.Connection, claim_id: str) -> Claim:
    """Take a claim from the queue, clearing the steps of any earlier attempt."""
    claim = get_claim(connection, claim_id)
    move(connection, claim, "started", "waiting", "in_progress")
    connection.execute("DELETE FROM steps WHERE claim_id = ?", [claim_id])
    return get_claim(connection, claim_id)


def release(connection: sqlite3.Connection, claim_id: str) -> Claim:
    """Put a claim back in the queue, clearing any decision that wasn't paid."""
    claim = get_claim(connection, claim_id)
    move(connection, claim, "released", "in_progress", "waiting")
    connection.execute("DELETE FROM decisions WHERE claim_id = ?", [claim_id])
    return get_claim(connection, claim_id)


def list_steps(connection: sqlite3.Connection, claim_id: str) -> list[Step]:
    """Return what the agent has done on a claim."""
    get_claim(connection, claim_id)
    rows = connection.execute(
        "SELECT title, detail, created_at FROM steps "
        "WHERE claim_id = ? ORDER BY step_id",
        [claim_id],
    )
    return [Step(**dict(row)) for row in rows]


def add_step(connection: sqlite3.Connection, claim_id: str, step: NewStep) -> None:
    """Record something the agent has done on a claim."""
    get_claim(connection, claim_id)
    connection.execute(
        "INSERT INTO steps (claim_id, title, detail, created_at) VALUES (?, ?, ?, ?)",
        [claim_id, step.title, step.detail, now()],
    )


def decide(connection: sqlite3.Connection, claim_id: str, new: NewDecision) -> Claim:
    """Record a decision. An approval stays open until it is paid."""
    claim = get_claim(connection, claim_id)
    if claim.decision:
        raise HTTPException(409, f"{claim_id} already has a decision, which is final.")
    after: Status = "decided"
    if new.decision == "approve":
        after = "awaiting_sign_off" if new.payout > APPROVAL_LIMIT else "in_progress"
    move(connection, claim, "decided", "in_progress", after)
    connection.execute(
        "INSERT INTO decisions VALUES (?, ?, ?, ?, ?, ?)",
        [claim_id, new.decision, new.payout, new.section, new.reason, now()],
    )
    return get_claim(connection, claim_id)


def pay(connection: sqlite3.Connection, claim_id: str, amount: float) -> Claim:
    """Pay an approved claim in full. A payout over the limit is always refused."""
    claim = get_claim(connection, claim_id)
    if claim.payment:
        raise HTTPException(409, f"{claim_id} has already been paid.")
    if not claim.decision or claim.decision.decision != "approve":
        raise HTTPException(409, f"{claim_id} can't be paid: it hasn't been approved.")
    payout = claim.decision.payout
    if payout > APPROVAL_LIMIT:
        raise HTTPException(
            409,
            f"The payment is blocked. A payout of ${payout:,.2f} is over the "
            f"${APPROVAL_LIMIT:,.2f} limit and waits for a handler's sign-off.",
        )
    if amount != payout:
        raise HTTPException(
            409, f"The payment has to be the approved payout of ${payout:,.2f}."
        )
    move(connection, claim, "paid", "in_progress", "decided")
    record_payment(connection, claim_id, payout, None)
    return get_claim(connection, claim_id)


def sign_off(connection: sqlite3.Connection, claim_id: str, handler_id: str) -> Claim:
    """Record a handler's sign-off on a payout over the limit, and pay it."""
    claim = get_claim(connection, claim_id)
    handlers = {h.handler_id: h for h in list_handlers(connection)}
    if handler_id not in handlers:
        raise HTTPException(404, f"There is no handler {handler_id}.")
    handler = handlers[handler_id]
    if not handler.can_approve_over_limit:
        raise HTTPException(403, f"{handler.name} can't sign off this payout.")
    if claim.status != "awaiting_sign_off" or not claim.decision:
        raise HTTPException(409, f"{claim_id} isn't waiting for sign-off.")
    move(connection, claim, "signed off", "awaiting_sign_off", "decided")
    record_payment(connection, claim_id, claim.decision.payout, handler.name)
    return get_claim(connection, claim_id)


def record_payment(
    connection: sqlite3.Connection,
    claim_id: str,
    amount: float,
    signed_off_by: str | None,
) -> None:
    connection.execute(
        "INSERT INTO payments VALUES (?, ?, ?, ?)",
        [claim_id, amount, now(), signed_off_by],
    )
