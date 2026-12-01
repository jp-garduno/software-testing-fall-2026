import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from sqlite_repository import SQLiteRepository
from src.main import create_app


@pytest.fixture
def client(tmp_path):
    repository = SQLiteRepository(tmp_path / "tasks.sqlite3")
    with TestClient(create_app(repository, start_monitor=False)) as session:
        yield session


def test_seed_and_health(client):
    response = client.get("/tasks")
    assert response.status_code == 200
    assert len(response.json()) == 1000
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["pending_tasks"] == 500


def test_update_is_persisted(client):
    result = client.patch("/tasks/1", json={"done": False})
    assert result.status_code == 200
    assert result.json() == {"id": 1, "title": "Tarea de prueba 1", "done": False}
    assert client.get("/health").json()["pending_tasks"] == 501


def test_missing_task_is_rejected(client):
    assert client.patch("/tasks/2000", json={"done": True}).status_code == 404


def test_empty_title_does_not_write(client):
    assert client.post("/tasks", json={"title": "   "}).status_code == 422
    assert len(client.get("/tasks").json()) == 1000
