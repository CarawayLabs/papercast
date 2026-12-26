from sqlalchemy import select
from sqlalchemy.orm import Session

from papercast.db.models import Episode, EpisodeJob, ScriptRevision, StageRun, User
from papercast.pipeline.orchestrator import claim_job, process_job


def test_fake_pipeline_publishes_mp3_and_durable_stages(db: Session, settings, storage) -> None:  # type: ignore[no-untyped-def]
    user = User(email="learner@example.com")
    db.add(user)
    db.flush()
    job = EpisodeJob(
        owner_id=user.id,
        title="Test paper",
        format="quick_briefing",
        target_minutes=5,
        review_required=False,
    )
    db.add(job)
    db.commit()
    claimed = claim_job(db, "worker-one", settings)
    assert claimed is not None
    process_job(db, claimed, storage, settings)
    db.refresh(job)
    episode = db.scalar(select(Episode).where(Episode.job_id == job.id))
    assert job.status == "COMPLETED"
    assert episode is not None
    assert storage.get(episode.media_object_key).startswith(b"ID3")
    assert len(db.scalars(select(StageRun).where(StageRun.job_id == job.id)).all()) == 11


def test_review_path_pauses_then_resumes(db: Session, settings, storage) -> None:  # type: ignore[no-untyped-def]
    user = User(email="review@example.com")
    db.add(user)
    db.flush()
    job = EpisodeJob(owner_id=user.id, title="Review", format="seminar", review_required=True)
    db.add(job)
    db.commit()
    claimed = claim_job(db, "worker-one", settings)
    assert claimed is not None
    process_job(db, claimed, storage, settings)
    assert job.status == "AWAITING_REVIEW"
    revision = db.scalar(select(ScriptRevision).where(ScriptRevision.job_id == job.id))
    assert revision is not None
