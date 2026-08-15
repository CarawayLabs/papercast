# Papercast Product Requirements Document

**Version:** 1.0  
**Status:** Ready for MVP design and implementation planning  
**Date:** August 14, 2026  
**Product owner:** Papercast product owner  
**Initial release:** Private personal MVP, designed for an invitation-only group of fewer than 10 users

## 1. Executive summary

Papercast converts one or more arXiv papers or uploaded scientific PDFs into evidence-grounded educational audio. Users configure an episode's teaching format and duration, optionally review its generated script, and receive both a browser-based learning space and a private podcast episode suitable for offline listening.

Papercast is an asynchronous learning product, not a read-aloud utility. Its central capability is a structured pipeline that extracts evidence, explains concepts, synthesizes sources, produces an audio-first script, verifies important claims, generates segmented speech, and publishes the result with source-linked companion material.

The MVP includes every defined educational format, supports both individual and multi-paper episodes, and targets completion within one hour. The first deployment is personal, but accounts, ownership, libraries, and podcast feeds are modeled per user so the product can expand to fewer than 10 invited users without an architectural rewrite.

## 2. Goals

### 2.1 Product goals

1. Let a user submit arXiv sources, uploaded PDFs, or both.
2. Teach the submitted material accurately enough to be useful for serious learning.
3. Synthesize several papers into a coherent treatment of agreements, differences, limitations, and implications.
4. Produce polished audio designed for listening rather than reading.
5. Support every required educational format in MVP.
6. Give the user control over target duration and script review.
7. Deliver episodes through both a web learning space and a private RSS feed.
8. Keep idle infrastructure cost low for a user population below 10.
9. Capture provenance, quality signals, latency, and cost for evaluation and improvement.

### 2.2 Non-goals

- Public podcast publishing or discoverability.
- Public sharing of generated episodes.
- Self-service paid subscriptions.
- Native mobile applications.
- Non-English output.
- Real-time voice conversations.
- Perfect verbal rendering of every equation, table, figure, and appendix.
- More than 10 papers or approximately 500 combined pages in one job.
- Replacing the original papers for consequential professional or research decisions.

## 3. Users and access model

### 3.1 Primary persona

A technically curious professional or researcher who wants to understand scientific papers during time when looking at a screen is inconvenient, such as driving, exercising, traveling, or doing household work.

### 3.2 Initial tenancy

- The first deployment has one user.
- The product must be capable of supporting an invitation-only group of fewer than 10 users.
- Each user has an account associated with a unique email address.
- Each user has an individual library, jobs, episodes, feed token, and podcast feed.
- Records that contain user content include an owner identifier from the beginning.
- Cross-user access is denied by default.

### 3.3 Authentication recommendation

Use invitation-only email authentication, preferably a magic-link flow to avoid password administration at this scale. The exact authentication library or provider may be selected during implementation, but the product behavior and ownership model are required.

## 4. Product terminology

- **Source:** An arXiv record/PDF or uploaded PDF used as input.
- **Episode job:** A requested transformation of one or more sources into an episode.
- **Evidence record:** A structured claim, result, method, limitation, definition, or citation connected to its source location.
- **Episode format:** The teaching and presentation structure selected by the user.
- **Script:** The audio-first narrative generated before TTS.
- **Learning space:** The browser view containing the episode, script, chapters, sources, citations, definitions, and related notes.
- **Feed token:** A long, random secret embedded in a user's RSS URL.
- **Published episode:** An episode available in the web library and included in the user's RSS feed.

## 5. User experience

### 5.1 New episode flow

1. User selects **Create episode**.
2. User adds between one and 10 sources by:
   - Entering arXiv identifiers or URLs.
   - Uploading PDFs.
   - Combining both methods.
3. Papercast validates each source and displays available title, authors, date, abstract, page count, and source type.
4. Papercast rejects or asks the user to remove sources if any confirmed input limit is exceeded.
5. User chooses:
   - Episode title, optional.
   - Episode format.
   - Role, when Role-Specific Lens is selected.
   - Target duration.
   - Script review on or off.
