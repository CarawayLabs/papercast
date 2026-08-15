# Papercast

Papercast turns one to ten scientific papers into a private, evidence-grounded educational podcast and browser learning space. This repository follows the normative contracts in [`spec.md`](spec.md) and [`Architecture.md`](Architecture.md).

## Local fake-provider demo

Prerequisites: Python 3.12, `uv`, Docker Desktop, and FFmpeg.

1. Copy `.env.example` to `.env`, set a long local `PAPERCAST_SECRET_KEY`, and set `PAPERCAST_BOOTSTRAP_ADMIN_EMAIL` to your email. Keep the fake LLM/TTS settings.
2. Run `./scripts/dev.ps1`. This starts PostgreSQL, MinIO, and Mailpit, applies migrations, and creates the admin.
3. Start the web app with `uv run uvicorn papercast.main:app --reload`.
4. Visit <http://localhost:8000/auth/login>. Read the magic link at <http://localhost:8025>.
5. Create an episode, then run `./scripts/worker-once.ps1`. If review is enabled, approve the script and run the worker again.

The UI is at port 8000, Mailpit at 8025, and the MinIO console at 9001. GROBID is optional locally: `docker compose --profile grobid up -d grobid`.

## Quality gate

Run `./scripts/check.ps1`. It checks the lockfile, formatting, lint, strict type analysis, a migration from an empty database, tests, and coverage.

## Branching and CI/CD

- Develop and integrate on `stage`; CI runs on pushes and pull requests.
- Merge an accepted pull request to `main` to trigger production deployment.
- The production workflow requires GitHub environment secrets `DIGITALOCEAN_ACCESS_TOKEN` and `DO_APP_ID`.
- Initial infrastructure is intentionally manual because it creates billable resources. `./scripts/deploy.ps1` validates only. To provision, copy `infra/digitalocean/app.yaml` to the gitignored `app.production.yaml`, replace every `REQUIRED_SET_IN_DIGITALOCEAN` value, then run `./scripts/deploy.ps1 -Provision -ConfiguredSpec infra/digitalocean/app.production.yaml`. It requires an exact confirmation before creating the app/database in DigitalOcean project `399a78ec-ed89-42a8-97db-17d5d205c753`.

Before provisioning, create a private DigitalOcean Spaces bucket and populate the app's encrypted runtime variables for `PAPERCAST_SECRET_KEY`, Spaces endpoint/bucket/key/secret, SMTP credentials, and selected provider credentials. Never commit the resulting encrypted live spec.

The app spec requests App Platform Inactivity Sleep after 30 minutes. As of August 2026 this is a private-preview feature and must first be enabled for the DigitalOcean account; remove `inactivity_sleep` and accept one continuously billed web instance if access is unavailable.

## Production runtime

The Docker image runs as UID 10001. App Platform runs the web component, an Alembic pre-deploy job, and a worker scheduled every 15 minutes. PostgreSQL and Spaces are the only durable stores. The service's liveness and readiness endpoints are `/health/live` and `/health/ready`.

Operations and security procedures are in [`docs/runbooks/operations.md`](docs/runbooks/operations.md).
