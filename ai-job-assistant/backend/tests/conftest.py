import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "test-secret"
os.environ["LOCAL_STORAGE_DIR"] = "/tmp/ai-job-assistant-tests"

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app import models


engine = create_engine(
    "sqlite+pysqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    def override_get_db():
        yield db_session

    class FakeRedis:
        def __init__(self) -> None:
            self.value = 0

        def incr(self, key: str) -> int:
            self.value += 1
            return self.value

        def expire(self, key: str, seconds: int) -> None:
            return None

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr("app.core.rate_limit.get_redis_client", lambda: FakeRedis())
    monkeypatch.setattr("app.api.generations.run_generation.delay", lambda generation_id: None)
    monkeypatch.setattr("app.api.agent_runs.run_batch_job_triage.delay", lambda run_id: None)
    Path("/tmp/ai-job-assistant-tests").mkdir(parents=True, exist_ok=True)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers(client: TestClient) -> dict[str, str]:
    payload = {"email": "student@example.com", "password": "strongpassword", "full_name": "Student User"}
    client.post("/api/auth/register", json=payload)
    response = client.post("/api/auth/login", json={"email": payload["email"], "password": payload["password"]})
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