6. Papercast provides a preflight summary, including source count, requested format, duration, and an estimated cost warning when appropriate.
7. User submits the job.
8. The dashboard displays current stage, elapsed time, warnings, and available actions.

### 5.2 Review-enabled flow

1. Processing pauses after script verification.
2. The user receives an in-product indication that review is required.
3. The user can read and edit the script.
4. The user can approve, regenerate a selected section, regenerate the entire script, or cancel the job.
5. Approval creates a new immutable script revision and starts TTS.
6. Script changes do not repeat PDF extraction or evidence synthesis unless the user explicitly requests a full regeneration.

### 5.3 Automatic flow

When review is disabled, a successfully verified script proceeds directly to segmented TTS, audio assembly, learning-space publication, and RSS publication.

### 5.4 Completed episode flow

The episode page provides:

- Browser audio player.
- Downloadable audio file.
- Title, format, duration, and creation date.
- Chapter list.
- Full script.
- Source list.
- Source-linked claims and citations.
- Definitions and prerequisite concepts.
- Extraction and fidelity warnings.
- Processing time and cost details visible to the owner.
- Actions to rename, regenerate, remove from feed, delete, or rotate the feed token.

## 6. Episode formats

All formats are required for MVP. They share the same evidence and synthesis artifacts but use format-specific outlining and script-generation templates.

### 6.1 Seminar — default

Required structure:

1. Opening and learning objectives.
2. Background and prerequisite concepts.
3. Research question or problem.
4. Methodology.
5. Results and evidence.
6. Interpretation and significance.
7. Limitations and uncertainty.
8. Multi-paper agreements and disagreements, when applicable.
9. Practical or research implications.
10. Recap and recommended next questions.

Default target duration: 45 minutes.

### 6.2 Quick Briefing

Prioritizes the essential takeaway, why it matters, strongest evidence, and most important caveat. It may use a shorter requested duration but is not restricted to a single fixed length.

### 6.3 Lecture / Explainer

Builds prerequisite knowledge progressively and favors comprehension over critique. It defines terminology before use and employs spoken examples or analogies when they do not distort the source.

### 6.4 Journal Club

Prioritizes research design, methodology, evidence quality, assumptions, confounders, reproducibility, limitations, and discussion questions.

### 6.5 Role-Specific Lens

MVP roles:

- Researcher
- Software engineer
- Product manager

The selected role changes emphasis and implications but must not change the underlying evidence.

### 6.6 Council / Panel

Uses multiple clearly identified perspectives, initially researcher, engineer, product manager, and skeptic. The discussion must avoid artificial disagreement unsupported by the sources. Multi-speaker audio uses a stable voice mapping within each episode.

## 7. Duration behavior

- Default duration is 45 minutes.
- Initial presets are 5, 15, 30, 45, 60, and 90 minutes.
- Custom duration is allowed from 5 through 90 minutes.
- Duration is a target rather than an exact guarantee.
- The preflight step warns when the requested duration is poorly matched to the source volume.
- Papercast must not pad an episode with repetition merely to meet a duration target.
- Papercast may recommend a longer or shorter duration but must let the user continue within supported limits.

## 8. Input requirements

### 8.1 Supported inputs

- arXiv identifier.
- arXiv abstract or PDF URL that can be resolved to an identifier.
- Uploaded PDF.
- A mixed collection of the above.

### 8.2 Limits

- Maximum 10 sources per episode job.
- Maximum 100 MB per uploaded PDF.
- Maximum approximately 500 combined pages.
- English audio output regardless of source language.

### 8.3 arXiv acquisition

- Use the official arXiv API for available metadata.
- Record the arXiv identifier and version.
- Store source and PDF URLs.
- Avoid scraping HTML pages as the primary integration.
- Apply documented request pacing and retry behavior.

### 8.4 Uploaded PDFs

- Upload directly to durable object storage using a short-lived upload authorization where practical.
- Validate MIME type and PDF signature.
- Reject password-protected or unreadable files with a useful error.
- Record file checksum to detect duplicates.
- Require the user to confirm that the document is being used for private learning and that they have the right to upload it.

## 9. Processing pipeline

Each stage is durable, observable, retryable, and idempotent.

