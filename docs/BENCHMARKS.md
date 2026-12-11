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
