# Architecture decisions
| Decision | Rationale/status |
|---|---|
| Preserve previous folder and commit its guide on main | No existing app files; non-destructive restart branch. |
| Vite React/FastAPI loopback | Modern UI, one-process runnable release, avoid public exposure until audit. |
| SQLite SQLAlchemy | Local investigation history, no network DB. |
| SSE vs websocket | Server-to-client progress is enough; snapshots persist via SQLite. |
| Fixed discovery providers + 2 manually selected HTTPS URLs | Bounded requests; no unrestricted scraping. Wikimedia is secondary evidence; GDELT unavailable in this environment, keep graceful fallback. |
| Literal-span extraction/grounded model outputs | Prevent fabricated claim text or citations. Model labels remain provisional; citation presence != entailment. |
| Dependency groups | URL normalization + publisher/near-duplicate clustering; conservative heuristic, not proof of independent reporting. |
| Image/video child worker | Limit bytes, formats, work, timeout; no permanent raw uploads, no network. Not OS sandbox. |
| CPU int8 tiny whisper | Actual functional transcript; low VRAM contention with Ollama. |
| Optional embeddings / NLI | Defer until lexical and Qwen probes establish baseline. |
| No automated Lens | User manually obtains related images and URLs; no API scraping or billing. |

Supplied architecture baseline: HLD/LLD in Challenge Problem Ideas (read 11 Dec). Adopt versioned REST, schemas, explicit state transitions and normalized records additively. Compatibility snapshot kept for existing history; avoid introducing dozens of empty future modules. Official shadcn Button installed, adapted to existing styling. Core P0 first; optional E5/NLI, React Router, Query, Recharts, Alembic, FTS5, CLIP/PySceneDetect deferred pending value.

Normalized schema migration uses an online SQLite backup in ignored .tools/db-backups before adding columns. Legacy snapshots remain preserved, normalized without synthetic past events. Evidence-group representative pointer is logical, nullable rather than enforced circular FK (other ownership keys use foreign keys). Job concurrency one, queue cap eight, media child concurrency one. SSRF import still refuses any redirect/robots unavailable. Canonical /api/v1 routes with old /api compatibility. 

## Day 1
Discovery runs separately for up to six extracted claims and pools leads for deduplication and source grouping. Each assessment receives its own discovery results and the bounded set of user-supplied candidates. Crossref adds up to five scholarly leads per claim through the public Works API. DOI metadata and abstracts remain discovery leads. Shared passages can group articles across domains even when their headlines differ. Group reasons are exposed in reports. Common ownership and unattributed syndication can still escape the heuristics. Multi-claim processing can take longer than a single claim.
