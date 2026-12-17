import os
from tempfile import TemporaryDirectory
from pathlib import Path

import pytest

_temp = TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + (Path(_temp.name) / "tests.db").as_posix()
os.environ["DEMO"] = "0"

from fastapi.testclient import TestClient
from sqlalchemy import event

from backend.database import Base, engine
from backend.main import app


@event.listens_for(engine, "connect")
def enable_constraints(connection, _):
    connection.execute("PRAGMA foreign_keys=ON")


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
        Base.metadata.drop_all(engine)


@pytest.fixture
def account(client):
    def create(name, role):
        data = dict(username=name, password="test-pass")
        result = client.post("/api/users", json=dict(**data, role=role))
        assert result.status_code == 201
        assert "password_hash" not in result.json()
        token = client.post("/api/token", data=data).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    return create


@pytest.fixture
def author(account):
    return account("writer", "author")


@pytest.fixture
def listener(account):
    return account("reader", "listener")


@pytest.fixture
def show(client, author):
    data = dict(title="Тест", category="Наука", description="Описание")
    response = client.post("/api/podcasts", json=data, headers=author)
    assert response.status_code == 201
    return "/api/podcasts/" + str(response.json()["id"])

