FROM ghcr.io/astral-sh/uv:0.8.11 AS uv
FROM python:3.12-slim AS builder
COPY --from=uv /uv /uvx /bin/
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev

FROM python:3.12-slim AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg curl && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 papercast
WORKDIR /app
COPY --from=builder --chown=papercast:papercast /app/.venv /app/.venv
COPY --chown=papercast:papercast src ./src
COPY --chown=papercast:papercast alembic alembic
COPY --chown=papercast:papercast alembic.ini ./
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src PYTHONUNBUFFERED=1
USER papercast
EXPOSE 8080
CMD ["sh", "-c", "uvicorn papercast.main:app --host 0.0.0.0 --port ${PORT:-8080}"]

