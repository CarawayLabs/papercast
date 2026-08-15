# Papercast MVP Implementation Specification

**Version:** 1.0  
**Status:** Approved implementation contract  
**Date:** August 15, 2026  
**Architecture:** [`Architecture.md`](./Architecture.md)  
**Product requirements:** [`papercast-prd.md`](./papercast-prd.md)

## 1. Instructions to the implementing AI agent

Implement the complete Papercast MVP described here. This file is a normative, testable specification rather than a suggestion list.

### Operating rules

1. Read this file and `Architecture.md` completely before editing code.
2. Inspect the existing repository and preserve compatible user work.
3. Create `implementation-status.md` at repository root from the checklist in Section 14. Update it after every work package.
4. Implement work packages in dependency order. A vertical slice may be demonstrated early, but the task is not complete until every MVP work package is accepted.
5. Use real domain logic with fake provider adapters for automated tests. Do not substitute hard-coded demo output for implemented behavior.
6. Do not require live paid APIs for the default test suite.
7. Do not leave `TODO`, `pass`, `NotImplementedError`, disabled tests, placeholder pages, or unimplemented routes in an accepted work package.
8. When an external credential or hosted resource is unavailable, finish the adapter and validate it with contract fixtures; document the exact live smoke-test command.
9. Make reasonable implementation choices inside the architecture. Only stop for user input if a choice would change a confirmed product behavior, incur an external purchase, or require destructive external action.
10. Run the full quality gate after each work package and before declaring completion.

### Completion report

The final agent report must include:

- Implemented work packages and acceptance evidence.
- Commands run and their results.
- Coverage summary.
- Database migration revision.
- Local run instructions.
- Hosted deployment readiness and missing external credentials/resources.
- Live provider tests run or explicitly not run.
- Remaining limitations, each tied to an out-of-scope item or a failed acceptance criterion.

## 2. Product contract

Papercast accepts one to 10 arXiv papers and/or uploaded PDFs, with a maximum of 100 MB per uploaded PDF and approximately 500 total pages. It generates an English educational episode in one of six formats, optionally pauses for script review, publishes a web learning space, and exposes the episode through an individual private RSS feed for offline podcast listening.

MVP includes:

- Single-paper teaching.
- Multi-paper synthesis.
- Polished segmented audio.
- Seminar, Quick Briefing, Lecture/Explainer, Journal Club, Role-Specific Lens, and Council/Panel.
- 45-minute default duration, duration presets, and a custom 5-90-minute target.
- Review-on and review-off workflows.
- Email-associated invitation-only accounts with individual libraries and feeds.
- Private-only content and tokenized feed access.
- Low-idle-cost DigitalOcean deployment artifacts.

MVP is not complete if any format is represented only by a label, prompt placeholder, or identical output template.

## 3. Required user stories and acceptance scenarios

### US-001 — Sign in by email

**As an invited user,** I can request a one-time login link so I can access my private library without a password.

Acceptance:

- Uninvited or inactive emails receive a neutral response and no session.
- A valid token is single-use and expires after 15 minutes.
- Successful login establishes a secure session and redirects to the library.
- Raw tokens never appear in persistent logs.
- Development console/mail-capture delivery is clearly marked nonproduction.

### US-002 — Create a source set

**As a user,** I can combine arXiv IDs/URLs and uploaded PDFs in one job.

Acceptance:

- Canonical arXiv ID and metadata are displayed before submission.
- PDF type, signature, size, password protection, and page count are validated.
- The UI blocks 11 sources, a 100 MB-plus upload, or more than approximately 500 total pages.
- Duplicate owned PDF checksum produces a warning and reuse option.
- Every registered source is owned by the current user.

### US-003 — Configure an episode

**As a user,** I can choose a format, duration, role when relevant, and review preference.

Acceptance:

- Defaults are Seminar, 45 minutes, and a clearly visible review-toggle value.
- Presets are 5, 15, 30, 45, 60, and 90 minutes.
- Custom values accept 5-90 inclusive and reject others.
- Role Lens requires researcher, software engineer, or product manager.
- A preflight page summarizes sources, format, duration, review behavior, and cost warning when configured.

### US-004 — Track asynchronous work

**As a user,** I can leave the request and later see accurate progress.

Acceptance:

