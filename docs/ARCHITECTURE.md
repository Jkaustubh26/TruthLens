# Architecture
React/TS/Vite/Tailwind/shadcn components -> loopback REST/SSE FastAPI/Pydantic -> SQLite SQLAlchemy -> bounded connectors (GDELT, RSS, Wikimedia, user URLs) -> lexical baseline -> dedup/dependency -> evidence assessment -> citations/abstention. Local Ollama Qwen3 4B then 1.7B; no tools; validate outputs and literal evidence spans. Optional E5 small/mDeBERTa after baseline. OpenCV pHash/SIFT/RANSAC, Tesseract/PaddleOCR, FFmpeg/faster-whisper; manual Google Lens URL import only. Day 0 retrieval uses fixed API endpoints plus at most two explicit public HTTPS candidate pages using DNS/IP pinning, strict robots check and no redirects. Uploads gated until safe parser limits. Local-only service; never render external HTML.