```mermaid
flowchart TD
    A["Validate submission"] --> B["Acquire metadata and PDFs"]
    B --> C["Extract text and structure"]
    C --> D["Assess extraction quality"]
    D --> E["Build evidence records per source"]
    E --> F["Create cross-source synthesis"]
    F --> G["Create format-specific outline"]
    G --> H["Generate English audio-first script"]
    H --> I["Verify claims, numbers, and limitations"]
    I --> J{"Review required?"}
    J -->|Yes| K["Wait for user approval"]
    K --> L["Segment script for TTS"]
    J -->|No| L
    L --> M["Generate and validate audio segments"]
    M --> N["Normalize and assemble episode"]
    N --> O["Generate learning space and RSS metadata"]
    O --> P["Publish episode"]
```

### 9.1 Extraction

- Use PyMuPDF as the first extraction path.
- Preserve page references and detected headings.
- Extract metadata, text blocks, table/figure references, and bibliography indicators when practical.
- Compute an extraction-quality result using signals such as empty pages, malformed character ratio, suspicious ordering, and missing text.
- Route poor-quality extraction to a fallback parser selected during implementation.
- Expose warnings when reliable extraction is not possible.

### 9.2 Evidence records

For each source, capture structured records for:

- Research question.
- Background concepts.
- Methods and datasets.
- Main claims.
- Quantitative results.
- Limitations.
- Author-stated uncertainty.
- Definitions and terminology.
- Important citations to prior work.
- Paper section and page provenance.

### 9.3 Multi-paper synthesis

When more than one source is present, Papercast must identify:

- Shared questions or themes.
- Consistent findings.
- Conflicting findings.
- Methodological differences.
- Differences in population, dataset, scale, or assumptions.
- Chronology and relationship between papers when supported.
- Unresolved questions.

Papercast must not force a false consensus or disagreement.

### 9.4 Script generation

- Scripts are optimized for spoken comprehension.
- Visual references are translated into useful verbal explanations when possible.
- Equations are explained conceptually unless exact verbalization is essential.
- Citations are normally placed in companion notes rather than repeatedly read aloud.
- Scripts include clear transitions and chapter boundaries.
- Scripts distinguish source findings from Papercast interpretation.
- Panel scripts identify each speaker and preserve a stable role.

### 9.5 Verification

The verification stage checks:

- Whether important claims have supporting evidence records.
- Numbers, units, comparisons, and directionality.
- Whether limitations were omitted or weakened.
- Whether multi-paper claims are supported by the relevant set of sources.
- Whether the script introduces unsupported causal claims.
- Whether cited page/section references still resolve.

Verification failures may trigger targeted regeneration, a user-visible warning, or job failure depending on severity.

### 9.6 TTS and audio assembly

- Split the approved script by chapters and bounded segments.
- Preserve voice and pronunciation settings across segments.
- Maintain a pronunciation dictionary for technical terms and acronyms.
- Retry individual failed segments without regenerating successful segments.
- Detect missing, empty, or obviously truncated audio.
- Normalize loudness and encode the final media file using FFmpeg.
- Add title, episode, artwork, and chapter metadata where supported.
- Store the original script-to-segment mapping for debugging and regeneration.

## 10. Functional requirements

### Accounts and ownership

- **FR-001:** The system shall support an account associated with a unique email address.
- **FR-002:** The system shall support invitation-only account creation for the small-group phase.
- **FR-003:** Every source, job, episode, script, and feed shall belong to one user.
- **FR-004:** A user shall not access another user's private content by changing an identifier or URL.

### Source submission

- **FR-010:** A user shall create a job containing arXiv sources, uploaded PDFs, or both.
- **FR-011:** The system shall enforce the confirmed source, file-size, and page-count limits.
- **FR-012:** The system shall display detected source metadata before submission.
- **FR-013:** The system shall detect duplicate files using a checksum and warn the user.

### Configuration

- **FR-020:** The system shall default new jobs to Seminar and 45 minutes.
- **FR-021:** The user shall select any required MVP format.
- **FR-022:** The user shall select a preset or supported custom duration.
- **FR-023:** The user shall turn script review on or off for each job.
- **FR-024:** The user shall select a role when using Role-Specific Lens.