- Submission durably records and queues the job before returning.
- The page shows queued, active stage, awaiting review, failed, cancelled, and completed states.
- Refreshing or losing the browser does not lose job progress.
- Recoverable failures can be retried from the last safe stage.
- Cancellation stops future stages and preserves diagnostic state.

### US-005 — Receive grounded teaching

**As a learner,** I receive an audio-first explanation grounded in the submitted sources.

Acceptance:

- Stored evidence includes source, page/section when available, type, and normalized content.
- Multi-paper output identifies supported agreements, disagreements, methodological differences, and limitations.
- Key script claims reference valid evidence IDs.
- The verifier detects an intentionally injected unsupported numerical claim in a fixture.
- Extraction and fidelity warnings are visible in the learning space.

### US-006 — Use every format

**As a user,** I can generate meaningfully different structures for all six MVP formats.

Acceptance:

- Seminar includes all ten required seminar sections.
- Quick Briefing prioritizes takeaway, importance, evidence, and caveat.
- Lecture builds prerequisites before advanced material.
- Journal Club emphasizes methods, assumptions, evidence quality, and discussion questions.
- Role Lens changes implications/emphasis for each allowed role without changing evidence.
- Panel contains stable researcher, engineer, product manager, and skeptic turns and does not invent unsupported conflict.
- Contract tests prove each strategy creates a distinct outline schema/section policy.

### US-007 — Review and approve a script

**As a user,** I can require approval before paid speech generation.

Acceptance:

- Review-enabled jobs stop after verified script creation.
- Editing creates a new immutable revision.
- Approval records the exact approved revision and queues audio.
- Targeted regeneration preserves extraction, evidence, and synthesis artifacts.
- Review-disabled jobs proceed to audio without manual action.

### US-008 — Listen and learn in the browser

**As a user,** I can open a completed episode as a learning space.

Acceptance:

- The page has a working audio player and download control.
- It shows chapters, script, sources, definitions, evidence/citations, and warnings.
- Claims link to the correct owned source and page/section metadata.
- Cost and processing details are visible to the owner but never placed in RSS.
- Keyboard navigation and accessible labels cover core controls.

### US-009 — Subscribe privately

**As a user,** I can subscribe to my feed in a podcast application and listen offline.

Acceptance:

- RSS is valid XML with podcast/channel metadata and MP3 enclosures.
- Enclosure length and MIME type match the stored object.
- The stable enclosure endpoint validates the feed token and redirects to a short-lived signed object URL.
- A completed published episode appears once and in deterministic order.
- Removing it from the feed does not delete it from the library.
- Rotating the feed token makes the prior RSS and media endpoints return `404`.
- Compatibility is manually confirmed in at least two named podcast clients before release.

### US-010 — Keep users isolated

**As a user,** I cannot access another user's sources, jobs, scripts, episodes, feeds, or media.

Acceptance:

- Route, repository, and feed tests cover two users.
- Guessing another UUID returns `404` or equivalent nondisclosing response.
- Changing form fields cannot reassign ownership.
- Admin access uses an explicit admin path and creates an audit event.

### US-011 — Understand cost and failures

**As the owner,** I can see how long stages took, what providers were used, and what they cost.

Acceptance:

- Usage records store provider, model, units, latency, outcome, and estimated USD micros.
- Job totals equal the sum of their usage records.
- Configured high-cost estimates trigger a preflight warning.
- Admin diagnostics show queue depth, stale leases, failures, latency, and spend.
- Errors tell the user what was preserved and what action is available.

## 4. Functional rules

### 4.1 English output

All generated titles, outlines, scripts, companion notes, and speech are English. Non-English source material may be processed when extraction succeeds, but the output contract remains English.

### 4.2 Duration

Duration is a target. Generate approximately 130-160 spoken words per target minute, adjusted by measured voice rate. Do not add repetition to fill time. Warn when the requested target cannot reasonably cover the source set.

### 4.3 Private content

No source, script, feed, or audio object is publicly listable. There is no public sharing button, public profile, directory submission, or anonymous learning page.

### 4.4 Copyright acknowledgement

Before the first PDF upload, require acknowledgement that the document is for private learning and the user has the right to upload it. Store acknowledgement version and timestamp.

### 4.5 Deletion

User deletion immediately removes the item from normal UI/feed access and schedules stored artifacts for purge after a configurable 7-day recovery window. Test mode may purge immediately. Deleting a source used by a retained episode must not break the retained episode's learning space; preserve the minimum provenance snapshot required by that episode until it is deleted.

