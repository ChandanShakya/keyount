<#
.SYNOPSIS
  Remove Local Word Counter (Windows port).
.DESCRIPTION
  Stops and deletes the logon scheduled task and removes the
  installed scripts. Your daily totals are kept unless you pass
  -Purge.
  Run from the repo root:  powershell -ExecutionPolicy Bypass -File windows\uninstall.ps1 [-Purge]
#>
param([switch]$Purge)

$InstallDir = Join-Path $env:LOCALAPPDATA "local-wordcounter"
$DataDir = Join-Path $env:USERPROFILE ".local\share\local-wordcounter"
$TaskName = "LocalWordCounter"

schtasks /End /TN $TaskName 2>$null | Out-Null
schtasks /Delete /TN $TaskName /F 2>$null | Out-Null

# Stop a counter started outside the task, if any.
Get-CimInstance Win32_Process -Filter "Name = 'pythonw.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -like "*counter_win.py*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

if (Test-Path $InstallDir) {
    Remove-Item -Recurse -Force $InstallDir
}

if ($Purge) {
    if (Test-Path $DataDir) { Remove-Item -Recurse -Force $DataDir }
    Write-Host "Removed, including data in $DataDir"
} else {
    Write-Host "Removed. Your totals are kept in $DataDir (use -Purge to delete them)."
}
