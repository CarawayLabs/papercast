$ErrorActionPreference = 'Stop'
uv lock --check
uv run ruff format --check .
uv run ruff check .
uv run pyright
$testDatabase = Join-Path $env:TEMP ("papercast-migration-" + [guid]::NewGuid().ToString() + ".db")
try {
  $env:PAPERCAST_ENV = 'test'
  $env:PAPERCAST_DATABASE_URL = 'sqlite:///' + $testDatabase.Replace('\', '/')
  uv run alembic upgrade head
} finally {
  Remove-Item -LiteralPath $testDatabase -ErrorAction SilentlyContinue
  Remove-Item Env:PAPERCAST_DATABASE_URL -ErrorAction SilentlyContinue
  Remove-Item Env:PAPERCAST_ENV -ErrorAction SilentlyContinue
}
uv run pytest