## 5. Pipeline acceptance contracts

### P-001 Acquisition

- Uses official arXiv metadata endpoints.
- Has explicit user agent, timeouts, retry limits, and response-size limits.
- Saves canonical metadata and private PDF object.
- Produces stable typed output and input fingerprint.

### P-002 Extraction

- Produces page-aware ordered text and quality metrics.
- Uses PyMuPDF first and configured GROBID fallback on low quality.
- Fails with a stable `SOURCE_UNREADABLE` category when unusable.
- Fixture tests cover ordinary, empty, malformed-order, and password-protected PDFs.

### P-003 Evidence

- Produces typed claims, methods, results, limitations, definitions, and citations.
- Rejects output with invalid source/page references.
- Stores a short evidence excerpt only when needed for verification.

### P-004 Synthesis

- Works for one or many papers.
- Multi-paper synthesis contains agreements, disagreements, methodological differences, limitations, and unresolved questions.
- Does not require all extracted text in one provider request.

### P-005 Outline and script

- Uses one distinct strategy per required format.
- Uses target duration to set a word-budget range.
- Produces typed chapters and speaker turns.
- Keeps companion citations separate from spoken text unless context requires narration.

### P-006 Verification

- Validates evidence references.
- Checks material numbers/units/direction, causal language, limitations, and multi-paper attribution.
- Performs one bounded targeted repair for critical issues.
- Persists unresolved issues and stops or requires review according to severity.

### P-007 Segmented speech

- Splits at natural boundaries within provider request limits.
- Reuses a cached segment only when text, provider, model, voice, and settings hash match.
- Supports stable multi-voice panel mapping.
- Retries only failed segments.

### P-008 Assembly and publication

- FFmpeg creates a normalized MP3.
- `ffprobe` verifies nonzero duration and expected codec/container.
- Publication creates one episode row only after durable media exists.
- A publication retry cannot duplicate an RSS item.

## 6. API and UI requirements

Implement every route in the architecture. HTML is the primary response. JSON error bodies use:

```json
{
  "error": {
    "code": "STABLE_MACHINE_CODE",
    "message": "Safe user-facing explanation",
    "request_id": "uuid"
  }
}
```

Required HTTP behavior:

- Validation errors: `422` for JSON and an accessible inline form error for HTML.
- Unauthenticated private request: redirect to login for HTML, `401` for JSON.
- Unauthorized or unknown owned object: `404`.
- Invalid/rotated feed token: `404` with no account details.
- State conflict such as approving an obsolete revision: `409`.
- Accepted asynchronous creation: `202` for JSON or redirect to job page for HTML.
- All state-changing requests use CSRF protection and an idempotency token where repeat submission could create duplicate work.

## 7. Configuration and provider behavior

### Required runnable profiles

- `test`: ephemeral/test database, fake LLM/TTS/email, local test storage.
- `development`: PostgreSQL, MinIO, Mailpit/MailHog, optional fake or real providers.
- `production`: PostgreSQL, Spaces, real email, selected real LLM and TTS providers.

### Initial provider configuration

- Default LLM candidate: `gpt-5.6-terra` through the Responses API with structured outputs.
- Optional stage overrides: Luna for cost trials and Sol for verification/quality-ceiling trials.
- TTS adapters: OpenAI TTS-1 HD, ElevenLabs Multilingual v2 and v3, Azure Dragon HD.
- A provider/model bake-off is part of MVP evidence, but no winner is hard-coded.

