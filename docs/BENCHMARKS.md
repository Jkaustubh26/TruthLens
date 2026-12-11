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
