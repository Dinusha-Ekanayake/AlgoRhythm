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

# The app window gets its own small browser profile, so it runs as a separate process whose
# options apply: in particular the browser must not force-darken the page (AlgoRhythm is light only).
$profileDir = Join-Path $env:LOCALAPPDATA 'AlgoRhythm\app-window'
$appArgs = "--app=$url --window-size=1280,860 --user-data-dir=`"$profileDir`" --no-first-run --no-default-browser-check " +
    '--disable-features=WebContentsForceDark --blink-settings=forceDarkModeEnabled=false,preferredColorScheme=1'

function Open-AlgoRhythm([string]$Target, [string]$Browser) {
    if ($Browser) { Start-Process $Browser -ArgumentList $appArgs }
    else { Start-Process $Target }
}

# Already running (for example, launched twice): just open the page.
if (Test-AlgoRhythm $url) {
    Write-Host "Algorithm Selection Expert System is already running at $url"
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

# Start the server in this console, wait until it answers, then open the app window.
$server = Start-Process $python -ArgumentList '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', $Port `
    -WorkingDirectory $backend -NoNewWindow -PassThru
$ready = $false
for ($i = 0; $i -lt 60 -and -not $server.HasExited; $i++) {
    if (Test-AlgoRhythm $url) { $ready = $true; break }
    Start-Sleep -Milliseconds 500
}
if (-not $ready) {
    Write-Host 'The server did not start. See the messages above.'
    exit 1
}
if (-not $NoBrowser) { Open-AlgoRhythm $url $appBrowser }

Write-Host ''
Write-Host "  Algorithm Selection Expert System is running at $url"
Write-Host '  Keep this window open while you use the app. Close it to stop.'
Write-Host ''
Wait-Process -Id $server.Id
