"""The SQLite database."""

import json
import os
import sqlite3
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends

DATA = Path(__file__).parent.parent / "data"
DB_PATH = Path(os.getenv("UNDERCOVER_DB", Path(__file__).parent / "undercover.db"))


def read(name: str) -> Any:
    """Read one of the files in data/."""
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def connect() -> sqlite3.Connection:
    """Open the database."""
    connection = sqlite3.connect(DB_PATH, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    return connection


def session() -> Iterator[sqlite3.Connection]:
    """Give a request one transaction: commit if it succeeds, roll back if not."""
    connection = connect()
    try:
        with connection:
            yield connection
    finally:
        connection.close()


# The function scope commits before the response goes out, so the agent's next
# request always sees its last one.
Database = Annotated[sqlite3.Connection, Depends(session, scope="function")]
