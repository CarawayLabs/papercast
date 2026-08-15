# Papercast Architecture

**Version:** 1.0  
**Status:** Normative MVP architecture  
**Date:** August 15, 2026  
**Companion specification:** [`spec.md`](./spec.md)

## 1. Purpose and authority

This document defines how Papercast must be built. It translates the approved Product Brief and PRD into stable component boundaries, data contracts, runtime behavior, and deployment decisions.

For implementation conflicts, use this order of precedence:

1. `spec.md` acceptance criteria and externally observable behavior.
2. This architecture document.
3. `papercast-prd.md`.
4. `papercast-product-brief.md`.

Do not change a confirmed product constraint merely to simplify implementation. Record necessary architectural deviations in an Architecture Decision Record under `docs/adr/` and update both this document and `spec.md` in the same change.

## 2. Architectural goals

- Complete normal jobs within one hour, including a scheduler delay of up to 15 minutes.
- Minimize idle compute cost for fewer than 10 users.
- Support one personal user first while enforcing per-user ownership from the first migration.
- Make every expensive pipeline stage durable, idempotent, retryable, and observable.
- Keep important generated claims traceable to a paper, page, and section when available.
- Allow LLM, parser, object-storage, email, and TTS providers to be replaced through narrow adapters.
- Keep the local system fully testable without paid APIs.
- Deliver a browser learning space and standards-compatible private podcast feed.

## 3. Architecture style

Papercast is a **modular monolith with an asynchronous worker**.

It has one repository and one deployable application image with two entry points:

- `web`: FastAPI application serving HTML, JSON endpoints, authentication, feeds, and protected media redirects.
- `worker`: scheduled command that claims queued work, advances durable stages, and exits when the queue is drained or its runtime budget is reached.

PostgreSQL is the system of record and durable job coordinator. DigitalOcean Spaces is the durable blob store. There is no Redis, RabbitMQ, Kubernetes, separate frontend application, or microservice network in MVP.

```mermaid
flowchart LR
    U["Browser user"] --> W["FastAPI web application"]
    P["Podcast client"] --> W
    W --> DB[("PostgreSQL")]
    W --> S[("S3-compatible object storage")]
    W --> M["Email adapter"]
    CRON["15-minute scheduler"] --> WK["Papercast worker"]
    WK --> DB
    WK --> S
    WK --> AX["arXiv API"]
    WK --> LLM["LLM adapter"]
    WK --> TTS["TTS adapter"]
    WK --> FF["FFmpeg"]
```

## 4. Technology decisions

| Area | Decision |
|---|---|
| Language | Python 3.12 |
| Dependency management | `uv` with committed lockfile |
| Web/API | FastAPI, Pydantic, Starlette sessions/middleware |
| HTML UI | Jinja2 templates, HTMX for partial updates, vanilla CSS |
| Database | PostgreSQL 16+, SQLAlchemy 2.x, Alembic |
| Queue | PostgreSQL rows claimed transactionally with `FOR UPDATE SKIP LOCKED` |
| HTTP client | `httpx` |
| Object storage | S3-compatible adapter; MinIO locally, DigitalOcean Spaces in hosted environments |
| PDF extraction | PyMuPDF primary; GROBID adapter as structural fallback |
| LLM | OpenAI Responses API adapter using schema-constrained structured outputs; deterministic fake in tests |
| TTS | OpenAI, ElevenLabs, and Azure adapters; deterministic WAV/MP3 fake in tests |
| Audio | FFmpeg and `ffprobe` |
| Authentication | Invitation-only, passwordless email link, secure cookie session |
| Testing | pytest, pytest-asyncio, HTTPX/FastAPI test client, Playwright for critical browser flows |
| Quality | Ruff, Pyright strict for application code, pytest with coverage |
| Deployment | Docker image, DigitalOcean App Platform web service and scheduled job |

