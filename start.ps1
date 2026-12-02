# One-command start for AlgoRhythm on Windows (PowerShell).
# Installs backend/frontend dependencies and builds the frontend only if missing,
# then serves API + UI from one process at http://127.0.0.1:8765
param([int]$Port = 8765)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

$backend = Join-Path $root 'backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    Write-Host 'Creating Python virtual environment...'
    python -m venv (Join-Path $backend '.venv')
    & $python -m pip install -r (Join-Path $backend 'requirements.lock')
}

$frontend = Join-Path $root 'frontend'
if (-not (Test-Path (Join-Path $frontend 'dist\index.html'))) {
    Push-Location $frontend
    if (-not (Test-Path 'node_modules')) { npm ci }
    npm run build
    Pop-Location
}

Write-Host "AlgoRhythm running at http://127.0.0.1:$Port  (Ctrl+C to stop)"
Push-Location $backend
try { & $python -m uvicorn app.main:app --port $Port } finally { Pop-Location }
