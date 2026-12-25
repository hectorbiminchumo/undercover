"""Reading the records."""

import json
import sqlite3
from pathlib import Path

from fastapi import HTTPException

from backend.db import DATA
from backend.models import (
    AddOn,
    Claim,
    ClaimHistory,
    Decision,
    Handler,
    Payment,
    Plan,
    Policy,
)

INSTRUCTIONS = Path(__file__).parent / "instructions.md"
CLAIMS = """
SELECT claims.record, claims.status, customers.record ->> 'name' AS customer_name,
    decision, payout, section, reason, decided_at, amount, paid_at, signed_off_by
FROM claims
JOIN customers USING (customer_id)
LEFT JOIN decisions USING (claim_id)
LEFT JOIN payments USING (claim_id)
"""


def to_claim(row: sqlite3.Row) -> Claim:
    """Build a claim from a row of the claims query."""
    fields = dict(row)
    record = json.loads(fields.pop("record"))
    return Claim(
        **record
        | {
            "status": fields["status"],
            "customer_name": fields["customer_name"],
            "decision": Decision(**fields) if fields["decision"] else None,
            "payment": Payment(**fields) if fields["paid_at"] else None,
        }
    )


def list_claims(connection: sqlite3.Connection) -> list[Claim]:
    """Return the claims in the order they joined the queue."""
    return [
        to_claim(row) for row in connection.execute(CLAIMS + "ORDER BY claims.rowid")
    ]


def get_claim(connection: sqlite3.Connection, claim_id: str) -> Claim:
    """Return one claim."""
    row = connection.execute(CLAIMS + "WHERE claim_id = ?", [claim_id]).fetchone()
    if not row:
        raise HTTPException(404, f"There is no claim {claim_id}.")
    return to_claim(row)


def get_policy(connection: sqlite3.Connection, claim_id: str) -> Policy:
    """Return the policy a claim is made on, with its plan and add-ons in full."""
    get_claim(connection, claim_id)
    row = connection.execute(
        "SELECT policies.record AS policy, plans.record AS plan FROM claims "
        "JOIN policies USING (policy_id) "
        "JOIN plans ON plans.plan = policies.record ->> 'plan' WHERE claim_id = ?",
        [claim_id],
    ).fetchone()
    policy = json.loads(row["policy"])
    add_ons = {
        add_on: json.loads(record)
        for add_on, record in connection.execute("SELECT add_on, record FROM add_ons")
    }
    return Policy(
        **policy
        | {
            "plan": Plan(**json.loads(row["plan"])),
            "add_ons": [AddOn(**add_ons[name]) for name in policy["add_ons"]],
        }
    )


def get_claim_history(connection: sqlite3.Connection, claim_id: str) -> ClaimHistory:
    """Return the earlier claims of the customer who made a claim."""
    claim = get_claim(connection, claim_id)
    row = connection.execute(
        "SELECT customers.record FROM claims JOIN customers USING (customer_id) "
        "WHERE claim_id = ?",
        [claim_id],
    ).fetchone()
    return ClaimHistory(
        **json.loads(row["record"]) | {"customer_name": claim.customer_name}
    )


def list_handlers(connection: sqlite3.Connection) -> list[Handler]:
    """Return the claims handlers."""
    rows = connection.execute("SELECT record FROM handlers ORDER BY handler_id")
    return [Handler(**json.loads(row["record"])) for row in rows]


def get_instructions() -> str:
    """Return the agent's instructions, followed by the policy wording in full."""
    wording = DATA / "policy_wording.md"
    return "\n".join(
        path.read_text(encoding="utf-8") for path in (INSTRUCTIONS, wording)
    )
