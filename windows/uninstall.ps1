<#
.SYNOPSIS
  Remove Local Word Counter (Windows port).
.DESCRIPTION
  Stops and deletes the logon scheduled task and removes the
  installed scripts. Your daily totals are kept unless you pass
  -Purge.
  From a clone:  powershell -ExecutionPolicy Bypass -File windows\uninstall.ps1 [-Purge]
  Without cloning, in PowerShell:
    irm https://raw.githubusercontent.com/ChandanShakya/local-wordcounter/main/windows/uninstall.ps1 | iex
  (add -Purge via: & ([scriptblock]::Create((irm .../uninstall.ps1))) -Purge)
  This script only touches installed paths — no repo files needed.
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
