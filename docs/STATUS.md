# Status

The pilot is being built from `docs/PLAN.md`. Done so far:

- **Phase 1, the records and the queue:** the backend holds UnderCover's records in SQLite and serves the claims, policies, claim histories and handlers
- **Phase 2, decisions, payments and sign-off:** a claim moves from the queue to a decision and a payment, and a payout over $1,000 is paid only by a handler's sign-off
- **Phase 3, the agent:** it reads a claim, decides it, pays it when it's allowed to, and records each step. An unfinished claim goes back to the queue
- **Phase 4, the dashboard:** the queue with where each claim stands, and a page for each claim, in light and dark
- **Phase 5, steps, sign-off and instructions:** the claim page shows the agent's steps as they happen and lets a handler sign off a large payout, and the Instructions page shows what the agent is given

## Running it

- `npm run dev`: start the backend at http://localhost:8000 and the dashboard at http://localhost:5173
- `uv run -m agent`: work every waiting claim in queue order, with the backend running
- `uv run -m agent CLM-1001`: work one claim
- `uv run -m backend.seed`: reset the queue. A decided claim is final, so do this to work it again. The backend also does this the first time it starts
- `npm run check`: run every check

## Where things are

- `backend/main.py`: the API
- `backend/records.py`: reading the records
- `backend/claims.py`: the states a claim moves through, and the $1,000 rule
- `backend/instructions.md`: the agent's instructions. The backend adds the policy wording to them
- `backend/seed.py`: the tables, and loading them from `data/`
- `backend/undercover.db`: the database, which isn't in git. `UNDERCOVER_DB` sets another path
- `agent/main.py`: the agent and its entry point, `run(claim_id, thread_id)`. `MODEL_NAME` in `.env` sets another model
- `agent/tools.py`: its five tools, which work only on the claim it was given
- `agent/steps.py`: its steps in plain words
- `dashboard/src/`: the screens. `api.ts` loads from the backend every two seconds and `styles.css` holds the brand
- `e2e/`: the browser tests. They have their own ports and database, so they don't touch your queue
