# Codex evidence
11 Dec: Understand/Plan — found earlier repo with no commits or code, only AGENTS.md, empty Python3.15 venv. Left untouched; preserved guide on main in new repo, created rebuild/full-stack. Node 26.13.1, Python 3.15.2 host; Ollama not on PATH. Verified official contest separately. No model/effort assumed.


11 Dec: Build/Test — installed free uv Python 3.11.18 locally; pinned backend and npm dependencies. Implemented REST/SSE, SQLite, React+Tailwind UI, bounded fixed-source retrieval, candidate URL public-IP pinning + robots, lexical ranking/source grouping, optional local model schema + exact quote validation and abstention. See BENCHMARKS for 12 passing test cases, two actual public retrieval runs and successful production build. No model runtime installed; no claim of model inference. GDELT failed twice with connection timeout. Next: realtime integration, dependency grouping/assessment evaluation, media.

11 Dec — Verify/Release setup: built static React UI served by FastAPI, provided run.ps1, and real HTTP/SSE integration smoke observed four distinct live states in 5.605 s. Hardened deduplication via tracking-param normalization and transitive conservative dependency grouping. See tests and measured log.

11 Dec — Implement media slices: bounded image/video requests, child workers, explicit no media network fetch, image metadata+pHash+SIFT/RANSAC, OCR adapter, MP4 thumbnail/Whisper transcript. Downloaded MIT-licensed Whisper tiny from Systran public model repo; validated CPU inference (synthetic speech fixture, not evidence). See BENCHMARKS. Images/videos don't yet infer original context; use human-reviewed extracted text and candidate URLs in shared text pipeline.

11 Dec — Checked actual rendered UI in browser at loopback and tested four mode tabs, human-reviewed NASA article import, text investigation (9 live leads and real provider states), and Research Lab charts. Verified local OCR on synthetic fixture, clarified benchmark vs evidence. Added optional context findings with literal-quote gating, improved host/origin and request limits, extracted Wikimedia intro bodies and safe article URL mode.