### Job management

- **FR-030:** Job submission shall return immediately after durable queueing.
- **FR-031:** The system shall display queued, processing, awaiting-review, failed, cancelled, and completed states.
- **FR-032:** The system shall display the current processing stage and warnings.
- **FR-033:** A user shall retry a recoverable failure.
- **FR-034:** A user shall cancel work that has not been published.
- **FR-035:** Administrators shall inspect per-stage duration, retries, provider usage, and cost.

### Review

- **FR-040:** A review-enabled job shall pause before TTS.
- **FR-041:** The user shall edit and approve the script.
- **FR-042:** The user shall regenerate a selected script section without repeating unaffected upstream stages.
- **FR-043:** The system shall retain script revisions and identify the revision used for audio.

### Learning space

- **FR-050:** Every completed episode shall have a web learning page.
- **FR-051:** The page shall include a browser player, script, chapters, sources, and citations.
- **FR-052:** Important script claims shall link to available source provenance.
- **FR-053:** The page shall display extraction and fidelity warnings.
- **FR-054:** The user shall download the finished media file.

### Podcast delivery

- **FR-060:** Every user shall have an individual private RSS feed.
- **FR-061:** The feed URL shall contain a cryptographically random secret token.
- **FR-062:** Completed and published episodes shall appear in the feed with stable media enclosure URLs.
- **FR-063:** Feed and media URLs shall work with offline downloads in target podcast applications.
- **FR-064:** The user shall rotate the feed token, invalidating the previous feed URL.
- **FR-065:** The user shall remove an episode from the feed without immediately deleting it from the web library.

### Lifecycle

- **FR-070:** The user shall delete a source, episode, or associated generated artifacts.
- **FR-071:** Deletion shall remove database references and stored objects after a defined recovery window.
- **FR-072:** The system shall not publish an episode publicly in MVP.
- **FR-073:** English shall be the only generated output language in MVP.

## 11. Non-functional requirements

### Performance and reliability

- **NFR-001:** At least 90% of normal accepted jobs should publish or reach review within one hour.
- **NFR-002:** At least 95% of accepted jobs should complete without unrecoverable pipeline failure.
- **NFR-003:** Individual processing stages shall be retryable.
- **NFR-004:** Retrying or editing shall reuse valid upstream artifacts.
- **NFR-005:** A podcast feed request shall remain independent of an active processing worker.

### Scale

- **NFR-010:** MVP shall support up to 10 registered users.
- **NFR-011:** The queue shall safely prevent two processors from claiming the same job.
- **NFR-012:** The system shall support serial processing initially and allow worker concurrency to be increased through configuration.

### Security and privacy

- **NFR-020:** All browser and API traffic shall use TLS.
- **NFR-021:** Provider credentials shall be stored as deployment secrets and never written to job logs.
- **NFR-022:** Authorization shall be enforced server-side for every private record.
- **NFR-023:** Feed tokens shall be stored as hashes where practical and shall have sufficient entropy to resist guessing.
- **NFR-024:** Uploaded files shall not be publicly listed or discoverable.
- **NFR-025:** Logs shall avoid source contents, scripts, feed tokens, and credentials unless explicitly needed in a restricted diagnostic artifact.
- **NFR-026:** Database backups and object-retention behavior shall be documented before inviting additional users.

### Accessibility and usability

- **NFR-030:** Core web flows shall be usable with keyboard navigation.
- **NFR-031:** Progress and warning states shall not rely solely on color.
- **NFR-032:** Audio controls shall expose accessible labels.
- **NFR-033:** The interface shall explain fidelity warnings in plain language.

### Observability and cost

- **NFR-040:** Each stage shall record start time, completion time, status, retry count, and error category.
- **NFR-041:** Each model/TTS call shall record provider, model identifier, usage quantity, estimated cost, and related job stage.
- **NFR-042:** The system shall display a projected-cost warning before an unusually expensive job.
- **NFR-043:** Cost-warning thresholds shall be configurable after prototype measurements.

## 12. Technical architecture

### 12.1 Recommended components

