"""Run the agent on every waiting claim in queue order, or on the claims you name."""

import sys
from uuid import uuid4

from agent.backend import request
from agent.main import run


def outcome(claim_id: str) -> str:
    """Describe how a claim came out, in one line."""
    claim = request("GET", f"/api/claims/{claim_id}")
    decision = claim["decision"]
    if decision["decision"] != "approve":
        return decision["decision"]
    state = "paid" if claim["payment"] else "waiting for sign-off"
    return f"approve ${decision['payout']:,.2f}, {state}"


def main(claim_ids: list[str]) -> int:
    """Work the claims and return the exit code: 1 if any of them failed."""
    if not claim_ids:
        queue = request("GET", "/api/claims")
        claim_ids = [c["claim_id"] for c in queue if c["status"] == "waiting"]
    failed: list[str] = []
    for claim_id in claim_ids:
        try:
            run(claim_id, str(uuid4()))
        except Exception as error:
            # One bad claim shouldn't stop the rest of the queue.
            failed.append(claim_id)
            print(f"{claim_id}: failed. {error}", flush=True)
        else:
            print(f"{claim_id}: {outcome(claim_id)}", flush=True)
    print(f"{len(claim_ids) - len(failed)} of {len(claim_ids)} claims worked")
    if failed:
        print(f"Failed: {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
