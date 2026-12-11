$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
& ".venv\Scripts\python.exe" -m pytest backend/tests -q
if ($LASTEXITCODE -ne 0) { throw "Backend tests failed" }
Push-Location frontend
try { npm run build; if ($LASTEXITCODE -ne 0) { throw "Frontend build failed" } } finally { Pop-Location }
Write-Host "Local automated checks passed. Live network tests are separate: backend/benchmark.py, backend/live_http_smoke.py, backend/assessment_benchmark.py"
