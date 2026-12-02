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

# Prefer a chromeless app window (Edge or Chrome --app) so AlgoRhythm shows with its own
# name and icon; fall back to the default browser.
function Find-AppBrowser {
    $candidates = @(
        "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
        "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
        "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
        "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
        "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
    )
    foreach ($c in $candidates) { if ($c -and (Test-Path $c)) { return $c } }
    return ''
}
$appBrowser = Find-AppBrowser

function Open-AlgoRhythm([string]$Target, [string]$Browser) {
    if ($Browser) { Start-Process $Browser -ArgumentList "--app=$Target", '--window-size=1280,860' }
    else { Start-Process $Target }
}

# Already running (for example, launched twice): just open the page.
if (Test-AlgoRhythm $url) {
    Write-Host "AlgoRhythm is already running at $url"
    if (-not $NoBrowser) { Open-AlgoRhythm $url $appBrowser }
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
    Start-Job -ArgumentList $url, $appBrowser -ScriptBlock {
        param($u, $b)
        for ($i = 0; $i -lt 60; $i++) {
            try {
                $r = Invoke-WebRequest -Uri "$u/api/health" -UseBasicParsing -TimeoutSec 1
                if ($r.StatusCode -eq 200) {
                    if ($b) { Start-Process $b -ArgumentList "--app=$u", '--window-size=1280,860' }
                    else { Start-Process $u }
                    return
                }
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
