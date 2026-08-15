# Papercast implementation plan

This plan implements the approved `spec.md` work packages in dependency order. The `stage` branch is the integration branch; pull requests run the complete quality gate. Merges to `main` additionally deploy the already-provisioned DigitalOcean App Platform application.

## Delivery sequence

1. **WP-0 Foundation** — Python 3.12/uv package, FastAPI entry points, typed settings, logging, Docker Compose, CI, and quality scripts.
2. **WP-1 Persistence and identity** — Alembic schema, owner-scoped repositories, invitation-only magic links, CSRF/session protection, private S3 storage, PDF upload validation, and isolation tests.
3. **WP-2 Durable orchestration** — source acquisition/extraction, job state machine, PostgreSQL `SKIP LOCKED` claims, leases, retries, invalidation, and progress views.
4. **WP-3 Seminar slice** — evidence through publication, script review, deterministic fake speech, MP3 assembly, learning space, tokenized RSS, and protected media.
5. **WP-4 Complete formats** — six distinct outline strategies, role validation/variation, panel voices, and duration policies.
6. **WP-5 Providers/evaluation** — real provider adapters behind contracts, normalized usage/cost telemetry, bounded live smoke tests, and bake-off reports.
7. **WP-6 Hardening/release** — deletion/recovery, regeneration, diagnostics, accessibility/security tests, runbooks, and production verification.

## Branch and deployment contract

- `stage`: local/integration development. CI runs checks; it never changes DigitalOcean.
- Pull request to `main`: CI runs the same checks and validates the App Platform spec.
- Push/merge to `main`: after checks, GitHub Actions updates the existing app identified by the protected `DO_APP_ID` secret and waits for deployment completion.
- Infrastructure provisioning is an explicit operator action. CI updates an app but never creates PostgreSQL, Spaces, or an App Platform app.
- Production secrets live in DigitalOcean encrypted environment variables or GitHub Actions secrets, never in Git.

## Release gates

Each checkbox in `implementation-status.md` requires test evidence. Production promotion also requires migration-from-zero, two-user isolation, queue lease/concurrency, valid MP3/RSS, backup/restore rehearsal, and manual confirmation in two named podcast clients.