| Concern | MVP direction |
|---|---|
| Backend and web | Python 3.12, FastAPI, Pydantic |
| Persistence | PostgreSQL, SQLAlchemy, Alembic |
| Durable job coordination | PostgreSQL job table with transactional claiming |
| Object storage | DigitalOcean Spaces |
| PDF baseline | PyMuPDF with an extraction-quality gate and fallback |
| AI orchestration | Explicit Python pipeline with structured stage outputs |
| LLM API | Provider adapter; initial OpenAI bake-off |
| TTS | Provider adapter; OpenAI, ElevenLabs, and Azure bake-off |
| Audio processing | FFmpeg |
| Web hosting | DigitalOcean App Platform service with scale-to-zero |
| Processing | App Platform scheduled job every 15 minutes |
| Feed hosting | Pre-generated RSS and stable audio objects in Spaces |
| Local development | Docker Compose |

### 12.2 Queue behavior

For the expected scale, PostgreSQL should be the single durable coordination system. A processor:

1. Begins a transaction.
2. Claims the oldest eligible job using row locking that skips already-locked jobs.
3. Records a processing lease and heartbeat.
4. Commits the claim.
5. Processes the next incomplete stage.
6. Stores artifacts and stage results.
7. Requeues, completes, pauses for review, or marks the job failed.

A stale lease becomes retryable after a configured interval. This design avoids an always-running Redis or message-broker service while allowing later worker concurrency.

### 12.3 Low-idle-cost behavior

- The web component may sleep during inactivity and wake on an HTTP request.
- The processing component is a scheduled job and is billed only while running.
- The scheduler runs every 15 minutes, making average queue delay approximately 7.5 minutes.
- Persistent files never rely on the App Platform local filesystem.
- RSS XML and media remain available from Spaces when compute is asleep.
- The scheduled processor may be replaced by an always-running worker later without changing the job model.

### 12.4 Operational scripts

The repository should provide authenticated, documented commands for:

- Deploying or updating the application.
- Inspecting component and job status.
- Triggering or testing a processing run.
- Suspending nonessential components.
- Restoring the normal app specification.
- Rotating deployment secrets.
- Backing up and restoring data.

Scripts must not treat merely powering off a Droplet as a cost-saving shutdown because powered-off Droplets remain billable.

## 13. Conceptual data model

### User

- ID
- Email
- Status
- Created date
- Feed-token hash and rotation date
- Preferences

### Source

- ID and owner ID
- Type: arXiv or upload
- arXiv identifier/version when applicable
- Title, authors, abstract, and publication metadata
- Object-storage location
- Checksum, size, and page count
- Extraction status and quality result

### Episode job

- ID and owner ID
- Status and current stage
- Format, role, and target duration
- Review-required flag
- Estimated and actual cost
- Created, started, review-ready, and completed timestamps
- Failure category and retry state

### Job source

- Job ID
- Source ID
- Display and synthesis order

### Evidence record

- ID, source ID, and job ID
- Record type
- Structured content
- Page/section provenance
- Confidence and verification status

### Script revision

- ID and job ID
- Revision number
- Script content and chapter structure
- Generation reason
- Approval status and timestamp

### Audio segment

- ID and script revision ID
- Chapter and sequence
- Text checksum
- Provider, model, and voice configuration
- Media location, duration, and status

### Episode

- ID, owner ID, and job ID
- Title, description, chapters, and artwork
- Final media location and duration
- Publication state and date
- Learning-space metadata

### Usage record

- Job and stage
- Provider and model
- Input/output usage
- Estimated cost
- Latency and outcome

## 14. Fidelity and evaluation plan

### 14.1 Evaluation set

Create a representative private test set containing:

- A straightforward empirical paper.
- A mathematically dense paper.
- A paper with important tables or figures.
- A poorly structured PDF.
- Two agreeing papers.
- Two papers with conflicting findings or methodology.
- A mixed arXiv/uploaded-PDF episode.
- Technical terms, acronyms, numbers, units, and author names that stress TTS.

### 14.2 Script evaluation

Score each candidate on:

