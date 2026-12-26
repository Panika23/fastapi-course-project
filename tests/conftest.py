import asyncio

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import settings
from app.db import Base, session
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "uploads"))
    engine = create_async_engine("sqlite+aiosqlite://")

    async def setup():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(setup())

    async def test_session():
        async with async_sessionmaker(engine, expire_on_commit=False)() as db:
            yield db

    app.dependency_overrides[session] = test_session
    with TestClient(app, base_url="http://testserver/api/v1/") as c:
        yield c
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def sign_in(client, email="anna@example.org"):
    data = dict(email=email, password="demo-pass-123")
    assert client.post("auth/register", json=data).status_code == 201
    result = client.post("auth/login", json=data)
    assert result.status_code == 200
    tokens = result.json()
    client.headers["Authorization"] = "Bearer " + tokens["access_token"]
    return tokens


@pytest.fixture
def owner(client):
    sign_in(client)
    assert client.post("projects", json={"name": "Course"}).status_code == 201
    return client


@pytest.fixture
def board(owner):
    result = owner.post("projects/1/tasks", json={"title": "Test", "tags": ["api"]})
    assert result.status_code == 201, result.text
    return owner
