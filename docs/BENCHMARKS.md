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

## Deterministic sufficiency regression
After rejecting low topical coverage before the model call (two heuristic groups, second group ≥45% lexical coverage, combined ≥65%; not calibrated): support 4B 18.746 s (2 grounded citations, 4 context findings); false date contradicted using 1.7B fallback 17.431 s (2 citations, 2 context findings); exaggerated location mixed 4B 16.354 s (2 citations, 1 context finding); out-of-scope restaurant claim unresolved in 1 ms without invoking a model. Four of four hand-authored probes matched expected labels on this run; n=4, common evidence bundle, no general accuracy claim. Actual provider discovery: Wikimedia 8 / 1173 ms, GDELT ConnectTimeout 4263 ms, BBC RSS 0 / 35 ms. Full probe script elapsed 58.270 s. Earlier failures remain recorded above.

Versioned /api/v1 full actual Uvicorn smoke: React UI HTTP 200, POST 202, nine persisted SSE sequence IDs 1–9 (queued, extracting, retrieving/provider results, assessing, complete). Completed in 16.016 s. Wikimedia 8 leads / 1221 ms, GDELT timeout 4254 ms, BBC RSS 0 / 73 ms, NASA candidate 1 / 171 ms. 9 unique leads; qwen3:4b issued provisional supported, two literal grounded citation spans across two heuristic groups, plus date findings. Report/claims/evidence GETs verified. Browser refreshed, history preserved, latest grounded report and source links rendered. Model health confirmed both qwen3:4b and qwen3:1.7b available. 28 automated tests passed, two dependency warnings; final Vite build passed (242.32 kB JS / 76.31 kB gzip).

## Day 1 — 13 Dec 2026
Live discovery for “Chandrayaan 3 Moon landing” returned 13 unique leads in 7.465 seconds. Wikimedia returned eight in 1.054 seconds. Crossref returned five DOI leads in 0.946 seconds. BBC RSS returned zero in 0.060 seconds. GDELT timed out after 4.255 seconds. This probe measures discovery coverage only.
A live two-claim investigation about the Chandrayaan-3 landing and the Webb telescope launch completed in 30.12 seconds. Qwen3 4B extracted both claims, the pipeline stored 13 leads per claim, and both verdicts were unresolved with zero citations. The run used automatic discovery without candidate URLs.

## Multilingual and image validation — 13 Dec 2026

Live queries about Chandrayaan-3 produced the following discovery results.

| Search language | Unique leads | Article bodies | Elapsed |
|---|---:|---:|---:|
| English | 13 | 2 | 7.490 s |
| Hindi | 13 | 2 | 6.981 s |
| Marathi | 4 | 2 | 6.831 s |

Hindi Wikimedia returned eight leads and Marathi Wikimedia returned four. English Wikimedia returned eight for the English query and zero for both Devanagari queries. GDELT was unavailable for all three. These probes measure discovery coverage.

Local Tesseract read one rendered line exactly in each of English, Hindi and Marathi after trimming trailing whitespace. The Hindi and Marathi fixtures used the Windows Mangal font and the local tessdata_fast 4.1.0 packs. These were clean text fixtures.

Real-image matching used local Windows wallpapers. Three centered, unscaled crops yielded 107, 82 and 673 geometric inliers against their originals. Four other wallpaper crops with resizing yielded zero inliers. The four unrelated controls in that latter set also yielded zero. In one such pair pHash distance was 32 for the true crop and 16 for an unrelated image, illustrating why pHash alone is weak for cropped content. These small probes do not establish a decision threshold or accuracy.

## Video and Research Lab integration
A six-second, 10 fps synthetic MP4 exercised the video endpoint and returned frames at source-relative 0 and 5 seconds. A separate synthesized English speech clip (49,121 bytes) exercised the full FastAPI video route using the installed Whisper tiny model. It returned one frame at 0 seconds and one English transcript segment at 0–4 seconds. The worker reported 249 ms for frame extraction and 7,902 ms for audio analysis. Both the app root and video route returned HTTP 200 in the FastAPI test client. These are functional measurements on fixtures.

