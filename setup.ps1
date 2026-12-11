param([switch]$InstallModels)
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
if (!(Test-Path ".venv\Scripts\python.exe")) { py -3.11 -m venv .venv; if ($LASTEXITCODE -ne 0) { throw "Install Python 3.11 first" } }
& ".venv\Scripts\python.exe" -m pip --version *> $null
if ($LASTEXITCODE -ne 0) {
    if (Test-Path ".tools\bin\uv.exe") { & ".tools\bin\uv.exe" pip install --python .venv\Scripts\python.exe -r backend\requirements.lock.txt }
    else { & ".venv\Scripts\python.exe" -m ensurepip; & ".venv\Scripts\python.exe" -m pip install -r backend\requirements.lock.txt }
} else { & ".venv\Scripts\python.exe" -m pip install -r backend\requirements.lock.txt }
if ($LASTEXITCODE -ne 0) { throw "Backend dependency installation failed" }
Push-Location frontend
try { npm ci --no-audit --no-fund; if ($LASTEXITCODE -ne 0) { throw "npm ci failed" }; npm run build; if ($LASTEXITCODE -ne 0) { throw "Build failed" } } finally { Pop-Location }
if ($InstallModels) {
    ollama pull qwen3:4b
    if ($LASTEXITCODE -ne 0) { throw "Ollama 4B download failed" }
    ollama pull qwen3:1.7b
    if ($LASTEXITCODE -ne 0) { throw "Ollama 1.7B download failed" }
    $env:HF_HOME=(Join-Path $PWD ".tools\hf-cache")
    & ".venv\Scripts\python.exe" -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-tiny',local_dir='.tools/whisper-tiny',allow_patterns=['config.json','model.bin','tokenizer.json','vocabulary.txt','preprocessor_config.json'])"
}
Write-Host "Ready. Run .\run.ps1"
