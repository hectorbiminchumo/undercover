import pytest

from backend import db
from backend.seed import seed


@pytest.fixture(autouse=True)
def seeded_database(tmp_path, monkeypatch):
    """Give each test its own database, fresh from the seed data."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    seed()
