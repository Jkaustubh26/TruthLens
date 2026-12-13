# TruthLens — Low-level design
Source: user's supplied HLD/LLD in Challenge Problem Ideas, 11 Dec 2026. The target folder split may evolve; do not generate empty modules.
## Modules
| Responsibility | Current module |
|---|---|
| REST / SSE / lifecycle | backend/app/main.py |
| Pydantic API contracts / state machine | schemas.py, state.py |
| SQLAlchemy / repository / events | database.py |
| orchestration | orchestrator.py |
| provider protocol / discovery | retrieval.py, providers.py |
| user article import/SSRF | url_import.py |
| claim extraction | claim_extractor.py |
| lexical rank and source groups | rank.py |
| exact span assessment/local models | assessment.py |
| conservative precision / half truth | context_guard.py |
| bounded uploads | media.py, media_worker.py, video_worker.py |
| React UI | frontend/src/main.tsx, ImageLab, VideoLab, UrlLab, shadcn registry Button |
## Database
Existing investigations(id, payload, created) snapshot is retained for read compatibility; normalized v1 schema is populated additively, with old rows backed up before migration. UTC timestamps; FK enforcement and WAL; indexed investigation/stage, canonical URL/hash and event sequence. No raw media persisted.
- investigations: id, payload, created, input_type, input_text, input_url, language, region, claimed_date, user_context, status, current_stage, created_at, updated_at, completed_at, error_code.
- claims: id, investigation FK, ordinal, original_text, normalized_claim, claim_type, entities_json, claimed location/date, implied conclusion, timestamps, extraction metadata.
- evidence_groups: id, investigation FK, representative, group type, attribution, dependency basis, created_at.
- evidence: id, investigation FK, stable public id, provider, source/canonical URL, publisher, title, content, published/retrieved time, SHA-256, group FK, extraction state, metadata. Unique canonical URL per investigation.
- claim_evidence: claim FK / evidence FK composite, relevance, stance, literal supporting excerpt and offsets, analysis JSON. One association per claim and matching discovery result or user-supplied candidate.
- verdicts: id, claim FK, label, rationale, limitations, model.
- reports: investigation FK, schema version, report snapshot, created time.
- job_events: investigation FK, sequence, stage, message and snapshot; actual persisted events only. Existing history rows backfilled without fictitious events.
- Future: media_assets, visual_matches, provider_cache (no raw media persistence now).
## Typed API contracts
Base /api/v1; existing /api compatibility routes retained. POST investigations accepts input_type=text and content plus context (region/date/source/language); candidate_urls max2. Image/video/URL use dedicated local extraction routes, then reviewed text enters same pipeline. 202 returns investigation_id/id and queued stage.
GET investigations, /{id}, /{id}/events, /{id}/report, /{id}/claims, /{id}/evidence. SSE emits persisted sequenced snapshots with event ID and payload; reconnect resumes Last-Event-ID where available. Health, model availability. Article import and image/video are bounded POST routes. Retry/cancel/deletion and append-evidence route deferred; no destructive user-history deletion without approval.
## State machine
QUEUED → EXTRACTING → RETRIEVING → ASSESSING → COMPLETE. Nonterminal → FAILED; same-stage updates record observed provider events. COMPLETE/FAILED terminal. One investigation runs at a time to bound GPU memory; queued tasks wait. interruption recovery labels abandoned jobs failed without inventing provider results.
## Investigation rules
1. Validate request, persist queued job, bounded worker starts.
2. Extract literal model spans, reject fabricated claims; sentence fallback.
3. Find evidence via adapter protocol; bounded public requests; record failures separately.
4. Normalize URL, rank lexical coverage, build transitive dependency groups using domain/title/content similarity.
5. Before local AI, ensure sufficient topical coverage across two heuristic groups; use exact source-span IDs and validate citation membership, excerpts, and source groups. Relevance not truth; absent mention not contradiction. Context precision guard avoids stronger assertions based on weak context. Output provisional support, contradiction, mixed or insufficient.
6. Persist reports, per-claim results and progress events. Schema version 2 adds claim_results while keeping the legacy single-claim fields. Multi-claim reports have separate verdicts.
## Media security
JPEG/PNG/WebP ≤4 MiB, 12 MP limit, verify decoder, SHA/pHash/SIFT/RANSAC, local Tesseract; MP4 ≤16 MiB, first 15s up to 3 nominal frames, bounded FFmpeg child and local Whisper, no links fetched automatically. Child is not OS sandbox. URL only HTTPS publicly resolved and pinned, no creds/custom ports/redirects, robots checked; user explicitly selects candidates.
## Testing/release
Pytest invariants and real subprocess smoke, Vite compile, actual provider and model probes (see BENCHMARKS). Feature freeze Dec 15; release Dec 16. Public GitHub publication/submission requires user consent.
