import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ["PAPERCAST_ENV"] = "test"
os.environ["PAPERCAST_DATABASE_URL"] = "sqlite:///./papercast-test.db"
os.environ["PAPERCAST_SECRET_KEY"] = "test-secret-key-with-at-least-32-characters"

from papercast.config import Settings  # noqa: E402
from papercast.db.base import Base, SessionLocal, engine  # noqa: E402
from papercast.main import create_app  # noqa: E402
from papercast.providers.storage import LocalStorage  # noqa: E402


@pytest.fixture(autouse=True)
def database() -> Generator[None, None, None]:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def settings() -> Settings:
    return Settings(
        env="test",
        database_url="sqlite:///./papercast-test.db",
        secret_key="test-secret-key-with-at-least-32-characters",
        email_provider="console",
    )


@pytest.fixture
def storage() -> LocalStorage:
    return LocalStorage(Path(".local-data/test-objects"))


@pytest.fixture
def client(settings: Settings, storage: LocalStorage) -> Generator[TestClient, None, None]:
    with TestClient(create_app(settings, storage)) as test_client:
        yield test_client


@pytest.fixture
def db():  # type: ignore[no-untyped-def]
    with SessionLocal() as session:
        yield session
