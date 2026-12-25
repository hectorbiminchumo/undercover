from fastapi.testclient import TestClient

from backend import db
from backend.main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_seeds_only_when_there_is_no_database(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "new.db")
    with TestClient(app) as first_start:
        assert len(first_start.get("/api/claims").json()) == 25
    created = db.DB_PATH.stat().st_mtime_ns
    with TestClient(app):
        assert db.DB_PATH.stat().st_mtime_ns == created


def test_operations_are_ready_to_be_tools():
    schema = client.get("/openapi.json").json()
    for path in schema["paths"].values():
        for operation in path.values():
            assert "_api_" not in operation["operationId"]
            assert operation["description"]
            assert "\n" not in operation["description"]
            assert all(p["required"] for p in operation.get("parameters", []))
            if "requestBody" in operation:
                body = operation["requestBody"]["content"]["application/json"]
                model = schema["components"]["schemas"][
                    body["schema"]["$ref"].rsplit("/", 1)[-1]
                ]
                assert set(model["required"]) == set(model["properties"])