- Coverage of important findings.
- Unsupported material claims.
- Numerical and directional accuracy.
- Preservation of limitations and uncertainty.
- Quality of multi-paper comparison.
- Educational clarity.
- Suitability for spoken delivery.
- Compliance with requested format and duration.
- Provenance coverage for key claims.

### 14.3 Audio evaluation

Score each provider/model/voice combination on:

- Naturalness.
- Technical pronunciation.
- Numbers, symbols, and acronyms.
- Voice consistency across independently generated segments.
- Pacing over long-form narration.
- Panel-speaker distinction and stability.
- Audible segment boundaries.
- Processing time.
- Cost per finished minute.

### 14.4 Shortlist

Analysis:

- GPT-5.6 Terra: balanced default candidate.
- GPT-5.6 Sol: quality-ceiling and verification candidate.
- GPT-5.6 Luna: cost-sensitive stage candidate.

TTS:

- OpenAI TTS-1 HD.
- ElevenLabs Multilingual v2.
- ElevenLabs v3 for expressive and multi-speaker tests.
- Azure Speech Dragon HD.

The bake-off shall test at least an all-Terra baseline and a tiered analysis pipeline. Final production selections are configuration decisions supported by evaluation evidence.

## 15. Podcast and privacy behavior

- Each user receives a unique tokenized RSS URL.
- The URL is intentionally compatible with ordinary podcast clients and does not require interactive login.
- Possession of the URL grants feed access; the UI must explain this tradeoff.
- Rotating the token invalidates the previous feed and creates a new subscription URL.
- Enclosure URLs must be stable enough for delayed and offline downloads.
- Episode and feed paths must not use predictable user identifiers.
- RSS contains only the metadata required for the private listening experience.
- Public directory submission is not supported.

## 16. Error and warning behavior

The system distinguishes:

- **Recoverable technical failure:** retry automatically with backoff.
- **Source-quality warning:** proceed only when a useful result is possible and surface the warning.
- **Input failure:** require user action, such as replacing an unreadable PDF.
- **Fidelity failure:** regenerate the affected stage or require review.
- **Provider exhaustion or limit:** retain progress and retry later or allow provider substitution.
- **Publication failure:** retain the completed audio and retry only publication.

User-facing errors should state what happened, what was preserved, and what action is available.

## 17. Analytics and success criteria

### 17.1 Required event categories

- Job created and submitted.
- Source validation outcome.
- Stage started/completed/failed/retried.
- Review opened, edited, regenerated, and approved.
- Episode published, played in browser, downloaded, or removed from feed.
- Feed URL copied and rotated.
- Episode deleted.
- User-provided usefulness and fidelity rating.

Analytics must not capture full source or script text by default.

### 17.2 MVP acceptance criteria

The personal MVP is accepted when:

1. All six formats produce complete episodes.
2. Single-paper, multi-paper, arXiv-only, upload-only, and mixed-source jobs work.
3. Review-on and review-off flows work end to end.
4. At least 90% of normal evaluation jobs complete or reach review within one hour.
5. At least 95% of accepted evaluation jobs avoid unrecoverable pipeline failure.
6. Key claims in the evaluation set retain resolvable provenance.
7. Fidelity evaluation exposes no unresolved critical error in the release candidate set.
8. Audio passes the chosen quality threshold for narration and panel modes.
9. The feed subscribes and downloads offline in at least two target podcast applications.
10. Per-stage latency and cost are recorded.
11. A second invitation-only user can receive an independent account, library, and feed.
12. Feed rotation prevents the old feed URL from receiving subsequent updates.

## 18. Delivery phases

All required formats remain in MVP. The phases below are implementation sequence, not scope removal.

### Phase 0 — Foundation and vertical slice

- Repository, local containers, database migrations, storage integration, and deployment configuration.
- Personal account and ownership model.
- arXiv and PDF input validation.
- Seminar pipeline for one and multiple papers.
- Optional script review.
- One provisional TTS integration.
- Learning page, final audio, and private RSS.
- Basic cost and pipeline telemetry.

### Phase 1 — Complete MVP capability

- Quick Briefing.
- Lecture / Explainer.
- Journal Club.
- Role-Specific Lens.
- Council / Panel with multiple voices.
- Custom duration behavior.
- Extraction fallback and fidelity warnings.
- Targeted script-section regeneration.
- Complete analysis and TTS bake-offs.
- Feed rotation, removal, and deletion.
- Evaluation suite and acceptance testing.

