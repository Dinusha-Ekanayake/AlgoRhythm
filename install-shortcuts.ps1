# Creates "AlgoRhythm" shortcuts (with the app icon) on the Desktop and in the Start menu.
# Run once:  powershell -ExecutionPolicy Bypass -File install-shortcuts.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$launcher = Join-Path $root 'AlgoRhythm.cmd'
$icon = Join-Path $root 'assets\algorhythm.ico'

$targets = @(
    [Environment]::GetFolderPath('Desktop'),
    (Join-Path ([Environment]::GetFolderPath('Programs')) '')
)
$shell = New-Object -ComObject WScript.Shell
foreach ($dir in $targets) {
    $link = $shell.CreateShortcut((Join-Path $dir 'AlgoRhythm.lnk'))
    $link.TargetPath = $launcher
    $link.WorkingDirectory = $root
    $link.IconLocation = "$icon,0"
    $link.Description = 'AlgoRhythm - Algorithm Selection Expert System'
    $link.WindowStyle = 7   # start the server console minimised; the app opens in its own window
    $link.Save()
    Write-Host "Created $(Join-Path $dir 'AlgoRhythm.lnk')"
}
