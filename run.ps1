$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (!(Test-Path ".venv\Scripts\python.exe")) { throw "Create the Python 3.11 environment using README first." }
if (!(Test-Path "frontend\dist\index.html")) { throw "Build the frontend using npm ci and npm run build first." }
Write-Host "TruthLens: http://127.0.0.1:8000"
& ".venv\Scripts\python.exe" -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