### Phase 2 — Invitation-only readiness

- Email invitation and authentication flow.
- Individual libraries and feeds for fewer than 10 users.
- Ownership and authorization testing.
- Per-user usage visibility and configurable quotas.
- Administrative user and job support tools.
- Backup, restoration, and retention runbook.

## 19. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Incorrect or unsupported explanations | Loss of trust and learning harm | Evidence records, verification pass, review toggle, warnings, evaluation set |
| Poor PDF extraction | Missing or scrambled evidence | Quality gate, fallback parser, page-level warnings |
| Multi-paper context becomes too large | Cost, latency, or synthesis degradation | Per-paper evidence compression, staged synthesis, confirmed source limits |
| TTS mispronounces scientific terminology | Distracting or misleading audio | Pronunciation dictionary, bake-off, segment-level regeneration |
| Segment joins sound unnatural | Low podcast quality | Chapter-aware segmentation, stable settings, loudness normalization, audio QA |
| Scheduled processing misses one-hour target | Poor experience | Monitor queue delay; increase schedule frequency or move to a persistent worker if needed |
| Secret feed URL is shared | Private content exposure | Explain possession model, support immediate token rotation, use unguessable paths |
| Infrastructure is overbuilt for fewer than 10 users | Unnecessary cost and maintenance | Scale-to-zero web, run-only scheduled processing, PostgreSQL queue, narrow adapters |
| Supporting all formats expands MVP | Longer build and evaluation cycle | Reuse evidence artifacts, implement Seminar first, apply format-specific templates |
| Paper licensing varies | Redistribution risk | Private-only MVP, user upload acknowledgment, no public feed or directory submission |

## 20. Decisions recorded

- Personal first; fewer than 10 invited users expected later.
- Multi-user-ready architecture from the start.
- Email-associated individual accounts, libraries, and podcast feeds.
- All major product capabilities and all six formats are required in MVP.
- Seminar is the default format.
- Default duration is 45 minutes; preset and custom duration choices are supported.
- Script review is controlled by a per-job toggle.
- Normal completion target is within one hour.
- Inputs include arXiv and uploaded PDFs.
- Maximum 10 papers, 100 MB per uploaded PDF, and approximately 500 combined pages.
- Output is always English in MVP.
- Generated content remains private.
- Podcast protection uses a long, unguessable per-user feed URL.
- The web learning space and mobile/offline podcast experience are both required.
- The prototype measures costs before imposing a fixed ceiling and warns before unusually expensive work.
- DigitalOcean is the preferred hosting direction.
- Model and TTS selections will be made through a representative bake-off.

## 21. Open implementation decisions

These items do not block the PRD but require evidence during implementation:

- Exact email authentication provider/library.
- Exact fallback PDF parser.
- Final analysis model assignment by pipeline stage.
- Final TTS provider, model, voice, and panel voice mapping.
- Cost-warning threshold after prototype measurements.
- Exact recovery window before deleted objects are purged.
- Target podcast applications used for compatibility acceptance.
- Whether a 15-minute scheduled processor consistently meets the one-hour target under representative workloads.

## 22. Reference documentation

- [arXiv API access](https://info.arxiv.org/help/api/index.html)
- [PyMuPDF text extraction](https://pymupdf.readthedocs.io/en/latest/recipes-text.html)
- [DigitalOcean App Platform scaling](https://docs.digitalocean.com/products/app-platform/how-to/scale-app/)
- [DigitalOcean scheduled jobs](https://docs.digitalocean.com/products/app-platform/how-to/manage-jobs/)
- [DigitalOcean App Platform storage](https://docs.digitalocean.com/products/app-platform/how-to/store-data/)
- [OpenAI model guidance](https://developers.openai.com/api/docs/guides/latest-model)
- [OpenAI TTS-1](https://developers.openai.com/api/docs/models/tts-1)
- [ElevenLabs model documentation](https://elevenlabs.io/docs/overview/models)
- [Azure Speech voice support](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support)

