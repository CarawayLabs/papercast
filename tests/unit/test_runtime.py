from pathlib import Path

import pytest
from pydantic import ValidationError
from sqlalchemy import select

from papercast.cli import bootstrap_admin
from papercast.config import Settings
from papercast.db.base import SessionLocal
from papercast.db.models import User
from papercast.providers.storage import LocalStorage, build_storage
from papercast.services.email import send_login_link
from papercast.worker import run


def test_production_settings_reject_missing_dependencies() -> None:
    with pytest.raises(ValidationError, match="production configuration missing"):
        Settings(
            env="production",
            secret_key="short",
            s3_endpoint_url=None,
            s3_access_key_id=None,
            s3_secret_access_key=None,
            smtp_host=None,
            openai_api_key=None,
        )


def test_local_storage_lifecycle(tmp_path: Path, settings: Settings) -> None:
    storage = LocalStorage(tmp_path / "objects")
    storage.put("users/a/file.bin", b"data", "application/octet-stream")
    assert storage.get("users/a/file.bin") == b"data"
    assert storage.head("users/a/file.bin")["ContentLength"] == 4
    assert storage.presigned_download("users/a/file.bin").endswith("users/a/file.bin")
    storage.delete("users/a/file.bin")
    assert isinstance(build_storage(settings), LocalStorage)
    with pytest.raises(ValueError, match="invalid object key"):
        storage.get("../escape")


def test_console_email_and_bootstrap_are_runnable(capsys, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(env="test", email_provider="console")
    send_login_link(settings, "invited@example.com", "http://example.test/link")
    assert "Development mail delivery" in capsys.readouterr().out
    monkeypatch.setenv("PAPERCAST_BOOTSTRAP_ADMIN_EMAIL", "bootstrap@example.com")
    bootstrap_admin("bootstrap@example.com")
    bootstrap_admin("bootstrap@example.com")
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == "bootstrap@example.com"))
        assert user is not None and user.is_admin


def test_empty_worker_drain(settings: Settings) -> None:
    assert run(drain=True, max_runtime_seconds=30) == 0
