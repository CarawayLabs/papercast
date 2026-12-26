import hashlib
import io
import json
import logging
import math
import struct
import subprocess
import tempfile
import wave
from datetime import UTC, datetime, timedelta
from pathlib import Path
from shutil import which
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from papercast.config import Settings
from papercast.db.models import Episode, EpisodeJob, ScriptRevision, StageRun
from papercast.domain.enums import EpisodeFormat, JobStatus, Role, Stage
from papercast.domain.formats import build_outline
from papercast.domain.schemas import EpisodeConfig
from papercast.pipeline.documents import (
    ExtractedDocument,
    SourceUnreadableError,
    acquire_and_extract,
)
from papercast.providers.llm import LlmProviderError, generate_json
from papercast.providers.storage import Storage
from papercast.providers.tts import synthesize_mp3

logger = logging.getLogger(__name__)


def _required_executable(name: str) -> str:
    executable = which(name)
    if executable is None:
        raise RuntimeError(f"required executable is unavailable: {name}")
    return executable


def claim_job(db: Session, worker_id: str, settings: Settings) -> EpisodeJob | None:
    now = datetime.now(UTC)
    job = db.scalar(
        select(EpisodeJob)
        .where(
            EpisodeJob.status.in_((JobStatus.QUEUED.value, JobStatus.QUEUED_FOR_AUDIO.value)),
            EpisodeJob.available_at <= now,
            or_(EpisodeJob.lease_expires_at.is_(None), EpisodeJob.lease_expires_at < now),
        )
        .order_by(EpisodeJob.created_at)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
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
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as output:
        output.setparams((1, 2, 16_000, seconds * 16_000, "NONE", "not compressed"))
        for index in range(seconds * 16_000):
            output.writeframesraw(
                struct.pack("<h", int(900 * math.sin(2 * math.pi * 220 * index / 16_000)))
            )
    return subprocess.run(  # noqa: S603 - fixed ffmpeg arguments and in-memory audio
        [
            _required_executable("ffmpeg"),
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
        input=buffer.getvalue(),
        capture_output=True,
        check=True,
    ).stdout


def _persist_stage(
    db: Session, job: EpisodeJob, stage: Stage, artifact: dict[str, Any], storage: Storage
) -> None:
    fingerprint = hashlib.sha256(f"{job.id}:{stage}:{job.version}".encode()).hexdigest()
    if db.scalar(
        select(StageRun).where(
            StageRun.job_id == job.id,
            StageRun.stage == stage.value,
            StageRun.input_fingerprint == fingerprint,
            StageRun.status == "succeeded",
        )
    ):
        return
    key = f"users/{job.owner_id}/jobs/{job.id}/stages/{stage.value.lower()}/{fingerprint}.json"
    storage.put(key, json.dumps(artifact, sort_keys=True).encode(), "application/json")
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


def _context(documents: list[ExtractedDocument]) -> str:
    remaining, sections = 40_000, []
    for document in documents:
        text = document.text[: min(remaining, 16_000)]
        if text:
            sections.append(f"SOURCE {document.source_id}: {document.title}\n{text}")
            remaining -= len(text)
        if remaining <= 0:
            break
    return "\n\n".join(sections)


def _evidence(documents: list[ExtractedDocument]) -> list[dict[str, Any]]:
    return [
        {
            "evidence_id": f"{document.source_id}:p{page_number}",
            "source_id": document.source_id,
            "page": page_number,
            "excerpt": page[:700],
        }
        for document in documents
        for page_number, page in enumerate(document.pages[:4], start=1)
        if page
    ]


def _fake_chapters(config: EpisodeConfig) -> list[dict[str, Any]]:
    return [
        {
            "title": section.title,
            "speaker": section.speakers[0],
            "text": (
                f"{section.purpose}. This explanation is grounded in the supplied source material."
            ),
            "evidence_ids": [],
        }
        for section in build_outline(config).sections
    ]


def _real_chapters(
    settings: Settings,
    config: EpisodeConfig,
    documents: list[ExtractedDocument],
    evidence: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    synthesis = generate_json(
        settings=settings,
        model=settings.llm_model_synthesis,
        instructions=(
            "You are a careful research synthesizer. Use only supplied paper text. "
            "Return JSON with summary, methods, findings, limitations, and open_questions. "
            "Do not invent facts."
        ),
        input_text=_context(documents),
    )
    outline = build_outline(config)
    requested = [
        {"title": section.title, "purpose": section.purpose, "speaker": section.speakers[0]}
        for section in outline.sections
    ]
    result = generate_json(
        settings=settings,
        model=settings.llm_model_script,
        instructions=(
            "Write an English evidence-grounded educational podcast script. Return only JSON: "
            '{"chapters":[{"title":"...","speaker":"...","text":"...","evidence_ids":["..."]}]}. '
            "Use exactly requested chapter titles and speakers, include limitations, "
            "and only use supplied evidence IDs."
        ),
        input_text=json.dumps(
            {
                "format": config.format.value,
                "role": config.role.value if config.role else None,
                "target_word_range": [outline.target_word_min, outline.target_word_max],
                "requested_chapters": requested,
                "synthesis": synthesis,
                "evidence": evidence,
            },
            ensure_ascii=False,
        ),
    )
    raw = result.get("chapters")
    valid_ids = {item["evidence_id"] for item in evidence}
    if not isinstance(raw, list) or len(raw) != len(outline.sections):
        raise LlmProviderError("LLM returned an invalid chapter structure")
    chapters: list[dict[str, Any]] = []
    for expected, item in zip(outline.sections, raw, strict=True):
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("text"), str)
            or not item["text"].strip()
        ):
            raise LlmProviderError("LLM returned an invalid chapter")
        ids = item.get("evidence_ids", [])
        if not isinstance(ids, list) or not all(identifier in valid_ids for identifier in ids):
            raise LlmProviderError("LLM returned invalid evidence references")
        chapters.append(
            {
                "title": expected.title,
                "speaker": expected.speakers[0],
                "text": item["text"].strip(),
                "evidence_ids": ids,
            }
        )
    return chapters, synthesis


def _assemble(segments: list[bytes]) -> tuple[bytes, int]:
    with tempfile.TemporaryDirectory(prefix="papercast-audio-") as directory:
        root = Path(directory)
        paths = []
        for index, audio in enumerate(segments):
            path = root / f"segment-{index}.mp3"
            path.write_bytes(audio)
            paths.append(path)
        manifest = root / "segments.txt"
        manifest.write_text(
            "".join(f"file '{path.as_posix()}'\n" for path in paths), encoding="utf-8"
        )
        output = root / "episode.mp3"
        subprocess.run(  # noqa: S603 - generated local paths
            [
                _required_executable("ffmpeg"),
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(manifest),
                "-c:a",
                "libmp3lame",
                "-b:a",
                "128k",
                str(output),
            ],
            check=True,
            capture_output=True,
        )
        probe = subprocess.run(  # noqa: S603 - generated local output
            [
                _required_executable("ffprobe"),
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=nw=1:nk=1",
                str(output),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        audio, duration_ms = output.read_bytes(), max(1, round(float(probe.stdout.strip()) * 1000))
    if not audio.startswith(b"ID3"):
        raise RuntimeError("ffmpeg did not produce an MP3")
    return audio, duration_ms


def process_job(db: Session, job: EpisodeJob, storage: Storage, settings: Settings) -> None:
    try:
        if job.status == JobStatus.PROCESSING.value:
            config = EpisodeConfig(
                format=EpisodeFormat(job.format),
                role=Role(job.role) if job.role else None,
                target_minutes=job.target_minutes,
                review_required=job.review_required,
            )
            documents = acquire_and_extract(db, job, storage, settings)
            _persist_stage(
                db,
                job,
                Stage.ACQUIRE,
                {
                    "schema_version": "1",
                    "sources": [
                        {"id": item.source_id, "arxiv_id": item.arxiv_id} for item in documents
                    ],
                },
                storage,
            )
            _persist_stage(
                db,
                job,
                Stage.EXTRACT,
                {
                    "schema_version": "1",
                    "documents": [
                        {"source_id": item.source_id, "pages": len(item.pages)}
                        for item in documents
                    ],
                },
                storage,
            )
            evidence = _evidence(documents)
            _persist_stage(db, job, Stage.BUILD_EVIDENCE, {"evidence": evidence}, storage)
            if settings.llm_provider == "fake":
                chapters, synthesis = _fake_chapters(config), {"provider": "fake"}
            else:
                if not documents:
                    raise SourceUnreadableError("a real LLM run requires at least one arXiv source")
                chapters, synthesis = _real_chapters(settings, config, documents, evidence)
            _persist_stage(db, job, Stage.SYNTHESIZE, synthesis, storage)
            _persist_stage(
                db, job, Stage.OUTLINE, build_outline(config).model_dump(mode="json"), storage
            )
            script = "\n\n".join(
                f"## {chapter['title']}\n\n{chapter['text']}" for chapter in chapters
            )
            revision = ScriptRevision(
                job_id=job.id, revision_number=1, chapters=chapters, rendered_text=script
            )
            db.add(revision)
            db.commit()
            _persist_stage(db, job, Stage.WRITE_SCRIPT, {"revision_id": revision.id}, storage)
            _persist_stage(db, job, Stage.VERIFY_SCRIPT, {"issues": []}, storage)
            if job.review_required:
                job.status, job.current_stage, job.lease_owner, job.lease_expires_at = (
                    JobStatus.AWAITING_REVIEW.value,
                    Stage.WAIT_FOR_REVIEW.value,
                    None,
                    None,
                )
                db.commit()
                return
            revision.status, revision.approved_at, job.status = (
                "approved",
                datetime.now(UTC),
                JobStatus.PROCESSING_AUDIO.value,
            )
            db.commit()
        revision = db.scalar(
            select(ScriptRevision)
            .where(ScriptRevision.job_id == job.id, ScriptRevision.status == "approved")
            .order_by(ScriptRevision.revision_number.desc())
        )
        if revision is None:
            raise RuntimeError("approved script revision is required")
        _persist_stage(db, job, Stage.SEGMENT_SCRIPT, {"segments": len(revision.chapters)}, storage)
        if settings.tts_provider == "fake":
            media, duration_ms, provider = _fake_mp3(), 2000, "fake"
        else:
            segments = [
                synthesize_mp3(
                    settings=settings, text=str(chapter["text"]), speaker=str(chapter["speaker"])
                )
                for chapter in revision.chapters
            ]
            media, duration_ms = _assemble(segments)
            provider = settings.tts_provider
        key = f"users/{job.owner_id}/episodes/{job.id}/episode.mp3"
        storage.put(key, media, "audio/mpeg")
        _persist_stage(db, job, Stage.GENERATE_SPEECH, {"provider": provider}, storage)
        _persist_stage(
            db,
            job,
            Stage.ASSEMBLE_AUDIO,
            {"bytes": len(media), "duration_ms": duration_ms},
            storage,
        )
        episode = db.scalar(select(Episode).where(Episode.job_id == job.id))
        if episode is None:
            episode = Episode(
                owner_id=job.owner_id,
                job_id=job.id,
                title=job.title,
                description="A private Papercast learning episode.",
                script_revision_id=revision.id,
                media_object_key=key,
                media_bytes=len(media),
                duration_milliseconds=duration_ms,
                chapters=revision.chapters,
            )
            db.add(episode)
            db.flush()
        _persist_stage(db, job, Stage.PUBLISH, {"episode_id": episode.id}, storage)
        job.status, job.lease_owner, job.lease_expires_at = JobStatus.COMPLETED.value, None, None
        db.commit()
    except Exception as exc:
        logger.exception("pipeline failed for job=%s at stage=%s", job.id, job.current_stage)
        db.rollback()
        job.status, job.error_code = (
            JobStatus.FAILED.value,
            "SOURCE_UNREADABLE" if isinstance(exc, SourceUnreadableError) else "PIPELINE_FAILED",
        )
        job.error_detail, job.lease_owner, job.lease_expires_at = (
            "Processing failed; completed durable stages were preserved.",
            None,
            None,
        )
        db.commit()
        raise RuntimeError(f"job {job.id} failed") from exc
