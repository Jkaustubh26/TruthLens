# Limitations
Discovery incomplete; relevance not truth, similarity not original context, syndicated articles not independent. No automatic Lens search/deepfake guarantee or inferred intent. Local first but query sent to public discovery APIs. Never submit sensitive personal data. Day 0 text plus two explicit candidate pages and bounded media uploads; no unrestricted crawling. No calibrated truth verdict or multilingual accuracy measured.


## Day 0 actual state
Text investigation, search leads, candidate page import, SQLAlchemy history, SSE, Research Lab timings implemented. URL fetch conservatively refuses redirects and unavailable robots. Optional local Qwen3 assessor validates quote substrings and requires two distinct heuristic dependency groups for a non-abstaining assessment; this is not a validation of logical entailment. Model not yet installed/tested. Image/video prototype uses bounded local child workers. User date/source/region provided to provisional context reasoning when the model is available.


Media prototype now accepts bounded image/video inputs. Child subprocesses have byte/time/format limits, but are not an OS-level sandbox; avoid untrusted public deployment. Video samples up to first 15 seconds only; audio extraction and local Whisper CPU inference smoke-tested on a synthetic clip. OCR if Tesseract present; no multilingual OCR benchmark. No automated web image lookup; manually downloaded candidate files are compared locally. Media output isn't yet persisted alongside investigations. Queries currently search only the first segmented claim; remaining claims displayed for review.


## Day 0 remaining limitations
Current UI/API verifies reviewed text across all modes; media reports are local transient analyses, not persisted raw assets. First claim is automatically searched/assessed; other extracted claims are reviewable for separate investigations. No representative accuracy, multilingual benchmark, public deployment, full provenance or image discovery claim. Four hand-authored probes tested core verdict paths; GDELT remains repeatedly unavailable, RSS responded but no relevant results on the tested queries. Need broader diverse cases, real media provenance examples, source quality and timeline/export refinements, security/release checks before freeze.
