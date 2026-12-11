# TruthLens — High-level design
Baseline: the user's supplied HLD/LLD from the Challenge Problem Ideas conversation, retrieved 11 Dec 2026; retain its modular-monolith and evidence-first design. This document distinguishes intended architecture from measured implementation.
## Mission
Investigate factual accuracy, misleading/missing context, media provenance and uncertainty independently. Do not infer deliberate intent or use visual similarity as proof of a claim.
## Scope and acceptance
| Priority | Requirements | Day 0 status |
|---|---|---|
| P0 | Text, article URL, image and short video; optional region/date/source | Implemented prototype; image/video extracted text reviewed before querying |
| P0 | Atomic claims, free evidence retrieval, relevance/duplicate/dependency analysis | Literal-span Qwen + sentence baseline; provider registry; lexical grouping |
| P0 | Stance, half-truth, context, grounded report, SSE | Provisional Qwen + deterministic pre/post gates; actual probes; no general accuracy claim |
| P0 | English/Hindi/Marathi and assisted reverse discovery | Unicode input; English OCR; no multilingual quality claim; manual candidate images and URLs |
| P1 | History, timelines, provenance, report export | Local history implemented; metadata/matches; timeline/export next |
| Future | Internet-wide reverse image search, monitoring, advanced deepfake detection | Not included |
## Deployment and component map
```mermaid
flowchart TB
  U[User browser: React + TypeScript + Vite + Tailwind/shadcn]
  API[FastAPI REST + SSE, loopback]
  O[Investigation orchestrator / bounded jobs]
  C[Claim extraction and query generation]
  R[Provider-independent retrieval]
  E[Evidence relevance / duplication / dependency groups]
  V[Evidence sufficiency / stance / context / verdict]
  DB[(SQLite + SQLAlchemy)]
  AI[Local Ollama Qwen3 4B / 1.7B]
  M[Bounded image and video workers: OCR, OpenCV, FFmpeg, Whisper]
  P[Wikimedia, GDELT, RSS, user-approved URLs]
  U --> API --> O
  API --> M
  M --> C
  O --> C --> R --> E --> V
  R --> P
  C --> AI
  V --> AI
  O --> DB
  V --> DB
  DB --> API
```
Dev: Vite 127.0.0.1:5173 proxies REST/SSE to FastAPI 127.0.0.1:8000. Release: FastAPI serves built React under same origin. Ollama loopback 11434. Media file processing local only. Public claim terms leave the machine for evidence retrieval.
## Adapters
Wikimedia (secondary article intro/snippets), RSS (publisher feed), GDELT (discovery) and manually supplied HTTPS URLs. Providers isolate failures and retain actual timing/status. Crossref/PubMed/Fact Check conditional later; SearXNG experimental; Lens assisted/manual only; Cloud Vision disabled. Do not scrape access-restricted pages.
## Non-functional gates
₹0 paid API budget. Target <90s text investigation, hardware RTX4050 6GB/16GB. Bound network, uploaded bytes/pixels/format/time; public-IP pinning and reject redirects, robots refusal; loopback host/origin only; no model tools or page instruction execution. Deterministic sufficiency before local assessment and exact citation mapping; abstain when unresolved. No public hosting assumed. Measured timings in BENCHMARKS, not guarantees.
## Planned architecture deviations (MVP discipline)
Use one modular monolith and synchronous bounded worker adapters rather than microservices; React state/CSS charts rather than mandatory Router/TanStack/Recharts; lexical retrieval rather than E5/NLI/FTS5 pending measured gains; fixed MP4 sampling rather than scene detection; no retained raw media; lightweight additive SQLite migration rather than introducing Alembic on Day 0. All are replaceable, noted in DECISIONS.