Official OpenAI Docs support the Responses/structured-output boundary and the Audio Speech endpoint used by these adapters: [GPT-5.6 Terra](https://developers.openai.com/api/docs/models/gpt-5.6-terra), [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs), and [TTS-1](https://developers.openai.com/api/docs/models/tts-1).

## 8. Quality gates

The repository must expose one documented command for the full local gate, invoked by `scripts/check.ps1` on Windows. It must run:

1. Dependency-lock consistency.
2. Ruff formatting check.
3. Ruff lint.
4. Pyright.
5. Alembic migration upgrade from an empty database.
6. Unit, integration, contract, and non-live end-to-end tests.
7. Coverage report.

Minimum coverage is 85% overall and 95% for domain state transitions, authorization helpers, feed-token handling, queue claiming, and stage invalidation logic. Coverage cannot be raised by excluding application modules without written justification.

The CI workflow runs the same gate on every change. Live provider smoke/evaluation jobs are separate, manual workflows protected by secrets and spending limits.

## 9. Security acceptance

- No committed secrets or sample values resembling real credentials.
- `.env.example` contains names and safe explanations only.
- Production cookies are secure, HTTP-only, and appropriately scoped.
- Login, invitation, and feed tokens are cryptographically random and hashed at rest.
- Uploads are private, validated, bounded, and never executed.
- Object keys contain no email or token.
- SQL uses SQLAlchemy-bound parameters.
- Templates escape user/provider content by default; rendered Markdown is sanitized.
- SSRF defenses restrict acquisition to intended arXiv endpoints; arbitrary uploaded-PDF URLs are not fetched in MVP.
- Logs and error messages do not expose document text, scripts, emails, tokens, signed URLs, or provider keys.
- Dependency and container vulnerability checks are documented for release, even if no hosted scanner is available locally.

## 10. Reliability and performance acceptance

- Two concurrent workers claim different jobs or safely find no work.
- A forced process termination after each stage resumes without repeating prior successful expensive stages.
- A stale lease is reclaimed exactly once.
- Provider 429, timeout, and 5xx fixtures exercise retry behavior.
- A 10-paper/500-page synthetic metadata workload passes validation without excessive memory use.
- The worker obeys its runtime budget and stops claiming new jobs before shutdown.
- The web app is stateless across restarts except for PostgreSQL and object storage.
- Performance instrumentation can calculate the percentage reaching review/publication within one hour.

The one-hour target is a monitored service objective, not a reason to discard incomplete jobs. If a representative test misses it, record the bottleneck and tune scheduler frequency, concurrency, model assignment, or segmentation before MVP acceptance.

## 11. Evaluation deliverables

Create an evaluation harness and private-data instructions. Do not commit copyrighted paper contents unless their license permits it.

Required dataset manifest categories:

- Straightforward empirical paper.
- Mathematically dense paper.
- Figure/table-heavy paper.
- Poor extraction case.
- Agreeing paper pair.
- Conflicting-method/finding paper pair.
- Mixed arXiv/upload job.
- Technical-pronunciation script.

Required reports:

- `evals/reports/llm-bakeoff.md`
- `evals/reports/tts-bakeoff.md`
- Machine-readable JSON/CSV result next to each report.

LLM report compares at least all-Terra and the configured tiered pipeline. TTS report compares every shortlisted implemented adapter when credentials are available and clearly marks unrun candidates. Reports include quality rubric, latency, usage, estimated cost, sample identifiers, configuration, and recommendation.

## 12. Deployment and operations acceptance

Required artifacts:

- Production multi-stage Dockerfile running as a non-root user.
- Docker Compose for PostgreSQL, MinIO, GROBID, mail capture, web, and one-shot worker.
- DigitalOcean App Platform specification with web and 15-minute scheduled worker.
- Explicit pre-deploy Alembic migration job.
- Health endpoints separating liveness and readiness.
- PowerShell scripts for local setup, checks, one worker run, deploy, and status.
- Backup/restore and feed-token-rotation runbook.
- README instructions for local fake-provider demo and production configuration.

No deployment command may create paid resources automatically without an explicit user confirmation step. Infrastructure definitions may be validated and documented without applying them.

## 13. Work packages

### WP-0 — Repository foundation

Deliver repository layout, `uv` configuration/lock, FastAPI skeleton, settings, structured logging, Docker/Compose, CI, quality scripts, and baseline tests.

Exit criteria:

- Web health endpoint and empty worker command run locally.
- Full quality gate passes.
- No paid credential is required.

### WP-1 — Persistence, identity, and storage

Deliver migrations, repositories, ownership enforcement, invitation/login flow, sessions/CSRF, MinIO/Spaces adapter, upload flow, and two-user isolation tests.

Exit criteria:

- Clean migration succeeds.
- Invited user can sign in through captured development email.
- Two-user tests cannot cross resource boundaries.
- Private PDF upload and validation work.

### WP-2 — Sources and durable orchestration

Deliver arXiv acquisition, extraction adapters, source limits, job/stage state machines, PostgreSQL claiming/leases, retries, invalidation rules, and job progress UI.

Exit criteria:

- Concurrent-worker and crash-resume tests pass.
- Ordinary and unreadable PDF fixtures behave correctly.
- A submitted job persists after web restart.

### WP-3 — Seminar vertical slice

Deliver evidence, synthesis, Seminar outline/script, verification, review toggle, fake TTS, FFmpeg assembly, learning page, protected feed, and media delivery.

Exit criteria:

- One-paper and multi-paper fake-provider jobs complete end to end.
- Review and automatic flows pass browser tests.
- RSS validates and audio downloads.
- Feed rotation invalidates prior URLs.

### WP-4 — Complete format and duration scope

Deliver Quick Briefing, Lecture, Journal Club, all three Role Lenses, and four-role Panel, plus duration presets/custom validation and format contract tests.

Exit criteria:

- All six format acceptance scenarios pass.
- Panel audio uses stable distinct voices in the fake-provider test.
- Each format produces meaningfully distinct sections and emphasis.

### WP-5 — Real providers, telemetry, and bake-off

Deliver OpenAI LLM, OpenAI TTS, ElevenLabs TTS, Azure TTS, usage/cost normalization, provider health, live smoke markers, and evaluation harness/reports.

Exit criteria:

- Provider contract tests pass without live credentials.
- Available live credentials can run one bounded smoke sample per provider.
- LLM and TTS bake-off reports clearly distinguish executed and unexecuted tests.
- No provider is hard-coded into domain or UI behavior.

### WP-6 — Lifecycle, administration, and release hardening

Deliver deletion/recovery, feed removal, targeted regeneration, cost warning, admin diagnostics, rate limits, accessibility checks, backup/restore runbook, DigitalOcean spec, security pass, and final end-to-end acceptance.

Exit criteria:

- Every requirement and quality gate in this specification passes or is explicitly blocked by unavailable external credentials.
- External-credential blocks affect live smoke evidence only, not implemented adapters or default tests.
- Deployment files validate without creating paid infrastructure.

## 14. Implementation status checklist

Copy this section into `implementation-status.md`. Add commit/change references and test evidence beneath each item.

```markdown
# Papercast Implementation Status

- [ ] WP-0 Repository foundation
- [ ] WP-1 Persistence, identity, and storage
- [ ] WP-2 Sources and durable orchestration
- [ ] WP-3 Seminar vertical slice
- [ ] WP-4 Complete format and duration scope
- [ ] WP-5 Real providers, telemetry, and bake-off
- [ ] WP-6 Lifecycle, administration, and release hardening

## Global acceptance

- [ ] All six formats pass contract and end-to-end tests
- [ ] Single, multiple, arXiv, uploaded, and mixed sources pass
- [ ] Review-on and review-off pass
- [ ] Two-user isolation passes
- [ ] Private RSS and offline media flow pass in automated tests
- [ ] Two real podcast clients are named and manually verified
- [ ] Queue concurrency, lease recovery, and crash resume pass
- [ ] Full local quality gate passes
- [ ] Coverage thresholds pass
- [ ] LLM bake-off report exists
- [ ] TTS bake-off report exists
- [ ] DigitalOcean deployment spec validates
- [ ] Security and backup runbooks exist
- [ ] No secrets, placeholders, disabled tests, or unowned private records remain
```

## 15. Definition of done

Papercast MVP is done only when:

1. All work packages are complete.
2. Every automated acceptance scenario passes in the fake-provider environment.
3. All six formats are implemented and tested.
4. A clean checkout can start locally using documented commands.
5. The schema can be created from zero and upgraded through every migration.
6. The application is secure for two isolated invited users.
7. Review and automatic jobs both create validated MP3 episodes.
8. The web learning space and private RSS/offline path work.
9. Cost, latency, retry, and fidelity information is recorded.
10. Provider adapters and bake-off harness exist even when some live credentials are unavailable.
11. DigitalOcean artifacts are ready but have not created paid resources without user approval.
12. The implementing agent provides objective test evidence, not only a prose claim of completion.

## 16. Out of scope

- Public sharing or podcast-directory publication.
- Billing and self-service subscription plans.
- Native mobile applications.
- More than 10 sources, 100 MB per uploaded PDF, or 500 combined pages.
- Generated languages other than English.
- Real-time voice interaction.
- Collaborative/shared libraries.
- Organization-scale tenancy or microservices.
- Perfect spoken reproduction of every equation, table, figure, and appendix.

