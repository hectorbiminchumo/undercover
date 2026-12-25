# Status

The claims pilot is built, following `docs/PLAN.md`:

- **Backend:** holds UnderCover's records, moves each claim from the queue to a decision and a payment, and enforces the $1,000 rule. Only a handler's sign-off can pay more
- **Agent:** reads a claim, the policy, the claim history and the policy wording, then approves, declines or refers. It pays approvals of $1,000 or less and records each step. An unfinished claim goes back to the queue
- **Dashboard:** the queue, a page for each claim with the agent's steps and the sign-off, and the agent's instructions, read only

## Running it

- `npm run dev`: start the backend at http://localhost:8000 and the dashboard at http://localhost:5173
- `uv run -m agent`: work every waiting claim in queue order, with the backend running
- `uv run -m agent CLM-1001`: work one claim
- `uv run -m backend.seed`: reset the queue. A decided claim is final, so do this to work it again. The backend also does it the first time it starts
- `npm run check`: run every check

The agent needs `OPENROUTER_API_KEY` in `.env`. `MODEL_NAME` sets another model, such as `openrouter/free`. Free models sometimes stop before they pay a claim. It goes back to the queue, so run the command again.

## Where things are

- `backend/main.py`: the API
- `backend/claims.py`: the states a claim moves through, and the $1,000 rule
- `backend/records.py`: reading the records
- `backend/instructions.md`: the agent's instructions. The backend adds the policy wording to them
- `backend/seed.py`: the tables, and loading them from `data/`
- `backend/undercover.db`: the database, which isn't in git. `UNDERCOVER_DB` sets another path
- `agent/main.py`: the agent and its entry point, `run(claim_id, thread_id)`
- `agent/tools.py`: its five tools, which work only on the claim it was given
- `agent/steps.py`: its steps in plain words
- `dashboard/src/`: the screens. `api.ts` loads from the backend every two seconds and `styles.css` holds the brand
- `e2e/`: the browser tests. They have their own ports and database, so they don't touch your queue

## Known limits

- There's no sign-in, so the backend trusts whoever calls it
- The agent doesn't have the claims manual, so it misses rules that are only there, such as referring a customer's third claim in 12 months
- The decisions haven't been scored against the handlers' own
- The agent reads "essential clothing" strictly: on CLM-1004 it pays $74.00 of $186.00 and leaves out a dress
