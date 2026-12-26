import re

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from papercast.config import Settings
from papercast.db.models import Episode, EpisodeJob, ScriptRevision, User
from papercast.providers.storage import LocalStorage
from papercast.services.auth import issue_feed_token, issue_login_token


def sign_in(client: TestClient, db: Session, settings, email: str) -> User:  # type: ignore[no-untyped-def]
    user = User(email=email)
    db.add(user)
    db.commit()
    raw = issue_login_token(db, user, settings.secret_key)
    response = client.get(f"/auth/callback?token={raw}", follow_redirects=False)
    assert response.status_code == 303
    return user


def csrf_from(response_text: str) -> str:
    match = re.search(r'name="csrf_token" value="([^"]+)"', response_text)
    assert match
    return match.group(1)


def test_health_and_login_neutrality(client: TestClient) -> None:
    assert client.get("/health/live").json() == {"status": "live"}
    assert client.get("/health/ready").json()["status"] == "ready"
    page = client.get("/auth/login")
    csrf = csrf_from(page.text)
    response = client.post("/auth/login", data={"email": "unknown@example.com", "csrf_token": csrf})
    assert response.status_code == 200
    assert "If that address" in response.text
    assert client.get("/auth/callback?token=invalid").status_code == 400


def test_owner_isolation_returns_not_found(client: TestClient, db: Session, settings) -> None:  # type: ignore[no-untyped-def]
    owner = User(email="owner@example.com")
    db.add(owner)
    db.flush()
    job = EpisodeJob(owner_id=owner.id, title="Private", format="seminar")
    db.add(job)
    db.commit()
    sign_in(client, db, settings, "other@example.com")
    assert client.get(f"/jobs/{job.id}").status_code == 404
    assert client.get("/").status_code == 200


def test_create_cancel_logout_and_admin(client: TestClient, db: Session, settings) -> None:  # type: ignore[no-untyped-def]
    user = sign_in(client, db, settings, "admin@example.com")
    user.is_admin = True
    db.commit()
    form = client.get("/jobs/new")
    response = client.post(
        "/jobs/new",
        data={
            "title": "A grounded episode",
            "arxiv_ids": "2401.00001\n2401.00002",
            "episode_format": "journal_club",
            "target_minutes": "15",
            "review_required": "true",
            "csrf_token": csrf_from(form.text),
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    job = db.scalar(select(EpisodeJob).where(EpisodeJob.owner_id == user.id))
    assert job is not None
    page = client.get(f"/jobs/{job.id}")
    assert "A grounded episode" in page.text
    cancel = client.post(
        f"/jobs/{job.id}/cancel",
        data={"csrf_token": csrf_from(page.text)},
        follow_redirects=False,
    )
    assert cancel.status_code == 303
    assert client.get("/admin/jobs").status_code == 200
    dashboard = client.get("/")
    logout = client.post(
        "/auth/logout",
        data={"csrf_token": csrf_from(dashboard.text)},
        follow_redirects=False,
    )
    assert logout.status_code == 303


def test_create_job_rejects_role_for_non_role_lens(
    client: TestClient, db: Session, settings: Settings
) -> None:
    sign_in(client, db, settings, "role-validation@example.com")
    form = client.get("/jobs/new")
    response = client.post(
        "/jobs/new",
        data={
            "title": "Invalid role selection",
            "arxiv_ids": "2401.00001",
            "episode_format": "journal_club",
            "role": "researcher",
            "target_minutes": "15",
            "csrf_token": csrf_from(form.text),
        },
    )
    assert response.status_code == 422
    assert "Choose a role only when the format is Role Lens." in response.text


def test_review_episode_feed_media_and_rotation(
    client: TestClient, db: Session, settings: Settings, storage: LocalStorage
) -> None:
    user = sign_in(client, db, settings, "listener@example.com")
    token = issue_feed_token(user, settings.secret_key)
    job = EpisodeJob(
        owner_id=user.id,
        title="Listen privately",
        format="seminar",
        status="AWAITING_REVIEW",
        current_stage="WAIT_FOR_REVIEW",
    )
    db.add(job)
    db.flush()
    revision = ScriptRevision(
        job_id=job.id,
        revision_number=1,
        chapters=[{"title": "Opening", "text": "Grounded teaching."}],
        rendered_text="Grounded teaching.",
    )
    db.add(revision)
    db.flush()
    media_key = f"users/{user.id}/episodes/test/episode.mp3"
    storage.put(media_key, b"ID3-test-audio", "audio/mpeg")
    episode = Episode(
        owner_id=user.id,
        job_id=job.id,
        title=job.title,
        description="Private",
        script_revision_id=revision.id,
        media_object_key=media_key,
        media_bytes=14,
        duration_milliseconds=1000,
        chapters=revision.chapters,
    )
    db.add(episode)
    db.commit()
    review = client.get(f"/jobs/{job.id}/review")
    approved = client.post(
        f"/jobs/{job.id}/approve",
        data={"revision_id": revision.id, "csrf_token": csrf_from(review.text)},
        follow_redirects=False,
    )
    assert approved.status_code == 303
    assert client.get(f"/episodes/{episode.id}").status_code == 200
    assert client.get(f"/media/owned/{episode.id}").content == b"ID3-test-audio"
    feed = client.get(f"/feeds/{token}/rss.xml")
    assert feed.status_code == 200
    assert str(episode.id) in feed.text
    assert client.get(f"/feeds/{token}/episodes/{episode.id}.mp3").content == b"ID3-test-audio"
    dashboard = client.get("/")
    rotated = client.post(
        "/settings/feed/rotate",
        data={"csrf_token": csrf_from(dashboard.text)},
        follow_redirects=False,
    )
    assert rotated.status_code == 303
    assert client.get(f"/feeds/{token}/rss.xml").status_code == 404
