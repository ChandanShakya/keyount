<#
.SYNOPSIS
  Install Local Word Counter (Windows port).
.DESCRIPTION
  Copies counter_win.py + counter_core.py + wordcount.py to
  %LOCALAPPDATA%\local-wordcounter, registers a logon scheduled task
  running the counter with pythonw (no console window), and starts
  it now. Local only, no network. Safe to re-run.
  Run from the repo root:  powershell -ExecutionPolicy Bypass -File windows\install.ps1
#>
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$InstallDir = Join-Path $env:LOCALAPPDATA "local-wordcounter"
$TaskName = "LocalWordCounter"

Write-Host "== Local Word Counter installer (Windows) =="

# 1. Python 3.10+ with pythonw (python.org build recommended)
$pythonw = Get-Command pythonw -ErrorAction SilentlyContinue
if (-not $pythonw) {
    Write-Host "ERROR: pythonw not found. Install Python 3.10+ from https://www.python.org" -ForegroundColor Red
    Write-Host "       and tick 'Add python.exe to PATH' in the installer."
    exit 1
}
$pythonwPath = $pythonw.Source
Write-Host "pythonw: $pythonwPath"

# 2. Copy files
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
Copy-Item (Join-Path $RepoRoot "windows\counter_win.py") $InstallDir -Force
Copy-Item (Join-Path $RepoRoot "src\counter_core.py") $InstallDir -Force
Copy-Item (Join-Path $RepoRoot "ports\wordcount.py") $InstallDir -Force
Write-Host "Installed to $InstallDir"

# 3. Logon scheduled task (runs as you, no admin needed)
$CounterScript = Join-Path $InstallDir "counter_win.py"
$TaskCmd = "`"$pythonwPath`" `"$CounterScript`""
schtasks /Create /TN $TaskName /TR $TaskCmd /SC ONLOGON /RL LIMITED /F | Out-Null
Write-Host "Scheduled task '$TaskName' created (runs at logon)."

# 4. Start it now
schtasks /Run /TN $TaskName | Out-Null
Write-Host "Counter started."

Write-Host ""
Write-Host "Verify:"
Write-Host "  python `"$InstallDir\wordcount.py`" today"
Write-Host "  (type a few words first, wait ~2s, run it again — counts move)"
Write-Host "Pause before passwords:"
Write-Host "  python `"$InstallDir\wordcount.py`" pause"
Write-Host "Data (totals only): $env:USERPROFILE\.local\share\local-wordcounter"
