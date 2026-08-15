# Papercast Product Brief

**Status:** Approved product direction for MVP planning  
**Date:** August 14, 2026  
**Audience:** Product, design, and engineering

## Product summary

Papercast is a private scientific learning system that turns one or more arXiv papers or uploaded scientific PDFs into educational audio episodes. It does not merely read papers aloud. It extracts evidence, explains the material, synthesizes related sources, and reorganizes the result into an audio-first teaching experience.

Users can study an episode in a browser through a companion learning space or subscribe to a private podcast feed and download episodes in a mobile podcast application for offline listening.

The default experience is a 45-minute seminar. Users may select another duration and one of several educational formats.

```text
arXiv paper(s) or uploaded PDF(s)
    -> extraction and quality checks
    -> evidence-grounded analysis
    -> single- or multi-paper synthesis
    -> educational script
    -> optional user review
    -> segmented text-to-speech
    -> episode, learning space, and private RSS feed
```

## Product vision

Papercast helps a learner say:

> I have 45 minutes. Teach me these papers well enough to understand what happened, why it matters, where the papers agree or disagree, what their limitations are, and what I should investigate next.

The long-term value is not PDF-to-audio conversion. It is personalized scientific understanding delivered in a form that fits travel, exercise, housework, and other screen-free time.

## Problem

Scientific papers are difficult to consume when a learner is away from a screen. Existing read-aloud tools preserve the document's wording and layout, but papers are rarely written for listening. Conventional summaries often remove the methodology, uncertainty, evidence, and disagreement needed for genuine understanding.

A useful audio treatment needs to:

- Identify the important claims and supporting evidence.
- Explain unfamiliar concepts and terminology.
- Preserve limitations, uncertainty, and competing interpretations.
- Synthesize multiple papers rather than summarize them independently.
- Restructure the material for spoken delivery.
- Remain traceable to the source material.

## Initial users

### Personal MVP

The first user is the product owner. The initial release is private and intended for repeated real-world use.

### Small-group phase

Papercast will soon support an invitation-only group of fewer than 10 users. Each user will have:

- An account associated with an email address.
- An individual source and episode library.
- An individual private podcast feed.
- Independently revocable feed credentials.

The MVP architecture and data model must support this transition without a rewrite, even if the first deployment has only one user.

## MVP promise

The MVP is not complete until it supports all four product capabilities:

1. High-quality teaching of an individual paper.
2. Synthesis of multiple papers.
3. Polished, podcast-quality audio.
4. Multiple educational presentation formats.

Implementation may proceed format by format, beginning with Seminar, but all formats below are part of MVP scope.

## MVP formats

### Seminar — default

A structured, in-depth presentation covering background, research question, methods, results, interpretation, limitations, implications, and recommended follow-up. Default target duration: 45 minutes.

### Quick Briefing

A concise explanation of what the learner needs to know, why it matters, and the most important caveats.

### Lecture / Explainer

A teaching-oriented narrative that builds the prerequisite concepts before walking through the work.

### Journal Club

A critical treatment emphasizing methodology, evidence quality, assumptions, limitations, and questions for discussion.

### Role-Specific Lens

An explanation oriented toward a selected perspective, initially researcher, software engineer, or product manager.

### Council / Panel

A multi-voice discussion in which roles such as researcher, engineer, product manager, and skeptic examine the source material from different perspectives.

## Core experience

1. The user signs in and starts a new episode.
2. The user enters one or more arXiv links/identifiers, uploads PDFs, or combines both source types.
3. Papercast validates the sources and displays the detected metadata.
4. The user selects an episode format, duration, and whether script review is required.
5. Papercast processes the episode asynchronously and shows progress by stage.
6. If review is enabled, the job pauses when the script is ready. The user may edit, regenerate, approve, or cancel it.
7. If review is disabled, Papercast continues directly to audio generation.
8. The finished episode appears in the user's web library and private RSS feed.
9. The user can explore citations and source-linked notes in the learning space or listen offline in a podcast application.

## Confirmed product constraints

- Output language is always English in MVP.
- A job may contain no more than 10 papers.
- An uploaded PDF may be no larger than 100 MB.
- A job may contain no more than approximately 500 combined source pages.
- The default requested duration is 45 minutes.
- The interface supports preset and custom duration choices.
- The target is to complete a normal episode within one hour.
- Generated content remains private in MVP.
- Podcast privacy uses a long, unguessable per-user feed URL.
- Model and TTS costs are measured from the first prototype. The UI warns before unusually expensive jobs rather than enforcing an arbitrary initial ceiling.

## Fidelity principles

Papercast must clearly acknowledge that generated explanations can be incomplete or incorrect. Product design should reduce this risk rather than hide it.

