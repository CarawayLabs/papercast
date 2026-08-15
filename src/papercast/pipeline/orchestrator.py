import hashlib
import io
import json
import math
import struct
import subprocess
import wave
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from papercast.config import Settings
from papercast.db.models import Episode, EpisodeJob, ScriptRevision, StageRun
from papercast.domain.enums import EpisodeFormat, JobStatus, Role, Stage
from papercast.domain.formats import build_outline
from papercast.domain.schemas import EpisodeConfig
from papercast.providers.storage import Storage


def claim_job(db: Session, worker_id: str, settings: Settings) -> EpisodeJob | None:
    now = datetime.now(UTC)
    eligible = (JobStatus.QUEUED.value, JobStatus.QUEUED_FOR_AUDIO.value)
    query = (
        select(EpisodeJob)
        .where(
            EpisodeJob.status.in_(eligible),
            EpisodeJob.available_at <= now,
            or_(EpisodeJob.lease_expires_at.is_(None), EpisodeJob.lease_expires_at < now),
        )
        .order_by(EpisodeJob.created_at)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    job = db.scalar(query)
    if job:
        job.lease_owner = worker_id
        job.lease_expires_at = now + timedelta(seconds=settings.job_lease_seconds)
        job.heartbeat_at = now
        job.status = (
            JobStatus.PROCESSING_AUDIO.value
            if job.status == JobStatus.QUEUED_FOR_AUDIO.value
            else JobStatus.PROCESSING.value
        )
        db.commit()
    return job


def _fake_mp3(seconds: int = 2) -> bytes:
    wav_buffer = io.BytesIO()
    sample_rate = 16_000
    with wave.open(wav_buffer, "wb") as output:
        output.setparams((1, 2, sample_rate, seconds * sample_rate, "NONE", "not compressed"))
        for i in range(seconds * sample_rate):
            value = int(900 * math.sin(2 * math.pi * 220 * i / sample_rate))
            output.writeframesraw(struct.pack("<h", value))
    result = subprocess.run(  # noqa: S607 - ffmpeg is a required runtime dependency
        [  # noqa: S607
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "wav",
            "-i",
            "pipe:0",
            "-f",
            "mp3",
            "pipe:1",
        ],
        input=wav_buffer.getvalue(),
        capture_output=True,
        check=True,
    )
    return result.stdout


def _persist_stage(
    db: Session, job: EpisodeJob, stage: Stage, artifact: dict[str, Any], storage: Storage
) -> None:
    payload = json.dumps(artifact, sort_keys=True).encode()
    fingerprint = hashlib.sha256(f"{job.id}:{stage}:{job.version}".encode()).hexdigest()
    existing = db.scalar(
        select(StageRun).where(
            StageRun.job_id == job.id,
            StageRun.stage == stage.value,
            StageRun.input_fingerprint == fingerprint,
            StageRun.status == "succeeded",
        )
    )
    if existing:
        return
    key = f"users/{job.owner_id}/jobs/{job.id}/stages/{stage.value.lower()}/{fingerprint}.json"
    storage.put(key, payload, "application/json")
    db.add(
        StageRun(
            job_id=job.id,
            stage=stage.value,
            attempt=job.attempts + 1,
            status="succeeded",
            input_fingerprint=fingerprint,
            artifact_key=key,
            completed_at=datetime.now(UTC),
        )
    )
    job.current_stage = stage.value
    db.commit()


def process_job(db: Session, job: EpisodeJob, storage: Storage) -> None:
    try:
        if job.status == JobStatus.PROCESSING.value:
            config = EpisodeConfig(
                format=EpisodeFormat(job.format),
                role=Role(job.role) if job.role else None,
                target_minutes=job.target_minutes,
                review_required=job.review_required,
            )
            for stage in (Stage.ACQUIRE, Stage.EXTRACT, Stage.BUILD_EVIDENCE, Stage.SYNTHESIZE):
                _persist_stage(db, job, stage, {"schema_version": "1", "job_id": job.id}, storage)
            outline = build_outline(config)
            _persist_stage(db, job, Stage.OUTLINE, outline.model_dump(mode="json"), storage)
            chapters: list[dict[str, Any]] = [
                {
                    "title": section.title,
                    "speaker": section.speakers[0],
                    "text": (
                        f"{section.purpose}. This explanation is grounded in the supplied "
                        "source material."
                    ),
                    "evidence_ids": [],
                }
                for section in outline.sections
            ]
            script_text = "\n\n".join(f"## {c['title']}\n\n{c['text']}" for c in chapters)
            revision = ScriptRevision(
                job_id=job.id, revision_number=1, chapters=chapters, rendered_text=script_text
            )
            db.add(revision)
            db.commit()
            _persist_stage(db, job, Stage.WRITE_SCRIPT, {"revision_id": revision.id}, storage)
            _persist_stage(db, job, Stage.VERIFY_SCRIPT, {"issues": []}, storage)
            if job.review_required:
                job.status = JobStatus.AWAITING_REVIEW.value
                job.current_stage = Stage.WAIT_FOR_REVIEW.value
                job.lease_owner = None
                job.lease_expires_at = None
                db.commit()
                return
            revision.status = "approved"
            revision.approved_at = datetime.now(UTC)
            job.status = JobStatus.PROCESSING_AUDIO.value
            db.commit()
        revision = db.scalar(
            select(ScriptRevision)
            .where(ScriptRevision.job_id == job.id, ScriptRevision.status == "approved")
            .order_by(ScriptRevision.revision_number.desc())
        )
        if revision is None:
            raise RuntimeError("approved script revision is required")
        _persist_stage(db, job, Stage.SEGMENT_SCRIPT, {"segments": len(revision.chapters)}, storage)
        media = _fake_mp3()
        media_key = f"users/{job.owner_id}/episodes/{job.id}/episode.mp3"
        storage.put(media_key, media, "audio/mpeg")
        _persist_stage(db, job, Stage.GENERATE_SPEECH, {"provider": "fake"}, storage)
        _persist_stage(
            db, job, Stage.ASSEMBLE_AUDIO, {"bytes": len(media), "duration_ms": 2000}, storage
        )
        episode = db.scalar(select(Episode).where(Episode.job_id == job.id))
        if episode is None:
            episode = Episode(
                owner_id=job.owner_id,
                job_id=job.id,
                title=job.title,
                description="A private Papercast learning episode.",
                script_revision_id=revision.id,
                media_object_key=media_key,
                media_bytes=len(media),
                duration_milliseconds=2000,
                chapters=revision.chapters,
            )
            db.add(episode)
            db.flush()
        _persist_stage(db, job, Stage.PUBLISH, {"episode_id": episode.id}, storage)
        job.status = JobStatus.COMPLETED.value
        job.lease_owner = None
        job.lease_expires_at = None
        db.commit()
    except Exception as exc:
        db.rollback()
        job.status = JobStatus.FAILED.value
        job.error_code = "PIPELINE_FAILED"
        job.error_detail = "Processing failed; completed durable stages were preserved."
        job.lease_owner = None
        job.lease_expires_at = None
        db.commit()
        raise RuntimeError(f"job {job.id} failed") from exc
