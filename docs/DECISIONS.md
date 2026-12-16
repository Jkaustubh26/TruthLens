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

Normalized schema migration uses an online SQLite backup in ignored .tools/db-backups before adding columns. Legacy snapshots remain preserved, normalized without synthetic past events. Evidence-group representative pointer is logical, nullable rather than enforced circular FK (other ownership keys use foreign keys). Job concurrency one, queue cap eight, media child concurrency one. Candidate import refuses redirects. The current robots policy is described below. Canonical /api/v1 routes with old /api compatibility.

## Day 1
Discovery runs separately for up to six extracted claims and pools leads for deduplication and source grouping. Each assessment receives its own discovery results and the bounded set of user-supplied candidates. Crossref adds up to five scholarly leads per claim through the public Works API. DOI metadata and abstracts remain discovery leads. Shared passages can group articles across domains even when their headlines differ. Group reasons are exposed in reports. Common ownership and unattributed syndication can still escape the heuristics. Multi-claim processing can take longer than a single claim.

## Official-source import and claim precision — 16 December 2026

For explicit candidate URLs, an HTTP 404 or 410 for robots.txt is treated as a missing policy. PIB serves an identifiable missing-page template with HTTP 200, which is recognized only on its exact host. Other unexpected HTML, disallow rules, redirects, access-denied and throttling responses, and network or server errors continue to refuse the fetch. Article requests remain pinned to resolved public addresses, bounded and redirect-free. See [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309.html#section-2.3.1.3).

Retain exact source excerpts alongside their event dates. An exact date asserted in a supported claim must appear in validated citations, and a numeric duration change must have a cited direction and compatible magnitude. The topical gate can admit relevant accounts of work when assessing an alleged total halt. The model receives the full claim and the existing citation and source-group gates remain in effect. A provider error, a missing notice, or a partial road restriction alone does not establish a verdict. [AFP evidence methodology](https://factcheck.afp.com/How-we-work)

## Check a link — 16 December 2026

Added a typed link inspection endpoint while retaining the article-only import API. Public articles reuse the pinned, bounded importer and its robots policy. YouTube uses a fixed oEmbed endpoint with a validated video ID, bounded response, public IP pinning and redirects disabled. The UI displays the title as plain text for preview. Instagram Reels provide a manual handoff because Meta restricts oEmbed metadata to displaying the embed. Neither adapter downloads media, retrieves captions, executes remote HTML, or treats preview metadata as verification evidence. [oEmbed specification](https://oembed.org/docs) · [Instagram oEmbed restrictions](https://developers.facebook.com/documentation/instagram-platform/oembed)

## Parliamentary claim retrieval

Indian parliamentary claims about bills or seat changes can query the public PIB release index and PRS Bill Track. Each adapter picks at most one matching article, checks its URL against a fixed host and path scope, and uses the pinned article importer. PRS reads observe a ten-second interval. This adds coverage for common legislative claims without a general web crawler.

For simple Lok Sabha seat-range claims, the structured check matches a government statement of the cap and assent with the PRS analysis of the old and new limits. It distinguishes the legal ceiling from the actual seat count. Named bill versions, dates, and other qualifiers use the normal assessment path. The model path still requires two heuristic source groups and now requires citation support for explicit seat ranges. The structured path uses verbatim citations and does not infer source independence from publisher names.
