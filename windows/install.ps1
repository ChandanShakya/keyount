<#
.SYNOPSIS
  Install Local Word Counter (Windows port).
.DESCRIPTION
  Installs counter_win.py + counter_core.py + wordcount.py to
  %LOCALAPPDATA%\local-wordcounter, registers a logon scheduled task
  running the counter with pythonw (no console window), and starts
  it now. Local only — the counter itself never uses the network.
  Safe to re-run.

  Two ways to run this:
    1. From a clone (repo root):
         powershell -ExecutionPolicy Bypass -File windows\install.ps1
    2. Without cloning (downloads the three Python files), in PowerShell:
         irm https://raw.githubusercontent.com/ChandanShakya/local-wordcounter/main/windows/install.ps1 | iex
       Set $env:LWC_RAW_BASE to override the download base URL (e.g. a fork).
#>
$ErrorActionPreference = "Stop"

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

# 2. Install files: copy from the repo if present, else download them
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null

# $PSScriptRoot is empty when piped through `irm ... | iex`.
$LocalCounter = $null
$LocalCore = $null
$LocalCli = $null
if ($PSScriptRoot) {
    $RepoRoot = Split-Path -Parent $PSScriptRoot
    $LocalCounter = Join-Path $RepoRoot "windows\counter_win.py"
    $LocalCore = Join-Path $RepoRoot "src\counter_core.py"
    $LocalCli = Join-Path $RepoRoot "ports\wordcount.py"
}

if ($LocalCounter -and (Test-Path $LocalCounter) -and (Test-Path $LocalCore) -and (Test-Path $LocalCli)) {
    Copy-Item $LocalCounter $InstallDir -Force
    Copy-Item $LocalCore $InstallDir -Force
    Copy-Item $LocalCli $InstallDir -Force
} else {
    $RawBase = if ($env:LWC_RAW_BASE) { $env:LWC_RAW_BASE } else { "https://raw.githubusercontent.com/ChandanShakya/local-wordcounter/main" }
    Write-Host "Downloading source files from: $RawBase"
    $Downloads = @(
        @{ Url = "$RawBase/windows/counter_win.py"; Dest = (Join-Path $InstallDir "counter_win.py") },
        @{ Url = "$RawBase/src/counter_core.py";    Dest = (Join-Path $InstallDir "counter_core.py") },
        @{ Url = "$RawBase/ports/wordcount.py";     Dest = (Join-Path $InstallDir "wordcount.py") }
    )
    foreach ($d in $Downloads) {
        try {
            Invoke-WebRequest -Uri $d.Url -OutFile $d.Dest -UseBasicParsing
        } catch {
            Write-Host "ERROR: download failed: $($d.Url)" -ForegroundColor Red
            Write-Host "       $($_.Exception.Message)"
            Write-Host "       Check your connection, or clone the repo and run windows\install.ps1 from it."
            exit 1
        }
        if (-not (Test-Path $d.Dest) -or (Get-Item $d.Dest).Length -eq 0) {
            Write-Host "ERROR: download produced an empty file: $($d.Dest)" -ForegroundColor Red
            exit 1
        }
    }
}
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
