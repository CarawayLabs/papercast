$ErrorActionPreference = 'Stop'
docker compose up -d postgres minio minio-init mailpit
uv sync --frozen
uv run alembic upgrade head
uv run python -m papercast.cli bootstrap-admin
Write-Host 'Run: uv run uvicorn papercast.main:app --reload'
Write-Host 'Mail capture: http://localhost:8025  MinIO: http://localhost:9001'

