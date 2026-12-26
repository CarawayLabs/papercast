import secrets
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from typing import Annotated
from urllib.parse import quote

from fastapi import Depends, FastAPI, Form, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from papercast.config import Settings, get_settings
from papercast.db.base import get_db
from papercast.db.models import Episode, EpisodeJob, JobSource, ScriptRevision, Source, User
from papercast.domain.enums import EpisodeFormat, JobStatus, Role
from papercast.domain.schemas import EpisodeConfig
from papercast.providers.storage import Storage, build_storage
from papercast.services.auth import (
    consume_login_token,
    issue_feed_token,
    issue_login_token,
    token_hash,
)
from papercast.services.email import send_login_link

Db = Annotated[Session, Depends(get_db)]
templates = Jinja2Templates(directory="src/papercast/templates")


def create_app(settings: Settings | None = None, storage: Storage | None = None) -> FastAPI:
    cfg = settings or get_settings()
    object_storage = storage or build_storage(cfg)
    app = FastAPI(title="Papercast", version="0.1.0")
    app.state.settings = cfg
    app.state.storage = object_storage
    app.add_middleware(
        SessionMiddleware,
        secret_key=cfg.secret_key,
        https_only=cfg.cookie_secure,
        same_site="lax",
        session_cookie="papercast_session",
        max_age=60 * 60 * 24 * 14,
    )
    app.mount("/static", StaticFiles(directory="src/papercast/static"), name="static")

    def current_user(request: Request, db: Db) -> User:
        user_id = request.session.get("user_id")
        user = db.get(User, user_id) if user_id else None
        if user is None or user.status != "active":
            raise HTTPException(status_code=401, detail="Authentication required")
        return user

    def csrf(request: Request) -> str:
        value = request.session.get("csrf")
        if not value:
            value = secrets.token_urlsafe(24)
            request.session["csrf"] = value
        return str(value)

    def require_csrf(request: Request, supplied: str) -> None:
        expected = request.session.get("csrf")
        if not expected or not secrets.compare_digest(str(expected), supplied):
            raise HTTPException(status_code=403, detail="Invalid CSRF token")

    def owned_job(db: Session, owner_id: str, job_id: str) -> EpisodeJob:
        job = db.scalar(
            select(EpisodeJob).where(EpisodeJob.id == job_id, EpisodeJob.owner_id == owner_id)
        )
        if job is None:
            raise HTTPException(status_code=404, detail="Not found")
        return job

    @app.get("/health/live")
    def live() -> dict[str, str]:
        return {"status": "live"}

    @app.get("/health/ready")
    def ready(db: Db) -> dict[str, object]:
        db.execute(text("SELECT 1"))
        return {
            "status": "ready",
            "providers": {"llm": cfg.llm_provider, "tts": cfg.tts_provider},
            "storage": object_storage.__class__.__name__,
        }

    @app.get("/auth/login", response_class=HTMLResponse)
    def login_page(request: Request) -> Response:
        return templates.TemplateResponse(request, "login.html", {"csrf": csrf(request)})

    @app.post("/auth/login", response_class=HTMLResponse)
    def request_login(
        request: Request, db: Db, email: Annotated[str, Form()], csrf_token: Annotated[str, Form()]
    ) -> Response:
        require_csrf(request, csrf_token)
        user = db.scalar(
            select(User).where(
                func.lower(User.email) == email.strip().lower(), User.status == "active"
            )
        )
        if user:
            raw = issue_login_token(db, user, cfg.secret_key)
            send_login_link(cfg, user.email, f"{cfg.base_url}/auth/callback?token={quote(raw)}")
        return templates.TemplateResponse(request, "login_sent.html", {})

    @app.get("/auth/callback")
    def callback(request: Request, db: Db, token: str) -> Response:
        user = consume_login_token(db, token, cfg.secret_key)
        if user is None:
            return templates.TemplateResponse(request, "login_invalid.html", {}, status_code=400)
        request.session.clear()
        request.session["user_id"] = user.id
        request.session["csrf"] = secrets.token_urlsafe(24)
        return RedirectResponse("/", status_code=303)

    @app.post("/auth/logout")
    def logout(request: Request, csrf_token: Annotated[str, Form()]) -> Response:
        require_csrf(request, csrf_token)
        request.session.clear()
        return RedirectResponse("/auth/login", status_code=303)

    @app.get("/", response_class=HTMLResponse)
    def dashboard(
        request: Request, db: Db, user: Annotated[User, Depends(current_user)]
    ) -> Response:
        jobs = db.scalars(
            select(EpisodeJob)
            .where(EpisodeJob.owner_id == user.id)
            .order_by(EpisodeJob.created_at.desc())
        ).all()
        episodes = db.scalars(
            select(Episode).where(Episode.owner_id == user.id).order_by(Episode.published_at.desc())
        ).all()
        return templates.TemplateResponse(
            request,
            "dashboard.html",
            {"user": user, "jobs": jobs, "episodes": episodes, "csrf": csrf(request)},
        )

    @app.get("/jobs/new", response_class=HTMLResponse)
    def new_job(request: Request, user: Annotated[User, Depends(current_user)]) -> Response:
        return templates.TemplateResponse(
            request,
            "job_new.html",
            {
                "user": user,
                "formats": list(EpisodeFormat),
                "roles": list(Role),
                "csrf": csrf(request),
                "error": None,
            },
        )

    @app.post("/jobs/new")
    def create_job(
        request: Request,
        db: Db,
        user: Annotated[User, Depends(current_user)],
        title: Annotated[str, Form()],
        arxiv_ids: Annotated[str, Form()],
        episode_format: Annotated[str, Form()],
        target_minutes: Annotated[int, Form()],
        csrf_token: Annotated[str, Form()],
        role: Annotated[str | None, Form()] = None,
        review_required: Annotated[bool, Form()] = False,
    ) -> Response:
        require_csrf(request, csrf_token)
        ids = [
            value.strip() for value in arxiv_ids.replace(",", "\n").splitlines() if value.strip()
        ]
        if not 1 <= len(ids) <= cfg.max_sources:
            raise HTTPException(status_code=422, detail="Submit between 1 and 10 sources")
        try:
            config = EpisodeConfig(
                format=EpisodeFormat(episode_format),
                role=Role(role) if role else None,
                target_minutes=target_minutes,
                review_required=review_required,
            )
        except (ValidationError, ValueError):
            return templates.TemplateResponse(
                request,
                "job_new.html",
                {
                    "user": user,
                    "formats": list(EpisodeFormat),
                    "roles": list(Role),
                    "csrf": csrf(request),
                    "error": "Choose a role only when the format is Role Lens.",
                },
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            )
        job = EpisodeJob(
            owner_id=user.id,
            title=title.strip() or "Untitled episode",
            format=config.format.value,
            role=config.role.value if config.role else None,
            target_minutes=config.target_minutes,
            review_required=config.review_required,
        )
        db.add(job)
        db.flush()
        for ordinal, arxiv_id in enumerate(ids):
            canonical = arxiv_id.removeprefix("https://arxiv.org/abs/").removeprefix("arXiv:")
            source = Source(
                owner_id=user.id,
                source_type="arxiv",
                arxiv_id=canonical,
                title=f"arXiv {canonical}",
            )
            db.add(source)
            db.flush()
            db.add(JobSource(job_id=job.id, source_id=source.id, ordinal=ordinal))
        db.commit()
        return RedirectResponse(f"/jobs/{job.id}", status_code=status.HTTP_303_SEE_OTHER)

    @app.get("/jobs/{job_id}", response_class=HTMLResponse)
    def job_page(
        request: Request, job_id: str, db: Db, user: Annotated[User, Depends(current_user)]
    ) -> Response:
        job = owned_job(db, user.id, job_id)
        return templates.TemplateResponse(request, "job.html", {"job": job, "csrf": csrf(request)})

    @app.post("/jobs/{job_id}/cancel")
    def cancel(
        request: Request,
        job_id: str,
        db: Db,
        user: Annotated[User, Depends(current_user)],
        csrf_token: Annotated[str, Form()],
    ) -> Response:
        require_csrf(request, csrf_token)
        job = owned_job(db, user.id, job_id)
        if job.status in {JobStatus.COMPLETED.value, JobStatus.CANCELLED.value}:
            raise HTTPException(status_code=409, detail="Job cannot be cancelled")
        job.status = JobStatus.CANCELLED.value
        db.commit()
        return RedirectResponse(f"/jobs/{job.id}", status_code=303)

    @app.get("/jobs/{job_id}/review", response_class=HTMLResponse)
    def review_page(
        request: Request, job_id: str, db: Db, user: Annotated[User, Depends(current_user)]
    ) -> Response:
        job = owned_job(db, user.id, job_id)
        revision = db.scalar(
            select(ScriptRevision)
            .where(ScriptRevision.job_id == job.id)
            .order_by(ScriptRevision.revision_number.desc())
        )
        if job.status != JobStatus.AWAITING_REVIEW.value or revision is None:
            raise HTTPException(status_code=409, detail="Script is not ready for review")
        return templates.TemplateResponse(
            request, "review.html", {"job": job, "revision": revision, "csrf": csrf(request)}
        )

    @app.post("/jobs/{job_id}/approve")
    def approve(
        request: Request,
        job_id: str,
        db: Db,
        user: Annotated[User, Depends(current_user)],
        revision_id: Annotated[str, Form()],
        csrf_token: Annotated[str, Form()],
    ) -> Response:
        require_csrf(request, csrf_token)
        job = owned_job(db, user.id, job_id)
        revision = db.scalar(
            select(ScriptRevision).where(
                ScriptRevision.id == revision_id, ScriptRevision.job_id == job.id
            )
        )
        if job.status != JobStatus.AWAITING_REVIEW.value or revision is None:
            raise HTTPException(status_code=409, detail="Revision is obsolete")
        revision.status = "approved"
        revision.approved_at = datetime.now(UTC)
        job.status = JobStatus.QUEUED_FOR_AUDIO.value
        db.commit()
        return RedirectResponse(f"/jobs/{job.id}", status_code=303)

    @app.get("/episodes/{episode_id}", response_class=HTMLResponse)
    def episode_page(
        request: Request, episode_id: str, db: Db, user: Annotated[User, Depends(current_user)]
    ) -> Response:
        episode = db.scalar(
            select(Episode).where(Episode.id == episode_id, Episode.owner_id == user.id)
        )
        if episode is None:
            raise HTTPException(status_code=404, detail="Not found")
        revision = db.get(ScriptRevision, episode.script_revision_id)
        return templates.TemplateResponse(
            request, "episode.html", {"episode": episode, "revision": revision}
        )

    @app.get("/media/owned/{episode_id}")
    def owned_media(
        episode_id: str, db: Db, user: Annotated[User, Depends(current_user)]
    ) -> Response:
        episode = db.scalar(
            select(Episode).where(Episode.id == episode_id, Episode.owner_id == user.id)
        )
        if episode is None:
            raise HTTPException(status_code=404, detail="Not found")
        return Response(object_storage.get(episode.media_object_key), media_type="audio/mpeg")

    @app.get("/feeds/{token}/rss.xml")
    def feed(token: str, db: Db) -> Response:
        digest = token_hash(token, cfg.secret_key)
        user = db.scalar(select(User).where(User.feed_token_hash == digest))
        if user is None:
            raise HTTPException(status_code=404, detail="Not found")
        episodes = db.scalars(
            select(Episode)
            .where(Episode.owner_id == user.id, Episode.feed_enabled.is_(True))
            .order_by(Episode.published_at.desc(), Episode.id)
        ).all()
        root = ET.Element("rss", version="2.0")
        channel = ET.SubElement(root, "channel")
        ET.SubElement(channel, "title").text = "Private Papercast"
        ET.SubElement(channel, "description").text = "Private educational episodes"
        ET.SubElement(channel, "link").text = cfg.base_url
        for episode in episodes:
            item = ET.SubElement(channel, "item")
            ET.SubElement(item, "guid").text = episode.id
            ET.SubElement(item, "title").text = episode.title
            ET.SubElement(
                item,
                "enclosure",
                url=f"{cfg.base_url}/feeds/{token}/episodes/{episode.id}.mp3",
                length=str(episode.media_bytes),
                type="audio/mpeg",
            )
        xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        return Response(xml, media_type="application/rss+xml")

    @app.get("/feeds/{token}/episodes/{episode_id}.mp3")
    def media(token: str, episode_id: str, db: Db) -> Response:
        user = db.scalar(
            select(User).where(User.feed_token_hash == token_hash(token, cfg.secret_key))
        )
        if user is None:
            raise HTTPException(status_code=404, detail="Not found")
        episode = db.scalar(
            select(Episode).where(
                Episode.id == episode_id,
                Episode.owner_id == user.id,
                Episode.feed_enabled.is_(True),
            )
        )
        if episode is None:
            raise HTTPException(status_code=404, detail="Not found")
        if object_storage.__class__.__name__ == "LocalStorage":
            return Response(
                object_storage.get(episode.media_object_key),
                media_type="audio/mpeg",
                headers={"Content-Disposition": f'attachment; filename="{episode.id}.mp3"'},
            )
        return RedirectResponse(
            object_storage.presigned_download(episode.media_object_key), status_code=307
        )

    @app.post("/settings/feed/rotate")
    def rotate_feed(
        request: Request,
        db: Db,
        user: Annotated[User, Depends(current_user)],
        csrf_token: Annotated[str, Form()],
    ) -> Response:
        require_csrf(request, csrf_token)
        raw = issue_feed_token(user, cfg.secret_key)
        db.commit()
        return RedirectResponse(f"/?feed_token={quote(raw)}", status_code=303)

    @app.get("/admin/jobs", response_class=HTMLResponse)
    def admin(request: Request, db: Db, user: Annotated[User, Depends(current_user)]) -> Response:
        if not user.is_admin:
            raise HTTPException(status_code=404, detail="Not found")
        jobs = db.scalars(
            select(EpisodeJob).order_by(EpisodeJob.created_at.desc()).limit(100)
        ).all()
        return templates.TemplateResponse(request, "admin.html", {"jobs": jobs})

    return app


app = create_app()
