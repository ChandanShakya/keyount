<#
.SYNOPSIS
  Remove Keyount (Windows port).
.DESCRIPTION
  Stops and deletes the logon scheduled tasks (counter + tray)
  and removes the installed files (standalone binaries and/or
  Python scripts). Your daily totals are kept unless you pass
  -Purge. Cleans up both the current (keyount) and pre-rebrand
  (local-wordcounter) identifiers. Safe to re-run.
  From a clone:  powershell -ExecutionPolicy Bypass -File windows\uninstall.ps1 [-Purge]
  Without cloning, in PowerShell:
    irm https://raw.githubusercontent.com/ChandanShakya/keyount/main/windows/uninstall.ps1 | iex
  (add -Purge via: & ([scriptblock]::Create((irm .../uninstall.ps1))) -Purge)
  This script only touches installed paths — no repo files needed.
#>
param([switch]$Purge)

$InstallDirs = @(
    (Join-Path $env:LOCALAPPDATA "keyount"),
    (Join-Path $env:LOCALAPPDATA "local-wordcounter")
)
$DataDir = Join-Path $env:USERPROFILE ".local\share\keyount"
$OldDataDir = Join-Path $env:USERPROFILE ".local\share\local-wordcounter"
$TaskNames = @("Keyount", "Keyount Tray", "LocalWordCounter")

foreach ($tn in $TaskNames) {
    # Cmdlets, not schtasks: PowerShell 7 turns schtasks' stderr
    # ("task not found") into errors when a task is absent.
    Stop-ScheduledTask -TaskName $tn -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $tn -Confirm:$false -ErrorAction SilentlyContinue
}

# Stop standalone-binary processes started outside the tasks, if any.
foreach ($procName in @("keyount.exe", "keyount-tray.exe", "wordcount.exe")) {
    Get-Process -Name ([System.IO.Path]::GetFileNameWithoutExtension($procName)) -ErrorAction SilentlyContinue |
        Stop-Process -Force -ErrorAction SilentlyContinue
}

# Stop a counter started outside the task, if any.
Get-CimInstance Win32_Process -Filter "Name = 'pythonw.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -like "*counter_win.py*" -or $_.CommandLine -like "*tray.py*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

$Shortcut = Join-Path ([Environment]::GetFolderPath("Desktop")) "Keyount Report.lnk"
Remove-Item -Force $Shortcut -ErrorAction SilentlyContinue

# Autostart shortcuts (current installs) — scheduled tasks above
# cover older installs.
$StartupDir = [Environment]::GetFolderPath("Startup")
foreach ($name in @("Keyount", "Keyount Tray")) {
    Remove-Item -Force (Join-Path $StartupDir "$name.lnk") -ErrorAction SilentlyContinue
}

foreach ($dir in $InstallDirs) {
    if (Test-Path $dir) {
        Remove-Item -Recurse -Force $dir
    }
}

if ($Purge) {
    if (Test-Path $DataDir) { Remove-Item -Recurse -Force $DataDir }
    if (Test-Path $OldDataDir) { Remove-Item -Recurse -Force $OldDataDir }
    Write-Host "Removed, including data in $DataDir"
} else {
    Write-Host "Removed. Your totals are kept in $DataDir (use -Purge to delete them)."
}
