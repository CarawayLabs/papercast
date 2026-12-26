import argparse
import socket
import time
import uuid

from papercast.config import get_settings
from papercast.db.base import SessionLocal
from papercast.pipeline.orchestrator import claim_job, process_job
from papercast.providers.storage import build_storage


def run(*, drain: bool, max_runtime_seconds: int) -> int:
    settings = get_settings()
    storage = build_storage(settings)
    worker_id = f"{socket.gethostname()}-{uuid.uuid4()}"
    deadline = time.monotonic() + max_runtime_seconds
    processed = 0
    while time.monotonic() < deadline - 10:
        with SessionLocal() as db:
            job = claim_job(db, worker_id, settings)
            if job is None:
                if drain:
                    break
                time.sleep(2)
                continue
            process_job(db, job, storage, settings)
            processed += 1
    return processed


def main() -> None:
    parser = argparse.ArgumentParser(description="Advance durable Papercast jobs")
    parser.add_argument("--drain", action="store_true")
    parser.add_argument("--max-runtime-seconds", type=int, default=None)
    args = parser.parse_args()
    settings = get_settings()
    count = run(
        drain=args.drain,
        max_runtime_seconds=args.max_runtime_seconds or settings.worker_max_runtime_seconds,
    )
    print(f"processed_jobs={count}")


if __name__ == "__main__":
    main()
