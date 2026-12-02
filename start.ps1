# One-command start for AlgoRhythm on Windows (PowerShell).
# Installs backend/frontend dependencies and builds the frontend only if missing,
# serves API + UI from one process at http://127.0.0.1:8765 and opens the browser.
param([int]$Port = 8765, [switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$url = "http://127.0.0.1:$Port"

function Test-AlgoRhythm([string]$BaseUrl) {
    try {
        $r = Invoke-WebRequest -Uri "$BaseUrl/api/health" -UseBasicParsing -TimeoutSec 2
        return $r.StatusCode -eq 200
    } catch { return $false }
}

# Already running (for example, launched twice): just open the page.
if (Test-AlgoRhythm $url) {
    Write-Host "AlgoRhythm is already running at $url"
    if (-not $NoBrowser) { Start-Process $url }
    exit 0
}

$backend = Join-Path $root 'backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    Write-Host 'First run: creating the Python environment (this takes a minute)...'
    python -m venv (Join-Path $backend '.venv')
    & $python -m pip install -r (Join-Path $backend 'requirements.lock')
}

$frontend = Join-Path $root 'frontend'
if (-not (Test-Path (Join-Path $frontend 'dist\index.html'))) {
    Write-Host 'First run: building the user interface...'
    Push-Location $frontend
    if (-not (Test-Path 'node_modules')) { npm ci }
    npm run build
    Pop-Location
}

# Open the browser once the server answers (polls in the background for up to 30 s).
if (-not $NoBrowser) {
    Start-Job -ArgumentList $url -ScriptBlock {
        param($u)
        for ($i = 0; $i -lt 60; $i++) {
            try {
                $r = Invoke-WebRequest -Uri "$u/api/health" -UseBasicParsing -TimeoutSec 1
                if ($r.StatusCode -eq 200) { Start-Process $u; return }
            } catch { Start-Sleep -Milliseconds 500 }
        }
    } | Out-Null
}

Write-Host ''
Write-Host "  AlgoRhythm is running at $url"
Write-Host '  Keep this window open while you use the app. Close it (or press Ctrl+C) to stop.'
Write-Host ''
Push-Location $backend
try { & $python -m uvicorn app.main:app --host 127.0.0.1 --port $Port } finally { Pop-Location }
