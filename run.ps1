$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (!(Test-Path ".venv\Scripts\python.exe")) { throw "Create the Python 3.11 environment using README first." }
if (!(Test-Path "frontend\dist\index.html")) { throw "Build the frontend using npm ci and npm run build first." }
if (Test-Path ".tools\whisper-tiny\model.bin") { $env:TRUTHLENS_WHISPER_MODEL = (Resolve-Path ".tools\whisper-tiny").Path }
if (Test-Path ".tools\tesseract\tesseract.exe") { $env:PATH = "$(Resolve-Path ".tools\tesseract");$env:PATH" }
elseif (Test-Path "$env:ProgramFiles\Tesseract-OCR\tesseract.exe") { $env:PATH = "$env:ProgramFiles\Tesseract-OCR;$env:PATH" }
Write-Host "TruthLens: http://127.0.0.1:8000"
& ".venv\Scripts\python.exe" -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000