- Preserve page- or section-level provenance for important claims.
- Distinguish source findings from Papercast's synthesis or interpretation.
- Preserve uncertainty and limitations.
- Check important numbers, comparisons, and conclusions against extracted evidence.
- Surface extraction-quality warnings.
- Provide source-linked companion notes in the learning space.
- Never imply that Papercast replaces reading the paper for consequential professional or research decisions.

## Technical direction

### Application stack

- Python 3.12
- FastAPI and Pydantic
- SQLAlchemy and Alembic
- PostgreSQL for accounts, libraries, jobs, provenance, and metadata
- DigitalOcean Spaces for PDFs, intermediate artifacts, audio segments, finished media, and generated RSS
- FFmpeg for audio normalization, concatenation, and metadata
- Containerized local and hosted environments

### Processing architecture

Papercast uses durable, idempotent processing stages. A PostgreSQL-backed job queue is sufficient for the expected user count and avoids paying for a separate queue service. Each completed stage is cached so a retry or script edit does not unnecessarily repeat extraction or synthesis.

### Hosting direction

- DigitalOcean App Platform web service with inactivity-based scale-to-zero.
- A scheduled processing job checks for queued work every 15 minutes, processes available jobs, and exits.
- Scheduled processing is paid only while it runs.
- PostgreSQL and Spaces remain persistent.
- RSS and audio are served from stable object-storage locations so podcast clients can download them while the web application is asleep.
- Version-controlled infrastructure configuration and operational scripts support deployment, status inspection, pausing, and recovery.

This structure favors low idle cost while remaining appropriate for the one-hour target and fewer than 10 users.

## Model and voice bake-off

The initial implementation will use adapters around both analysis models and TTS providers. The adapters are deliberately narrow: Papercast will not build a generalized provider platform.

### Analysis shortlist

- GPT-5.6 Terra as the leading balanced candidate.
- GPT-5.6 Sol as the quality ceiling for difficult synthesis and verification.
- GPT-5.6 Luna as the cost floor for extraction and simpler transformations.

The bake-off will compare an all-Terra baseline with a tiered pipeline that uses different models by stage.

### TTS shortlist

- OpenAI TTS-1 HD.
- ElevenLabs Multilingual v2.
- ElevenLabs v3 for expressive and multi-speaker output.
- Azure Speech Dragon HD.

Evaluation will cover naturalness, technical pronunciation, numbers and acronyms, voice consistency, multi-speaker dialogue, processing time, and cost per finished minute.

Model selections must be configuration, not hard-coded business logic.

## Success measures

The personal MVP will be considered validated when:

- Every required format produces a complete, playable episode.
- Both single-paper and multi-paper jobs complete successfully.
- At least 90% of normal jobs complete within one hour.
- At least 95% of accepted jobs complete without unrecoverable pipeline failure.
- Key claims in evaluated scripts have source provenance.
- The owner rates most completed episodes as useful for learning, not merely convenient summaries.
- Private feeds work in at least two target podcast applications and support offline downloads.
- A second invited user can receive an independent account, library, and feed without infrastructure redesign.
- Per-stage model and TTS costs are visible for every job.

## Phased evolution

### Phase 0 — Vertical slice

Build the end-to-end Seminar path, including one and multiple sources, optional review, TTS, a learning page, and RSS delivery. Establish evaluation fixtures and cost telemetry.

### Phase 1 — Complete personal MVP

Add every required format, custom durations, uploaded-PDF handling, fidelity warnings, feed rotation, deletion controls, and the complete model/TTS bake-off. The product remains private.

### Phase 2 — Invitation-only small group

Enable email-associated accounts, individual libraries and feeds, invitations, ownership enforcement, per-user quotas, and basic administration. Expected lifetime user count remains below 10.

### Future considerations

Only evidence from actual use should justify shared libraries, collaborative annotations, public episode sharing, billing, native mobile applications, broader source connectors, or organization-scale tenancy.

## Out of scope for MVP

- Publicly discoverable podcasts or public episode sharing.
- Paid subscriptions or self-service billing.
- Native iOS or Android applications.
- More than 10 sources or 500 combined pages per episode.
- Non-English generated episodes.
- Real-time conversational voice interaction.
- Full-fidelity narration of every equation, table, or appendix.
- Claims that generated audio is a substitute for the original sources.

## Reference documentation

- [arXiv API access](https://info.arxiv.org/help/api/index.html)
- [DigitalOcean App Platform scaling](https://docs.digitalocean.com/products/app-platform/how-to/scale-app/)
- [DigitalOcean scheduled jobs](https://docs.digitalocean.com/products/app-platform/how-to/manage-jobs/)
- [DigitalOcean App Platform storage](https://docs.digitalocean.com/products/app-platform/how-to/store-data/)
- [OpenAI model guidance](https://developers.openai.com/api/docs/guides/latest-model)
- [OpenAI TTS-1](https://developers.openai.com/api/docs/models/tts-1)
- [ElevenLabs model documentation](https://elevenlabs.io/docs/overview/models)
- [Azure Speech voice support](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support)