## Apollo 11 demo rehearsal
The public NASA archival excerpt is 482,962 bytes after trimming and converting it to MP4. The successful HTTP rehearsal sampled frames at 0, 5, and 10 seconds and returned three English transcript segments through 12 seconds. Frame extraction took 395 ms and audio analysis took 1,453 ms. Radio audio produced substantial transcription errors and needs review. The deliberate 1972 caption was assessed separately from that transcript. The report returned 16 leads and an unresolved verdict with four exact excerpts mentioning 1969 across NASA and Smithsonian source groups. GDELT timed out. The first rehearsal incorrectly supported the caption, which prompted the year guard and timeline-span changes. The final acceptance check requires a non-supporting verdict and validated dated excerpts from two groups.

## Assisted official-source check — 16 December 2026

Run with .venv/Scripts/python.exe backend/official_source_benchmark.py. The runner submits claims through the FastAPI report workflow with real public retrieval and local Ollama, uses a temporary SQLite history, and checks that returned citation text is a verbatim substring of the retrieved excerpt. The cases use manually researched candidate URLs. This small, selected exercise measures behavior on these claims. It does not estimate general accuracy or establish underlying reporting independence.

- Both Ram Mandir phrasings returned supported and cited PIB. The paraphrase also cited The Indian Express.
- The actual Chandrayaan-3 date returned supported. The 2024 landing claim returned contradicted. Both cited ISRO and NASA. The exact-south-pole claim returned contradicted, where the reference label was mixed because the landing and date were correct.
- The NHSRCL article returned 404 and the original rail pairing abstained. After adjusting the topical gate, the Ministry of Railways release and the Ahmedabad Mirror article yielded contradicted for the claimed total April halt. The cited passages document April beam work, and their ultimate reporting independence was not verified.
- The Mumbai Traffic Police notice index imported successfully. The whole-highway shutdown claim remained unverified. The available notice index did not establish the full claim.
- The Apollo date pair returned contradicted for 1972 and supported for 1969. Earlier runs sometimes abstained on the correct date.
- A wider DART probe exposed false support for an increase using a quote that described a decrease. A duration-direction guard was added and covered by focused tests. See the follow-up measurements below.

The follow-up DART run supported the approximately 33-minute decrease in 23.2 seconds and abstained on the reversed increase in 18.8 seconds. The decrease cited NASA and Wikipedia. The reversed claim retained retrieved passages for review, without a supported verdict.

Final test.ps1 run passed 46 backend tests in 4.17 seconds with two dependency warnings, and Vite built in 2.96 seconds.

## Check a link smoke test — 16 December 2026

The live local inspection endpoint retrieved 1,356 characters from the ISRO Chandrayaan-3 science-data release in 0.50 seconds and a public title for the YouTube Short 3Y9m9ON3gkI in 0.14 seconds. The documented NASA Earth Instagram Reel CSzbNMyIuzg returned link-only coverage by design. Browser checks showed all three coverage states, transferred the reviewed ISRO claim and original source to the text form, and opened the MP4 upload form from the Reel. A separate upload of the local Apollo 11 excerpt to the real media endpoint returned frames at 0, 5 and 10 seconds and completed local transcription. The clip was independent of the Reel. No claim verdict or transcript accuracy was measured by this smoke test.

## Lok Sabha seat-cap regression

The saved investigation used the 550-to-850 wording and initially abstained. Its retrieval had no PIB or PRS results. With automatic legislative discovery and no pasted candidate URLs, the exact saved wording returned mixed in 23.5 seconds, the explicit legal-ceiling claim returned supported in 19.3 seconds, and the 545-to-850 variant returned mixed in 20.8 seconds. Each returned verbatim passages from PIB and PRS. GDELT timed out during these checks. The initial 900-seat variant abstained, so the bounded legal-ceiling rule was extended to refute a different target when both references agree on the actual cap. On the final checkout, the corrected claim was saved through the local HTTP API and the 900-seat variant was contradicted against the same live retrieved passages. These cases do not measure general legislative accuracy. [Enacted amendment](https://egazette.gov.in/WriteReadData/2026/278682.pdf) · [PIB explainer](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2350310&lang=2&reg=48) · [PRS analysis](https://prsindia.org/billtrack/the-constitution-132nd-amendment-bill-2026)
