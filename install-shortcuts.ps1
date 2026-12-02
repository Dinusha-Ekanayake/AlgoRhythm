# Creates "Algorithm Selection Expert System" shortcuts (with the app icon) on the Desktop and in the Start menu.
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
    # Remove the shortcut from earlier versions, which used the old name.
    $old = Join-Path $dir 'AlgoRhythm.lnk'
    if (Test-Path $old) { Remove-Item $old }
    $link = $shell.CreateShortcut((Join-Path $dir 'Algorithm Selection Expert System.lnk'))
    $link.TargetPath = $launcher
    $link.WorkingDirectory = $root
    $link.IconLocation = "$icon,0"
    $link.Description = 'Algorithm Selection Expert System'
    $link.WindowStyle = 7   # start the server console minimised; the app opens in its own window
    $link.Save()
    Write-Host "Created $(Join-Path $dir 'Algorithm Selection Expert System.lnk')"
}
