# TruthLens
Evidence-first local investigation. Not a truth oracle.
## Windows setup
Python 3.11 and Node LTS required. From repo:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```
Second terminal: cd frontend; npm ci; npm run dev. Open http://localhost:5173.
Search queries leave device; avoid private details. No cloud AI or paid API. Tests: .venv\Scripts\python.exe -m pytest backend/tests -q.


## Single-process local run
With dependencies installed, use `cd frontend; npm run build; cd ..` and run `.\run.ps1`. Open http://127.0.0.1:8000. Existing workspace has a project-local Python 3.11.18 installed, so setup is already complete there. For a fresh uv environment, install dependencies using `uv pip install --python .venv\Scripts\python.exe -r backend\requirements.txt` (the uv-created venv may not contain pip).
Optional candidate URLs: up to two user-selected HTTPS pages, public DNS addresses pinned, robots policy and content type checked, no redirects. Only one article extracted in the measured smoke test; no local model verdict was issued. Ollama implementation is optional and requires separately installed runtime/model.

## Media and local models (Day 0 incremental work)
Image: JPEG/PNG/WebP, <=4 MiB each, 12 megapixels cap; decoded in a timed child process, no persistent raw media. Optional second file for pHash/SIFT/RANSAC; English Tesseract if installed. Manually review OCR and paste candidate article URLs.
Video: MP4 <=16 MiB, first 15 seconds; up to three sampled thumbnail frames, local FFmpeg, and optional faster-whisper tiny CPU/int8. Speech model downloaded from https://huggingface.co/Systran/faster-whisper-tiny and placed in ignored .tools/whisper-tiny. run.ps1 autodetects this directory; no inference network calls. Generated speech fixture validated actual local inference. This is not a real-world accuracy benchmark.

## Model setup
Ollama installed separately via official package. Models are free local downloads: qwen3:4b (primary) and qwen3:1.7b (fallback); see https://ollama.com/library/qwen3. If not present, start Ollama and run `ollama pull qwen3:4b` and optionally `ollama pull qwen3:1.7b`. The API never invokes cloud models or downloads weights automatically.

Reproducible Windows setup: `setup.ps1` installs locked packages, builds the frontend; `setup.ps1 -InstallModels` also downloads the free model files when Ollama is installed. `test.ps1` runs offline unit tests and the production build. Live provider/assessment benchmarks are separate scripts and require internet for retrieval. Use `run.ps1` to serve the app on 127.0.0.1.

## Architecture alignment
HLD and LLD are in docs/HLD.md and docs/LLD.md; mandatory stack remains local React/TS/Vite/Tailwind/shadcn, FastAPI/Pydantic/SQLite/SQLAlchemy, REST/SSE. All four modes reuse the text evidence pipeline via human review of extracted content. No fabricated evidence or fake progress.

## Hindi and Marathi OCR
Select a search language in a text investigation or leave it on Auto. Auto searches both Hindi and Marathi Wikimedia editions when the query uses Devanagari. Select the OCR language separately in Image Investigation. To add the optional Hindi and Marathi packs to an existing Tesseract installation, run these commands from the repo root:
```powershell
New-Item -ItemType Directory -Force .tools\tessdata | Out-Null
foreach ($code in 'hin','mar') {
    Invoke-WebRequest "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/$code.traineddata" -OutFile ".tools\tessdata\$code.traineddata"
}
```
The packs stay local. English uses the installed Tesseract data when there is no English pack in the project directory.

## Check a link

Open **Investigate → Check a link** and paste a public HTTPS article, YouTube Short or Instagram Reel. TruthLens shows the content it could retrieve. An article can provide text for review. YouTube can provide a public title for preview. For Instagram, open the original Reel and paste a claim, caption or transcript for review. Use **Upload an MP4** to analyze a clip you can provide. Reviewing a link does not verify the claim or analyze the social video itself.
