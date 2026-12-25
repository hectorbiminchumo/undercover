"""Clear the database and load UnderCover's records."""

import json
from contextlib import closing
from typing import Any

from backend import db

SCHEMA = """
BEGIN IMMEDIATE;
DROP TABLE IF EXISTS plans;
DROP TABLE IF EXISTS add_ons;
DROP TABLE IF EXISTS policies;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS handlers;
DROP TABLE IF EXISTS claims;
DROP TABLE IF EXISTS decisions;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS steps;
CREATE TABLE plans (plan TEXT PRIMARY KEY, record TEXT NOT NULL);
CREATE TABLE add_ons (add_on TEXT PRIMARY KEY, record TEXT NOT NULL);
CREATE TABLE policies (policy_id TEXT PRIMARY KEY, record TEXT NOT NULL);
CREATE TABLE customers (customer_id TEXT PRIMARY KEY, record TEXT NOT NULL);
CREATE TABLE handlers (handler_id TEXT PRIMARY KEY, record TEXT NOT NULL);
CREATE TABLE claims (
    claim_id TEXT PRIMARY KEY,
    policy_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    record TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'waiting'
);
CREATE TABLE decisions (
    claim_id TEXT PRIMARY KEY,
    decision TEXT NOT NULL,
    payout REAL NOT NULL,
    section TEXT NOT NULL,
    reason TEXT NOT NULL,
    decided_at TEXT NOT NULL
);
CREATE TABLE payments (
    claim_id TEXT PRIMARY KEY,
    amount REAL NOT NULL,
    paid_at TEXT NOT NULL,
    signed_off_by TEXT
);
CREATE TABLE steps (
    step_id INTEGER PRIMARY KEY,
    claim_id TEXT NOT NULL,
    title TEXT NOT NULL,
    detail TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def read(name: str) -> Any:
    """Read one of the files in data/."""
    return json.loads((db.DATA / name).read_text(encoding="utf-8"))


def seed() -> int:
    """Reload every record and return the number of claims in the queue."""
    plans = read("plans.json")
    claims = read("claims.json")
    with closing(db.connect()) as connection, connection:
        connection.executescript(SCHEMA)
        connection.executemany(
            "INSERT INTO plans VALUES (?, ?)",
            [(p["plan"], json.dumps(p)) for p in plans["plans"]],
        )
        connection.executemany(
            "INSERT INTO add_ons VALUES (?, ?)",
            [(a["add_on"], json.dumps(a)) for a in plans["add_ons"]],
        )
        connection.executemany(
            "INSERT INTO policies VALUES (?, ?)",
            [(p["policy_id"], json.dumps(p)) for p in read("policies.json")],
        )
        connection.executemany(
            "INSERT INTO customers VALUES (?, ?)",
            [(c["customer_id"], json.dumps(c)) for c in read("customers.json")],
        )
        connection.executemany(
            "INSERT INTO handlers VALUES (?, ?)",
            [(h["handler_id"], json.dumps(h)) for h in read("handlers.json")],
        )
        connection.executemany(
            "INSERT INTO claims (claim_id, policy_id, customer_id, record) "
            "VALUES (?, ?, ?, ?)",
            [
                (c["claim_id"], c["policy_id"], c["customer_id"], json.dumps(c))
                for c in claims
            ],
        )
    return len(claims)


if __name__ == "__main__":
    print(f"Seeded {db.DB_PATH.name} with {seed()} claims")
