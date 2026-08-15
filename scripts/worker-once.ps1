$ErrorActionPreference = 'Stop'
uv run python -m papercast.worker --drain --max-runtime-seconds 3300

