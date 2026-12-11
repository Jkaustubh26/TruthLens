# Benchmarks
Record real provider status/count/elapsed and tests; no generated fixture counted as live evidence.


## 11 Dec 2026 — live smoke runs
Python 3.11.18 project-local; Node 26.13.1. Query "Chandrayaan 3 Moon landing".
| Provider | Run 1 leads/time | REST smoke leads/time |
|---|---:|---:|
| Wikimedia | 8 / 811 ms | 8 / 766 ms |
| GDELT | 0 / 4254 ms (ConnectTimeout) | 0 / 4259 ms (ConnectTimeout) |
| BBC RSS | 0 / 40 ms | 0 / 38 ms |
| User HTTPS URL (Wikipedia article) | not requested | 1 / 1995 ms |
Total: first run 8 unique leads in 5394 ms. REST smoke 202, 9 unique leads in 7467 ms, complete; history confirmed, SSE delivered final event (TestClient waits for background task, so not a realtime progress test). Verdict abstained. Current URL normalization does not merge Wiki curid and title aliases; same publisher group.
Backend: 12 passed, 2 dependency warnings, 7.57 s. Frontend: TypeScript and Vite production build passed, 9.70 s; 225.32 kB JS (71.09 kB gzip). No ML accuracy or GPU inference benchmark yet. These are smoke measurements not truth labels.

Real HTTP smoke using temporary Uvicorn process: built UI returned HTTP 200, REST accepted investigation, SSE showed queued (18 ms), retrieving (508 ms), one completed provider (1032 ms), complete (5605 ms); 8 Wikimedia leads, BBC RSS 0, GDELT timeout, abstention. Confirmed browser-facing static delivery and actual incremental server events.

Media: OpenCV/Pillow/FFmpeg installed, image pHash/SIFT/RANSAC tested against generated fixture, invalid uploads rejected. Video MP4 generated fixture extracted frames. Actual Whisper tiny model weights 75,538,270 bytes downloaded without API key; CPU int8 load 308 ms; Windows synthetic speech fixture recognized "Truth-Lens tests evidence using a local speech recognition model." in 678 ms; full generated MP4 video worker returned 1 frame + same transcript in 1785 ms. No accuracy estimate; synthetic functional check only. Confirmed GPU NVIDIA GeForce RTX 4050 Laptop GPU, 6141 MiB. Backend 17 tests passed / 2 warnings in 6.29 s; production JS 229.64 kB / 72.30 kB gzip.

## Day 0 browser and OCR evidence
Tesseract v5.4.0.20240606 installed via Winget UB Mannheim package (installer hash verified); synthetic rendered English text "TruthLens checks evidence" recognized correctly in 189 ms. Not multilingual or real-world accuracy. Latest real HTTP smoke (post-security change) provided three distinct SSE states, 8 Wikimedia leads, UI HTTP 200, completed 5656 ms (GDELT 4267 ms timeout). Actual Wikimedia intro extraction upgraded two search snippets to article bodies; NASA public mission page extracted 776 characters in 1061 ms; ISRO candidate was refused because its robots.txt returned 404 (no bypass).
Interactive browser test: actual NASA article import, human-reviewed claim copied to text, real retrieval and visible complete report with 9 leads / 2 dependency groups; Wikimedia 8 leads / 1249 ms, GDELT 0 / 4293 ms timeout, BBC RSS 0 / 38 ms, candidate NASA 1 / 1074 ms. Research Lab displayed the same measured values. The model was not ready at this point; result abstained.

Model probes (4 manually authored cases, not a representative dataset; actual NASA and Wikimedia content):
- Initial 4B only: supported, false date, and exact-location cases abstained; unknown restaurant claim abstained. Debug showed 4B chose two Wikipedia spans; NASA's "Aug. 23" was incorrectly split.
- Corrected passage splitting and one-body-per-group interleaving: support accepted (10.563 s), false date abstained (6.592 s), exact-location incorrectly supported (11.333 s), unknown correctly unresolved (4.873 s).
- Added precision guard and installed both local models: support accepted 4B 20.243 s, false date contradicted 1.7B fallback 16.455 s, exact-location mixed 4B 19.115 s, unknown incorrectly contradicted 4B 6.065 s. All accepted citations mapped to retrieved source spans, but grounding alone did not guarantee stance. Added deterministic topical coverage gate and explicit absence-is-not-contradiction instruction; next run will validate. Both 4B (~2.5 GB) and 1.7B (~1.4 GB) downloaded locally, no billing. 