The current official OpenAI documentation lists GPT-5.6 Terra as a balanced model, supports it through the Responses API, and supports structured outputs. The concrete model remains environment configuration so a current supported replacement can be selected without changing domain logic. The TTS adapter uses the Audio Speech endpoint when OpenAI TTS is configured. See [GPT-5.6 Terra](https://developers.openai.com/api/docs/models/gpt-5.6-terra), [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs), and [TTS-1](https://developers.openai.com/api/docs/models/tts-1).

## 5. Repository layout

The implementing agent must create this structure unless an existing repository convention requires a documented adjustment:

```text
papercast/
  pyproject.toml
  uv.lock
  README.md
  Architecture.md
  spec.md
  .env.example
  .gitignore
  Dockerfile
  docker-compose.yml
  alembic.ini
  alembic/
  src/papercast/
    __init__.py
    config.py
    logging.py
    main.py
    worker.py
    domain/
      enums.py
      schemas.py
      errors.py
    db/
      base.py
      models.py
      repositories/
    api/
      dependencies.py
      routes/
        auth.py
        jobs.py
        sources.py
        episodes.py
        feeds.py
        admin.py
    services/
      auth.py
      invitations.py
      uploads.py
      feeds.py
      episodes.py
      cost.py
    pipeline/
      orchestrator.py
      contracts.py
      stages/
        acquire.py
        extract.py
        evidence.py
        synthesize.py
        outline.py
        script.py
        verify.py
        segment.py
        speech.py
        assemble.py
        publish.py
    providers/
      storage/
      parsers/
      llm/
      tts/
      email/
    prompts/
      evidence/
      synthesis/
      formats/
      verification/
    templates/
    static/
  tests/
    unit/
    integration/
    contract/
    e2e/
    fixtures/
  evals/
    datasets/
    graders/
    reports/
  infra/
    digitalocean/
      app.yaml
  scripts/
    dev.ps1
    check.ps1
    worker-once.ps1
    deploy.ps1
    status.ps1
  docs/
    adr/
```

Domain and pipeline modules may not import FastAPI. Provider modules may not contain user-interface or job-transition logic.

## 6. Domain model

Use UUIDv7 identifiers when the selected UUID library supports them reliably; otherwise use UUIDv4. All timestamps are timezone-aware UTC.

### 6.1 Core tables

#### `users`

- `id`, `email` unique, `status`, `is_admin`
- `feed_token_hash`, `feed_token_version`, `feed_rotated_at`
- preferences JSONB
- created/updated timestamps

#### `invitations`

- `id`, `email`, `token_hash`, `expires_at`, `accepted_at`, `invited_by_user_id`

#### `login_tokens`

- `id`, `user_id`, `token_hash`, `expires_at`, `consumed_at`

#### `sources`

- `id`, `owner_id`, `source_type`
- arXiv ID/version and canonical URL when applicable
- title, authors JSONB, abstract, published date
- object key, checksum, MIME type, byte size, page count
- extraction status, quality score, warnings JSONB
- created/updated timestamps

Duplicate checksums warn but do not force cross-user deduplication. A user may reuse an existing owned source in later jobs.

#### `episode_jobs`

- `id`, `owner_id`, title
- format, role, target minutes, review required
- status, current stage
- priority, attempts, available at
- lease owner, lease expires at, heartbeat at
- warning/error code and safe error detail
- estimated/actual cost in integer micros of USD
- created/started/review-ready/completed timestamps
- optimistic-lock version

#### `job_sources`

- `job_id`, `source_id`, ordinal; unique by job/source and job/ordinal

#### `stage_runs`

- `id`, `job_id`, stage, attempt, status
- input fingerprint, artifact key, output schema version
- provider/model, usage JSONB, estimated cost micros
- started/completed timestamps, error category/detail

The pair `(job_id, stage, input_fingerprint)` must prevent duplicate successful stage work.

#### `evidence_records`

- `id`, `job_id`, `source_id`, type
- normalized claim/content
- page start/end, section, source quote limited to a short evidence excerpt
- confidence, verification status, metadata JSONB

#### `syntheses`

- `id`, `job_id`, schema version, structured content JSONB, artifact key

#### `script_revisions`

- `id`, `job_id`, revision number, status
- structured chapters JSONB, rendered Markdown/text artifact key
- generation reason, approved by, approved at, created at

#### `audio_segments`

- `id`, `job_id`, `script_revision_id`, chapter index, segment index
- speaker/voice, text checksum, provider/model
- object key, duration milliseconds, status, attempts, cost micros

#### `episodes`

- `id`, `owner_id`, `job_id`, slug, title, description
- script revision ID, media object key, duration milliseconds
- chapters JSONB, artwork object key optional
- publication status and published at
- created/updated timestamps

#### `usage_records`

- `id`, `owner_id`, `job_id`, stage
- provider, model, unit type, input quantity, output quantity
- estimated cost micros, latency milliseconds, created at

### 6.2 Ownership rule

Every repository query for a private entity requires `owner_id`. Do not load by resource ID alone and then check ownership in the template or browser. Administrative cross-user access must use a separate explicit repository method and generate an audit log.

## 7. Job and stage state machines

### 7.1 Job states

```text
DRAFT
  -> QUEUED
  -> PROCESSING
  -> AWAITING_REVIEW        when review is enabled
  -> QUEUED_FOR_AUDIO       after approval or when review is disabled
  -> PROCESSING_AUDIO
  -> PUBLISHING
  -> COMPLETED
```

From nonterminal processing states, a job may move to `FAILED` or `CANCELLED`. A recoverable `FAILED` job may return to the last safe queued state through an explicit retry action. `COMPLETED` and `CANCELLED` are terminal except for creating a new regeneration job.

### 7.2 Ordered stages

1. `ACQUIRE`
2. `EXTRACT`
3. `BUILD_EVIDENCE`
4. `SYNTHESIZE`
5. `OUTLINE`
6. `WRITE_SCRIPT`
7. `VERIFY_SCRIPT`
8. `WAIT_FOR_REVIEW` when enabled
9. `SEGMENT_SCRIPT`
10. `GENERATE_SPEECH`
11. `ASSEMBLE_AUDIO`
12. `PUBLISH`

Each stage accepts a versioned Pydantic input and produces a versioned Pydantic result plus optional object artifacts. Stage output is committed before the job advances. A process crash must repeat at most the incomplete stage.

### 7.3 Claiming and leases

- Claim the oldest eligible job using `SELECT ... FOR UPDATE SKIP LOCKED`.
- Set a unique worker ID and lease expiry in the claim transaction.
- Refresh the heartbeat during long stages.
- A worker may reclaim an expired lease.
- Default maximum attempts per stage: 3.
- Retry delays: 30 seconds, 2 minutes, then 10 minutes, with jitter.
- Authentication, validation, or unsupported-input failures are not automatically retried.
- Provider timeouts, rate limits, and transient storage/network failures are retryable.

## 8. Pipeline contracts

### 8.1 Acquisition

- Resolve arXiv IDs and retrieve official metadata through the arXiv API.
- Download PDFs with bounded size, timeouts, content validation, and a clear user agent.
- Uploaded PDFs go directly to a private object key using a presigned upload flow.
- Validate the PDF signature, size, page count, and password protection.
- Enforce 10 sources, 100 MB per uploaded PDF, and approximately 500 total pages.

### 8.2 Extraction

Primary output is `ExtractedDocumentV1` containing page text, ordered blocks, detected headings, references, and quality signals. PyMuPDF is primary. GROBID is attempted when the quality threshold fails and the service is configured. If neither produces usable text, stop with `SOURCE_UNREADABLE`.

### 8.3 Evidence and synthesis

The LLM receives bounded extracted sections, not an unrestricted concatenation of every PDF. It returns Pydantic-validated structured output. Evidence IDs are generated by Papercast and must point to stored source locations.

The synthesis stage operates on per-paper evidence packs. It explicitly models agreements, disagreements, methodological differences, limitations, and unknowns. A single-paper job still produces a synthesis object.

### 8.4 Outline and format strategy

All formats implement one `FormatStrategy` contract:

```python
class FormatStrategy(Protocol):
    format_id: EpisodeFormat

    def build_outline_request(
        self, context: SynthesisV1, config: EpisodeConfig
    ) -> OutlineRequest: ...
    def validate_outline(self, outline: EpisodeOutlineV1) -> list[QualityIssue]: ...
```

Required strategies are `seminar`, `quick_briefing`, `lecture`, `journal_club`, `role_lens`, and `panel`. Seminar is the default. Role Lens requires `researcher`, `software_engineer`, or `product_manager`. Panel uses stable roles `researcher`, `engineer`, `product_manager`, and `skeptic`.

### 8.5 Script and verification

Script generation produces chapters, speaker turns, narration text, companion notes, and evidence references. It always writes English output. The verification stage checks claim support, numbers/units, limitations, causal language, multi-paper attribution, and requested format. Critical issues trigger targeted regeneration once, then require review or fail safely.

No provider-generated identifier may be trusted as evidence provenance unless Papercast validates it against the stage input.

### 8.6 Speech and assembly

Speech segments are bounded by provider limits and natural chapter/paragraph boundaries. Segment identity is the hash of normalized text plus provider, model, voice, and audio settings, enabling safe reuse.

FFmpeg assembles segments, normalizes loudness, and emits an MP3 suitable for podcast enclosures. `ffprobe` validates duration, codec, channels, and nonzero audio. Panel episodes map each role to one stable voice.

## 9. Provider interfaces

### 9.1 LLM

```python
class LlmProvider(Protocol):
    async def generate_structured(
        self,
        *,
        operation: str,
        instructions: str,
        input_text: str,
        output_type: type[T],
        model: str,
        reasoning_effort: str | None,
    ) -> ProviderResult[T]: ...
```

Implement `OpenAiLlmProvider` and `FakeLlmProvider`. Default model configuration is `gpt-5.6-terra`; model assignments for extraction support, synthesis, writing, and verification are separate environment values.

### 9.2 TTS

```python
class TtsProvider(Protocol):
    async def synthesize(self, request: SpeechRequest) -> SpeechResult: ...
```

Implement OpenAI, ElevenLabs, Azure, and fake providers. The application must start when only one real provider is configured. Missing credentials disable that provider and produce a clear admin health result; they do not break unrelated tests.

### 9.3 Storage

The storage interface supports put, get, delete, head, presigned upload, and presigned download. All durable object keys are generated server-side:

```text
users/{owner_uuid}/sources/{source_uuid}/original.pdf
users/{owner_uuid}/jobs/{job_uuid}/stages/{stage}/{fingerprint}.json
users/{owner_uuid}/jobs/{job_uuid}/scripts/{revision}.json
users/{owner_uuid}/jobs/{job_uuid}/audio/segments/{segment_uuid}.mp3
users/{owner_uuid}/episodes/{episode_uuid}/episode.mp3
```

Buckets are private. Never place email addresses or feed tokens in object keys.

## 10. Web routes and API surface

The HTML UI is primary. JSON responses are used for HTMX, automated tests, and future clients. All private routes require a session.

| Method and route | Purpose |
|---|---|
| `GET /health/live` | Process liveness; no dependency checks |
| `GET /health/ready` | Database/storage readiness and configured-provider summary |
| `GET,POST /auth/login` | Request passwordless link |
| `GET /auth/callback` | Consume one-time token and establish session |
| `POST /auth/logout` | End session |
| `GET /` | User dashboard/library |
| `GET,POST /jobs/new` | Create and validate an episode request |
| `GET /jobs/{id}` | Job progress and warnings |
| `POST /jobs/{id}/cancel` | Cancel eligible job |
| `POST /jobs/{id}/retry` | Retry recoverable failure |
| `GET,POST /jobs/{id}/review` | Edit/review script |
| `POST /jobs/{id}/approve` | Approve exact script revision |
| `POST /jobs/{id}/regenerate` | Targeted script regeneration |
| `POST /uploads/presign` | Create an owned PDF upload authorization |
| `POST /uploads/complete` | Validate and register uploaded object |
| `GET /episodes/{id}` | Learning space |
| `POST /episodes/{id}/feed-status` | Add/remove from feed |
| `DELETE /episodes/{id}` | Schedule deletion |
| `GET /feeds/{token}/rss.xml` | Private RSS feed |
| `GET /feeds/{token}/episodes/{episode_id}.mp3` | Validate token and redirect to short-lived object URL |
| `POST /settings/feed/rotate` | Rotate feed token |
| `GET /admin/jobs` | Explicit admin-only diagnostics |

State-changing form routes require CSRF protection. Rate-limit login-link requests, feed token failures, uploads, and job creation.

## 11. Authentication and feed security

- Bootstrap the first administrator from `PAPERCAST_BOOTSTRAP_ADMIN_EMAIL` through an idempotent command.
- Only invited active emails may request a login link.
- Login and invitation tokens are random, single-use, hashed in the database, and expire within 15 minutes and 7 days respectively.
- Sessions use signed, `HttpOnly`, `Secure`, `SameSite=Lax` cookies with rotation after login.
- Feed tokens contain at least 256 bits of randomness. Store only a keyed hash.
- A feed request looks up the hash in constant-time-capable code and returns `404`, not an account-disclosing error, when invalid.
- Feed rotation immediately invalidates the previous feed and media proxy URLs.
- Spaces objects stay private. The media endpoint issues a short-lived presigned redirect only after validating the feed token and episode ownership/publication state.
- Never log raw login, invitation, session, feed, or object-presign tokens.

## 12. UI architecture

Use server-rendered Jinja2 pages with progressive HTMX enhancement. Core actions must work with ordinary form submissions where practical. Do not introduce a Node-based SPA or duplicate domain logic in JavaScript.

Required pages:

- Login and invalid/expired-link state.
- Library/dashboard.
- New episode wizard with source validation and preflight.
- Job progress.
- Script review/editor.
- Episode learning space.
- Settings with feed subscription/rotation.
- Small admin diagnostics view.

Follow accessible semantic HTML, visible focus, keyboard operation, labeled controls, useful empty states, and non-color-only status indicators.

## 13. Configuration

All configuration is validated at startup with Pydantic Settings. `.env.example` must document values without secrets.

Required categories:

- Environment, base URL, secret key, log level.
- PostgreSQL URL.
- S3 endpoint, region, bucket, access key, and secret.
- SMTP sender/host credentials or development console-mail mode.
- OpenAI key and per-stage model names.
- Optional ElevenLabs and Azure TTS credentials/models.
- Selected TTS provider and voice mapping.
- GROBID URL and fallback enabled flag.
- Upload limits, duration limits, scheduler interval assumption, lease duration, retry limits.
- Cost-warning threshold; `null` means collect data without warning.

Production startup fails if the secret key, database, object storage, email delivery, or selected providers are missing. Test and development profiles use explicit fakes, never silent production fallbacks.

## 14. Observability and cost

- Emit structured JSON logs in hosted environments and readable logs locally.
- Include request ID, job ID, stage, attempt, and provider request ID where available.
- Exclude source text, script text, email addresses, and secrets from normal logs.
- Persist stage durations, token/character usage, estimated cost, retries, and final status.
- Expose admin summaries for queue depth, stale leases, failures, latency percentiles, and spend by provider/model.
- OpenTelemetry may be added later; it is not required for MVP acceptance.

## 15. Deployment

### Local

Docker Compose provides PostgreSQL, MinIO, GROBID, and a mail-capture service. The web application and one-shot worker may run through `uv` or containers. Fake providers make a complete local episode possible without network credentials.

### DigitalOcean

One App Platform specification defines:

- A scale-to-zero web service.
- A scheduled job running every 15 minutes.
- Environment secrets/references.
- Connection to PostgreSQL and Spaces.

The scheduled command is:

```text
python -m papercast.worker --drain --max-runtime-seconds 3300
```

The worker stops accepting new jobs before its time budget expires and releases or safely expires any lease it cannot finish. Database migrations run as an explicit pre-deploy job. Do not run competing automatic migrations in every web/worker process.

## 16. Testing strategy

- **Unit:** domain validation, state transitions, format strategies, cost calculations, token hashing, segmentation, quality rules.
- **Integration:** PostgreSQL repositories/claiming, migrations, MinIO storage, feed generation, auth tokens, FFmpeg assembly.
- **Provider contract:** recorded/synthetic fixtures validate each adapter's normalization and error mapping without routine paid calls.
- **End-to-end:** browser submit, progress, review, approval, learning space, feed subscription, media download, feed rotation, and ownership isolation.
- **Evaluation:** representative papers score fidelity, provenance, educational quality, format compliance, duration, pronunciation, and cost.

No test suite may require live paid APIs by default. Live smoke tests use explicit markers and environment credentials.

## 17. Failure boundaries

- Provider and infrastructure errors map to stable internal error categories.
- User-visible messages do not expose stack traces or provider secrets.
- Store artifacts before stage transition.
- Publication failure never destroys completed audio.
- A script edit invalidates only segmentation, speech, assembly, and publication outputs.
- Changing source content invalidates every downstream stage.
- Changing format or duration invalidates outline and every downstream stage.
- Changing only a voice invalidates speech, assembly, and publication.

## 18. Explicitly rejected MVP alternatives

- Microservices or Kubernetes.
- A React/Next.js frontend.
- An always-running Redis/Celery stack.
- Local filesystem as durable storage.
- Direct public Spaces objects.
- One giant prompt over concatenated PDFs.
- One unsegmented TTS request for an entire episode.
- Provider-specific objects leaking into domain models.
- Global resources without `owner_id` because the first deployment has one user.

## 19. Architecture completion criteria

The architecture is correctly implemented only when:

- A clean local checkout can run the entire fake-provider path.
- Database migrations build the full schema from zero.
- Two workers cannot process the same job/stage concurrently.
- A crash can resume from the last durable stage.
- All six formats share evidence/synthesis and use separate strategies.
- Review and automatic paths both publish valid audio.
- A second user is isolated by repository and route tests.
- Feed rotation invalidates the old feed and media proxy URLs.
- Web compute can sleep without losing jobs or stored content.
- No required acceptance test depends on a live paid API.

