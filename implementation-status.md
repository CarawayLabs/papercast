# Papercast Implementation Status

- [x] WP-0 Repository foundation
  - Evidence: `scripts/check.ps1` passed on 2026-08-15 (15 tests, 87.29% coverage); migration `20260815_0001` upgraded from zero; Docker image built and `/health/live` returned `{"status":"live"}` as non-root.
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
- [x] Full local quality gate passes
- [x] Coverage thresholds pass
- [ ] LLM bake-off report exists
- [ ] TTS bake-off report exists
- [x] DigitalOcean deployment spec validates
- [ ] Security and backup runbooks exist
- [ ] No secrets, placeholders, disabled tests, or unowned private records remain

Evidence is added here only after the corresponding automated or manual gate succeeds.
