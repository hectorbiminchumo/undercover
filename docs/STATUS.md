# Status

The pilot is being built from `docs/PLAN.md`. Done so far:

- **Phase 1, the records and the queue:** the backend holds UnderCover's records in SQLite and serves the claims, policies, claim histories and handlers
- **Phase 2, decisions, payments and sign-off:** a claim moves from the queue to a decision and a payment, and a payout over $1,000 is paid only by a handler's sign-off

## Running it

- `npm run dev`: start the backend at http://localhost:8000 and the dashboard at http://localhost:5173
- `uv run -m backend.seed`: reset the queue. The backend also does this the first time it starts
- `npm run check`: run every check

## Where things are

- `backend/main.py`: the API
- `backend/records.py`: reading the records
- `backend/claims.py`: the states a claim moves through, and the $1,000 rule
- `backend/seed.py`: the tables, and loading them from `data/`
- `backend/undercover.db`: the database, which isn't in git. `UNDERCOVER_DB` sets another path
- `agent/` and `dashboard/`: still the hello-world skeleton
