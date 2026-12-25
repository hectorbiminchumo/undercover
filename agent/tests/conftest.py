import pytest
from fastapi.testclient import TestClient

from agent import backend
from backend import db
from backend.main import app
from backend.seed import seed


@pytest.fixture(autouse=True)
def seeded_backend(tmp_path, monkeypatch):
    """Connect the agent to a backend with its own database, with no server."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(backend, "client", lambda: TestClient(app))
    seed()
